"""Offline tests using verified local artifacts and simulated providers."""
import json
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from melora import rag, retrieval
from melora.chunking import FIXED, SECTION
from melora.config import CheckError, EMBED
from melora.rag_models import Draft, Report
from melora.retrieval import evidence, fuse, search
from melora.sparse_retrieval import build, ranked, tokenize
from melora.vector_store import artifacts, metadata


@pytest.fixture(scope="module")
def local():
    return artifacts()


def sparse(local, query, strategy=SECTION, **kwargs):
    return search(None, local, None, query, strategy, retrieval="sparse", **kwargs)["results"]


def test_tokens():
    text = "ＴＥＲＥ—Bina / Straße, గురు हिंदी! cafe\u0301"
    assert tokenize(text) == tokenize(text) == ["tere", "bina", "strasse", "గురు", "हिंदी", "café"]


@pytest.mark.parametrize("query", ["", "   ", "!?-", "zzyyxx"])
def test_no_fill(local, query):
    assert sparse(local, query) == []


def test_nonpositive():
    rows = {"a": SimpleNamespace(text="abc"), "b": SimpleNamespace(text="def")}
    assert ranked(rows, SECTION, "abc", {}, 1) == [("a", 0)]
    rows["b"].text = "abc"
    assert ranked(rows, SECTION, "abc", {}, 1)[0][1] < 0


def test_cache_and_isolation(local):
    build.cache_clear()
    for name in (FIXED, SECTION, SECTION):
        hits = sparse(local, "Tere Bina", name)
        assert hits[0]["title"] == "Tere Bina"
        assert all(name in h["chunk_id"] and h["dense_rank"] is None for h in hits)
    assert build.cache_info().hits == 1
    rows = local[SECTION].copy()
    key = next(iter(rows))
    rows[key] = rows[key].model_copy(update={"text": "newtoken"})
    assert sparse({SECTION: rows}, "newtoken")[0]["chunk_id"] == key
    assert build.cache_info().misses == 3


@pytest.mark.parametrize("file", ["manifest.json", SECTION+".jsonl", FIXED+".jsonl", None])
def test_artifact_guard(tmp_path, file):
    if file:
        shutil.copytree(ROOT/"data/processed", tmp_path, dirs_exist_ok=True)
        (tmp_path/file).write_text("{}")
    with pytest.raises(CheckError):
        artifacts(tmp_path)


def test_filters(local):
    songs = list(rag.catalog().values())
    hits = sparse(local, "Song", top_k=1, language="Telugu", song_id="SONG-015")
    assert hits[0]["title"] == "Life of Ram"
    assert sparse(local, "Song", language="Hindi", song_id="SONG-015") == []
    assert sparse(local, "Song", title="Ik Tara", songs=songs)[0]["song_id"] == "SONG-003"
    assert sparse(local, "Song", title="unknown", songs=songs) == []


def test_rrf(local):
    a, b, c = list(local[SECTION].values())[:3]
    dense = [evidence(a, 1, .9, "dense"), evidence(b, 2, .4, "dense")]
    sparse_hits = [evidence(c, 1, 12, "sparse"), evidence(b, 2, -1, "sparse")]
    out = fuse(dense, sparse_hits)
    assert [h["chunk_id"] for h in out] == [b.chunk_id, a.chunk_id, c.chunk_id]
    assert [h["fused_rank"] for h in out] == [1, 2, 3]
    assert out[0]["score"] == 2/62 and out[0]["bm25_score"] == -1
    assert out[1]["sparse_rank"] is None and out[2]["dense_score"] is None
    assert out[1]["rrf_score"] == out[2]["rrf_score"] == 1/61
    assert fuse([], [], 5) == []
    assert fuse([], sparse_hits, 1, 10)[0]["score"] == 1/11
    assert dense[0]["fused_rank"] is None


@pytest.fixture
def providers(local):
    index = Mock()
    chunks = [c for c in local[SECTION].values() if c.song_id == "SONG-009"]
    index.query.return_value = SimpleNamespace(matches=[
        SimpleNamespace(id=c.chunk_id, metadata=metadata(c), score=.8) for c in chunks])
    service = Mock(model=EMBED, calls=[])
    service.query.return_value = [1.] * 1536
    return index, service


def test_depth_and_baseline(local, providers):
    index, service = providers
    def run(**kwargs):
        return search(index, local, service, "Tere Bina", SECTION, song_id="SONG-009", **kwargs)
    assert run()["retrieval"] == "dense"
    assert index.query.call_args.kwargs["top_k"] == 5
    out = run(retrieval="hybrid", dense_depth=4, sparse_depth=1, top_k=2, rrf_k=8)
    assert index.query.call_args.kwargs["top_k"] == 4
    assert len(out["results"]) == 2 and out["sparse_count"] == 1
    assert out["results"][0]["rrf_score"] == 2/9
    index.query.return_value.matches = []
    assert run(retrieval="hybrid")["results"][0]["dense_rank"] is None


@pytest.mark.parametrize("bad", [dict(rrf_k=0), dict(sparse_depth=-1), dict(dense_depth=True),
                                 dict(retrieval="invalid"), dict(top_k=0)])
def test_validation(local, bad):
    with pytest.raises(CheckError):
        search(None, local, None, "q", SECTION, **bad)


@pytest.mark.parametrize("mode", ["dense", "hybrid", "sparse", "dense_failure", "sparse_failure"])
def test_rag(monkeypatch, providers, mode):
    index, service = providers
    connect = MagicMock()
    connect.return_value.__enter__.return_value = index
    monkeypatch.setattr(rag, "connect", connect)
    monkeypatch.setattr(rag, "load_config", lambda: SimpleNamespace(router_key="fake", base_url="local"))
    monkeypatch.setattr(rag, "check_generation", Mock())
    monkeypatch.setattr(rag.openai, "OpenAI", MagicMock())
    monkeypatch.setattr(rag, "Embeddings", Mock(return_value=service))
    key = "SONG-009:section-100-200:001"
    generate = Mock(return_value=Draft(status="answered", songs=[dict(song_id="SONG-009",
        claims=[dict(aspect="meaning", text="A reading.", evidence=[key])])]))
    monkeypatch.setattr(rag, "generate", generate)
    if mode == "dense_failure":
        index.query.side_effect = RuntimeError("private detail")
    if mode == "sparse_failure":
        monkeypatch.setattr(retrieval, "ranked", Mock(side_effect=RuntimeError("private detail")))
    method = "hybrid" if mode.endswith("failure") else mode
    r = rag.ask(dict(mode="decode", song_id="SONG-009", question="Tere Bina", retrieval=method), live=True)
    if mode.endswith("failure"):
        assert r.status == "service_error" and "private detail" not in r.summary
        assert "retrieval" not in r.metrics and r.metrics["retrieval_status"] == "failed"
        generate.assert_not_called()
        return
    assert r.metrics["retrieval"] == mode and r.citations == "passed"
    assert key in r.included and r.songs[0].claims[0].evidence == [key]
    assert r.songs[0].warnings and r.songs[0].factual_references
    generate.assert_called_once()
    if mode == "sparse":
        connect.assert_not_called()
        service.query.assert_not_called()
        index.query.assert_not_called()
    else:
        service.query.assert_called_once_with("Tere Bina")
        index.query.assert_called_once()
        assert index.query.call_args.kwargs["namespace"] == SECTION
        assert index.query.call_args.kwargs["top_k"] == (10 if mode == "hybrid" else 5)


def test_ui(monkeypatch, local):
    chunk = next(iter(local[SECTION].values()))
    hits = fuse([evidence(chunk, 1, .8, "dense")], [])
    ask = Mock(return_value=Report(metrics={"retrieval": "hybrid"}, summary="Fixture",
                                   retrieved=hits))
    monkeypatch.setattr(rag, "ask", ask)
    app = AppTest.from_file(str(ROOT/"app.py"), default_timeout=10).run()
    assert app.selectbox(key="retrieval").value == "dense"
    app.radio[0].set_value("Discover").run()
    app.text_area[0].input("Hope")
    app.selectbox(key="retrieval").select("hybrid").run()
    ask.assert_not_called()
    app.button(key="submit").click().run()
    app.selectbox(key="retrieval").select("sparse").run()
    app.toggle[0].set_value(True).run()
    assert not app.exception and app.text_area[0].value == "Hope"
    assert any(c.value == "Retrieval used · hybrid" for c in app.caption)
    assert any("RRF 0.016393" in e.label for e in app.expander)
    assert any("Dense cosine · #1 · 0.800000" in c.value for c in app.caption)
    assert any("BM25 · outside candidate list" in c.value for c in app.caption)
    assert ask.call_args.args[0]["retrieval"] == "hybrid"
    ask.assert_called_once()


def test_manifest_config(tmp_path):
    shutil.copytree(ROOT/"data/processed", tmp_path, dirs_exist_ok=True)
    path = tmp_path/"manifest.json"
    doc = json.loads(path.read_bytes())
    doc["strategies"][SECTION]["config"]["maximum"] += 1
    path.write_text(json.dumps(doc))
    with pytest.raises(CheckError, match="configuration"):
        artifacts(tmp_path)


def test_no_lexical_matches_in_hybrid(local, providers):
    index, service = providers
    out = search(index, local, service, "zzyyxx", SECTION, retrieval="hybrid")
    assert out["sparse_count"] == 0 and out["dense_count"] == 3
    assert all(r["sparse_rank"] is None for r in out["results"])
    assert index.query.call_args.kwargs["top_k"] == 10
    index.query.return_value.matches = []
    assert not search(index, local, service, "zzyyxx", SECTION, retrieval="hybrid")["results"]


def test_comparison_cache_miss(monkeypatch, local):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import compare_retrieval as comparison
    monkeypatch.setattr(sys, "argv", ["compare_retrieval.py", "--pinecone"])
    monkeypatch.setattr(comparison, "artifacts", lambda: local)
    service = Mock()
    service.plan.return_value = {"misses": 1}
    monkeypatch.setattr(comparison, "Embeddings", lambda: service)
    connect = Mock()
    monkeypatch.setattr(comparison, "connect", connect)
    with pytest.raises(CheckError, match="cache miss"):
        comparison.run()
    connect.assert_not_called()
    service.query.assert_not_called()


def test_comparison_query_budget(monkeypatch, local, providers, capsys):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import compare_retrieval as comparison
    index, service = providers
    index.query.return_value.matches = []
    comparison.compare(index, local, service, True)
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert len(rows) == index.query.call_count == 10
    assert all(c.kwargs["top_k"] == 10 for c in index.query.call_args_list)
    assert all(r["cache_hit"] and not r["dense"] for r in rows)
    assert len({(r["query"], r["strategy"]) for r in rows}) == 10

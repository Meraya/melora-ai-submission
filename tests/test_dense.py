import shutil
from types import SimpleNamespace as Row
from unittest.mock import Mock

import httpx
import openai
import pytest

from scripts.index_corpus import artifacts
from melora.config import CheckError, ROOT, EMBED
from melora.embeddings import Embeddings, validate
from melora.ingestion import ingest
from melora.chunking import FIXED, SECTION
from melora.retrieval import search
from melora.vector_store import inspect_namespace, metadata, synchronize


def response(input, **kwargs):
    return Row(model="text-embedding-3-small", data=[
        Row(index=i, embedding=[float(i+1)] * 1536) for i in reversed(range(len(input)))])


@pytest.fixture
def service(tmp_path):
    client = Mock()
    client.embeddings.create.side_effect = response
    return Embeddings(client, cache=tmp_path)


@pytest.fixture(scope="module")
def rows():
    return artifacts()


def test_order_batch_cache(service):
    texts = list(map(str, range(17))) + ["1"]
    assert service.plan(texts)["batches"] == [16, 1]
    assert [v[0] for v in service.embed(texts)] == list(range(1, 17)) + [1, 2]
    assert service.query("1")[0] == 2
    assert service.client.embeddings.create.call_count == 2
    assert service.calls[0]["reported_usd"] is None and service.calls[0]["reported_tokens"] is None
    assert service.cached("1 ") is None
    assert Embeddings(model="other", cache=service.cache).cached("1") is None
    service.path("1").write_text("{}")
    with pytest.raises(CheckError, match="Corrupt"):
        service.query("1")


@pytest.mark.parametrize("value", [None, [1], [float("nan")]*1536, [0]*1536, [float("inf")]*1536])
def test_invalid_vectors(value):
    with pytest.raises(CheckError):
        validate(value)


@pytest.mark.parametrize("kind", ["model", "missing", "duplicate", "auth", "timeout", "rate"])
def test_failures(service, kind):
    result = response(["a", "b"])
    call = service.client.embeddings.create
    req = httpx.Request("POST", "https://example.org")
    if kind in ("auth", "rate"):
        cls = openai.AuthenticationError if kind == "auth" else openai.RateLimitError
        call.side_effect = cls("private", response=httpx.Response(
            401 if kind == "auth" else 429, request=req), body=None)
    elif kind == "timeout":
        call.side_effect = openai.APITimeoutError(request=req)
    else:
        if kind == "model":
            result.model = "wrong"
        elif kind == "missing":
            result.data.pop()
        else:
            result.data[0].index = 0
        call.side_effect = None
        call.return_value = result
    with pytest.raises(CheckError) as err:
        service.embed(["a", "b"])
    assert "private" not in str(err.value)
    call.assert_called_once()
    assert service.cached("a") is None


def test_artifacts(tmp_path, rows):
    assert [len(r) for r in rows.values()] == [49, 50]
    shutil.copytree(ROOT/"data/processed", tmp_path/"processed")
    (tmp_path/"processed"/(FIXED+".jsonl")).write_text("")
    with pytest.raises(CheckError, match="fingerprint"):
        artifacts(tmp_path/"processed")


def fake_index():
    index = Mock()
    db = {FIXED: {}, SECTION: {}}
    index.list.side_effect = lambda namespace: [Row(vectors=list(db[namespace].values()))]
    index.fetch.side_effect = lambda namespace, ids: Row(
        vectors={k: db[namespace][k] for k in ids if k in db[namespace]})

    def upsert(namespace, vectors):
        for key, vector, meta in vectors:
            assert key == meta["chunk_id"] and namespace == meta["chunking_strategy"]
            assert all(isinstance(v, (str, int, float)) or
                       isinstance(v, list) and all(isinstance(s, str) for s in v)
                       for v in meta.values())
            db[namespace][key] = Row(id=key, values=vector, metadata=meta)
        return Row(upserted_count=len(vectors))

    index.upsert.side_effect = upsert
    return index, db


def test_sync(service, rows):
    index, db = fake_index()
    synchronize(index, rows, service)
    assert [len(a.kwargs["vectors"]) for a in index.upsert.call_args_list] == [16,16,16,1,16,16,16,2]
    assert all(db[n].keys() == rows[n].keys() for n in rows)
    synchronize(index, rows, service)
    assert index.upsert.call_count == 8 and len(service.calls) == 7
    index.delete.assert_not_called()


@pytest.mark.parametrize("field", ["extra", "content_sha256", "embedding_model", "corpus_sha256"])
def test_conflict(service, rows, field):
    index, db = fake_index()
    c = next(iter(rows[SECTION].values()))
    key = "extra" if field == "extra" else c.chunk_id
    db[SECTION][key] = Row(id=key, metadata=metadata(c) | {field: "wrong"})
    with pytest.raises(CheckError):
        synchronize(index, rows, service)
    index.upsert.assert_not_called()
    service.client.embeddings.create.assert_not_called()


def test_timeout(rows):
    with pytest.raises(CheckError, match="timeout"):
        inspect_namespace(fake_index()[0], FIXED, rows[FIXED], complete=True, attempts=1)


@pytest.mark.parametrize("title", ["Iktara", " ik  Tara "])
def test_search(rows, service, title):
    index = Mock()
    records = [r for r in rows[SECTION].values() if r.song_id == "SONG-003"][:2]
    matches = [Row(id=r.chunk_id, metadata=metadata(r), score=v)
               for r, v in zip(records, [0.1, -0.2])]
    index.query.return_value = Row(matches=matches)
    out = search(index, rows, service, "test", SECTION, title=title, top_k=2,
                 language="Hindi", songs=[p.song for p in ingest()])["results"]
    params = index.query.call_args.kwargs
    assert params["filter"] == {"song_id":{"$eq":"SONG-003"}, "language":{"$eq":"Hindi"}}
    assert params["namespace"] == SECTION and params["top_k"] == 2
    assert [(r["rank"],r["score"]) for r in out] == [(1,0.1),(2,-0.2)]
    assert out[0]["source_fields"] == records[0].source_fields
    assert out[1]["passage"] == records[1].text
    matches[0].metadata["corpus_sha256"] = "wrong"
    with pytest.raises(CheckError):
        search(index, rows, service, "test", SECTION)


def test_empty(rows, service):
    index = Mock()
    index.query.return_value = Row(matches=[])
    assert search(index, rows, service, "test", FIXED, song_id="missing")["results"] == []
    assert search(index, rows, service, "test", FIXED, title="missing")["results"] == []
    index.query.assert_called_once()


def test_reported_cost_and_single_query(service):
    result = response(["question"])
    result.usage = Row(prompt_tokens=3, cost=0.00000006)
    service.client.embeddings.create.side_effect = None
    service.client.embeddings.create.return_value = result
    assert len(service.query("question")) == 1536
    assert service.calls[0]["reported_usd"] == 0.00000006
    assert service.calls[0]["reported_tokens"] == 3
    assert service.calls[0]["inputs"] == 1


def test_lookup_mismatch_and_bad_query(rows, service):
    index = Mock()
    index.query.return_value = Row(matches=[Row(id="unknown", metadata={})])
    with pytest.raises(CheckError):
        search(index, rows, service, "question", FIXED)
    service.query = Mock(return_value=[0.0]*1536)
    with pytest.raises(CheckError):
        search(index, rows, service, "another", FIXED)
    index.query.assert_called_once()

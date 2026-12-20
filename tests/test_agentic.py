"""Compiled StateGraph tests. Every external boundary is mocked."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace as Row
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from melora import agentic as ag, rag
from melora.chunking import SECTION
from melora.retrieval import evidence

D = dict(mode="decode", song_id="SONG-009", question="Explain the emotional meaning of Tere Bina from Guru.")
F = dict(mode="discover", question="Find songs expressing attraction without sounding intensely romantic.")
FACT = "SONG-009:section-100-200:000"
MEAN = "SONG-009:section-100-200:001"
SOFT = "SONG-001:section-100-200:003"
HIGH = "SONG-005:section-100-200:003"


def grade(*ids, enough=True, unsuitable=()):
    items = [dict(chunk_id=k, verdict="suitable", reason="supports_request") for k in ids]
    items += [dict(chunk_id=k, verdict="unsuitable", reason="intensity") for k in unsuitable]
    return dict(judgments=items, sufficient=enough, reason="supported" if enough else "weak_support")


def answer(key=MEAN, aspect="meaning"):
    return dict(status="answered", songs=[dict(song_id=key.split(":")[0], claims=[
        dict(aspect=aspect, text="An editorial reading.", evidence=[key])])])


def reply(data, cost=.001):
    return Row(model=ag.MODEL, choices=[Row(finish_reason="stop", message=Row(content=json.dumps(data)))],
               usage=Row(prompt_tokens=10, completion_tokens=5, cost=cost))


@pytest.fixture(scope="module")
def local():
    return ag.artifacts()


@pytest.fixture
def run(monkeypatch, local):
    monkeypatch.setattr(ag, "artifacts", lambda: local)
    monkeypatch.setattr(ag, "load_config", Mock(side_effect=AssertionError("No configuration")))
    monkeypatch.setattr(ag, "check_price", Mock())
    create = Mock()
    def prepare(flow, req):
        flow.client = Row(chat=Row(completions=Row(create=create)))
        flow.cfg = None
    monkeypatch.setattr(ag.Embeddings, "cached", Mock(return_value=[1.0] * 1536))
    monkeypatch.setattr(ag.Workflow, "prepare", prepare)
    search = Mock()
    monkeypatch.setattr(ag, "search", search)

    def invoke(rounds, outputs, request=D, **options):
        search.side_effect = [dict(results=[evidence(local[SECTION][k], i, .6, "dense")
                                            for i, k in enumerate(keys, 1)], total_s=.01)
                              for keys in rounds]
        create.side_effect = [reply(obj) if isinstance(obj, dict) else obj for obj in outputs]
        result = ag.ask_agentic(request, live=True, **options)
        assert len(result.trace) <= 10 and result.trace[-1]["route"] == "__end__"
        assert all(result.metrics["counts"][k] <= v for k, v in ag.LIMITS.items())
        return result
    invoke.search, invoke.create = search, create
    return invoke


def payload(call):
    return json.loads(call.kwargs["messages"][1]["content"])


def test_direct(run):
    r = run([[MEAN, FACT]], [grade(MEAN, FACT), answer()])
    assert r.status == "answered" and r.citations == "passed"
    assert r.songs[0].factual_references and r.songs[0].warnings
    assert [e["stage"] for e in r.trace] == [
        "validate_request", "retrieve", "grade_evidence", "generate_answer", "validate_citations"]
    assert r.metrics["counts"]["llm"] == run.create.call_count == 2
    assert r.metrics["reported_usd"] == .002 and r.metrics["input_tokens"] == 20
    assert r.metrics["cache_hits"] == 1
    assert run.search.call_args.kwargs["retrieval"] == "hybrid"
    assert run.search.call_args.args[4:6] == (SECTION, 5)


def test_adaptive(run):
    req = D | dict(language="Hindi", intensity="high")
    original = req.copy()
    r = run([[FACT], [MEAN]], [grade(FACT, enough=False), {"terms": ["themes"]},
                               grade(MEAN), answer()], req)
    assert req == original and r.status == "answered"
    assert r.metrics["counts"] == dict(retrieve=2, grade=2, rewrite=1, generate=1, llm=4, embedding=0)
    assert run.search.call_count == 2 and run.create.call_count == 4
    for call in run.search.call_args_list:
        assert call.kwargs["song_id"] == "SONG-009" and call.kwargs["language"] == "Hindi"
    assert run.search.call_args.args[3] == req["question"] + " themes"
    assert r.trace[3]["rewritten"] == run.search.call_args.args[3]
    last = payload(run.create.call_args)
    assert last["request"]["question"] == req["question"] and last["request"]["intensity"] == "high"
    assert [c["chunk_id"] for c in last["passages"]] == r.included == [MEAN]
    assert r.trace[1]["chunks"] == [FACT] and r.trace[4]["chunks"] == [MEAN]


def test_exhaustion(run):
    r = run([[FACT], [FACT]], [grade(FACT), {"terms": ["themes"]}, grade(FACT)])
    assert r.status == "insufficient_evidence" and not r.included
    assert r.metrics["counts"]["generate"] == 0 and run.create.call_count == 3


def test_empty(run):
    r = run([[], []], [{"terms": ["themes"]}])
    assert r.status == "insufficient_evidence" and run.search.call_count == 2
    assert run.create.call_count == 1 and r.metrics["counts"]["grade"] == 0


def test_restraint(run):
    r = run([[HIGH, SOFT]], [grade(SOFT, unsuitable=[HIGH]), answer(SOFT, "fit")], F)
    assert r.status == "answered" and r.included == [SOFT]
    assert HIGH in r.omitted and HIGH not in str(payload(run.create.call_args))
    assert payload(run.create.call_args_list[0])["evidence"][0]["intensity"] == "high"


def test_explicit_filters(run):
    r = run([[HIGH, SOFT]], [grade(SOFT), answer(SOFT, "fit")], F | dict(intensity="moderate"))
    assert HIGH not in str(payload(run.create.call_args_list[0]))
    assert r.status == "answered" and r.omitted[HIGH] == "metadata conflict"


@pytest.mark.parametrize("change,status", [
    (dict(song_id="SONG-999"), "out_of_corpus"), (dict(language="Telugu"), "insufficient_evidence"),
    (dict(intensity="subtle"), "insufficient_evidence"), (dict(question=" "), "invalid_request")])
def test_stop_before_provider(run, change, status):
    r = run([], [], D | change)
    assert r.status == status and not run.create.called and not run.search.called


@pytest.mark.parametrize("invalid", [grade(FACT), grade(MEAN, MEAN), grade(), {"unexpected": True}])
def test_invalid_grader(run, invalid):
    r = run([[MEAN]], [invalid])
    assert r.status == "validation_failed" and not r.songs and run.create.call_count == 1


@pytest.mark.parametrize("terms", [[], ["meaning"], ["Telugu"], ["Taylor Swift"], ["high"], [" "], "themes"])
def test_rewrite_guard(run, terms):
    r = run([[FACT]], [grade(FACT), dict(terms=terms)])
    assert r.status in ("insufficient_evidence", "validation_failed")
    assert run.search.call_count == 1 and run.create.call_count == 2


def test_failure(run):
    r = run([[MEAN]], [RuntimeError("sensitive")])
    assert r.status == "service_error" and "sensitive" not in r.model_dump_json()
    assert run.create.call_count == 1 and r.metrics["reported_usd"] is None


def test_bad_citation(run):
    r = run([[MEAN]], [grade(MEAN), answer(FACT)])
    assert r.status == "validation_failed" and r.citations == "failed" and not r.songs
    assert run.create.call_count == 2


def test_unknown_cost(run):
    r = run([[MEAN]], [reply(grade(MEAN), None), answer()])
    assert r.status == "answered" and r.metrics["reported_usd"] is None


def test_count(run):
    r = run([[SOFT], [SOFT]], [grade(SOFT), dict(terms=["interest"]), grade(SOFT)],
            F | dict(question="Find two songs about attraction"))
    assert r.status == "insufficient_evidence" and "2 recommendations" in r.summary
    assert r.metrics["counts"]["generate"] == 0


def test_context_limit(run):
    r = run([[MEAN], [MEAN]], [grade(MEAN), dict(terms=["themes"]), grade(MEAN)],
            settings=ag.Settings(context_tokens=1))
    assert not r.included and not r.songs and r.metrics["counts"]["generate"] == 0


def test_dispatch():
    r = rag.ask(F | dict(pipeline="agentic"))
    assert r.status == "dry_run" and r.metrics["requested_retrieval"] == "hybrid"
    assert len(r.trace) == 1
    normal = rag.ask(F | dict(pipeline="traditional"))
    assert normal.metrics["requested_retrieval"] == "dense" and not hasattr(normal, "trace")


def test_ui(monkeypatch, run):
    result = run([[SOFT]], [grade(SOFT), answer(SOFT, "fit")], F)
    ask = Mock(return_value=result)
    monkeypatch.setattr(rag, "ask", ask)
    app = AppTest.from_file(str(ROOT/"app.py"), default_timeout=10).run()
    app.radio[0].set_value("Discover").run()
    app.text_area[0].input(F["question"])
    app.selectbox(key="pipeline").select("agentic").run()
    assert app.selectbox(key="agent_retrieval").value == "hybrid"
    app.selectbox(key="agent_retrieval").select("sparse").run()
    ask.assert_not_called()
    app.button(key="submit").click().run()
    app.selectbox(key="pipeline").select("traditional").run()
    app.toggle[0].set_value(True).run()
    assert not app.exception and app.text_area[0].value == F["question"]
    assert any(e.label == "Agent execution trace" for e in app.expander)
    assert app.session_state.latest.trace == result.trace
    assert ask.call_args.args[0]["pipeline"] == "agentic" and ask.call_args.args[0]["retrieval"] == "sparse"
    ask.assert_called_once()


def test_cache_only_miss(run, monkeypatch):
    monkeypatch.setattr(ag.Embeddings, "cached", Mock(return_value=None))
    r = run([], [], cache_only=True)
    assert r.status == "service_error" and r.metrics["cache_misses"] == 1
    assert r.metrics["counts"]["embedding"] == 0 and not run.search.called
    ag.check_price.assert_not_called()


def test_live_boundaries_mocked(monkeypatch, local, tmp_path):
    """Run real hybrid retrieval, cache, grading and generation with mock SDKs."""
    from contextlib import nullcontext
    from melora.vector_store import metadata
    service = ag.Embeddings(cache=tmp_path)
    monkeypatch.setattr(ag, "Embeddings", lambda: service)
    cfg = Row(router_key="private-fixture", base_url="offline")
    monkeypatch.setattr(ag, "load_config", lambda: cfg)
    monkeypatch.setattr(ag, "check_generation", Mock())
    monkeypatch.setattr(ag, "check_price", Mock())
    idx = Mock()
    idx.query.return_value = Row(matches=[Row(id=key, metadata=metadata(local[SECTION][key]), score=.8)
                                          for key in (FACT, MEAN)])
    monkeypatch.setattr(ag, "connect", lambda config: nullcontext(idx))
    client = Mock()
    sdk = Mock(return_value=nullcontext(client))
    monkeypatch.setattr(ag.openai, "OpenAI", sdk)
    client.embeddings.create.return_value = Row(model=service.model, usage=Row(total_tokens=10, cost=.0001),
                                               data=[Row(index=0, embedding=[1.] * 1536)])
    def complete(**kwargs):
        name = kwargs["response_format"]["json_schema"]["name"]
        assert kwargs["extra_body"]["provider"]["allow_fallbacks"] is False
        if name == "Grade":
            hits = json.loads(kwargs["messages"][1]["content"])["evidence"]
            return reply(grade(*(h["chunk_id"] for h in hits), enough=idx.query.call_count == 2))
        return reply({"terms": ["themes"]} if name == "Rewrite" else answer())
    client.chat.completions.create.side_effect = complete
    r = rag.ask(D | dict(pipeline="agentic"), live=True)
    assert r.status == "answered" and "private-fixture" not in r.model_dump_json()
    assert r.metrics["counts"] == dict(retrieve=2, grade=2, rewrite=1, generate=1, embedding=2, llm=4)
    assert idx.query.call_count == client.embeddings.create.call_count == 2
    assert client.chat.completions.create.call_count == 4 and sdk.call_args.kwargs["max_retries"] == 0
    assert r.metrics["reported_usd"] == pytest.approx(.0042)
    assert r.metrics["cache_misses"] == 2 and r.metrics["cache_hits"] == 0
    assert r.trace[1]["embedding"]["reported_tokens"] == 10


@pytest.mark.parametrize("kind", list(ag.LIMITS))
def test_budget_guard(kind):
    state = {"counts": dict.fromkeys(ag.LIMITS, 0)}
    state["counts"][kind] = ag.LIMITS[kind]
    with pytest.raises(ag.CheckError):
        ag.consume(state, "generate" if kind == "llm" else kind)


def test_malformed_generation(run):
    r = run([[MEAN]], [grade(MEAN), {"status": "answered"}])
    assert r.status == "validation_failed" and not r.songs
    assert r.metrics["counts"]["generate"] == 1


def test_two_recommendations(run):
    first, second = answer(SOFT, "fit"), answer(HIGH, "fit")
    first["songs"].extend(second["songs"])
    r = run([[SOFT, HIGH]], [grade(SOFT, HIGH), first],
            F | dict(question="Suggest two songs about affection"))
    assert r.status == "answered" and len(r.songs) == 2


def test_sparse_no_embedding(run, monkeypatch):
    cache = Mock(side_effect=AssertionError("No embeddings"))
    monkeypatch.setattr(ag.Embeddings, "cached", cache)
    r = run([[MEAN]], [grade(MEAN), answer()], D | dict(retrieval="sparse"))
    assert r.status == "answered" and r.metrics["retrieval"] == "sparse"
    cache.assert_not_called()


def test_no_expansion_of_exclusion(run):
    r = run([[]], [], F | dict(question="A track without heartbreak or grief"))
    assert r.status == "insufficient_evidence" and run.search.call_count == 1
    run.create.assert_not_called()


def test_reject_count_over_cap(run):
    r = run([], [], F | dict(question="Suggest four tracks"))
    assert r.status == "invalid_request" and not run.search.called


def test_sparse_fixed_dry_run():
    r = rag.ask(F | dict(pipeline="agentic", strategy="fixed-150-30", retrieval="sparse"))
    assert r.status == "dry_run" and r.metrics["requested_retrieval"] == "sparse"
    assert r.metrics["strategy"] == "fixed-150-30"


def test_insufficient_generation(run):
    r = run([[MEAN]], [grade(MEAN), dict(status="insufficient_evidence", songs=[])])
    assert r.status == "insufficient_evidence" and not r.songs
    assert r.metrics["counts"]["generate"] == 1 and r.trace[-1]["stage"] == "abstain"

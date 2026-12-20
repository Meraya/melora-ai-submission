"""Independent arithmetic examples and provider-isolated runner checks."""
from decimal import Decimal
import json
from pathlib import Path
import sys
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"), str(ROOT/"scripts")]
import evaluate as runner
from melora import evaluation as ev
from melora import evaluation_providers as providers
from melora.evaluation_metrics import aggregate, latency, parse_reviews, retrieval, score, worksheet
from melora.rag import catalog
from melora.vector_store import artifacts


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    deny=Mock(side_effect=AssertionError("No network"))
    monkeypatch.setattr(providers,"SDK",deny)
    monkeypatch.setattr(providers,"connect",deny)
    monkeypatch.setattr(providers,"load_config",deny)
    monkeypatch.setattr("requests.sessions.Session.request",deny)
    yield
    deny.assert_not_called()


@pytest.fixture(scope="module")
def rows():
    return ev.questions()


def test_dataset(rows):
    assert len(rows)==20 and sum(q.answerable for q in rows)==18
    assert len({q.review_status for q in rows})==1
    assert sum(q.origin=="explored" for q in rows)==7
    assert len({q.id for q in rows})==20


@pytest.mark.parametrize("change", [
    {"id":"Q02"}, {"alternatives":["SONG-555"]}, {"unsuitable":["SONG-009"]},
    {"expected":"out_of_corpus"}, {"fields":["artists"]}, {"language":"English"},
    {"relevant":[]}, {"mode":"discover"}, {"extra":True}, {"review_status":"invalid"}])
def test_bad_labels(tmp_path,change):
    raw=json.loads(ev.DATA.read_bytes())
    raw[0].update(change)
    path=tmp_path/"q.json"
    path.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        ev.questions(path)


def test_maps(rows):
    profiles={p.song.song_id:p for p in ev.ingest()}
    for strategy, chunks in artifacts().items():
        for q in rows:
            mapped=ev.evidence_map(q,chunks,profiles)
            assert bool(mapped)==q.answerable
            assert all(chunks[k].section!="facts" and chunks[k].song_id in q.positives for k in mapped)
    assert "SONG-009:section-100-200:000" not in ev.evidence_map(rows[0],chunks,profiles)


def test_balanced_isolation(rows):
    jobs=list(ev.schedule(rows,"ABCD"))
    assert len(jobs)==80
    assert [e for _,e in jobs[:8]]==list("ABCDBCDA")
    assert all(sum(e==x for _,e in jobs[::4])==5 for x in "ABCD")
    rows[0].request("A")["top_k"]=1
    assert rows[0].request("A")["top_k"]==5
    assert rows[0].request("C")["pipeline"]=="traditional"
    assert rows[0].request("D")["pipeline"]=="agentic"


def test_recall():
    labels={"a:1","a:2","b:1"}
    r=retrieval(["a:1","a:1","a:2","x:1","c:1","b:1"],labels,{"a","b"})
    assert r["hit"]==1 and r["recall"]==2/3 and r["song_recall"]==.5
    r=retrieval(["a:facts"],labels,{"a","b"})
    assert r["hit"]==0 and r["song_hit"]==1
    assert retrieval([],set(range(10)),{"a"})["ceiling"]==.5


def test_percentiles():
    assert latency(list(range(20,0,-1)))==dict(mean=10.5,median=10.5,p95=19,maximum=20)
    assert latency([7])["p95"]==7 and latency([]) is None


def test_empty():
    m=aggregate([])
    for k in ("final_hit_pct","relevance_pct","faithfulness_pct","citation_pct","abstention_pct",
              "suitability_pct","usd","latency"):
        assert m[k] is None


def record(status="answered"):
    answered=status=="answered"
    songs=[dict(song_id="SONG-001",claims=[{}]*4)] if answered else []
    return dict(key="Q07-D",experiment="D",seconds=2,validation="passed" if answered else None,
                references=[True,True] if answered else [],claim_refs=[True] if answered else [],
                report=dict(status=status,songs=songs,summary="fixture",included=[],citations="passed"),
                calls=[],rounds=[])


def test_review_denominators(rows):
    ratings={"Q07-D":{"answer":1,"song-0":"suitable","claim-0-0":"supported","claim-0-1":"contradicted",
                       "claim-0-2":"unsupported","claim-0-3":"unverifiable"}}
    a=score(record(),rows[6],{"a"},catalog(),ratings)
    b=score(record("service_error"),rows[6],{"a"},catalog(),{})
    c=score(record("out_of_corpus"),rows[18],{},catalog(),{})
    d=score(record("service_error"),rows[19],{},catalog(),{})
    m=aggregate([a,b,c,d])
    assert m["eligible"]==2 and m["controls"]==2 and m["abstention_pct"]==50
    assert m["provider_failure"]==2 and m["incorrect_abstention"]==0
    assert m["faithfulness_pct"]==pytest.approx(100/3) and m["assessable"]==3
    assert m["relevance_pct"]==25 and m["suitability_pct"]==100
    assert m["reference_pct"]==100 and m["final_hit_pct"]==0


def test_pending_and_suppression(rows):
    a=score(record(),rows[6],{"a"},catalog(),{})
    bad=record("validation_failed") | dict(validation="failed", references=[False], claim_refs=[False])
    b=score(bad,rows[6],{"a"},catalog(),{})
    m=aggregate([a,b])
    assert m["suppressed"]==1 and m["citation_pct"]==50 and m["claim_reference_pct"]==50
    assert m["reference_pct"]==pytest.approx(200/3)
    assert m["faithfulness_pct"] is None and m["relevance_pct"] is None
    assert m["suitability_pct"] is None


def test_cost(rows):
    r=record()
    r["calls"]=[dict(kind="grade",usd=.001,input=10,output=5),dict(kind="search",units=2)]
    a=score(r,rows[6],{"a"},catalog(),{})
    assert aggregate([a])["mean_usd"]==.001 and a["read_units"]==2
    r["calls"].append(dict(kind="generate",usd=None))
    b=score(r,rows[6],{"a"},catalog(),{})
    assert aggregate([a,b])["usd"] is None and aggregate([a,b])["missing_cost"]==1
    assert b["input_tokens"] is None


def test_violations_and_abstention(rows):
    r=record()
    r["report"]["songs"][0]["song_id"]="SONG-005"
    a=score(r,rows[12],{"x"},catalog(),{})
    assert a["suitability"]==["unsuitable"] and a["violations"]
    assert score(record("insufficient_evidence"),rows[12],{"x"},catalog(),{})["incorrect_abstention"]


def test_rounds_separate(rows):
    r=record()
    def rnd(key):
        return dict(hits=[dict(chunk_id=key)],cache_hit=True)
    r["rounds"]=[rnd("x"),rnd("SONG-001:1")]
    data=score(r,rows[6],{"SONG-001:1"},catalog(),{})
    assert not data["initial"]["hit"] and data["final"]["hit"] and not data["selected"]["hit"]
    assert data["recovered"]


def test_plan_and_budget(rows):
    p=ev.plan(rows,"ABCD")
    assert p["pairs"]==80 and p["chat_calls"]==126
    assert p["limits"]==dict(search=93,grade=36,rewrite=18,generate=72,embedding=18)
    assert Decimal(p["max_usd"])<Decimal(".75")
    ledger=providers.Ledger(p,".01")
    ledger.reserve("grade",Decimal(".0052"))
    with pytest.raises(ValueError):
        ledger.reserve("generate",Decimal(".0052"))
    assert ledger.blocked
    with pytest.raises(ValueError):
        providers.Ledger(p,".76")


def test_cap_persisted(rows):
    p=ev.plan(rows[:1],"A")
    ledger=providers.Ledger(p,".75",[{"kind":"search","reserved":"0"}])
    with pytest.raises(ValueError):
        ledger.reserve("search",Decimal(0))


def test_dry_and_gate(tmp_path,monkeypatch):
    run=Mock(side_effect=AssertionError)
    monkeypatch.setattr(runner.Observer,"run",run)
    runner.execute(runner.parse([]),tmp_path)
    with pytest.raises(ValueError):
        runner.execute(runner.parse("--mode live --run live --approved-sha256 abc --budget .75".split()),tmp_path)
    assert not list(tmp_path.iterdir())
    run.assert_not_called()


def test_resume(tmp_path,monkeypatch):
    args="--mode fixture --run test --questions Q01 Q19 --experiments AD".split()
    runner.execute(runner.parse(args),tmp_path)
    folder=tmp_path/"fixture/test"
    assert len(list((folder/"raw").glob("*.json")))==4
    assert runner.read(folder/"metrics.json")["groups"]["D"]["correct_control"]==1
    with pytest.raises(ValueError):
        runner.execute(runner.parse(args),tmp_path)
    run=Mock(side_effect=AssertionError)
    monkeypatch.setattr(runner.Observer,"run",run)
    runner.execute(runner.parse(args+["--resume"]),tmp_path)
    runner.execute(runner.parse(args+["--summarize"]),tmp_path)
    run.assert_not_called()
    items=runner.read(folder/"worksheet.json")
    first=items[0] | dict(score="2")
    assert parse_reviews([first],items)[first["key"]]["answer"]==2
    with pytest.raises(ValueError):
        parse_reviews([first,first],items)
    with pytest.raises(ValueError):
        parse_reviews([first | dict(score="4")],items)


def test_fail_closed_marker(tmp_path):
    path=tmp_path/"pair.json"
    with pytest.raises(RuntimeError):
        runner.reserve_file(path,Mock(side_effect=RuntimeError))
    with pytest.raises(FileExistsError):
        runner.reserve_file(path,Mock(side_effect=AssertionError))


def test_partial_resume(tmp_path,monkeypatch):
    args="--mode fixture --run partial --questions Q01 Q19 --experiments A".split()
    original=runner.Observer.run
    def fail(observer):
        result=original(observer)
        result.status="service_error"
        result.songs=[]
        return result
    monkeypatch.setattr(runner.Observer,"run",fail)
    runner.execute(runner.parse(args),tmp_path)
    folder=tmp_path/"fixture/partial"
    assert runner.read(folder/"metrics.json")["completed"]==1
    first=(folder/"raw/Q01-A.json").read_bytes()
    monkeypatch.setattr(runner.Observer,"run",original)
    runner.execute(runner.parse(args+["--resume"]),tmp_path)
    assert (folder/"raw/Q01-A.json").read_bytes()==first
    assert runner.read(folder/"metrics.json")["completed"]==2


def test_review_import(tmp_path):
    args="--mode fixture --run graded --questions Q07 --experiments B".split()
    runner.execute(runner.parse(args),tmp_path)
    folder=tmp_path/"fixture/graded"
    items=runner.read(folder/"worksheet.json")
    for item in items:
        item["score"]=item["choices"][0]
    runner.dump(folder/"rated.json",items)
    runner.execute(runner.parse(args+["--summarize","--reviews",str(folder/"rated.json")]),tmp_path)
    m=runner.read(folder/"metrics.json")["groups"]["B"]
    assert m["relevance_pct"]==0 and m["faithfulness_pct"]==100
    assert m["suitability_pct"]==100 and m["answers"]==1
    with pytest.raises(ValueError):
        parse_reviews([items[0] | dict(record_sha256="wrong")],items)


def test_shared_batch(monkeypatch,rows):
    from contextlib import nullcontext
    from types import SimpleNamespace as Row
    p=ev.plan(rows,"ABCD")
    p.update(missing=["A","B"],preparation_tokens=2)
    ledger=providers.Ledger(p,".75")
    service=Mock()
    service.embeddings.create.return_value=Row(model=providers.EMBED,usage=Row(cost=.00000004,total_tokens=2),
        data=[Row(index=i,embedding=[1.0]*1536) for i in range(2)])
    monkeypatch.setattr(providers,"SDK",lambda **kw:nullcontext(service))
    monkeypatch.setattr(providers,"load_config",lambda:Row(embedding=providers.EMBED,router_key="",base_url=""))
    monkeypatch.setattr(providers,"check_price",Mock())
    monkeypatch.setattr(ev.Embeddings,"cached",lambda *args:None)
    monkeypatch.setattr(ev.Embeddings,"save",Mock())
    result=providers.prepare(p,ledger)
    assert result[0]["input"]==2 and result[0]["usd"]==.00000004
    assert service.embeddings.create.call_count==1

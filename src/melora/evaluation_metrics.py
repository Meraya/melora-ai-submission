"""Deterministic metrics. A blank human judgment is never an implicit pass."""
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from statistics import mean, median

from .evaluation import require


def ratio(n, d):
    return 100*n/d if d else None


def latency(values):
    if not values:
        return None
    times = sorted(values)
    return dict(mean=mean(times), median=median(times), p95=times[ceil(.95*len(times))-1], maximum=max(times))


def retrieval(ids, relevant, songs):
    keys = set(ids[:5])
    found = {k.split(":")[0] for k in keys}
    return dict(hit=int(bool(keys & relevant)), song_hit=int(bool(found & songs)),
                recall=len(keys & relevant)/len(relevant), song_recall=len(found & songs)/len(songs),
                ceiling=min(1,5/len(relevant)))


def complete_sum(values):
    return None if None in values else sum(values)


def score(record, q, mapped, catalog, reviews):
    report = record["report"]
    calls, rounds = record["calls"], record["rounds"]
    status = report["status"]
    answered = bool(report["songs"]) and status in ("answered","partial_evidence")
    abstained = status in ("insufficient_evidence","out_of_corpus")
    key = record["key"]
    judgments = reviews.get(key,{})
    counts = Counter(c["kind"] for c in calls)
    paid = [c for c in calls if c["kind"] != "search"]
    chat = [c for c in paid if c["kind"] != "embedding"]
    out = dict(key=key, experiment=record["experiment"], origin=q.origin, category=q.category,
               answerable=q.answerable, status=status, answered=answered,
               reason=None if answered else report["summary"], seconds=record["seconds"],
               incorrect_abstention=q.answerable and abstained, control_answer=not q.answerable and answered,
               correct_control=not q.answerable and status==q.expected and not report["songs"],
               unexpected_calls=(len(calls) if q.expected=="out_of_corpus" else
                                 len(paid)+max(0,counts["search"]-1)) if not q.answerable else 0,
               usd=complete_sum([c.get("usd") for c in paid]),
               input_tokens=complete_sum([c.get("input") for c in chat]),
               output_tokens=complete_sum([c.get("output") for c in chat]),
               embedding_tokens=complete_sum([c.get("input") for c in paid if c["kind"]=="embedding"]),
               read_units=complete_sum([c.get("units") for c in calls if c["kind"]=="search"]),
               hits=sum(r["cache_hit"] for r in rounds), misses=sum(not r["cache_hit"] for r in rounds),
               rounds=len(rounds), grades=counts["grade"], rewrites=counts["rewrite"],
               generations=counts["generate"], embeddings=counts["embedding"], searches=counts["search"],
               valid_claim_refs=sum(record["claim_refs"]), invalid_claim_refs=record["claim_refs"].count(False),
               valid_refs=sum(record["references"]), invalid_refs=record["references"].count(False),
               suppressed=record["validation"]=="failed", valid_response=answered and report["citations"]=="passed",
               validation_failure=status=="validation_failed", provider_failure=status=="service_error")
    trace=report.get("trace",[])
    out.update(direct=any(e["stage"]=="generate_answer" for e in trace) and len(rounds)==1,
               rewritten=len(rounds)==2, recovered=len(rounds)==2 and answered,
               exhausted=len(rounds)==2 and abstained,
               accepted=sum(len(e["selected"]) for e in trace if "selected" in e),
               rejected=sum(len(e["omitted"]) for e in trace if "omitted" in e))
    if q.answerable:
        ids = [[h["chunk_id"] for h in r["hits"]] for r in rounds] or [[]]
        for label, selected in (("initial",ids[0]),("final",ids[-1]),("selected",report["included"])):
            out[label] = retrieval(selected,set(mapped),q.positives)
        out["relevance"] = judgments.get("answer") if answered else 0
    claims, suitability, violations = [], [], []
    for i,s in enumerate(report["songs"]):
        song = catalog[s["song_id"]]
        problems = []
        if q.language and song.language!=q.language:
            problems.append("language")
        if q.song_id and song.song_id!=q.song_id:
            problems.append("song")
        if q.intensity and song.emotional_intensity!=q.intensity:
            problems.append("intensity")
        if song.song_id in q.unsuitable:
            problems.append("unsuitable")
        violations.extend(song.song_id+" "+p for p in problems)
        if q.mode=="discover" and q.answerable:
            suitability.append("unsuitable" if problems else judgments.get(f"song-{i}"))
        for j,_ in enumerate(s["claims"]):
            claims.append(judgments.get(f"claim-{i}-{j}"))
    for rnd in rounds:
        for h in rnd["hits"]:
            if (q.language and h["language"] != q.language) or (q.song_id and q.song_id != h["song_id"]):
                violations.append(h["chunk_id"]+" retrieval filter")
    out.update(claims=claims,suitability=suitability,violations=violations)
    return out


def aggregate(rows):
    eligible = [r for r in rows if r["answerable"]]
    controls = [r for r in rows if not r["answerable"]]
    answers = [r for r in rows if r["answered"]]
    totals = {k:sum(r[k] for r in rows) for k in (
        "incorrect_abstention","control_answer","correct_control","unexpected_calls","valid_refs",
        "valid_claim_refs","invalid_claim_refs","invalid_refs","suppressed","valid_response","provider_failure","validation_failure",
        "direct","rewritten","recovered","exhausted","accepted","rejected","rounds","grades",
        "rewrites","generations","embeddings","searches","hits","misses")}
    for k in ("usd","input_tokens","output_tokens","embedding_tokens","read_units"):
        totals[k] = complete_sum([r[k] for r in rows]) if rows else None
    resolved = [r for r in rows if r["usd"] is not None]
    claims = Counter(x for r in rows for x in r["claims"])
    suits = Counter(x for r in rows for x in r["suitability"])
    assessable = sum(claims[k] for k in ("supported","unsupported","contradicted"))
    rated = [r["relevance"] for r in eligible if r["relevance"] is not None]
    judged = suits["suitable"]+suits["unsuitable"]
    answered_cost = complete_sum([r["usd"] for r in answers])
    totals.update(completed=len(rows),eligible=len(eligible),controls=len(controls),answers=len(answers),
        violation_count=sum(len(r["violations"]) for r in rows),
        latency=latency([r["seconds"] for r in eligible]), control_latency=latency([r["seconds"] for r in controls]),
        all_latency=latency([r["seconds"] for r in rows]),
        known_usd=sum(r["usd"] for r in resolved) if resolved else None, missing_cost=len(rows)-len(resolved),
        mean_usd=totals["usd"]/len(rows) if totals["usd"] is not None else None,
        mean_answered_usd=answered_cost/len(answers) if answers and answered_cost is not None else None,
        abstention_pct=ratio(totals["correct_control"],len(controls)),
        claim_reference_pct=ratio(totals["valid_claim_refs"],totals["valid_claim_refs"]+totals["invalid_claim_refs"]),
        reference_pct=ratio(totals["valid_refs"],totals["valid_refs"]+totals["invalid_refs"]),
        citation_pct=ratio(totals["valid_response"],len(answers)+totals["suppressed"]),
        claims_pending=claims[None], assessable=assessable, supported=claims["supported"],
        unsupported=claims["unsupported"],contradicted=claims["contradicted"],unverifiable=claims["unverifiable"],
        faithfulness_pct=ratio(claims["supported"],assessable) if not claims[None] else None,
        relevance_pending=len(eligible)-len(rated),
        relevance_pct=ratio(sum(rated),2*len(eligible)) if len(rated)==len(eligible) else None,
        suitable=suits["suitable"],unsuitable=suits["unsuitable"],ambiguous=suits["ambiguous"],
        recommendations_assessed=judged,suitability_pending=suits[None],
        suitability_pct=ratio(suits["suitable"],judged) if not suits[None] else None)
    for stage in ("initial","final","selected"):
        for metric in ("hit","song_hit","recall","song_recall","ceiling"):
            value = sum(r[stage][metric] for r in eligible)
            totals[f"{stage}_{metric}_pct"] = ratio(value,len(eligible))
            if metric.endswith("hit"):
                totals[f"{stage}_{metric}_count"] = value
    return totals


CHOICES = dict(answer=["0","1","2"], claim=["supported","unsupported","contradicted","unverifiable"],
               song=["suitable","unsuitable","ambiguous"])


def worksheet(record,q):
    report=record["report"]
    evidence={h["chunk_id"]:h["passage"] for h in report["retrieved"] if h["chunk_id"] in report["included"]}
    fingerprint=sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()
    base=dict(run=record["run"],mode=record["mode"],record_sha256=fingerprint,
              key=record["key"],question=q.question, filters=record["request"],
              reference=q.reference, rubric=q.rubric, unsuitable=q.unsuitable, required_fields=q.fields,
              evidence=evidence, notes="", score="")
    if report["songs"] and q.answerable:
        yield base | dict(item="answer",text=report["songs"],choices=CHOICES["answer"])
    for i,s in enumerate(report["songs"]):
        if q.mode=="discover" and q.answerable:
            yield base | dict(item=f"song-{i}",text=s,choices=CHOICES["song"])
        for j,c in enumerate(s["claims"]):
            yield base | dict(item=f"claim-{i}-{j}",text=dict(song=s["title"],**c),choices=CHOICES["claim"])


def parse_reviews(entries, template):
    valid={(r["run"],r["key"],r["item"]):r for r in template}
    result={}
    for row in entries:
        target=valid.pop((row["run"],row["key"],row["item"]),None)
        require(target is not None and row["record_sha256"]==target["record_sha256"],
                "Unknown, stale or repeated review")
        score=row["score"]
        if score=="":
            continue
        require(score in target["choices"],"Invalid rating")
        result.setdefault(row["key"],{})[row["item"]]=int(score) if row["item"]=="answer" else score
    return result

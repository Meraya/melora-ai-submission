"""Offline plan by default. Live evaluation requires approved labels and a pinned budget."""
import argparse
import csv
from hashlib import sha256
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from melora import evaluation as ev
from melora.config import ROOT, EMBED
from melora.evaluation_metrics import aggregate, score, worksheet, parse_reviews
from melora.evaluation_providers import Ledger, Observer, prepare
from melora.generation import MODEL
from melora.rag_models import Settings
from melora.vector_store import artifacts, EXPECTED, CORPUS_HASH

BASE = ROOT/".cache/evaluation"


def dump(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    os.replace(tmp,path)


def read(path):
    return json.loads(path.read_text())


def digest(data):
    return sha256(data).hexdigest()


def source():
    files = sorted((ROOT/"src/melora").rglob("*.py")) + [Path(__file__), ROOT/"uv.lock"]
    return digest(b"".join(p.read_bytes() for p in files))


def reserve_file(path, action):
    # Leave the marker after a crash. An unknown billing outcome must never auto-replay.
    marker=path.with_suffix(".started")
    marker.touch(exist_ok=False)
    result=action()
    dump(path,result)
    return result


def export(folder, manifest, records, questions, maps, catalog, review_path):
    template=[item for r in records for item in worksheet(r, questions[r["id"]])]
    reviews=parse_reviews(read(review_path),template) if review_path else {}
    if not review_path or review_path.resolve() != (folder/"worksheet.json").resolve():
        dump(folder/"worksheet.json",template)
    scores=[score(r,questions[r["id"]],maps[r["id"]][r["request"]["strategy"]],catalog,reviews)
            for r in records]
    dump(folder/"scores.json",scores)
    metrics={}
    for exp in manifest["experiments"]:
        group=[r for r in scores if r["experiment"]==exp]
        for field in ("category","origin"):
            for value in sorted({r[field] for r in group}):
                metrics[f"{exp}/{field}/{value}"]=aggregate([r for r in group if r[field]==value])
        metrics[exp]=aggregate(group)
    mode=manifest["mode"]
    shared=read(folder/"preparation.json")
    prep=ev.Decimal(str(shared[0]["usd"])) if shared and shared[0]["usd"] is not None else (
        None if shared or mode=="fixture" else ev.Decimal(0))
    cost=[r["usd"] for r in scores]
    total=None if prep is None or None in cost else prep+sum(ev.Decimal(str(v)) for v in cost)
    def paired(field):
        values={(r["key"].split("-")[0],r["experiment"]):r[field] for r in scores}
        delta=[v-values[q,"C"] for (q,e),v in values.items() if e=="D" and v is not None
               and values.get((q,"C")) is not None]
        return dict(pairs=len(delta),mean=sum(delta)/len(delta) if delta else None)
    dump(folder/"metrics.json",dict(mode=mode,planned=len(manifest["order"]),completed=len(scores),
         groups=metrics,paired_D_minus_C={k:paired(k) for k in ("seconds","usd")},
         shared_preparation_usd=float(prep) if prep is not None else None,
         total_usd=float(total) if total is not None else None,
         project_usd=float(ev.PRIOR+total) if total is not None else None))
    chart=[]
    for label,data in metrics.items():
        line=dict(mode=mode,group=label)
        for k,v in data.items():
            if k.endswith("latency"):
                line.update({k+"_"+field:(v or {}).get(field) for field in ("mean","median","p95","maximum")})
            else:
                line[k]=v
        chart.append(line)
    with (folder/"comparison.csv").open("w", newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=chart[0].keys())
        writer.writeheader()
        writer.writerows(chart)
    lines=[f"# {mode.upper()} · {len(scores)} of {len(manifest['order'])} records",
           "Offline fixtures only. Exclude from formal results." if mode=="fixture" else "Live measurements.",
           "", "| Experiment | Completed | Hits / eligible | Answerable P95 s | USD |",
           "| --- | ---: | ---: | ---: | ---: |"]
    for exp in manifest["experiments"]:
        m=metrics[exp]
        lines.append(f"| {exp} | {m['completed']} | {m['final_hit_count']} / {m['eligible']} | "
                     f"{(m['latency'] or {}).get('p95','—')} | {m['usd'] if m['usd'] is not None else '—'} |")
    (folder/"summary.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


def execute(args, base=BASE):
    all_rows=ev.questions()
    rows=[q for q in all_rows if not args.questions or q.id in args.questions]
    exps="".join(k for k in ev.EXPERIMENTS if k in args.experiments)
    ev.require(exps and len(exps)==len(args.experiments) and
               (not args.questions or len(args.questions)==len(rows)), "Invalid selection")
    local=artifacts()
    profiles={p.song.song_id:p for p in ev.ingest()}
    maps={q.id:{n:ev.evidence_map(q,c,profiles) for n,c in local.items()} for q in rows}
    dataset=digest(ev.DATA.read_bytes())
    order=list(ev.schedule(rows,exps))
    plan=ev.plan(rows,exps)
    ev.require(not args.reviews or args.summarize,"Reviews require offline summarization")
    if args.mode=="plan":
        print(json.dumps(dict(dataset=dataset,approved=all(q.review_status=="approved" for q in all_rows),
                              experiments=exps,order=[q.id+"-"+e for q,e in order],**plan),indent=2))
        return
    ev.require(args.run and re.fullmatch("[a-zA-Z0-9_-]+",args.run),"Specify a safe run name")
    if args.mode=="live":
        ev.require(args.summarize or (all(q.review_status=="approved" for q in all_rows) and dataset==args.approved_sha256
                   and args.budget), "Live execution requires approval, matching SHA-256 and budget")
    folder=base/args.mode/args.run
    raw=folder/"raw"
    raw.mkdir(parents=True,exist_ok=True)
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    context=dict(run=args.run,mode=args.mode,dataset=dataset,source=source(),corpus=CORPUS_HASH,
                 model=MODEL,embedding=EMBED,settings=Settings().model_dump())
    identity=dict(**context,experiments=exps,order=[q.id+"-"+e for q,e in order],
                  budget=args.budget if args.mode=="live" else ".75")
    path=folder/"run_manifest.json"
    if path.exists():
        manifest=read(path)
        if args.summarize:
            identity["budget"]=manifest["budget"]
        ev.require(all(manifest[k]==v for k,v in identity.items() if not (args.summarize and k=="source")), "Resume mismatch")
        ev.require(args.resume or args.summarize,"Existing run. Use --resume or --summarize")
    else:
        ev.require(not args.resume and not args.summarize,"No existing run")
        manifest=dict(**identity,git=head,plan=plan,artifacts=EXPECTED)
        if args.mode=="live":
            ev.require(ev.Decimal(plan["max_usd"]) <= ev.Decimal(args.budget) <= ev.Decimal(".75"),
                       "Budget outside authorized range")
            # One owner for each live question/configuration, even across run names.
            registry=base/"live"/"reservations"/dataset
            registry.mkdir(parents=True,exist_ok=True)
            markers=[registry/pair for pair in identity["order"]]
            ev.require(not any(marker.exists() for marker in markers),"Duplicate live pair")
            for marker in markers:
                with marker.open("x") as f:
                    f.write(args.run)
        reserve_file(path, lambda:manifest)
        dump(folder/"mapping.json",maps)
    jobs=[(q,e,raw/f"{q.id}-{e}.json") for q,e in order]
    prepared=folder/"preparation.json"
    if not prepared.exists():
        ev.require(not args.summarize and plan==manifest["plan"],"Preparation state changed")
        def batch():
            if args.mode=="fixture":
                return []
            return prepare(plan, Ledger(plan,args.budget))
        reserve_file(prepared,batch)
    existing=[]
    for q,e,p in jobs:
        if p.exists():
            rec=read(p)
            ev.require(rec["key"]==p.stem and rec["request"]==q.request(e)
                       and all(rec[k]==manifest[k] for k in context), "Incompatible saved record")
            existing.append(rec)
    prior=read(prepared)+[call for r in existing for call in r["calls"]]
    ledger=Ledger(manifest["plan"],manifest["budget"],prior)
    if not args.summarize:
        if args.mode=="live":
            ev.require(not ev.plan(rows,exps)["missing"], "Missing shared original embedding")
        for pos,(q,e,p) in enumerate(jobs,1):
            if p.exists():
                continue
            def evaluate():
                observer=Observer(q.request(e),ledger,local,args.mode=="fixture",not q.answerable)
                start=perf_counter()
                report=observer.run()
                seconds=perf_counter()-start
                return dict(**context,key=p.stem,id=q.id,experiment=e,position=pos,request=q.request(e),
                            seconds=seconds,report=report.model_dump(),rounds=observer.rounds,
                            calls=observer.calls,validation=observer.validation,references=observer.references,
                            claim_refs=observer.claim_refs)
            record=reserve_file(p,evaluate)
            if ledger.blocked or record["report"]["status"]=="service_error":
                print("Stopped after",p.stem,"for operational review")
                break
    export(folder,manifest,[read(p) for _,_,p in jobs if p.exists()],{q.id:q for q in rows},maps,
           {k:p.song for k,p in profiles.items()},args.reviews)


def parse(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=["plan","fixture","live"],default="plan")
    parser.add_argument("--questions",nargs="+")
    parser.add_argument("--experiments",default="ABCD")
    parser.add_argument("--run")
    parser.add_argument("--budget")
    parser.add_argument("--approved-sha256")
    parser.add_argument("--reviews",type=Path)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--resume",action="store_true")
    group.add_argument("--summarize",action="store_true")
    return parser.parse_args(argv)


if __name__=="__main__":
    logging.disable(logging.CRITICAL)
    try:
        execute(parse())
    except FileExistsError:
        sys.exit("Unresolved execution marker. Inspect the run before further requests.")
    except Exception as exc:
        sys.exit(f"Evaluation stopped ({type(exc).__name__}). Check labels, run identity, approval and limits.")

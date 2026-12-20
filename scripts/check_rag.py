"""Fixed Step 7 cases. Local planning only unless explicitly authorized."""
import argparse
import json

from search_corpus import SMOKE
from melora.chunking import FIXED, SECTION
from melora.config import ROOT, CheckError
from melora.context_builder import assemble
from melora.embeddings import Embeddings
from melora.generation import estimate
from melora.prompts import messages
from melora.rag import ask
from melora.rag_models import Request, Report, Settings
from melora.vector_store import artifacts


def cases():
    for n, i in enumerate([1,0,2,3,4],1):
        q,filters=SMOKE[i]
        yield n,dict(mode="decode" if n==1 else "discover", question=q, strategy=SECTION, **filters)
    yield 6,dict(mode="decode",question="What does this song mean?",title="Unknown recording")
    yield 7,dict(mode="discover",question=SMOKE[0][0],language="English",song_id="SONG-009")
    for n, i in [(1,1),(4,3)]:
        q,filters=SMOKE[i]
        yield n,dict(mode="decode" if n==1 else "discover",question=q,strategy=FIXED,**filters)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",action="store_true")
    live=parser.parse_args().live
    settings=Settings()
    service=Embeddings()
    local=artifacts()
    if not live:
        recorded=list(map(json.loads,(ROOT/".cache/step6-results.jsonl").read_text().splitlines()))
    spent=0
    calls=0
    for number,data in cases():
        req=Request(**data)
        if number!=6 and service.cached(req.question) is None:
            raise CheckError("Missing cache entry. No embedding request permitted.")
        if not live:
            if number in (6,7):
                continue
            row=next(r for r in recorded if r["query"]==req.question and r["strategy"]==req.strategy)
            report=Report(retrieved=row["results"])
            passages,_=assemble(report,local[req.strategy],settings.context_tokens)
            print(number,req.strategy,estimate(messages(req,passages)))
            continue
        if spent + 0.0052 > 0.05 or calls>=7:
            raise CheckError("Stopped at the reviewed budget.")
        report=ask(data,live=True,cache_only=True)
        m=report.metrics
        if "generation_s" in m:
            calls+=1
            spent+=m["reported_usd"] if m["reported_usd"] is not None else 0.0052
        print(json.dumps(dict(case=number,request=data,report=report.model_dump()),ensure_ascii=False),flush=True)
        if report.status=="service_error":
            break


if __name__=="__main__":
    main()

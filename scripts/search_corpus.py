"""Dense, local sparse or hybrid search. Uncached questions require explicit --live."""
from contextlib import ExitStack
import argparse
import json

import openai

from index_corpus import guarded
from melora.embeddings import Embeddings, check_price
from melora.vector_store import EXPECTED, artifacts, connect
from melora.config import CheckError, load_config
from melora.corpus import load_corpus
from melora.ingestion import CORPUS
from melora.retrieval import search, add_options, RetrievalOptions

SMOKE = [
    ("Find songs about unspoken affection and tentative romantic interest.", {}),
    ("Explain the emotional meaning of Tere Bina from Guru.", {"song_id": "SONG-009"}),
    ("Find Telugu songs about peaceful independence and self-discovery.", {"language": "Telugu"}),
    ("Find songs expressing attraction without sounding intensely romantic.", {}),
    ("Find music about accepting heartbreak and emotional separation.", {}),
]


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?")
    parser.add_argument("--strategy", choices=list(EXPECTED), default="section-100-200")
    parser.add_argument("--language", choices=["English", "Hindi", "Telugu"])
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--song-id")
    parser.add_argument("--title")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    add_options(parser)
    args = parser.parse_args()
    options = RetrievalOptions(**{k: getattr(args, k) for k in RetrievalOptions.model_fields})
    if not 1 <= args.top_k <= 10000:
        parser.error("Invalid top-k.")
    if args.smoke:
        if args.query or args.title or args.language or args.song_id or args.top_k != 5:
            parser.error("Smoke queries use predefined filters and top five.")
        jobs = [(q, n, opt) for q, opt in SMOKE for n in EXPECTED]
        jobs.append((SMOKE[0][0], args.strategy, dict(language="English", song_id="SONG-009")))
    elif args.query:
        jobs = [(args.query, args.strategy, dict(language=args.language, song_id=args.song_id,
                                                title=args.title, top_k=args.top_k))]
    else:
        parser.error("Provide query text or --smoke.")
    local = artifacts()
    songs = load_corpus(CORPUS, mode="approved")
    with ExitStack() as stack:
        index = service = None
        if options.retrieval != "sparse":
            cfg = load_config()
            service = Embeddings()
            if service.plan([job[0] for job in jobs])["misses"]:
                if not args.live:
                    raise CheckError("Uncached query. Authorize with --live after reviewing cost.")
                check_price(cfg)
                service.client = stack.enter_context(openai.OpenAI(
                    api_key=cfg.router_key, base_url=cfg.base_url, timeout=30, max_retries=0))
            index = stack.enter_context(connect(cfg))
        for query, name, filters in jobs:
            report = search(index, local, service, query, name, songs=songs, **filters, **options.model_dump())
            if args.json:
                print(json.dumps(report, ensure_ascii=False), flush=True)
            else:
                print({k: v for k, v in report.items() if k != "results"})
                if not report["results"]:
                    print("No matching results.")
                for r in report["results"]:
                    print(r["rank"], r["score"], r["chunk_id"], r["title"], r["language"],
                          r["section"], r["source_fields"], r["warnings"])
                    print(r["passage"])


if __name__ == "__main__":
    guarded(run)

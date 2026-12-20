"""Default offline. --inspect and --verify are read-only. --live writes missing IDs."""
import argparse
import json
import logging
import sys
from pathlib import Path

import openai

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from melora.config import CheckError, load_config, load_index_settings
from melora.embeddings import CAP, Embeddings, check_price
from melora.vector_store import EXPECTED, artifacts, connect, inspect_namespace, synchronize


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strategy", choices=["both", *EXPECTED], default="both")
    parser.add_argument("--batch-size", type=int, default=16)
    group = parser.add_mutually_exclusive_group()
    for mode in ("inspect", "verify", "live"):
        group.add_argument("--" + mode, action="store_true")
    args = parser.parse_args()
    rows = artifacts()
    if args.strategy != "both":
        rows = {args.strategy: rows[args.strategy]}
    service = Embeddings(batch_size=args.batch_size)
    plan = service.plan([c.text for group in rows.values() for c in group.values()])
    print(json.dumps(dict(index=vars(load_index_settings()), model=service.model,
                          targets={n: len(v) for n, v in rows.items()}, cache=plan)), flush=True)
    if not (args.inspect or args.verify or args.live):
        return
    cfg = load_config()
    with connect(cfg) as index:
        if not args.live:
            for n, local in rows.items():
                print(n, len(inspect_namespace(index, n, local, complete=args.verify)), "verified")
            return
        if plan["estimated_usd"] > CAP:
            raise CheckError("Budget exceeded.")
        if plan["misses"]:
            check_price(cfg)
        with openai.OpenAI(api_key=cfg.router_key, base_url=cfg.base_url,
                           timeout=30, max_retries=0) as client:
            service.client = client
            try:
                synchronize(index, rows, service, lambda msg: print(msg, flush=True))
            finally:
                print(json.dumps(dict(hits=service.hits, misses=service.misses, calls=service.calls)))


def guarded(fn):
    logging.disable(logging.CRITICAL)
    try:
        fn()
    except CheckError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        sys.exit(f"Stopped: {type(exc).__name__}, status {getattr(exc, 'status_code', None)}. "
                 "Check artifacts, cache and namespace state before continuing.")


if __name__ == "__main__":
    guarded(run)

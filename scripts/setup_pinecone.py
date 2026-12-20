"""Verify the approved Pinecone index. Writes require explicit flags."""
import argparse
import logging
import math
import sys
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4

from pinecone import Pinecone, RetryConfig, ServerlessSpec

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from melora.config import CheckError, load_config, load_index_settings

NS = "melora-smoke-test"


def wait_for(check, description, timeout=45):
    deadline = monotonic() + timeout
    while True:
        result = check()
        if result:
            return result
        if monotonic() >= deadline:
            raise CheckError(f"Timed out waiting for {description}.")
        sleep(1)


def ensure_index(pc, settings, create=False, timeout=120):
    if settings.name not in pc.list_indexes().names():
        if not create:
            raise CheckError("Index absent. Creation requires --create.")
        pc.create_index(name=settings.name, vector_type="dense",
                        dimension=settings.dimension, metric=settings.metric,
                        spec=ServerlessSpec(cloud=settings.cloud, region=settings.region),
                        timeout=-1)
        print("Creation accepted.")
    else:
        print("Existing index found.")

    def ready():
        info = pc.describe_index(settings.name)
        placement = info.spec.serverless
        if placement is None:
            raise CheckError("Expected serverless deployment.")
        actual = dict(name=info.name, dimension=info.dimension, metric=info.metric,
                      cloud=placement.cloud, region=placement.region,
                      vector_type=info.vector_type)
        for key, expected in {**vars(settings), "vector_type": "dense"}.items():
            if actual[key] != expected:
                raise CheckError(f"Index {key} mismatch: expected {expected}, got {actual[key]}.")
        if info.status.ready:
            print("Ready, serverless", actual)
            return info

    return wait_for(ready, "index readiness", timeout)


def smoke(index, dimension):
    if dimension != 1536:
        raise CheckError("Synthetic test requires 1536 dimensions.")
    run = uuid4().hex
    cases = [("exact", 1.0, 0.0), ("near", 0.8, 0.6), ("orthogonal", 0.0, 1.0)]
    vectors = [(f"{run}-{label}", [x, y] + [0.0] * (dimension - 2),
                {"run": run, "label": label, "synthetic": True}) for label, x, y in cases]
    ids = [row[0] for row in vectors]

    def fetch():
        return index.fetch(ids=ids, namespace=NS).vectors

    def query():
        return index.query(namespace=NS, vector=vectors[0][1], top_k=3,
                           include_metadata=True, filter={"run": {"$eq": run}}).matches

    if fetch():
        raise CheckError("Unexpected ID collision. No records changed.")
    print("Synthetic run", run, flush=True)
    try:
        response = index.upsert(vectors=vectors, namespace=NS)
        if response.upserted_count != 3:
            raise CheckError("Expected three upserts.")
        wait_for(lambda: set(fetch()) == set(ids), "three fetchable IDs")
        print("Upserted and fetched three synthetic records.")
        matches = wait_for(lambda: (m if len(m := query()) == 3 else None), "search visibility")
        for match, (key, values, metadata) in zip(matches, vectors, strict=True):
            if (match.id != key or match.metadata != metadata
                    or not math.isclose(match.score, values[0], abs_tol=0.001)):
                raise CheckError("Unexpected synthetic rank, ID, metadata or score.")
            print(match.id, match.score, match.metadata)
    finally:
        index.delete(ids=ids, namespace=NS)
        wait_for(lambda: not fetch() and not query(), "cleanup by fetch and search")
        print("Cleanup verified by fetch and search.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        settings = load_index_settings()
        with Pinecone(api_key=load_config().pinecone_key, timeout=15,
                      retry_config=RetryConfig(max_retries=0)) as pc:
            info = ensure_index(pc, settings, args.create)
            if args.smoke:
                with pc.index(host=info.host) as index:
                    smoke(index, info.dimension)
    except CheckError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        code = getattr(exc, "status_code", None)
        sys.exit(f"Pinecone operation failed ({type(exc).__name__}, status {code}). "
                 "Check state before retrying. If a run ID was printed, verify cleanup.")


if __name__ == "__main__":
    main()

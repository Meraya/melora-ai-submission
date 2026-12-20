"""Compare three rankings from one candidate pair. Default is local exact cosine."""
import argparse
from contextlib import nullcontext
import json
from math import hypot, sumprod
from types import SimpleNamespace

from search_corpus import SMOKE, guarded
from melora.config import CheckError, load_config
from melora.embeddings import Embeddings
from melora.retrieval import search
from melora.vector_store import artifacts, connect, metadata


class LocalCosine:
    """Offline comparison only. Use the checked document vectors already on disk."""
    def __init__(self, local, cache):
        self.rows = local
        self.vectors = {}
        for rows in local.values():
            for key, chunk in rows.items():
                vector = cache.cached(chunk.text)
                if vector is None:
                    raise CheckError("Document cache miss. Stopped.")
                self.vectors[key] = vector

    def query(self, *, namespace, vector, filter, top_k, include_metadata):
        hits = []
        norm = hypot(*vector)
        for key, chunk in self.rows[namespace].items():
            if any(getattr(chunk, k) != v["$eq"] for k, v in (filter or {}).items()):
                continue
            doc = self.vectors[key]
            score = sumprod(vector, doc) / (norm * hypot(*doc))
            hits.append(SimpleNamespace(id=key, score=score, metadata=metadata(chunk)))
        hits.sort(key=lambda h: (-h.score, h.id))
        return SimpleNamespace(matches=hits[:top_k])


def compare(index, local, cache, remote):
    for number, (query, filters) in enumerate(SMOKE, 1):
        for strategy in local:
            data = search(index, local, cache, query, strategy, retrieval="hybrid",
                          candidates=True, **filters)
            if not remote:
                data["local_cosine_s"] = data.pop("pinecone_s")
            data["backend"] = "pinecone" if remote else "local_exact"
            data["case"] = number
            data["hybrid"] = data.pop("results")
            data["unique_songs_top5"] = {}
            for branch in ("dense", "sparse", "hybrid"):
                hits = data[branch]
                if len({r["chunk_id"] for r in hits}) != len(hits) or any(
                    r[k] != v for r in hits for k, v in filters.items()
                ):
                    raise CheckError("Duplicate or filter violation.")
                data["unique_songs_top5"][branch] = len({r["song_id"] for r in hits[:5]})
                for row in hits:
                    del row["passage"]
            data["overlap"] = len({r["chunk_id"] for r in data["dense"]} &
                                  {r["chunk_id"] for r in data["sparse"]})
            print(json.dumps(data, ensure_ascii=False), flush=True)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinecone", action="store_true", help="Ten read-only searches")
    remote = parser.parse_args().pinecone
    local = artifacts()
    cache = Embeddings()
    if cache.plan([q for q, _ in SMOKE])["misses"]:
        raise CheckError("Query cache miss. Stopped before retrieval.")
    with (connect(load_config()) if remote else nullcontext(LocalCosine(local, cache))) as index:
        compare(index, local, cache, remote)


if __name__ == "__main__":
    guarded(run)

"""Dense, BM25 and equal-weight reciprocal rank fusion over verified chunks."""
from time import perf_counter

from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from .config import CheckError, EMBED
from .corpus import identity_key
from .embeddings import validate
from .sparse_retrieval import ranked
from .vector_store import check_record


class RetrievalOptions(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    retrieval: Literal["dense", "sparse", "hybrid"] = "dense"
    dense_depth: int = Field(default=10, ge=1, le=100)
    sparse_depth: int = Field(default=10, ge=1, le=100)
    rrf_k: int = Field(default=60, ge=1, le=10000)


def add_options(parser):
    parser.add_argument("--retrieval", choices=["dense", "sparse", "hybrid"], default="dense")
    parser.add_argument("--dense-depth", type=int, default=10)
    parser.add_argument("--sparse-depth", type=int, default=10)
    parser.add_argument("--rrf-k", type=int, default=60)


class Result(BaseModel):
    rank: int
    chunk_id: str
    song_id: str
    title: str
    language: str
    section: str
    score: float
    passage: str
    source_ids: list[str]
    source_fields: list[str]
    interpretation_provenance: str | None
    warnings: list[str]
    dense_rank: int | None = None
    dense_score: float | None = None
    sparse_rank: int | None = None
    bm25_score: float | None = None
    fused_rank: int | None = None
    rrf_score: float | None = None


def evidence(chunk, rank, score, branch):
    extra = dict(dense_rank=rank, dense_score=score) if branch == "dense" else dict(
        sparse_rank=rank, bm25_score=score)
    return Result(rank=rank, score=score, passage=chunk.text, **extra,
                  **chunk.model_dump(include={"song_id", "chunk_id", "title", "language",
                                              "section", "source_ids", "source_fields",
                                              "interpretation_provenance", "warnings"})).model_dump()


def fuse(dense, sparse, top_k=5, rrf_k=60):
    merged = {}
    for branch, hits in (("dense", dense), ("sparse", sparse)):
        for hit in hits:
            row = merged.setdefault(hit["chunk_id"], hit.copy())
            for field in (("dense_rank", "dense_score") if branch == "dense"
                          else ("sparse_rank", "bm25_score")):
                row[field] = hit[field]
    for row in merged.values():
        row["score"] = row["rrf_score"] = sum(
            1 / (rrf_k + rank) for rank in (row["dense_rank"], row["sparse_rank"])
            if rank is not None)
    ordered = sorted(merged.values(), key=lambda r: (-r["score"], r["chunk_id"]))
    return [row | dict(rank=i, fused_rank=i) for i, row in enumerate(ordered[:top_k], 1)]


def search(index, local, service, query, strategy, top_k=5, language=None,
           song_id=None, title=None, songs=(), *, candidates=False, **settings):
    start = perf_counter()
    try:
        opts = RetrievalOptions(**settings)
    except ValueError as exc:
        raise CheckError("Invalid retrieval mode, candidate depth or RRF constant.") from exc
    method = opts.retrieval
    if type(top_k) is not int or not 1 <= top_k <= 10000 or strategy not in local:
        raise CheckError("Invalid top_k or strategy.")
    rows = local[strategy]
    if title is not None:
        ids = {s.song_id for s in songs if identity_key(title) in
               {identity_key(t) for t in [s.title, *s.aliases]}}
        if len(ids) > 1:
            raise CheckError("Ambiguous title. Use song ID.")
        if not ids or (song_id and song_id not in ids):
            return dict(results=[], reason="No exact title match", total_s=perf_counter()-start)
        song_id = ids.pop()
    filters = {k: {"$eq": v} for k, v in (("language", language), ("song_id", song_id))
               if v is not None}
    report = dict(query=query, strategy=strategy, filters=filters, retrieval=method, usage=[])
    hybrid = method == "hybrid"
    dense, sparse = [], []
    if method != "sparse":
        if service.model != EMBED:
            raise CheckError("Invalid model.")
        before = len(service.calls)
        vector = validate(service.query(query))
        middle = perf_counter()
        response = index.query(namespace=strategy, vector=vector,
                               top_k=opts.dense_depth if hybrid else top_k,
                               filter=filters or None, include_metadata=True)
        end = perf_counter()
        for rank, match in enumerate(response.matches, 1):
            c = check_record(match, rows)
            if any(getattr(c, k) != v["$eq"] for k, v in filters.items()):
                raise CheckError("Returned record violates filter.")
            dense.append(evidence(c, rank, match.score, "dense"))
        report.update(embedding_s=middle-start, pinecone_s=end-middle,
                      usage=service.calls[before:], cache_hit=len(service.calls) == before,
                      dense_s=perf_counter()-start)
    if method != "dense":
        begin = perf_counter()
        matches = ranked(rows, strategy, query, filters, opts.sparse_depth if hybrid else top_k)
        sparse = [evidence(rows[key], i, score, "sparse")
                  for i, (key, score) in enumerate(matches, 1)]
        report["sparse_s"] = perf_counter()-begin
    if hybrid:
        begin = perf_counter()
        results = fuse(dense, sparse, top_k, opts.rrf_k)
        report.update(fusion_s=perf_counter()-begin, dense_count=len(dense), sparse_count=len(sparse),
                      **opts.model_dump())
    else:
        results = dense if method == "dense" else sparse
    if candidates:
        report.update(dense=dense, sparse=sparse)
    return dict(report, results=results, total_s=perf_counter()-start)

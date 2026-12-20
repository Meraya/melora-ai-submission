"""Pinned Step 5 input and insert-only Pinecone synchronization."""
import json
import time
from contextlib import contextmanager
from itertools import batched

from pinecone import Pinecone, RetryConfig

from .chunking import FIXED, SECTION, LIMITS, OVERLAP, TARGET, TOKENIZER, Chunk, chunk_song
from .config import EMBED, ROOT, CheckError, load_index_settings
from .embeddings import digest, validate
from .ingestion import CORPUS, ingest

CORPUS_HASH = "4a58b672f3e1eccde5ac8cd06f755fa300713d883247b9a377ef8564baa09de9"
EXPECTED = {
    FIXED: (49, 6455, "3f5be2b8705f38ebf72a18e23c1d5840f4b7f94ebecbe2ba5c3a4e1c8e3fa8ef"),
    SECTION: (50, 5443, "1ba3f84869d266088de3e3434efb21efb5301d7c4fe4f2e6aab697b53af5aecf"),
}


def artifacts(directory=ROOT / "data/processed"):
    try:
        return _verified_artifacts(directory)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise CheckError("Missing or incompatible processed chunks or manifest.") from exc


def _verified_artifacts(directory):
    profiles = ingest()
    manifest = json.loads((directory / "manifest.json").read_bytes())
    if manifest["records"] != len(profiles) or manifest["tokenizer"] != TOKENIZER:
        raise CheckError("Manifest record count or tokenizer mismatch.")
    if not digest(CORPUS.read_bytes()) == manifest["corpus_sha256"] == CORPUS_HASH:
        raise CheckError("Corpus fingerprint mismatch.")
    if manifest["sources"] != {p.song.song_id: [s.model_dump(mode="json") for s in p.song.sources]
                               for p in profiles} or manifest["warnings"] != {
            p.song.song_id: list(p.warnings) for p in profiles if p.warnings}:
        raise CheckError("Manifest provenance mismatch.")
    result = {}
    for name, (size, tokens, checksum) in EXPECTED.items():
        raw = (directory / (name + ".jsonl")).read_bytes()
        stats = manifest["strategies"][name]
        if stats["config"] != {"maximum": LIMITS[name], "overlap": OVERLAP if name == FIXED else 0,
                               "short_below": TARGET, "prefix": "Song: <title> followed by newline"}:
            raise CheckError(f"{name} chunking configuration mismatch.")
        if not digest(raw) == stats["sha256"] == checksum:
            raise CheckError(f"{name} artifact fingerprint mismatch.")
        rows = [Chunk.model_validate_json(line) for line in raw.splitlines()]
        result[name] = {c.chunk_id: c for c in rows}
        if (rows != [c for p in profiles for c in chunk_song(p, name)]
                or not len(result[name]) == stats["chunks"] == size
                or not sum(c.token_count for c in rows) == stats["tokens"] == tokens):
            raise CheckError(f"{name} content mismatch.")
    return result


def metadata(c):
    data = c.model_dump(exclude_none=True, exclude={"source_fields", "short_reason"})
    data.update(corpus_sha256=CORPUS_HASH, embedding_model=EMBED,
                content_sha256=digest(c.text.encode()))
    return {k: v for k, v in data.items() if v != []}


def check_record(record, local):
    c = local.get(record.id)
    if c is None or record.metadata != metadata(c):
        raise CheckError("Unexpected ID or incompatible stored metadata. Stopped.")
    return c


@contextmanager
def connect(cfg):
    settings = load_index_settings()
    with Pinecone(api_key=cfg.pinecone_key, timeout=15,
                  retry_config=RetryConfig(max_retries=0)) as pc:
        for _ in range(10):
            info = pc.describe_index(settings.name)
            spec = info.spec.serverless
            if not spec or (info.name, info.vector_type, info.dimension, info.metric,
                            spec.cloud, spec.region) != (
                    settings.name, "dense", settings.dimension, settings.metric,
                    settings.cloud, settings.region):
                raise CheckError("Incompatible Pinecone index.")
            if info.status.ready:
                with pc.index(host=info.host) as index:
                    yield index
                return
            time.sleep(1)
        raise CheckError("Index readiness timeout.")


def inspect_namespace(index, name, local, complete=False, attempts=10, required=None):
    if name not in EXPECTED or any(c.chunking_strategy != name for c in local.values()):
        raise CheckError("Unexpected namespace.")
    for attempt in range(attempts):
        ids = {v.id for page in index.list(namespace=name) for v in page.vectors}
        if ids - local.keys():
            raise CheckError(f"{name}: unexpected records. Stopped.")
        records = index.fetch(ids=list(local), namespace=name).vectors
        for record in records.values():
            check_record(record, local)
            validate(record.values)
        if (ids == records.keys() and (not complete or ids == local.keys())
                and (required is None or required <= ids)):
            return ids
        if attempt + 1 < attempts:
            time.sleep(1)
    raise CheckError(f"{name}: listing/fetch consistency timeout.")


def synchronize(index, selected, service, progress=print):
    if service.model != EMBED:
        raise CheckError("Model mismatch.")
    existing = {n: inspect_namespace(index, n, rows) for n, rows in selected.items()}
    missing = [c for n, rows in selected.items() for c in rows.values()
               if c.chunk_id not in existing[n]]
    vectors = dict(zip((c.chunk_id for c in missing),
                       service.embed([c.text for c in missing]), strict=True))
    for n, rows in selected.items():
        pending = [key for key in rows if key not in existing[n]]
        for group in batched(pending, 16):
            # Pinecone upsert is unconditional. Recheck before each batch.
            if inspect_namespace(index, n, rows, required=existing[n]) != existing[n]:
                raise CheckError("Namespace changed during indexing.")
            payload = [(key, validate(vectors[key]), metadata(rows[key])) for key in group]
            result = index.upsert(vectors=payload, namespace=n)
            progress(f"{n} acknowledged {result.upserted_count}/{len(group)}")
            if result.upserted_count != len(group):
                raise CheckError("Partial upsert. Verify before resuming.")
            existing[n].update(group)
        verified = inspect_namespace(index, n, rows, complete=True)
        progress(f"{n} verified {len(verified)} IDs, vectors and metadata")

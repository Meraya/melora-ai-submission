"""Build deterministic, local JSONL files and a manifest for the selected run."""
import argparse
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from melora.chunking import FIXED, LIMITS, OVERLAP, TARGET, TOKENIZER, chunk_song, count
from melora.ingestion import CORPUS, ingest


def build(output: Path, strategy="both", corpus=CORPUS):
    profiles = ingest(corpus)
    baseline = sum(count(p.prefix + p.body) for p in profiles)
    manifest = {
        "corpus_sha256": sha256(corpus.read_bytes()).hexdigest(),
        "records": len(profiles), "tokenizer": TOKENIZER,
        "single_copy_tokens": baseline,
        "warnings": {p.song.song_id: p.warnings for p in profiles if p.warnings},
        "sources": {p.song.song_id: [s.model_dump(mode="json") for s in p.song.sources]
                    for p in profiles},
        "strategies": {},
    }
    files = {}
    for name in (LIMITS if strategy == "both" else [strategy]):
        chunks = []
        covered = []
        for p in profiles:
            end = 0
            parts = []
            for c in chunk_song(p, name):
                chunks.append(c)
                part = c.text.removeprefix(p.prefix)
                if part != p.body[c.body_start:c.body_end]:
                    raise ValueError(f"Text mismatch in {c.chunk_id}")
                parts.append(part[end-c.body_start:])
                end = c.body_end
            if "".join(parts) != p.body:
                raise ValueError(f"Incomplete content for {p.song.song_id}")
            covered.append(p.song.song_id)
        sizes = [c.token_count for c in chunks]
        duplicates = len(chunks) - len({c.chunk_id for c in chunks})
        empty = sum(not c.text.strip() for c in chunks)
        if duplicates or empty:
            raise ValueError("Duplicate or empty chunks")
        short = {c.chunk_id: [c.token_count, c.short_reason] for c in chunks if c.short_reason}
        data = "".join(c.model_dump_json() + "\n" for c in chunks).encode()
        files[name + ".jsonl"] = data
        manifest["strategies"][name] = {
            "sha256": sha256(data).hexdigest(),
            "config": {"maximum": LIMITS[name], "overlap": OVERLAP if name == FIXED else 0,
                       "short_below": TARGET, "prefix": "Song: <title> followed by newline"},
            "chunks": len(chunks), "tokens": sum(sizes), "min": min(sizes), "max": max(sizes),
            "mean": mean(sizes), "median": median(sizes),
            "overlap_tokens": sum(c.overlap_tokens for c in chunks),
            "net_overhead": sum(sizes) - baseline,
            "by_language": dict(Counter(c.language for c in chunks)),
            "by_song": dict(Counter(c.song_id for c in chunks)),
            "by_section": dict(Counter(c.section for c in chunks)),
            "short_count": len(short), "short_chunks": short,
            "duplicate_ids": duplicates, "empty_chunks": empty, "reconstructed": covered,
        }
    files["manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
    output.mkdir(parents=True, exist_ok=True)
    for filename in files:
        target = output / filename
        if target.is_symlink() or (target.exists() and target.samefile(corpus)):
            raise ValueError("Refusing to overwrite a link or corpus")
    for filename, data in files.items():
        (output / filename).write_bytes(data)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strategy", choices=["both", *LIMITS], default="both")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/processed")
    args = parser.parse_args()
    report = build(args.output_dir, args.strategy)
    for name, stats in report["strategies"].items():
        print(name, stats["chunks"], "chunks,", stats["tokens"], "local tokens")
    print("Details:", args.output_dir / "manifest.json")

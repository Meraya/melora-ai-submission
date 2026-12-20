"""Validate offline by default. --live can spend OpenRouter credits."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from melora.rag import ask
from melora.retrieval import add_options


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["decode", "discover"])
    parser.add_argument("question")
    for field in ("title", "song-id", "language", "intensity"):
        parser.add_argument("--" + field)
    parser.add_argument("--strategy", default="section-100-200")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--pipeline", choices=["traditional", "agentic"], default="traditional")
    add_options(parser)
    parser.set_defaults(retrieval=None)
    args = vars(parser.parse_args())
    live, structured = args.pop("live"), args.pop("json")
    if args["retrieval"] is None:
        args.pop("retrieval")
    report = ask(args, live=live)
    if structured:
        print(report.model_dump_json())
    else:
        print(report.status, report.summary)
        for song in report.songs:
            print(song.title, song.language, song.warnings)
            for claim in song.claims:
                print(claim.aspect, claim.text, claim.evidence)
            for ref in song.factual_references:
                print(ref.field, ref.source_id, ref.url)
        print("Citation checks", report.citations, json.dumps(report.metrics))
        if hasattr(report, "trace"):
            print("Agent execution", json.dumps(report.trace, ensure_ascii=False))
    return int(report.status in {"invalid_request", "service_error", "validation_failed"})


if __name__ == "__main__":
    sys.exit(main())

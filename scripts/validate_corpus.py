"""Validate a local JSON file without contacting external services."""
import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from melora.corpus import load_corpus, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=ROOT / "data/songs.json")
    parser.add_argument("--mode", choices=("draft", "approved"), required=True)
    args = parser.parse_args()
    try:
        songs = load_corpus(args.path, mode=args.mode)
    except ValidationError as exc:
        for error in exc.errors(include_input=False):
            print(error["loc"], error["msg"], file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"{args.mode} validation passed. Factual review remains a human decision.")
    print(json.dumps(summary(songs), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

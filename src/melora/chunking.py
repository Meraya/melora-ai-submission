"""Unicode-safe windows over the same song text, measured with cl100k_base."""
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

import tiktoken
from pydantic import BaseModel, ConfigDict

from .corpus import Language
from .ingestion import GROUPS, Profile

FIXED = "fixed-150-30"
SECTION = "section-100-200"
TOKENIZER = "cl100k_base"
LIMITS = {FIXED: 150, SECTION: 200}
OVERLAP = 30
TARGET = 100


@lru_cache(maxsize=1)
def encoding():
    cache = Path(__file__).resolve().parents[2] / ".cache/tiktoken"
    os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(cache))
    return tiktoken.get_encoding(TOKENIZER)


def count(text: str) -> int:
    return len(encoding().encode_ordinary(text))


class Chunk(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    chunk_id: str
    song_id: str
    title: str
    artists: list[str]
    language: Language
    album_or_film: str | None
    release_year: int | None
    chunking_strategy: Literal["fixed-150-30", "section-100-200"]
    section: str
    chunk_index: int
    text: str
    token_count: int
    body_start: int
    body_end: int
    overlap_tokens: int
    fields: list[str]
    source_ids: list[str]
    source_fields: list[str]
    interpretation_type: Literal["subjective"] | None
    interpretation_provenance: str | None
    review_status: Literal["approved"]
    warnings: list[str]
    short_reason: str | None


def windows(body: str, prefix: str, limit: int, overlap: int = 0):
    """Return character ranges. Check decoded boundaries and re-tokenize actual text."""
    enc = encoding()
    budget = limit - count(prefix)
    if budget <= overlap:
        raise ValueError("Title leaves insufficient content budget")
    start = 0
    while start < len(body):
        tokens = enc.encode_ordinary(body[start:])
        for size in range(min(len(tokens), budget), 0, -1):
            try:
                part = enc.decode(tokens[:size], errors="strict")
                if not part.strip() or count(prefix + part) > limit:
                    continue
                end = start + len(part)
                if end == len(body):
                    yield start, end
                    return
                if not body[end:].strip():
                    continue
                if overlap:
                    tail = enc.decode(tokens[size-overlap:size], errors="strict")
                    if size <= overlap or count(tail) != overlap:
                        continue
                    next_start = end - len(tail)
                else:
                    # Prefer the last complete field or sentence within budget.
                    cuts = [m.end() for m in re.finditer(r"\n|[.!?।。](?: +|$)", part)
                            if m.end() < len(part) or body[end-1].isspace()]
                    if cuts and part[:cuts[-1]].strip():
                        end = start + cuts[-1]
                    next_start = end
                yield start, end
                start = next_start
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("Cannot form a nonempty Unicode-safe window within budget")


def sections(profile: Profile):
    """Keep facts isolated. Combine adjacent short readings only when they fit."""
    def length(x, y):
        return count(profile.prefix + profile.body[x:y])

    ranges = []
    facts_end = next(p.start for p in profile.spans if p.section != "facts")
    for group in GROUPS:
        spans = [p for p in profile.spans if p.section == group]
        start, end = spans[0].start, spans[-1].end
        for a, b in windows(profile.body[start:end], profile.prefix, LIMITS[SECTION]):
            left, right = start + a, start + b
            if ranges and ranges[-1][0] >= facts_end:
                prev, _ = ranges[-1]
                if (min(length(prev, left), length(left, right)) < TARGET
                        and length(prev, right) <= LIMITS[SECTION]):
                    ranges.pop()
                    left = prev
            ranges.append((left, right))
    return ranges


def chunk_song(profile: Profile, strategy: str) -> list[Chunk]:
    song = profile.song
    limit = LIMITS[strategy]
    ranges = (windows(profile.body, profile.prefix, limit, OVERLAP)
              if strategy == FIXED else sections(profile))
    result = []
    previous_end = 0
    for i, (a, b) in enumerate(ranges):
        body = profile.body[a:b]
        text = profile.prefix + body
        size = count(text)
        repeated = count(profile.body[a:previous_end])
        expected = OVERLAP if i and strategy == FIXED else 0
        if (a > previous_end or b <= previous_end or not body.strip()
                or repeated != expected or size > limit):
            raise ValueError(f"Invalid coverage or budget for {song.song_id} at {i}")
        spans = [p for p in profile.spans if p.start < b and p.end > a]
        groups = list(dict.fromkeys(p.section for p in spans))
        fields = [p.field for p in spans]
        # The repeated title is a lookup label. Claim evidence only on factual spans.
        facts = [p.field for p in spans if p.section == "facts"]
        if a == 0:
            facts.insert(0, "title")
        links = [(src.source_id, field) for src in song.sources
                 for field in facts if field in src.supports]
        subjective = groups != ["facts"]
        reason = None
        if size < TARGET:
            if strategy == FIXED:
                reason = "Final window"
            elif not subjective:
                reason = "Separate factual evidence"
            else:
                reason = "Adjacent reading would exceed 200 tokens"
        result.append(Chunk(
            chunk_id=f"{song.song_id}:{strategy}:{i:03}", song_id=song.song_id,
            title=song.title, artists=song.artists, language=song.language,
            album_or_film=song.album_or_film, release_year=song.release_year,
            chunking_strategy=strategy, section="+".join(groups), chunk_index=i,
            text=text, token_count=size, body_start=a, body_end=b, overlap_tokens=repeated,
            fields=fields, source_ids=list(dict.fromkeys(key for key, _ in links)),
            source_fields=[f"{key}:{field}" for key, field in links],
            interpretation_type=song.interpretation_type if subjective else None,
            interpretation_provenance=song.interpretation_provenance,
            review_status=song.review_status, warnings=list(profile.warnings), short_reason=reason))
        previous_end = b
    if previous_end != len(profile.body):
        raise ValueError("Incomplete profile coverage")
    return result

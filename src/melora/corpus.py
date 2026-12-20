"""Offline structural checks for the Melora song corpus."""
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Annotated, Literal
from unicodedata import normalize

from pydantic import (
    BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, TypeAdapter, model_validator,
)

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Tags = Annotated[list[Text], Field(min_length=1)]
Language = Literal["English", "Hindi", "Telugu"]
Status = Literal["draft", "approved", "rejected"]
Mode = Literal["draft", "approved"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Source(Record):
    source_id: Annotated[str, Field(pattern=r"^SRC-[A-Z0-9]+(-[A-Z0-9]+)*$")]
    title: Text
    url: HttpUrl
    source_type: Literal["artist", "label", "catalog", "musicbrainz", "publication", "interview"]
    access_date: date
    supports: Tags


class SongProfile(Record):
    song_id: Annotated[str, Field(pattern=r"^SONG-[0-9]{3,}$")]
    title: Text
    aliases: list[Text] = Field(default_factory=list)
    artists: Tags
    language: Language
    album_or_film: Text | None = None
    release_year: Annotated[int, Field(ge=1800, le=9999)] | None = None
    meaning: Text
    emotions: Tags
    themes: Tags
    symbolism: Tags
    symbolism_analysis: Text
    situations: Tags
    situational_relevance: Text
    communication_intent: Text | None = None
    # Editorial judgments, independent of the human review decision.
    emotional_intensity: Literal["subtle", "moderate", "high"] | None = None
    possible_perceived_meanings: Tags | None = None
    unsuitable_situations: Tags | None = None
    interpretation_provenance: Literal["original_editorial_analysis", "ai_assisted_draft"] | None = None
    alternative_interpretation: Text | None = None
    documented_background: Text | None = None
    interpretation_type: Literal["subjective"]
    sources: list[Source]
    review_status: Status

    @model_validator(mode="after")
    def check_sources(self):
        if len({s.source_id for s in self.sources}) != len(self.sources):
            raise ValueError("Duplicate source ID within profile")
        if self.documented_background and not any(
            "documented_background" in s.supports for s in self.sources
        ):
            raise ValueError("Cite documented_background explicitly in source supports")
        return self


def identity_key(value: str) -> str:
    return " ".join(normalize("NFKC", value).casefold().split())


PROFILES = TypeAdapter(Annotated[list[SongProfile], Field(min_length=1)])


def load_corpus(path: Path, *, mode: Mode) -> list[SongProfile]:
    """Require an explicit mode and reject the entire batch on any violation."""
    if mode not in ("draft", "approved"):
        raise ValueError("Choose draft or approved mode")
    songs = PROFILES.validate_json(path.read_bytes())
    ids = set()
    identities = {}
    for song in songs:
        if song.song_id in ids:
            raise ValueError(f"Duplicate song ID {song.song_id}")
        ids.add(song.song_id)
        credits = frozenset(map(identity_key, song.artists))
        for title in [song.title, *song.aliases]:
            key = (identity_key(title), credits)
            other = identities.setdefault(key, song.song_id)
            if other != song.song_id:
                raise ValueError(f"Duplicate song identity {other} and {song.song_id}")
    if mode == "approved":
        pending = [s.song_id for s in songs if s.review_status != "approved"]
        if pending:
            raise ValueError("Only approved records allowed. Unapproved IDs: " + ", ".join(pending))
    return songs


def summary(songs: list[SongProfile]) -> dict:
    return {
        "total": len(songs),
        "languages": dict(Counter(s.language for s in songs)),
        "status": {status: sum(s.review_status == status for s in songs)
                   for status in ("draft", "approved", "rejected")},
        "intensity": dict(Counter(s.emotional_intensity or "unspecified" for s in songs)),
        "provenance": dict(Counter(s.interpretation_provenance or "unspecified" for s in songs)),
        "references": sum(len(s.sources) for s in songs),
        "without_sources": [s.song_id for s in songs if not s.sources],
        "missing_field_references": {
            s.song_id: missing for s in songs
            if (missing := [field for field in ("title", "artists", "language", "album_or_film",
                                                "release_year", "documented_background")
                            if getattr(s, field) is not None
                            and not any(field in ref.supports for ref in s.sources)])
        },
    }

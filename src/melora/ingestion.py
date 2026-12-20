"""Build one normalized, labelled text per approved song with field offsets."""
from dataclasses import dataclass
from pathlib import Path

from .corpus import SongProfile, load_corpus, summary

CORPUS = Path(__file__).resolve().parents[2] / "data/songs.json"
GROUPS = {
    "facts": ("artists", "language", "aliases", "album_or_film", "release_year",
              "documented_background"),
    "meaning": ("meaning", "emotions", "themes", "emotional_intensity"),
    "symbolism": ("symbolism", "symbolism_analysis", "alternative_interpretation"),
    "situations": ("situations", "situational_relevance", "communication_intent",
                   "possible_perceived_meanings", "unsuitable_situations"),
}


@dataclass(frozen=True)
class Span:
    section: str
    field: str
    start: int
    end: int


@dataclass(frozen=True)
class Profile:
    song: SongProfile
    prefix: str
    body: str
    spans: tuple[Span, ...]
    warnings: tuple[str, ...]


def normalize(value: str) -> str:
    return " ".join(value.split())


def render(song: SongProfile) -> Profile:
    if song.review_status != "approved":
        raise ValueError("Only approved songs can be rendered")
    body = ""
    spans = []
    missing = summary([song])["missing_field_references"].get(song.song_id, [])
    for section, fields in GROUPS.items():
        for field in fields:
            value = getattr(song, field)
            if value is None or value == []:
                continue
            text = ", ".join(value) if isinstance(value, list) else str(value)
            label = field.replace("_", " ").capitalize()
            if field == "meaning":
                label = "Subjective meaning"
            if field in missing:
                label += " (external attribution pending)"
            start = len(body)
            body += f"{label}: {normalize(text)}\n"
            spans.append(Span(section, field, start, len(body)))
    return Profile(song, f"Song: {normalize(song.title)}\n", body, tuple(spans),
                   tuple(f"Missing external attribution: {field}" for field in missing))


def ingest(path: Path = CORPUS) -> list[Profile]:
    return [render(song) for song in load_corpus(path, mode="approved")]

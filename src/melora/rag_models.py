"""Contracts for the single-pass baseline and strict generation schema."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .corpus import Language
from .retrieval import Result, RetrievalOptions

Mode = Literal["decode", "discover"]
Status = Literal["answered", "partial_evidence", "insufficient_evidence", "out_of_corpus",
                 "invalid_request", "validation_failed", "service_error", "dry_run"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Request(Strict, RetrievalOptions):
    mode: Mode
    question: str = Field(min_length=1)
    song_id: str | None = Field(default=None, pattern=r"^SONG-[0-9]{3,}$")
    title: str | None = Field(default=None, min_length=1, max_length=200)
    language: Language | None = None
    strategy: Literal["fixed-150-30", "section-100-200"] = "section-100-200"
    top_k: int = Field(default=5, ge=1, le=10)
    intensity: Literal["subtle", "moderate", "high"] | None = None

    @model_validator(mode="after")
    def selection(self):
        if self.mode == "decode" and not (self.song_id or self.title):
            raise ValueError("Choose a recording.")
        return self


class Settings(Strict):
    max_input: int = Field(default=600, ge=1, le=2000)
    context_tokens: int = Field(default=3200, ge=1, le=6000)
    temperature: float = Field(default=0.2, ge=0, le=1)
    max_output: int = Field(default=1000, ge=1, le=1500)


class Claim(Strict):
    aspect: Literal["meaning", "themes", "symbolism", "alternative", "sharing", "fit",
                    "perception", "caution", "intensity"]
    text: str
    evidence: list[str]


class Reading(Strict):
    song_id: str
    claims: list[Claim]


class Draft(Strict):
    status: Literal["answered", "partial_evidence", "insufficient_evidence"]
    songs: list[Reading]


class Reference(Strict):
    chunk_id: str
    source_id: str
    field: str
    title: str
    url: str


class Answer(Reading):
    title: str
    artists: list[str]
    album_or_film: str | None
    language: str
    provenance: str | None
    warnings: list[str]
    factual_references: list[Reference]


class Report(BaseModel):
    status: Status = "invalid_request"
    mode: Mode | None = None
    summary: str = "Check the question, recording and filters."
    songs: list[Answer] = Field(default_factory=list)
    retrieved: list[Result] = Field(default_factory=list)
    included: list[str] = Field(default_factory=list)
    omitted: dict[str, str] = Field(default_factory=dict)
    citations: Literal["passed", "failed", "not_applicable"] = "not_applicable"
    metrics: dict = Field(default_factory=dict)

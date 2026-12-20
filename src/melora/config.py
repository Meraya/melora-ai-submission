"""Private, project-local configuration for Melora."""
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://openrouter.ai/api/v1"
EMBED = "openai/text-embedding-3-small"


class CheckError(Exception):
    """Only safe, locally composed messages may be shown to the operator."""


@dataclass(frozen=True)
class Config:
    router_key: str = field(repr=False)
    pinecone_key: str = field(repr=False)
    base_url: str
    embedding: str
    generation: str


def load_config(path=ROOT / ".env", model=None):
    values = dotenv_values(path, interpolate=False)

    def required(name):
        value = (values.get(name) or "").strip()
        if not value:
            raise CheckError(f"Set {name} in the private .env file.")
        return value

    base = required("OPENROUTER_BASE_URL").rstrip("/")
    if base != BASE:
        raise CheckError("Use the official OpenRouter API base URL.")
    embedding = required("EMBEDDING_MODEL")
    if embedding != EMBED:
        raise CheckError("Unsupported embedding ID for this dimension check.")
    return Config(required("OPENROUTER_API_KEY"), required("PINECONE_API_KEY"),
                  base, embedding, model or values.get("GENERATION_MODEL") or "")


@dataclass(frozen=True)
class IndexSettings:
    name: str = "melora-ai"
    dimension: int = 1536
    metric: str = "cosine"
    cloud: str = "aws"
    region: str = "us-east-1"


def load_index_settings(path=ROOT / ".env"):
    values = dotenv_values(path, interpolate=False)
    approved = IndexSettings()
    for field_name, expected in vars(approved).items():
        key = "PINECONE_" + ("INDEX_NAME" if field_name == "name" else field_name.upper())
        if values.get(key) != str(expected):
            raise CheckError(f"Expected {key}={expected}. No changes made.")
    return approved

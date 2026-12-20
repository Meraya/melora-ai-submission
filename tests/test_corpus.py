import json

import pytest
from pydantic import ValidationError

from scripts.validate_corpus import ROOT
from melora.corpus import load_corpus, summary


@pytest.fixture
def record():
    return {
        "song_id": "SONG-101", "title": "नया दिन", "artists": ["A", "B"],
        "aliases": ["Naya Din"], "language": "Hindi", "meaning": "A new beginning.",
        "themes": ["change"], "emotions": ["hope"], "symbolism": ["sunrise"],
        "symbolism_analysis": "Morning suggests renewal.", "situations": ["moving"],
        "situational_relevance": "Fits a fresh start.", "interpretation_type": "subjective",
        "sources": [], "review_status": "draft",
    }


def read(tmp_path, rows, mode="draft"):
    path = tmp_path / "sample.json"
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return load_corpus(path, mode=mode)


def test_optional_and_unicode(tmp_path, record):
    record["aliases"].append("కొత్త రోజు")
    song, = read(tmp_path, [record])
    assert song.title == "नया दिन" and song.aliases[-1] == "కొత్త రోజు"
    assert song.release_year is song.album_or_film is song.documented_background is None
    assert summary([song])["without_sources"] == ["SONG-101"]


@pytest.mark.parametrize("field", ["title", "meaning", "artists", "review_status", "sources"])
def test_required(tmp_path, record, field):
    del record[field]
    with pytest.raises(ValidationError):
        read(tmp_path, [record])


@pytest.mark.parametrize("field,value", [
    ("language", "French"), ("meaning", "  "), ("themes", []), ("artists", [" "]),
    ("song_id", "1"), ("release_year", "2010"), ("review_status", "ready"),
    ("documented_background", "An unsupported claim"), ("extra", 42),
])
def test_invalid_fields(tmp_path, record, field, value):
    with pytest.raises(ValidationError):
        read(tmp_path, [record | {field: value}])


def test_duplicate_id(tmp_path, record):
    with pytest.raises(ValueError, match="Duplicate song ID"):
        read(tmp_path, [record, record | {"title": "Another"}])


@pytest.mark.parametrize("title", ["नया दिन", " NAYA   din "])
def test_duplicate_identity(tmp_path, record, title):
    other = record | {"song_id": "SONG-102", "title": title, "artists": ["B", "A"], "aliases": []}
    with pytest.raises(ValueError, match="Duplicate song identity"):
        read(tmp_path, [record, other])


@pytest.mark.parametrize("change", [
    {"url": "invalid"}, {"source_id": ""}, {"supports": []}, {"access_date": "2020-02-31"},
    {"source_type": "unknown"}, {"title": " "}, {},
])
def test_source(tmp_path, record, change):
    source = dict(source_id="SRC-101", title="Test", url="https://example.org/",
                  supports=["title"], source_type="catalog", access_date="2020-02-01")
    record["sources"] = [source | change] if change else [source, source]
    with pytest.raises(ValidationError):
        read(tmp_path, [record])


@pytest.mark.parametrize("status", ["draft", "rejected"])
def test_approved_batch(tmp_path, record, status):
    approved = record | {"review_status": "approved"}
    assert len(read(tmp_path, [approved], "approved")) == 1
    other = record | {"song_id": "SONG-102", "artists": ["C"], "review_status": status}
    with pytest.raises(ValueError, match="SONG-102"):
        read(tmp_path, [approved, other], "approved")


@pytest.mark.parametrize("rows", [[], {}, [None], [{}]])
def test_malformed(tmp_path, rows):
    with pytest.raises(ValidationError):
        read(tmp_path, rows)


def test_invalid_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("[")
    with pytest.raises(ValidationError):
        load_corpus(path, mode="draft")


def test_working_corpus():
    songs = load_corpus(ROOT / "data/songs.json", mode="draft")
    assert summary(songs)["total"] == len(songs)


def test_original_schema_still_valid(tmp_path, record):
    song, = read(tmp_path, [record])
    assert song.emotional_intensity is None
    assert song.possible_perceived_meanings is None
    assert song.unsuitable_situations is None
    assert song.interpretation_provenance is None


@pytest.mark.parametrize("field,value", [
    ("emotional_intensity", "extreme"), ("emotional_intensity", 3),
    ("possible_perceived_meanings", "friendship"), ("possible_perceived_meanings", []),
    ("unsuitable_situations", [" "]), ("unsuitable_situations", [True]),
    ("interpretation_provenance", "approved"),
])
def test_editorial_fields_reject_invalid_data(tmp_path, record, field, value):
    with pytest.raises(ValidationError):
        read(tmp_path, [record | {field: value}])


@pytest.mark.parametrize("level", ["subtle", "moderate", "high"])
def test_editorial_fields_do_not_approve(tmp_path, record, level):
    record.update(emotional_intensity=level, possible_perceived_meanings=["Encouragement"],
                  unsuitable_situations=["A formal apology"],
                  interpretation_provenance="original_editorial_analysis")
    song, = read(tmp_path, [record])
    assert song.review_status == "draft"
    assert song.emotional_intensity == level
    with pytest.raises(ValueError, match="Unapproved"):
        read(tmp_path, [record], "approved")


def test_pilot_coverage_and_approval_gate(tmp_path):
    rows = json.loads((ROOT / "data/songs.json").read_text(encoding="utf-8"))
    pilot = [r for r in rows if r["song_id"] in {f"SONG-{i:03}" for i in range(1, 16)}]
    songs = read(tmp_path, pilot)
    assert summary(songs)["languages"] == {"English": 5, "Hindi": 5, "Telugu": 5}
    for song in songs:
        assert song.sources and song.interpretation_provenance and song.emotional_intensity
        assert song.unsuitable_situations and song.possible_perceived_meanings
        assert song.communication_intent and song.alternative_interpretation
    # Simulate a pending review even after the owner approves the actual corpus.
    pilot[0]["review_status"] = "draft"
    with pytest.raises(ValueError, match="Unapproved"):
        read(tmp_path, pilot, "approved")

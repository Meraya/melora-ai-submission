import json
from collections import Counter
from hashlib import sha256
from statistics import mean, median

import pytest

from scripts.build_chunks import build
from melora.chunking import FIXED, SECTION, LIMITS, Chunk, chunk_song, count, windows
from melora.ingestion import CORPUS, ingest, normalize, render


@pytest.fixture(scope="module")
def profiles():
    return ingest()


def test_ingestion(profiles):
    rows = json.loads(CORPUS.read_text())
    assert [p.song.model_dump(mode="json") for p in profiles] == rows
    assert len(profiles) == 15
    assert [p.song.song_id for p in profiles if p.warnings] == [
        f"SONG-{i:03}" for i in (9, 10, 11, 13, 14)]
    assert "external attribution pending" in profiles[8].body
    assert "ai_assisted_draft" not in profiles[0].body
    assert "https://" not in profiles[0].body
    assert normalize("  एक\tరోజు\n Ik  Tara! ") == "एक రోజు Ik Tara!"


@pytest.mark.parametrize("status", ["draft", "rejected", "missing", "malformed"])
def test_ingestion_rejects_bad_batch(tmp_path, status):
    rows = json.loads(CORPUS.read_text())
    if status == "missing":
        del rows[-1]["meaning"]
    else:
        rows[-1]["review_status"] = status
    path = tmp_path / "songs.json"
    path.write_text("[" if status == "malformed" else json.dumps(rows))
    with pytest.raises(ValueError):
        ingest(path)


@pytest.mark.parametrize("strategy", LIMITS)
def test_boundaries_and_coverage(strategy, profiles):
    ids = set()
    for profile in profiles:
        chunks = chunk_song(profile, strategy)
        assert chunks == chunk_song(profile, strategy)
        end = 0
        reconstructed = ""
        for i, c in enumerate(chunks):
            assert c.chunk_id not in ids and c.chunk_index == i
            ids.add(c.chunk_id)
            assert c.song_id == profile.song.song_id and c.title == profile.song.title
            assert c.review_status == "approved" and c.interpretation_provenance == "ai_assisted_draft"
            assert c.text.startswith(profile.prefix)
            assert c.token_count == count(c.text) <= LIMITS[strategy]
            body = c.text.removeprefix(profile.prefix)
            assert body.strip() and body == profile.body[c.body_start:c.body_end]
            assert c.body_start <= end < c.body_end
            assert count(profile.body[c.body_start:end]) == (30 if i and strategy == FIXED else 0)
            reconstructed += body[end-c.body_start:]
            end = c.body_end
            assert bool(c.short_reason) == (c.token_count < 100)
            assert c.warnings == list(profile.warnings)
            for link in c.source_fields:
                key, field = link.split(":")
                source = next(s for s in profile.song.sources if s.source_id == key)
                assert field in source.supports and key in c.source_ids
                assert field == "title" or field in c.fields
            if "facts" not in c.section:
                assert not c.source_ids and not c.source_fields
            if strategy == SECTION and c.section == "facts":
                assert c.source_ids and c.interpretation_type is None
        assert reconstructed == profile.body


@pytest.mark.parametrize("length,expected", [(150, [150]), (270, [150, 150]), (271, [150, 150, 31])])
def test_fixed_exact_end(length, expected):
    body = " word" * length
    spans = list(windows(body, "", 150, 30))
    assert [count(body[a:b]) for a, b in spans] == expected


@pytest.mark.parametrize("strategy", LIMITS)
def test_long_unicode_sections(profiles, strategy):
    text = "తెలుగు🌻हिंदी" * 90
    profile = render(profiles[0].song.model_copy(update={"meaning": text}))
    chunks = chunk_song(profile, strategy)
    assert len(chunks) > 5
    assert all("�" not in c.text and count(c.text) <= LIMITS[strategy] for c in chunks)
    restored = ""
    for chunk in chunks:
        overlap_chars = len(restored) - chunk.body_start
        restored += chunk.text.removeprefix(profile.prefix)[overlap_chars:]
    assert restored == profile.body


def test_semantic_groups_and_sentences(profiles):
    p = render(profiles[0].song.model_copy(update={"meaning": ("A long sentence. " * 120).strip()}))
    chunks = chunk_song(p, SECTION)
    assert chunks[0].section == "facts" and chunks[0].short_reason
    assert chunks[1].text.rstrip().endswith(".")
    assert chunks[-1].section == "situations"
    assert "communication_intent" in chunks[-1].fields
    assert "unsuitable_situations" in chunks[-1].fields
    assert any(c.section == "meaning+symbolism" for c in chunk_song(profiles[8], SECTION))


def test_artifacts(tmp_path):
    build(tmp_path)
    first = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    build(tmp_path)
    assert first == {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    report = json.loads(first["manifest.json"])
    assert report["corpus_sha256"] == sha256(CORPUS.read_bytes()).hexdigest()
    assert len(report["warnings"]) == 5 and len(report["sources"]) == 15
    for name in LIMITS:
        stats = report["strategies"][name]
        raw = first[name + ".jsonl"]
        assert sha256(raw).hexdigest() == stats["sha256"]
        chunks = [Chunk.model_validate_json(row) for row in raw.splitlines()]
        sizes = [count(c.text) for c in chunks]
        assert stats["chunks"] == len(chunks) == len({c.chunk_id for c in chunks})
        assert stats["tokens"] == sum(sizes)
        assert stats["mean"] == mean(sizes) and stats["median"] == median(sizes)
        assert stats["by_language"] == Counter(c.language for c in chunks)
        assert stats["short_count"] == sum(n < 100 for n in sizes)
        assert len(stats["reconstructed"]) == 15


@pytest.mark.parametrize("strategy", LIMITS)
def test_select_strategy(tmp_path, strategy):
    assert list(build(tmp_path, strategy)["strategies"]) == [strategy]
    assert len(list(tmp_path.glob("*.jsonl"))) == 1

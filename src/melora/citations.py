"""Resolve facts from approved records. No model-supplied URL or source is accepted."""
import re

from .rag_models import Answer, Reference


def resolve(song, chunk, link):
    key, field = link.split(":")
    source = next((s for s in song.sources if s.source_id == key), None)
    if (chunk.song_id != song.song_id or source is None or field not in source.supports
            or link not in chunk.source_fields or key not in chunk.source_ids
            or field not in [*chunk.fields, "title"]):
        raise ValueError("Invalid source association")
    return Reference(chunk_id=chunk.chunk_id, source_id=key, field=field,
                     title=source.title, url=str(source.url))


def validate_answer(req, draft, included, songs):
    if draft.status == "insufficient_evidence":
        if draft.songs:
            raise ValueError("Abstention with claims")
        return []
    ids = {item.song_id for item in draft.songs}
    if not 1 <= len(ids) == len(draft.songs) <= (1 if req.mode == "decode" else 3):
        raise ValueError("Invalid recording count")
    answers = []
    for item in draft.songs:
        sid = item.song_id
        chunks = [c for c in included.values() if c.song_id == sid]
        if not chunks or (req.song_id and req.song_id != sid):
            raise ValueError("Unretrieved recording")
        song = songs[sid]
        if req.language and song.language != req.language:
            raise ValueError("Language mismatch")
        if not item.claims or item.claims[0].aspect != ("meaning" if req.mode == "decode" else "fit"):
            raise ValueError("Missing core claim")
        for claim in item.claims:
            if (not claim.text or not claim.evidence
                    or re.search(r"https?:|www\.|SRC-|SONG-|\]\(|<[^>]+>", claim.text, re.I)):
                raise ValueError("Untrusted content or missing evidence")
            for key in claim.evidence:
                c = included.get(key)
                if not c or c.song_id != sid or c.section == "facts":
                    raise ValueError("Invalid claim evidence")
        refs = [resolve(song, c, link) for c in chunks for link in c.source_fields]
        answers.append(Answer(**item.model_dump(), title=song.title, artists=song.artists,
                              album_or_film=song.album_or_film, language=song.language,
                              provenance=song.interpretation_provenance,
                              warnings=chunks[0].warnings, factual_references=refs))
    return answers

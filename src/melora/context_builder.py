import json

from .chunking import count


def serialize(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def assemble(report, local, budget):
    passages = []
    included = {}
    for hit in report.retrieved:
        c = local[hit.chunk_id]
        if (c.song_id != hit.song_id or c.text != hit.passage or c.review_status != "approved"
                or c.chunk_id in included):
            raise ValueError("Evidence mismatch")
        item = c.model_dump(include={"chunk_id", "song_id", "title", "language", "section",
                                     "text", "interpretation_provenance", "review_status",
                                     "source_fields", "warnings"})
        if count(serialize([*passages, item])) > budget:
            report.omitted[c.chunk_id] = "context token limit"
            continue
        passages.append(item)
        included[c.chunk_id] = c
    report.included = list(included)
    report.metrics.update(retrieved=len(report.retrieved), included=len(included),
                          context_tokens=count(serialize(passages)))
    return passages, included

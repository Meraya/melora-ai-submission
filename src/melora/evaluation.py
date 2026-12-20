"""Predeclared questions, evidence mapping and execution plan. No network calls."""
from collections import Counter
from decimal import Decimal
import json
from typing import Literal

from .chunking import FIXED, SECTION, count
from .config import ROOT
from .embeddings import Embeddings
from .ingestion import GROUPS, ingest
from .rag_models import Request, Strict

DATA = ROOT / "data/evaluation/questions.json"
EXPERIMENTS = {
    "A": (FIXED, "dense", "traditional"),
    "B": (SECTION, "dense", "traditional"),
    "C": (SECTION, "hybrid", "traditional"),
    "D": (SECTION, "hybrid", "agentic"),
}
# Per-call USD at the existing price checks. Input allowance includes schema overhead.
MAX_COST = {"grade": Decimal(".0052"), "rewrite": Decimal(".003792"),
            "generate": Decimal(".0052"), "embedding": Decimal(".00001024"),
            "search": Decimal(0)}
PRIOR = Decimal(".01485498")


class Question(Strict):
    id: str
    question: str
    category: Literal["interpretation", "discovery", "constraint", "language", "control"]
    mode: Literal["decode", "discover"]
    difficulty: Literal["straightforward", "challenging"]
    song_id: str | None
    language: str | None
    intensity: str | None
    expected: Literal["answered", "out_of_corpus", "insufficient_evidence"]
    relevant: list[str]
    alternatives: list[str]
    unsuitable: list[str]
    fields: list[str]
    reference: str
    rubric: str
    abstention_reason: str | None
    origin: Literal["explored", "new"]
    provenance: str
    review_status: Literal["draft", "approved"]

    @property
    def answerable(self):
        return self.expected == "answered"

    @property
    def positives(self):
        return set(self.relevant + self.alternatives)

    def request(self, experiment):
        strategy, retrieval, pipeline = EXPERIMENTS[experiment]
        return dict(question=self.question, mode=self.mode, song_id=self.song_id, language=self.language,
                    intensity=self.intensity, strategy=strategy, retrieval=retrieval, pipeline=pipeline,
                    top_k=5, dense_depth=10, sparse_depth=10, rrf_k=60)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def questions(path=DATA):
    rows = [Question.model_validate(d) for d in json.loads(path.read_bytes())]
    require([q.id for q in rows] == [f"Q{i:02}" for i in range(1, 21)], "Question IDs or order")
    require(Counter(q.category for q in rows) == dict(interpretation=6, discovery=6, constraint=4,
                                                      language=2, control=2), "Category counts")
    profiles = {p.song.song_id: p for p in ingest()}
    fields = {f for group, names in GROUPS.items() if group != "facts" for f in names}
    seen = set()
    for q in rows:
        req = q.request("A")
        req.pop("pipeline")
        Request.model_validate(req)
        key = (q.question, q.song_id, q.language, q.intensity)
        require(key not in seen and len(q.question) <= 600, q.id)
        seen.add(key)
        ids = q.relevant + q.alternatives + q.unsuitable
        require(len(set(ids)) == len(ids) and set(ids) <= profiles.keys(), q.id)
        require(q.reference and q.rubric and q.provenance, q.id)
        require(q.answerable == (q.category != "control"), q.id)
        if q.answerable:
            require(q.relevant and q.fields and set(q.fields) <= fields and not q.abstention_reason, q.id)
            require((q.category == "interpretation") == (q.mode == "decode"), q.id)
            for sid in q.positives:
                song = profiles[sid].song
                require((not q.song_id or q.song_id == sid) and (not q.language or q.language == song.language)
                        and (not q.intensity or q.intensity == song.emotional_intensity)
                        and all(getattr(song, f) for f in q.fields), q.id)
        else:
            require(not ids and not q.fields and q.abstention_reason and q.song_id, q.id)
            if q.expected == "out_of_corpus":
                require(q.song_id not in profiles, q.id)
            else:
                require(q.song_id in profiles and q.language and
                        profiles[q.song_id].song.language != q.language, q.id)
    require({q.expected for q in rows} == {"answered", "insufficient_evidence", "out_of_corpus"}, "Controls")
    return rows


def evidence_map(q, chunks, profiles):
    """Map by character overlap with a field value, excluding its heading."""
    matches = {}
    for key, c in chunks.items():
        if c.song_id not in q.positives:
            continue
        profile = profiles[c.song_id]
        for span in profile.spans:
            if span.field not in q.fields:
                continue
            start = profile.body.index(": ", span.start, span.end) + 2
            end = span.end - 1
            if 2 * (min(c.body_end, end) - max(c.body_start, start)) >= end - start:
                matches.setdefault(key, []).append(span.field)
    require({chunks[k].song_id for k in matches} == q.positives, q.id + " missing mapped evidence")
    return matches


def schedule(rows, experiments):
    for i, q in enumerate(rows):
        order = "ABCD"[i % 4:] + "ABCD"[:i % 4]
        for exp in order:
            if exp in experiments:
                yield q, exp


def plan(rows, experiments):
    limits = dict.fromkeys(MAX_COST, 0)
    originals = {}
    for q, exp in schedule(rows, experiments):
        if q.expected == "out_of_corpus" or (not q.answerable and exp == "D"):
            continue
        originals.setdefault(q.question, None)
        limits["search"] += 1
        if q.answerable:
            limits["generate"] += 1
            if exp == "D":
                limits["search"] += 1
                limits["grade"] += 2
                limits["rewrite"] += 1
                limits["embedding"] += 1
    cache = Embeddings()
    missing = [text for text in originals if cache.cached(text) is None]
    tokens = sum(count(t) for t in missing)
    worst = sum(limits[k] * cost for k, cost in MAX_COST.items()) + Decimal("0.00000002") * tokens
    chat = limits["grade"] + limits["generate"] + limits["rewrite"]
    return dict(pairs=len(rows)*len(experiments), answerable=sum(q.answerable for q in rows),
                controls=sum(not q.answerable for q in rows), originals=len(originals),
                hits=len(originals)-len(missing), missing=missing, preparation_tokens=tokens,
                limits=limits, chat_calls=chat, input_bound=9000*chat,
                output_bound=1000*chat-880*limits["rewrite"], rewrite_tokens=limits["embedding"]*512,
                max_usd=str(worst))

"""Local lexical ranking over the same verified Chunk.text as dense search."""
from functools import lru_cache
import unicodedata

from rank_bm25 import BM25Okapi


def tokenize(text):
    word = []
    tokens = []
    for char in unicodedata.normalize("NFKC", text).casefold():
        if char.isalnum() or (word and unicodedata.category(char).startswith("M")):
            word.append(char)
        elif word:
            tokens.append("".join(word))
            word.clear()
    if word:
        tokens.append("".join(word))
    return tokens


@lru_cache(maxsize=2)
def build(strategy, documents):
    # Immutable (ID, text) pairs invalidate the index on any content/order change.
    return BM25Okapi([tokenize(text) for _, text in documents])


def ranked(rows, strategy, query, filters, depth):
    terms = tokenize(query)
    if not terms or not rows:
        return []
    documents = tuple((key, c.text) for key, c in rows.items())
    model = build(strategy, documents)
    scores = model.get_scores(terms)
    candidates = []
    for (key, chunk), score, counts in zip(rows.items(), scores, model.doc_freqs, strict=True):
        if any(getattr(chunk, field) != rule["$eq"] for field, rule in filters.items()):
            continue
        # Even a zero or negative IDF can correspond to an actual shared term.
        if any(term in counts for term in terms):
            candidates.append((key, float(score)))
    return sorted(candidates, key=lambda pair: (-pair[1], pair[0]))[:depth]

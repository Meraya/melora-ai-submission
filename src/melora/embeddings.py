"""OpenRouter embeddings with validated, content-addressed local reuse."""
import json
import math
import os
import tempfile
from hashlib import sha256
from itertools import batched
from time import perf_counter

import openai
import requests

from .chunking import count
from .config import BASE, EMBED, ROOT, CheckError

DIM = 1536
RATE = 0.02 / 1_000_000
CAP = 0.01


def digest(data):
    return sha256(data).hexdigest()


def validate(vector):
    if (not isinstance(vector, list) or len(vector) != DIM
            or any(type(x) not in (float, int) or not math.isfinite(x) for x in vector)
            or not 0 < math.hypot(*vector) < math.inf):
        raise CheckError("Invalid embedding values, length or norm.")
    return vector


def check_price(cfg):
    response = requests.get(cfg.base_url + "/embeddings/models", timeout=15, allow_redirects=False)
    response.raise_for_status()
    for row in response.json()["data"]:
        if row["id"] == cfg.embedding:
            prices = row["pricing"]
            if 0 < float(prices["prompt"]) <= RATE and not float(prices.get("request") or 0):
                return
    raise CheckError("Model unavailable or price outside reviewed rate.")


class Embeddings:
    def __init__(self, client=None, model=EMBED, batch_size=16, cache=ROOT / ".cache/embeddings"):
        if not 1 <= batch_size <= 16:
            raise CheckError("Use a batch size between 1 and 16.")
        self.client, self.model, self.batch_size, self.cache = client, model, batch_size, cache
        self.calls = []
        self.hits = self.misses = 0

    def path(self, text):
        identity = json.dumps([1, BASE, self.model, DIM, text]).encode()
        return self.cache / (digest(identity) + ".json")

    def cached(self, text):
        path = self.path(text)
        if not path.exists():
            return None
        try:
            entry = json.loads(path.read_bytes())
            vector = validate(entry["vector"])
            if entry["checksum"] == digest((path.stem + json.dumps(vector)).encode()):
                return vector
        except (ValueError, KeyError, TypeError, OverflowError, CheckError):
            pass
        raise CheckError(f"Corrupt embedding cache entry {path.name}. Inspect before retrying.")

    def save(self, text, vector):
        path = self.path(text)
        path.parent.mkdir(parents=True, exist_ok=True)
        checksum = digest((path.stem + json.dumps(vector)).encode())
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w") as tmp:
            json.dump(dict(vector=vector, checksum=checksum), tmp)
        os.replace(tmp.name, path)

    def plan(self, texts):
        missing = [t for t in dict.fromkeys(texts) if self.cached(t) is None]
        tokens = sum(map(count, missing))
        return dict(inputs=len(texts), hits=len(texts)-len(missing), misses=len(missing),
                    batches=[len(b) for b in batched(missing, self.batch_size)],
                    local_tokens=tokens, estimated_usd=tokens * RATE)

    def request(self, batch):
        tokens = sum(map(count, batch))
        spent = sum(c["estimated_usd"] if c["reported_usd"] is None else c["reported_usd"]
                    for c in self.calls)
        if self.client is None or spent + tokens * RATE > CAP:
            raise CheckError("Offline or projected spend exceeds budget.")
        start = perf_counter()
        try:
            response = self.client.embeddings.create(
                input=list(batch), model=self.model, encoding_format="float",
                extra_body={"provider": {"allow_fallbacks": False}})
        except openai.APIError as exc:
            status = getattr(exc, "status_code", None)
            reason = {401: "authentication", 402: "credits", 429: "rate limit"}.get(
                status, type(exc).__name__)
            raise CheckError(f"Embedding request failed ({reason}). No retry.") from None
        usage = getattr(response, "usage", None)
        cost = getattr(usage, "cost", None)
        returned = getattr(response, "model", None)
        if returned not in (self.model, self.model.removeprefix("openai/")):
            raise CheckError("Unexpected embedding model.")
        self.calls.append(dict(requested=self.model, returned=returned, inputs=len(batch),
                               local_tokens=tokens, reported_tokens=getattr(usage, "total_tokens", None)
                               or getattr(usage, "prompt_tokens", None),
                               reported_usd=float(cost) if cost is not None else None,
                               estimated_usd=tokens * RATE, seconds=round(perf_counter()-start, 4)))
        rows = getattr(response, "data", None)
        if (not isinstance(rows, list) or len(rows) != len(batch)
                or any(type(getattr(r, "index", None)) is not int for r in rows)
                or {r.index for r in rows} != set(range(len(batch)))):
            raise CheckError("Missing or duplicate embedding indices.")
        return [validate(getattr(r, "embedding", None)) for r in sorted(rows, key=lambda r: r.index)]

    def embed(self, texts):
        if any(not t.strip() for t in texts):
            raise CheckError("Empty embedding input.")
        found = {t: self.cached(t) for t in dict.fromkeys(texts)}
        missing = [t for t in found if found[t] is None]
        self.hits += len(texts) - len(missing)
        self.misses += len(missing)
        for batch in batched(missing, self.batch_size):
            for t, v in zip(batch, self.request(batch), strict=True):
                self.save(t, v)
                found[t] = v
        return [found[t] for t in texts]

    def query(self, text):
        return self.embed([text])[0]

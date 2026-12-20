"""Step 9 five-case verification. Offline preflight unless explicitly authorized."""
import argparse
from collections import Counter
from contextlib import contextmanager
from decimal import Decimal
import json
from types import SimpleNamespace
from unittest.mock import patch

from search_corpus import SMOKE, guarded
from melora import agentic as ag
from melora.chunking import SECTION, count
from melora.config import CheckError, EMBED, ROOT
from melora.context_builder import serialize

CASES = [dict(question=SMOKE[i][0], mode="decode" if i == 1 else "discover", **SMOKE[i][1])
         for i in (1, 0, 3, 2)]
CASES.append(CASES[0] | {"song_id": "SONG-999"})
CAPS = {"Grade": (8, 1000), "Rewrite": (4, 120), "melora_readings": (4, 1000)}
SDK, connect, expand = ag.openai.OpenAI, ag.connect, ag.expand


def require(condition):
    if not condition:
        raise CheckError("Verification guard stopped execution.")


class Budget:
    def __init__(self):
        self.calls = Counter()
        self.reserved = Decimal(0)

    def reserve(self, kind, limit, maximum):
        require(self.calls[kind] < limit and self.reserved + maximum <= Decimal("0.10"))
        self.calls[kind] += 1
        self.reserved += maximum


class Case:
    """Forward the actual SDK calls unchanged after checking the shared limits."""
    def __init__(self, request, budget):
        self.request, self.budget = request, budget
        self.rewritten = None
        self.reads = []
        self.counts = Counter()

    def expansion(self, req, rewrite):
        self.rewritten = expand(req, rewrite)
        return self.rewritten

    def paid(self, method, kind, limit, maximum, params):
        require(params["extra_body"]["provider"]["allow_fallbacks"] is False)
        if kind != "embedding":
            require(sum(self.budget.calls[k] for k in CAPS) < 16)
        require(self.counts[kind] < (2 if kind == "Grade" else 1))
        self.budget.reserve(kind, limit, maximum)
        self.counts[kind] += 1
        result = method(**params)
        cost = getattr(getattr(result, "usage", None), "cost", None)
        if cost is not None:
            self.budget.reserved += max(Decimal(0), Decimal(str(cost)) - maximum)
        return result

    @contextmanager
    def client(self, **kwargs):
        require(kwargs["max_retries"] == 0)
        with SDK(**kwargs) as sdk:
            def chat(**params):
                name = params["response_format"]["json_schema"]["name"]
                limit, cap = CAPS[name]
                require(params["model"] == "openai/gpt-4.1-mini" and params["max_tokens"] <= cap)
                require(count(serialize(params["messages"])) +
                        count(serialize(params["response_format"])) + 100 <= 9000)
                maximum = Decimal("0.0036") + cap * Decimal("0.0000016")
                return self.paid(sdk.chat.completions.create, name, limit, maximum, params)

            def embed(**params):
                require(params["model"] == EMBED == "openai/text-embedding-3-small")
                require(self.rewritten and self.rewritten != self.request["question"]
                        and params["input"] == [self.rewritten] and count(self.rewritten) <= 512)
                return self.paid(sdk.embeddings.create, "embedding", 4, Decimal("0.00001024"), params)

            yield SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=chat)),
                                  embeddings=SimpleNamespace(create=embed))

    @contextmanager
    def index(self, cfg):
        with connect(cfg) as index:
            def query(**kwargs):
                filters = {k: {"$eq": self.request[k]} for k in ("song_id", "language") if k in self.request}
                require(kwargs["namespace"] == SECTION and kwargs["top_k"] == 10
                        and kwargs["filter"] == (filters or None) and len(self.reads) < 2)
                self.budget.reserve("search", 8, Decimal(0))
                result = index.query(**kwargs)
                self.reads.append(getattr(getattr(result, "usage", None), "read_units", None))
                return result
            yield SimpleNamespace(query=query)

    def run(self, live):
        with patch.object(ag, "openai", SimpleNamespace(OpenAI=self.client)), \
             patch.object(ag, "connect", self.index), patch.object(ag, "expand", self.expansion):
            return ag.ask_agentic(self.request, live=live)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    cache = ag.Embeddings()
    budget = Budget()
    require(cache.plan([r["question"] for r in CASES[:4]])["hits"] == 4)
    for i, request in enumerate(CASES):
        report = Case(request, budget).run(False)
        require(report.status == ("out_of_corpus" if i == 4 else "dry_run"))
        require(report.metrics["requested_retrieval"] == "hybrid" and report.metrics["strategy"] == SECTION)
    print("Four cached originals. Four valid requests and one local control.", flush=True)
    if not args.live:
        return
    with (ROOT / ".cache/step9-live.jsonl").open("x") as out:
        for i, request in enumerate(CASES, 1):
            require(cache.cached(request["question"]) is not None)
            case = Case(request, budget)
            report = case.run(i != 5)
            print(json.dumps(dict(case=i, request=request, report=report.model_dump(),
                                  read_units=case.reads, calls=case.counts,
                                  cumulative_reserved_usd=str(budget.reserved)), ensure_ascii=False),
                  file=out, flush=True)
            print(i, report.status, case.reads, dict(case.counts), report.metrics["reported_usd"], flush=True)
            require(report.status not in ("service_error", "invalid_request", "validation_failed"))
            require(budget.reserved <= Decimal("0.10"))
    print("Calls", dict(budget.calls))


if __name__ == "__main__":
    guarded(main)

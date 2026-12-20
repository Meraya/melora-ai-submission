"""Scoped evaluation instrumentation. The application still runs its normal pipelines."""
from collections import Counter
from contextlib import contextmanager, ExitStack
from decimal import Decimal
import json
from types import SimpleNamespace as Row
from unittest.mock import patch

from . import agentic, rag
from .chunking import count
from .config import EMBED, load_config
from .context_builder import serialize
from .embeddings import Embeddings, check_price
from .evaluation import MAX_COST, require
from .generation import MODEL
from .vector_store import connect, metadata

SDK = rag.openai.OpenAI
EXPAND = agentic.expand


class Ledger:
    def __init__(self, plan, ceiling, previous=()):
        self.limits = plan["limits"] | {"prepare": int(bool(plan["missing"]))}
        self.ceiling = Decimal(ceiling)
        require(Decimal(0) < self.ceiling <= Decimal(".75"), "Invalid budget")
        self.spent = Decimal(0)
        self.counts = Counter()
        self.blocked = False
        for call in previous:
            self.reserve(call["kind"], Decimal(call["reserved"]))

    def reserve(self, kind, amount):
        if self.blocked or self.counts[kind] >= self.limits[kind] or self.spent + amount > self.ceiling:
            self.blocked = True
            raise ValueError("Operation or budget limit")
        self.spent += amount
        self.counts[kind] += 1
        return dict(kind=kind, reserved=str(amount))

    def finish(self, call, result):
        usage = getattr(result, "usage", None)
        usd = getattr(usage, "cost", None)
        call.update(returned=getattr(result, "model", None),
                    input=getattr(usage, "prompt_tokens", None) or getattr(usage, "total_tokens", None),
                    output=getattr(usage, "completion_tokens", None), usd=usd)
        if usd is not None and Decimal(str(usd)) > Decimal(call["reserved"]):
            self.spent += Decimal(str(usd))-Decimal(call["reserved"])
            call["reserved"] = str(usd)
            self.blocked = True


def prepare(plan, ledger):
    """One shared batch. No questions, labels or vectors are written into the ledger."""
    texts = plan["missing"]
    if not texts:
        return []
    cfg = load_config()
    check_price(cfg)
    require(len(texts) <= 13 and cfg.embedding == EMBED, "Preparation inputs")
    with SDK(api_key=cfg.router_key, base_url=cfg.base_url, timeout=30, max_retries=0) as client:
        call = ledger.reserve("prepare", Decimal(".00000002")*plan["preparation_tokens"])
        call.update(requested=EMBED, inputs=len(texts))
        def create(**kwargs):
            require(kwargs["input"] == texts and kwargs["model"] == EMBED, "Cache plan changed")
            response = client.embeddings.create(**kwargs)
            ledger.finish(call, response)
            return response
        service = Embeddings(Row(embeddings=Row(create=create)))
        service.embed(texts)
        require(len(service.calls) == 1, "Missing preparation usage")
        return [call]


class Observer:
    def __init__(self, request, ledger, local, fixture, control=False):
        self.req, self.ledger, self.local, self.fixture = request, ledger, local, fixture
        self.calls, self.rounds = [], []
        self.control = control
        self.expanded = None
        self.validation = None
        self.references = []
        self.claim_refs = []

    def expansion(self, req, suggestion):
        self.expanded = EXPAND(req, suggestion)
        return self.expanded

    def reserve(self, kind, limit=1):
        if kind != "search":
            if self.control:
                self.ledger.blocked = True
                raise ValueError("Unplanned paid operation on control")
        require(sum(c["kind"] == kind for c in self.calls) < limit, "Pair limit")
        call = self.ledger.reserve(kind, MAX_COST[kind])
        self.calls.append(call)
        return call

    def capture(self, *args, **kwargs):
        result = rag_search(*args, **kwargs)
        self.rounds.append(dict(hits=result["results"], cache_hit=result["cache_hit"],
                                timings={k: v for k, v in result.items() if k.endswith("_s")}))
        return result

    def validate(self, req, draft, included, songs):
        self.validation = "failed"
        for song in draft.songs:
            for claim in song.claims:
                start = len(self.references)
                for key in claim.evidence:
                    c = included.get(key)
                    self.references.append(bool(c and c.song_id == song.song_id and c.section != "facts"))
                self.claim_refs.append(bool(claim.evidence) and all(self.references[start:]))
        result = validate_answer(req, draft, included, songs)
        self.validation = "passed" if result else "abstained"
        return result

    @contextmanager
    def index(self, cfg):
        with ExitStack() as stack:
            idx = None if self.fixture else stack.enter_context(connect(cfg))
            def query(**kwargs):
                filters = {k: {"$eq": self.req[k]} for k in ("language","song_id") if self.req[k]}
                require(kwargs["namespace"] == self.req["strategy"] and kwargs["filter"] == (filters or None)
                        and kwargs["top_k"] == (5 if self.req["retrieval"] == "dense" else 10), "Search scope")
                call = self.reserve("search", 2 if self.req["pipeline"] == "agentic" else 1)
                if self.fixture:
                    hits = [Row(id=k, metadata=metadata(c), score=.5)
                            for k, c in self.local[kwargs["namespace"]].items()
                            if all(getattr(c, f) == v["$eq"] for f,v in filters.items())]
                    return Row(matches=hits[:kwargs["top_k"]])
                response = idx.query(**kwargs)
                call["units"] = getattr(getattr(response,"usage",None), "read_units", None)
                return response
            yield Row(query=query)

    @contextmanager
    def client(self, **kwargs):
        require(kwargs["max_retries"] == 0, "SDK retries")
        with ExitStack() as stack:
            sdk = None if self.fixture else stack.enter_context(SDK(**kwargs))
            def chat(**params):
                fmt = params["response_format"]
                kind, cap = {"Grade": ("grade",1000), "Rewrite": ("rewrite",120),
                             "melora_readings": ("generate",1000)}[fmt["json_schema"]["name"]]
                require(params["model"] == MODEL and params["max_tokens"] <= cap and
                        params["extra_body"]["provider"]["allow_fallbacks"] is False and
                        count(serialize(params["messages"])) + count(serialize(fmt)) + 100 <= 9000,
                        "Chat guard")
                require(kind == "generate" or self.req["pipeline"] == "agentic", "Pipeline scope")
                call = self.reserve(kind, 2 if kind == "grade" else 1)
                call["requested"] = MODEL
                response = (fixture_chat(kind, json.loads(params["messages"][1]["content"]), self.req)
                            if self.fixture else sdk.chat.completions.create(**params))
                self.ledger.finish(call, response)
                if not self.fixture:
                    call["provider_response"] = response.model_dump(mode="json")
                if response.choices:
                    call["content"] = response.choices[0].message.content
                    call["finish"] = response.choices[0].finish_reason
                return response

            def embed(**params):
                require(not self.fixture and self.expanded and self.expanded != self.req["question"]
                        and params["model"] == EMBED and params["input"] == [self.expanded]
                        and count(self.expanded) <= 512, "Only validated rewrites may miss")
                call = self.reserve("embedding")
                call["requested"] = EMBED
                result = sdk.embeddings.create(**params)
                self.ledger.finish(call, result)
                return result
            yield Row(chat=Row(completions=Row(create=chat)), embeddings=Row(create=embed))

    def run(self):
        with ExitStack() as stack:
            for module in (rag, agentic):
                for name, obj in dict(search=self.capture, connect=self.index, openai=Row(OpenAI=self.client),
                                      validate_answer=self.validate).items():
                    stack.enter_context(patch.object(module, name, obj))
                if self.fixture:
                    stack.enter_context(patch.object(module, "load_config", lambda: Row(router_key="", base_url="")))
                    stack.enter_context(patch.object(module, "check_generation", lambda *args: None))
                    stack.enter_context(patch.object(module, "check_price", lambda *args: None))
            if self.fixture:
                stack.enter_context(patch.object(Embeddings, "cached", lambda *_: [1.0]*1536))
            stack.enter_context(patch.object(agentic,"expand", self.expansion))
            return rag.ask(self.req, live=True, cache_only=self.req["pipeline"] == "traditional")


rag_search = rag.search
validate_answer = rag.validate_answer


def fixture_chat(kind, payload, req):
    """Artificial provider data, independent of labels. Never used in a live run."""
    if kind == "grade":
        data = dict(judgments=[dict(chunk_id=e["chunk_id"], verdict="suitable", reason="supports_request")
                               for e in payload["evidence"]], sufficient=True, reason="supported")
    elif kind == "rewrite":
        data = dict(terms=[])
    else:
        c = next(item for item in payload["passages"] if item["section"] != "facts")
        data = dict(status="answered", songs=[dict(song_id=c["song_id"], claims=[dict(
            aspect="meaning" if req["mode"] == "decode" else "fit",
            text="Offline fixture only.", evidence=[c["chunk_id"]])])])
    return Row(model=MODEL, usage=None, choices=[Row(finish_reason="stop",message=Row(content=json.dumps(data)))])

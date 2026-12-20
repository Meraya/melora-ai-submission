"""One request-scoped StateGraph. Clients and credentials stay outside graph state."""
from contextlib import ExitStack
from dataclasses import dataclass
from time import perf_counter
from typing import TypedDict

import openai
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from pydantic import Field

from .chunking import Chunk, count
from .citations import validate_answer
from .config import CheckError, load_config
from .context_builder import assemble
from .embeddings import Embeddings, check_price
from .generation import MODEL, check_generation, generate
from .grading import Grade, accepted, decide, expand, requested_count, vocabulary
from .prompts import VERSIONS
from .rag import catalog, resolve
from .rag_models import Draft, Report, Request, Settings
from .retrieval import Result, search
from .vector_store import artifacts, connect


@dataclass(frozen=True)
class Models:
    grader: str = MODEL
    rewriter: str = MODEL
    generator: str = MODEL


class Original(Request, frozen=True):
    """Resolved once, including all original filters and retrieval options."""


class AgentReport(Report):
    trace: list[dict] = Field(default_factory=list)


class State(TypedDict, total=False):
    original: Original
    query: str
    rewritten: str
    target: int | None
    report: AgentReport  # retrieved evidence, final answer, metrics, trace and stop reason
    counts: dict[str, int]
    grade: Grade | None
    sufficient: bool
    passages: list[dict]
    included: dict[str, Chunk]
    draft: Draft
    route: str


LIMITS = dict(retrieve=2, grade=2, rewrite=1, generate=1, llm=4, embedding=2)


def consume(state, kind):
    counts = state["counts"]
    keys = [kind, "llm"] if kind in ("grade", "rewrite", "generate") else [kind]
    if any(counts[k] >= LIMITS[k] for k in keys):
        raise CheckError("Execution limit")
    for key in keys:
        counts[key] += 1


def compatible(req, song):
    return ((not req.song_id or song.song_id == req.song_id)
            and (not req.language or song.language == req.language)
            and (not req.intensity or song.emotional_intensity == req.intensity))


def stop(report, status, reason):
    report.status, report.summary = status, reason
    return "abstain"


class Workflow:
    def __init__(self, data, live, settings, cache_only, models, stack):
        self.data, self.live, self.settings = data, live, settings
        self.cache_only, self.models, self.stack = cache_only, models, stack
        self.client = self.index = None
        self.cache = Embeddings()

    def validate_request(self, state, event):
        report = state["report"]
        try:
            data = self.data.model_dump() if isinstance(self.data, Request) else dict(self.data)
            req = Request.model_validate({"retrieval": "hybrid", **data})
        except (TypeError, ValueError):
            return "abstain"
        report.mode = req.mode
        if len(req.question) > self.settings.max_input:
            return stop(report, "invalid_request", "Question exceeds the input limit.")
        self.songs = catalog()
        problem = resolve(req, self.songs)
        state.update(original=Original(**req.model_dump()), query=req.question,
                     target=requested_count(req.question) if req.mode == "discover" else None)
        event.update(original=req.question, song_id=req.song_id, language=req.language,
                     intensity=req.intensity, requested_count=state["target"])
        report.metrics.update(requested_retrieval=req.retrieval, strategy=req.strategy,
                              top_k=req.top_k, dense_depth=req.dense_depth, sparse_depth=req.sparse_depth,
                              rrf_k=req.rrf_k, prompt=VERSIONS[req.mode], model=self.models.generator,
                              context_limit=self.settings.context_tokens)
        if problem:
            return stop(report, *problem)
        if not any(compatible(req, s) for s in self.songs.values()):
            return stop(report, "insufficient_evidence", "No recording satisfies all selected filters.")
        if state["target"] is not None and not 1 <= state["target"] <= 3:
            return stop(report, "invalid_request", "Please request one to three recommendations.")
        self.local = artifacts()
        if not self.live:
            report.status, report.summary = "dry_run", "Validated offline. No retrieval or model calls."
            return END
        return "retrieve"

    def prepare(self, req):
        self.cfg = load_config()
        for model in dict.fromkeys(vars(self.models).values()):
            check_generation(self.cfg, model)
        self.client = self.stack.enter_context(openai.OpenAI(
            api_key=self.cfg.router_key, base_url=self.cfg.base_url, timeout=30, max_retries=0))
        if req.retrieval != "sparse":
            self.index = self.stack.enter_context(connect(self.cfg))

    def retrieve(self, state, event):
        req, report = state["original"], state["report"]
        consume(state, "retrieve")
        event.update(round=state["counts"]["retrieve"], query=state["query"], method=req.retrieval)
        report.retrieved, report.included, report.omitted = [], [], {}
        for key in ("included", "retrieved", "context_tokens"):
            report.metrics.pop(key, None)
        state.update(grade=None, sufficient=False, included={}, passages=[])
        before = len(self.cache.calls)
        if req.retrieval != "sparse":
            cached = self.cache.cached(state["query"]) is not None
            event.update(cache_hit=cached, embedding_model=self.cache.model)
            self.cache.client = None
            if not cached and (self.cache_only or count(state["query"]) > 512):
                event["reason"] = "Unapproved embedding cache miss or query over budget"
                raise CheckError("Embedding unavailable")
        if self.client is None:
            self.prepare(req)
        if event.get("cache_hit") is False:
            check_price(self.cfg)
            consume(state, "embedding")
            self.cache.client = self.client
            event["embedding"] = dict(requested=self.cache.model, reported_usd=None)
        try:
            raw = search(self.index, self.local, self.cache, state["query"], req.strategy, req.top_k,
                         language=req.language, song_id=req.song_id, retrieval=req.retrieval,
                         dense_depth=req.dense_depth, sparse_depth=req.sparse_depth, rrf_k=req.rrf_k)
        finally:
            if len(self.cache.calls) > before:
                event["embedding"] = self.cache.calls[-1]
        hits = [Result.model_validate(item) for item in raw["results"]]
        report.retrieved = hits
        event["chunks"] = [h.chunk_id for h in hits]
        if len(hits) > req.top_k or len(set(event["chunks"])) != len(hits):
            raise ValueError("Invalid retrieval")
        event["timings"] = {k: v for k, v in raw.items() if k.endswith("_s")}
        report.metrics.update(retrieval=req.retrieval, retrieval_s=report.metrics.get("retrieval_s", 0)
                              + raw["total_s"])
        return "grade_evidence"

    def grade_evidence(self, state, event):
        req, report = state["original"], state["report"]
        rows = self.local[req.strategy]
        eligible = {}
        for hit in report.retrieved:
            c = rows[hit.chunk_id]
            if (c.text != hit.passage or c.song_id != hit.song_id or c.language != hit.language
                    or c.review_status != "approved"):
                raise ValueError("Evidence mismatch")
            if compatible(req, self.songs[c.song_id]):
                eligible[c.chunk_id] = c
            else:
                report.omitted[c.chunk_id] = "metadata conflict"
        event.update(round=state["counts"]["retrieve"], excluded=dict(report.omitted))
        keep = set()
        if eligible:
            consume(state, "grade")
            usage = event["usage"] = dict(requested=self.models.grader)
            data = dict(request=req.model_dump(), requested_count=state["target"],
                        evidence=[dict(chunk_id=c.chunk_id, song_id=c.song_id, section=c.section,
                                       language=c.language, text=c.text,
                                       intensity=self.songs[c.song_id].emotional_intensity)
                                  for c in eligible.values()])
            grade = decide(self.client, "grade-v1", self.models.grader, data, usage)
            keep = accepted(grade, eligible)
            state["grade"] = grade
            event["grade"] = grade.model_dump()
        else:
            event["reason"] = "No eligible evidence"
        selected = []
        for hit in report.retrieved:
            if hit.chunk_id in keep and compatible(req, self.songs[hit.song_id]):
                selected.append(hit)
            else:
                report.omitted.setdefault(hit.chunk_id, "rejected by grader")
        context = Report(retrieved=selected)
        passages, included = assemble(context, rows, self.settings.context_tokens)
        report.omitted.update(context.omitted)
        report.metrics.update(context.metrics, retrieved=len(report.retrieved))
        supports = {c.song_id for c in included.values() if c.section != "facts"}
        enough = bool(state["grade"] and state["grade"].sufficient
                      and len(supports) >= (state["target"] or 1) and not context.omitted)
        state.update(sufficient=enough, passages=passages, included=included)
        if not enough:
            report.metrics.update(included=0, context_tokens=0)
        event.update(sufficient=enough, selected=list(included), omitted=dict(report.omitted),
                     supported_songs=len(supports))
        if enough:
            report.included = list(included)
            return "generate_answer"
        if not state["counts"]["rewrite"]:
            if vocabulary(req):
                return "rewrite_query"
            event["reason"] = "No safe expansion available"
        return self.insufficient(state)

    @staticmethod
    def insufficient(state):
        n = state["target"]
        reason = (f"Not enough suitable evidence for {n} recommendations." if n
                  else "The evidence cannot support this request with the selected constraints.")
        return stop(state["report"], "insufficient_evidence", reason)

    def rewrite_query(self, state, event):
        req = state["original"]
        terms = vocabulary(req)
        consume(state, "rewrite")
        usage = event["usage"] = dict(requested=self.models.rewriter)
        suggestion = decide(self.client, "rewrite-v1", self.models.rewriter,
                            dict(request=req.model_dump(), allowed=terms,
                                 gap=state["grade"].reason if state["grade"] else "empty"), usage)
        query = expand(req, suggestion)
        if not query:
            event["reason"] = "No useful change"
            return self.insufficient(state)
        state.update(query=query, rewritten=query)
        event["rewritten"] = query
        return "retrieve"

    def generate_answer(self, state, event):
        consume(state, "generate")
        event["evidence"] = list(state["included"])
        usage = event["usage"] = dict(requested=self.models.generator)
        try:
            state["draft"] = generate(self.client, state["original"], state["passages"],
                                      self.settings, usage, model=self.models.generator)
        finally:
            usage["reported_usd"] = usage.pop("generation_usd", None)
            if "generation_s" in usage:
                state["report"].metrics["generation_s"] = usage["generation_s"]
        event["status"] = state["draft"].status
        return "validate_citations"

    def validate_citations(self, state, event):
        report, draft = state["report"], state["draft"]
        answers = validate_answer(state["original"], draft, state["included"], self.songs)
        event["citations"] = "passed" if answers else "not_applicable"
        if not answers or (state["target"] and len(answers) != state["target"]):
            return self.insufficient(state)
        report.songs, report.status = answers, draft.status
        report.citations = event["citations"] = "passed"
        report.summary = answers[0].claims[0].text
        return END

    def abstain(self, state, event):
        event["reason"] = state["report"].summary
        return END

    def handle_error(self, state, event):
        event.update(reason=state["report"].summary, status=state["report"].status)
        return END

    def node(self, name):
        def run(state: State):
            start = perf_counter()
            event = {"stage": name}
            report = state["report"]
            try:
                route = getattr(self, name)(state, event)
            except Exception as exc:
                invalid = isinstance(exc, (ValueError, KeyError, TypeError))
                report.status = "validation_failed" if invalid else "service_error"
                report.summary = f"Stopped at {name.replace('_', ' ')}. No answer was released."
                report.songs = []
                if name == "validate_citations":
                    report.citations = event["citations"] = "failed"
                event["status"] = report.status
                route = "handle_error"
            event.update(route=route, seconds=perf_counter()-start)
            if "usage" in event:
                event["usage"].setdefault("reported_usd", None)
            report.trace.append(event)
            state["route"] = route
            return state
        return run

    def compile(self):
        graph = StateGraph(State)
        routes = {
            "validate_request": ["retrieve", "abstain", END],
            "retrieve": ["grade_evidence"],
            "grade_evidence": ["generate_answer", "rewrite_query", "abstain"],
            "rewrite_query": ["retrieve", "abstain"],
            "generate_answer": ["validate_citations"],
            "validate_citations": [END, "abstain"],
        }
        for name in [*routes, "abstain", "handle_error"]:
            graph.add_node(name, self.node(name))
        graph.add_edge(START, "validate_request")
        for name, targets in routes.items():
            graph.add_conditional_edges(name, lambda s: s["route"], [*targets, "handle_error"])
        for name in ("abstain", "handle_error"):
            graph.add_edge(name, END)
        return graph.compile()


def ask_agentic(data, *, live=False, settings=Settings(), cache_only=False, models=Models()):
    start = perf_counter()
    with tracing_context(enabled=False), ExitStack() as stack:
        flow = Workflow(data, live, settings, cache_only, models, stack)
        result = flow.compile().invoke(
            dict(report=AgentReport(), counts=dict.fromkeys(LIMITS, 0)), {"recursion_limit": 12})
    report = result["report"]
    usage = [e[k] for e in report.trace for k in ("usage", "embedding") if k in e]
    costs = [u.get("reported_usd") for u in usage]
    chat = [e["usage"] for e in report.trace if "usage" in e]
    metrics = report.metrics
    metrics.update(pipeline="agentic", counts=result["counts"], total_s=perf_counter()-start,
                   reported_usd=sum(costs) if costs and None not in costs else None,
                   cache_hits=sum(e.get("cache_hit") is True for e in report.trace),
                   cache_misses=sum(e.get("cache_hit") is False for e in report.trace))
    for field in ("input_tokens", "output_tokens"):
        metrics[field] = sum(u[field] for u in chat) if chat and all(
            u.get(field) is not None for u in chat) else None
    return report

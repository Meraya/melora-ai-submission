"""Traditional RAG composes retrieval and context preparation before guarded generation."""
from contextlib import nullcontext
from time import perf_counter

import openai
from langchain_core.runnables import RunnableLambda, RunnableSequence
from langsmith import tracing_context

from .citations import validate_answer
from .config import load_config
from .context_builder import assemble
from .corpus import identity_key, load_corpus
from .embeddings import Embeddings, check_price
from .generation import MODEL, check_generation, generate
from .ingestion import CORPUS
from .prompts import VERSIONS
from .rag_models import Request, Report, Settings
from .retrieval import Result, search
from .vector_store import artifacts, connect


def catalog():
    return {s.song_id: s for s in load_corpus(CORPUS, mode="approved")}


def resolve(req, songs):
    if req.title:
        matches = [s.song_id for s in songs.values()
                   if identity_key(req.title) in {identity_key(t) for t in [s.title, *s.aliases]}
                   and (not req.song_id or req.song_id == s.song_id)]
        if len(matches) > 1:
            return "invalid_request", "Several recordings match. Select the intended song ID."
        if not matches:
            return "out_of_corpus", "That recording is outside this curated collection."
        req.song_id = matches[0]
    if req.song_id and req.song_id not in songs:
        return "out_of_corpus", "That recording is outside this curated collection."


def pipeline(req, songs, local, index, embeddings, client, settings, report):
    m = report.metrics

    def retrieve(request: Request):
        m["retrieval_status"] = "started"
        return search(index, local, embeddings, request.question, request.strategy, request.top_k,
                      language=request.language, song_id=request.song_id, retrieval=request.retrieval,
                      dense_depth=request.dense_depth, sparse_depth=request.sparse_depth, rrf_k=request.rrf_k)

    def prepare_context(raw):
        report.retrieved = [Result.model_validate(r) for r in raw["results"]]
        m.update({k: v for k, v in raw.items() if k not in
                  {"query", "strategy", "filters", "results", "total_s"}})
        m["retrieval_status"] = "complete"
        m["retrieval"] = req.retrieval
        m["retrieval_s"] = raw["total_s"]
        start = perf_counter()
        context = assemble(report, local[req.strategy], settings.context_tokens)
        m["context_s"] = perf_counter()-start
        return context

    # Provider clients stay in the request closure, outside runnable inputs.
    with tracing_context(enabled=False):
        evidence = RunnableSequence(RunnableLambda(retrieve), RunnableLambda(prepare_context))
        passages, included = evidence.invoke(req)

    report.status = "insufficient_evidence"
    report.summary = "The retrieved passages don’t support a reading for this request."
    if not any(c.section != "facts" for c in included.values()):
        return
    draft = generate(client, req, passages, settings, m)
    start = perf_counter()
    try:
        answers = validate_answer(req, draft, included, songs)
    finally:
        m["citation_s"] = perf_counter()-start
    if answers:
        report.songs = answers
        report.status = draft.status
        report.citations = "passed"
        report.summary = answers[0].claims[0].text


def ask(data, *, live=False, settings=Settings(), cache_only=False):
    if isinstance(data, dict) and "pipeline" in data:
        data = data.copy()
        mode = data.pop("pipeline")
        if mode == "agentic":
            from .agentic import ask_agentic
            return ask_agentic(data, live=live, settings=settings, cache_only=cache_only)
        if mode != "traditional":
            return Report()
    start = perf_counter()
    report = Report()
    m = report.metrics
    try:
        try:
            req = Request.model_validate(data)
        except ValueError:
            return report
        req = req.model_copy()
        report.mode = req.mode
        if len(req.question) > settings.max_input:
            report.summary = f"Please use at most {settings.max_input} characters."
            return report
        m.update(requested_retrieval=req.retrieval, strategy=req.strategy, top_k=req.top_k, model=MODEL, prompt=VERSIONS[req.mode],
                 temperature=settings.temperature, output_cap=settings.max_output,
                 context_limit=settings.context_tokens)
        songs = catalog()
        problem = resolve(req, songs)
        if problem:
            report.status, report.summary = problem
            return report
        local = artifacts()
        if not live:
            report.status = "dry_run"
            report.summary = "Valid request. No search or generation performed."
            return report
        cfg = load_config()
        check_generation(cfg)
        sparse = req.retrieval == "sparse"
        with openai.OpenAI(api_key=cfg.router_key, base_url=cfg.base_url,
                           timeout=30, max_retries=0) as client, (nullcontext() if sparse else connect(cfg)) as index:
            embeddings = Embeddings(None if cache_only else client)
            if not sparse and not cache_only and embeddings.cached(req.question) is None:
                check_price(cfg)
            try:
                pipeline(req, songs, local, index, embeddings, client, settings, report)
            finally:
                m["usage"] = embeddings.calls
        return report
    except ValueError:
        report.status, report.citations = "validation_failed", "failed"
        report.summary = "Couldn’t validate this response. No generated claims are shown."
        report.songs = []
    except Exception as exc:
        report.status = "service_error"
        code = getattr(exc, "status_code", None)
        report.summary = {401: "Authentication failed. Check local credentials.",
                          429: "Rate limit reached. Please wait before submitting again.",
                          402: "Check the provider’s available credits."}.get(
                              code, "Service unavailable. Check configuration and connectivity.")
        report.songs = []
    finally:
        if m.get("retrieval_status") == "started":
            m["retrieval_status"] = "failed"
            report.status = "service_error"
            report.summary = f"{m['requested_retrieval'].capitalize()} retrieval failed. No answer generated."
        m["total_s"] = perf_counter()-start
        costs = [u["reported_usd"] for u in m.get("usage", [])]
        if "generation_s" in m:
            costs.append(m.get("generation_usd"))
        m["reported_usd"] = sum(costs) if costs and None not in costs else None
    return report

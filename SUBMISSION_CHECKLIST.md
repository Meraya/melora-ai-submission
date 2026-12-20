# Melora AI · Week 2 submission checklist

See the [assignment report](ASSIGNMENT_REPORT.md) and [demonstration script](DEMO_SCRIPT.md). Historical revision identifiers in the technical evidence refer to the original experiments and development checkpoints. This snapshot has independent history.

## 1. What the course asks for

The requirements below summarize the original course brief. The [project specification](PROJECT_SPEC.md) and [engineering instructions](AGENTS.md) govern subsequent project decisions.

- **Part 1 · Primer and framework.** Supply the one-line use case and six fields below. Keep each field to one or two sentences. Specify the corpus, a faithfulness target and a latency ceiling.
- **Part 2 · Build.** Select an appropriate framework and build a working application that chunks, embeds, stores and retrieves a corpus and generates cited answers. Make the design decisions and evaluation evidence explicit.
- **Part 3 · Use case.** Melora uses the permitted custom option on Track 2. The four suggested example applications are alternatives. The notes do not require building all four, using Nebius credits or adding Graph RAG.

The five-minute walkthrough is a demonstration plan.

## 2. Submission-ready framework

**Use case.** My RAG app helps music lovers answer questions about song meanings and emotional fit from Melora's 15 reviewed English, Hindi and Telugu song profiles in Streamlit, targeting at least 95% claim faithfulness and 85% answer relevance with P95 latency at or below 10 seconds.

| Field | Answer |
| --- | --- |
| Corpus | The owner maintains [15 approved JSON profiles](data/songs.json), five per language, with original interpretations, situations and linked factual sources. The frozen profiles are the retrieval source of truth. |
| Ingestion and cleaning | Python validates approved records, checks identities and sources, normalizes Unicode and whitespace and preserves field offsets and provenance. Drafts and unauthorized lyrics are excluded. |
| Ingestion and freshness | Local scripts support manual ingestion and compatible indexing. Weekly editorial review and searchability within 24 hours of approval are design targets with no measured service guarantee. |
| Chunking and embedding | Section chunks target 100–200 tokens to keep related ideas together, compared with 150-token windows overlapping by 30. OpenRouter's `openai/text-embedding-3-small` produces 1,536-dimensional vectors for semantic matching, validated against the stored index. |
| Retrieve | Default B uses Pinecone cosine search over `section-100-200` for up to five passages with applicable recording and language filters. Hybrid combines ten candidates per branch from dense search and local BM25 using reciprocal rank fusion, deduplicates chunk IDs and returns up to five. |

**Approved MVP.** B uses Traditional RAG and `openai/gpt-4.1-mini` via OpenRouter. D remains selectable in Research Studio. The [Step 11 approval](PROJECT_SPEC.md#step-11-approved-mvp-architecture) supersedes the pending decision in the historical report.

## 3. Requirement-to-evidence map

Implementation paths beginning with `src/` below use the repository root. Test filenames are under [tests/](tests/). Demo actions refer to the walkthrough in section 6. Measurements are from saved evidence unless marked as Step 12 checks.

| Requirement | Implementation and supporting document | Test and actual evidence | Demonstration | Status and gap |
| --- | --- | --- | --- | --- |
| One-line use case, success targets and interface | [app.py](app.py), [README](README.md), [framework](PROJECT_SPEC.md#assignment-framework) | `test_ui.py` checks drafts and navigation. B met all six evaluation targets. | D1 · Read the one-liner and show both modes. | Ready here. The README introduction alone omits numeric targets. |
| Select a corpus and identify ownership, sources, format and languages | [data/songs.json](data/songs.json), [corpus.py](src/melora/corpus.py), [corpus review](CORPUS_REVIEW.md) | `test_corpus.py` checks duplicate identities, approval and sources. 15 approved profiles and 29 references. | D2 · Inspect SONG-003 and its source fields. | Implemented. External language evidence remains unresolved for 009–011 and 013–014. |
| Ingest and clean | [validate_corpus.py](scripts/validate_corpus.py), [ingestion.py](src/melora/ingestion.py), [chunk review](CHUNK_REVIEW.md) | `test_corpus.py` and `test_chunking.py` cover malformed batches, Unicode and reconstruction. Both strategies reproduced all 15 texts. | D2 · Trace a JSON field to its labeled passage. | Implemented. No general translation pipeline. |
| Define ingestion cadence and freshness SLA | [index_corpus.py](scripts/index_corpus.py), [vector_store.py](src/melora/vector_store.py), [freshness plan](PROJECT_SPEC.md#assignment-framework) | `test_dense.py` checks sync, conflicts and timeouts. The recorded dry run found 99 cached document vectors. | D2 · Explain compatibility checks and separate versions. Do not write to the index. | Manual process. Stale IDs require reconciliation. Scheduled refresh and the 24-hour target are unverified. |
| Chunk and explain strategy | [build_chunks.py](scripts/build_chunks.py), [chunking.py](src/melora/chunking.py), [examples](CHUNK_REVIEW.md) | `test_chunking.py` checks boundaries and coverage. Fixed produced 49 chunks and sections 50, with zero empty or duplicate IDs. | D2 · Compare a split thought with a section in Q13. | Implemented. Coherence has no independent score. |
| Embed and persist | [embeddings.py](src/melora/embeddings.py), [vector_store.py](src/melora/vector_store.py), [retrieval evidence](RETRIEVAL_REVIEW.md) | `test_dense.py` and `test_setup_pinecone.py` cover dimension checks, caching and safe setup. Step 6 verified 49 + 50 records across two namespaces of one index. | D2 · Show recorded dimensions, counts and cache behavior. | Verified historically. No current service check in Step 12. |
| Retrieve relevant passages and filter | [retrieval.py](src/melora/retrieval.py), [sparse_retrieval.py](src/melora/sparse_retrieval.py), [hybrid review](HYBRID_RETRIEVAL_REVIEW.md) | `test_hybrid.py` checks filters, rank fusion and depth. All configurations achieved 18/18 evidence and song hits. | D3 · Inspect ranks and compare language-filtered results. | Implemented. Filtering by recording language does not demonstrate multilingual query understanding. |
| Generate grounded answers with citations | [rag.py](src/melora/rag.py), [generation.py](src/melora/generation.py), [citations.py](src/melora/citations.py), [RAG review](RAG_REVIEW.md) | `test_rag.py` checks invalid claims, omitted passages and identity. All 436 submitted references resolved. Review found 22 unsupported or contradicted released claims. | D4 · Follow a claim to evidence and distinguish interpretation from fact. | Implemented. Structural checks cannot guarantee semantic support. |
| Select Track 2 and demonstrate a framework | [rag.py](src/melora/rag.py), [agentic.py](src/melora/agentic.py), [grading.py](src/melora/grading.py), [dependencies](pyproject.toml), [agentic review](AGENTIC_RAG_REVIEW.md) | `test_agentic.py` exercises direct, adaptive, exhausted and invalid paths. D graded 18/18 eligible requests and rewrote 0/18. | D5 · Show the StateGraph, evidence decision and one-rewrite limit. | Step 12B added LangChain Core for Traditional RAG after the live evaluation. LangGraph controls D. See [offline evidence](#9-step-12b-reconciliation). |
| Explain retrieval quality, evaluation and abstention | [questions](data/evaluation/questions.json), [evaluation metrics](src/melora/evaluation_metrics.py), [review utility](scripts/review_evaluation.py), [report](FINAL_EVALUATION_REPORT.md) | `test_evaluation.py` and `test_review_evaluation.py` cover denominators, masking, import and failures. 80 unique pairs, 502 judgments and 8/8 correct control abstentions. | D5–D6 · Show controls and the A–D comparison. | Measured. Limits and reviewer provenance below. |

## 4. Project scope beyond the supplied course minimum

| Capability | Implementation, tests and supporting evidence | Demonstration | Status and gap |
| --- | --- | --- | --- |
| Decode, Discover, themes and Research Studio | [app.py](app.py), [presentation.py](src/melora/ui/presentation.py), `test_ui.py`, [UI review](UI_DESIGN_REVIEW.md). B released 18/18 eligible answers. | D3–D4 · Show the recommendation, alternate reading, theme switch, citations and timings. | Implemented. A dedicated two-song comparison requiring evidence for both was a stretch idea. No dedicated mode or formal comparison cases were found. |
| Apple Music listening | [playback.py](src/melora/ui/playback.py), `test_playback.py`, [browser record](UI_DESIGN_REVIEW.md#step-11b-apple-music-playback). 15/15 titles and Play controls verified. Timers advanced for Delicate, Iktara and Inkem Inkem Inkem Kaavaale in muted Chrome. | D4 · Show the saved check and external fallback. Test sound separately with permission. | Implemented. **Audible playback on the owner's Mac is unverified.** Full tracks, other regions and devices remain unverified. Apple controls access. |
| Long-term multi-agent vision | [Roadmap](PRODUCT_ROADMAP.md) includes a Mermaid diagram, orchestration, interpretation, emotion, communication, cultural context, discovery, audio intelligence, personalization, research and evidence review. | D7 · Contrast today's bounded workflow with the planned specialists. | Planned only. No implementation, tests or measured outcomes for multi-agent routing, Neo4j, Graph RAG, audio analysis or memory. Future corpus sizes are indicative. |

## 5. Measured comparison to present

[Evaluation protocol and denominators](EVALUATION_REVIEW.md) · [Approved questions](EVALUATION_DATASET_REVIEW.md) · [Five charts and error analysis](FINAL_EVALUATION_REPORT.md)

| Run | Chunking / retrieval / pipeline | Chunk / song recall@5 | Released and validated | Supported claims | End-to-end relevance | Suitable / clear | Median / P95 seconds | USD per 20 attempts |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | Fixed / dense / traditional | 80.19% / 98.15% | 18/18 | 90/104 | 32/36 | 16/20 | 5.405 / 10.521 | 0.01986480 |
| **B** | **Section / dense / traditional** | **86.57% / 93.52%** | **18/18** | **97/100** | **34/36** | **16/18** | **5.304 / 7.404** | **0.01896440** |
| C | Section / hybrid / traditional | 83.33% / 93.52% | 16/18 | 80/84 | 29/36 | 12/14 | 5.611 / 9.317 | 0.01820600 |
| D | Section / hybrid / LangGraph | 83.33% / 93.52% | 17/18 | 75/76 | 34/36 | 12/12 | 6.472 / 10.270 | 0.02633520 |

- **Decision.** B alone met all six project targets. It reached 100% Hit@5 against 85%, 97% faithfulness against 95%, 94.44% relevance against 85%, 100% response validity, 100% control abstention and P95 below 10 seconds. D screened out an inappropriate Q13 suggestion but missed response validity and latency. No live rewrite benefit was measured.
- **Denominators.** Three suppressed drafts earned zero end-to-end relevance. The 69 releases earned 129/138 points versus 129/144 overall. Faithfulness covers 364 released claims. Suitability excludes five ambiguous recommendations. D offered 12 suggestions compared with B's 20. Controls are separate from the 18 answerable questions per configuration.
- **Usage.** 90 chat calls cost $0.08337040. Shared embeddings added $0.00000440 for a total of $0.08337480. All 75 retrieval lookups used cached embeddings. Pinecone reported 75 read units with dollar cost unavailable. P95 is the maximum of 18 times per configuration. Network, setup and model variation remain possible.
- **Provenance.** AI-assisted blinded semantic assessment with human editorial approval following guided review. ChatGPT proposed all 502 ratings and the owner approved them unchanged before unmasking. No independent human annotation or inter-rater agreement measurement was performed.
- **Scope.** One run per pair, 15 recordings, 20 questions including seven previously explored, subjective readings and correlated claims. No statistical significance analysis. The results cannot establish artist intent or predict a recipient's reaction.

## 6. Five-minute demonstration outline

Use the [prepared script](DEMO_SCRIPT.md) for recording. This earlier outline maps the evidence table to a five-minute walkthrough. These steps use saved evidence and local files. Live AI submissions and Apple playback require separate access.

| Time | Action |
| --- | --- |
| D1 · 0:00–0:30 | Explain the need to express a feeling through music. Give the one-liner and introduce Track 2. |
| D2 · 0:30–1:15 | Show the corpus, two chunk strategies, vector dimensions, approved B settings and manual refresh limits. |
| D3 · 1:15–2:15 | Use the report's Q13 restrained-attraction example. Compare the identical C/D ranking with D's rejection of the intense recording. Show the language and intensity controls. |
| D4 · 2:15–3:00 | Walk through Q05's Kadalalle interpretation, a valid citation and its disputed conclusion. Show where listening is available and disclose the muted test. |
| D5 · 3:00–3:45 | Trace LangGraph retrieval, grading, optional rewrite, generation and validation. Show Q19's unknown song and Q20's incompatible filters. Label retry behavior as mock-tested. |
| D6 · 3:45–4:45 | Show the report charts. Explain why B and D tied on relevance despite different coverage, cost and latency. State the assessment method and limitations. |
| D7 · 4:45–5:00 | Show the roadmap diagram. Identify Graph RAG and specialist agents as future work. |

## 7. Included materials

The [setup guide](README.md) covers the application, locked environment, approved corpus and offline checks. The [development log](DEVELOPMENT_LOG.md) preserves the original README, including experiments and detailed reproduction instructions. Review the [five charts](assets/evaluation/) alongside the final report. The private experiment records and individual ratings required for chart regeneration are excluded.

## 8. Step 12 verification record

Started on clean `main` at `64c256f`. The offline suite passed **273 tests in 2.20 seconds**. The saved approval and result fingerprint check passed. No evaluation rerun, external service check, installation or application edit was needed.

From the existing Mac environment, reproduce the offline checks with

```sh
# Run from the repository root (the folder containing app.py).
.venv/bin/python -m pytest -q
git diff --check
git status --short
```

The original Step 12 check at `64c256f` had 273 passing tests. The same commands check the current revision.

## 9. Step 12B reconciliation

**Implemented after evaluation.** [Traditional RAG](src/melora/rag.py) now uses [RunnableSequence](https://reference.langchain.com/python/langchain-core/runnables/base/RunnableSequence) from the installed LangChain Core 1.9.5. During D2, show how `retrieve` passes ranked search data into `prepare_context`. The result contains prompt passages and a mapping from included IDs to approved chunks. The existing evidence gate, SDK generation and citation validation follow. During D5, contrast this fixed path with D's conditional LangGraph workflow. The two BM25 indexes are local keyword structures, independent of the two namespaces in Pinecone.

**Before and after.** A one-time offline comparison used the same mocked fixtures from [test_rag.py](tests/test_rag.py) on the original `64c256f` pipeline and the new sequence. With fixed clocks, all 14 cases matched on serialized reports (including evidence order, omissions, citations, status, claims and usage), search parameters, chat payloads and mock call counts. Cases covered A, B, C, sparse search, empty and facts-only results, a restrictive context budget, unknown recording, model abstention, invalid citation, timeout, inconsistent passage, retrieval error and partial evidence. The 14 comparisons are separate from the regression test count.

**Repeatable tests.** Run `.venv/bin/python -m pytest -q tests/test_rag.py tests/test_hybrid.py tests/test_agentic.py`. The sequence tests compare against direct assembly, prompt creation and validation, check abstention and verify tracing is disabled under an ambient tracing flag. [Provider fixtures](tests/test_hybrid.py) check one embedding lookup and one index query for dense and hybrid retrieval, neither for sparse retrieval, and one generation on success.

**Step 12B verification.** 115 focused tests passed. The full offline suite passed 280 tests in 2.28 seconds, including those focused tests. The corpus, dataset and recorded input and result fingerprints matched.

**Limits.** The 80 live pairs, 502 ratings and all reported performance measurements predate this change. Fixed clocks test functional parity only. Live latency, billing and model variability for this integration remain unmeasured. No experiment was rerun.

## 10. Course submission manifest

These 82 paths comprise the course snapshot. Local environments and generated outputs are excluded.

<details>
<summary>Files relative to the repository root</summary>

```text
.env.example
.gitignore
.python-version
.streamlit/config.toml
AGENTIC_RAG_REVIEW.md
AGENTS.md
ASSIGNMENT_REPORT.md
CHUNK_REVIEW.md
CORPUS_REVIEW.md
DEMO_SCRIPT.md
DEVELOPMENT_LOG.md
EVALUATION_DATASET_REVIEW.md
EVALUATION_REVIEW.md
FINAL_EVALUATION_REPORT.md
HYBRID_RETRIEVAL_REVIEW.md
PRODUCT_ROADMAP.md
PROJECT_SPEC.md
RAG_REVIEW.md
README.md
RETRIEVAL_REVIEW.md
SUBMISSION_CHECKLIST.md
UI_DESIGN_REVIEW.md
app.py
assets/branding/melora-mark.svg
assets/branding/soundwave.svg
assets/evaluation/answers.svg
assets/evaluation/cost.svg
assets/evaluation/latency.svg
assets/evaluation/retrieval.svg
assets/evaluation/support.svg
assets/styles/melora.css
data/evaluation/questions.json
data/songs.json
pyproject.toml
scripts/ask_melora.py
scripts/build_chunks.py
scripts/check_agentic.py
scripts/check_api.py
scripts/check_rag.py
scripts/compare_retrieval.py
scripts/evaluate.py
scripts/index_corpus.py
scripts/report_evaluation.py
scripts/review_evaluation.py
scripts/search_corpus.py
scripts/setup_pinecone.py
scripts/validate_corpus.py
src/melora/agentic.py
src/melora/chunking.py
src/melora/citations.py
src/melora/config.py
src/melora/context_builder.py
src/melora/corpus.py
src/melora/embeddings.py
src/melora/evaluation.py
src/melora/evaluation_metrics.py
src/melora/evaluation_providers.py
src/melora/generation.py
src/melora/grading.py
src/melora/ingestion.py
src/melora/prompts.py
src/melora/rag.py
src/melora/rag_models.py
src/melora/retrieval.py
src/melora/sparse_retrieval.py
src/melora/ui/__init__.py
src/melora/ui/playback.py
src/melora/ui/presentation.py
src/melora/vector_store.py
tests/test_agentic.py
tests/test_check_api.py
tests/test_chunking.py
tests/test_corpus.py
tests/test_dense.py
tests/test_evaluation.py
tests/test_hybrid.py
tests/test_playback.py
tests/test_rag.py
tests/test_review_evaluation.py
tests/test_setup_pinecone.py
tests/test_ui.py
uv.lock
```

</details>

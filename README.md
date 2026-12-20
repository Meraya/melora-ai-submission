# ![Melora waveform](assets/branding/melora-mark.svg) Melora AI

**Where melody meets meaning.**

*How do you share a song that hints at affection without making a declaration?*

A love song can express the right feeling at the wrong intensity. Melora helps listeners interpret a recording or find one that fits what they want to say. It draws on **15 reviewed song profiles** spanning English, Hindi and Telugu, with five recordings per language.

[Assignment report](ASSIGNMENT_REPORT.md) · [Five-minute demo](DEMO_SCRIPT.md) · [Quick start](#quick-start) · [Evaluation](#evaluation)

## What you can do

- **Decode** a song’s imagery, emotional tone and possible meanings. Follow each citation back to a passage in the [reviewed corpus](data/songs.json).
- **Discover** songs for a situation. Filter by language or emotional intensity and compare how a listener might interpret each choice.
- **Inspect the evidence** in Research Studio. Compare retrieval methods or switch to Agentic RAG to see how the system grades evidence and decides whether to search again.
- **Listen** through the optional Apple Music player or open the recording in Apple Music. Playback makes no AI request. Previews and full tracks depend on region, account and subscription.

## How it works

Melora uses retrieval-augmented generation (RAG) to ground answers in reviewed passages. Decode and Discover default to **Traditional RAG**. Pinecone retrieves up to five relevant passages from the `section-100-200` namespace.

```mermaid
flowchart TD
    UI[Streamlit · Decode or Discover] --> T[Traditional RAG · default]
    UI --> A[Agentic RAG · optional]
    T --> R[LangChain Core · retrieve and assemble context]
    A --> H[LangGraph · retrieve passages]
    H --> G{Grade evidence}
    G -->|Retry once| W[Rewrite query]
    W --> H
    G -->|Sufficient| C[Generate answer and validate citations]
    R -->|Usable evidence| C
    R -->|Insufficient| S[Abstain]
    G -->|Insufficient| S
    C -->|Valid| O[Answer with sources]
    C -->|Invalid| X[Withhold draft]
```

**Technology stack** · Python 3.12, Streamlit, LangChain Core and LangGraph. Pinecone supplies dense cosine search. Hybrid search combines those results with local BM25 keyword matches using reciprocal rank fusion. OpenRouter provides `openai/text-embedding-3-small` and `openai/gpt-4.1-mini`.

## Evaluation

In the [recorded evaluation](FINAL_EVALUATION_REPORT.md), four configurations ran once on the same 20 questions. All four found relevant evidence in the top five for 18/18 answerable questions and correctly abstained on both controls.

| Configuration | Answers released | Claims supported | Relevance | P95 latency |
| --- | ---: | ---: | ---: | ---: |
| A · Fixed, dense, traditional | 18/18 | 90/104 | 32/36 | 10.521 s |
| **B · Section, dense, traditional** | **18/18** | **97/100** | **34/36** | **7.404 s** |
| C · Section, hybrid, traditional | 16/18 | 80/84 | 29/36 | 9.317 s |
| D · Section, hybrid, agentic | 17/18 | 75/76 | 34/36 | 10.270 s |

**Configuration B is the default** because it answered every eligible question and matched D on relevance with lower latency. D had the highest share of supported claims among released answers. It never rewrote a query during this run.

Relevance counts up to two points per eligible question, with zero for withheld answers. P95 covers all 18 eligible attempts.

The 502 ratings came from AI-assisted blinded semantic assessment with human editorial approval following guided review. There was no independent annotation. The charts are included. Regenerating them requires the private run artifacts. The live run predates the [LangChain Core integration and offline parity checks](SUBMISSION_CHECKLIST.md#9-step-12b-reconciliation).

## Quick start

Use a Git clone with Python 3.12.16 and uv installed. Run these commands from the repository root on macOS or Linux. Initial package installation and the first tokenizer vocabulary download require internet access. Once cached, the checks run offline without API keys.

```sh
uv sync --locked --no-python-downloads --cache-dir .cache/uv
.venv/bin/python scripts/validate_corpus.py --mode approved
.venv/bin/python scripts/build_chunks.py --strategy both
.venv/bin/python -m pytest -q
.venv/bin/python scripts/ask_melora.py discover "Quiet affection" --json
```

The verified build produced 49 fixed chunks and 50 section chunks. **280 offline tests passed.** The final command returns `dry_run` without contacting a provider. To explore the interface offline, use the launch command below and follow the demo’s saved cases without submitting a request.

### Optional live setup

Use your own OpenRouter credentials and a dedicated Pinecone project. **Provisioning, storage, database operations and model calls may incur charges.** Run `cp -n .env.example .env` and set `OPENROUTER_API_KEY` and `PINECONE_API_KEY` in the private `.env`. Keep the supplied model and index settings.

After building both chunk sets, check or create the `melora-ai` serverless index (AWS `us-east-1`, cosine, 1,536 dimensions). Stop on a mismatch. Review the local indexing estimate before authorizing writes.

```sh
.venv/bin/python scripts/setup_pinecone.py --create
.venv/bin/python scripts/index_corpus.py
```

To embed and store the passages, then verify the `fixed-150-30` and `section-100-200` namespaces, run these commands once you accept the estimated cost.

```sh
.venv/bin/python scripts/index_corpus.py --live --batch-size 16
.venv/bin/python scripts/index_corpus.py --verify
```

### Launch Melora

```sh
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open `http://127.0.0.1:8501`. For configuration D, select **Agentic RAG** and **Hybrid** in Research Studio. Keep section chunks and five passages.

## Limits and future work

This small study cannot establish a universal ranking. Five profiles still lack independent language attribution. A valid citation can accompany an unsupported interpretation, and a song cannot establish artist intent or predict a recipient’s reaction.

Planned work includes broader multilingual coverage, independent review, Neo4j and Graph RAG for multi-hop reasoning, specialist agents for communication intent and opt-in personalization.

## Documentation

- [Assignment report](ASSIGNMENT_REPORT.md) and [five-minute demonstration](DEMO_SCRIPT.md)
- [Comparative evaluation and charts](FINAL_EVALUATION_REPORT.md) and [scoring protocol](EVALUATION_REVIEW.md)
- [Technical specification](PROJECT_SPEC.md) and [course roadmap](PRODUCT_ROADMAP.md)
- [Development log](DEVELOPMENT_LOG.md) with the complete original README, technical decisions, experiments and detailed reproduction commands

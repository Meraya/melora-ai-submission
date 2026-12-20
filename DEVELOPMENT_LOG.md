# Melora AI — Where melody meets meaning.

Week 2 of Mastering Agentic AI · Track 2 · Emotion-Aware Music Intelligence using Agentic RAG

Melora helps listeners interpret songs and discover music that fits a situation. Retrieval-augmented generation (RAG) gives a model reviewed song passages to cite. If those passages cannot support an answer, Melora should say so.

## Approved MVP architecture

Decode and Discover open with **B**. Traditional RAG uses Pinecone dense search over `section-100-200` for up to five passages. OpenRouter provides `openai/text-embedding-3-small` and `openai/gpt-4.1-mini`.

To try **D** in Research Studio, keep section chunks and five passages, select **Agentic RAG** and choose **Hybrid**. The extra evidence check can help with sensitive requests. B matched D on relevance with faster responses and full completion. See the [decision and measurements](PROJECT_SPEC.md#step-11-approved-mvp-architecture) and the [long-term product roadmap](PRODUCT_ROADMAP.md).

## Reviewer quick start

Use **Decode** to explore a song or **Discover** to find music for a situation. Start with the [assignment report](ASSIGNMENT_REPORT.md), [five-minute demo](DEMO_SCRIPT.md), [comparative results](FINAL_EVALUATION_REPORT.md) and [evaluation methods](EVALUATION_REVIEW.md). The [submission checklist](SUBMISSION_CHECKLIST.md) maps the requirements to code and tests.

### Local checks without credentials

Open a terminal in the repository root with Python 3.12.16 and uv installed. These commands use macOS or Linux shell syntax. Initial dependency setup and the first tokenizer vocabulary download need internet access. Once cached, the build, tests and CLI dry run work offline without a private `.env`.

```sh
uv sync --locked --no-python-downloads --cache-dir .cache/uv
.venv/bin/python scripts/validate_corpus.py --mode approved
.venv/bin/python scripts/build_chunks.py --strategy both
.venv/bin/python -m pytest -q
.venv/bin/python scripts/ask_melora.py discover "Quiet affection" --json
```

Build both chunk sets before testing. Expect 15 approved profiles, 49 fixed and 50 section chunks, passing tests and a `dry_run` with zero provider calls. The [five charts](assets/evaluation/) are included. Regenerating them requires private records from the original run.

### Optional live setup and launch

Use your own OpenRouter account and a dedicated Pinecone project. Check permissions, quotas and prices first. **Provisioning, storage, reads, writes, embeddings and chat may incur charges.** Skip this section for offline review.

1. If `.env` is absent, run `cp -n .env.example .env`. Set `OPENROUTER_API_KEY` and `PINECONE_API_KEY` only in that private file. Keep the supplied model and index settings.
2. After the local build, run the following commands individually. The first checks or creates one serverless index, `melora-ai` (AWS `us-east-1`, 1,536 dimensions, cosine). Stop on any mismatch. The second prints a local indexing plan. Review the cost estimate before continuing.

```sh
.venv/bin/python scripts/setup_pinecone.py --create
.venv/bin/python scripts/index_corpus.py
```

3. With spending and writes approved, index the reviewed chunks and verify both namespaces. Expect 49 records in `fixed-150-30` and 50 in `section-100-200`. Launch Streamlit and open [Melora locally](http://127.0.0.1:8501). Valid form submissions can trigger paid calls.

```sh
.venv/bin/python scripts/index_corpus.py --live --batch-size 16
.venv/bin/python scripts/index_corpus.py --verify
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

## Progress

- [x] Step 1. Local Python environment, locked dependencies, import checks and offline SDK routing check.
- [x] Step 2. Verified OpenRouter authentication, embeddings, generation and Pinecone index listing.
- [x] Steps 2F–2G. Created and verified the Pinecone index, synthetic similarity search and cleanup.
- [x] Steps 3–4. Reviewed the specification and added five draft profiles, typed validation and a human review guide.
- [x] Step 4B. Refined five profiles and expanded the working set to 15 drafts.
- [x] Step 5A. Applied six intent edits and recorded MVP approval for all 15 songs.
- [x] Step 5. Normalized the approved corpus and built both local chunk sets.
- [x] Steps 6–7B. Dense retrieval, single-pass cited answers and the Streamlit interface.
- [x] Step 8. Local BM25 and hybrid retrieval with rank fusion.
- [x] Step 9. Bounded LangGraph workflow verified offline and in a five-case smoke run.
- [x] Step 10A–10B. Evaluation dataset and offline harness.
- [x] Step 10C. Completed 80 live pairs.
- [x] Step 10F. Imported 502 approved ratings and completed the offline comparison.
- [x] Step 11. Owner approved B as the default and retained D as a selectable workflow.
- [x] Step 11B. Added opt-in Apple Music playback for all 15 reviewed recordings.

## Listen in Melora

In **Decode**, select a recording. You can listen before submitting a question. In **Discover**, use the listening controls on a recommendation. Choose **Show Apple Music player**, then press **Play** inside Apple's player. Opening another player closes the previous one. Your draft and last results stay in place. Listening does not submit an AI request.

Showing the player connects your browser to Apple. [Apple's player guide](https://artists.apple.com/support/1117-apple-music-marketing-tools) describes previews for signed-out listeners. Availability and duration can vary. Full tracks may require sign-in and an eligible subscription. If browser restrictions, network access or regional availability interfere, try **Open in Apple Music**. The external link is also subject to Apple's catalog availability. See the [browser checks](UI_DESIGN_REVIEW.md#step-11b-apple-music-playback).

## Review the corpus

The evaluated v1.0 collection contains 15 reviewed songs, five each in English, Hindi and Telugu. See the [planned corpus releases](PRODUCT_ROADMAP.md#7-corpus-expansion-roadmap) and [delivery phases](PRODUCT_ROADMAP.md#8-architecture-decision-and-phased-delivery).

The [working corpus](data/songs.json) contains five songs each in English, Hindi and Telugu. All 15 have MVP editorial approval and retain AI-assisted provenance. Follow the [review guide](CORPUS_REVIEW.md) before changing any status. The validator works offline from the repository root.

```sh
.venv/bin/python scripts/validate_corpus.py --mode draft
.venv/bin/python scripts/validate_corpus.py --mode approved
.venv/bin/python -m pytest -q
```

Both draft and approved validation passed with 29 references and five external language attribution gaps (009, 010, 011, 013, 014). The corpus checkpoint passed 73 tests. The Step 5 suite passed 89 tests. You can supply another JSON path after the mode. Validation checks structure, identity and review state. Only human review can establish factual accuracy and interpretive quality.

## Local ingestion and chunking

Step 5 adds local processing. Run from the repository root after environment setup. The first tokenizer use on a fresh machine downloads the public cl100k_base vocabulary to .cache/tiktoken by default. Once cached, these commands work offline without credentials.

```sh
.venv/bin/python scripts/build_chunks.py --strategy both
.venv/bin/python scripts/build_chunks.py --strategy fixed-150-30 --output-dir data/processed/fixed
.venv/bin/python scripts/build_chunks.py --strategy section-100-200 --output-dir data/processed/sections
.venv/bin/python -m pytest -q
```

The default build writes two UTF-8 JSONL files and manifest.json in data/processed. Each line is a complete chunk. The manifest describes only the latest run in that directory. Regenerate these ignored outputs locally. [Review actual examples and all short chunks](CHUNK_REVIEW.md).

| Strategy | Chunks | Local tokens | Mean | Range | English / Hindi / Telugu |
|---|---:|---:|---:|---:|---:|
| fixed-150-30 | 49 | 6,455 | 131.73 | 57–150 | 16 / 17 / 16 |
| section-100-200 | 50 | 5,443 | 108.86 | 28–186 | 17 / 17 / 16 |

**Ingestion** reads and validates the whole approved file. **Normalization** tidies whitespace while preserving spelling, script and punctuation. A **token** is a piece of text, sometimes only part of a word. **Chunking** makes passages small enough to search separately. **Overlap** repeats some text so an idea crossing a cut has nearby context. **Semantic boundaries** keep related ideas such as symbolism and its explanation together.

**Metadata** identifies the recording, section, evidence and review state behind each passage. **Fingerprinting** hashes the input file so even a formatting edit produces a detectable change. Both strategies reproduced all 15 normalized texts. The fixed approach can split words. Section cuts can create small fact-only results. Either can change which passages a future search returns. Step 10 compares the two strategies.

## Step 10 · Comparative evaluation

See the [final evaluation report with five charts](FINAL_EVALUATION_REPORT.md) for the evidence behind the Step 11 decision.

Review the [20 approved questions and labels](EVALUATION_DATASET_REVIEW.md) and [evaluation protocol](EVALUATION_REVIEW.md). From the repository root, run `.venv/bin/python scripts/evaluate.py` for a local validation and budget plan. Use `.venv/bin/python scripts/evaluate.py --mode fixture --run demo-10` to exercise A–D with mock providers. Outputs in `.cache/evaluation/fixture/demo-10/` are harness checks only. Add `--resume` to skip completed pairs. The [review protocol](EVALUATION_REVIEW.md#semantic-review-protocol) describes the assessment. The original masked worksheet remains private.

**Step 10F** used AI-assisted blinded semantic assessment with human editorial approval following guided review. B (section-based dense retrieval with traditional generation) met all six targets, with 97.00% claim support, 94.44% relevance and 18/18 released answers. See the [final comparison and limitations](EVALUATION_REVIEW.md#findings-and-targets). Run `.venv/bin/python scripts/report_evaluation.py` with the original local artifacts to verify fingerprints and regenerate five charts under `.cache/evaluation/live/mvp10/step10f/report/`.

## Step 9 · Choose a pipeline

Research studio offers Traditional RAG (default, dense) and Agentic RAG (default retrieval for this mode is hybrid). Settings affect the next submission. The agent grades evidence and can refine its search once before answering or abstaining. Open **Agent execution trace** on an agentic result for actual decisions, evidence IDs, timings and usage. Queries appear in the local trace. Keep exported JSON private.

The following commands validate offline with the existing environment. Expect `dry_run` and zero provider calls for valid inputs. The CLI's `--live` flag and valid Streamlit submissions can spend credits. A single agentic submission may use two searches, two embeddings and four chat calls. The [agentic review](AGENTIC_RAG_REVIEW.md) covers limits, failure paths and the measured live results.

```sh
# Run from the repository root (the folder containing app.py).
source .venv/bin/activate
python scripts/ask_melora.py decode "What does this song convey?" --song-id SONG-009
python scripts/ask_melora.py decode "What does the imagery suggest?" --song-id SONG-009 --pipeline agentic --json
python scripts/ask_melora.py discover "Find songs about quiet affection" --pipeline traditional --retrieval dense
python scripts/ask_melora.py discover "Find Telugu songs about peaceful independence and self-discovery." --pipeline agentic --language Telugu --retrieval hybrid --json
python -m pytest -q tests/test_agentic.py
```

## Step 8 · Choose a retriever

In **Research studio**, choose Dense (default), BM25 or Hybrid before submitting. The selection applies to the next request. The displayed result retains its original method and evidence. A valid app submission can still use paid generation in all three modes.

Start in the repository with the existing environment. These examples run offline.

```sh
# Run from the repository root (the folder containing app.py).
source .venv/bin/activate
python scripts/search_corpus.py "Tere Bina" --retrieval sparse --song-id SONG-009
python scripts/search_corpus.py "self-discovery" --language Telugu --strategy fixed-150-30 --retrieval sparse
python scripts/ask_melora.py decode "Tere Bina" --song-id SONG-009 --retrieval hybrid
python scripts/compare_retrieval.py > .cache/step8-local.jsonl
```

Expect local BM25 hits, a RAG dry run and ten comparison rows when the Step 6 vectors are cached. Comparison uses exact local cosine by default. The following commands use read-only Pinecone access and require prior authorization. Keep the exact cached questions. No generation runs here.

```sh
python scripts/search_corpus.py "Explain the emotional meaning of Tere Bina from Guru." --song-id SONG-009 --retrieval dense
python scripts/search_corpus.py "Find Telugu songs about peaceful independence and self-discovery." --language Telugu --retrieval hybrid --dense-depth 10 --sparse-depth 10 --rrf-k 60 --top-k 5 --json
python scripts/compare_retrieval.py --pinecone > .cache/step8-pinecone.jsonl
```

The comparison script has no embedding fallback. Search without `--live` stops on an uncached dense question. The RAG CLI accepts the same retrieval options and validates offline by default. See [the comparison review](HYBRID_RETRIEVAL_REVIEW.md) for rankings, limits and interpretation.

## Step 7B · Midnight Symphony and Editorial Elegance

The refreshed Streamlit interface starts in Midnight Symphony. Switch on **Light theme** for Editorial Elegance. Drafts are kept separately for Decode and Discover in the current browser session. Inspiration buttons replace the question with their suggestion for editing. Only **Explore the meaning** or **Find my melody** submits to the live service. Switching modes, themes or research controls keeps the most recent result.

Open **Research studio** below the workspace for retrieval settings and the latest experiment. Original rankings, cosine scores, passages, source fields and costs are separate from the editorial readings. See [UI design review](UI_DESIGN_REVIEW.md) for screenshots and limitations. For a second local instance, run `python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8518` and open [the local preview](http://127.0.0.1:8518).

## Step 7 · Run Melora locally

The single-pass baseline uses decode-v1 or discover-v1, one dense search and at most one structured generation. Each claim cites included passages for its recording. External metadata links are resolved separately in Python. The nine live cases produced seven structurally valid answers and two controlled abstentions. Reported Step 7 spend was $0.00810680. The final offline suite passed 150 tests. See [actual answers and limitations](RAG_REVIEW.md), especially the difference between longing and acceptance.

From the project root, with the private configuration, local artifacts and populated Pinecone index available, run the following commands.

```sh
source .venv/bin/activate
python -m streamlit run app.py
```

Open [Melora locally](http://127.0.0.1:8501). Select **Decode**, search for a recording by title or artist and enter a question. For **Discover**, describe an emotion or what you want to communicate and optionally select intensity. Select All or a language. **Research studio** switches between section and fixed chunks and controls the number of passages. Submit explicitly to use OpenRouter credits. An uncached question may require a new embedding. Changing controls retains the last result until submission. Stop the server with Ctrl+C in its terminal.

**Retrieved evidence** inside the studio shows original ranks and cosine similarities. **Experiment details** shows the model, prompt version, timing, usage and validation state. Missing provider costs remain null. Recording links support the listed factual fields. Interpretive claims cite passages directly. Keep this private development server on loopback.

The CLI validates requests offline by default. Add `--live` only to authorize a paid answer. JSON includes the raw retrieval and checked claims. The controlled test runner uses the ignored Step 6 output for offline estimates and restricts live runs to cached questions. Repeating its live run incurs new generation charges.

```sh
python scripts/ask_melora.py decode "Explain the emotional meaning of Tere Bina from Guru." --song-id SONG-009
python scripts/ask_melora.py discover "Find songs expressing attraction without sounding intensely romantic." --strategy fixed-150-30 --top-k 5 --json
python scripts/ask_melora.py discover "Find Telugu songs about peaceful independence and self-discovery." --language Telugu --intensity subtle
python -m pytest -q
```

See [the Step 7 review](RAG_REVIEW.md) for actual answers and limitations.

## Step 6 commands

The live run verified 49 fixed and 50 section records. Both namespaces use external 1,536-dimensional OpenRouter embeddings. Twelve requests cost $0.00023906 as reported, matching the estimate. All 113 offline tests passed. See [the actual 46 ranked matches](RETRIEVAL_REVIEW.md#recorded-searches) and the empty-filter control. Query 4 exposed limitations in handling exclusions.

From the repository root, the default plan validates both artifacts and checks local cache entries without network calls. Use --strategy fixed-150-30 or --strategy section-100-200 to select one namespace. The full plan assumes empty namespaces until checked live.

```sh
.venv/bin/python scripts/index_corpus.py
.venv/bin/python -m pytest -q
```

The following checks read Pinecone. Inspect allows missing expected records. Verify requires an exact set.

```sh
.venv/bin/python scripts/index_corpus.py --inspect
.venv/bin/python scripts/index_corpus.py --verify
```

Only use --live after authorization. It allows billable OpenRouter calls for uncached texts and, for indexing, Pinecone upserts. Search without --live still reads Pinecone but requires a cached query. JSON mode emits one object per search. See the [retrieval review](RETRIEVAL_REVIEW.md) for interpretation and limitations.

```sh
.venv/bin/python scripts/index_corpus.py --live --batch-size 16
.venv/bin/python scripts/search_corpus.py --smoke --live --json
.venv/bin/python scripts/search_corpus.py "Explain the emotional meaning of Tere Bina from Guru." --title "Tere Bina" --strategy fixed-150-30 --top-k 5
.venv/bin/python scripts/search_corpus.py "Find Telugu songs about peaceful independence and self-discovery." --language Telugu --json
```

## API checkpoint · 2026-12-17

OpenRouter accepted the key. One openai/text-embedding-3-small request returned 1,536 values in 0.421 s using 16 input tokens ($0.00000032). One openai/gpt-4.1-mini request used 20 input and 46 output tokens in 0.966 s ($0.00008160). OpenRouter reported $0.00008192 total. These are individual request timings. Application latency and multilingual quality remain unmeasured.

### Pinecone infrastructure · Steps 2F–2G

Pinecone created `melora-ai` and reported it ready. This serverless dense index uses AWS `us-east-1`, 1,536 dimensions and cosine similarity. Three synthetic records in `melora-smoke-test` ranked as expected (1.0, 0.8, 0.0). Fetch and filtered search confirmed removal of all three IDs. No production data was written during that infrastructure test. Step 6 subsequently populated both namespaces. See [the verification record](PROJECT_SPEC.md#pinecone-verification) for details.

Run the following commands individually from the repository root. The first uses read-only Pinecone calls. The second writes and removes three new synthetic records and consumes Pinecone capacity. Neither invokes OpenRouter.

```sh
.venv/bin/python scripts/setup_pinecone.py
.venv/bin/python scripts/setup_pinecone.py --smoke
```

The separate `--create` flag permits one creation attempt if the approved index is missing. An existing index is checked and any mismatch stops execution. Readiness polling is limited to 120 seconds and each record visibility check to 45 seconds, with a 15-second SDK request timeout. If cleanup fails, use the printed run ID to investigate only that run's three IDs before repeating. Never clear the namespace.

### Repeat checks from the repository root

Use the existing ignored `.env` or start from `.env.example` on a new machine. Supply both private keys locally. Keep the official base URL and embedding ID. The offline suite uses temporary settings and mocks.

```sh
.venv/bin/python -m pytest -q
```

These commands contact the services for read-only metadata. They do not request inference.

```sh
.venv/bin/python scripts/check_api.py router
.venv/bin/python scripts/check_api.py indexes
```

Each of the following commands can spend credits again. Only run for an intentional retest. The chat command explicitly selects the recommended model. Omit the flag to use GENERATION_MODEL from .env (now openai/gpt-4.1-mini). A missing selection stops the check.

```sh
.venv/bin/python scripts/check_api.py embed
.venv/bin/python scripts/check_api.py chat --model openai/gpt-4.1-mini
```

Paid checks read catalog prices first, disable SDK retries and provider fallbacks, and time only the inference request. Chat output is capped at 64 tokens. After a timeout, check provider usage before repeating a request.

## Reproduce the environment

Use uv and Python 3.12.16 from the repository root. Run in Terminal or the VS Code terminal.

```sh
# Run from the repository root (the folder containing app.py).
uv sync --locked --no-python-downloads --cache-dir .cache/uv
uv pip check --cache-dir .cache/uv
.venv/bin/python -c 'import langchain, langgraph, langchain_openai, langchain_text_splitters, openai, pinecone, pydantic, dotenv, rank_bm25, streamlit, tiktoken, pytest'
```

The first command creates or updates the isolated environment using exact versions from uv.lock, including pytest. A fresh install needs PyPI access. Successful imports produce no output. In VS Code select `.venv/bin/python` as the interpreter. No activation or API keys are needed for these checks. Keep .env.example blank for credentials and keep .env private.

## Step 12B · Framework responsibilities

Traditional RAG (A–C) uses a [LangChain Core sequence](src/melora/rag.py) to pass search results into context preparation. Melora checks evidence sufficiency before generation and validates each returned citation. Agentic RAG (D) uses [LangGraph](src/melora/agentic.py) to choose between generation, one revised search and abstention. Neither workflow exports tracing by default.

Both paths share one Pinecone index, `melora-ai`. Its `fixed-150-30` and `section-100-200` namespaces isolate the two chunking strategies. Local BM25 indexes are separate from Pinecone.

The [live evaluation](FINAL_EVALUATION_REPORT.md) predates the LangChain Core sequence. [Offline parity checks](SUBMISSION_CHECKLIST.md#9-step-12b-reconciliation) cover the change. No new live performance figures are available.

## Current and planned stack

- Pydantic validates profiles. The local splitters use tiktoken to measure passages.
- OpenRouter supplies embeddings through the OpenAI SDK. The same SDK generates structured readings. python-dotenv loads local configuration.
- The Pinecone SDK retrieves semantically similar passages. Local rank-bm25 matches words. Reciprocal Rank Fusion combines the rankings by chunk ID.
- LangGraph controls at most one adaptive search retry. Streamlit shows answers, evidence and timings.

See [project specification](PROJECT_SPEC.md) for decisions and targets and [engineering instructions](AGENTS.md) for collaboration guidelines.

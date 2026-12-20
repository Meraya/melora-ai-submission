# Melora AI — Where melody meets meaning.

**Emotion-Aware Music Intelligence using Agentic RAG** · Mastering Agentic AI, Week 2 · Track 2, custom use case with LangChain + LangGraph

## Step 11 approved MVP architecture

The owner approved **B** for Decode and Discover. Use `section-100-200` in the Pinecone `melora-ai` index, dense cosine search for up to five passages and single-pass Traditional RAG. OpenRouter supplies `openai/text-embedding-3-small` (1,536 dimensions) and `openai/gpt-4.1-mini`. Streamlit and the CLI already used these settings. The Step 10 report records the earlier recommendation. This decision supersedes its pending status.

Research Studio retains A (fixed dense), B (section dense), C (section hybrid) and D (section hybrid with LangGraph). A–C use Traditional RAG. Hybrid combines BM25 and dense rankings with reciprocal rank fusion. D adds evidence grading and permits one rewrite. Selection remains manual.

| Observed in [mvp10](FINAL_EVALUATION_REPORT.md) | B · Default | D · Selectable |
| --- | ---: | ---: |
| Supported claims | 97/100 (97%) | 75/76 (98.68%) |
| Completion | 18/18 | 17/18 |
| End-to-end relevance | 34/36 (94.44%) | 34/36 (94.44%) |
| Suitable among unambiguous recommendations | 16/18 (88.89%) | 12/12 (100%) |
| Ambiguous / unsuitable among all suggestions | 2 / 2 of 20 | 0 / 0 of 12 |
| Median / P95 for answerable attempts | 5.304 / 7.404 s | 6.472 / 10.270 s |
| Chat calls and reported USD over 20 attempts, excluding shared embeddings | 18 · $0.01896440 | 36 · $0.02633520 |

B met all six targets, answered every eligible request and tied D on relevance at lower cost. Prefer D when checking conflicting emotional constraints warrants extra time and potentially fewer options. D screened out an intense suggestion on Q13 but failed to release Q08. It rewrote zero queries, so recovery remains unmeasured. These results support the decision for this corpus. They do not establish a universal ranking.

## Step 12B · Traditional RAG orchestration

After the frozen evaluation, [Traditional RAG](src/melora/rag.py) began invoking a synchronous [LangChain Core RunnableSequence](https://reference.langchain.com/python/langchain-core/runnables/base/RunnableSequence) per request. The first stage runs the existing search. The second validates ranked results and assembles passages within the token budget, retaining the included chunks for citation checks. Clients remain outside the runnable data. The sequence runs with LangSmith tracing disabled. Empty or facts-only context still skips generation.

The separate [LangGraph workflow](src/melora/agentic.py) continues to handle D's grading and conditional retry. The provider SDKs, prompts, search and fusion algorithms, citation checks and evaluated settings are unchanged. The [offline comparison](SUBMISSION_CHECKLIST.md#9-step-12b-reconciliation) checks behavioral parity on fixtures. The historical timings and costs apply to the original implementation.

## Step 11B · Apple Music playback

The [presentation layer](src/melora/ui/playback.py) checks each approved song ID against a pinned US Apple Music recording path and a matching catalog reference. It constructs the listening link and the embed from fixed HTTPS origins. Unknown IDs, missing references and mismatches yield no playback destination. New recordings require a separate identity and player check.

Streamlit 1.68.0 renders one opt-in [native iframe](https://docs.streamlit.io/develop/api-reference/text/st.iframe). Apple handles playback and access. No audio passes through the Melora server. Selection updates session state without invoking RAG. A direct Apple Music link remains visible because the parent cannot reliably detect availability inside a cross-origin frame. Playback leaves the evaluated text corpus, configurations and results unchanged. [Browser verification](UI_DESIGN_REVIEW.md#step-11b-apple-music-playback) covers all titles and three signed-out previews.

## Steps 3–4 corpus checkpoint

The consistency review retained the stack, evaluation targets and one-rewrite limit. Langfuse remains optional and disabled by default. Step 4B expanded the [working collection](data/songs.json) to 15 AI-assisted drafts, five per language. On 2026-12-18 the owner granted MVP editorial approval for all 15 with six communication edits. AI origin and evidence gaps remain unchanged. The [review sheet](CORPUS_REVIEW.md) links each recording. All 15 have catalog references. Of 29 total references, ten explicitly support language, including all five original records. Language evidence remains pending for 009–011 and 013–014.

Optional emotional_intensity is an editorial label (2 subtle, 4 moderate, 9 high). Optional possible_perceived_meanings and unsuitable_situations are nonempty lists when supplied. They distinguish a sender’s aim from plausible readings and capture exclusions. Optional interpretation_provenance records AI assistance or original editorial analysis independently of review_status. Older profiles remain valid without these four fields. No listener reaction or psychological measure is inferred as fact.

The [Pydantic schema](src/melora/corpus.py) keeps stable song IDs, aliases and track credits separate from subjective readings. Optional communication_intent describes a possible message when sharing a song. Source IDs, titles, URLs, types, access dates and supported fields preserve provenance. Documented background requires explicit attribution. Title or alias plus the same set of credited artists identifies a possible duplicate after Unicode normalization, case folding and whitespace cleanup. Review credit variations and alternate versions manually.

Both validation modes passed for the approved collection. Future production consumers must use approved mode explicitly. The full suite passed 73 tests.

## Step 5 · local processing

Corpus checkpoint `cca99bd31756bf31b1381d8ff65f1bf9a2112f7b` freezes the 24-field schema and approved sample. Run `.venv/bin/python scripts/build_chunks.py --strategy both` then `.venv/bin/python -m pytest -q` from the repository root. The pipeline reads UTF-8 via the approved Pydantic loader. Each normalized profile retains the full song and character offsets for labelled fields. Only the title prefix and substantive content enter chunk text. Language gaps are marked inline and in metadata. No translation, stemming or lyric ingestion occurs.

The separate Chunk model carries identity, artists, language, project, year, strategy, sections, zero-based index, text, local size, overlap, half-open body offsets, fields, scoped evidence links, interpretation type and origin, approval, warnings and short-chunk reason. IDs use song, strategy and position. Changes can shift positions, so compare hashes and reconcile stale IDs before future indexing. Omit null values when exporting metadata. Source records in the manifest are keyed by song. Only source_fields pairs authorize specific factual attributions. The repeated title identifies the recording. Interpretive claims remain subjective even in a mixed fixed window.

Direct tiktoken slicing gives precise control over byte boundaries and overlap. [OpenAI’s tokenizer guide](https://cookbook.openai.com/examples/how_to_count_tokens_with_tiktoken) and the installed model mapping identify cl100k_base. Each chunk repeats a Song title line. Its token count reduces the available 150 or 200 token budget. The fixed strategy backs off to valid UTF-8 cuts with exactly 30 repeated body tokens and rechecks the complete string. The section strategy isolates facts, groups meaning, symbolism and situations, merges adjacent short readings when they fit, and prefers field or sentence breaks before token fallback. No padding.

Fixed yielded 49 chunks and 6,455 local tokens. Sections yielded 50 and 5,443. Both reproduced all 15 texts with zero empty or duplicate IDs. The manifest records SHA-256 hashes, counts, warnings and exceptions. See [comparison and examples](CHUNK_REVIEW.md). Step 6 followed after explicit approval. No retrieval advantage or downstream metrics have been established.

## Step 6 · embedding and retrieval checkpoint

On 2026-12-19 both namespaces passed ID, metadata and dimension checks (49 fixed and 50 section records). The embedding cache keys include exact text, provider, model, dimensions and version. Seven document batches and five individual query requests used 11,953 reported tokens ($0.00023906). An offline dry run then found 99 cached document vectors. The indexer rejects unexpected IDs and mismatches and skips compatible records.

Use the [CLI guide](DEVELOPMENT_LOG.md#step-6-commands) and [ranked results](RETRIEVAL_REVIEW.md). Search preserves raw cosine order and checks local passages, filters, source links and warnings. Both strategies returned high-intensity examples for a query requesting restraint. Account for this in later evidence grading and evaluation. The exact-song and language filters held, including an empty intersection. These observations do not establish a winning strategy. Step 7 followed after approval.

## Step 7 · traditional RAG

Decode resolves an approved recording by title, alias or ID. Discover returns up to three distinct recommendations. Default section-100-200 uses five dense hits for coherent passages and lower token use. Fixed remains selectable. Scores and ranks are preserved. The service supplies only complete retrieved passages within a 3,200-token evidence budget and uses decode-v1 or discover-v1 with GPT-4.1 Mini (temperature 0.2, up to 1,000 output tokens). No retrieval loop or additional grader is used.

The strict response schema requires claim-level internal references. Python validates song identity, context membership and factual source mappings. Missing evidence, invalid answers and service errors have distinct states. The Streamlit workspace retains the last checked result across reruns. Run `python -m streamlit run app.py` in the activated environment. See [RAG review](RAG_REVIEW.md) for complete live outputs, costs and limitations.

Seven generations used 10,383 input and 2,471 output tokens ($0.00810680). Two controls avoided generation. Both strategies excluded high-intensity candidates for restrained attraction. The acceptance example still included a weak longing match. No formal metrics follow from this. The final offline suite passed 150 tests.

## Step 7B · presentation

Midnight Symphony (default) and Editorial Elegance share the same pipeline controls. Streamlit keeps drafts, theme and the last submitted report in session state. Native controls collect inputs. A single explicit action submits the original request fields. Inspiration controls only edit the visible question. The presentation adapter preserves recommendation order, cited text and factual attribution. The research studio displays the unmodified retrieval and metrics. [UI review](UI_DESIGN_REVIEW.md) describes the offline regression and browser checks.

## Step 8 · Sparse and hybrid retrieval

The original dense baseline remains the default. Local BM25Okapi uses verified Chunk.text for the selected strategy. Hybrid takes ten candidates per branch, sums reciprocal ranks with constant 60 and selects five distinct chunks. Exact title resolution, song and language constraints apply across both branches. Failures stop the request before generation. Research studio preserves the completed method and score provenance separately from the next selection.

The [exploratory comparison](HYBRID_RETRIEVAL_REVIEW.md) covers both chunk sets. Section hybrid recovered Delicate for the first query but promoted a high-intensity candidate for restrained attraction. These five observations do not establish superiority. The existing single-pass prompts, evidence budget, validation and abstention rules remain in force. See Step 10 for measured results.

## Step 9 · Bounded agentic RAG

Traditional single-pass dense retrieval remains the default. The optional agentic pipeline compiles a request-scoped LangGraph StateGraph using section-based hybrid retrieval by default. It grades verified evidence, conditionally expands a query once, replaces and regrades the second set, then generates at most once against the immutable original request. Metadata constraints remain in force. The usual citations and source controls apply to the selected evidence.

The graph allows two searches, two grades, one rewrite, one generation and four chat calls in total. Research studio exposes local workflow events, usage and costs. No external tracing or persistent memory is enabled. The [Step 9 review](AGENTIC_RAG_REVIEW.md) records 228 passing tests, four live direct answers with validated citations and a local unknown-ID abstention. No rewrite was needed live. OpenRouter reported $0.00642720 and Pinecone reported four read units. Step 10 records the formal comparison.

## Step 2 connectivity checkpoint

On 2026-12-17, OpenRouter accepted the key and listed all models below. Both paid checks succeeded once with no retries. Timings exclude metadata checks.

| Requested | Returned | Input / output tokens | Seconds | Reported USD |
|---|---|---|---|---|
| openai/text-embedding-3-small | text-embedding-3-small | 16 / — | 0.421 | 0.00000032 |
| openai/gpt-4.1-mini | openai/gpt-4.1-mini | 20 / 46 | 0.966 | 0.00008160 |

The vector had the expected 1,536 components. The English generation finished normally in two sentences. These single observations cannot establish P95 or RAG quality.

### Generation recommendation

The OpenRouter catalog advertised structured outputs for all three. Prices are USD per million input / output tokens at check time.

| Candidate | Price | Role and latency considerations |
|---|---|---|
| openai/gpt-4.1-mini | 0.40 / 1.60 | Recommended for constrained answers, grading and rewriting. Strong instruction following with no separate reasoning step. |
| openai/gpt-4.1-nano | 0.10 / 0.40 | Fast option for simpler labels. Evaluate nuanced exclusions before adoption. |
| google/gemini-2.5-flash-lite | 0.10 / 0.40 | Low-latency candidate for multilingual comparison. Check reasoning settings before benchmarking. |

Only Mini was invoked, by explicit CLI selection. No automatic substitution. Validate structured output, grounding, grading, rewriting and English, Hindi and Telugu interpretation on reviewed examples before final selection.

### Pinecone verification

Steps 2F–2G completed on 2026-12-17. A fresh listing showed zero indexes. After explicit approval, one create request succeeded. The SDK described `melora-ai` as ready, serverless, dense, 1,536 dimensions, cosine metric, AWS `us-east-1`. Use external OpenRouter embeddings. Both environment files now select the verified embedding model and GPT-4.1 Mini.

[Pinecone Starter pricing](https://www.pinecone.io/pricing/) lists AWS us-east-1, up to five indexes and 100 namespaces per index. Creation and data operations succeeded for this project. The exact account plan, remaining allowances and billed amount were not independently verified. No upgrade was requested and these steps made no OpenRouter calls.

Run `971ffc5ea874496a864e78fae2aa3366` used three synthetic unit vectors padded with zeros in `melora-smoke-test`. All three upserts were fetched. The query used the exact vector. Each returned ID was the run ID, a hyphen and its label. Metadata contained the run ID, label and synthetic=true.

| Rank | Label | First two coordinates | Observed cosine score |
|---|---|---|---|
| 1 | exact | (1, 0) | 1.0 |
| 2 | near | (0.8, 0.6) | 0.8 |
| 3 | orthogonal | (0, 1) | 0.0 |

Deletion targeted only these three IDs. Fetch and run-filtered search returned no remaining test records. The index remains available. This checks storage and ranking mechanics. Semantic quality still requires reviewed examples.

Reserve `fixed-150-30` and `section-100-200` for future chunking experiments. Both remained empty through Step 5 and were populated in Step 6. Query each with its corresponding BM25 corpus to isolate chunking effects.

## Assignment framework

**Use case.** Melora AI helps music lovers interpret songs and discover music for emotional situations from 15 reviewed English, Hindi and Telugu song profiles in Streamlit, targeting 95% faithfulness, 85% retrieval Hit@5 and P95 latency of at most 10 seconds.

**Corpus.** The 15 owner-approved profiles evaluated in Step 10 form the frozen v1.0 corpus. Keep later releases separate as described in the [corpus expansion roadmap](PRODUCT_ROADMAP.md#7-corpus-expansion-roadmap). Report actual reviewed counts and preserve metadata, original interpretations, emotions, symbolism, situations and claim-specific references to verified sources such as artist interviews or MusicBrainz for metadata.

**Cleaning.** Validate required fields and unique IDs, normalize Unicode and whitespace, remove markup and duplicates, retain aliases and attribution and exclude drafts and unauthorized lyrics. Distinguish subjective readings from documented background.

**Freshness.** Plan repeatable local ingestion, weekly manual review and searchable updates within 24 hours of approval. Remove stale records on refresh.

**Chunking and embedding.** Compare fixed 150-token passages with 30-token overlap against 100–200-token sections to test whether keeping ideas together improves retrieval. Preserve identity, language, section and stable song, chunk and source IDs, and use the tested OpenRouter model openai/text-embedding-3-small.

**Retrieval.** Establish Pinecone dense top five first, then retrieve ten candidates each from Pinecone and local BM25 over identical chunks with consistent language and identity filters. Sum reciprocal rank contributions across lists by chunk ID, return five unique chunks and inspect song diversity.

## Experience and architecture

- **Decode** will explain a specific song's themes, symbolism and supported alternative readings. **Discover** will match a feeling or situation, explain fit and respect exclusions. Offer all languages or English, Hindi or Telugu. English summaries do not establish multilingual query performance.
- Use OpenRouter at https://openrouter.ai/api/v1 with OPENROUTER_API_KEY explicitly supplied to the OpenAI-compatible client for chat completions and embeddings. Keep the recommended generation model configurable. Codex development access is separate from runtime billing.
- Cache unchanged embeddings. Keep incompatible models and chunking experiments separate. Recheck vector length whenever the embedding model changes.
- Use Pinecone's official SDK with Melora's typed chunks and retrieval results. The earlier LangChain Document wording described a proposal. No LangChain vector-store adapter or Document conversion is used. The single `melora-ai` index holds the `fixed-150-30` and `section-100-200` namespaces.
- Traditional RAG checks relevance and identity, answers only from sufficient retrieved evidence and otherwise abstains. For comparisons require both songs. Validate citations against retrieved IDs and look up URLs in source metadata. Never infer another person's thoughts.
- Agentic RAG adds a LangGraph decision after retrieval. Track original question, current query, filters, evidence, grade, retry count, answer, citations and timings. On insufficient evidence rewrite once preserving intent and exclusions, retrieve again, then answer or abstain. Show events, expandable evidence and elapsed time in Streamlit.

## Evaluation plan

The owner approved 20 evaluation items covering six interpretations, six discoveries, four emotional constraints, two language filters and two abstention controls. Seven overlap development examples and thirteen are newly worded. The [frozen dataset](EVALUATION_DATASET_REVIEW.md) was used across all 80 Step 10C pairs. The [results](EVALUATION_REVIEW.md) record 69 released answers, three validation suppressions and eight correct control abstentions. On 2026-12-19 the owner approved 502 unchanged ratings. Provenance is AI-assisted blinded semantic assessment with human editorial approval following guided review. Offline scoring added $0.00. Recorded cumulative OpenRouter spend is $0.09822978.

The [final evaluation report](FINAL_EVALUATION_REPORT.md) documents the 15-recording sample, subjective interpretations, external attribution gaps and absence of independent inter-rater agreement. The findings are descriptive.

| Metric | Measurement | Target |
|---|---|---|
| Hit@5 | Answerable queries with mapped evidence in the first five chunks, plus separate recording hits | ≥85% |
| Retrieval recall | Distinct expected songs found divided by distinct expected songs per answerable query | Report macro song and chunk recall |
| Faithfulness | Supported claims divided by assessable claims in answers | ≥95% |
| Answer relevance | Approved relevance points divided by twice the eligible question count, with zero for suppressed answers | ≥85% |
| Citation validity | Validated releases divided by releases plus validator suppressions | 100%, also report reference resolution separately |
| Correct abstention | Unsupported questions declined divided by unsupported questions | 100% on test set |
| Latency | End-to-end P50 and P95 including retry, excluding indexing, with warm/cold conditions | P95 ≤10 seconds |

Save per-question CSV or JSON and actual summaries. Check IDs automatically and review claim support separately. Report answer coverage, retries, usage and cost where available. Exclude abstentions from faithfulness scoring.

## Beyond the assignment

[PRODUCT_ROADMAP.md](PRODUCT_ROADMAP.md) outlines proposed technical extensions. This specification governs the implemented MVP and its approved architecture.

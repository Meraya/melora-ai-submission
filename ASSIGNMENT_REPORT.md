# Melora AI — Where melody meets meaning.

**Mastering Agentic AI · Week 2 · Track 2 · Custom use case · 20 December 2026**

## 1. Assignment framework

| Field | Design decision |
| --- | --- |
| **Use case · one-liner** | My RAG app helps music lovers answer questions about song meanings and emotional fit from Melora’s 15 reviewed English, Hindi and Telugu song profiles in Streamlit, targeting at least 95% claim faithfulness, 85% answer relevance and a P95 response time of 10 seconds or less. |
| **Corpus** | The project owner maintains [15 approved JSON profiles](data/songs.json), five per language, as the source of truth. Original editorial readings sit alongside recording metadata and [catalog references](CORPUS_REVIEW.md). |
| **Ingestion and cleaning** | Python validates approval, identity and source fields, rejects duplicates and normalizes Unicode and whitespace. It retains aliases, field boundaries and provenance while excluding drafts and unauthorized lyrics. |
| **Ingestion and freshness** | Local scripts support manual ingestion and indexing. Weekly editorial review and searchability within 24 hours of approval are proposed service targets, with no measured guarantee. |
| **Chunking and embedding** | Section chunks target 100–200 tokens to keep related ideas together, compared with fixed 150-token windows overlapping by 30. OpenRouter’s `openai/text-embedding-3-small` represents passages and questions in the same 1,536-dimensional space for semantic search. |
| **Retrieve** | The default retrieves up to five passages by cosine similarity from Pinecone. Hybrid retrieval combines up to ten dense and ten local BM25 candidates using reciprocal rank fusion, deduplicates by chunk ID and returns up to five. |

## 2. Problem and product vision

A listener wants to hint at attraction without sounding intensely romantic. A search for “attraction” can surface exactly the wrong song. Melora helps the listener examine what a recording might express, how sharing it could be understood and which evidence supports that reading. The listener decides whether to share it.

## 3. Implemented MVP and technology stack

**Decode** explains a selected recording’s themes, symbolism and possible alternative readings. **Discover** recommends songs for a situation, with language and intensity controls. Streamlit’s **Research Studio** exposes settings, ranked passages, citations, timing, usage and agentic workflow events.

The Python application uses Pydantic for validation, tiktoken for passage sizing, the official Pinecone SDK for vector search and local BM25 for keyword matching. The OpenAI-compatible SDK calls OpenRouter for embeddings and structured generation with `openai/gpt-4.1-mini`.

Both experiences offer opt-in Apple Music playback and an external link. Apple serves the media directly. [Muted Chrome checks](UI_DESIGN_REVIEW.md#step-11b-apple-music-playback) verified 15 matching players and advancing playback timers for three recordings. Audible playback on the owner’s Mac remains unverified. Access depends on Apple, the account, region and browser.

## 4. Current architecture

```mermaid
flowchart TD
    J["Approved JSON profiles"] --> K["Validate, normalize and chunk"]
    K --> E["OpenRouter embeddings"]
    E --> P["Pinecone: melora-ai · two namespaces"]
    K --> M["Local BM25"]
    U["Streamlit · Decode or Discover"] --> V{"Validate request and select pipeline"}
    U -.->|Listener opts in| A["Apple Music player"]
    V -->|Traditional| T["LangChain Core · retrieve and prepare context"]
    V -->|Agentic| D["LangGraph · retrieve and grade evidence"]
    V -->|Unknown recording| X["Abstain"]
    P --> T
    M -->|Keyword or hybrid| T
    P --> D
    M -->|Keyword or hybrid| D
    D -->|Weak evidence, one retry| R["Rewrite within original constraints"]
    R --> D
    D -->|Insufficient| X
    T -->|Insufficient| X
    T -->|Supported| G["OpenRouter · generate structured claims"]
    D -->|Supported| G
    G --> C{"Validate citations and recording identity"}
    C -->|Pass| Y["Display answer and evidence"]
    C -->|Fail| Z["Withhold invalid draft"]
```

## 5. RAG lifecycle

1. **Prepare and index.** Both strategies reconstructed all 15 normalized profiles. The single `melora-ai` index holds 49 vectors in `fixed-150-30` and 50 in `section-100-200`. Content fingerprints support embedding reuse and compatibility checks.
2. **Retrieve and select.** Validate the recording and filters, then search the selected namespace or local keyword index. Hybrid search combines ranks with a fusion constant of 60. The context builder checks passage identity, approval and the 3,200-token evidence budget.
3. **Generate or abstain.** With sufficient interpretive evidence, the model produces structured claims citing included passages. Unknown recordings and insufficient evidence have explicit abstention paths.
4. **Validate and display.** Python checks same-recording citations and required claims, resolves factual links from stored metadata and suppresses invalid drafts. Research Studio lets the listener inspect what was retrieved and omitted.

## 6. LangChain and LangGraph responsibilities

[Traditional RAG](src/melora/rag.py) uses a LangChain Core `RunnableSequence` to pass search results into context preparation. The evidence gate, generation and citation checks follow. [Agentic RAG](src/melora/agentic.py) uses a separate LangGraph `StateGraph` to grade evidence and choose generation, one revised search or abstention. External tracing is disabled.

**Measurement boundary.** The live evaluation used direct calls for the traditional stages. LangChain Core composition was added afterward. All [14 offline parity cases](SUBMISSION_CHECKLIST.md#9-step-12b-reconciliation) matched with fixed clocks, including evidence, outputs, citations, abstentions and mocked call counts. Live performance of the revised sequence has not been measured.

## 7. Comparative evaluation

On 19 December 2026, run `mvp10` applied four configurations to the same [20 approved questions](EVALUATION_DATASET_REVIEW.md) in rotating order. Each ran once on 18 answerable requests and two controls, giving 80 unique pairs. All four achieved 18/18 evidence hits at five and 2/2 correct control abstentions.

| Configuration | Chunk / song recall@5 | Released | Supported claims | Relevance points | Suitable / unambiguous | Median / P95, seconds | USD per 20 attempts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Fixed, dense, traditional | 80.19% / 98.15% | 18/18 | 90/104 | 32/36 | 16/20 | 5.405 / 10.521 | 0.01986480 |
| **B · Section, dense, traditional** | **86.57% / 93.52%** | **18/18** | **97/100** | **34/36** | **16/18** | **5.304 / 7.404** | **0.01896440** |
| C · Section, hybrid, traditional | 83.33% / 93.52% | 16/18 | 80/84 | 29/36 | 12/14 | 5.611 / 9.317 | 0.01820600 |
| D · Section, hybrid, agentic | 83.33% / 93.52% | 17/18 | 75/76 | 34/36 | 12/12 | 6.472 / 10.270 | 0.02633520 |

**Reviewer provenance.** AI-assisted blinded semantic assessment with human editorial approval following guided review. ChatGPT proposed 502 ratings against the masked evidence and rubric. The owner approved all unchanged before configuration identities were restored.

Relevance awards two points for a fully relevant answer and one for a partial answer. Three suppressed drafts earned zero. The 69 releases scored 129/138 (93.48%), falling to 129/144 (89.58%) across eligible attempts. Faithfulness covers released claims. Suitability excludes five ambiguous suggestions. Timing includes suppressed attempts and excludes controls.

![B and D tied on relevance. B released all eligible answers.](assets/evaluation/answers.svg)

![B had the lowest median and P95 latency. A and D exceeded the ten-second ceiling.](assets/evaluation/latency.svg)

OpenRouter reported $0.08337040 for 90 chat calls plus $0.00000440 for shared embeddings, totaling **$0.08337480**. The table excludes shared preparation. Pinecone reported 75 read units. Its dollar cost was unavailable.

Additional charts cover [retrieval](assets/evaluation/retrieval.svg), [faithfulness and suitability](assets/evaluation/support.svg) and [cost versus relevance](assets/evaluation/cost.svg). The [evaluation report](FINAL_EVALUATION_REPORT.md) provides the full case analysis.

## 8. Findings and approved architecture

**The owner selected B as the default.** B alone met all six targets. It achieved 100% Hit@5, 97% faithfulness, 94.44% relevance, 100% validated responses, 100% correct control abstention and a 7.404-second P95.

- **Chunking.** Moving from A to B raised chunk recall by 6.39 percentage points and claim support by 10.46 points. Song recall fell 4.63 points. Segmentation also changed the number of relevant chunks.
- **Hybrid search.** C improved song coverage on two discovery questions, but both drafts failed validation. End-to-end relevance fell 13.89 points from B.
- **Agentic screening.** On Q13, C and D retrieved the same ranking. D rejected an intense suggestion and returned *Maate Vinadhuga*. D tied B on relevance with fewer releases and twice as many chat calls. D remains selectable when extra scrutiny justifies the cost and wait.

## 9. Limitations and lessons

All 436 submitted citation IDs resolved, yet 18 released claims lacked support and four contradicted their evidence. Structural checks and semantic review answer different questions. D used zero live rewrites, so recovery remains mock-tested only.

The study covered 15 recordings and 20 questions, seven previously explored. P95 equals the slowest of 18 eligible observations. Ratings share questions and evidence. There was no independent human annotation, inter-rater agreement measurement or statistical significance analysis. Five profiles lack external language attribution. Filtering stored labels cannot establish multilingual query performance, artist intent or listener reaction.

## 10. Long-term vision · Planned

The [roadmap](PRODUCT_ROADMAP.md) proposes expanding the frozen 15-song baseline through separate releases of roughly 45 and eventually 100 or more reviewed recordings. An orchestrator could coordinate interpretation, emotional and cultural analysis, communication intent, discovery and evidence review. A proposed Neo4j graph could connect related readings across languages. Graph RAG, specialist agents, audio analysis and consent-based memory remain future work.

## 11. Reproduction and demonstration

Use Python 3.12.16 and the [locked environment instructions](DEVELOPMENT_LOG.md#reproduce-the-environment). On a fresh setup, prepare both chunk sets with [the local ingestion guide](DEVELOPMENT_LOG.md#local-ingestion-and-chunking). Package installation and the first tokenizer download require network access. In the prepared repository, run the following commands.

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

The recorded Step 12B suite passed 280 tests. Open [Melora locally](http://127.0.0.1:8501). Live submissions require private provider credentials, populated Pinecone namespaces and may incur charges. A fresh clone lacks the private experiment artifacts needed to regenerate the figures.

For the [five-minute demo](DEMO_SCRIPT.md), use **Decode → Delicate → Traditional RAG → Dense** for Q02, then **Discover → Agentic RAG → Hybrid** for Q13. Keep section chunks, five passages and all languages. Leave intensity at **Any** for Q13. Open Research Studio to follow a citation and the agent’s decision. For an offline presentation, use the saved case cards and Q19/Q20 abstentions without submitting requests or opening Apple.

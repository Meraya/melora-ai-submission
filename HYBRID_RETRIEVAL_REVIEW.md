# Step 8 · BM25 and hybrid retrieval

## Decision

Keep dense retrieval as the default. In the five exploratory questions, combining ranks recovered one missing song but also elevated a poor match for an explicit constraint. These examples have no independently reviewed relevance labels. They cannot establish a general improvement in relevance, recall, Hit@5 or faithfulness.

## How it works

1. Both paths use the existing approved chunks. The loader verifies the pinned corpus, manifest provenance, tokenizer, strategy configuration, hashes, counts and reconstructed content before use. Missing or incompatible inputs stop the operation. The sparse cache holds two indexes keyed by strategy and ordered pairs of chunk ID and exact text. Changed text or order forces a new index. Metadata comes from the current verified records.
2. Dense search keeps the original Pinecone order and cosine scores. BM25Okapi measures matching words using term frequency, document length and rarity across the selected strategy. Tokenization applies Unicode NFKC and case folding, splits on punctuation and whitespace and keeps digits and combining marks attached to words. It indexes the same text used for embedding, including the title prefix. No extra title boosts, translation, stemming or language-specific segmentation are applied. Script changes, transliteration variants and word endings can prevent matches. Frequent function words and words in warnings can match.
3. Exact title or alias lookup resolves to a song ID. The namespace, language and song filters restrict both lists. Sparse search checks every eligible chunk before truncation. It requires at least one shared term even when the corresponding score is zero or negative. A missing match never earns a filler position. Intensity stays a generation preference.
4. Hybrid retrieves ten per branch by default. For each stable chunk ID, add **1 / (60 + rank)** for each branch that returned it. Ranks start at one. A missing rank contributes zero and appears as null. The raw cosine and BM25 scores stay separate. For example, ranks 1 and 3 contribute 1/61 + 1/63. Sort by descending sum then ascending chunk ID. Return up to five chunks. Different passages of one song remain eligible. A higher RRF value indicates stronger ranking support, without estimating the probability of a correct answer.
5. Both CLI tools accept `--retrieval dense|sparse|hybrid`, `--dense-depth` and `--sparse-depth` (1–100), `--rrf-k` (1–10000) and `--top-k` (1–10 in RAG, 1–10000 in retrieval-only search). Single branches use top-k directly. Section chunks remain the default. A completed empty branch is valid and its count is visible. If a branch raises an error, the request stops with no fallback or generation. Research studio distinguishes the requested method from the completed retrieval. Empty or facts-only context follows the existing abstention path.
6. The original context builder, prompts, generation schema, citation rules, factual links and cost tracking remain in place. The mode selector updates session state. Only explicit submission starts RAG. Sparse retrieval itself needs no embedding or Pinecone connection. Live RAG can still use paid generation.

## Offline experiment

The following results use **local exact cosine** on 99 previously cached document vectors. They were obtained without Pinecone. All five exact queries passed preflight, and ten lookups hit the query cache with zero misses. No document embedding, generation or index mutation occurred. Additional OpenRouter expenditure was $0.00.

Each strategy uses the first five entries of each top-ten branch as its comparison baseline and the same ten candidates for fusion. This isolates fusion while preserving the earlier Step 6 searches. The first lexical query per strategy includes index construction. Times exclude startup, artifact checks and loading the 99 document vectors. Local measurements cannot predict Pinecone latency.

| Query | Filter |
| --- | --- |
| Q1 · Find songs about unspoken affection and tentative romantic interest. | None |
| Q2 · Explain the emotional meaning of Tere Bina from Guru. | song_id=SONG-009 |
| Q3 · Find Telugu songs about peaceful independence and self-discovery. | language=Telugu |
| Q4 · Find songs expressing attraction without sounding intensely romantic. | None |
| Q5 · Find music about accepting heartbreak and emotional separation. | None |

The table gives distinct song counts in dense / sparse / hybrid top five, shared chunk IDs in the two candidate lists and elapsed milliseconds for dense / sparse / total including fusion. Dense includes the cached question lookup.

| Case | Strategy | Songs | Shared | ms | First hybrid song |
| --- | --- | --- | ---: | --- | --- |
| Q1 | fixed-150-30 | 3 / 3 / 3 | 2 | 1.17 / 1.65 / 2.84 | Delicate |
| Q1 | section-100-200 | 4 / 4 / 4 | 3 | 1.14 / 1.33 / 2.49 | Inkem Inkem Inkem Kaavaale |
| Q2 | fixed-150-30 | 1 / 1 / 1 | 3 | 0.60 / 0.08 / 0.69 | Tere Bina |
| Q2 | section-100-200 | 1 / 1 / 1 | 3 | 0.58 / 0.07 / 0.65 | Tere Bina |
| Q3 | fixed-150-30 | 4 / 3 / 3 | 8 | 0.74 / 0.10 / 0.84 | Life of Ram |
| Q3 | section-100-200 | 3 / 4 / 4 | 8 | 0.73 / 0.10 / 0.84 | Life of Ram |
| Q4 | fixed-150-30 | 4 / 2 / 4 | 3 | 1.07 / 0.09 / 1.17 | Inkem Inkem Inkem Kaavaale |
| Q4 | section-100-200 | 5 / 4 / 4 | 6 | 1.12 / 0.11 / 1.25 | Inkem Inkem Inkem Kaavaale |
| Q5 | fixed-150-30 | 4 / 4 / 4 | 4 | 1.10 / 0.11 / 1.22 | Tere Bina |
| Q5 | section-100-200 | 3 / 4 / 5 | 6 | 1.09 / 0.10 / 1.20 | Tere Bina |

### Top five by chunk

Each cell lists song number and zero-based chunk suffix in rank order. For example, 01.3 in the section row means `SONG-001:section-100-200:003`. The [corpus review](CORPUS_REVIEW.md) maps song numbers to titles.

| Case | Strategy | Dense | BM25 | Hybrid |
| --- | --- | --- | --- | --- |
| Q1 | fixed-150-30 | 01.1 03.3 09.2 01.2 09.1 | 01.2 05.2 05.1 02.2 01.3 | 01.2 05.2 01.1 03.3 05.1 |
| Q1 | section-100-200 | 03.3 09.2 05.3 04.1 03.1 | 01.3 05.3 02.3 02.1 06.2 | 05.3 01.3 03.1 03.3 09.2 |
| Q2 | fixed-150-30 | 09.0 09.1 09.2 | 09.0 09.1 09.2 | 09.0 09.1 09.2 |
| Q2 | section-100-200 | 09.0 09.1 09.2 | 09.0 09.1 09.2 | 09.0 09.1 09.2 |
| Q3 | fixed-150-30 | 13.0 15.2 15.0 14.0 05.0 | 15.2 15.0 13.0 05.2 05.1 | 15.2 13.0 15.0 05.0 05.1 |
| Q3 | section-100-200 | 15.2 13.1 14.1 15.1 14.0 | 15.2 15.1 13.1 05.3 12.0 | 15.2 13.1 15.1 12.0 14.0 |
| Q4 | fixed-150-30 | 01.3 03.3 01.2 13.0 05.2 | 05.2 02.2 05.1 05.0 02.1 | 05.2 13.0 01.2 01.3 02.2 |
| Q4 | section-100-200 | 01.3 13.1 12.1 05.3 03.3 | 05.3 02.3 05.1 01.1 13.2 | 05.3 13.1 01.3 02.3 13.2 |
| Q5 | fixed-150-30 | 06.1 09.0 09.1 10.0 04.2 | 09.1 10.1 10.0 05.2 14.1 | 09.1 10.0 09.0 14.1 06.1 |
| Q5 | section-100-200 | 09.1 04.3 04.1 06.2 06.1 | 09.1 10.1 10.2 14.2 05.3 | 09.1 04.3 10.1 06.2 14.2 |

All ten cases passed filter and duplicate checks. The ignored `.cache/step8-local.jsonl` stores ordered candidates, full IDs, titles, raw scores, nullable branch ranks, fused ranks and scores, provenance, timings and cache status. Earlier experimental files remain untouched.

- **Q1** · Section dense missed Delicate in its top five. BM25 ranked it first and hybrid second. Fixed dense and hybrid both led with Delicate.
- **Q2** · All three methods returned only the three Tere Bina chunks in each strategy. The factual chunk led. A factual match alone cannot support an emotional claim.
- **Q3** · Life of Ram led hybrid in both strategies. All returned chunks carried the Telugu label. Existing attribution warnings remain relevant.
- **Q4** · Dense led with Delicate. Both hybrid lists promoted high-intensity Inkem Inkem Inkem Kaavaale to first. Shared words about attraction can occur in cautions about unsuitable situations. The rankings give no evidence of better restraint.
- **Q5** · Someone Like You stayed fourth in section hybrid and fell from first to fifth in fixed hybrid. Tere Bina led both fused lists. Separation and acceptance remain difficult to distinguish.

## Live Pinecone comparison · 19 December 2026

The approved run used the existing `melora-ai` index. Each question above used its original text and filters once per namespace. The dense baseline and hybrid ranking shared each top-ten search. The ignored `.cache/step8-pinecone.jsonl` contains the original live output. The comparison used the saved `.cache/step8-local.jsonl` unchanged.

**No rankings changed.** All 86 dense positions matched exact local cosine by ordered chunk ID across ten cases. The mean absolute cosine difference was 0.00007854 and the maximum was 0.00024240. All 86 BM25 positions and scores and all 46 fused positions and scores matched. RRF depends on positions, so these small cosine differences had no effect. The top-five table and song coverage above apply to both runs. This agreement applies only to these queries.

Q2 returned exactly three Tere Bina chunks per namespace in every list. Q3 returned only Telugu records in both strategies. Q1, Q4 and Q5 remained unfiltered. No list contained duplicate chunk IDs or records from another strategy. No rankings were adjusted.

### Measured latency in milliseconds

| Case | Strategy | Local cosine | Pinecone call | Live dense incl. cache and checks | Live BM25 | Local hybrid total | Live hybrid total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Q1 | fixed-150-30 | 0.58 | 680.48 | 681.75 | 2.64 | 2.84 | 684.41 |
| Q1 | section-100-200 | 0.54 | 144.48 | 145.47 | 2.40 | 2.49 | 147.89 |
| Q2 | fixed-150-30 | 0.05 | 83.17 | 84.27 | 0.24 | 0.69 | 84.54 |
| Q2 | section-100-200 | 0.05 | 93.08 | 94.51 | 0.57 | 0.65 | 95.12 |
| Q3 | fixed-150-30 | 0.18 | 89.06 | 92.00 | 0.72 | 0.84 | 92.79 |
| Q3 | section-100-200 | 0.18 | 64.33 | 66.43 | 0.69 | 0.84 | 67.18 |
| Q4 | fixed-150-30 | 0.52 | 91.41 | 93.52 | 0.69 | 1.17 | 94.27 |
| Q4 | section-100-200 | 0.56 | 60.69 | 62.71 | 0.62 | 1.25 | 63.39 |
| Q5 | fixed-150-30 | 0.50 | 97.21 | 99.96 | 0.66 | 1.22 | 100.69 |
| Q5 | section-100-200 | 0.53 | 89.69 | 92.08 | 0.63 | 1.20 | 92.77 |

The median Pinecone call took 90.55 ms compared with 0.51 ms for the local cosine search. The first Pinecone call was the slowest at 680.48 ms and is included in the results. The other nine ranged from 60.69 to 144.48 ms. Median hybrid retrieval took 93.53 ms live and 1.18 ms locally. Totals include the cached query lookup, dense retrieval, validation, lexical retrieval and fusion. They exclude setup, index readiness checks and generation. Each case ran once.

### Usage and cost

The five cached query vectors served ten searches with ten hits and zero misses. No embedding or generation requests were made. Actual additional OpenRouter expenditure was **$0.00**. Pinecone reported one read unit per search, ten read units total. Account billing was not inspected, so the incremental Pinecone dollar charge is unknown. There were no writes, deletions, new resources or upgrades. The approved ten-search budget is exhausted.

## Verification and reproduction

The clean baseline was main at `5b6b8ce` with 157 tests. The expanded offline suite passed 185 tests in 1.41 seconds after the live comparison. No new dependency, corpus edit or model change was needed. The UI check used Streamlit AppTest with a mocked response. The [CLI examples](DEVELOPMENT_LOG.md#step-8--choose-a-retriever) include filtered searches and dry-run RAG.

```sh
# Run from the repository root (the folder containing app.py).
source .venv/bin/activate
python -m pytest -q
python scripts/compare_retrieval.py > .cache/step8-local.jsonl
```

Expect ten JSON lines. Comparison has no OpenRouter client and stops on a missing query vector. With separate approval, adding `--pinecone` uses one read-only search per question per strategy. The script checks index configuration and readiness before searching.

Added `src/melora/sparse_retrieval.py`, `scripts/compare_retrieval.py`, `tests/test_hybrid.py` and this review. Updated `src/melora/retrieval.py`, `src/melora/vector_store.py`, `src/melora/rag.py`, `src/melora/rag_models.py`, `src/melora/ui/presentation.py`, `app.py`, `scripts/search_corpus.py`, `scripts/ask_melora.py`, `README.md` and `PROJECT_SPEC.md`.

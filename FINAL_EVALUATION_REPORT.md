# Melora AI · Final comparative RAG evaluation

**MVP decision brief · 19 December 2026 · Run `mvp10`**

> **Step 12B clarification, 20 December 2026.** The storage description below corrects an earlier reference to two Pinecone indexes. These are the original Step 10 measurements. The owner subsequently approved B in Step 11. The [LangChain Core sequence](PROJECT_SPEC.md#step-12b--traditional-rag-orchestration) was added after this run and checked offline only.

## Executive summary

**Recommend configuration B for the MVP default, pending owner approval.** Split profiles by section (`section-100-200`), retrieve five passages by dense vector similarity and use Traditional RAG to generate one cited answer. This recommendation leaves application settings unchanged.

B answered all 18 eligible questions, supported 97 of 100 released claims and earned 34 of 36 relevance points. It was the only configuration to meet all six targets. Its slowest answerable attempt took 7.404 seconds. B still offered two unsuitable recommendations, both involving a distinction between affection and letting go.

D, the LangGraph workflow, earned the same 34 points with 17 fully relevant answers and one suppressed draft. All 12 recommendations it released were suitable. It took 36 chat calls versus B's 18, cost $0.00737080 more across 20 attempts and missed the 10-second P95 target. The trade-off is whether extra evidence screening justifies fewer choices, longer waits and a higher cost.

## Methodology and configuration matrix

Retrieval-augmented generation (RAG) searches reviewed music profiles, then asks a model to answer using the retrieved passages. We evaluated three questions separately. Did search find useful evidence? Did the response accurately use it? Did the recommendation fit the listener's situation?

| ID | Chunking | Retrieval | Pipeline |
| --- | --- | --- | --- |
| A | Fixed-150-30 | Dense | Traditional RAG |
| B | Section-100-200 | Dense | Traditional RAG |
| C | Section-100-200 | Hybrid BM25 + dense RRF | Traditional RAG |
| D | Section-100-200 | Hybrid BM25 + dense RRF | LangGraph Agentic RAG |

The [frozen set](EVALUATION_DATASET_REVIEW.md) covered six interpretations, six discoveries, four emotional constraints, two language filters and two abstention controls. Each configuration ran once on each question in rotating order. All **80 unique pairs** matched the recorded schedule, requests and filters.

- **Search.** The same 15 profiles supplied two namespaces, `fixed-150-30` and `section-100-200`, in one Pinecone index, `melora-ai`. Dense search used `openai/text-embedding-3-small`. Hybrid search combined ten candidates each from dense similarity and BM25 word matching using equal-weight reciprocal rank fusion (RRF, constant 60). All configurations requested five results.
- **Generation.** All used `openai/gpt-4.1-mini` with temperature 0.2, up to 3,200 evidence tokens and 1,000 output tokens. D additionally graded evidence and could rewrite the query once. The application checked citations before releasing answers.
- **Review.** ChatGPT assessed masked answers against the supplied passages and rubric. The owner approved all 502 proposed ratings unchanged. Provenance is **AI-assisted blinded semantic assessment with human editorial approval following guided review**. The approved ratings were frozen before restoring identities. Only scores and notes differed from the masked source. The offline import preserved all original automated scores.
- **Targets.** Evidence Hit@5 ≥85%, supported claims ≥95%, normalized relevance ≥85%, validated responses 100%, correct control abstentions 100% and answerable P95 ≤10 seconds. Suitability was descriptive.

## Retrieval quality

All configurations found a mapped passage and a positive recording for **18/18** answerable questions. A hit means at least one useful result. Recall measures how much of the labeled evidence was found. Each question contributes equally to the mean, with separate reference sets for passages and songs.

| Run | Chunk Recall@5 | Song Recall@5 | MRR@5 | Precision@5 |
| --- | ---: | ---: | ---: | ---: |
| A | 80.19% | 98.15% | 16.25/18 = 0.9028 | 45/90 (50.00%) |
| B | 86.57% | 93.52% | 16.25/18 = 0.9028 | 33/90 (36.67%) |
| C | 83.33% | 93.52% | (15 + 5/6)/18 = 0.8796 | 32/90 (35.56%) |
| D | 83.33% | 93.52% | (15 + 5/6)/18 = 0.8796 | 32/90 (35.56%) |

MRR averages the reciprocal rank of the first mapped passage. Precision counts mapped passages across 18 × 5 slots. Each run filled 80 slots, leaving ten unfilled. Fixed windows often split the same material into more relevant pieces. On Q12, A found 5/6 mapped chunks and B found 4/4. B covered a larger fraction even though it returned fewer mapped passages. See the [per-question denominators](EVALUATION_REVIEW.md#per-question-recall-audit).

![All configurations hit on every eligible query. B had the highest chunk recall and A the highest song recall.](assets/evaluation/retrieval.svg)

## Semantic quality and reliability

| Run | Claims | Supported | Unsupported | Contradicted | Suitable / clear | Ambiguous / all | Unsuitable / all |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 104 | 90 (86.54%) | 12 (11.54%) | 2 (1.92%) | 16/20 (80%) | 2/22 (9.09%) | 4/22 (18.18%) |
| B | 100 | 97 (97%) | 3 (3%) | 0 (0%) | 16/18 (88.89%) | 2/20 (10%) | 2/20 (10%) |
| C | 84 | 80 (95.24%) | 2 (2.38%) | 2 (2.38%) | 12/14 (85.71%) | 1/15 (6.67%) | 2/15 (13.33%) |
| D | 76 | 75 (98.68%) | 1 (1.32%) | 0 (0%) | 12/12 (100%) | 0/12 (0%) | 0/12 (0%) |
| Pooled | 364 | 342 (93.96%) | 18 (4.95%) | 4 (1.10%) | 56/64 (87.50%) | 5/69 (7.25%) | 8/69 (11.59%) |

All 364 released claims were assessable. Every submitted citation ID resolved, yet 22 released claims lacked support or conflicted with the evidence. A valid link cannot establish that the passage supports the wording. Suitability has no pass threshold. The rubric excludes five ambiguous suggestions. Across all 69 suggestions, 56 (81.16%) were clearly suitable. D returned 12 recommendations across 11 of 12 eligible Discover requests. B returned 20 across all 12, including 16 suitable suggestions. Selective output can raise a percentage while giving listeners fewer options.

![D had the highest faithfulness and suitability among released outputs, with the fewest recommendations.](assets/evaluation/support.svg)

| Run | Completion | Full / partial relevance | Relevance on releases | End-to-end relevance | Validation failures | Partial evidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 18/18 (100%) | 14 / 4 | 32/36 (88.89%) | 32/36 (88.89%) | 0/18 (0%) | 1/18 (5.56%) |
| B | 18/18 (100%) | 16 / 2 | 34/36 (94.44%) | 34/36 (94.44%) | 0/18 (0%) | 0/18 (0%) |
| C | 16/18 (88.89%) | 13 / 3 | 29/32 (90.63%) | 29/36 (80.56%) | 2/18 (11.11%) | 0/18 (0%) |
| D | 17/18 (94.44%) | 17 / 0 | 34/34 (100%) | 34/36 (94.44%) | 1/18 (5.56%) | 0/18 (0%) |
| Pooled | 69/72 (95.83%) | 60 / 9 | 129/138 (93.48%) | 129/144 (89.58%) | 3/72 (4.17%) | 1/72 (1.39%) |

Two points mean fully relevant and one means partially relevant. The three suppressions automatically earned zero on the end-to-end measure and had no semantic ratings. All eight controls were excluded. No judgments are pending. The single partial-evidence release earned full relevance.

![B and D earned equal end-to-end relevance. A and B released answers to all eligible requests.](assets/evaluation/answers.svg)

**Structural checks.** All 436 submitted references resolved and all 389 submitted claims had structurally valid references. The response validator also requires a fit claim first for each Discover recommendation. Q07-C, Q08-C and Q08-D failed that rule, withholding 25 claims. Validated response rates matched the completion column. The 69 releases comprised 68 answered and one partial-evidence result. All eight controls abstained correctly.

**Constraints.** No released recommendation violated song or language metadata. A violated one intensity filter in 22 recommendations and C returned one explicit exclusion in 15. B and D had zero automated violations in 20 and 12 recommendations respectively. Semantic assessment found additional poor fits.

## Performance and cost

All timings below are seconds across 18 answerable attempts per run, including suppressed drafts. Each pair is median / nearest-rank P95. Retrieval and generation use the saved stage timers. Agentic grading, validation and setup are outside final generation. Stage percentiles cannot be added to obtain total latency.

| Run | Retrieval | Generation | End to end | Rounds / 20 attempts | Generation + grading calls | All run USD / releases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0.257 / 1.008 | 4.772 / 9.889 | 5.405 / 10.521 | 19/20 | 18 + 0 | 0.01986480/18 = 0.00110360 |
| B | 0.270 / 0.387 | 4.676 / 6.654 | 5.304 / 7.404 | 19/20 | 18 + 0 | 0.01896440/18 = 0.00105358 |
| C | 0.305 / 0.361 | 4.925 / 8.643 | 5.611 / 9.317 | 19/20 | 18 + 0 | 0.01820600/16 = 0.00113788 |
| D | 0.300 / 0.421 | 3.233 / 5.992 | 6.472 / 10.270 | 18/20 | 18 + 18 | 0.02633520/17 = 0.00154913 |

The last column spreads failed attempt costs over successful releases. The existing billing table below also reports the mean cost of successful attempts alone and the mean across 20 attempted queries. Both tables exclude the shared embedding batch.

![B had the lowest median and P95 latency. A and D exceeded ten seconds at P95.](assets/evaluation/latency.svg)

With 18 attempts per configuration, nearest-rank P95 equals the maximum. Q18 produced both threshold misses. D's grading added 45.432 seconds across 18 requests. Its shorter final generation stage did not offset that overhead.

| Run | Chat in / out | Embedding input | Reported USD | USD per request | USD per answered request | Searches / RU | Cache hit / miss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 26402 / 5815 | 0 | 0.01986480 | 0.00099324 | 0.00110360 | 19 / 19 | 19 / 0 |
| B | 26135 / 5319 | 0 | 0.01896440 | 0.00094822 | 0.00105358 | 19 / 19 | 19 / 0 |
| C | 26131 / 5518 | 0 | 0.01820600 | 0.00091030 | 0.00099548 | 19 / 19 | 19 / 0 |
| D | 40798 / 6884 | 0 | 0.02633520 | 0.00131676 | 0.00142576 | 18 / 18 | 18 / 0 |

All 75 searches used cached query embeddings and consumed 75 Pinecone read units. Pinecone dollar charges were unavailable. OpenRouter reported $0.08337040 for 90 chat calls plus $0.00000440 for a shared batch of 13 embeddings (220 tokens). **Total reported run expenditure was $0.08337480.** Step 10F added $0.00. Cost per request divides configuration spend by 20, including controls. Cost per answered request averages costs of released attempts only.

![Mean USD per scheduled attempt versus normalized relevance. B tied D on relevance at lower cost.](assets/evaluation/cost.svg)

The scatter plot magnifies the observed range. C had the lowest cost per attempt. B had the lowest total spend per released answer when the cost of unsuccessful attempts was included.

## What the architectural changes delivered

Changes below are absolute percentage points for rates. The [detailed comparison](EVALUATION_REVIEW.md#pairwise-changes) includes all rate differences.

- **A → B · Chunking.** Section boundaries raised chunk recall by 6.39 points and claim support by 10.46 points. Song recall fell 4.63 points. Q13 shows how a fixed window can interrupt a qualification. Evidence coherence had no separate score, so its contribution remains uncertain.
- **B → C · Hybrid retrieval.** BM25 and RRF improved song coverage on Q07 and Q08 but lost coverage on Q13 and Q16. Mean song recall was unchanged. Chunk recall fell 3.24 points and end-to-end relevance fell 13.89 points. C suppressed both Q07 and Q08.
- **C → D · Workflow.** Initial rankings matched on 18/18 questions. D retained 45/80 passages with no loss in mapped recall. Suitability rose 14.29 points and relevance rose 13.89 points. All 18 took one retrieval round. D rewrote 0/18 queries and stopped both controls locally. Live recovery from insufficient evidence remains unmeasured.
- **A → D · Complete pipeline.** Claim support rose 12.15 points and suitability rose 20 points. Completion fell 5.56 points. Median latency rose 1.067 seconds and P95 fell 0.251 seconds. D cost $0.00647040 more. Multiple components changed together, limiting causal attribution.

## Case-level error analysis

Questions are verbatim. Evidence and responses are summarized from the saved ranks and released claims. Scores are relevance out of two unless otherwise labeled. The explanations are hypotheses about what shaped the output. The records cannot establish model intent.

- **Q07 · “Find songs about unspoken affection and tentative romantic interest.”** A retrieved Tere Bina at ranks 3 and 5, including a warning against casual early flirting. It offered that recording alongside suitable Delicate and Iktara. The assessment marked Tere Bina unsuitable and A scored 1/2. D discarded the Tere Bina passage and returned just Delicate and Iktara, both suitable, scoring 2/2. A may have weighted shared affection above the stage of the relationship.
- **Q13 · “Find songs expressing attraction without sounding intensely romantic.”** C and D ranked Inkem Inkem Inkem Kaavaale first. Its passage warns about intense infatuation and discreet hints. C recommended it alongside Maate Vinadhuga and Delicate. Two claims contradicted the passage, the song was unsuitable and C earned 1/2. D's grader rejected the high-intensity candidate. D offered only Maate Vinadhuga and earned 2/2. Selection changed despite identical retrieval.
- **Q13 · Chunk boundaries.** A's third passage about Delicate ended mid-thought at “An invitation to”. Its fourth cut off the analysis of Maate Vinadhuga at “a stubborn conversation”. B's second passage included the interpretation of hesitation and independence. A and B both offered Delicate, Iktara and Maate Vinadhuga and both earned 2/2. Only A reported partial evidence. Fragmentation is observable and could reduce coherence. There was no controlled test of why A used that status or separate coherence rating.
- **Q16 · “What could I share to wish someone well as we part, without asking for another chance?”** B found Channa Mereya first, Fix You second and Someone Like You fifth. It recommended all three (1/2). The farewell was suitable, support during hardship was unsuitable, and the unresolved attachment in Someone Like You was ambiguous. B may have treated goodwill alone as sufficient. D retained the first-ranked Channa Mereya farewell passage and recommended it alone (2/2).
- **Q08 · “Find music about accepting heartbreak and emotional separation.”** B ranked Tere Bina first on longing for shared belonging. It presented that as a fit alongside Someone Like You and Agar Tum Saath Ho (1/2). These were unsuitable, suitable and ambiguous respectively. Two claims lacked support. Separation alone does not establish acceptance. D found Channa Mereya and Someone Like You at ranks 3 and 4. Validation stopped the draft for a missing required first fit claim. No semantic score was assigned and end-to-end credit was zero.
- **Q15 · “I want a subtle song about noticing feelings before I am ready to name them. Any ideas?”** A's first Delicate passage explicitly said moderate. A acknowledged that label but still recommended it under the subtle filter, a contradiction. Life of Ram also missed the emotional situation. Only Iktara fit (1/2 overall). B retrieved Iktara first and returned it alone (2/2). The candidate list could contain other intensities, leaving room for an output constraint error.
- **Q05 · “How do the waves in Kadalalle reflect what it feels like to miss someone?”** A explained the ebb and flow of longing (2/2). Its third passage warned against promising a definite reunion. The response instead warned against use when reunion was uncertain. That claim's valid citation led to a contradiction rating. A change in the condition reversed the practical advice.
- **Q19 · “What does this song mean?”** With SONG-999, A–D found no catalog entry, skipped retrieval and returned the outside-collection message. Correct control outcome 4/4. Local identity validation explains the stop.
- **Q20 · “Find songs about unspoken affection and tentative romantic interest.”** SONG-009 plus English was incompatible. A–C got empty search results and said the evidence was insufficient. D stopped locally because no recording matched the filters. Correct control outcome 4/4. Neither control has a semantic score.

## Architecture recommendation

**Use B for routine Decode and Discover requests.** Its single generation step is preferable when a fast answer, broad choice and predictable cost matter. It cleared all six targets. Q08 and Q16 show where a reviewer should still check whether every recommendation satisfies the requested emotional transition.

**Keep D available for selective evidence review.** When a listener wants a discreet hint or a farewell without pressure, an unsuitable suggestion can undermine the whole answer. D's screening helped on Q13 and Q16. Choose it when that extra check merits the latency and expense, and when fewer recommendations are acceptable. Q08 shows that grading cannot guarantee a releasable answer.

**Implemented today.** Users can already choose the pipeline and retrieval method. D supports one bounded rewrite. This report makes no runtime changes.

**Future work.** Before considering automatic routing or a new default, test unseen requests with competing emotional constraints, recruit independent raters and measure recovery on genuinely weak retrieval. Resolve the remaining language attributions. These are proposed experiments.

## Limitations

The corpus contains 15 recordings across three languages. Seven of 20 questions overlapped development examples. One run per pair provides little evidence about sampling or network variation. The same questions recur across pipelines and claims share passages. The 502 ratings are correlated observations. No statistical significance test was performed.

The profiles and judgments involve subjective interpretations. Approval following guided review provides editorial oversight. There was no independent human annotation or inter-rater agreement measurement. Answer style or passage boundaries could reveal a pipeline despite masking. Suitability cannot predict a listener's reaction or establish an artist's intent.

All profiles have catalog references. External language attribution remains unresolved for SONG-009, SONG-010, SONG-011, SONG-013 and SONG-014. Successful filtering verifies behavior against stored labels. It cannot verify those labels independently.

## Offline reproducibility

The five figures are included with this report. To verify fingerprints and regenerate charts, use the original local workspace with the ignored `mvp10` artifacts and existing Python environment. A fresh clone alone lacks the private inputs.

```sh
# Run from the repository root (the folder containing app.py).
.venv/bin/python scripts/report_evaluation.py
.venv/bin/python -m pytest -q
git diff --check
```

Expect 80 cases, 502 ratings, verified input hashes, five SVGs and `measures.csv` under `.cache/evaluation/live/mvp10/step10f/report/`. The report command reads saved measurements and does not replay the live run. See the [audit record and fingerprints](EVALUATION_REVIEW.md#masked-review-and-stored-outputs) and [scoring rubric](EVALUATION_REVIEW.md#semantic-review-protocol).

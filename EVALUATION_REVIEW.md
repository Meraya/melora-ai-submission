# Step 10 · Final comparative RAG evaluation

**Run mvp10 completed on 19 December 2026.** All 80 scheduled pairs ran once. None remain incomplete. The [owner-approved set](EVALUATION_DATASET_REVIEW.md) contains 18 answerable requests and two controls. Step 10F scored the saved live responses offline. The original run used no fixtures or judge calls.

The draft fingerprint was `4c01b234399e7cb63f49b337472f5cdbc632a6ae3adb9d1f1bdb6d8d84e27a97`. The file frozen before provider access and rechecked after the run had SHA-256 `c5fe2e4fe8d642963e3d4c05007ae7f42d3e3298e278db71e9def025fc456202`. Only the twelve approved rubric clarifications, owner approval provenance and status changed. All retrieval labels and filters were preserved. Source checkout started at b6c8db8. The manifest includes a source digest for uncommitted evaluation code.

**Step 12B historical note.** The live run used the official Pinecone SDK against one `melora-ai` index with two namespaces, `fixed-150-30` and `section-100-200`. A–C called search and context preparation directly during the run. The subsequent LangChain Core sequence composes those stages. D used LangGraph and its workflow remains unchanged. No scores, timings or costs were remeasured.

## Comparison design

| ID | Chunking | Retrieval | Pipeline | Final depth |
| --- | --- | --- | --- | ---: |
| A | fixed-150-30 | dense | traditional | 5 |
| B | section-100-200 | dense | traditional | 5 |
| C | section-100-200 | hybrid | traditional | 5 |
| D | section-100-200 | hybrid | agentic | 5 |

A versus B changes chunking. B versus C changes retrieval. C versus D changes the workflow, including the production intensity check and evidence selection. Hybrid combines BM25 and dense retrieval by reciprocal rank fusion (RRF). D runs the LangGraph workflow. Hybrid uses ten candidates per branch, equal weights and RRF constant 60. D allows two retrievals, two grades, one rewrite and one final generation, with four chat calls maximum. Preserve the original question and filters in each pair. The ordinary production path uses openai/gpt-4.1-mini, generation temperature 0.2, 1,000 output tokens and 3,200 evidence tokens. Grades and rewrites use zero temperature. No prompt changes, forced retries or reuse of earlier answers.

Each run pins the source digest, Git revision, artifact hashes, settings and planned order. The run rotated ABCD, BCDA, CDAB and DABC over successive questions. Each experiment occupies each position five times in the full plan. Shared original embeddings are prepared once before timing. Rewritten queries use the ordinary cache. This controls first-use embedding differences. Connection setup, index checks, initial BM25 construction, network variation and model sampling can still affect comparisons.

## Findings and targets

The [final assignment report](FINAL_EVALUATION_REPORT.md) includes the five comparative charts and [architecture recommendation](FINAL_EVALUATION_REPORT.md#architecture-recommendation).

**Recommend B as the MVP baseline for owner review.** B was the only configuration to meet all six targets. It used traditional generation with dense retrieval over section chunks. It released 18/18 answers, tied D on end-to-end relevance and had the lowest answerable P95. Two of its 20 recommendations still missed the listener's intent. No application defaults changed.

| Measure | A | B | C | D |
| --- | --- | --- | --- | --- |
| Evidence Hit@5 ≥85% | Pass | Pass | Pass | Pass |
| Structural response validity 100% | Pass | Pass | Miss | Miss |
| Control abstention 100% | Pass | Pass | Pass | Pass |
| Answerable P95 ≤10 s | Miss | Pass | Pass | Miss |
| Faithfulness ≥95% | Miss | Pass | Pass | Pass |
| Answer relevance ≥85% | Pass | Pass | Miss | Pass |

### Step 10F · Approved semantic results

**AI-assisted blinded semantic assessment with human editorial approval following guided review.** ChatGPT proposed the ratings before configuration identities were restored. On 2026-12-19 the owner approved all 502 unchanged. The review had no independent human or expert annotation, second rater or agreement measurement.

> I approve the proposed AI-assisted blinded semantic ratings for Melora AI's MVP evaluation following the guided editorial review, with the documented limitations.

| Run | Claims | Supported | Unsupported | Contradicted | Suitable / clear | Ambiguous / all | Unsuitable / all |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 104 | 90 (86.54%) | 12 (11.54%) | 2 (1.92%) | 16/20 (80%) | 2/22 (9.09%) | 4/22 (18.18%) |
| B | 100 | 97 (97%) | 3 (3%) | 0 (0%) | 16/18 (88.89%) | 2/20 (10%) | 2/20 (10%) |
| C | 84 | 80 (95.24%) | 2 (2.38%) | 2 (2.38%) | 12/14 (85.71%) | 1/15 (6.67%) | 2/15 (13.33%) |
| D | 76 | 75 (98.68%) | 1 (1.32%) | 0 (0%) | 12/12 (100%) | 0/12 (0%) | 0/12 (0%) |
| Pooled | 364 | 342 (93.96%) | 18 (4.95%) | 4 (1.10%) | 56/64 (87.50%) | 5/69 (7.25%) | 8/69 (11.59%) |

All 364 released claims were assessable. Every submitted citation ID resolved, yet 22 released claims lacked support or conflicted with the evidence. A valid link cannot establish that the passage supports the wording. Suitability has no pass threshold. The rubric excludes five ambiguous suggestions. Across all 69 suggestions, 56 (81.16%) were clearly suitable. D returned 12 recommendations across 11 of 12 eligible Discover requests. B returned 20 across all 12, including 16 suitable suggestions. Selective output can raise a percentage while giving listeners fewer options.

| Run | Completion | Full / partial relevance | Relevance on releases | End-to-end relevance | Validation failures | Partial evidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 18/18 (100%) | 14 / 4 | 32/36 (88.89%) | 32/36 (88.89%) | 0/18 (0%) | 1/18 (5.56%) |
| B | 18/18 (100%) | 16 / 2 | 34/36 (94.44%) | 34/36 (94.44%) | 0/18 (0%) | 0/18 (0%) |
| C | 16/18 (88.89%) | 13 / 3 | 29/32 (90.63%) | 29/36 (80.56%) | 2/18 (11.11%) | 0/18 (0%) |
| D | 17/18 (94.44%) | 17 / 0 | 34/34 (100%) | 34/36 (94.44%) | 1/18 (5.56%) | 0/18 (0%) |
| Pooled | 69/72 (95.83%) | 60 / 9 | 129/138 (93.48%) | 129/144 (89.58%) | 3/72 (4.17%) | 1/72 (1.39%) |

Two points mean fully relevant and one means partially relevant. The three suppressions automatically earned zero on the end-to-end measure and had no semantic ratings. All eight controls were excluded. No judgments are pending. The single partial-evidence release earned full relevance.

### Rank quality and evidence selection

Additional descriptive measures use the frozen mapped chunk IDs. MRR@5 averages the reciprocal of the first relevant rank, with zero for a miss. Precision@5 counts relevant passages in 90 slots (18 × 5). Each run returned 80 passages. Four lists had three results and two had four, so ten slots earn no credit. These labels cover specified evidence fields and can omit other useful context. A larger set of relevant fragments can raise precision. No new labels or song reranking were introduced.

| Run | Reciprocal rank sum / 18 | Precision@5 | Selected chunk recall | Selected song recall | Chunk recall ceiling |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 16.25/18 = 0.9028 | 45/90 (50%) | 80.19% | 98.15% | 92.59% |
| B | 16.25/18 = 0.9028 | 33/90 (36.67%) | 86.57% | 93.52% | 98.15% |
| C | (15 + 5/6)/18 = 0.8796 | 32/90 (35.56%) | 83.33% | 93.52% | 98.15% |
| D | (15 + 5/6)/18 = 0.8796 | 32/90 (35.56%) | 83.33% | 93.52% | 98.15% |

Initial, final and selected macro recalls matched within each configuration. Each is the mean of the 18 per-question fractions in the recall audit below. D retained mapped coverage after dropping 35 passages. All 72 answerable requests took one retrieval round each. The three extra rounds were Q20 controls. D rewrote 0/18 eligible queries. A–C have no rewrite path.

### Pairwise changes

Each column subtracts the first configuration from the second using unrounded measures. Rate differences are **percentage points**, with time and cost in their own units. For example, 80% to 100% is +20 points, a 25% relative increase.

| Measure | A → B | B → C | C → D | A → D |
| --- | ---: | ---: | ---: | ---: |
| Chunk recall | +6.39 | −3.24 | 0 | +3.15 |
| Song recall | −4.63 | 0 | 0 | −4.63 |
| Precision@5 | −13.33 | −1.11 | 0 | −14.44 |
| MRR@5 (0–1 units) | 0 | −0.0231 | 0 | −0.0231 |
| Claim faithfulness | +10.46 | −1.76 | +3.45 | +12.15 |
| Unsupported | −8.54 | −0.62 | −1.07 | −10.22 |
| Contradicted | −1.92 | +2.38 | −2.38 | −1.92 |
| Suitability | +8.89 | −3.17 | +14.29 | +20.00 |
| Ambiguous | +0.91 | −3.33 | −6.67 | −9.09 |
| Unsuitable | −8.18 | +3.33 | −13.33 | −18.18 |
| Relevance on releases | +5.56 | −3.82 | +9.38 | +11.11 |
| End-to-end relevance | +5.56 | −13.89 | +13.89 | +5.56 |
| Completion and validated response rate | 0 | −11.11 | +5.56 | −5.56 |
| Validation failures | 0 | +11.11 | −5.56 | +5.56 |
| Partial evidence | −5.56 | 0 | 0 | −5.56 |
| Automated violations per recommendation | −4.55 | +6.67 | −6.67 | −4.55 |
| Median seconds | −0.101 | +0.308 | +0.860 | +1.067 |
| P95 seconds | −3.117 | +1.913 | +0.953 | −0.251 |
| USD per 20 attempts | −0.00090040 | −0.00075840 | +0.00812920 | +0.00647040 |

Evidence and song hit rates, citation ID validity, claim reference validity and control abstention had zero change throughout. Automated violations affected 1/22, 0/20, 1/15 and 0/12 recommendations respectively.

### Efficiency detail

All timings below are seconds across 18 answerable attempts per run, including suppressed drafts. Each pair is median / nearest-rank P95. Retrieval and generation use the saved stage timers. Agentic grading, validation and setup are outside final generation. Stage percentiles cannot be added to obtain total latency.

| Run | Retrieval | Generation | End to end | Rounds / 20 attempts | Generation + grading calls | All run USD / releases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0.257 / 1.008 | 4.772 / 9.889 | 5.405 / 10.521 | 19/20 | 18 + 0 | 0.01986480/18 = 0.00110360 |
| B | 0.270 / 0.387 | 4.676 / 6.654 | 5.304 / 7.404 | 19/20 | 18 + 0 | 0.01896440/18 = 0.00105358 |
| C | 0.305 / 0.361 | 4.925 / 8.643 | 5.611 / 9.317 | 19/20 | 18 + 0 | 0.01820600/16 = 0.00113788 |
| D | 0.300 / 0.421 | 3.233 / 5.992 | 6.472 / 10.270 | 18/20 | 18 + 18 | 0.02633520/17 = 0.00154913 |

The last column spreads failed attempt costs over successful releases. The existing billing table below also reports the mean cost of successful attempts alone and the mean across 20 attempted queries. Both tables exclude the shared embedding batch.

### Local charts

These five committed SVGs match the charts generated from the saved evaluation. The cost chart uses normalized end-to-end relevance and a magnified axis range.

[Retrieval](assets/evaluation/retrieval.svg) · [Faithfulness and suitability](assets/evaluation/support.svg) · [Relevance and completion](assets/evaluation/answers.svg) · [Latency](assets/evaluation/latency.svg) · [Cost versus relevance](assets/evaluation/cost.svg)

### What changed between configurations

- **A → B, chunking.** Macro chunk recall rose from 80.2% to 86.6%, while song recall fell from 98.1% to 93.5%. Section labels typically map to fewer chunks. The maximum attainable macro chunk recall also rose from 92.6% to 98.1%. Q07 and Q13 allow 5/10 fixed or 5/6 section chunks. Q08 and Q12 allow 5/6 fixed or 4/4 section chunks. On Q12, A found five relevant passages and B four, yet B received higher recall. The denominator changes with segmentation. Claim support rose from 90/104 to 97/100 and B had no contradictions. More complete passages may help preserve qualifications, though the experiment did not score coherence separately.
- **B → C, hybrid.** Macro song recall stayed at 93.5%. Q07 improved from one to two of three recordings and Q08 from one to two of two. Q13 fell from three to two of three and Q16 from two to one of two. C retrieved useful evidence for Q07 and Q08 but released neither answer. Hybrid lost chunk coverage on Q12 and Q14. The two suppressions and three partial ratings lowered end-to-end relevance by 13.89 points. A retrieval hit alone was a weak discriminator in this small catalog.
- **C → D, agentic.** Initial ranked chunk IDs and order matched on all 18 answerable pairs. D released 17 answers versus 16 for C. On Q13, C included explicitly excluded Inkem Inkem Inkem Kaavaale. D rejected that recording and Enchanted during grading and released Maate Vinadhuga. Q15-A included moderate Delicate under a strict subtle filter. B and D had no automated violations. Q16-B included Someone Like You. The approved rating was ambiguous because the risk of signaling attachment was unclear. No automatic credit is assigned for that conditional alternative.
- **Latency.** Q18 caused both P95 misses, at 10.521 seconds for A and 10.270 for D. The two fast controls lower the all-request P95. The prespecified target uses only answerable requests.
- **A → D, full architecture.** D supported 75/76 claims versus 90/104 for A. It offered fewer recommendations, avoided A's intensity violation and gained two relevance points despite one suppression. Median latency rose 1.067 seconds and P95 fell 0.251 seconds. Both missed the latency target. D cost $0.00647040 more across 20 attempts. Chunking, ranking, grading and generation context all changed together.

### Case audit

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

### MVP decision

Propose `section-100-200`, dense retrieval at five and Traditional RAG for ordinary requests. B tied D on relevance with one more released answer and 18 fewer chat calls. Prefer optional LangGraph grading when the risk of a poorly matched emotional suggestion outweighs the extra wait and cost. D improved selection on Q13, yet suppressed Q08. Automatic routing is future work. The existing pipeline choices and defaults remain unchanged.

### Limits on interpretation

External language attribution is still missing for SONG-009–011 and SONG-013–014. Matching a stored filter cannot establish source accuracy. AI-assisted judgments received guided human editorial approval. Independent inter-rater agreement was not measured.

One run covered 15 recordings and 20 questions, seven previously explored. Claims within answers share evidence and the same questions recur across configurations. The 502 fields therefore do not represent independent trials. Blinding reduces expectation bias but style can reveal a workflow. Editorial assessments cannot predict individual listener reactions. These differences do not establish statistical superiority, generalization to a larger catalog or production readiness.

### Validation and controls

Of 72 answerable attempts, 68 returned answered and Q13-A returned partial evidence with validated citations. Three responses were suppressed. Replaying the unchanged local validator on stored drafts identified a missing required core claim for Q07-C, Q08-C and Q08-D. Discover requires a fit claim first for each recommendation. The underlying IDs were valid, so counting only ID membership would hide the failures. There were zero provider failures and no incorrect answerable abstentions. No failure was retried.

All 436 submitted references resolved. All 389 submitted claims had nonempty, structurally valid references, including 25 claims in suppressed drafts. The response-level denominator includes these three rejected drafts. Only the 364 released claims entered the approved faithfulness assessment. Automated violations below are separate counts for song/language metadata, intensity mismatch and explicit exclusions. The denominators for returned Discover recommendations are 22, 20, 15 and 12. An unflagged recommendation has no automatic semantic rating.

Q19 stopped as out of corpus in all four configurations without provider calls. Q20 retained SONG-009 and English together. A–C each made one empty filtered search and D rejected the incompatible metadata locally. There were no unnecessary calls, relaxed filters or answers to controls. The controls cover only two situations.

### Agentic routing

All 18 answerable D requests took the direct generation route. Each executed one search, one grade and one generation. Seventeen passed final validation. The two controls stopped before retrieval. Initial, final and selected evidence hits were each 18/18. D retained 45 of 80 retrieved passages and omitted 35. Three were filtered on metadata before grading. The model judged 77 passages, with 45 suitable, 18 irrelevant, 13 unsuitable and one insufficient. No rewrite calls, successful retries, exhausted retries or new rewrite embeddings occurred. A retry success rate is undefined. Only prior mock tests exercised that route.

Grading nodes took 45.432 seconds in total, averaging 2.524 seconds per answerable request. D added 1.468 seconds on average versus C across 18 answerable pairs, or 1.260 seconds over all 20 pairs. It cost an additional $0.00812920 in total ($0.00040646 per scheduled pair). The grades cost $0.01165600, partly offset by lower generation expenditure. The observed differences combine grading, filtering, evidence selection and generation variability.

### Exposure and categories

Each cell below shows released answers / eligible requests and macro chunk recall. Controls are reported separately. All three suppressions occurred on previously explored discovery questions. Comparisons within strata are descriptive. Development examples have different relevance-set sizes and prior exposure. The new and explored sets are not matched for difficulty.

| Stratum | A | B | C | D |
| --- | --- | --- | --- | --- |
| Explored | 5/5 · 52.0% | 5/5 · 66.7% | 3/5 · 70.0% | 4/5 · 70.0% |
| New | 13/13 · 91.0% | 13/13 · 94.2% | 13/13 · 88.5% | 13/13 · 88.5% |
| Interpretation | 6/6 · 100% | 6/6 · 100% | 6/6 · 100% | 6/6 · 100% |
| Discovery | 6/6 · 68.6% | 6/6 · 76.4% | 4/6 · 75.0% | 5/6 · 75.0% |
| Constraint | 4/4 · 66.3% | 4/4 · 75.0% | 4/4 · 62.5% | 4/4 · 62.5% |
| Language | 2/2 · 83.3% | 2/2 · 100% | 2/2 · 100% | 2/2 · 100% |

### Actual operations and spending

Live model checks confirmed the configured price guards. The existing melora-ai serverless index was ready. The shared batch embedded 13 missing originals (220 tokens, $0.00000440) with openai/text-embedding-3-small. Five original vectors already existed. All 75 retrieval lookups then hit cache. The 75 read-only searches used 75 read units. Account-specific Pinecone dollar charges are unavailable.

All 90 chat responses used openai/gpt-4.1-mini. Eighteen grades used 21,368 input and 2,375 output tokens. Seventy-two generations used 98,098 input and 21,161 output tokens and cost $0.07171440. The combined 119,466 chat input tokens include 6,912 provider-cached prompt tokens, distinct from the local embedding cache. The 23,536 output tokens and inputs together cost $0.08337040 as reported. Including preparation brings additional OpenRouter spend to **$0.08337480** against $0.75. Cumulative recorded OpenRouter spend is **$0.09822978**. All billable calls reported costs. The cost table excludes the shared batch. Mean per request includes controls and suppressed answers. Mean per answered request uses only costs for released answers.

## Recorded live measurements

| Run | Answers | Evidence Hit@5 | Song Hit@5 | Chunk recall | Song recall | Selected hit | Controls |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 18/18 | 18/18 (100.0%) | 18/18 (100.0%) | 80.2% | 98.1% | 18/18 (100.0%) | 2/2 (100.0%) |
| B | 18/18 | 18/18 (100.0%) | 18/18 (100.0%) | 86.6% | 93.5% | 18/18 (100.0%) | 2/2 (100.0%) |
| C | 16/18 | 18/18 (100.0%) | 18/18 (100.0%) | 83.3% | 93.5% | 18/18 (100.0%) | 2/2 (100.0%) |
| D | 17/18 | 18/18 (100.0%) | 18/18 (100.0%) | 83.3% | 93.5% | 18/18 (100.0%) | 2/2 (100.0%) |

### Structural validity and automated constraints

| Run | Valid IDs | Claims with valid references | Validated responses | Suppressed | Incorrect abstentions | Metadata / intensity / exclusions | Recommendations |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 135/135 (100.0%) | 104/104 (100.0%) | 18/18 (100.0%) | 0 | 0 | 0 / 1 / 0 | 22 |
| B | 107/107 (100.0%) | 100/100 (100.0%) | 18/18 (100.0%) | 0 | 0 | 0 / 0 / 0 | 20 |
| C | 108/108 (100.0%) | 102/102 (100.0%) | 16/18 (88.9%) | 2 | 0 | 0 / 0 / 1 | 15 |
| D | 86/86 (100.0%) | 83/83 (100.0%) | 17/18 (94.4%) | 1 | 0 | 0 / 0 / 0 | 12 |

### Latency in seconds

| Run | Population | n | Mean | Median | P95 | Maximum |
| --- | --- | --- | --- | --- | --- | --- |
| A | Answerable | 18 | 5.411 | 5.405 | 10.521 | 10.521 |
| A | Controls | 2 | 1.031 | 1.031 | 2.062 | 2.062 |
| A | All | 20 | 4.973 | 5.313 | 7.309 | 10.521 |
| B | Answerable | 18 | 4.925 | 5.304 | 7.404 | 7.404 |
| B | Controls | 2 | 0.936 | 0.936 | 1.872 | 1.872 |
| B | All | 20 | 4.526 | 4.736 | 6.676 | 7.404 |
| C | Answerable | 18 | 5.462 | 5.611 | 9.317 | 9.317 |
| C | Controls | 2 | 0.621 | 0.621 | 1.241 | 1.241 |
| C | All | 20 | 4.978 | 5.535 | 7.756 | 9.317 |
| D | Answerable | 18 | 6.930 | 6.472 | 10.270 | 10.270 |
| D | Controls | 2 | 0.006 | 0.006 | 0.007 | 0.007 |
| D | All | 20 | 6.238 | 6.317 | 9.223 | 10.270 |

### Tokens, billing and cache

| Run | Chat in / out | Embedding input | Reported USD | USD per request | USD per answered request | Searches / RU | Cache hit / miss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 26402 / 5815 | 0 | 0.01986480 | 0.00099324 | 0.00110360 | 19 / 19 | 19 / 0 |
| B | 26135 / 5319 | 0 | 0.01896440 | 0.00094822 | 0.00105358 | 19 / 19 | 19 / 0 |
| C | 26131 / 5518 | 0 | 0.01820600 | 0.00091030 | 0.00099548 | 19 / 19 | 19 / 0 |
| D | 40798 / 6884 | 0 | 0.02633520 | 0.00131676 | 0.00142576 | 18 / 18 | 18 / 0 |

### Evidence hits by stratum

| Stratum | A | B | C | D |
| --- | --- | --- | --- | --- |
| explored | 5/5 (100.0%) | 5/5 (100.0%) | 5/5 (100.0%) | 5/5 (100.0%) |
| new | 13/13 (100.0%) | 13/13 (100.0%) | 13/13 (100.0%) | 13/13 (100.0%) |
| interpretation | 6/6 (100.0%) | 6/6 (100.0%) | 6/6 (100.0%) | 6/6 (100.0%) |
| discovery | 6/6 (100.0%) | 6/6 (100.0%) | 6/6 (100.0%) | 6/6 (100.0%) |
| constraint | 4/4 (100.0%) | 4/4 (100.0%) | 4/4 (100.0%) | 4/4 (100.0%) |
| language | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |

### Per-question recall audit
Each cell gives retrieved / eligible chunks followed by distinct positive recordings found / labeled recordings. The last ranking is used. These are counts before evidence selection.

| Question | A | B | C | D |
| --- | --- | --- | --- | --- |
| Q01 | 2/2 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 |
| Q02 | 2/2 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 |
| Q03 | 1/1 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 |
| Q04 | 2/2 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 |
| Q05 | 1/1 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 |
| Q06 | 2/2 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 |
| Q07 | 2/10 · 2/3 | 2/6 · 1/3 | 3/6 · 2/3 | 3/6 · 2/3 |
| Q08 | 2/6 · 2/2 | 2/4 · 1/2 | 2/4 · 2/2 | 2/4 · 2/2 |
| Q09 | 2/2 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 | 1/1 · 1/1 |
| Q10 | 3/3 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 |
| Q11 | 3/4 · 2/2 | 3/4 · 2/2 | 3/4 · 2/2 | 3/4 · 2/2 |
| Q12 | 5/6 · 2/2 | 4/4 · 2/2 | 3/4 · 2/2 | 3/4 · 2/2 |
| Q13 | 4/10 · 3/3 | 3/6 · 3/3 | 3/6 · 2/3 | 3/6 · 2/3 |
| Q14 | 4/4 · 2/2 | 2/2 · 2/2 | 1/2 · 2/2 | 1/2 · 2/2 |
| Q15 | 2/4 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 |
| Q16 | 3/4 · 2/2 | 1/2 · 2/2 | 1/2 · 1/2 | 1/2 · 1/2 |
| Q17 | 2/3 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 |
| Q18 | 3/3 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 | 2/2 · 1/1 |

## Masked review and stored outputs

The original masked worksheet (`masked/review.html` in the private run directory) stays outside the repository. The following description documents its format. The 80 cases are shuffled. Experiment names and strategy-specific IDs are removed from this view. P1, P2 and subsequent IDs identify supplied passages within each response. Style, passage boundaries or a status message may still suggest a pipeline. The 502 empty ratings comprise 364 claims, 69 answer relevance entries and 69 recommendation assessments. The other 11 cases show their status and summary. The blank worksheet remains unchanged.

Before opening the original key, the offline check matched all 80 IDs, questions, evidence, rubrics, responses and choices. Only scores and notes differed. Every score was allowed and all eight totals matched. The approved flat ratings were frozen byte-for-byte from the proposal. The key then mapped 80 unique cases to the complete 20 × 4 schedule. Reconstructing the masked view from saved records reproduced all cases, including the 11 with no rating items. The manifest pins ABCD, order and source. Each recorded request matched its configuration, original filters and depths. All automated per-pair measures remained identical after import.

All paths below are relative to `.cache/evaluation/live/mvp10/` and ignored by Git.

| Path | Content |
| --- | --- |
| `run_manifest.json`, `mapping.json`, `preparation.json` | Frozen plan, field mapping and shared usage |
| `raw/Q01-A.json` through `raw/Q20-D.json` | All pipeline records, provider chat outputs, ranks, traces and costs |
| `masked/review.html`, `masked/questions.json` | Local worksheet and masked source |
| `review-key.json`, `worksheet.json` | Separate identity mapping and original scoring template |
| `metrics.json`, `comparison.csv` | Aggregate metrics and chart-ready category and exposure groups |
| `scores.json`, `pair-audit.csv`, `tables.md`, `summary.md` | Per-pair measures, sanitized audit and comparison summaries |
| `masked/step10d/` | Original proposal, downloaded assessment and validation |
| `step10f/approval.json`, `step10f/approved-ratings.json` | Read-only approval, input fingerprints and frozen masked scores |
| `step10f/audit.json`, `step10f/owner-ratings.json` | Key and export fingerprints, configuration definitions and approved unmasked import |
| `step10f/scores.json`, `step10f/metrics.json`, `step10f/comparison.csv`, `step10f/summary.md` | Separate final per-pair scores, aggregates, breakdowns and operational summary |
| `step10f/report/` | Five SVG charts and measures.csv with supplementary rates and timing percentiles |

Approved ratings SHA-256 is `804287da0b8bcf56c298b93d29014b9c7b5338e16b5299401644a68b1ec9a8a1`. Approval record SHA-256 is `beda2353b2127327f91f8e47fb27a0643d0ae2b5239e2cc9ad53b847084abe88`. Step 10F incurred $0.00 in new spend and made no provider requests. The full offline suite passed 259 tests.

## Retrieval and selection

The approved positive set is the primary songs plus acceptable alternatives. Exact labels and exclusions precede formal execution. The [mapping method](EVALUATION_DATASET_REVIEW.md#provenance-and-mapping) uses the same field values on both chunk sets. The evidence target is deliberately stricter than a recording match. A factual-only chunk can earn a song hit and still miss the interpretive question.

- Evidence Hit@5 is the number of answerable requests with any mapped ID in the first five divided by completed answerable requests. Target ≥85%, requiring at least 16 of 18 in a full run. Report song Hit@5 using distinct positive recording IDs separately.
- Per-question recall is the intersection size divided by the number of reference items. Average across questions with equal weight, once for distinct chunks and once for distinct songs. A request with no retrieval contributes zero. Controls never enter retrieval denominators. The ceiling is min(1, 5/reference size). Q07 and Q13 each allow at most 50% chunk recall on fixed and 83.33% on section. Q08 and Q12 also exceed five fixed chunks. References are bounded editorial judgments, not an exhaustive universe of good songs.
- Report the first ranking, last ranking and final included evidence independently. D replaces an earlier ranking on retry. A grade may select fewer than five passages. Selected coverage uses included IDs even when the final output fails. Raw scores from different rankers are never pooled.

## Semantic review protocol

Each run produces a JSON worksheet with the question, filters, expected reading, rubric, actual evidence supplied to generation, answer, individual claims and Discover recommendations. Make a separate copy for scoring. Enter one of the displayed string choices in each score field. Record uncertainty and supporting text in notes. Keep the run, item keys and response fingerprint intact. No paid judge is included. The graph's retrieval grader cannot supply human scores.

1. **Faithfulness, target ≥95%.** Read the claim against the cited passage within the supplied evidence, respecting its factual or editorial status. Mark `supported` for a justified statement or defensible paraphrase, `unsupported` for a material addition without support, `contradicted` for conflicting evidence, or `unverifiable` when the supplied material cannot resolve the question. Treat unsupported assertions about private artist intent as unsupported. Distinguish a plausible alternative or situational inference from a verified fact. Record counts. Divide supported by supported + unsupported + contradicted across returned claims. Exclude abstentions and separately report unverifiable and pending counts. Empty denominators are unavailable.
2. **Answer relevance, target ≥85%.** Score 2 for meeting the question-specific rubric with appropriate depth, identity, language, communication intent, uncertainty and no material unsupported additions. Score 1 for a useful partial reading missing an essential nuance. Score 0 for an irrelevant or incorrect answer, serious constraint breach or failure to address the request. Answerable requests without an answer, including operational failures, receive zero automatically. Divide the sum by twice the number of completed answerable requests. Do not grade controls here.
3. **Emotional suitability.** Judge each recommendation on an answerable Discover item as suitable, unsuitable or ambiguous. Check intensity, context, recipient, language and exclusions. Explicit negative labels and hard filter violations force unsuitable. An unlisted song can count as suitable with support. Record a rationale. Divide suitable by suitable + unsuitable. List ambiguous and unreviewed cases separately. No recommendation is not a success. Report answer coverage alongside suitability.
4. **Completeness.** Missing ratings keep the corresponding aggregate unavailable. Automatic exclusion and filter flags remain separate from the approved semantic judgments.

## Structural checks, routing and failures

- The production validator still decides whether an answer is released. Count valid and invalid submitted evidence IDs by same-song membership in included non-factual chunks. Count claims with a nonempty set of entirely valid references separately. Missing lists fail at claim level. Citation-valid response rate is validated releases divided by releases plus validator suppressions. Target 100%. Also disclose malformed generation, earlier validation failures and empty denominators. A malformed draft may provide no countable references. Structural validity alone cannot demonstrate semantic support.
- Correct abstention requires the specified status and no answer. Q19 must be out of corpus. Q20 must have insufficient evidence. Target 2/2 per configuration. A service failure never counts as correct. Record the actual reason, incorrect answers, incorrect abstentions on answerable items, unexpected calls and metadata violations per question. Q20 requires one filtered lookup in A–C. D can stop locally. No graded or generated control answer is budgeted.
- For D, report direct generation routes, rewrite calls, second searches, recoveries ending in an answer, exhausted abstentions, per-round selections and omissions, grade counts and failed routes. A rewrite call may terminate without a second search. Compare matched D minus C elapsed seconds and reported costs. These small samples cannot establish causality.
- Semantic review covered all released claims. Preserve poor outcomes. Any justified repeat requires documented authorization for a separate experiment.

## Latency and cost

Time the full pipeline call including validation, connection setup, embedding lookup, retrieval, applicable grading and rewriting, generation and citation checks. Keep shared preparation and report writing separate. Retain the provider and node timers available in raw records. Report mean, median, maximum and nearest-rank P95 (sorted observation at one-based ceil(0.95 × n)) separately for answerable requests, controls and all requests. At 18 answerable requests P95 is the maximum. Target ≤10 seconds for answerable requests. This small, mostly warm-cache protocol cannot predict production tail latency.

Aggregate provider-reported chat and embedding usage separately. Report cost per completed request, mean cost among answered requests, known subtotals, missing bills, total by experiment, shared preparation and cumulative project cost. No paid calls means zero spend. An attempted call without provider billing makes its cost unavailable. Pinecone read units are separate from dollars. The baseline recorded project OpenRouter spend was $0.01485498.

## Approved preflight limits

| Operation | Upper bound |
| --- | ---: |
| Question–experiment pairs | 80 |
| Shared originals | 18 distinct, 5 cached, 13 missing |
| Shared embedding batch | 1 request, 13 inputs, 220 local tokens |
| Rewrite embeddings | 18 requests, up to 9,216 tokens |
| Pinecone searches | 93 |
| Grades / rewrites / generations | 36 / 18 / 72 |
| Chat requests / judge requests | 126 / 0 |
| Chat input / output tokens | 1,134,000 estimated allowance / 110,160 cap |
| Estimated maximum chat cost | $0.62985600 |
| Shared / rewrite embedding estimates | $0.00000440 / $0.00018432 |
| **Estimated application maximum** | **$0.63004472** |
| **Approved additional ceiling** | **$0.75** |

A–C each search 19 times. D can search 36 times. Q19 uses no search. Q20 shares Q07's text and cache entry. Grades and generations each allow 1,000 output tokens and rewrites allow 120. Each chat dispatch checks a conservative local 9,000-token input allowance including schema overhead. The configured price guards are $0.40 and $1.60 per million input and output tokens, and $0.02 per million embedding tokens. Both provider catalogs were checked before the batch, and live price guards stayed enabled. Reservations use maximum allowances even when reported use is lower. Provider tokenization can differ from local counts. Stop on a price or limit breach.

At the historical one read unit per comparable search, plan for approximately 93 Pinecone read units if every search runs. This is not a guaranteed rate or an account-specific bill. Allow roughly 6–15 minutes for serial execution using prior single-request timings as a planning guide. Retries, connection conditions and service availability affect duration. Human assessment takes additional time. No judge is proposed or budgeted.

## Engineering verification

All 257 preflight tests passed in 1.92 seconds. The final suite passed 259 tests in 2.04 seconds, including two additional tests using synthetic data for masking and rating restoration. Git whitespace checks passed. The frozen fingerprint and 80 unique raw records were verified again after execution. All 502 worksheet entries remained blank. The credential file, raw data and masking key are ignored by Git.

## Earlier offline verification

At baseline b6c8db8, 228 tests passed in 1.73 seconds. The expanded suite passed 257 tests in 1.98 seconds. The mock run named verification exercised all 80 pairs, generated 192 worksheet entries and retained 80 raw records on resume. Separate tests exercised interrupted runs, incomplete billing, failed providers, invalid labels, human rating import and operation limits. These are engineering checks only. Additional external spend was $0.00.

## Reproduce without external calls

```sh
# Run from the repository root (the folder containing app.py).
source .venv/bin/activate
python -m pytest -q
python scripts/evaluate.py
python scripts/evaluate.py --mode fixture --run rehearsal-10
python scripts/evaluate.py --mode fixture --run rehearsal-10 --resume
python scripts/evaluate.py --mode fixture --run sample-10 --experiments AD --questions Q01 Q07 Q19 Q20
```

The default validates the full dataset, computes the mapping and displays a cache and cost plan. Fixtures use the real application with simulated provider responses and are excluded from formal results. Use a distinct name for another rehearsal. Resume uses the identical selection and skips recorded pairs, including failures. A leftover start marker without a record stops replay because payment status is uncertain.

All exports live under `.cache/evaluation/<mode>/<run>/`. The manifest records configuration and execution order. The mapping, preparation ledger and raw per-pair JSON preserve rankings, returned model content, trace, validation results and usage. The worksheet is a template. Save edits in a separate file and import them with the same run options plus `--summarize --reviews PATH`. Summarization never dispatches providers. Review keys bind to the exact stored response. Use scores.json for per-question diagnostics, metrics.json for aggregates and comparison.csv for charts. The aggregate CSV omits prompts, passage text and generated answers. Review any exports before sharing.

For mvp10, preserve the original exports. The normal summarizer writes into its run directory. Verify the saved results and regenerate only the presentation files with the local artifacts present. Expect 80 cases, 502 ratings, matching hashes and five SVG charts.

```sh
# Run from the repository root (the folder containing app.py).
.venv/bin/python scripts/report_evaluation.py
open .cache/evaluation/live/mvp10/step10f/report
```

The original paid command used `--mode live --run mvp10 --approved-sha256` with the fingerprint above and `--budget 0.75`. Do not replay it. All planned pairs are complete. No additional calls have been authorized.

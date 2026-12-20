# Step 9 · Bounded agentic RAG

## What changes for a listener

Traditional RAG still searches once and remains the default. Agentic RAG checks whether the passages support the original request before writing an answer. For example, a passage about intense attraction can be a poor choice for someone trying to convey subtle interest. An agentic search can reject it and try one more search. The model may still misjudge suitability. The live observations below are exploratory.

## Graph and state

The installed LangGraph 1.3.4 StateGraph compiles for each request. The controller runs one node at a time. The conditional edges below match the compiled graph.

```mermaid
flowchart TD
    START --> V[validate_request]
    V -->|valid and live| R[retrieve]
    V -->|invalid or incompatible| A[abstain]
    V -->|offline dry run| END
    R --> G[grade_evidence]
    G -->|sufficient| W[generate_answer]
    G -->|insufficient and expansion available| Q[rewrite_query]
    G -->|exhausted or no safe terms| A
    Q -->|validated expansion| R
    Q -->|no useful change| A
    W --> C[validate_citations]
    C -->|validated| END
    C -->|abstention or count shortfall| A
    V & R & G & Q & W & C -->|failure| E[handle_error]
    A --> END
    E --> END
```

The typed State holds the frozen resolved request, current and expanded search strings, requested recommendation count, execution counters, grade, sufficiency, selected passages, validated chunk map, draft, route and AgentReport. The report contains ranked results, omissions, accepted IDs, validated readings, status, safe summary, trace and metrics. The draft stays internal. The original request preserves the recording, language, intensity, mode, retrieval settings and question. Only the search string changes.

Clients and credentials live outside state. There is no conversation store or checkpointer. External LangSmith tracing is disabled during execution. Research studio shows completed events from the last result, including queries. CLI JSON includes the trace. Treat exports as private. Ordinary UI reruns and changing settings do not submit a request.

## Evidence rules

- The existing request validator and catalog resolve IDs and aliases. An unknown song or impossible combination of recording, language and intensity stops before retrieval. Agentic defaults are section-100-200, hybrid, ten candidates per branch, RRF constant 60 and five final chunks. Explicit dense, sparse, fixed and depth options remain available. Sparse search skips embeddings and Pinecone.
- The original retrieval filters stay in force. Python checks the local approved record, identity, language and intensity before grading and again at selection. A selected intensity is an exact catalog filter. It does not expand the top five to replace excluded hits. Free-text nuances still require judgment.
- The grade-v1 structured model sees the original question, constraints and eligible passages as untrusted data. It labels every supplied ID exactly once as suitable, unsuitable, irrelevant or insufficient, with a short enumerated reason. Missing, duplicate, invented or contradictory labels fail validation. Empty candidates skip the model grader.
- Sufficiency requires an affirmative grade, at least one suitable non-factual passage per required recording and a complete fit within the existing 3,200-token context budget. Decode also requires the selected identity. The grader assesses requested aspects such as symbolism or alternative readings. Discover needs one strong song by default. A count parser recognizes common English requests using digits or number words. Explicit requests for one to three require that many distinct supported recordings and that many validated answers. A shortfall produces an explanation. Larger recognized requests are declined. Indirect or multilingual count wording may escape the parser.
- On insufficient evidence, rewrite-v1 can select up to four new related terms from a vocabulary derived from the original wording. Python appends the validated terms to the unchanged question. Arbitrary titles, free-form claims and new filters cannot be inserted. An empty selection or no safe vocabulary stops the loop. Duplicate, unknown or malformed terms fail closed. This conservative English vocabulary limits coverage for other scripts, transliteration and unfamiliar wording. It cannot guarantee a useful expansion.
- Round two replaces round one. Prior IDs and grading decisions remain in the trace. Only the new eligible set is graded for the second decision. The final generator receives the original request and approved passages in retrieval order. The existing decode-v1 and discover-v1 prompts, Draft schema, citation checks and Python factual reference resolution are unchanged. Only validated answers reach the cards. Invalid generation or citations release no answer. Provider errors end the run without fallback.

## Limits and accounting

| Per request | Limit |
| --- | ---: |
| Retrieval rounds / embedding requests | 2 / 2 |
| Grades / rewrites / final generations | 2 / 1 / 1 |
| Total chat model calls | 4 |
| LangGraph recursion limit | 12 |
| Estimated chat input per call including schema allowance | 9,000 |
| Default grade / rewrite / generation output tokens | 1,000 / 120 / 1,000 |
| Uncached embedding input per request to the embedding API | 512 tokens |

Explicit counters guard dispatch. SDK retries and provider fallback are disabled. Cached queries are free of new embedding requests. The agentic Models configuration defaults all three roles to openai/gpt-4.1-mini and checks model availability, structured output support and pricing before live use. Generation uses the existing temperature 0.2. Grading and rewriting use zero. The embedding model remains openai/text-embedding-3-small at 1,536 dimensions.

Each event reports its route and elapsed time. Model events include requested and available returned IDs, token counts and provider cost. Cached embedding lookups have no new model usage. Chat totals exclude embedding tokens. Reported costs include new embeddings and chat calls. Missing billing data stays unavailable. Estimates are separate. Retrieval timing sums searches while graph elapsed time includes validation and setup.

## Observed offline runs

The clean baseline was main at `6e1881b` with 185 passing tests. The expanded suite passed 228 tests, including 43 new cases. Streamlit AppTest exercised the selector, draft and result retention, trace visibility and ordinary reruns. No new dependencies were installed.

The table records individual local executions of the compiled graph. Retrieval and model responses were fixtures. Times are measured graph wall times with local artifacts already loaded. They do not predict service latency. Model token and cost fields in the fixtures are synthetic. Actual additional API expenditure was $0.00. The offline runs made no Pinecone or OpenRouter requests.

| Scenario | Completed stages after request validation | Result | Mock chat calls | ms |
| --- | --- | --- | ---: | ---: |
| Direct | retrieve → grade → generate → citations | answered | 2 | 4.45 |
| Adaptive | retrieve → grade → rewrite → retrieve → grade → generate → citations | answered | 4 | 4.30 |
| Facts only twice | retrieve → grade → rewrite → retrieve → grade → abstain | insufficient evidence | 3 | 3.48 |
| Restrained attraction | retrieve → grade → generate → citations | answered | 2 | 3.11 |
| Bad citation | retrieve → grade → generate → citations → error | validation failed | 2 | 3.23 |
| Grader failure | retrieve → grade → error | service error | 1 | 2.65 |

The adaptive fixture replaced SONG-009 section 000 with section 001 after adding “themes” to the search. Only 001 reached generation. The restraint fixture rejected SONG-005 section 003 and retained SONG-001 section 003. This demonstrates routing with simulated judgments. It does not establish live grader accuracy. The unknown-ID CLI control took the validation → abstain route with zero calls. The six local traces are in ignored `.cache/step9-offline.jsonl`. A separate provider-boundary test ran real hybrid search logic with mock SDKs, including two simulated cache misses and four chat calls.

## Approved live verification scope

Use agentic hybrid retrieval, section-100-200, default depths and the exact text below. All four distinct starting embeddings were present on offline inspection. No rewrite will be forced.

| Mode | Original query | Filter |
| --- | --- | --- |
| Decode | Explain the emotional meaning of Tere Bina from Guru. | song_id=SONG-009 |
| Discover | Find songs about unspoken affection and tentative romantic interest. | None |
| Discover | Find songs expressing attraction without sounding intensely romantic. | None |
| Discover | Find Telugu songs about peaceful independence and self-discovery. | language=Telugu |
| Decode control | Explain the emotional meaning of Tere Bina from Guru. | song_id=SONG-999 |

The control must stop before provider access. Across the other four cases, allow up to eight read-only searches on melora-ai, eight grading calls, four rewrites and four final generations. Stop on a missing original embedding. Only a validated rewrite may require a new embedding, at most four in total. Stop on an unexpected failure or a budget or price check failure. Read-only model pricing and index configuration checks precede live use. No writes to Pinecone.

The conservative budget uses the project's existing price guards. Sixteen chat requests at 9,000 estimated input tokens each allow 144,000 input tokens. Eight grades, four rewrites and four generations allow 12,480 output tokens. Four new embeddings allow 2,048 tokens. At $0.40 / $1.60 per million chat input / output tokens and $0.02 per million embedding tokens, the maximum estimate is $0.07760896. Token estimates include a local allowance and may differ from provider accounting. The approved additional OpenRouter ceiling was $0.10. Pinecone reported one read unit per comparable Step 8 search, so eight searches might consume about eight units. Measured usage appears below.

## Live verification · 19 December 2026

The authorized run used the compiled graph and the original question strings in the approved scope above. The runner forwarded actual SDK calls without changing prompts, responses or rankings. It reserved conservative maximum costs before each request, checked the shared operation limits and rejected any embedding input other than a validated new expansion. The raw results are in ignored `.cache/step9-live.jsonl`. This is a separate experiment from the mocked routes above.

**Four answers passed structural citation checks.** Each valid request followed validate_request → retrieve → grade_evidence → generate_answer → validate_citations → END. Each grade returned sufficient with reason `supported`. All four used one cached original embedding and one section-based hybrid search each. There were no cache misses, embeddings created, rewrites or second searches. The live run did not exercise the retry branch. The unknown recording followed validate_request → abstain → END in local validation mode. Its absence from the catalog was detected before the dry-run boundary, with no provider access.

### Performance and usage

All times are seconds. Search measures hybrid retrieval including cached lookup. The retrieve node includes that search plus setup, model checks and index connection. Grade and generate columns measure complete nodes. Total includes graph overhead. The last column is measured Pinecone read units.

| Case | Validate | Retrieve node | Search | Pinecone call | Grade | Generate | Citations | Abstain | Total | RU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.00872 | 1.61861 | 0.80804 | 0.80353 | 2.36098 | 4.04517 | 0.00047 | — | 8.04043 | 1 |
| 2 | 0.01844 | 0.68499 | 0.32506 | 0.32213 | 2.23932 | 3.86366 | 0.00026 | — | 6.81749 | 1 |
| 3 | 0.01785 | 0.66018 | 0.32894 | 0.32653 | 2.33081 | 4.31834 | 0.00026 | — | 7.33851 | 1 |
| 4 | 0.01826 | 0.71732 | 0.34028 | 0.33720 | 2.42467 | 2.45542 | 0.00015 | — | 5.62703 | 1 |
| 5 | 0.00069 | — | — | — | — | — | — | 0.00001 | 0.00704 | 0 |

Every chat request asked for `openai/gpt-4.1-mini` and returned that model. Existing vectors used `openai/text-embedding-3-small`. No embedding model was called. The control had no calls, tokens or billing events. The amounts below come from provider usage, not from estimates.

| Case | Grade tokens in / out | Grade USD | Generation tokens in / out | Generation USD | Total USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 938 / 97 | 0.00053040 | 960 / 349 | 0.00094240 | 0.00147280 |
| 2 | 1292 / 151 | 0.00075840 | 1139 / 353 | 0.00102040 | 0.00177880 |
| 3 | 1383 / 151 | 0.00079480 | 1226 / 316 | 0.00099600 | 0.00179080 |
| 4 | 1240 / 152 | 0.00073920 | 990 / 156 | 0.00064560 | 0.00138480 |

The four grades and four generations used 9,168 input and 1,725 output tokens. OpenRouter reported $0.00642720 against the $0.10 ceiling. The [prior recorded total](RAG_REVIEW.md) of $0.00842778 plus Step 8 at $0.00 brings cumulative recorded OpenRouter spend to **$0.01485498**. Pinecone reported four read units. The account-level Pinecone dollar cost is unavailable.

### Observations against Steps 7 and 8

The four retrieved lists matched the saved Step 8 section hybrid lists in both IDs and order. Grading selected 10 of 18 passages. Citation validation verified admissible references for 22 claims. It cannot prove that each interpretation follows from its passage or describes the artist’s intent.

- **Tere Bina** retained the selected recording throughout. All seven claims cited only its two interpretive passages. The factual passage was dropped. Step 7 also answered about Tere Bina. The live wording “seems intended” should be read cautiously as an editorial inference.
- **Unspoken affection** returned Delicate first and Iktara second. Step 7 section dense returned Iktara alone. Step 8 hybrid recovered Delicate at rank two. The grader excluded the higher-ranked Inkem Inkem Inkem Kaavaale for intensity.
- **Restrained attraction** excluded both Inkem Inkem Inkem Kaavaale and Enchanted for intensity, including the Step 8 top-ranked result. Maate Vinadhuga and Delicate remained. Step 7 already avoided intense candidates and also recommended Iktara. These cases cannot isolate the effect of grading from the change in retrieval.
- **Peaceful independence** retained only Life of Ram, consistent with Step 7 and the Step 8 hybrid lead. All five hits carried the Telugu label.
- **Unknown ID** stopped locally without search or generation. Step 7 also stopped for an unknown recording.

The suitability decisions were live model judgments. These single runs do not establish quality or latency superiority. All readings retain AI-assisted editorial provenance. SONG-009 and SONG-013 still lack independent language attribution.

### Detailed live answers and evidence

IDs below follow retrieval order. The final selection is the exact set sent to generation. Claim text is reproduced from the validated reports.

#### 1 · Decode · Explain the emotional meaning of Tere Bina from Guru.

Filters · song_id=SONG-009. Status · answered. Citations · passed.

| Rank | Chunk ID | Recording | Decision | Reason |
| ---: | --- | --- | --- | --- |
| 1 | SONG-009:section-100-200:000 | Tere Bina | irrelevant | facts_only |
| 2 | SONG-009:section-100-200:001 | Tere Bina | suitable | supports_request |
| 3 | SONG-009:section-100-200:002 | Tere Bina | suitable | supports_request |

Final selection · SONG-009:section-100-200:001, SONG-009:section-100-200:002.

**Tere Bina**

- Meaning · The song expresses how separation changes the feeling of ordinary time, making activities feel incomplete without the beloved. (SONG-009:section-100-200:001)
- Themes · It explores themes of longing, devotion, tenderness, separation, and belonging. (SONG-009:section-100-200:001)
- Symbolism · The repeated return to the idea of absence symbolizes the conspicuous presence of the missing person, like noticing an empty place repeatedly throughout the day. (SONG-009:section-100-200:001)
- Alternative · The longing might also represent missing a shared sense of home or a version of oneself that felt at ease with the other person. (SONG-009:section-100-200:001)
- Sharing · The song seems intended to express how much someone's presence matters and how deeply their absence is felt, especially in a long-distance relationship. (SONG-009:section-100-200:002)
- Perception · Listeners might perceive the song as an appreciation of someone's presence in daily life or as a request for reassurance. (SONG-009:section-100-200:002)
- Caution · The song may be unsuitable for casual early flirting or affirming independence, as its depth of dependence can feel like a request for constant reassurance. (SONG-009:section-100-200:002)

#### 2 · Discover · Find songs about unspoken affection and tentative romantic interest.

Filters · none. Status · answered. Citations · passed.

| Rank | Chunk ID | Recording | Decision | Reason |
| ---: | --- | --- | --- | --- |
| 1 | SONG-005:section-100-200:003 | Inkem Inkem Inkem Kaavaale | unsuitable | intensity |
| 2 | SONG-001:section-100-200:003 | Delicate | suitable | supports_request |
| 3 | SONG-003:section-100-200:001 | Iktara | suitable | supports_request |
| 4 | SONG-003:section-100-200:003 | Iktara | suitable | supports_request |
| 5 | SONG-009:section-100-200:002 | Tere Bina | unsuitable | situation |

Final selection · SONG-001:section-100-200:003, SONG-003:section-100-200:001, SONG-003:section-100-200:003.

**Delicate**

- Fit · This song fits well because it captures the mood after tentative flirting and invites a second meeting, matching unspoken affection and tentative romantic interest. (SONG-001:section-100-200:003)
- Sharing · It signals interest while giving the other person room to set the pace, reflecting a cautious admission of interest and an invitation to keep talking. (SONG-001:section-100-200:003)
- Caution · The song carries self-consciousness and leaves open who should make the first move, so it may be too pointed for those wanting breezy confidence or purely platonic interaction. (SONG-001:section-100-200:003)

**Iktara**

- Fit · This song matches the theme by portraying a subtle, emerging affection experienced privately before naming or acting on it, fitting unspoken and tentative romantic feelings. (SONG-003:section-100-200:001, SONG-003:section-100-200:003)
- Meaning · It expresses a quiet tension between trying to understand the feeling and enjoying its private growth, with emotions of curiosity and tenderness. (SONG-003:section-100-200:001)
- Sharing · The communication intent is to share the quiet pleasure of noticing a feeling before naming it, suitable for private reflection rather than direct invitations. (SONG-003:section-100-200:003)

#### 3 · Discover · Find songs expressing attraction without sounding intensely romantic.

Filters · none. Status · answered. Citations · passed.

| Rank | Chunk ID | Recording | Decision | Reason |
| ---: | --- | --- | --- | --- |
| 1 | SONG-005:section-100-200:003 | Inkem Inkem Inkem Kaavaale | unsuitable | intensity |
| 2 | SONG-013:section-100-200:001 | Maate Vinadhuga | suitable | supports_request |
| 3 | SONG-001:section-100-200:003 | Delicate | suitable | supports_request |
| 4 | SONG-002:section-100-200:003 | Enchanted | unsuitable | intensity |
| 5 | SONG-013:section-100-200:002 | Maate Vinadhuga | suitable | supports_request |

Final selection · SONG-013:section-100-200:001, SONG-001:section-100-200:003, SONG-013:section-100-200:002.

**Maate Vinadhuga**

- Fit · This song expresses attraction with moderate emotional intensity and a tone of hesitation, fitting the request for attraction without intense romance. (SONG-013:section-100-200:001)
- Meaning · The song portrays an intimate inner conversation where the speaker notices a surprising attraction but maintains some distance through self-control and hesitation. (SONG-013:section-100-200:001)
- Sharing · It admits vulnerability and ambivalence about the attraction, leaving practical intentions open rather than making a firm commitment. (SONG-013:section-100-200:002)

**Delicate**

- Fit · This song signals interest with cautious self-consciousness, making it suitable for expressing attraction without intense romantic pressure. (SONG-001:section-100-200:003)
- Sharing · It communicates a tentative admission of interest and invites continued conversation while leaving space for the other person to set the pace. (SONG-001:section-100-200:003)
- Caution · The song may feel too intimate for someone seeking a completely platonic or breezily confident approach, so it suits a gentle, careful expression of attraction. (SONG-001:section-100-200:003)

#### 4 · Discover · Find Telugu songs about peaceful independence and self-discovery.

Filters · language=Telugu. Status · answered. Citations · passed.

| Rank | Chunk ID | Recording | Decision | Reason |
| ---: | --- | --- | --- | --- |
| 1 | SONG-015:section-100-200:002 | Life of Ram | suitable | supports_request |
| 2 | SONG-013:section-100-200:001 | Maate Vinadhuga | unsuitable | wrong_intent |
| 3 | SONG-015:section-100-200:001 | Life of Ram | suitable | supports_request |
| 4 | SONG-012:section-100-200:000 | Samajavaragamana | irrelevant | facts_only |
| 5 | SONG-014:section-100-200:000 | Kadalalle | irrelevant | facts_only |

Final selection · SONG-015:section-100-200:002, SONG-015:section-100-200:001.

**Life of Ram**

- Fit · This song matches the theme of peaceful independence and self-discovery through its focus on solitude and a reflective journey. (SONG-015:section-100-200:002)
- Meaning · The song explores a life of moving through changing surroundings with a steady rhythm, highlighting comfort in solitude and self-discovery. (SONG-015:section-100-200:001)
- Themes · Themes include solitude and self-discovery, with emotions of serenity and curiosity supporting a peaceful mood. (SONG-015:section-100-200:001)

#### 5 · Decode · Explain the emotional meaning of Tere Bina from Guru.

Filters · song_id=SONG-999. Status · out_of_corpus. Citations · not_applicable.

That recording is outside this curated collection.

## Reproduction and safeguards

The live command used was `python scripts/check_agentic.py --live`. The verification runner checks the four original cache entries, the model names, the namespace and filters, per-case limits, total calls and the $0.10 budget. Existing output is protected by exclusive file creation. A new live run requires separate approval and a fresh output path. The following commands are offline. The verification script without the live flag checks the cases and cache. The last command summarizes the saved reports without making requests.


```sh
# Run from the repository root (the folder containing app.py).
source .venv/bin/activate
python -m pytest -q
python -m pytest -q tests/test_agentic.py
python scripts/check_agentic.py
python scripts/ask_melora.py decode "Explain the emotional meaning of Tere Bina from Guru." --song-id SONG-009 --pipeline agentic --json
python scripts/ask_melora.py decode "Explain the emotional meaning of Tere Bina from Guru." --song-id SONG-999 --pipeline agentic --json
python -c 'import json; [print(d["case"], d["report"]["status"], d["report"]["metrics"]["reported_usd"], d["read_units"]) for d in map(json.loads, open(".cache/step9-live.jsonl"))]'
```

Expect a dry run for the known ID and an out-of-corpus response for the control. See [README](README.md) for both pipelines. Offline CLI validation ends before retrieval. The tests exercise the full graph without external access.

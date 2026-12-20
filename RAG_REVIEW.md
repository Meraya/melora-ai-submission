# Traditional RAG review · 19 December 2026

## What ran

The local app uses one dense search followed by at most one GPT-4.1 Mini generation. This is retrieval-augmented generation (RAG). Grounding means asking the model to base each reading on the passages returned for this request. A hallucination is an unsupported assertion that may sound convincing. Abstention withholds an answer when the corpus or the evidence is insufficient.

The system prompt sets the rules. Decode uses decode-v1 and Discover uses discover-v1. A separate JSON message holds the question and untrusted passages. The context window is the text available to the model for this call. We budget 3,200 local tokens for serialized passages, preserve search order and omit whole passages that do not fit. No omitted passage can be cited. We supply no additional profile interpretations. Documented identity and source labels are resolved locally.

[OpenRouter structured output](https://openrouter.ai/docs/guides/features/structured-outputs) constrains the response to a strict JSON schema. Each reading has an ID and claims with an aspect, text and exact evidence IDs. The first meaning or fit claim provides the summary. Invalid schema, model mismatch or citation errors suppress the answer. An unknown or ambiguous recording stops before retrieval. Empty or facts-only evidence stops before generation. The model can also abstain. There is no grading call, rewrite, retry or fallback. An agentic version could make an additional decision about whether to search again.

Internal IDs point to retrieved editorial passages. Python checks context membership, recording identity and the presence of interpretive evidence. External references are separate catalog links, validated against approved field mappings. The generator cannot supply links or external reference fields. A correct ID does not prove that every statement follows from that passage. This requires claim-level review. Metadata and interpretation remain distinct. The language labels for 009–011 and 013–014 still lack external attribution.

## Live run

The approved plan used section-100-200 with top five by default and repeated cases 1 and 4 on fixed-150-30. Temperature 0.2, cap 1,000 output tokens, model openai/gpt-4.1-mini. Eight read-only searches reused five existing query embeddings. No paid embedding requests, writes or model retries. Seven generations passed structural citation validation. The two controls skipped generation.

The catalog listed $0.40 input and $1.60 output per million tokens. Preflight projected 11,927 input and up to 7,000 output tokens ($0.0159708 at that output cap). Provider reports totaled 10,383 input and 2,471 output tokens, $0.00810680 of $0.05 authorized. Cumulative recorded OpenRouter cost is $0.00842778. Pinecone billing was not measured. The following are individual observations, with no formal accuracy, faithfulness or percentile claims. Retrieval includes cached embedding lookup and search. Total time also includes local preparation, model checks and index connection.

| Case | Strategy | Retrieved / sent | Input / output | Reported USD | Retrieval s | Generation s | Total s |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | section-100-200 | 3 / 3 | 1114 / 337 | 0.00098480 | 0.6543 | 4.0434 | 5.2865 |
| 2 | section-100-200 | 5 / 5 | 1532 / 175 | 0.00089280 | 0.2917 | 2.5174 | 3.1790 |
| 3 | section-100-200 | 5 / 5 | 1665 / 180 | 0.00095400 | 0.2504 | 2.4258 | 3.0688 |
| 4 | section-100-200 | 5 / 5 | 1680 / 440 | 0.00137600 | 0.3440 | 5.0064 | 5.7332 |
| 5 | section-100-200 | 5 / 5 | 1669 / 512 | 0.00148680 | 0.3309 | 5.1206 | 5.8250 |
| 6 | section-100-200 | 0 / 0 | 0 / 0 | no call | 0.0000 | 0.0000 | 0.0009 |
| 7 | section-100-200 | 0 / 0 | 0 / 0 | no call | 0.2966 | 0.0000 | 0.6535 |
| 1 | fixed-150-30 | 3 / 3 | 1180 / 374 | 0.00107040 | 0.3301 | 4.5780 | 5.2456 |
| 4 | fixed-150-30 | 5 / 5 | 1543 / 453 | 0.00134200 | 0.3899 | 5.5071 | 6.2891 |

## Reading the results

1. Both strategies returned Tere Bina with the language warning. The catalog supports credits only. The response's wording about apparent intention should be read as a possible sharing message. The empty place is an editorial analogy.
2. Discover selected only Iktara. This shows restraint, but the section search did not retrieve Delicate, so the model could not recommend it.
3. The Telugu filter held. Life of Ram matched the reflective solo journey. The filter relies on editorial language labels.
4. Both runs selected Delicate, Iktara and Maate Vinadhuga and omitted high-intensity candidates. Some supporting chunks only describe situations. The system cannot guarantee consistent handling of negation across future requests.
5. Someone Like You directly addresses acceptance. Agar Tum Saath Ho explores unresolved separation. Tere Bina describes absence without establishing acceptance of a breakup. The model included it anyway. This is a concrete example of valid references coexisting with a weak recommendation.
6. The unknown title stopped locally.
7. English plus SONG-009 returned no evidence. Filters stayed intact.

The baseline is ready to compare with hybrid retrieval after review. Retain the original ranks below for comparisons. No claim of a winning strategy follows from this small sample.

## Reproduction

Run `source .venv/bin/activate` then `python -m streamlit run app.py` from the repository root. Open [the local app](http://127.0.0.1:8501), choose a mode, adjust filters or advanced settings, and submit once. Inspect Retrieved evidence and Experiment details. Stop with Ctrl+C in the server terminal. See [the development log](DEVELOPMENT_LOG.md#step-7--run-melora-locally) for offline CLI examples. The authenticated live runner is scripts/check_rag.py with --live. Repeating it spends credits. Original output is retained locally under .cache/step7-results.jsonl. The 150 offline tests include simulated UI submission and rerun checks. Chrome inspection covered the initial Decode screen only.

## Complete generated claims and original retrieval

Claims and their model-selected citations follow in output order. Display headings use approved local identity. The separate recording references apply only to the specified fields. The model produced no additional free-form summary.

### Case 1 · section-100-200 · decode

> Explain the emotional meaning of Tere Bina from Guru.

Selection · song_id = SONG-009

Status · answered · citations passed · decode-v1 · context 621 estimated tokens

| Rank | Chunk | Song | Cosine similarity |
|---:|---|---|---:|
| 1 | SONG-009:section-100-200:000 | Tere Bina | 0.575466275 |
| 2 | SONG-009:section-100-200:001 | Tere Bina | 0.515634894 |
| 3 | SONG-009:section-100-200:002 | Tere Bina | 0.409769475 |

**SONG-009 · Tere Bina** · Hindi · ai_assisted_draft

- **Meaning** — The song expresses how separation changes the feeling of ordinary time, making activities feel incomplete without the beloved. `SONG-009:section-100-200:001`
- **Themes** — It explores themes of longing, devotion, tenderness, separation, and belonging. `SONG-009:section-100-200:001`
- **Symbolism** — The repeated return to the idea of absence symbolizes the conspicuous presence of the missing person, like noticing an empty place repeatedly throughout the day. `SONG-009:section-100-200:001`
- **Alternative** — The longing might also reflect missing a shared sense of home or a version of oneself that felt comfortable with the other person. `SONG-009:section-100-200:001`
- **Sharing** — The song seems intended to express how deeply someone's presence matters and how strongly their absence is felt. `SONG-009:section-100-200:002`
- **Perception** — Listeners might perceive it as an appreciation of someone's presence in daily life or as a request for reassurance in a relationship. `SONG-009:section-100-200:002`
- **Caution** — It may be unsuitable for casual early flirting or affirming independence, as it conveys deep emotional dependence and longing. `SONG-009:section-100-200:002`

Warning · Missing external attribution: language

- [SRC-009-AM](https://music.apple.com/us/song/264849919) · title · SONG-009:section-100-200:000
- [SRC-009-AM](https://music.apple.com/us/song/264849919) · artists · SONG-009:section-100-200:000
- [SRC-009-AM](https://music.apple.com/us/song/264849919) · album_or_film · SONG-009:section-100-200:000
- [SRC-009-AM](https://music.apple.com/us/song/264849919) · release_year · SONG-009:section-100-200:000


### Case 2 · section-100-200 · discover

> Find songs about unspoken affection and tentative romantic interest.

Status · answered · citations passed · discover-v1 · context 1000 estimated tokens

| Rank | Chunk | Song | Cosine similarity |
|---:|---|---|---:|
| 1 | SONG-003:section-100-200:003 | Iktara | 0.506765366 |
| 2 | SONG-009:section-100-200:002 | Tere Bina | 0.484663159 |
| 3 | SONG-005:section-100-200:003 | Inkem Inkem Inkem Kaavaale | 0.484343171 |
| 4 | SONG-004:section-100-200:001 | Agar Tum Saath Ho | 0.482885331 |
| 5 | SONG-003:section-100-200:001 | Iktara | 0.480421305 |

**SONG-003 · Iktara** · Hindi · ai_assisted_draft

- **Fit** — This song fits because it captures the quiet recognition of a crush and the private reflection on emerging feelings without naming them explicitly. `SONG-003:section-100-200:003`
- **Meaning** — The song expresses a feeling becoming familiar before it is named, with a spacious uncertainty that allows affection to grow privately. `SONG-003:section-100-200:001`
- **Perception** — Listeners might perceive an emerging crush and a private moment of self-discovery, appreciating the subtle and tender emotions involved. `SONG-003:section-100-200:003` `SONG-003:section-100-200:001`

No external factual links for this reading.


### Case 3 · section-100-200 · discover

> Find Telugu songs about peaceful independence and self-discovery.

Selection · language = Telugu

Status · answered · citations passed · discover-v1 · context 1117 estimated tokens

| Rank | Chunk | Song | Cosine similarity |
|---:|---|---|---:|
| 1 | SONG-015:section-100-200:002 | Life of Ram | 0.479815811 |
| 2 | SONG-013:section-100-200:001 | Maate Vinadhuga | 0.455084413 |
| 3 | SONG-014:section-100-200:001 | Kadalalle | 0.418999016 |
| 4 | SONG-015:section-100-200:001 | Life of Ram | 0.415105164 |
| 5 | SONG-014:section-100-200:000 | Kadalalle | 0.409762621 |

**SONG-015 · Life of Ram** · Telugu · ai_assisted_draft

- **Fit** — Life of Ram fits the theme of peaceful independence and self-discovery through its focus on a reflective solo journey and rediscovering ordinary pleasures. `SONG-015:section-100-200:002`
- **Meaning** — The song expresses serenity and curiosity in solitude, highlighting a steady rhythm in a life of changing surroundings and comfort in one’s own company. `SONG-015:section-100-200:001`
- **Themes** — Themes include solitude and self-discovery, with symbolism of a journey and passing scenes representing memory as a light companion and choices about what to hold on to or let go. `SONG-015:section-100-200:001`

No external factual links for this reading.


### Case 4 · section-100-200 · discover

> Find songs expressing attraction without sounding intensely romantic.

Status · answered · citations passed · discover-v1 · context 1143 estimated tokens

| Rank | Chunk | Song | Cosine similarity |
|---:|---|---|---:|
| 1 | SONG-001:section-100-200:003 | Delicate | 0.49059087 |
| 2 | SONG-013:section-100-200:001 | Maate Vinadhuga | 0.470419 |
| 3 | SONG-012:section-100-200:001 | Samajavaragamana | 0.469302416 |
| 4 | SONG-005:section-100-200:003 | Inkem Inkem Inkem Kaavaale | 0.459506422 |
| 5 | SONG-003:section-100-200:003 | Iktara | 0.453335881 |

**SONG-001 · Delicate** · English · ai_assisted_draft

- **Fit** — This song fits because it signals interest with caution and leaves space for the other person to set the pace, avoiding intense romantic declarations. `SONG-001:section-100-200:003`
- **Meaning** — It expresses a tentative attraction that is self-conscious and inviting without being overly intimate or intense. `SONG-001:section-100-200:003`
- **Perception** — Listeners might perceive it as a cautious admission of interest and an invitation to keep talking, suitable for gentle attraction. `SONG-001:section-100-200:003`

No external factual links for this reading.

**SONG-003 · Iktara** · Hindi · ai_assisted_draft

- **Fit** — This song matches as it quietly recognizes a crush in a private, reflective way without intense romantic urgency. `SONG-003:section-100-200:003`
- **Meaning** — It shares the quiet pleasure of noticing a feeling before fully naming it, capturing subtle attraction. `SONG-003:section-100-200:003`
- **Caution** — It may be too indirect to communicate a clear wish to meet, so it suits private reflection more than direct romantic pursuit. `SONG-003:section-100-200:003`

No external factual links for this reading.

**SONG-013 · Maate Vinadhuga** · Telugu · ai_assisted_draft

- **Fit** — This song fits because it expresses attraction with moderate emotional intensity and hesitation, avoiding overwhelming romantic intensity. `SONG-013:section-100-200:001`
- **Meaning** — It portrays an inner conversation where attraction is acknowledged with some distance and self-control, making it intimate but not intense. `SONG-013:section-100-200:001`
- **Themes** — Themes include impulse and self-control, reflecting a careful approach to emerging attraction. `SONG-013:section-100-200:001`

Warning · Missing external attribution: language

No external factual links for this reading.


### Case 5 · section-100-200 · discover

> Find music about accepting heartbreak and emotional separation.

Status · answered · citations passed · discover-v1 · context 1138 estimated tokens

| Rank | Chunk | Song | Cosine similarity |
|---:|---|---|---:|
| 1 | SONG-009:section-100-200:001 | Tere Bina | 0.501654685 |
| 2 | SONG-004:section-100-200:003 | Agar Tum Saath Ho | 0.482948214 |
| 3 | SONG-004:section-100-200:001 | Agar Tum Saath Ho | 0.482704043 |
| 4 | SONG-006:section-100-200:002 | Someone Like You | 0.478256673 |
| 5 | SONG-006:section-100-200:001 | Someone Like You | 0.459860861 |

**SONG-006 · Someone Like You** · English · ai_assisted_draft

- **Fit** — This song matches well because it deals with accepting separation and the emotional process of moving on after heartbreak. `SONG-006:section-100-200:001` `SONG-006:section-100-200:002`
- **Meaning** — The song explores revising one's future after a partner moves on, showing a difficult but genuine effort to accept the loss and imagine loving again. `SONG-006:section-100-200:001`
- **Themes** — Themes include acceptance, moving on, grief, nostalgia, and goodwill toward a former partner, reflecting emotional separation with a hopeful undertone. `SONG-006:section-100-200:001`

No external factual links for this reading.

**SONG-004 · Agar Tum Saath Ho** · Hindi · ai_assisted_draft

- **Fit** — This song fits because it portrays the emotional complexity of separation and the limits of closeness when hearts are distant, relevant to accepting heartbreak. `SONG-004:section-100-200:001` `SONG-004:section-100-200:003`
- **Meaning** — It presents two conflicting emotional positions: one hoping for closeness, the other doubting its power to heal pain, highlighting the struggle to accept unresolved separation. `SONG-004:section-100-200:001`
- **Caution** — The song's ambiguity means it may not suit listeners seeking confident reconciliation or uncomplicated hope, as it carries both generosity and exhaustion in emotional effort. `SONG-004:section-100-200:003`

No external factual links for this reading.

**SONG-009 · Tere Bina** · Hindi · ai_assisted_draft

- **Fit** — This song relates to emotional separation by expressing longing and the changed experience of time and activities after a beloved's absence. `SONG-009:section-100-200:001`
- **Meaning** — It conveys how separation alters ordinary life, with a conversational longing that may reflect missing both the person and a shared sense of home or self. `SONG-009:section-100-200:001`
- **Themes** — Themes include separation, belonging, and the symbolic presence of absence, emphasizing tender devotion amid emotional distance. `SONG-009:section-100-200:001`

Warning · Missing external attribution: language

No external factual links for this reading.


### Case 6 · section-100-200 · decode

> What does this song mean?

Status · out_of_corpus · citations not_applicable · decode-v1 · context 0 estimated tokens

That recording is outside this curated collection. No generation or external references.

### Case 7 · section-100-200 · discover

> Find songs about unspoken affection and tentative romantic interest.

Selection · language = English, song_id = SONG-009

Status · insufficient_evidence · citations not_applicable · discover-v1 · context 1 estimated tokens

The retrieved passages don’t support a reading for this request. No generation or external references.

### Case 1 · fixed-150-30 · decode

> Explain the emotional meaning of Tere Bina from Guru.

Selection · song_id = SONG-009

Status · answered · citations passed · decode-v1 · context 689 estimated tokens

| Rank | Chunk | Song | Cosine similarity |
|---:|---|---|---:|
| 1 | SONG-009:fixed-150-30:000 | Tere Bina | 0.631563306 |
| 2 | SONG-009:fixed-150-30:001 | Tere Bina | 0.503339529 |
| 3 | SONG-009:fixed-150-30:002 | Tere Bina | 0.401563942 |

**SONG-009 · Tere Bina** · Hindi · ai_assisted_draft

- **Meaning** — The song expresses how separation changes the feeling of ordinary time, making activities feel incomplete without the beloved. `SONG-009:fixed-150-30:000`
- **Themes** — It explores themes of longing, devotion, tenderness, separation, and belonging with high emotional intensity. `SONG-009:fixed-150-30:000` `SONG-009:fixed-150-30:001`
- **Symbolism** — The recurring motif of absence symbolizes the conspicuous presence of the missing person, like noticing an empty place repeatedly throughout the day. `SONG-009:fixed-150-30:000` `SONG-009:fixed-150-30:001`
- **Alternative** — The longing might also represent missing a shared sense of home or a version of oneself that felt at ease with the other person. `SONG-009:fixed-150-30:001`
- **Sharing** — The song seems intended to express how deeply someone's presence matters and how strongly their absence is felt. `SONG-009:fixed-150-30:002`
- **Perception** — Listeners might perceive it as an appreciation of someone's presence in daily life or as a request for reassurance, especially in relationships affected by distance. `SONG-009:fixed-150-30:002`
- **Caution** — It may be unsuitable for casual early flirting or affirming independence, as its depth of dependence can feel like a request for constant reassurance. `SONG-009:fixed-150-30:002`

Warning · Missing external attribution: language

- [SRC-009-AM](https://music.apple.com/us/song/264849919) · title · SONG-009:fixed-150-30:000
- [SRC-009-AM](https://music.apple.com/us/song/264849919) · artists · SONG-009:fixed-150-30:000
- [SRC-009-AM](https://music.apple.com/us/song/264849919) · album_or_film · SONG-009:fixed-150-30:000
- [SRC-009-AM](https://music.apple.com/us/song/264849919) · release_year · SONG-009:fixed-150-30:000


### Case 4 · fixed-150-30 · discover

> Find songs expressing attraction without sounding intensely romantic.

Status · answered · citations passed · discover-v1 · context 1001 estimated tokens

| Rank | Chunk | Song | Cosine similarity |
|---:|---|---|---:|
| 1 | SONG-001:fixed-150-30:003 | Delicate | 0.495162219 |
| 2 | SONG-003:fixed-150-30:003 | Iktara | 0.47693938 |
| 3 | SONG-001:fixed-150-30:002 | Delicate | 0.467149198 |
| 4 | SONG-013:fixed-150-30:000 | Maate Vinadhuga | 0.467124075 |
| 5 | SONG-005:fixed-150-30:002 | Inkem Inkem Inkem Kaavaale | 0.451715022 |

**SONG-001 · Delicate** · English · ai_assisted_draft

- **Fit** — This song fits because it signals interest while allowing the other person to set the pace, avoiding intense romantic pressure. `SONG-001:fixed-150-30:003`
- **Caution** — The song carries a self-conscious intimacy that might feel too pointed for someone wanting a completely platonic or breezy interaction. `SONG-001:fixed-150-30:002`
- **Meaning** — It expresses a cautious admission of interest and an invitation to keep talking without demanding a first move. `SONG-001:fixed-150-30:003` `SONG-001:fixed-150-30:002`

No external factual links for this reading.

**SONG-003 · Iktara** · Hindi · ai_assisted_draft

- **Fit** — This song matches as it shares the quiet pleasure of noticing a feeling before naming it, thus expressing attraction gently and indirectly. `SONG-003:fixed-150-30:003`
- **Meaning** — It conveys an emerging crush and a private moment of self-discovery without intense romantic declarations. `SONG-003:fixed-150-30:003`
- **Caution** — Its indirectness might make it too subtle to communicate a clear wish to meet or date. `SONG-003:fixed-150-30:003`

No external factual links for this reading.

**SONG-013 · Maate Vinadhuga** · Telugu · ai_assisted_draft

- **Fit** — This song fits because it explores attraction with moderate emotional intensity and a sense of hesitation, avoiding intense romantic expression. `SONG-013:fixed-150-30:000`
- **Meaning** — It portrays attraction as an inner conversation with impulse and self-control, giving a feeling of intimacy without overwhelming passion. `SONG-013:fixed-150-30:000`
- **Intensity** — The emotional intensity is moderate, suitable for expressing attraction without sounding intensely romantic. `SONG-013:fixed-150-30:000`

Warning · Missing external attribution: language

- [SRC-013-AM](https://music.apple.com/us/song/1441393541) · title · SONG-013:fixed-150-30:000
- [SRC-013-AM](https://music.apple.com/us/song/1441393541) · artists · SONG-013:fixed-150-30:000
- [SRC-013-AM](https://music.apple.com/us/song/1441393541) · album_or_film · SONG-013:fixed-150-30:000
- [SRC-013-AM](https://music.apple.com/us/song/1441393541) · release_year · SONG-013:fixed-150-30:000

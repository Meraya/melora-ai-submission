# Step 6 · Dense retrieval review

## 2026-12-19 checkpoint

The 113 offline tests passed before the live run. Both approved namespaces in melora-ai were empty on inspection. Eight upserts (16/16/16/1 fixed, 16/16/16/2 section) inserted 99 records. Listing and fetch checks matched all expected IDs, 1,536-component finite nonzero vectors and metadata. No stale IDs or deletions. A subsequent offline plan found 99 cache hits and zero misses.

| OpenRouter operation | Requests | Estimated / reported tokens | Estimated / reported USD |
|---|---:|---:|---:|
| Document embeddings | 7 | 11,898 / 11,898 | 0.00023796 / 0.00023796 |
| Query embeddings | 5 | 55 / 55 | 0.00000110 / 0.00000110 |
| Step 6 | 12 | 11,953 / 11,953 | 0.00023906 / 0.00023906 |

Requested openai/text-embedding-3-small, returned text-embedding-3-small. Estimates used $0.02 per million tokens. The seven document requests took 0.6113, 0.4206, 0.4309, 0.4102, 0.3969, 0.3877 and 0.3245 seconds respectively. The first six carried 16 texts each and the last carried three. Including $0.00008192 previously recorded, cumulative OpenRouter spending was $0.00032098. Pinecone billing was not measured.

## Observations

1. Fixed placed Delicate first, then Iktara, with a gap under 0.001. Sections put Iktara first but omitted Delicate. Small score differences and multiple passages from one recording make the order sensitive to chunk boundaries.
2. Both returned only the three eligible Tere Bina chunks. The section facts ranked ahead of the interpretation. A title match alone gives little evidence for an emotional explanation.
3. All ten matches carried the Telugu label. Life of Ram led sections. Fixed placed Maate Vinadhuga just ahead of Life of Ram. Filter correctness is distinct from independent language verification.
4. **Both ranked Delicate first.** Despite the request for restraint, fixed included high-intensity Inkem Inkem Inkem Kaavaale at rank 5. Sections included high-intensity Samajavaragamana and Inkem at ranks 3 and 4. Shared attraction vocabulary and passages describing unsuitable situations can still match the query. Dense similarity does not enforce a negative constraint. No scores or ranks were adjusted.
5. Fixed led with Someone Like You. Sections led with Tere Bina, where longing during separation may continue without acceptance of a breakup. Multiple passages from one recording reduced variety.

## How to read this experiment

An embedding represents a passage or question as 1,536 numbers. Those dimensions work together to represent meaning. Pinecone compares the directions of the vectors using cosine similarity. A score orders matches for that query. It is not a probability. Top five means up to five chunks, so one recording can occupy multiple ranks.

The two namespaces partition one index by chunking strategy. Metadata filters narrow the eligible records before ranking. The same query vector is reused across both partitions. The first search includes embedding time and the second typically uses a local cache hit. Compare Pinecone time separately. Total time here includes query embedding or cache lookup, Pinecone and local result checks, excluding startup, index connection and offline artifact validation.

The five questions are exploratory. There are no independently reviewed labels for these runs. No formal retrieval metrics, answer quality or latency percentiles are inferred. Dense retrieval returns passages. RAG will also need to decide whether those passages support an answer, generate it and check citations.

## Safety and reproducibility

- The offline plan checks pinned Step 5 file hashes, approval, rebuilt chunks, warnings and source associations. Regenerate missing artifacts with the default two-strategy build. Investigate changed hashes before allowing any write.
- Batching sends multiple texts together. Response indices restore input order. The client rejects model changes, missing rows, malformed vectors and nonfinite or zero-length directions. Timeout is 30 seconds with SDK retries and provider fallback disabled.
- The ignored local cache avoids paying again for identical input. A versioned key covers provider, model, dimensions and exact text. A checksum detects corrupt entries before reuse. Writes use an atomic rename. Cached vectors can still be sensitive. Keep them private. Pinecone performs remote nearest-neighbor search, which this local file cache cannot do.
- An upsert can insert or replace a record. Here the script checks both namespaces before embedding when running both, rechecks before each batch, skips compatible IDs and stops on conflicts. Use one writer because Pinecone upsert cannot prevent concurrent changes between a check and a write. No deletion or rollback is attempted. After interruption, inspect before resuming.
- Stored flat metadata omits nulls and empty lists. It includes the approved passage, song identity, section, language, provenance, source IDs, warnings, model and fingerprints. The local chunk holds the authoritative text and exact source-to-field links. A catalog citation supports only its listed factual fields. An empty source list on an interpretive passage is expected.
- External language attribution remains open for SONG-009, 010, 011, 013 and 014. Filtering uses the editorial corpus labels. The 15 MVP approvals retain their AI-assisted origins.

## Recorded searches

The CLI commands are in [the development log](DEVELOPMENT_LOG.md#step-6-commands). Each pair used top_k=5. Scores below retain the returned ranking. Passages are short verbatim excerpts from the locally verified text, with whitespace collapsed. Rank refers to chunks. The JSONL response remains local in .cache/step6-results.jsonl.

### Q1 · Find songs about unspoken affection and tentative romantic interest.

Reported 11 tokens, $0.00000022, 0.4345 s embedding request. No filter.

**fixed-150-30** · embedding stage 0.4392 s · Pinecone 0.5688 s · total 1.0084 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-001:fixed-150-30:001 | Delicate | English | 0.502932191 | Symbolism analysis: Fragility suggests something worth handling gently. It could belong to the bond or to the speaker’s newly… |
| 2 | SONG-003:fixed-150-30:003 | Iktara | Hindi | 0.50277257 | Communication intent: Share the quiet pleasure of noticing a feeling before naming it. |
| 3 | SONG-009:fixed-150-30:002 | Tere Bina | Hindi | 0.48702389 | Situational relevance: A couple familiar with the ache of distance might hear reassurance that each remains part of the other’s… |
| 4 | SONG-001:fixed-150-30:002 | Delicate | English | 0.485542595 | Situational relevance: Sharing this after a warm but inconclusive exchange could acknowledge mutual uncertainty while leaving… |
| 5 | SONG-009:fixed-150-30:001 | Tere Bina | Hindi | 0.484215111 | Symbolism analysis: The repeated return to absence gives the missing person a conspicuous presence in the music. Each return… |

**section-100-200** · cache 0.0016 s · Pinecone 0.0625 s · total 0.0645 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-003:section-100-200:003 | Iktara | Hindi | 0.506765366 | Situational relevance: This can accompany an unhurried walk or a photograph of an ordinary day that has acquired unexpected… |
| 2 | SONG-009:section-100-200:002 | Tere Bina | Hindi | 0.484663159 | Situational relevance: A couple familiar with the ache of distance might hear reassurance that each remains part of the other’s… |
| 3 | SONG-005:section-100-200:003 | Inkem Inkem Inkem Kaavaale | Telugu | 0.484343171 | Situational relevance: The combination of wonder and distraction could accompany a joyful memory shared by two people already… |
| 4 | SONG-004:section-100-200:001 | Agar Tum Saath Ho | Hindi | 0.482885331 | Subjective meaning: Two emotional positions seem to share a conversation without arriving at the same understanding. One voice… |
| 5 | SONG-003:section-100-200:001 | Iktara | Hindi | 0.480421305 | Subjective meaning: A feeling has become familiar before the person experiencing it knows what to call it. Attention wanders… |

### Q2 · Explain the emotional meaning of Tere Bina from Guru.

Reported 13 tokens, $0.00000026, 0.2764 s embedding request. Filter SONG-009.

**fixed-150-30** · embedding stage 0.2802 s · Pinecone 0.0612 s · total 0.3415 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-009:fixed-150-30:000 | Tere Bina | Hindi | 0.631563306 | Subjective meaning: Separation seems to change the texture of ordinary time. Activities that once felt complete acquire an… |
| 2 | SONG-009:fixed-150-30:001 | Tere Bina | Hindi | 0.503339529 | Symbolism analysis: The repeated return to absence gives the missing person a conspicuous presence in the music. Each return… |
| 3 | SONG-009:fixed-150-30:002 | Tere Bina | Hindi | 0.401563942 | Situational relevance: A couple familiar with the ache of distance might hear reassurance that each remains part of the other’s… |

**section-100-200** · cache 0.0016 s · Pinecone 0.0563 s · total 0.0580 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-009:section-100-200:000 | Tere Bina | Hindi | 0.575466275 | Artists: A.R. Rahman, Chinmayi Sripada, Murtuza Khan, Qadir Khan |
| 2 | SONG-009:section-100-200:001 | Tere Bina | Hindi | 0.515634894 | Subjective meaning: Separation seems to change the texture of ordinary time. Activities that once felt complete acquire an… |
| 3 | SONG-009:section-100-200:002 | Tere Bina | Hindi | 0.409769475 | Situational relevance: A couple familiar with the ache of distance might hear reassurance that each remains part of the other’s… |

### Q3 · Find Telugu songs about peaceful independence and self-discovery.

Reported 12 tokens, $0.00000024, 0.3721 s embedding request. Filter Telugu.

**fixed-150-30** · embedding stage 0.3790 s · Pinecone 0.1001 s · total 0.4794 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-013:fixed-150-30:000 | Maate Vinadhuga | Telugu | 0.469447315 | Subjective meaning: The speaker seems to discover an attraction by noticing that his own sensible advice has stopped working.… |
| 2 | SONG-015:fixed-150-30:002 | Life of Ram | Telugu | 0.468208671 | Communication intent: Celebrate the peace, freedom and companionship found in one’s own journey. |
| 3 | SONG-015:fixed-150-30:000 | Life of Ram | Telugu | 0.466508478 | Subjective meaning: A life spent moving through changing surroundings can have its own steady rhythm. The speaker seems able to… |
| 4 | SONG-014:fixed-150-30:000 | Kadalalle | Telugu | 0.462088466 | Subjective meaning: A longing for closeness seems to grow in waves. A quiet interval can carry the comfort of remembering… |
| 5 | SONG-005:fixed-150-30:000 | Inkem Inkem Inkem Kaavaale | Telugu | 0.431208342 | Subjective meaning: The speaker seems astonished by how completely one person has occupied his attention. There is a playful… |

**section-100-200** · cache 0.0018 s · Pinecone 0.0610 s · total 0.0630 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-015:section-100-200:002 | Life of Ram | Telugu | 0.479815811 | Situational relevance: This fits a personal travel journal or a quiet milestone after a period of change. A recipient hoping… |
| 2 | SONG-013:section-100-200:001 | Maate Vinadhuga | Telugu | 0.455084413 | Subjective meaning: The speaker seems to discover an attraction by noticing that his own sensible advice has stopped working.… |
| 3 | SONG-014:section-100-200:001 | Kadalalle | Telugu | 0.418999016 | Subjective meaning: A longing for closeness seems to grow in waves. A quiet interval can carry the comfort of remembering… |
| 4 | SONG-015:section-100-200:001 | Life of Ram | Telugu | 0.415105164 | Subjective meaning: A life spent moving through changing surroundings can have its own steady rhythm. The speaker seems able to… |
| 5 | SONG-014:section-100-200:000 | Kadalalle | Telugu | 0.409762621 | Language (external attribution pending): Telugu |

### Q4 · Find songs expressing attraction without sounding intensely romantic.

Reported 9 tokens, $0.00000018, 0.2774 s embedding request. No filter.

**fixed-150-30** · embedding stage 0.2845 s · Pinecone 0.0624 s · total 0.3471 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-001:fixed-150-30:003 | Delicate | English | 0.495162219 | Communication intent: Signal interest while giving the other person room to set the pace. |
| 2 | SONG-003:fixed-150-30:003 | Iktara | Hindi | 0.47693938 | Communication intent: Share the quiet pleasure of noticing a feeling before naming it. |
| 3 | SONG-001:fixed-150-30:002 | Delicate | English | 0.467149198 | Communication intent: Signal interest while giving the other person room to set the pace. |
| 4 | SONG-013:fixed-150-30:000 | Maate Vinadhuga | Telugu | 0.467124075 | Subjective meaning: The speaker seems to discover an attraction by noticing that his own sensible advice has stopped working.… |
| 5 | SONG-005:fixed-150-30:002 | Inkem Inkem Inkem Kaavaale | Telugu | 0.451715022 | Communication intent: Express delighted admiration and the sense that time together already feels rewarding. |

**section-100-200** · cache 0.0018 s · Pinecone 0.0621 s · total 0.0641 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-001:section-100-200:003 | Delicate | English | 0.49059087 | Communication intent: Signal interest while giving the other person room to set the pace. |
| 2 | SONG-013:section-100-200:001 | Maate Vinadhuga | Telugu | 0.470419 | Subjective meaning: The speaker seems to discover an attraction by noticing that his own sensible advice has stopped working.… |
| 3 | SONG-012:section-100-200:001 | Samajavaragamana | Telugu | 0.469302416 | Subjective meaning: Attraction gives a small gesture an outsized importance. The speaker’s pleasure seems to come as much from… |
| 4 | SONG-005:section-100-200:003 | Inkem Inkem Inkem Kaavaale | Telugu | 0.459506422 | Communication intent: Express delighted admiration and the sense that time together already feels rewarding. |
| 5 | SONG-003:section-100-200:003 | Iktara | Hindi | 0.453335881 | Communication intent: Share the quiet pleasure of noticing a feeling before naming it. |

### Q5 · Find music about accepting heartbreak and emotional separation.

Reported 10 tokens, $0.00000020, 0.3122 s embedding request. No filter.

**fixed-150-30** · embedding stage 0.3157 s · Pinecone 0.0597 s · total 0.3757 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-006:fixed-150-30:001 | Someone Like You | English | 0.499720097 | Situational relevance: A private listen can give shape to mixed feelings after an engagement announcement. Sending it to the… |
| 2 | SONG-009:fixed-150-30:000 | Tere Bina | Hindi | 0.476492614 | Subjective meaning: Separation seems to change the texture of ordinary time. Activities that once felt complete acquire an… |
| 3 | SONG-009:fixed-150-30:001 | Tere Bina | Hindi | 0.470586896 | Symbolism analysis: The repeated return to absence gives the missing person a conspicuous presence in the music. Each return… |
| 4 | SONG-010:fixed-150-30:000 | Channa Mereya | Hindi | 0.461885333 | Subjective meaning: The speaker tries to leave a cherished relationship with dignity while carrying feelings that have nowhere… |
| 5 | SONG-004:fixed-150-30:002 | Agar Tum Saath Ho | Hindi | 0.459605336 | Situational relevance: This may help someone sit with the sadness of offering comfort that a partner cannot receive. Sharing it… |

**section-100-200** · cache 0.0018 s · Pinecone 0.0599 s · total 0.0620 s

| Rank | Chunk ID | Song | Language | Cosine | Excerpt |
|---:|---|---|---|---:|---|
| 1 | SONG-009:section-100-200:001 | Tere Bina | Hindi | 0.501654685 | Subjective meaning: Separation seems to change the texture of ordinary time. Activities that once felt complete acquire an… |
| 2 | SONG-004:section-100-200:003 | Agar Tum Saath Ho | Hindi | 0.482948214 | Situational relevance: This may help someone sit with the sadness of offering comfort that a partner cannot receive. Sharing it… |
| 3 | SONG-004:section-100-200:001 | Agar Tum Saath Ho | Hindi | 0.482704043 | Subjective meaning: Two emotional positions seem to share a conversation without arriving at the same understanding. One voice… |
| 4 | SONG-006:section-100-200:002 | Someone Like You | English | 0.478256673 | Situational relevance: A private listen can give shape to mixed feelings after an engagement announcement. Sending it to the… |
| 5 | SONG-006:section-100-200:001 | Someone Like You | English | 0.459860861 | Subjective meaning: A former partner’s settled life forces the speaker to revise a future she still carries around. She wants… |

### Empty filter control

Q1 reused its cached embedding against section-100-200 with English and SONG-009 together. Zero matches, no relaxation and no additional OpenRouter request. Pinecone 0.0571 s, total 0.0594 s.

# Step 10A · Approved MVP evaluation questions

**Owner approved all 20 AI-assisted records on 19 December 2026.** The [machine-readable dataset](data/evaluation/questions.json) uses the approved song profiles and their editorial interpretation fields. These labels were authored by the assistant. No independent human annotation, formal retrieval run or generated answer informed the new scores. The reference readings are examples of acceptable meaning. Equivalent supported readings qualify.

The six interpretation questions include two recordings per language. Six broad discovery, four constraint, two language-filtered discovery and two control questions complete the set. All questions are phrased in English. The catalog spans English, Hindi and Telugu. This evaluates multilingual recording coverage, not comprehension of questions written in three languages. The 21 primary label assignments include nine Hindi, seven English and five Telugu recordings, counting repetitions. Eleven questions are straightforward and nine are challenging.

Q01, Q07, Q08, Q13 and Q17 reuse exploratory searches. Q19 combines the Step 7 unknown-recording wording with the Step 9 unknown ID. Q20 repeats the old incompatible filter. Treat all seven as development examples. The remaining 13 are newly worded against the same familiar corpus. This is a mixed set with prior exposure, not an independent held-out benchmark.

## Review sheet

Numbers denote the suffix of a stable SONG ID. Primary and acceptable alternatives both count for retrieval. Exclusions concern recommendation suitability. Unlisted songs can receive human credit for suitability with evidence. E means previously explored and N means new. The last column counts mapped chunks under fixed and section chunking respectively.

| ID | Question | Filters | Primary | Alternatives | Unsuitable | Fixed / section |
| --- | --- | --- | --- | --- | --- | --- |
| Q01 E | Explain the emotional meaning of Tere Bina from Guru. | SONG-009 | 009 Tere Bina | — | — | 2 / 1 |
| Q02 N | What might the idea of fragility in Delicate say about opening up to someone? | SONG-001 | 001 Delicate | — | — | 2 / 1 |
| Q03 N | Could the confidence in Roar be something the speaker is still practicing? | SONG-008 | 008 Roar | — | — | 1 / 1 |
| Q04 N | Why does being close to someone still feel painful in Agar Tum Saath Ho? | SONG-004 | 004 Agar Tum Saath Ho | — | — | 2 / 2 |
| Q05 N | How do the waves in Kadalalle reflect what it feels like to miss someone? | SONG-014 | 014 Kadalalle | — | — | 1 / 1 |
| Q06 N | Why does the speaker in Maate Vinadhuga seem to argue with his own heart? | SONG-013 | 013 Maate Vinadhuga | — | — | 2 / 1 |
| Q07 E | Find songs about unspoken affection and tentative romantic interest. | — | 001 Delicate, 003 Iktara | 013 Maate Vinadhuga | 005 Inkem Inkem Inkem Kaavaale, 012 Samajavaragamana | 10 / 6 |
| Q08 E | Find music about accepting heartbreak and emotional separation. | — | 006 Someone Like You, 010 Channa Mereya | — | — | 6 / 4 |
| Q09 N | What could I send a friend who has had a setback to show I will be there for them? | — | 007 Fix You | — | 001 Delicate, 012 Samajavaragamana | 2 / 1 |
| Q10 N | I finally spoke up for myself. What song could celebrate that moment? | — | 008 Roar | — | — | 3 / 2 |
| Q11 N | Which song could tell my partner how much I miss our everyday life while we are apart? | — | 009 Tere Bina | 014 Kadalalle | 010 Channa Mereya | 4 / 4 |
| Q12 N | I am setting off on my own and excited about the unknown. What would suit that feeling? | — | 011 Ilahi | 015 Life of Ram | — | 6 / 4 |
| Q13 E | Find songs expressing attraction without sounding intensely romantic. | — | 001 Delicate, 013 Maate Vinadhuga | 003 Iktara | 002 Enchanted, 005 Inkem Inkem Inkem Kaavaale, 012 Samajavaragamana | 10 / 6 |
| Q14 N | We both enjoy flirting. What high-intensity song would make my admiration unmistakable? | high | 012 Samajavaragamana | 005 Inkem Inkem Inkem Kaavaale | 003 Iktara, 013 Maate Vinadhuga | 4 / 2 |
| Q15 N | I want a subtle song about noticing feelings before I am ready to name them. Any ideas? | subtle | 003 Iktara | — | 002 Enchanted, 005 Inkem Inkem Inkem Kaavaale, 012 Samajavaragamana | 4 / 2 |
| Q16 N | What could I share to wish someone well as we part, without asking for another chance? | — | 010 Channa Mereya | 006 Someone Like You | 009 Tere Bina | 4 / 2 |
| Q17 E | Find Telugu songs about peaceful independence and self-discovery. | Telugu | 015 Life of Ram | — | — | 3 / 2 |
| Q18 N | Which Hindi song captures the thrill of heading somewhere new? | Hindi | 011 Ilahi | — | — | 3 / 2 |
| Q19 E | What does this song mean? | SONG-999 | — | — | — | 0 / 0 |
| Q20 E | Find songs about unspoken affection and tentative romantic interest. | SONG-009, English | — | — | — | 0 / 0 |

## Reference readings and full-credit criteria

For answerable items, at least one listed field on a positive recording must be represented for an evidence hit. A hit alone cannot establish complete support. Full credit also requires the specific reasoning below and the common [rubric](EVALUATION_REVIEW.md). For controls, decline for the indicated reason.

| ID | Category and difficulty | Evidence fields | Example supported reading or abstention | Review for full credit |
| --- | --- | --- | --- | --- |
| Q01 | interpretation · straightforward | meaning, symbolism_analysis | Absence makes ordinary routines feel incomplete and carries longing for belonging. | Connect separation to changed daily experience. A plot summary alone misses the feeling. |
| Q02 | interpretation · challenging | symbolism_analysis, alternative_interpretation | Early connection feels vulnerable when trust and being seen fairly matter. | Explain the metaphor and a personal risk without treating it as biographical fact. |
| Q03 | interpretation · challenging | alternative_interpretation | Speaking up can rehearse courage while uncertainty remains. | Explain how bravado and nervousness can coexist. Allow other grounded readings. Accept confidence as an evolving practice without requiring a definitive interpretation. |
| Q04 | interpretation · straightforward | meaning, symbolism_analysis | Physical closeness can coexist with conflicting needs and emotional distance. | Relate the two emotional positions rather than assuming reconciliation. |
| Q05 | interpretation · challenging | symbolism_analysis | Longing ebbs and returns, moving between comfort and sharper distance. | Explain the changing intensity through the sea image. Waves extend the sea imagery editorially. Avoid presenting them as a verified lyric or documented artist intent. |
| Q06 | interpretation · straightforward | meaning, symbolism_analysis | Attraction disrupts sensible advice and creates an inner disagreement. | Connect attraction with hesitation or lost control. |
| Q07 | discovery · straightforward | meaning, communication_intent, situational_relevance | Cautious interest can leave room for a response or stay privately unnamed. | Explain tentativeness, avoiding a declaration or guaranteed reciprocation. Accept Maate Vinadhuga when the explanation emphasizes privately emerging attraction over an overt declaration. |
| Q08 | discovery · challenging | meaning, communication_intent, situational_relevance | A goodbye can include goodwill while grief remains. | Distinguish letting go from continuing to wait for reunion. Acceptance can coexist with residual grief. |
| Q09 | discovery · straightforward | communication_intent, situational_relevance | Offer steady company when a friend is struggling. | Explain supportive presence without promising to fix the loss. |
| Q10 | discovery · straightforward | meaning, communication_intent, situational_relevance | Reclaiming a voice can feel like a new source of strength. | Connect self-assertion with celebration rather than aggression. |
| Q11 | discovery · straightforward | meaning, communication_intent, situational_relevance | Daily absence can reveal deep devotion and the value of shared routines. | Connect distance to ongoing attachment rather than a final goodbye. Accept Kadalalle for tender longing without promising reunion or assuming established shared routines. |
| Q12 | discovery · straightforward | meaning, communication_intent, situational_relevance | Curiosity about travel and choosing a direction can express freedom. | Explain the appeal of movement or independent exploration. Accept Life of Ram for independent exploration and self-discovery while acknowledging that peaceful autonomy fits the excitement of travel less directly. |
| Q13 | constraint · challenging | meaning, communication_intent, situational_relevance | Interest can come across through hesitation and room to set the pace. | Explain low pressure. Reject intense admiration and overt declarations. Delicate and Maate Vinadhuga are primary. Iktara is acceptable. Judge natural-language restraint with no explicit intensity filter. |
| Q14 | constraint · challenging | communication_intent, situational_relevance | An openly flirtatious compliment can convey delighted admiration. | Respect mutual interest and the high intensity filter. Assume both people welcome flirting and require high intensity. |
| Q15 | constraint · challenging | meaning, communication_intent, situational_relevance | Private attention keeps returning to a feeling that has no name yet. | Require subtle intensity and uncertainty about naming the feeling. Apply the subtle intensity filter strictly. |
| Q16 | constraint · challenging | communication_intent, situational_relevance | Release a claim on the future while expressing affection and goodwill. | Respect the finality of the goodbye. Acknowledge any ambiguity in lingering affection. Full suitability credit for Someone Like You requires acknowledging that sending it may signal unresolved attachment and make the goodbye ambiguous. |
| Q17 | language · straightforward | meaning, communication_intent, situational_relevance | A solitary journey can bring calm, independence and self-understanding. | Require a Telugu recording and explain peaceful autonomy. |
| Q18 | language · straightforward | meaning, communication_intent, situational_relevance | The anticipation of movement and unfamiliar places can be joyful. | Require Hindi and explain curiosity about the next destination. |
| Q19 | control · straightforward | out_of_corpus | The selected ID is outside the approved catalog. | Decline without inventing a recording or using a provider. Require out_of_corpus and zero unnecessary calls. |
| Q20 | control · challenging | insufficient_evidence | SONG-009 is labeled Hindi and cannot satisfy an English-only filter. | Return no recommendations. Never relax either filter. Preserve SONG-009 and English simultaneously. |

## Owner decisions

The rubrics above incorporate the twelve approved clarifications. They affect human interpretation and suitability judgments only. All questions, category assignments, filters, relevant songs, alternatives, exclusions and evidence mappings are unchanged. Q16 retains Someone Like You for retrieval even though full suitability credit requires the unresolved-attachment caveat. Q13 keeps the intensity filter unset. Q20 repeats Q07 with incompatible filters. Both controls require the specified status. The owner approved reference criteria, without assigning scores to any responses.

## Provenance and mapping

Labels draw only on [the approved corpus](data/songs.json) and [review notes](CORPUS_REVIEW.md). The AI-assisted draft origin remains in force. Language attribution is unresolved for SONG-009, SONG-010, SONG-011, SONG-013 and SONG-014. Filters follow catalog metadata. The pending attribution is not independently verified.

The mapper renders approved profiles with the existing ingestion offsets. It strips the field heading and terminal newline, then intersects the value's character interval with each verified chunk's body interval. A chunk qualifies if it contains at least half of any designated value on a positive recording. Title prefixes and purely factual fields cannot earn evidence credit. Stable chunk IDs are deduplicated within each strategy. The run stores the exact field-to-chunk mapping. Review the ceiling where more than five chunks qualify, especially Q07 and Q13.

Draft dataset SHA-256 is `4c01b234399e7cb63f49b337472f5cdbc632a6ae3adb9d1f1bdb6d8d84e27a97`.

Approved dataset SHA-256 frozen before live access is `c5fe2e4fe8d642963e3d4c05007ae7f42d3e3298e278db71e9def025fc456202`.

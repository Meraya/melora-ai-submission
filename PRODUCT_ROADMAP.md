# Melora AI — Where melody meets meaning.

The [project specification](PROJECT_SPEC.md#step-11-approved-mvp-architecture) documents the implemented MVP. This course roadmap outlines research directions and evaluation criteria. Only the baseline and explicitly identified playback features are implemented.

## 1. Product identity

Melora brings emotionally intelligent music interpretation, discovery and communication intelligence together. A listener might start with “What could this song mean?” and end with “Would sharing it say more than I intend?”

The product should help listeners identify a feeling, explore more than one reading and choose a song with care. A useful answer explains what supports the suggestion, how someone else might hear it and when a different choice could be kinder. The listener decides whether to share. Interpretations stay distinct from documented facts about a recording.

## 2. Current MVP

- **Decode** explores a selected recording's meaning, emotions and symbolism. **Discover** matches a described situation to songs and explains why a suggestion may fit. Listeners can constrain language and emotional intensity.
- **Collection.** Fifteen AI-assisted profiles have owner editorial approval, five each in English, Hindi and Telugu. [Corpus review](CORPUS_REVIEW.md) records the sources and gaps. External language attribution is still missing for SONG-009, SONG-010, SONG-011, SONG-013 and SONG-014.
- **Default B.** Traditional RAG searches the Pinecone section namespace for up to five passages by semantic similarity. OpenRouter supplies embeddings and generation. B released 18/18 eligible answers and met all six targets in the [MVP evaluation](FINAL_EVALUATION_REPORT.md).
- **Selectable alternatives.** Research Studio retains fixed-window dense retrieval (A), section-based hybrid retrieval with Traditional RAG (C) and LangGraph Agentic RAG with hybrid retrieval (D). Hybrid combines dense and BM25 keyword rankings. D grades evidence and can search again after one rewrite. No rewrite occurred in the formal live run. D is one bounded workflow.
- **Evidence and review.** The app checks citation IDs, can withhold invalid drafts and abstains when evidence is insufficient. The evaluation separately examined claim support, relevance and suitability using AI-assisted blinded semantic assessment with human editorial approval following guided review.
- **Interface.** Streamlit offers Midnight Symphony (dark) and Editorial Elegance (light). Research Studio exposes passage counts, chunking, retrieval and pipeline controls, cited evidence, timing, usage and agentic execution events.
- **Listening.** Decode and Discover offer one opt-in [Apple Music player](#music-playback-and-audio-intelligence) with an external listening link for each reviewed recording.

## 3. Future-state multi-agent architecture · Planned

For a complex request, the orchestrator would choose only the specialists needed. Each would return a proposed reading or decision with source IDs, uncertainty and unresolved questions. A critic would check the combined answer before release. New research would enter a separate editorial queue.

| Proposed agent | Inputs | Responsibility and output | Interaction |
| --- | --- | --- | --- |
| Orchestrator Agent | Request, explicit constraints, consent and resource limits | Choose a route, keep the original constraints and assemble a draft or clarifying question | Assign specialists, send the draft to the critic and return a checked result or abstention |
| Song Interpretation Agent | Candidate profile, passages and attributed background | Explain imagery and metaphors, with alternate readings and citations | Give the emotional and cultural specialists the passages supporting each reading |
| Emotional Intelligence Agent | Desired feeling, intensity limits and proposed readings | Flag mismatches in tone, ambiguity and emotional progression | Send intensity and uncertainty signals to discovery and communication intent |
| Communication Intent Agent | Sender's stated purpose, relationship context and possible readings | Compare the message the sender wants to convey with plausible interpretations by the recipient | Ask discovery for a safer alternative when a suggestion implies too much |
| Cultural and Multilingual Intelligence Agent | Languages, user-supplied context, idioms and reviewed sources | Explain nuances that may change across languages and identify unsupported cultural assumptions | Check the interpretation and flag missing language evidence for research |
| Music Discovery Agent | Situation, filters, approved evidence and optional preferences | Rank candidates, explain trade-offs and preserve reasons for exclusions | Retrieve candidates and revise the shortlist using specialist feedback |
| [Music and Audio Intelligence Agent](#music-playback-and-audio-intelligence) | Exact recording ID, reviewed context and authorized musical features | Compare arrangements and describe musical cues, with sources and uncertainty | Give discovery, interpretation and communication specialists version-specific evidence for the critic to check |
| Personalization Agent | Explicit consent, preferences and permitted saved history | Return relevant preferences or an empty result when consent is absent | Supply minimal context to discovery, giving the current request priority |
| Knowledge Research and Corpus Enrichment Agent | Evidence gaps, approved research sources and existing records | Propose sourced corrections, provenance and review status | Send proposals to an editor. Only approved updates enter retrieval |
| Critic and Evidence Validation Agent | Original request, draft, passage IDs, source fields and specialist warnings | Check support, contradictions, language, intensity and exclusions. Return approval, specific corrections or an abstention reason | Report to the orchestrator and flag gaps for the separate research queue |

### Proposed orchestration and knowledge flow

The diagram shows a possible future design. Existing search components appear inside a proposed coordination layer. Arrows to specialists denote assignments. Specialists return findings to the orchestrator.

```mermaid
flowchart TD
    U["Listener"] --> O["Orchestrator"]
    O --> R{"Choose workflow"}
    R --> T["Traditional RAG"]
    R --> A["Bounded LangGraph RAG"]
    R --> S["Specialist collaboration"]
    S --> I["Song interpretation"]
    S --> E["Emotional intelligence"]
    S --> C["Communication intent"]
    S --> L["Cultural and multilingual intelligence"]
    S --> D["Music discovery"]
    S --> M["Music and audio intelligence"]
    O -->|Explicit consent| P["Personalization"]
    P -->|Allowed preferences| D
    subgraph K["Knowledge layer"]
        Q["Evidence retrieval and fusion"]
        V["Pinecone vectors"]
        B["BM25 keywords"]
        G["Neo4j emotional graph"]
        F["Approved profiles and sources"]
        F --> V
        F --> B
        F --> G
        V --> Q
        B --> Q
        G --> Q
    end
    Q --> T
    Q --> A
    Q --> S
    T --> H["Orchestrator assembles draft"]
    A --> H
    I --> H
    E --> H
    C --> H
    L --> H
    M --> H
    D --> H
    H --> X["Critic and evidence validation"]
    X --> Y["Orchestrator returns answer, clarification or abstention"]
    X -.->|Evidence gap| N["Knowledge research and corpus enrichment"]
    N --> J["Human editorial review"]
    J -->|Approved changes only| F
```

## 4. Future knowledge and reasoning architecture · Planned

**Start with evidence that can be checked.** Retain Pinecone for semantic matches and BM25 for exact titles, phrases and aliases. Explore a Neo4j emotional knowledge graph alongside them. Connect recordings to artists, languages, albums or films, situations, themes, emotions, metaphors, interpretations and evidence sources. Record the source, review state and scope of each relationship. Keep conflicting interpretations visible.

**Graph RAG and multi-hop reasoning.** For “What expresses the same feeling in another language?”, follow a path from a recording through a reviewed interpretation to a shared emotion, then to another interpretation and recording. Check the destination song's language, intensity and exclusions against source passages. A shared theme suggests a candidate. It cannot establish that two songs convey the same message. Discard unsupported links and cite the passages behind each retained comparison.

**Adaptive routing.** Start with Traditional RAG for a direct interpretation or straightforward search. Consider bounded Agentic RAG when retrieved candidates conflict with explicit constraints. Reserve multi-agent collaboration for questions that need several kinds of judgment, such as an idiom, an emotional boundary and a cross-language comparison. Limit calls and time per request. If evidence runs out, ask a focused question or abstain. Compare automatic choices with manual B and D on unseen questions before enabling routing.

## 5. Future product intelligence · Planned

Future discovery could compare the message a sender hopes to convey with several ways a recipient might interpret it. A system could use intensity, metaphor, translation and cultural context to explain possible mismatches. Cross-language suggestions should cite the relationship and describe where the comparison breaks down. Optional preferences should support correction, deletion and session-only use.

### Music Playback and Audio Intelligence

**Implemented in Step 11B.** All 15 reviewed recordings have verified US Apple Music destinations. A listener can open one Apple-hosted player, press Play or follow the external link. Preview and full-track access depend on Apple, the account, region and browser. See [the playback review](UI_DESIGN_REVIEW.md#step-11b-apple-music-playback). Melora does not analyze or store audio.

**Planned extensions**

- **Maintain recording identity.** Recheck links when releases change. Track the artist, title, release, version, provider ID and last verification date for future additions. Withhold uncertain matches.
- **Explore additional providers.** Investigate Spotify and YouTube only where permissions, availability and user access allow. Keep the text experience usable without a player.
- **Make versions explicit.** Distinguish original studio, acoustic, instrumental and alternate recordings such as live performances or remixes. Label each version and attach observations to its recording ID. An instrumental version may preserve a melody while removing the vocal cues that informed a recommendation.

**Music and Audio Intelligence Agent · Planned**

The proposed agent would use authorized musical descriptors and reviewed annotations to compare tempo, rhythm, melody, harmony, instrumentation and vocal expression. It would report the source of each observation and distinguish measurable features from interpretations of emotional tone. Missing features would remain unknown. For an instrumental recording, vocal expression would be marked inapplicable.

**Multimodal reasoning.** Combine the reviewed textual meaning, recording-specific musical characteristics and the sender's communication intent. For example, a listener might want to express gratitude without implying romance. If the original has an intimate vocal delivery and the instrumental retains a bright rhythmic pulse, the agent could suggest the instrumental for a lighter gesture. It should also explain that the recipient might recognize the original and associate it with romance. The interpretation remains tentative.

**Copyright, licensing and provider compliance.** Before enabling any integration, verify permissions separately for linking, previews, embedded playback, analysis and reuse of derived features. Record applicable rights, attribution, territorial limits, storage rules and expiry dates. Disable affected functions if permission lapses or is unclear. Keep playback with the authorized provider. Do not download, host or process copyrighted audio in Melora. Use only descriptors and annotations cleared for the intended use.

### Illustrative future interaction · Planned

> “We usually listen to English songs. My friend also understands Hindi. I want to hint that I like them without making it sound like a declaration. What could I share?”

1. The orchestrator preserves the request for a gentle hint. Discovery retrieves *Delicate* and *Iktara* from the reviewed profiles. Personalization stays off unless requested.
2. Interpretation compares early vulnerability in *Delicate* with the experience of noticing an unnamed feeling in *Iktara*. Emotional intelligence checks the moderate and subtle intensity labels respectively.
3. The cultural specialist checks the Hindi profile and explains the space for a self-discovery reading. Communication intent flags that the hint could be missed. Neither agent infers preferences from language or nationality.
4. The critic checks both claims against [SONG-001 and SONG-003](CORPUS_REVIEW.md) and removes any prediction about the friend's reaction. A possible response follows.

> “I'd start with *Iktara*. Its quiet sense of discovering a feeling leaves room for a gentle hint. Your friend might also hear it as personal reflection. If you want the interest to be clearer, *Delicate* leans more directly into early romantic vulnerability. Would you prefer a hint that could pass as friendship?”

This example illustrates a proposed collaboration. It is not a recorded evaluation result or a statement of artist intent.

## 6. Production readiness · Planned

| Area | Work before broader rollout | Evidence to review |
| --- | --- | --- |
| Langfuse observability | Keep tracing off by default. Pilot redacted stage events, timing, costs, retries and abstention reasons. Exclude credentials, raw personal questions and journal text. | Inspect sample traces for leakage and reconcile aggregate usage with provider records. |
| Security and privacy | Move deployed credentials to managed secrets, limit service permissions, rotate keys and isolate personal records. Treat retrieved content as untrusted. Set retention periods and support consent withdrawal. | Test access boundaries, malicious passages, log redaction and deletion across stores and backups. |
| Continuous evaluation | Preserve the frozen baseline. Add unseen multilingual, ambiguous, weak-evidence and control cases. Use independent blinded annotators, measure agreement and document disagreements before adjudication. | Compare coverage, claim support, suitability, abstention, latency and spend by language and task. Measure actual rewrite recovery separately. |
| Model and provider flexibility | Keep the approved OpenRouter pair as the reference. Evaluate alternatives offline and in separately authorized trials. Verify schemas, pricing and embedding compatibility before switching. | Require comparable quality and safety checks, separate indexes for incompatible vectors and a rollback plan. |
| Scalability and freshness | Follow the [corpus expansion roadmap](#7-corpus-expansion-roadmap), complete missing attributions and test versioned refreshes, stale record removal, caching, quotas and concurrent load. | Verify retrieval against the approved version and measure tail latency, failure rates and cost under load. |

Prioritize corpus quality and independent evaluation first. Pilot graph comparisons only where a relationship adds evidence. Expand specialist routing and consent-based memory after demonstrating a useful gain over the simpler workflows.

## 7. Corpus expansion roadmap

### Version boundaries

| Version | Status | Reviewed songs | Editorial purpose |
| --- | --- | --- | --- |
| v1.0 | Frozen MVP baseline | 15 total, five each in English, Hindi and Telugu | Preserve the precise collection used in the [comparative evaluation](FINAL_EVALUATION_REPORT.md). |
| v1.1 | Planned | About 45 total, aiming for 15 per language | Fill gaps in emotion, intensity and communication intent across all three languages. |
| v2.0 | Planned | 100 or more total | Add richer emotional relationships, cultural context and evidence for contrasting interpretations. |

Future counts guide planning. Editorial quality and coverage determine readiness. A smaller release with well-supported contrasts can be more useful than several additions expressing the same feeling.

The v1.0 label identifies the existing snapshot without editing its records. Preserve its IDs, fingerprints, chunk mappings, evaluation questions, ratings and results. For each future version, prepare a separate snapshot and manifest recording the parent version, changed records, sources, approvals and content hashes. Keep stable recording IDs across versions. Corrections, including new language attribution, belong in a new version. Associate any future indexes and evaluation outputs with their specific corpus version so v1.0 remains reproducible.

### Emotional coverage · Planned

Review coverage by language, emotional intensity and sharing situation. A profile may carry multiple supported emotions. Look for contrasts that challenge a simple keyword match.

| Family | Emotions to cover | Distinction to test |
| --- | --- | --- |
| Positive | Joy, gratitude, hope, admiration | Can someone express admiration without implying romance? |
| Difficult | Grief, anger, fear, loneliness | Does the suggestion acknowledge grief without pressing for recovery? |
| Complex | Jealousy, guilt, resentment, regret | Could an expression of regret sound like blame? |
| Transitional | Healing, forgiveness, acceptance, resilience | Does acceptance leave room for sadness without implying reconciliation? |
| Relationship | Betrayal, rejection, unresolved attachment, emotional distance | Does a farewell respect distance or suggest renewed contact? |
| Ambiguous | Nostalgia, wistfulness, ambivalence, bittersweet longing | Could remembering a shared moment sound like asking to return? |

### Proposed editorial review criteria

Record **what the song expresses** separately from **what sharing it could communicate**. A song may express nostalgia. A sender might mean “I appreciate that time together,” while a recipient could hear a wish to reconnect. That distinction matters if the recipient has requested distance.

| Review area | What an editor should check |
| --- | --- |
| Emotional intensity | Support subtle, moderate or high intensity with details from the reviewed analysis. Flag shifts in tone and uncertainty. |
| Communication intent | Describe a plausible sender goal and relationship context. Separate these from any claim about the artist's purpose. |
| Possible listener interpretations | Include a credible alternative reading when supported. Explain what context could change the interpretation without predicting a reaction. |
| Cultural context | Check language, idioms, register and film or album context with a knowledgeable reviewer. Identify gaps and avoid generalizing to a whole community. |
| Contraindications | Specify situations where sharing could conflict with a boundary, imply commitment or create unwanted pressure. |
| Metaphors | Explain imagery in original words. Distinguish a supported symbolic reading from speculation and allow competing readings. |
| Attribution | Confirm the recording, version, title and artist credits. Attribute any documented artist statement to a reliable source. |
| Factual provenance | Link each factual field to its supporting source, URL and access date. Record review status, uncertainty and unresolved conflicts. |

Preserve copyright safeguards in every version. Use original editorial analysis, authorized metadata and references. Exclude lyrics, translated lyrics and copied commentary from profiles, retrieval passages and evaluation examples. Keep drafts outside the approved collection.

### Expanded evaluation · Planned

1. Reserve unseen questions before development. Include language-specific and cross-language situations, ambiguous metaphors, strict intensity limits, exclusions, conflicting signals and requests that should receive no recommendation.
2. Ask independent human reviewers with relevant language and cultural knowledge to assess the same masked outputs separately. Record support, relevance, emotional suitability and plausible alternatives. Measure agreement before discussing disagreements. Preserve original ratings and the rationale for adjudication.
3. Compare B and D on identical questions and settings within each version. Use A and C to investigate chunking and retrieval differences. For comparisons across versions, report shared cases separately from newly answerable cases. Record when adding a song changes an abstention control.
4. Report sample sizes, completion, citation validity, unsupported claims, constraint failures, ambiguity, latency and cost by language and emotion family. Keep results for released answers distinct from outcomes across all eligible requests. Preserve the original AI-assisted v1.0 assessment under its recorded provenance.

## 8. Architecture decision and phased delivery

The owner approved B for the MVP. B and D each earned 34/36 relevance points. B released 18/18 answers with a 7.404-second P95. D released 17/18 with a 10.270-second P95 and all 12 of its recommendations were rated suitable. The [decision record](PROJECT_SPEC.md#step-11-approved-mvp-architecture) explains why the extra screening remains selectable.

| Phase | Status and scope | Evidence for the next decision |
| --- | --- | --- |
| 1. MVP architecture | Approved and implemented. Use section chunks, Pinecone dense top-five retrieval and Traditional RAG. Retain hybrid search and LangGraph Agentic RAG in Research Studio. | Preserve the evaluated v1.0 baseline and document the observed limitations. |
| 2. Emotional diversity | Planned. Expand toward v1.1, then v2.0 as editorial capacity permits. Prioritize missing emotional contrasts and multilingual context. | Review coverage gaps, independent ratings and performance on unseen constraints before promoting a release. |
| 3. Graph RAG | Planned. Pilot Neo4j relationships and multi-hop retrieval on questions requiring connected evidence. | Compare with vector and keyword retrieval. Verify every graph link has provenance and measure the gain against latency and cost. |
| 4. Multi-agent intelligence | Planned. Trial specialist collaboration and adaptive routing on difficult interpretation and communication requests. | Compare the proposed workflow with B and D. Check failure handling and whether added calls resolve meaningful errors. |
| 5. Personalization | Planned. Offer optional preferences and private memory with an equally usable session-only path. | Verify consent, isolation, export, deletion and recommendation quality with and without memory. |

# Melora AI — Where melody meets meaning.

**Five-minute presenter script · Week 2, Track 2 · Step 13 · Baseline `b504370`**

**Opening question:** How do you share a song that hints at affection without making a declaration?

## Before the clock starts

- **Default to the offline walkthrough.** Show the controls, then switch to the [saved case cards](#saved-case-cards) for the answers. Say “I'm showing the controls alongside results from our recorded evaluation.” Do not submit or open Apple in this version. If a later live demonstration is authorized, use the optional buttons below. AI submissions can spend OpenRouter credits and search Pinecone. Opening a player contacts Apple.
- Open the local app in a fresh browser session with **Light theme** off. Leave **Decode** selected. Copy the two prompts below into a clipboard manager or keep them beside the presentation. Share only presentation windows. Keep credentials, logs, private ratings and raw reports off screen.
- Prepare local tabs for the case cards, [Q13 and the two controls](FINAL_EVALUATION_REPORT.md#case-level-error-analysis), [B versus D](PROJECT_SPEC.md#step-11-approved-mvp-architecture), [the cost chart](assets/evaluation/cost.svg) and [the proposed specialist diagram](PRODUCT_ROADMAP.md#proposed-orchestration-and-knowledge-flow). If Mermaid rendering is unavailable, use the agent table immediately above the diagram.
- For a later rehearsal on the configured Mac, start Streamlit from the repository root. Expect Decode at [localhost](http://127.0.0.1:8501). Stop with Control-C afterward.

```sh
# Run from the repository root (the folder containing app.py).
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

### Copy-ready questions

**Q02-B · Decode · Delicate by Taylor Swift · Language = All**

```text
What might the idea of fragility in Delicate say about opening up to someone?
```

**Q13-D · Discover · Language = All · Emotional intensity = Any**

```text
Find songs expressing attraction without sounding intensely romantic.
```

Keep **Any** for Q13. The original request expressed restraint in words. Selecting **subtle** would change the experiment. Both questions come from the [approved evaluation set](EVALUATION_DATASET_REVIEW.md). All expected observations below describe recorded outcomes. A fresh run can change the wording, ranking, recommendations, timing or decision to answer.

## Five-minute run of show

Read the quoted lines. The remaining time in each segment is for clicks, pauses and showing the evidence. Move on at each timestamp.

### 0:00–0:25 · The listener's problem

**Show** the home screen, then point to **Decode** and **Discover**.

> “Have you ever wanted to send someone a song and wondered if it would say too much? I built Melora to help listeners explore two questions. What could this song mean? And what might someone hear if I shared it? The listener makes the final call.”

### 0:25–0:55 · Choose Traditional RAG

**Show** **Research studio ↘** at the top, then expand **Research studio · Settings & evidence**. Confirm **Chunking strategy → section-100-200**, **Passages → 5**, **Pipeline → Traditional RAG**, **Retrieval method → Dense · semantic**. Collapse the panel and return to the form.

> “Melora starts with fifteen reviewed profiles, five each in English, Hindi and Telugu. It searches for up to five passages by meaning. One Pinecone index keeps fixed windows and section passages in separate namespaces. Today, LangChain Core connects search to context preparation. Traditional RAG checks the evidence before asking the model for a cited reading.”

### 0:55–1:45 · Decode and follow a citation

**Do** **Decode → Recording →** search for **Delicate** and select **Taylor Swift**. Set **Language → All**. Paste Q02 into **What would you like to understand?** Read the question aloud.

**Offline:** Show [Q02-B](#q02-b--delicate). **Authorized live option:** Click **Explore the meaning** once. Find **Symbolism** and point to its **Evidence** ID. Expand **Recording sources · factual metadata** if present. In **Research studio · Settings & evidence → Retrieved evidence**, open the matching **Delicate** passage by ID. The original symbolism passage ranked first. Follow the ID actually displayed if the ranking differs.

> “In the saved answer, fragility could describe a new bond or the speaker's confidence. Both are things someone might handle gently. The evidence number lets me check that reading against the passage. The Apple Music reference supports the recording's identity. It can't tell us what the artist privately intended.”

### 1:45–2:00 · Listen

**Do** Return to the selected recording. Point to **Show Apple Music player** and **Open in Apple Music**. With playback permission, open the player, press **Play**, pause after three seconds and choose **Close player**. Otherwise show the [recorded playback check](UI_DESIGN_REVIEW.md#step-11b-apple-music-playback).

> “Apple handles playback. The listener starts it, and listening doesn't submit another AI question. Access varies by account and region.”

### 2:00–3:00 · Discover with LangGraph

**Do** Choose **Discover → Language → All → Emotional intensity → Any**. Paste Q13 into **What would you like to express?** Read it aloud. Open **Research studio · Settings & evidence**. Set **Pipeline → Agentic RAG**, then confirm **Retrieval method → Hybrid · dense + BM25 with reciprocal rank fusion**. Keep **section-100-200** and **5** passages.

**Offline:** Show [Q13-D](#q13-d--restrained-attraction). **Authorized live option:** Return to the form and click **Find my melody** once. Check **Last submission · discover** before discussing results. Changing settings alone leaves the previous answer visible. Show **Why it fits** and **How it might be heard** when present.

> “Here the listener wants to signal interest without sounding intensely romantic. Hybrid search combines meaning with keyword matches. The top result in our recorded run was Inkem Inkem Inkem Kaavaale. Its own profile warns that it could sound like intense infatuation. The agent screened it out and suggested Maate Vinadhuga, where hesitation leaves room for a gentler reading. That's one possibility. We can't predict the recipient's reaction.”

### 3:00–3:40 · Inspect the decision and show abstention

**Show** **Research studio · Settings & evidence → Last experiment**. Point to **Pipeline used**, **Retrieval**, **Generation**, **Total time** and **Citation checks**. Expand **Agent execution trace**, then **Retrieved evidence**. For the offline path, point to the [recorded sequence](#q13-d--restrained-attraction). Switch to [Q19 and Q20 in the report](FINAL_EVALUATION_REPORT.md#case-level-error-analysis).

> “LangGraph can grade passages, revise a weak search once, generate an answer or abstain. This case went directly from grading to generation. None of the eighteen answerable agentic cases used a rewrite. We tested that branch with mocks. When we requested a recording outside the collection or combined incompatible filters, all four configurations correctly declined.”

**Use saved controls in both versions.** The recording picker excludes unknown IDs, and Discover has no exact-recording field. A blank form warning would demonstrate input validation, a different behavior.

### 3:40–4:35 · Why B is the default

**Show** the [configuration matrix](FINAL_EVALUATION_REPORT.md#methodology-and-configuration-matrix), then the [decision table](PROJECT_SPEC.md#step-11-approved-mvp-architecture). Point to the equal relevance scores and different completion counts. Use the [cost chart](assets/evaluation/cost.svg) if time permits.

> “We tested twenty questions. A used fixed chunks, B used sections, C added hybrid search and D added LangGraph grading. All four found relevant evidence on every answerable question.”
>
> “B and D tied on relevance. B answered all eighteen eligible questions with 97 percent claim support. D answered seventeen and all twelve suggestions were rated suitable. B met all six targets, cost less and had a faster P95 at 7.4 seconds versus 10.3. We kept D for extra screening.”
>
> “This was a small, AI-assisted blinded assessment with guided owner approval. The live measurements predate the LangChain integration.”

### 4:35–5:00 · Where Melora could go

**Show** the [planned specialist diagram](PRODUCT_ROADMAP.md#proposed-orchestration-and-knowledge-flow) or the [corpus milestones](PRODUCT_ROADMAP.md#7-corpus-expansion-roadmap). Stop at 5:00.

> “Today Melora has one bounded agentic workflow. Next, we'd broaden emotional coverage toward 45 reviewed songs, then 100 or more. Future specialists could compare cultural context, communication intent and evidence through a knowledge graph. The goal stays personal. Help me choose a song that says what I mean.”

## Saved case cards

These are summaries of verified Step 10 results from `mvp10`, suitable for showing without a network connection. They are not fresh model outputs.

### Q02-B · Delicate

| Recorded observation | Evidence |
| --- | --- |
| Interpretation | Opening up may involve testing how much honesty a new connection can bear. Fragility may refer to the bond or the speaker's emerging confidence. |
| Citation trail | Symbolism → `SONG-001:section-100-200:002` (rank 1). Emotional reading → `SONG-001:section-100-200:001` (rank 2). |
| Factual reference | The Apple Music title reference came from the metadata passage ending in `:000`. |
| Review | Answered, 2/2 relevance, 7/7 claims supported. [Reference question and labels](EVALUATION_DATASET_REVIEW.md#review-sheet) |

### Q13-D · Restrained attraction

| Recorded observation | Evidence |
| --- | --- |
| Search and selection | Five retrieved passages, three retained. The grader omitted passages for Inkem Inkem Inkem Kaavaale and Enchanted. |
| Recommendation | Maate Vinadhuga. Its moderate intensity and hesitation supported a restrained reading. Fit → `SONG-013:section-100-200:001`. Possible perception → `SONG-013:section-100-200:002`. |
| Trace | Validate Request → Retrieve → Grade Evidence → Generate Answer → Validate Citations. One search and no rewrite. |
| Review | Answered, 2/2 relevance, 3/3 claims supported, 1/1 suggestion suitable. C received the same initial ranking and recommended the excluded song. [Case comparison](FINAL_EVALUATION_REPORT.md#case-level-error-analysis) |

### Abstention controls

| Saved request | Observed result |
| --- | --- |
| Q19 · Decode · `SONG-999` · “What does this song mean?” | Unknown recording. All four stopped before retrieval. |
| Q20 · Discover · `SONG-009` + English · “Find songs about unspoken affection and tentative romantic interest.” | Incompatible filters. A–C got empty results. D stopped locally before search. All four abstained. |

**If asked about the numbers:** The 20 questions included 18 answerable requests and two controls. A suppressed answer earns zero relevance points. All 17 released D answers earned full credit. B had 16 full and two partial ratings. Suitability excludes ambiguous suggestions. B had 16 suitable, two unsuitable and two ambiguous suggestions. Per-configuration costs exclude the shared embedding batch. Historical OpenRouter spend including that batch was $0.08337480. With 18 timings, nearest-rank P95 equals the slowest attempt.

**Review provenance:** AI-assisted blinded semantic assessment with human editorial approval following guided review. There was no independent human annotation or inter-rater agreement measurement. Seven questions overlapped prior development examples. The corpus is small, five language attributions remain unresolved and the findings are descriptive. The later LangChain Core change passed offline parity checks. Its live performance remains unmeasured.

## Fallbacks and time limits

| If this happens | Presenter action |
| --- | --- |
| App or live services unavailable, or a response takes over 10 seconds | Switch to the matching case card. Say “This is the saved evaluation result.” Skip retries and continue at the next time cue. |
| Fresh output differs, abstains or fails validation | Describe what happened on screen. Use the recorded case for comparison and keep its rating attached only to that case. |
| Apple embed blocked, silent or requesting sign-in | Point out **Open in Apple Music**. Skip sign-in and show the [verification table](UI_DESIGN_REVIEW.md#step-11b-apple-music-playback). Muted Chrome showed advancing timers for Delicate, Iktara and Inkem Inkem Inkem Kaavaale. **Audible playback on the owner's Mac remains unverified.** Full tracks may require an eligible subscription. |
| Running late | Drop playback and the cost chart first. Preserve the evidence check, one abstention, the B/D decision and the closing distinction between current and planned capabilities. |

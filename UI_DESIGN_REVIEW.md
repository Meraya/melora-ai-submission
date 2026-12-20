# Melora AI · Interface review

## Step 7B · Dual themes

Baseline commit `0405ff9` had a working Streamlit form with advanced settings and a checked report. The main usability issue was that choosing a task, reading a song interpretation and inspecting retrieval details competed for attention. The new layout puts the question first, gives each recording its own card and keeps technical details in an expandable Research studio.

## Visual direction

| Theme | Canvas | Card | Main text | Accent | Highlight |
| --- | --- | --- | --- | --- | --- |
| Midnight Symphony (default) | #14101D | #21182C | #F6F1EA | #BCA0DF | #D5B998 |
| Editorial Elegance | #F8F5EF | #FFFCF7 | #2D2030 | #67465F | #795633 |

The original waveform mark echoes the grooves of the vinyl record in the hero. Both SVGs load locally. Deep plum, lavender and champagne give way to warm ivory, muted plum and bronze in light mode. Georgia with a Times fallback gives headlines and the first supported claim an editorial emphasis. System sans serif keeps controls, citations and measurements readable. No external fonts or image services are required.

## Interaction and evidence

- **Decode** pairs a searchable recording list with language and editable questions about meaning, symbolism, sharing or an alternative interpretation.
- **Discover** provides language and intensity filters plus eight editable starting points. Choosing a prompt replaces the text in that workspace. Only the primary action submits to the service.
- **Light theme** switches the local CSS palette and artwork. Keyed native widgets keep separate drafts per mode. The most recent report stays visible with its original mode and status. A new session can reset this state. Individual controls allow Streamlit to save edits during reruns. A batched form holds edits in the browser until submission, which risks losing them on an outside toggle.
- **Results** follow the service order. Each recording shows its credits and provenance. Claims retain their evidence IDs. Factual metadata links, warnings and partial evidence remain distinct. Intensity appears only when explicitly present in an included passage for that song.
- **Research studio** keeps settings for the next request separate from the previous experiment. Expand a ranked passage to inspect its text, source fields and omissions. Cosine similarity indicates how close a passage is to the question. It cannot establish that an interpretation is true. Timings, token counts, cost, cache state and citation checks are available for review.

The presentation module reads the existing report so designers can change hierarchy and styling without altering how evidence is selected or claims are checked. No retrieval logic, prompts, validation, corpus, index records or experimental results changed.

## Verification

The full offline suite passed **157 tests**, including seven new cases. Tests cover drafts, mode and theme changes, prompt shortcuts, filters, submission counts, service failures, partial results, ordering and evidence. Chrome retained an in-progress text edit through both theme switches. Recorded Step 7 answers supplied result screenshots. Step 7B used zero embedding or generation calls, zero Pinecone writes and **$0.00** in additional API spend.

Chrome checks covered 1440 × 900 desktop, 1280 × 800 laptop and 390 × 844 mobile-width layouts. The narrow layout stacks fields, wraps ideas and retains both mode choices. No horizontal page overflow was observed at those sizes. The mobile check used a resized browser viewport. Physical devices, screen readers and other browsers were not tested.

Visible labels, focus outlines and a check mark alongside the selected mode supplement color. Decorative images have empty alternative text. Browser review caught missing SVG artwork and dark backgrounds in light mode dropdowns and expanded headings. Streamlit controls still use the native base theme for some details, including the toggle track. CSS depends on Streamlit's rendered markup and browser support for `:has()`. Recheck after upgrades. This was a targeted accessibility review.

### Local screenshots

These files are ignored by Git. Result screens show previously recorded data, including historical costs.

| View | Midnight Symphony | Editorial Elegance |
| --- | --- | --- |
| Desktop Decode | `.cache/ui-review/dark-decode.png` | `.cache/ui-review/light-decode.png` |
| Laptop Discover | `.cache/ui-review/dark-discover.png` | `.cache/ui-review/light-discover.png` |
| Mobile Decode / Discover | `.cache/ui-review/mobile-dark.png` | `.cache/ui-review/mobile-light.png` |
| Decode / Discover results | `.cache/ui-review/decode-result.png` | `.cache/ui-review/discover-result.png` |
| Research studio | `.cache/ui-review/research.png` | `.cache/ui-review/research-light.png` |

Additional light views are `.cache/ui-review/dropdown.png` and `.cache/ui-review/mobile-result.png`.

## Files and reproduction

Updated `app.py`, `.streamlit/config.toml`, `tests/test_rag.py`, `README.md` and `PROJECT_SPEC.md`. Added `assets/branding/melora-mark.svg`, `assets/branding/soundwave.svg`, `assets/styles/melora.css`, `src/melora/ui/__init__.py`, `src/melora/ui/presentation.py`, `tests/test_ui.py` and this review.

Use the configured local environment. Start the server only if port 8518 is free.

```sh
# Run from the repository root (the folder containing app.py).
source .venv/bin/activate
python -m pytest -q
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8518
```

The Step 7B suite had 157 tests. Expect a local URL at http://127.0.0.1:8518. The application opens in Decode. Valid submissions can consume live credits. Use the tests and saved screenshots for offline review.

## Step 11B Apple Music playback

**Interaction.** Decode offers listening as soon as a recording is selected. Discover places the controls beside the recommendation. The selected Decode recording uses one control group even when it also appears in the last result. Selecting another player replaces the current iframe. Closing it, switching experiences or changing the Decode selection clears the active player. A new Discover submission also closes the old player. Apple receives a browser request only when the listener opens a player or follows a link.

The local controls use Midnight Symphony and Editorial Elegance colors. Apple owns the contents of the frame and rendered its own light appearance in both tested themes. Each [Streamlit iframe](https://docs.streamlit.io/develop/api-reference/text/st.iframe) has an accessible title. The external link remains available before and after opening the player. Unverified recordings get a message without a player or link.

**Browser verification.** In an isolated, signed-out, muted headless Chrome session on macOS, all 15 US catalog references resolved to the expected song pages. All 15 Apple frames exposed the matching recording and a Play button in Chrome's accessibility tree. The Streamlit preview used synthetic Discover results and a blocked AI submission handler. Opening the three sampled players did not start playback. After pressing Play, Chrome reported an unpaused media element, advancing time and an Apple Pause control.

| Recording | Language | Experience and theme | Two elapsed-time samples |
| --- | --- | --- | --- |
| Delicate · 1440934254 | English | Decode · Midnight Symphony | 1.55 → 4.56 s |
| Iktara · 327458459 | Hindi | Discover · Editorial Elegance | 1.82 → 4.83 s |
| Inkem Inkem Inkem Kaavaale · 1440643298 | Telugu | Decode · Midnight Symphony | 1.70 → 4.70 s |

[Apple's player documentation](https://artists.apple.com/support/1117-apple-music-marketing-tools) describes 30-second previews for signed-out listeners. These three media elements reported approximately 90 seconds each. Only the first few seconds were tested. Melora promises no fixed duration. Full tracks may require sign-in and an eligible Apple Music subscription. Audibility, subscriber playback, other browsers, other storefronts and physical mobile devices were not verified. Apple handles streaming directly. The test recorded timing and control state only.

**Offline coverage.** Run `.venv/bin/python -m pytest -q tests/test_playback.py` to check the ID mapping, unsafe and missing references, external fallback, theme changes, draft preservation, result switching and the one-player limit without loading Apple or calling AI services.

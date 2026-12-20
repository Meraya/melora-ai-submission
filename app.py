"""Melora's local UI. Only the primary action calls the RAG service."""
from base64 import b64encode
import re
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from melora.rag import ask, catalog
from melora.ui.playback import close_player, listen
from melora.ui.presentation import render_results, studio

IDEAS = {
    "Decode": {
        "Meaning": "What is the emotional meaning?",
        "Symbolism": "What does the symbolism suggest?",
        "Sharing": "What might sharing this song communicate?",
        "Another reading": "Is there another interpretation?",
    },
    "Discover": {x: x for x in ("Quiet affection", "Longing", "Nostalgia", "Healing",
                                "Self-discovery", "Hope", "Reconnection", "Emotional restraint")},
}


def inspire(key, text):
    st.session_state[key] = text


def header():
    assets = ROOT / "assets"

    styles = (assets / "styles/melora.css").read_text()
    palette = "light" if st.session_state.get("light", False) else "dark"
    # SVG image documents cannot inherit CSS variables from their parent page.
    block = re.search(r"/\* " + palette + r" \*/[^{]+\{([^}]+)", styles)[1]
    colors = dict(re.findall(r"--(\w+):\s*(#[0-9a-fA-F]+)", block))

    def art(name, style):
        svg = (assets / "branding" / name).read_text()
        for token in ("accent", "gold"):
            svg = svg.replace(f"var(--{token})", colors[token])
        svg = svg.replace("currentColor", colors["accent"])
        data = b64encode(svg.encode()).decode()
        return f'<img alt="" class="{style}" src="data:image/svg+xml;base64,{data}">'

    mark = art("melora-mark.svg", "mark")
    wave = art("soundwave.svg", "ribbon")
    with st.container(key="mast", horizontal=True, vertical_alignment="center"):
        st.html(f'<div class="brand">{mark}<span>Melora <b>AI</b></span></div>')
        st.html('<a class="studio-link" href="#research">Research studio ↘</a>', width="content")
        st.toggle("Light theme", key="light")
    st.html("<style>" + styles + "</style>")
    st.html(f'''<section class="hero {palette}">{wave}<div class="hero-copy">
      <div class="eyebrow">Some feelings are better expressed through music.</div>
      <h1>Where melody meets <em>meaning.</em></h1>
      <p>Explore the meaning behind a melody. Find a song that speaks for you.</p>
    </div></section>''')


def main(submit=ask):
    st.set_page_config(page_title="Melora AI", page_icon="♪", layout="wide")
    header()
    try:
        songs = catalog()
    except Exception:
        st.error("The approved song collection could not be loaded.")
        return

    def label(key):
        s = songs[key]
        return " · ".join(filter(None, (s.title, ", ".join(s.artists), s.album_or_film, s.language)))

    # Keep each mode's widgets alive across navigation, including unsent text.
    for key in list(st.session_state):
        if key.startswith("draft_") or key in ("retrieval", "agent_retrieval"):
            st.session_state[key] = st.session_state[key]
    mode = st.radio("Experience", ["Decode", "Discover"], key="experience", horizontal=True,
                    on_change=close_player,
                    captions=["Understand a song.", "Find your feeling."],
                    label_visibility="collapsed", width="stretch")
    decode = mode == "Decode"
    prefix = f"draft_{mode}_"
    question_key = prefix + "question"
    selected = intensity = None
    with st.container(key="desk", border=True):
        st.subheader("Behind the melody." if decode else "Find a melody for your feelings.")
        left, right = st.columns([3, 1] if decode else [1, 1])
        if decode:
            selected = left.selectbox("Recording", list(songs), format_func=label, index=None,
                                      placeholder="Search by title, artist or album", key=prefix+"record",
                                      on_change=close_player)
        language = (right if decode else left).selectbox(
            "Language", ["All", "English", "Hindi", "Telugu"], key=prefix+"language")
        if not decode:
            intensity = right.selectbox("Emotional intensity", ["Any", "subtle", "moderate", "high"],
                                        key=prefix+"intensity")
        if selected:
            listen(songs[selected])
        question = st.text_area(
            "What would you like to understand?" if decode else "What would you like to express?",
            placeholder="What might sharing this song imply?" if decode else
            "Describe what you feel, what you want to express, or the situation you are navigating.",
            height=94 if decode else 112, max_chars=600, key=question_key)
        with st.container(key="ideas", horizontal=True, gap="xsmall", vertical_alignment="center"):
            st.caption("Try a prompt", width="content")
            for name, text in IDEAS[mode].items():
                st.button(name, key=f"idea_{mode}_{name}", on_click=inspire, args=(question_key, text))
        with st.container(key="actions", horizontal=True, vertical_alignment="center"):
            st.caption("Submitting sends your question to OpenRouter and uses API credits.")
            submitted = st.button("Explore the meaning" if decode else "Find my melody",
                                  key="submit", type="primary", icon=":material/arrow_forward:",
                                  icon_position="right")
    st.caption("Melora currently explores 15 curated songs across English, Hindi and Telugu. "
               "Interpretations are AI-assisted editorial readings, not definitive statements of artist intent.")

    output = st.container(key="output")
    st.html('<div id="research"></div>')
    settings = st.expander("Research studio · Settings & evidence", icon=":material/tune:")
    with settings:
        st.caption("Settings apply to the next submission.")
        a, b = st.columns(2)
        strategy = a.selectbox("Chunking strategy", ["section-100-200", "fixed-150-30"], key="strategy")
        k = b.slider("Passages", 1, 10, 5, key="top_k")
        labels = {"dense": "Dense · semantic", "sparse": "BM25 · keywords",
                  "hybrid": "Hybrid · dense + BM25 with reciprocal rank fusion"}
        method_slot = st.empty()
        pipeline = st.selectbox("Pipeline", ["traditional", "agentic"], key="pipeline",
                                format_func=lambda name: name.title() + " RAG")
        adaptive = pipeline == "agentic"
        if adaptive:
            st.caption("Agentic RAG can use two searches and up to four model calls per submission.")
        retrieval = method_slot.selectbox("Retrieval method", list(labels), format_func=labels.get,
                                          index=2 if adaptive else 0,
                                          key="agent_retrieval" if adaptive else "retrieval")
    with output:
        if submitted:
            if decode and not selected:
                st.warning("Select a recording to explore its meaning.")
            elif not question.strip():
                st.warning("Enter a question or choose an inspiration above.")
            else:
                if not decode:
                    close_player()
                with st.spinner("Finding passages and checking citations…"):
                    st.session_state.latest = submit(dict(
                        mode=mode.lower(), question=question, song_id=selected,
                        language=None if language == "All" else language, strategy=strategy, top_k=k,
                        intensity=None if intensity == "Any" else intensity,
                        **({"pipeline": pipeline, "retrieval": retrieval} if adaptive else
                           {"retrieval": retrieval} if retrieval != "dense" else {})), live=True)
        if "latest" in st.session_state:
            render_results(st.session_state.latest, songs, selected)
    if "latest" in st.session_state:
        with settings:
            studio(st.session_state.latest)
    st.html('<footer class="signature">♫ &nbsp; Melora AI &nbsp; · &nbsp; Where melody meets meaning.</footer>')


if __name__ == "__main__":
    main()

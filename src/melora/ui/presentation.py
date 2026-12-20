"""Presentation only. Dynamic prose is escaped or rendered with native text."""
from html import escape
import re

import streamlit as st

from .playback import listen

LABELS = {"meaning": "Emotional reading", "themes": "Emotional themes", "symbolism": "Symbolism",
          "alternative": "Another interpretation", "sharing": "Sharing this song",
          "fit": "Why it fits", "perception": "How it might be heard",
          "caution": "When to take care", "intensity": "Emotional intensity"}


def render_results(report, catalog, selected=None):
    st.caption(f"Last submission · {report.mode or 'Melora'} · {report.status.replace('_', ' ')}")
    if method := report.metrics.get("retrieval"):
        st.caption(f"Retrieval used · {method}")
    if not report.songs:
        st.warning(report.summary)
        return
    if report.status == "partial_evidence":
        st.info("Only some aspects were supported by the retrieved passages.")
    for i, item in enumerate(report.songs):
        with st.container(key=f"reading_{i}", border=True):
            kind = "Recording" if report.mode == "decode" else f"Recommendation {i+1:02}"
            st.html(f'<div class="eyebrow">{kind}</div><h2 class="record">{escape(item.title)}</h2>')
            st.caption(" · ".join(filter(None, [", ".join(item.artists), item.album_or_film,
                                                item.language, item.provenance])))
            if item.song_id != selected:
                listen(catalog.get(item.song_id))
            for warning in item.warnings:
                st.warning(warning)
            for hit in report.retrieved:
                if hit.song_id == item.song_id and hit.chunk_id in report.included:
                    level = re.search(r"^Emotional intensity: (subtle|moderate|high)$", hit.passage, re.M)
                    if level:
                        st.caption(f"Editorial intensity · {level[1]} · {hit.chunk_id}")
                        break
            for j, claim in enumerate(item.claims):
                style = "lead" if j == 0 else "detail"
                st.html(f'<section class="claim {style}"><div class="eyebrow">{LABELS[claim.aspect]}</div>'
                        f'<p>{escape(claim.text)}</p></section>')
                st.caption("Evidence · " + " · ".join(claim.evidence))
            if item.factual_references:
                with st.expander("Recording sources · factual metadata"):
                    for ref in item.factual_references:
                        st.markdown(f"[{ref.title}]({ref.url}) · {ref.field} · {ref.chunk_id}")
    st.caption("Sharing a song cannot establish anyone’s private feelings or guarantee a reaction.")


def studio(report):
    m = report.metrics
    st.divider()
    st.subheader("Last experiment")
    st.caption("Pipeline used · " + m.get("pipeline", "traditional").title() + " RAG")
    if getattr(report, "trace", None):
        with st.expander("Agent execution trace"):
            for event in report.trace:
                label = event["stage"].replace("_", " ").title()
                target = event["route"].replace("_", " ").strip()
                st.write(f"{label} → {target} · {event['seconds'] * 1000:.1f} ms")
                st.json({k: v for k, v in event.items() if k not in {"stage", "route", "seconds"}})
    st.caption(" · ".join(str(m.get(k, "—")) for k in ("strategy", "model", "prompt")))
    cols = st.columns(3)
    for col, name, key in zip(cols, ["Retrieval", "Generation", "Total time"],
                              ["retrieval_s", "generation_s", "total_s"]):
        value = m.get(key)
        col.metric(name, f"{value:.3f} s" if value is not None else "—")
    cost = m.get("reported_usd")
    st.write(f"Tokens in / out · {m.get('input_tokens') or '—'} / {m.get('output_tokens') or '—'}")
    st.write("Provider cost · " + (f"${cost:.8f}" if cost is not None else "Not reported"))
    cache = (f"{m['cache_hits']} hits / {m['cache_misses']} misses" if "cache_hits" in m
             else {True: "Hit", False: "Miss"}.get(m.get("cache_hit"), "—"))
    st.write(f"Embedding cache · {cache}"
             f"   ·   Citation checks · {report.citations.replace('_',' ')}")
    st.caption("Citation checks verify references. A passage can still be misinterpreted.")
    st.subheader("Retrieved evidence")
    method = m.get("retrieval", "dense" if report.retrieved else None)
    if method:
        st.caption(f"Used {method} retrieval. Scores order passages and do not measure confidence.")
    for hit in report.retrieved:
        unit = {"dense": "cosine", "sparse": "BM25", "hybrid": "RRF"}[method]
        with st.expander(f"#{hit.rank} · {hit.title} · {unit} {hit.score:.6f}"):
            if method == "hybrid":
                for name, rank, score in (("Dense cosine", hit.dense_rank, hit.dense_score),
                                          ("BM25", hit.sparse_rank, hit.bm25_score)):
                    st.caption(f"{name} · #{rank} · {score:.6f}" if rank is not None
                               else f"{name} · outside candidate list")
            st.caption(f"{hit.chunk_id} · {hit.section} · {hit.interpretation_provenance}")
            st.text(hit.passage)
            st.caption("Source fields · " + (", ".join(hit.source_fields) or "Editorial passage"))
            for warning in hit.warnings:
                st.warning(warning)
            if hit.chunk_id in report.omitted:
                st.caption("Omitted · " + report.omitted[hit.chunk_id])
    with st.expander("Experiment details"):
        st.text("\n".join(f"{key} · {value}" for key, value in m.items()))

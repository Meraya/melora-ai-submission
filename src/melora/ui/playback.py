"""Opt-in Apple Music playback. Only the browser contacts Apple."""
import re

import streamlit as st

# US canonical song paths checked against the approved Apple catalog references.
# Never accept a player destination from generated claims or user input.
_RECORDINGS = {
    "SONG-001": "delicate/1440934254",
    "SONG-002": "enchanted/1440935841",
    "SONG-003": "iktara/327458459",
    "SONG-004": "agar-tum-saath-ho/1071074558",
    "SONG-005": "inkem-inkem-inkem-kaavaale-from-geetha-govindam/1440643298",
    "SONG-006": "someone-like-you/1544491998",
    "SONG-007": "fix-you/1123076826",
    "SONG-008": "roar/1440871461",
    "SONG-009": "tere-bina/264849919",
    "SONG-010": "channa-mereya/1169015785",
    "SONG-011": "ilahi/1070912815",
    "SONG-012": "samajavaragamana/1493907867",
    "SONG-013": "maate-vinadhuga/1441393541",
    "SONG-014": "kadalalle/1474048958",
    "SONG-015": "life-of-ram/1497600544",
}


def listening_links(profile):
    """Return only pinned destinations backed by a matching approved catalog ID."""
    if profile is None or profile.review_status != "approved":
        return None
    path = _RECORDINGS.get(profile.song_id, "")
    if not re.fullmatch(r"[a-z0-9-]+/[1-9][0-9]*", path):
        return None
    base = "https://music.apple.com/us/song/"
    short = base + path.split("/")[1]
    allowed = {short, short + "?l=en-US", base + path}
    if not any(s.source_type == "catalog" and str(s.url) in allowed for s in profile.sources):
        return None
    return base + path, "https://embed.music.apple.com/us/song/" + path


def close_player():
    st.session_state.pop("active_recording", None)


def _select(song_id):
    st.session_state.active_recording = song_id


def listen(profile):
    links = listening_links(profile)
    if not links:
        st.caption("No verified Apple Music link for this recording.")
        return
    external, embed = links
    active = st.session_state.get("active_recording") == profile.song_id
    with st.container(key="listen_" + profile.song_id):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.button("Close player" if active else "Show Apple Music player",
                      icon=":material/close:" if active else ":material/headphones:",
                      key="player_" + profile.song_id,
                      on_click=close_player if active else _select,
                      args=() if active else (profile.song_id,))
            st.link_button("Open in Apple Music", external, icon=":material/open_in_new:")
        if active:
            st.caption("Press play in Apple Music. Signed-out listeners may hear a "
                       "preview. Full tracks depend on sign-in, subscription, region and browser. "
                       "If the player is unavailable, use the link above.")
            st.iframe(embed, height=175, alt=f"Apple Music player for {profile.title}")

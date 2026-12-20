"""Offline Apple Music selection tests. AppTest never loads remote frames."""
from pathlib import Path
import sys
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from melora import rag
from melora.rag_models import Report
from melora.ui.playback import listening_links


def test_approved_catalog_links():
    songs = rag.catalog()
    assert len(songs) == 15
    ids = set()
    for song in songs.values():
        external, embed = listening_links(song)
        assert external.startswith("https://music.apple.com/us/song/")
        assert embed == external.replace("https://music.", "https://embed.music.")
        ident = embed.rsplit("/", 1)[1]
        assert ident.isdigit() and ident not in ids
        ids.add(ident)
        assert any(str(s.url).split("?")[0].endswith("/" + ident) for s in song.sources)
    assert listening_links(songs["SONG-003"])[1] == "https://embed.music.apple.com/us/song/iktara/327458459"


@pytest.mark.parametrize("url", [
    None, "", "javascript:alert(1)", "http://music.apple.com/us/song/1440934254",
    "https://music.apple.com.evil.example/us/song/1440934254",
    "https://music.apple.com@evil.example/us/song/1440934254",
    "https://music.apple.com/us/song/1440934254?autoplay=1",
    "https://music.apple.com/us/song/1440934254#redirect",
    "https://music.apple.com/us/song/327458459",
    "https://embed.music.apple.com/us/song/delicate/1440934254",
])
def test_missing_unsafe_and_mismatched_sources(url):
    profile = rag.catalog()["SONG-001"]
    source = next(s for s in profile.sources if s.source_type == "catalog")
    profile.sources = [] if url is None else [source.model_copy(update={"url": url})]
    assert listening_links(profile) is None
    assert listening_links(None) is None


@pytest.fixture
def player(monkeypatch):
    mock = Mock(side_effect=AssertionError("Playback must not call RAG"))
    monkeypatch.setattr(rag, "ask", mock)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=10).run()
    yield app
    mock.assert_not_called()
    assert not app.exception


def frames(app):
    return [f.proto.src for f in app.get("iframe")]


def test_decode_is_opt_in_with_external_fallback(player):
    app = player
    app.text_area[0].input("Keep my draft")
    app.selectbox(key="draft_Decode_record").select("SONG-001").run()
    assert not frames(app)
    url = "https://music.apple.com/us/song/delicate/1440934254"
    assert app.get("link_button")[0].proto.url == url
    app.button(key="player_SONG-001").click().run()
    assert frames(app) == ["https://embed.music.apple.com/us/song/delicate/1440934254"]
    assert app.get("link_button")[0].proto.url == url
    app.toggle[0].set_value(True).run()
    assert app.text_area[0].value == "Keep my draft" and len(frames(app)) == 1
    app.selectbox(key="draft_Decode_record").select("SONG-005").run()
    assert not frames(app)


def test_unverified_profile_disables_both_controls(player, monkeypatch):
    songs = rag.catalog()
    songs["SONG-001"].sources = []
    monkeypatch.setattr(rag, "catalog", lambda: songs)
    player.selectbox[0].select("SONG-001").run()
    assert not frames(player) and not player.get("link_button")
    assert any("No verified" in c.value for c in player.caption)


def test_discover_switch_and_close_preserve_report_without_ai(player):
    app = player
    app.radio[0].set_value("Discover").run()
    songs = rag.catalog()
    items = [dict(song_id=s.song_id, title=s.title, artists=s.artists, language=s.language,
                  album_or_film=s.album_or_film, provenance=None, warnings=[], claims=[],
                  factual_references=[]) for s in (songs["SONG-003"], songs["SONG-005"])]
    report = Report(mode="discover", status="answered", songs=items)
    app.session_state.latest = report
    app.text_area[0].input("Quiet joy").run()
    assert not frames(app)
    for item in report.songs:
        app.button(key="player_" + item.song_id).click().run()
        assert frames(app) == [listening_links(songs[item.song_id])[1]]
        assert len(app.get("link_button")) == 2
    app.button(key="player_SONG-005").click().run()
    assert not frames(app)
    assert app.text_area[0].value == "Quiet joy"
    assert app.session_state.latest == report

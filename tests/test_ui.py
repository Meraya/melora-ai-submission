"""Offline UI interactions. All response data here is synthetic."""
from pathlib import Path
import sys
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from melora import rag
from melora.rag_models import Report


@pytest.fixture
def ui(monkeypatch):
    mock = Mock(return_value=Report(status="insufficient_evidence", summary="No matching evidence."))
    monkeypatch.setattr(rag, "ask", mock)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=10).run()
    assert not app.exception
    return app, mock


def test_theme_navigation_preserves_drafts(ui):
    app, mock = ui
    assert app.toggle[0].value is False and app.radio[0].value == "Decode"
    app.selectbox[0].select("SONG-009")
    app.text_area[0].input("My question")
    app.toggle[0].set_value(True).run()
    assert app.text_area[0].value == "My question"
    assert app.selectbox[0].value == "SONG-009"
    app.radio[0].set_value("Discover").run()
    app.button(key="idea_Discover_Hope").click().run()
    assert app.text_area[0].value == "Hope" and app.toggle[0].value
    app.radio[0].set_value("Decode").run()
    assert app.text_area[0].value == "My question" and app.selectbox[0].value == "SONG-009"
    app.button(key="idea_Decode_Symbolism").click().run()
    assert app.text_area[0].value == "What does the symbolism suggest?"
    mock.assert_not_called()


def test_missing_input(ui):
    app, mock = ui
    app.button(key="submit").click().run()
    assert "recording" in app.warning[0].value
    app.selectbox[0].select("SONG-003")
    app.button(key="submit").click().run()
    assert "question" in app.warning[0].value
    mock.assert_not_called()


def test_discovery_filters_and_research(ui):
    app, mock = ui
    app.radio[0].set_value("Discover").run()
    app.selectbox[0].select("Telugu")
    app.selectbox[1].select("subtle")
    app.selectbox[2].select("fixed-150-30")
    app.slider[0].set_value(3)
    app.text_area[0].input("Time alone")
    app.button(key="submit").click().run()
    mock.assert_called_once_with(dict(mode="discover", song_id=None, language="Telugu",
        intensity="subtle", strategy="fixed-150-30", top_k=3, question="Time alone"), live=True)
    assert app.warning[0].value == "No matching evidence."
    assert any("Research studio" in e.label for e in app.expander)
    app.toggle[0].set_value(True).run().run()
    assert app.warning[0].value == "No matching evidence."
    mock.assert_called_once()


@pytest.mark.parametrize("status", ["validation_failed", "service_error", "out_of_corpus"])
def test_safe_messages(ui, status):
    app, mock = ui
    mock.return_value = Report(status=status, summary="Safe message")
    app.radio[0].set_value("Discover").run()
    app.text_area[0].input("Hope")
    app.button(key="submit").click().run()
    assert not app.exception and app.warning[0].value == "Safe message"


def test_recommendation_order_and_evidence(ui):
    app, mock = ui
    items = [dict(song_id=key, title=title, language="English", artists=["Fixture"],
                  album_or_film=None, provenance="ai_assisted_draft", warnings=["Review pending"],
                  claims=[dict(aspect="fit", text="Example <script>unsafe</script>", evidence=[key+":fixture"])],
                  factual_references=[]) for key, title in [("SONG-008","Roar"),("SONG-001","Delicate")]]
    mock.return_value = Report(mode="discover", status="partial_evidence", songs=items)
    app.radio[0].set_value("Discover").run()
    app.text_area[0].input("A sample")
    app.button(key="submit").click().run()
    app.toggle[0].set_value(True).run()
    assert not app.exception and app.info
    assert [s.title for s in app.session_state.latest.songs] == ["Roar","Delicate"]
    assert [c.value for c in app.caption if "Evidence ·" in c.value] == [
        "Evidence · SONG-008:fixture", "Evidence · SONG-001:fixture"]
    assert len(app.warning)==2 and app.warning[0].value=="Review pending"
    mock.assert_called_once()

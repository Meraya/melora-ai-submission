from unittest.mock import patch

import pytest
import requests

from scripts import check_api as api
from melora.config import BASE, EMBED, CheckError, load_config


@pytest.fixture
def env(tmp_path):
    path = tmp_path / ".env"
    path.write_text(f"OPENROUTER_BASE_URL={BASE}\nEMBEDDING_MODEL={EMBED}\n"
                    "OPENROUTER_API_KEY=dummy1\nPINECONE_API_KEY=dummy2\n")
    return path


@pytest.mark.parametrize("key", ["OPENROUTER_API_KEY", "PINECONE_API_KEY"])
def test_missing(env, key):
    env.write_text(env.read_text().replace(key, "MISSING"))
    with pytest.raises(CheckError, match=key):
        load_config(env)


def test_host_and_secrets(env):
    assert "dummy" not in repr(load_config(env))
    env.write_text(env.read_text().replace(BASE, "https://invalid.example"))
    with pytest.raises(CheckError, match="base URL"):
        load_config(env)


@pytest.mark.parametrize("status, expected", [(401, "Authentication"), (402, "credits"),
                                               (403, "denied"), (429, "Rate limit"),
                                               (404, "unavailable")])
def test_errors(status, expected):
    response = requests.Response()
    response.status_code = status
    message = api.error_message(requests.HTTPError("dummy", response=response))
    assert expected in message and "dummy" not in message


def test_dimensions():
    api.validate_vector([0] * 1536)
    with pytest.raises(CheckError, match="1536"):
        api.validate_vector([0] * 512)


def test_unknown_model(env):
    with patch.object(api, "catalog", return_value={}), patch.object(api.openai, "OpenAI") as sdk:
        with pytest.raises(CheckError, match="Unsupported"):
            api.paid(load_config(env, "unknown"), False)
        sdk.assert_not_called()


@pytest.mark.parametrize("embedding", [True, False])
def test_no_retry(env, embedding):
    cfg = load_config(env, "test")
    model = EMBED if embedding else "test"
    rows = {model: {"pricing": {"prompt": "0.00000002", "completion": "0.0000004"}}}
    with patch.object(api, "catalog", return_value=rows), patch.object(api.openai, "OpenAI") as sdk:
        client = sdk.return_value.__enter__.return_value
        create = client.embeddings.create if embedding else client.chat.completions.create
        create.side_effect = requests.ConnectionError("dummy")
        with pytest.raises(requests.ConnectionError) as error:
            api.paid(cfg, embedding)
        assert "Network failure" in api.error_message(error.value)
        assert sdk.call_args.kwargs["max_retries"] == 0
        create.assert_called_once()
        assert not create.call_args.kwargs["extra_body"]["provider"]["allow_fallbacks"]


def test_pinecone_errors():
    from pinecone import UnauthorizedError, PineconeConnectionError
    assert "Authentication" in api.error_message(UnauthorizedError())
    assert "Network failure" in api.error_message(PineconeConnectionError("dummy"))


def test_budget_guard(env):
    rows = {"expensive": {"pricing": {"prompt": "0.005", "completion": "0.005"}}}
    with patch.object(api, "catalog", return_value=rows), patch.object(api.openai, "OpenAI") as sdk:
        with pytest.raises(CheckError, match="budget"):
            api.paid(load_config(env, "expensive"), False)
        sdk.assert_not_called()

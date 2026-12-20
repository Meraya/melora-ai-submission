from types import SimpleNamespace as Row
from unittest.mock import Mock

import pytest

from scripts import setup_pinecone as setup
from melora.config import CheckError, IndexSettings, load_index_settings

SETTINGS = IndexSettings()


def client(exists=True):
    pc = Mock()
    pc.list_indexes.return_value.names.return_value = ["melora-ai"] if exists else []
    pc.describe_index.return_value = Row(
        name="melora-ai", dimension=1536, metric="cosine", vector_type="dense",
        spec=Row(serverless=Row(cloud="aws", region="us-east-1")), status=Row(ready=True))
    return pc


def test_create():
    pc = client(False)
    setup.ensure_index(pc, SETTINGS, create=True)
    kw = pc.create_index.call_args.kwargs
    assert kw["name"] == "melora-ai" and kw["dimension"] == 1536
    assert kw["metric"] == "cosine" and kw["vector_type"] == "dense"
    assert (kw["spec"].cloud, kw["spec"].region) == ("aws", "us-east-1")
    pc.create_index.assert_called_once()
    pc.describe_index.assert_called_once_with("melora-ai")


def test_absent_read_only():
    pc = client(False)
    with pytest.raises(CheckError, match="absent"):
        setup.ensure_index(pc, SETTINGS)
    pc.create_index.assert_not_called()


def test_existing():
    pc = client()
    setup.ensure_index(pc, SETTINGS, create=True)
    pc.create_index.assert_not_called()


@pytest.mark.parametrize("field", ["dimension", "metric", "cloud", "region", "vector_type"])
def test_mismatch(field):
    pc = client()
    info = pc.describe_index.return_value
    target = info.spec.serverless if field in ("cloud", "region") else info
    setattr(target, field, "wrong")
    with pytest.raises(CheckError, match=field):
        setup.ensure_index(pc, SETTINGS, create=True)
    pc.create_index.assert_not_called()
    pc.delete_index.assert_not_called()


def test_timeout():
    pc = client()
    pc.describe_index.return_value.status.ready = False
    with pytest.raises(CheckError, match="readiness"):
        setup.ensure_index(pc, SETTINGS, timeout=0)


def test_dimension():
    index = Mock()
    with pytest.raises(CheckError, match="1536"):
        setup.smoke(index, 512)
    index.upsert.assert_not_called()


def test_collision():
    index = Mock()
    index.fetch.return_value.vectors = {"existing": 1}
    with pytest.raises(CheckError, match="collision"):
        setup.smoke(index, 1536)
    index.delete.assert_not_called()
    index.upsert.assert_not_called()


@pytest.mark.parametrize("wrong", [False, True])
def test_smoke_and_cleanup(monkeypatch, wrong):
    monkeypatch.setattr(setup, "sleep", lambda _: None)
    records = {"unrelated": None}
    index = Mock()
    index.fetch.side_effect = lambda ids, namespace: Row(
        vectors={key: records[key] for key in ids if key in records})

    def upsert(vectors, namespace):
        assert namespace == "melora-smoke-test"
        assert len(vectors) == 3
        for key, vector, metadata in vectors:
            assert len(vector) == 1536 and metadata["synthetic"]
            records[key] = Row(id=key, score=vector[0], metadata=metadata)
        return Row(upserted_count=3)

    def query(namespace, vector, filter, top_k, include_metadata):
        assert namespace == setup.NS and vector[:2] == [1, 0]
        assert top_k == 3 and include_metadata
        matches = [r for r in records.values() if r and r.metadata["run"] == filter["run"]["$eq"]]
        return Row(matches=matches[::-1] if wrong else matches)

    def delete(ids, namespace):
        assert namespace == setup.NS
        assert ids == [v[0] for v in index.upsert.call_args.kwargs["vectors"]]
        for key in ids:
            del records[key]

    index.upsert.side_effect = upsert
    index.query.side_effect = query
    index.delete.side_effect = delete
    if wrong:
        with pytest.raises(CheckError, match="rank"):
            setup.smoke(index, 1536)
    else:
        setup.smoke(index, 1536)
    index.delete.assert_called_once()
    assert records == {"unrelated": None}
    assert index.query.call_count == 2


def test_settings(tmp_path):
    path = tmp_path / ".env"
    path.write_text("PINECONE_INDEX_NAME=other")
    with pytest.raises(CheckError, match="INDEX_NAME"):
        load_index_settings(path)

"""Check review anonymization and restoration with synthetic records only."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import review_evaluation as review


@pytest.fixture
def masked(tmp_path):
    snapshot = tmp_path/"approved.json"
    question = dict(id="Q01", question="Question?", mode="decode", language=None,
                    intensity=None, song_id="SONG-001", reference="Reference", rubric="Rubric",
                    fields=["meaning"], relevant=["SONG-001"], alternatives=[], unsuitable=[])
    review.save(snapshot, [question])
    review.save(tmp_path/"run_manifest.json",
                dict(order=["Q01-D"], dataset=sha256(snapshot.read_bytes()).hexdigest()))
    chunk = "SONG-001:section-100-200:001"
    report = dict(included=[chunk], retrieved=[dict(chunk_id=chunk,passage="</script>evidence")],
                  status="answered", summary="Fixture", songs=[dict(title="Fixture",
                  song_id="SONG-001", artists=["Artist"],language="English",
                  provenance="draft",warnings=[],factual_references=[dict(chunk_id=chunk,field="title",url="link")])])
    (tmp_path/"raw").mkdir()
    review.save(tmp_path/"raw/Q01-D.json", dict(id="Q01", report=report))
    review.save(tmp_path/"worksheet.json",[dict(key="Q01-D", item="claim-0-0", choices=["supported"],
                text=dict(song="Fixture",aspect="meaning",text="Claim",evidence=[chunk]))])
    review.build(tmp_path, snapshot)
    return tmp_path


def test_mask(masked):
    html=(masked/"masked/review.html").read_text()
    assert "section-100-200" not in html and "Q01-D" not in html
    assert "</script>evidence" not in html
    case=review.read(masked/"masked/questions.json")[0]
    assert case["passages"]["P1"]=="</script>evidence"
    item=case["items"][0]
    assert item["score"]==item["notes"]=="" and "P1" in item["label"]


def test_restore(masked):
    case=review.read(masked/"masked/questions.json")[0]
    row=dict(id=case["id"],item="claim-0-0",score="supported",notes="Fixture only")
    review.save(masked/"bad.json",[row,row])
    with pytest.raises(ValueError):
        review.restore(masked,masked/"bad.json")
    review.save(masked/"input.json",[row])
    review.restore(masked,masked/"input.json")
    restored=review.read(masked/"owner-ratings.json")[0]
    assert restored["key"]=="Q01-D" and restored["notes"]==row["notes"]
    with pytest.raises(FileExistsError):
        review.restore(masked,masked/"input.json")

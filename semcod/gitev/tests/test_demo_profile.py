"""Keep replay labels and the sample metrics aligned with the local models."""
import json
from pathlib import Path

from gitev.decision import MODEL
from gitev.full_demo import run
from gitev.model_authorization import DEFAULT_PROFILE


def test_demo_model_labels(tmp_path):
    generator, = DEFAULT_PROFILE["generators"]
    frames = run(tmp_path / "demo")
    assert str(tmp_path) not in json.dumps(frames)
    expected = f"{MODEL} | {generator} | MOCK models"
    assert frames[0]["detail"] == expected
    assert any(frame["title"] == f"{generator} proposal (MOCK)" for frame in frames)
    sample = Path(__file__).resolve().parents[1] / "examples" / "performance-demo.json"
    models = json.loads(sample.read_text())["models"]
    assert set(models) == {MODEL, generator}
    assert all(row["started"] == row["finished"] == 0 for row in models.values())

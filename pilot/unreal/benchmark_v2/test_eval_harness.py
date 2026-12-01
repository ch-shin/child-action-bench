"""Regression tests for the public submission and evaluation protocol."""

from collections import Counter
from copy import deepcopy
import json

import numpy as np
import pytest

from pilot.unreal.benchmark_v2 import eval_harness as harness


@pytest.fixture(scope="module")
def oracle():
    return harness.baseline("oracle")


def test_inventory():
    rows = harness.cases()
    assert Counter(row["pillar"] for row in rows) == dict(
        write=144, read=1600, homes=525, hybrid=4
    )
    assert [len(group) for group in harness.groups().values()] == [8, 20, 6, 4, 4, 6]
    assert len({harness.key(row) for row in rows}) == len(rows)
    assert len(harness.cases(harness.FROZEN)) == 24


@pytest.mark.parametrize(
    "failure",
    [
        "missing",
        "duplicate",
        "wrong seed",
        "wrong id",
        "release",
        "fingerprint",
        "implementation",
        "backend",
        "binary",
        "nan",
        "infinity",
        "neg",
        "over",
        "fractional write",
        "boolean",
        "extra",
    ],
)
def test_validator_rejects_bad_submissions(oracle, failure):
    submission = deepcopy(oracle)
    row = submission["results"][0]
    provenance = submission["provenance"]
    match failure:
        case "missing":
            submission["results"].pop()
        case "duplicate":
            submission["results"][-1] = row
        case "wrong seed":
            row["seed"] = 0
        case "wrong id":
            row["id"] = "floor/fly"
        case "release":
            submission["benchmark"] = harness.FROZEN
        case "fingerprint":
            provenance["case_sha256"] = "0" * 64
        case "implementation":
            provenance["implementation"] = "unknown"
        case "backend":
            provenance["protocol"] = "engine-v1"
        case "binary":
            provenance["binary_sha256"] = "0" * 64
        case "nan":
            row["score"] = float("nan")
        case "infinity":
            row["score"] = float("inf")
        case "neg":
            row["score"] = -0.1
        case "over":
            row["score"] = 1.1
        case "fractional write":
            row["score"] = 0.5
        case "boolean":
            row["score"] = True
        case "extra":
            row["note"] = "unexpected"
    with pytest.raises(ValueError):
        harness.validate_submission(submission)


def test_read_and_hybrid_scoring():
    answers = {row["id"]: row["answer"] for _, row in harness.read_items()}
    report = harness.read_metrics(answers)
    assert report["dev"]["n"] == 400 and report["test"]["n"] == 1200
    assert report["test"]["invariance"]["all_eight_correct"] == 1
    assert report["test"]["invariance"]["pairwise_agreement"] == 1
    assert harness.score_hybrid("depth_cm", np.zeros((1, 2))) == 0
    assert harness.score_hybrid("scene_graph", {"schema_version": 1}) == 0
    assert (
        harness.score_hybrid(
            "normals_camera", -harness.hybrid_reference()["normals_camera"]
        )
        == 0
    )


def test_baselines_and_table(oracle):
    assert all(row["score"] == 1 for row in oracle["results"])
    random = harness.baseline("random")
    assert random == harness.baseline("random")
    for result in (oracle, random):
        saved = (
            harness.KIT / "baseline_submissions" / f"{result['agent']}_submission.json"
        )
        assert json.loads(saved.read_text()) == result
    assert "| oracle | 100.00 | 100.00 | 100.00 | 100.00 |" in (
        harness.format_leaderboard_table([oracle, random])
    )
    assert r"\begin{tabular}{lrrrr}" in harness.format_leaderboard_table(
        [oracle], "latex"
    )
    frozen = harness.baseline("oracle", version=harness.FROZEN)
    with pytest.raises(ValueError, match="one version and protocol"):
        harness.format_leaderboard_table([oracle, frozen])


def test_load_submission_rejects_duplicate_properties(tmp_path):
    invalid = tmp_path / "submission.json"
    invalid.write_text('{"agent":"first","agent":"second"}')
    with pytest.raises(ValueError, match="Duplicate submission property"):
        harness.load_submission(invalid)


def test_rollout_closes_on_error(monkeypatch):
    class World:
        spec = {"horizon": 1}
        closed = False

        def step(self, action):
            assert action == "command"
            raise RuntimeError("simulator disconnected")

        def close(self):
            self.closed = True

    world = World()
    monkeypatch.setattr(harness, "open_episode", lambda *_args, **_kwargs: (world, {}))
    with pytest.raises(RuntimeError, match="disconnected"):
        harness.rollout({}, lambda _: "command")
    assert world.closed

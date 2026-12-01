"""Integration checks against the frozen ChildPlay-Read source and release."""

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from .build_read_qa import DEMOS, OUTPUT, build, export_images, lid_angle, read
from .eval_read_qa import CELLS, baselines, evaluate, load_jsonl, load_predictions


class ReadQATest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats = read(OUTPUT / "dataset_stats.json")
        cls.datasets = {
            split: load_jsonl(OUTPUT / f"childplay_read_v2b_{split}.jsonl")
            for split in ("dev", "test")
        }

    def test_seed_and_episode_disjointness(self):
        seeds = {key: set(value) for key, value in self.stats["seed_splits"].items()}
        frozen = read(DEMOS / "manifest.json")
        episodes = {
            (scenario, seed)
            for scenario, data in frozen["scenarios"].items()
            for seed in data["seeds"]
        }
        self.assertEqual(len(episodes), 800)
        self.assertEqual(set.union(*seeds.values()), {seed for _, seed in episodes})
        for a, b in combinations(seeds.values(), 2):
            self.assertFalse(a & b)
        reserved = {e for e in episodes if e[1] in seeds["train"]}
        self.assertTrue(reserved)
        for split, rows in self.datasets.items():
            used = {(r["scenario"], r["seed"]) for r in rows}
            self.assertTrue(used <= episodes)
            self.assertFalse(reserved & used)
            self.assertEqual({seed for _, seed in used}, seeds[split])

    def test_balance_and_pair_alignment(self):
        for split, factor in (("dev", 1), ("test", 3)):
            rows = self.datasets[split]
            self.assertEqual(len(rows), 400 * factor)
            self.assertEqual(len({row["id"] for row in rows}), len(rows))
            pairs = defaultdict(list)
            for row in rows:
                pairs[row["pair_id"]].append(row)
            self.assertEqual(len(pairs), 50 * factor)
            for pair in pairs.values():
                self.assertEqual(len(pair), 8)
                self.assertEqual(
                    {(r["room"], r["finish"], r["camera"]) for r in pair}, set(CELLS)
                )
                for key in (
                    "ticks",
                    "indices",
                    "question",
                    "answer",
                    "options",
                    "seed",
                    "family",
                    "scenario",
                ):
                    self.assertTrue(all(row[key] == pair[0][key] for row in pair))
            for cell in CELLS:
                cell_rows = [
                    r for r in rows if (r["room"], r["finish"], r["camera"]) == cell
                ]
                for family, count, classes in (
                    ("Q1", 12, 2),
                    ("Q2", 14, 2),
                    ("Q3", 12, 4),
                    ("Q4", 12, 2),
                ):
                    subset = [r for r in cell_rows if r["family"] == family]
                    labels = Counter(r["label"] for r in subset)
                    positions = Counter(r["options"].index(r["answer"]) for r in subset)
                    for histogram in (labels, positions):
                        self.assertEqual(
                            sorted(histogram.values()),
                            [count * factor // classes] * classes,
                        )
                outcomes = Counter(
                    (r["evidence"]["skill"], r["answer"])
                    for r in cell_rows
                    if r["family"] == "Q4"
                )
                self.assertEqual(sorted(outcomes.values()), [3 * factor] * 4)

    def test_ground_truth_evidence(self):
        for rows in self.datasets.values():
            for row in rows:
                if (
                    row["camera"] != "head"
                    or row["room"] != "plain"
                    or row["finish"] != "neutral"
                ):
                    continue
                evidence = row["evidence"]
                family = row["family"]
                if family == "Q1":
                    a, b = evidence["fixed_x_px"]
                    self.assertGreaterEqual(abs(a - b), 2)
                    expected = "left" if a < b else "right"
                elif family == "Q2":
                    a, b = evidence["target_cm"], evidence["foil_cm"]
                    self.assertGreaterEqual(abs(a - b), 1.5)
                    expected = evidence["target"] if a < b else evidence["foil"]
                    with np.load(
                        (DEMOS / row["frame_archive"]).with_name("controls.npz")
                    ) as controls:
                        (i,) = row["indices"]
                        self.assertEqual(i, len(controls["tick"]) // 2)
                        s, p = controls["state"][i], controls["proprio"][i]
                        palm = s[12:15].astype(float) + p[3:6]
                        self.assertEqual(s[15], 0)
                        np.testing.assert_allclose(
                            [a, b],
                            [
                                np.linalg.norm(s[:3] - palm),
                                np.linalg.norm(s[9:12] - palm),
                            ],
                        )
                elif family == "Q3":
                    dx, dy = evidence["head_delta_px"]
                    expected = ("up" if dy < 0 else "down") + (
                        "-left" if dx < 0 else "-right"
                    )
                    self.assertEqual(row["ticks"], [0])
                else:
                    self.assertEqual(row["ticks"], [0, 54])
                    threshold = 30 if evidence["skill"] == "open" else 0.5
                    expected = "yes" if evidence["values"][1] > threshold else "no"
                self.assertEqual(row["answer"], expected)

    def test_native_lid_angle_uses_pitch_and_yaw(self):
        state = np.zeros((2, 21))
        state[:, 17:20] = [[5, -20, 0], [5, -20, 60]]
        np.testing.assert_allclose(lid_angle(state), [20, 36.05238873])

    def test_metrics_and_prediction_file(self):
        for rows in self.datasets.values():
            outputs = {
                mode: evaluate(rows, prediction)
                for mode, prediction in baselines(rows, self.datasets["dev"]).items()
            }
            self.assertEqual(outputs["oracle"]["accuracy"], 1)
            self.assertEqual(outputs["oracle"]["invariance"]["all_eight_correct"], 1)
            self.assertEqual(outputs["majority"]["accuracy"], 0.44)
            self.assertEqual(outputs["majority"]["invariance"]["all_eight_agree"], 1)
            random_scores = outputs["random"]
            self.assertAlmostEqual(
                random_scores["accuracy"], random_scores["chance"], delta=0.04
            )
            for result in random_scores["families"].values():
                self.assertAlmostEqual(result["accuracy"], result["chance"], delta=0.13)
            self.assertEqual(evaluate(rows, {})["invariance"]["pairwise_agreement"], 0)
        with TemporaryDirectory() as tmp:
            predictions = Path(tmp) / "predictions.jsonl"
            predictions.write_text('{"id":"a","answer":"RIGHT"}\n')
            self.assertEqual(load_predictions(predictions), {"a": "RIGHT"})
            predictions.write_text(predictions.read_text() * 2)
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_predictions(predictions)

    def test_deterministic_rebuild_and_valid_images(self):
        with TemporaryDirectory() as tmp:
            output = Path(tmp)
            # build checks the frozen archive hashes, both RGB streams and every referenced tick.
            build(DEMOS, output)
            rebuilt_stats = read(output / "dataset_stats.json")
            published_stats = read(OUTPUT / "dataset_stats.json")
            for split in ("dev", "test"):
                filename = f"childplay_read_v2b_{split}.jsonl"
                rebuilt, published = output / filename, OUTPUT / filename
                for path, stats in (
                    (rebuilt, rebuilt_stats),
                    (published, published_stats),
                ):
                    self.assertEqual(
                        sha256(path.read_bytes()).hexdigest(),
                        stats["splits"][split].pop("sha256"),
                    )
                for actual, expected in zip(
                    load_jsonl(rebuilt), load_jsonl(published), strict=True
                ):
                    # BLAS implementations can round the final projection bits differently.
                    for field in ("fixed_x_px", "head_delta_px"):
                        if field in expected["evidence"]:
                            np.testing.assert_allclose(
                                actual["evidence"].pop(field),
                                expected["evidence"].pop(field),
                                rtol=0,
                                atol=1e-12,
                            )
                    self.assertEqual(actual, expected)
            self.assertEqual(rebuilt_stats, published_stats)
            image_name = "read_qa_showcase.png"
            self.assertEqual(
                (output / image_name).read_bytes(), (OUTPUT / image_name).read_bytes()
            )
            row = next(row for row in self.datasets["test"] if row["family"] == "Q4")
            export_images(DEMOS, output / "inputs", [row])
            (prompt,) = load_jsonl(output / "inputs/questions.jsonl")
            self.assertEqual(set(prompt), {"id", "question", "options", "images"})
            self.assertEqual(len(prompt["images"]), 2)
            for image in prompt["images"]:
                with Image.open(output / "inputs" / image) as rgb:
                    self.assertEqual((rgb.mode, rgb.size), ("RGB", (224, 168)))
                    rgb.verify()


if __name__ == "__main__":
    unittest.main()

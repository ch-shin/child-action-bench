# ChildPlay-Read v2b

ChildPlay-Read evaluates spatial and physical reasoning from replay-verified Stationary Core v2a demonstrations. It follows VideoCoS’s formulation of reasoning as queries over executable world state. Labels use frozen simulator telemetry and camera calibration. The build runs on CPU with NumPy and Pillow. [VideoCoS](https://arxiv.org/abs/2611.35375)

## Tasks and balance

| Task | Label definition | Dev rows | Test rows | Uniform chance |
| --- | --- | ---: | ---: | ---: |
| Q1 Imagined viewpoint | Horizontal order of the named object origins in the fixed-camera projection at tick 0 | 96 | 288 | 50% |
| Q2 Palm proximity | Named object origin with the shorter 3D distance to the palm at the middle saved frame | 112 | 336 | 50% |
| Q3 Push direction | Quadrant of the object-to-goal pixel displacement in the head projection at tick 0 | 96 | 288 | 25% |
| Q4 Physical outcome | Whether the lid exceeds 30° at tick 54 or the native lift flag is set by tick 54, given ticks 0 and 54 | 96 | 288 | 50% |
| Q5 Visual invariance | Agreement across the eight observations of each Q1–Q4 query | 50 groups | 150 groups | 44% pairwise agreement for independent uniform guesses |

There are **400 dev** and **1,200 test** scored rows. Each underlying query contributes eight rows, one for each combination of plain or playroom, neutral or familiar, and head or fixed. A row supplies frames from a single camera. Use the head cells for the primary egocentric task and the fixed cells for viewpoint transfer. The requested coordinate frame stays fixed under that transfer. For example, Q1 always asks about the third-person projection and Q3 always asks about the head projection. Q5 reuses every query.

Classes and correct option positions have equal counts within each family, split, and visual cell. Q4 balances yes and no separately for opening and lifting. The row-weighted uniform chance is **44%** in both splits. For a query with k choices, independent uniform guesses agree on all eight cells with probability k⁻⁷. A constant answer can agree across every cell while making systematic errors.

## Label geometry

- **Q1** uses the frozen fixed pose and horizontal FOV. Both object origins must project inside both cameras, with a separation of at least 2 pixels in fixed-camera x.
- **Q2** reconstructs the stationary palm position using the native base transform and the local hand command stored in proprioception. Both distances are measured in centimeters. Distance differences below 1.5 cm are excluded. Correct answers balance the first and second named choices. The expert’s target is closer in every eligible midpoint comparison, so target-role parity is unavailable. Related asset or motion cues may be predictive.
- **Q3** uses the reset head mount, seeded pitch and yaw, and horizontal FOV. The signs of the projected goal minus object displacement give the four diagonal labels. Some projections have a subpixel component because the push is nearly aligned with a screen axis.
- **Q4** reconstructs the native opening angle from the lid’s world rotation and excludes angles less than 1° from the decision boundary. The lift flag records whether a grasp carried the collision geometry at least 5 cm above its settled bottom by the second frame. Both outcomes start below their threshold.

## Splits and exposure

The builder reads the 800 verified floor and highchair demonstrations and checks selected RGB archives against their frozen checksums. It assigns a global numeric seed to at most one Read split, even when several scenarios reuse that seed. Deterministic quotas select 50 dev groups from 44 episodes and 150 test groups from 135 episodes. The seed counts are 29 dev, 82 test, and 52 reserved for Read training. The explicit seed lists and input and gold file hashes are in dataset_stats.json. The reservation defines eligible training episodes for this benchmark.

All source demos originated in the v2a training corpus. The new split guarantees disjointness for models trained under the Read reservation. The v2a factorial budget-50 selection includes 29 of the 44 Read dev episodes and 78 of the 135 Read test episodes. Prior exposure through v2a training or access to the gold files invalidates a held-out evaluation claim. The gold JSONLs contain answers, episode provenance, and archive locations for reproducible scoring. Keep those files, the demo archives, and scorer outputs outside the model’s inputs.

## Build, export, and evaluate

Run from the repository root. The exporter writes questions.jsonl with only id, question, options, and ordered images, plus the selected RGB PNGs. Archive paths in the gold JSONL are relative to the demo root. Exported image paths are relative to the directory holding questions.jsonl.

```bash
python -m pilot.unreal.benchmark_v2.build_read_qa
QA=pilot/unreal/results/v2b_read_qa
python -m pilot.unreal.benchmark_v2.build_read_qa \
  --export "$QA/childplay_read_v2b_test.jsonl" --output /tmp/childplay-read-test
python -m pilot.unreal.benchmark_v2.eval_read_qa "$QA/childplay_read_v2b_test.jsonl" \
  --predictions predictions.jsonl
python -m pilot.unreal.benchmark_v2.eval_read_qa "$QA/childplay_read_v2b_test.jsonl" \
  --baseline majority --calibration "$QA/childplay_read_v2b_dev.jsonl"
python -m unittest -v pilot.unreal.benchmark_v2.test_read_qa
```

Each prediction line is a JSON object with the question ID in the id field and a string matching an offered choice in the answer field. Scoring ignores case and extra whitespace. Missing or out-of-choice answers count as wrong and contribute no agreement. The evaluator rejects unknown IDs and duplicate predictions.

The evaluator reports per-family and per-cell accuracy, agreement across all 28 cell pairs, agreement under single-factor changes, and rates of all-eight agreement and correctness. The majority baseline uses the most frequent correct option position per family from labeled dev, with ties resolved to the first option. The random baseline draws an independent choice per row using seed 0 by default. The oracle reads the gold answer. See dataset_stats.json for full scores.

# ChildPlay v2b evaluation kit

Run from the repository root. The Della interpreter below has the benchmark dependencies. Elsewhere use Python 3.12 with NumPy and Pillow. The CPU reference and Explorer commands use tracked synthetic assets.

```bash
PY=/home/cs1095/.conda/envs/dinov3/bin/python
KIT=pilot/unreal/results/v2b_eval_kit
HARNESS=pilot.unreal.benchmark_v2.eval_harness
"$PY" -m "$HARNESS" cases
"$PY" -m "$HARNESS" baseline random --output /tmp/childplay-random.json
"$PY" -m "$HARNESS" baseline oracle --output /tmp/childplay-oracle.json
"$PY" -m "$HARNESS" validate /tmp/childplay-oracle.json
"$PY" -m "$HARNESS" table "$KIT"/baseline_submissions/*_submission.json
"$PY" -m "$HARNESS" table --style latex "$KIT"/baseline_submissions/*_submission.json
"$PY" -m pilot.unreal.benchmark_v2.interactive_demo --replay-only
```

Open [ChildPlay Studio](http://127.0.0.1:8765). The Showcase uses the release's synthetic videos, default home captures, Hybrid sample, and a small Read dev preview. Q5 mirrors a Q1 development question from a second camera. Changing a light preset previews the archived home with that lighting in the same situation. The selected home, light, and clutter combination applies to live resets. Use `--live` with a provisioned Unreal installation and compatible project binary to reset and step Write and Homes episodes. The Core arena and scrubber use the original data and weights when provisioned. [Core Studio guide](../demo_videos_v2a/WEB_DEMO_GUIDE.md)

## Evaluate an agent

Supply a Python factory `module:make_agent` that accepts the evaluator seed and returns an object implementing the following methods.

| Method | Input and output |
| --- | --- |
| `start(case)` | Clear per-episode state for a Write or Homes case. |
| `act(observation)` | Return the native action vector. Single-hand actions are 7-D, routes append forward speed and yaw, bimanual actions are 8-D, and continuous sequences use 7-D and a stage instruction. |
| `answer(prompt)` | Return an offered answer string from the question, options, and ordered RGB images. |
| `hybrid(channel, rgb)` | Return an aligned array for depth, instances, or normals, or a dictionary for the scene graph. RGB uses time × view × row × column × channel ordering. |

The engine CLI checks the project binary against the selected release, then starts deterministic episodes using the configured `UE_ROOT`. Install the synthetic archive tree under `pilot/unreal/benchmark_data/v2a/demos`, as described in the Core Studio guide. `--nullrhi` runs Write and Homes without rendered observations and tags those results `engine-nullrhi-v1`. Read and Hybrid still use their archived RGB inputs.

```bash
"$PY" -m "$HARNESS" evaluate my_agent:make_agent --agent MyAgent \
  --implementation <sha256-of-agent-code-and-weights> --seed 0 \
  --output /tmp/childplay-submission.json --read-metrics /tmp/childplay-read.json
```

Python callers can use `evaluate_agent(adapter, agent=..., implementation=...)` for a submission and Read report. Custom runners can supply a case scorer to `evaluate()` and validate output with `validate_submission()`. The [JSON submission schema](submission.schema.json) defines the exchange format. The Python checker additionally verifies exact coverage, unique case identities, per-case seeds, and the case and binary fingerprints. For the Paper 1 slice, use `--version core-v2a-paper1` with the frozen runtime and report the protocol explicitly.

## Metrics

| Pillar | Engine scoring and coverage |
| --- | --- |
| Write | Mean binary success over three starts per scenario. Seeds are 64500–64502 for regular episodes and 0–2 for continuous sequences. |
| Read | Row-mean test accuracy for the table. The Read sidecar reports Q1–Q4 by family and Q5 agreement and correctness by visual group, separately for dev and test. |
| Homes | Mean binary success over 35 homes × 5 presets × 3 clutter densities. Each home uses the archived scene's task, seed, and target asset. |
| Hybrid | Mean of four sample export scores. Depth uses valid pixels within max(1 cm, 5% of reference depth). Instances use mean IoU of canonical IDs including background. Normals use valid pixels within 15° with unit length tolerance 0.01. The graph uses exact JSON content with key order ignored. |

The shipped CPU submissions use `offline-reference-v1`. Write picks a scenario reference from four successful case receipts. Homes validates that the scene compiles, then picks a scene, light, and clutter setting from the suite. Read picks among released answer options, and Hybrid compares ground truth for oracle or frame-shuffled buffers and an incomplete graph for random. These are deterministic diagnostics that run without Unreal or a GPU. Add `--native` to either baseline command to run actual CPU NullRHI Write and Homes actions with the published Unreal build. Use `--read-metrics` to emit the accompanying Q1–Q5 report. The leaderboard enforces a single protocol and benchmark per table. LaTeX output uses `booktabs`.

Headless Studio verification requires Playwright and Chromium. Run `"$PY" -m playwright install chromium` after installing Playwright and then run `"$PY" -m pilot.unreal.benchmark_v2.smoke_studio_v2b`. The [smoke receipt](studio_v2b_smoke.json) and [screenshot](studio_v2b_screenshot.png) document the explorer run. See the [datasheet](BENCHMARK_DATASHEET_V2B.md) for release provenance and limitations.

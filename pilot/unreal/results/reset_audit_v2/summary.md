# ChildPlay v2 reset audit

Della verification passed with two stock Chaos settings in [DefaultEngine.ini](../../Config/DefaultEngine.ini). `p.Chaos.AccelerationStructureCacheOverlappingLeaves=0` bypasses stale cached leaf bounds. `p.Chaos.Solver.Deterministic=1` stabilizes collision constraint ordering for the remaining `table/lift book_2` replay. [The Python reset](../../benchmark_v2/environment.py) now primes its first RGB capture with one reset and a same-tick `view`.

- **(a) Floor/push ring_2, seed 64000.** All 78 history pairs and all 13 comparisons to the archive matched exactly. First contact was tick 42, success was tick 123, and each run recorded 95 hits.
- **(b) Six core pairs, seed 64500.** Immediate, fresh-process and after-highchair/open replays all matched exactly on both RHIs, 18/18 each.
- **(c) Policy bleed.** Floor/push ring_2 and highchair/push cup_2 both passed the matched fresh-process and persistent ABBA comparisons. Native sampling covered 123 and 141 ticks respectively, with maximum absolute delta 0 in every sampled field.
- **(d) Stationary Core v2a.** All 90 expert episodes and 90 immediate replays passed, up from 89 and 81 with the original settings.
- **(e) A100 video.** Both head/body pairs show the ring contacted and pushed into the goal. The [42-frame MP4](floor_push_cold_vs_seq_fixed.mp4) was captured on NVIDIA A100 Vulkan and encoded using imageio FFmpeg.

All 73 mirrored Vulkan episodes matched NullRHI actions and physics telemetry exactly. The first RGB frames were clean in [everyday, plain and playroom](first_rgb_rooms.jpg). The native `view` responses preserved physics at ticks 0 and 15 across all four camera masks.

| Scenario | Dev asset | Expert | Replay | Median replay ms, before → after |
|---|---|---:|---:|---:|
| floor/reach | ring_2 | 10/10 | 10/10 | 39.9 → 41.4 |
| floor/lift | ring_2 | 10/10 | 10/10 | 72.2 → 73.7 |
| floor/push | ring_2 | 10/10 | 10/10 | 186.5 → 185.1 |
| floor/open | snackbox_2 | 10/10 | 10/10 | 83.0 → 85.1 |
| highchair/reach | cup_2 | 10/10 | 10/10 | 49.1 → 50.5 |
| highchair/lift | spoon_2 | 10/10 | 10/10 | 78.5 → 77.4 |
| highchair/push | cup_2 | 10/10 | 10/10 | 169.6 → 170.8 |
| highchair/push | spoon_2 | 10/10 | 10/10 | 120.4 → 125.3 |
| highchair/open | snackbox_2 | 10/10 | 10/10 | 80.4 → 83.5 |

Across seeds 64500–64509, median replay time rose from 80.3 to 82.0 ms per episode and from 3.179 to 3.239 ms per decision. Median expert time rose from 82.6 to 85.8 ms.

The Chaos sources, relevant engine binaries and all 838 archived audit files retained their hashes. Early SDK discovery created and removed temporary markers, changing the timestamps of `Engine/Intermediate/UbtRuns`. Final runs skipped SDK discovery and left those timestamps unchanged. The project needed zero C++ rebuilds and spent $0 on Lambda. Ruff check and format check passed. [Full report](report.json) · [File inventory](artifact_paths.txt)

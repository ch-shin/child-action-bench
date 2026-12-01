# Locomotion approach v2b

The four scenarios start 34–46 cm behind the workspace stance and 5–9 cm to its left. The expert steers as it advances, then squares the base to the workspace. Both crawl tasks use the skeletal rig. The head camera tracks the toy with a smoothed gaze and keeps its right axis aligned with the shoulders as the toy passes under the eye. Walk uses a distance-driven stride, a planted-ankle correction, cubic interpolation between authored poses, and torso weight shift. The expert uses convex collision geometry for irregular scanned targets that need a different touch or grip point.

## Visibility on H200 Vulkan

The audit used 20 matched starts per scenario, five from each of `train`, `dev`, `instance_test`, and `category_test`. The table shows median visible target pixels at the first observation. Unreal counts visible target silhouette pixels at 224×168, the active image area before letterboxing to the square policy input.

| Scenario | Head median before → after | Head minimum after | Fixed median before → after | Fixed minimum after |
| --- | ---: | ---: | ---: | ---: |
| crawl/reach | 15 → 509 | 169 | 7 → 181 | 88 |
| crawl/lift | 16 → 509 | 169 | 7 → 181 | 88 |
| walk/reach | 12 → 369 | 126 | 7.5 → 156 | 66 |
| walk/lift | 12 → 369 | 126 | 7.5 → 156 | 66 |

All 80 Vulkan episodes succeeded. All starts met the preferred 48-pixel threshold in both views. Across 2,788 observations per view, Head never lost the target. Fixed had three zero-pixel observations in `crawl/lift` on dev seed 64503 (`vehicle_2`). In a NullRHI follow-up, the first gripped observation was tick 108, when the matched Vulkan Fixed image had 267 visible pixels. Fixed dropped to zero at ticks 129, 132, and 133 during the raised hold, and Head still showed 864–882 pixels. The stricter zero-pixel gate across the entire rollout remains unmet. [Visibility evidence](visibility_report.json)

The showcase replays each of the four scenarios in Head, Fixed, and Body Review at 10 decisions per second. The key moments show matched seeds before and after, at start, mid-approach, contact, and terminal. [Showcase video](locomotion_v2b_showcase.mp4) · [Key moments](locomotion_keymoments.png)

## NullRHI qualification

Each of the four scenarios passed 100/100 expert starts in each of the four splits, for **1,600/1,600** total. Every start required approach motion and steering. Crawl used 20–26 forward decisions and walk used 11–15.

- **80/80** exact action streams passed `same_trajectory` and reproduced base yaw. The raw audit records were identical for 78 of these replays.
- **0/280** false positives across idle, wrong-target, no-locomotion, and lift open-grip controls.
- **320/320** Stationary Core v2a starts passed, with **0 regressions**. The check used ten seeds for each of eight scenarios in each split, sampled from the frozen eligible inventory. The candidate reproduced the frozen editor's full state records and action commands. [Qualification evidence](qualification.json)

## Provenance

The final `ChildReachEditor` rebuild ran on CPU Slurm job `18777771`, with `UE_5.8.3` mounted read-only. NullRHI qualification ran on job `18777772`. The before-and-after Vulkan capture used one H200 allocation `18775887` on `della-i21g2`, including a second capture within the same allocation after the Fixed camera moved forward. Submission requested `short` and `gpu-short`. Slurm recorded the effective QoS values as `test` and `gpu-test`.

The baseline used the frozen Core v2a editor binary. Its SHA-256 is `9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde`. The final candidate SHA-256 is `23f28228f8525c71cad96f48eba084af7d573d83197082a94bc966fa451042b2`. An initial diagnostic launch used Unreal's default user cache. The final runs used a cache in the worktree. The video was encoded with dinov3 Python and `imageio_ffmpeg` using `libx264`. This work did not train a policy.

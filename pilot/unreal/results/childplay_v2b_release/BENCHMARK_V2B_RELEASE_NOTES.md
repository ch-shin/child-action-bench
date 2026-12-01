# ChildPlay v2b

ChildPlay v2b brings all twelve development tracks into one Unreal Engine 5.8.3 project and one `libUnrealEditor-ChildReach.so`. The build and verification run scripted benchmark episodes and render observations. They perform zero GPU policy training.

| Capability | Stationary Core v2a (`core-v2a-paper1`, `bdb0997`) | ChildPlay v2b |
| --- | --- | --- |
| Scenario inventory | 8 qualified floor and highchair scenarios | 48 scenarios across 13 skills and 9 situations |
| Stationary manipulation | Reach, lift, push, open | 28 stationary scenarios across seven settings, including place, plus six stack, insert and pull-drawer scenarios |
| Locomotion | Outside the frozen qualification | Two routes with four reach or lift scenarios, with target-directed gaze and planted-foot correction during walking |
| Bimanual control | Single-hand | Four scenarios for two-hand lift and stabilizing a container while opening it |
| Continuous tasks | Single-stage | Six sequences with stage-specific goals and preservation checks |
| Visual conditions | Plain and playroom, neutral and familiar, Head and Fixed | 35 PBR BabyView Homes Pro scenes, five calibrated lighting presets, six PBR materials and 12 additional procedural toy assets |
| Goal interface | Studio RGB cue | Studio cue, reference in-scene cue, instructions with paraphrases, contrast-guarded visual randomization, Gymnasium and RLDS episode metadata |
| Reasoning | Manipulation benchmark | ChildPlay-Read with 400 dev and 1,200 test questions |
| Geometry | RGB and native audit telemetry | RGB-aligned depth, segmentation, normals and 3D scene graphs through Hybrid Geometry Buffers |
| Review | Frozen metrics and demonstrations | Review App for inspecting scenarios, episodes and visual evidence |

## Inventory

| Situation | Classic skills | Added skills and sequences |
| --- | --- | --- |
| Floor | Reach, lift, push, place, open | Stack, insert, pull drawer, bimanual lift, hold and open, lift then push, push then lift, lift then reach |
| Highchair | Reach, lift, push, place, open | Stack, insert, hold and open, lift then push, push then lift, lift then reach |
| Table | Reach, lift, push, place, open | Pull drawer, bimanual lift |
| Shelf | Reach, lift, place, open | |
| Book nook | Reach, lift, place | |
| Patio | Reach, lift, push, place | |
| Stroller | Reach, lift | |
| Crawl | Reach, lift | |
| Walk | Reach, lift | |

The 35 homes come from five architectural styles across seven stationary situations. The presets are `morning_window`, `midday_bright`, `warm_lamp_evening`, `overcast_diffused` and `golden_afternoon`. The materials are `tile`, `carpet`, `foam_mat`, `plaster`, `cabinet_wood` and `grass`. The toy additions are four sippy cups, four trains and four plush toys. The manipulation additions include the drawer variants, the stack base, the ring peg and two wide bins.

The reference cue bank covers the original multimodal cells. Added object and situation combinations without a verified reference crop return a resized studio cue with `studio_fallback` provenance.

## Evidence

- [Unified verification and exact binary hash](unified_verification.json)
- [Head and Fixed showcase reel](childplay_v2b_sizzle.mp4)
- [Nine-scenario hero collage](childplay_v2b_hero.png)
- [Stationary qualification](../core_v2b_stationary_28/summary.md), [multimodal API](../v2b_multimodal_api/API_GUIDE.md), [ChildPlay-Read](../v2b_read_qa/READ_BENCHMARK_CARD.md), [hybrid export](../v2b_hybrid_buffers/HYBRID_EXPORT_GUIDE.md) and [review app](../v2b_review_app/REVIEW_APP_GUIDE.md)

| Unified check | Result |
| --- | ---: |
| Core v2a exact replay and success | 80/80 |
| Stationary sample | 25/25 |
| New single-hand skills | 30/30 |
| Locomotion | 40/40 |
| Bimanual success and exact replays | 40/40 and 20/20 |
| Bimanual negative-control false positives | 0/80 |
| Continuous two-stage tasks | 15/15 |
| Home physics parity across five light presets | 5/5 |
| H200 exact replay with nonblank Head and Fixed frames | 9/9 |

The unified checks sample the scenario groups. The linked track reports contain the broader qualification sweeps.

## Reproduce Paper 1 separately

From this repository, open the frozen release in a detached worktree and verify its commit before using the archived report or the frozen benchmark guide.

```bash
git worktree add --detach ../childplay-paper1 refs/tags/core-v2a-paper1
cd ../childplay-paper1
test "$(git rev-parse HEAD)" = bdb0997f7172ed9c650603da9ba1a71b475261db
git status --short --branch
git ls-files pilot/unreal/results/core_v2a_report pilot/unreal/results/core_v2a_freeze
```

The frozen report is `pilot/unreal/results/core_v2a_report/benchmark_report.pdf`. The benchmark guide is `pilot/unreal/benchmark_v2/README.md`. Set up its runtime and assets inside the detached worktree before rerunning its benchmark commands.

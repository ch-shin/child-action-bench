# ChildPlay Stationary Core v2a freeze

Della CPU NullRHI qualified 113/132 pairs on binary `9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde`. The sweep ran 13,200 starts on seeds 64500–64599 and matched 660/660 action replays. **Task 6 is ready** with the training allowlist and the eight Stationary Core scenarios. Task 4's visual and determinism evidence supports the 64-cell freeze.

| Scenario | Train | Dev | Instance test | Category test | Train categories qualified |
|---|---:|---:|---:|---:|---:|
| floor/reach | 6/8 | 4/4 | 4/4 | 3/4 | 3 |
| floor/lift | 7/8 | 4/4 | 4/4 | 4/4 | 4 |
| floor/push | 7/8 | 3/4 | 3/4 | 3/4 | 4 |
| floor/open | 4/4 | 2/2 | 2/2 | 4/4 | 2 |
| highchair/reach | 8/8 | 4/4 | 4/4 | 3/4 | 4 |
| highchair/lift | 4/4 | 2/2 | 2/2 | 4/4 | 2 |
| highchair/push | 4/8 | 2/4 | 1/4 | 3/4 | 2 |
| highchair/open | 2/2 | 1/1 | 1/1 | 4/4 | 1 |
| **Total** | 42/50 | 22/25 | 21/25 | 28/32 |  |

Every scenario with two or more catalog training categories qualified at least two. `highchair/open` qualified both variants of its sole catalog training category, snackbox. `highchair/push` qualified cup and spoon in train and spoon alone in instance test.

## Excluded assets

- **Rattles.** On floor/reach, `rattle_0` and `rattle_1` each scored 0/100. Across five probes each, the closest sampled index-to-hull distances were about 2.81 and 1.053 cm, respectively, above the 1.05 cm reach threshold. `rattle_0` settled on its side and missed both sides of the floor/lift pinch at timeout (index 1.60 cm, modeled thumb 1.45 cm, 0.64 cm gate), scoring 0/100. `rattle_1` qualified on floor/lift at 100/100. On floor/push, `rattle_0/2/3` scored 39/83/76, with missed contact, insufficient goal-directed progress or failures to stay inside the marker.
- **Highchair push.** Plates scored 65/66/72/70 and bowls 53/52/89/56 in variant order. The traces show inadequate scoring dwell after contact, including plates that tipped into the retracting index, as well as insufficient progress and some foil-first terminations. `cup_3` scored 91/100 with post-contact dwell failures.
- **Novel animal.** `animal_1` scored 0/100 on both reaches, with about 1.19 cm closest sampled clearance, and 86/100 floor push and 82/100 highchair push, with the reconstructed hull extending beyond the marker in failed probes.

The negative-control suite returned **0/117 false positives** across 15 scenarios, including 0/60 for Stationary Core v2a.

## Della offline encoders

`/home/cs1095/.conda/envs/dinov3/bin/python` (Python 3.12.12, PyTorch 2.10.0+cu130, Transformers 5.2.0) passed offline CPU forwards for BabyView, Web DINOv2, the seed-191 random BabyView architecture and RGB. The pinned Web DINOv3 snapshot is absent from both checked caches. BabyView is the only DINOv3 checkpoint found. An HF token variable was present and the standard token files were absent. Task 7's Web DINOv3 comparison remains pending.

[Manifest](manifest.json) · [Diagnostics](failure_diagnosis.json) · [Encoder audit](encoder_audit.json) · [Negative controls](negative_controls.json)

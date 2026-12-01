# ChildPlay v2b bimanual qualification

NullRHI seeds 64500–64599 per scenario. Replays and each negative control use seeds 64500–64504.
Core v2a regression uses seeds 64500–64509 with frozen-qualified train assets.

| Gate | Result |
| --- | --- |
| Native expert | 400/400 |
| Exact NullRHI replay | 20/20 |
| Negative-control false positives | 0/80 |
| Core v2a successes and exact frozen parity | 80/80 successes, 80/80 exact |
| Vulkan–NullRHI exact physics | 4/4 |

Exact replays compare every serialized physics audit field at each decision, including the reset.

| Scenario | Expert | Replay | False positives |
| --- | --- | --- | --- |
| `floor/bimanual_lift` | 100/100 | 5/5 | 0/20 |
| `table/bimanual_lift` | 100/100 | 5/5 | 0/20 |
| `floor/hold_and_open` | 100/100 | 5/5 | 0/20 |
| `highchair/hold_and_open` | 100/100 | 5/5 | 0/20 |

NullRHI job 18780963. Vulkan job 18781348 on NVIDIA H200, GPU-dfa5c32a-ea5e-4109-1e21-1870542dbb13, 615.71.10.

[Side-by-side demo](bimanual_demo.mp4) · [Key moments](bimanual_keymoments.png) · [Audit data](qualification.json)

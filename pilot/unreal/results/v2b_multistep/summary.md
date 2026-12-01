# ChildPlay-LongHorizon v2b

NullRHI job `18780308` recorded **600/600 full sequences (100%)** and **30/30 exact-action replays**.

| Scenario | Stage 1 | Full sequence | Exact replay |
| --- | ---: | ---: | ---: |
| `floor/lift_then_push` | 100/100 | 100/100 | 5/5 |
| `floor/push_then_lift` | 100/100 | 100/100 | 5/5 |
| `floor/lift_then_reach` | 100/100 | 100/100 | 5/5 |
| `highchair/lift_then_push` | 100/100 | 100/100 | 5/5 |
| `highchair/push_then_lift` | 100/100 | 100/100 | 5/5 |
| `highchair/lift_then_reach` | 100/100 | 100/100 | 5/5 |

Each episode sends one native scene reset and up to 200 action decisions at 10 Hz. Stage transitions preserve the Unreal socket, decision counter, and physics tick counter. The evaluator uses live body transforms, collision hull vertices, and native grasp state.

In lift-then-push, A must clear its support height by at least 8 cm for 0.3 s, then be released and set down. B must move at least 6 cm along the push direction and hold steady at support height for 0.2 s while A remains down and drifts less than 4 cm from its set-down position.

## Negative controls

| Control | False full successes |
| --- | ---: |
| `idle` | 0/30 |
| `stage1_only` | 0/30 |
| `stage2_only_wrong_order` | 0/30 |

Stage-1-only completed Stage 1 in **30/30** trials. Early Stage 2 attempts triggered **30/30** order violations. In all ten lift-then-push wrong-order trials, the script established native contact with A at support height and then physically pushed B before lifting A.

## H200 capture

H200 job `18781109` on `della-i24g1` recorded **3/3 Full Success** and **3/3 exact Vulkan–NullRHI matches** for seed 0 of `floor/lift_then_push`, `highchair/push_then_lift`, and `floor/lift_then_reach`. Parity compares every serialized physics audit and action from reset through termination, excluding the renderer's view mask.

- 200 frames at 10 fps with the instruction text constrained to the left camera header. [Side-by-side video](multistep_demo.mp4)
- Three scenarios by four milestones. [Key moments](multistep_keymoments.png)
- Per-seed metrics, control outcomes, replay results, and trace hashes. [Qualification evidence](qualification.json)

The frozen binary SHA-256 is `9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde`. `ChildPlayMode.cpp` matches the v2a branch base byte for byte.

# ChildPlay-LongHorizon v2b

NullRHI recorded **400/600 full sequences** and **30/30 exact-action replays**. The suite did not reach the required 95% success rate per scenario. H200 Vulkan matched **3/3** NullRHI audit traces exactly. Both jobs ran scripted actions on the frozen Chaos runtime without policy training.

| Scenario | Stage 1 | Full sequence | Exact replay |
| --- | ---: | ---: | ---: |
| `floor/open_then_lift` | 100/100 | 0/100 | 5/5 |
| `floor/push_then_lift` | 100/100 | 100/100 | 5/5 |
| `floor/lift_then_reach` | 100/100 | 100/100 | 5/5 |
| `highchair/open_then_lift` | 100/100 | 0/100 | 5/5 |
| `highchair/push_then_lift` | 100/100 | 100/100 | 5/5 |
| `highchair/lift_then_reach` | 100/100 | 100/100 | 5/5 |

Each episode sends one native scene reset, then issues up to 200 action decisions at 10 Hz. The evaluator uses the live body transforms, exact collision hull vertices, lid angle, and native grasp state where the active object has a native grasp. Stage transitions preserve the same Unreal socket, decision counter, and physics tick counter. Push scenes assign the companion as the native grasp target. The push expert establishes native contact with the companion at support height before pushing and leaves the qualifying lift until after Stage 1. Lift-then-reach uses physical box distance from the index pad to the companion cuboid.

## Negative controls

| Control | False full successes |
| --- | ---: |
| `idle` | 0/30 |
| `stage1_only` | 0/30 |
| `stage2_only_wrong_order` | 0/30 |

Stage-1-only completed Stage 1 in **30/30** trials. Early Stage 2 attempts registered **30/30** order violations. In open-then-lift, the premature companion approach triggers Unreal's wrong-target termination on foil contact before an early lift can be observed.

## Open-then-lift limitation

The native `open` task binds the grasp to the lid for the lifetime of the episode. Holding the lid at 60° or more also triggers native success after 0.5 seconds, after which the socket rejects additional step commands. The scripted companion approach releases the lid, which drops below 45°, and does not produce a qualifying companion lift. A successful open sequence would need a physical way to maintain the opening and lift the foil within the frozen runtime or a native interface change. Neither open scenario is qualified.

## H200 capture

The H200 job ran on `della-i24g1` with `-norhithread` under a read-only Unreal bind. Exact parity compares every serialized physics audit from reset through termination while replaying the NullRHI actions. The renderer's view mask is excluded. The three showcased episodes use seed 0. The video contains both cameras for every action decision, including the unsuccessful floor open run. The grid labels missing milestones for that run.

- [Side-by-side video](multistep_demo.mp4), 326 frames at 10 fps.
- [Key moments](multistep_keymoments.png), three scenarios by four milestones.
- [Qualification evidence](qualification.json), with per-seed episode metrics, replay results and trace hashes.

The frozen binary SHA-256 is `9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde`. `ChildPlayMode.cpp` matches the branch base.

# ChildPlay v2b native Chaos skills

The catalog expands from five to eight skills. NullRHI experts succeeded on **600/600** starts, **30/30** exact-action replays matched, and **0/240** negative controls scored. Core v2a succeeded on **80/80** regression starts with identical expert actions and matching native trajectories. Vulkan matched NullRHI on **3/3** captured skills. No policy training ran.

## Native scoring

- **Stack** requires lifting a block above a fixed base, fixture contact, release, upright alignment within 1.0 cm and stable support.
- **Insert** requires lifting a ring with an open collision bore over the peg tip, then seating and releasing it within 0.32 cm of the peg axis. Native fixture contact is required.
- **Pull drawer** requires a handle grasp and at least 9 cm of opening. A Chaos prismatic constraint locks both transverse axes and all rotations and enforces a 13 cm stroke. Deliberate overpulls stopped at 13.003 cm on floor and 13.003 cm on table.

All three scorers require 15 stable physics ticks and reject foil-first episodes. Grasped props move under forces and torques and retain native collision against the fixtures.

## NullRHI qualification

| Scenario | Expert | Exact-action replays | False positives | Foil touches detected | Pushes with target contact |
|---|---:|---:|---:|---:|---:|
| floor/stack | 100/100 | 5/5 | 0/40 | 10/10 | 10/10 |
| floor/insert | 100/100 | 5/5 | 0/40 | 10/10 | 10/10 |
| floor/pull_drawer | 100/100 | 5/5 | 0/40 | 10/10 | 10/10 |
| highchair/stack | 100/100 | 5/5 | 0/40 | 10/10 | 10/10 |
| highchair/insert | 100/100 | 5/5 | 0/40 | 10/10 | 10/10 |
| table/pull_drawer | 100/100 | 5/5 | 0/40 | 10/10 | 10/10 |

Experts used seeds 64500–64599 across train, development and instance-test variants. The first five seeds per scenario were replayed with the original action sequence. Replay uses ChildPlay's same_trajectory comparator with exact event matching and its existing tolerances of 0.02 cm, 0.15° and 0.05 progress units. The v2b check also compares carry-over-goal and fixture-contact events exactly.

Each scenario ran 10 seeds per negative control. The controls were no-op, random jitter, deliberate foil-first contact and a push without a grasp.

## Core v2a regression

| Scenario | Frozen expert | v2b expert | Trajectory matches |
|---|---:|---:|---:|
| floor/reach | 10/10 | 10/10 | 10/10 |
| floor/lift | 10/10 | 10/10 | 10/10 |
| floor/push | 10/10 | 10/10 | 10/10 |
| floor/open | 10/10 | 10/10 | 10/10 |
| highchair/reach | 10/10 | 10/10 | 10/10 |
| highchair/lift | 10/10 | 10/10 | 10/10 |
| highchair/push | 10/10 | 10/10 | 10/10 |
| highchair/open | 10/10 | 10/10 | 10/10 |

The regression replayed commands from the SHA-256-verified frozen binary and also ran a fresh expert on the v2b build. A separate catalog check matched 3,200 pre-upgrade Core reset specifications exactly.

## H200 Vulkan capture

| Scenario | Seed | Native actions | Vulkan–NullRHI replay |
|---|---:|---:|---|
| floor/stack | 64500 | 67 | Match |
| highchair/insert | 64501 | 72 | Match |
| table/pull_drawer | 64502 | 42 | Match |

One ailab H200 job on della-i21g2 recorded synchronized Head and Fixed views. The imageio_ffmpeg MP4 uses libx264 and contains 238 frames at 10 fps. The PNG shows start, contact and success from both cameras. Every serialized physics value matched between render modes, with camera metadata excluded.

- [Qualification data and job receipts](qualification.json)
- [Head and Fixed demonstration video](new_skills_demo.mp4)
- [Start, contact and success frames](new_skills_keymoments.png)

## Slurm jobs

| Stage | Job ID | Partition | Effective QoS | Elapsed |
|---|---:|---|---|---|
| Build | 18776184 | cpu | test | 00:00:20 |
| Qualification | 18776750 | cpu | test | 00:04:36 |
| Vulkan | 18776367 | ailab | gpu-test | 00:00:57 |

The submissions requested short for the CPU build and gpu-short for H200 capture. Slurm applied the effective QoS shown above. The editor build ran in the isolated worktree with the UE installation mounted read-only.

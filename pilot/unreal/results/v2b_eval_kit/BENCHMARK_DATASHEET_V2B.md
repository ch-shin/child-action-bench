# ChildPlay v2b benchmark datasheet

This datasheet follows the questions in Gebru et al., *Datasheets for Datasets*. [Paper](https://arxiv.org/abs/1803.09010)

## Motivation

ChildPlay is a synthetic benchmark for studying whether an agent can interpret a child-height view, act on a specified object, and preserve task state as viewpoint or appearance changes. v2b extends the frozen stationary manipulation tasks with physical control, visual generalization, question answering, and aligned geometry. The public benchmark provides simulator episodes, deterministic case definitions, and replay evidence for embodied agents, VLMs, VLAs, and world models.

## Composition

| Inventory | `core-v2a-paper1` | `childplay-v2b` |
| --- | ---: | ---: |
| Qualified Write scenarios | 8 | 48 |
| Skill and sequence labels | 4 | 13 |
| Situation and route labels | 2 | 9 |
| Write cases in this harness | 24 | 144 |
| Read QA rows | — | 1,600 (400 dev, 1,200 test) |
| Read visual-invariance groups | — | 200 (50 dev, 150 test) |
| PBR Homes Pro | — | 35 |
| Homes lighting presets and clutter levels | — | 5 and 3 |
| Homes design cases in the harness | — | 525 |
| Hybrid scores in the harness | — | 4 |

The 28 classic stationary scenarios include the eight frozen floor and highchair scenarios. The Studio shows the remaining 20 under **Stationary 28**. The other categories contain six new single-hand scenarios (stack, insert, pull drawer), four locomotion scenarios (crawl or walk followed by reach or lift), four bimanual scenarios (lift or hold and open), and six continuous two-stage scenarios. The eight frozen scenarios use four skills across floor and highchair. Two routes extend seven stationary settings to nine scenario-prefix labels. [Unified release inventory](../childplay_v2b_release/BENCHMARK_V2B_RELEASE_NOTES.md), [Frozen manifest](../core_v2a_freeze/manifest.json)

Read has 384 Q1, 448 Q2, 384 Q3, and 384 Q4 rows. Q5 reuses eight visual cells per underlying question to measure agreement across lighting-independent appearance factors and camera changes. The same query can be correct or incorrect consistently, so report agreement alongside accuracy. Questions cover relative position, palm proximity, push direction, and articulated or lifted outcomes. [Read benchmark card](../v2b_read_qa/READ_BENCHMARK_CARD.md)

Homes span five styles across seven stationary settings. Each synthetic home is crossed with all five named light presets and the tidy, lived-in, and cluttered densities. The tracked Homes Pro audit includes 35 exact-physics default captures. The full 525-cell factor crossing is a harness design and requires engine runs for measured success at each condition. Hybrid's scored sample has 12 ticks and two calibrated RGB views with aligned depth, labeled instances, camera normals, and a scene graph. [Homes Pro audit](../babyview_homes_pro_v2b/summary.md), [Hybrid export guide](../v2b_hybrid_buffers/HYBRID_EXPORT_GUIDE.md)

## Collection and physics provenance

Write and Homes run in Unreal Engine 5.8.3 using Chaos, with 30 physics ticks per second and up to three physics ticks per decision. The simulator checks contacts, target identity, and task-specific success. Continuous tasks track stage boundaries, order violations, and preservation through a Python wrapper over the same native episode. Unified verification recorded 80/80 exact successful v2a replays, 40/40 successful locomotion trials, 40/40 successful bimanual trials with 20/20 exact replays, 0/80 bimanual negative-control false positives, and 15/15 successful continuous sequences. These are release qualification samples. [Unified verification](../childplay_v2b_release/unified_verification.json)

Read labels were computed from replay-verified v2a RGB episodes, calibrated projection, object poses, and native contact or articulation telemetry. The design balances correct options and their positions within family, split, and visual cell. Hybrid rasterizes known meshes against frozen camera calibration and aligns exported buffers with recorded ticks. Some collision geometry and hand or hinge transforms are reconstructed proxies. [Read construction](../v2b_read_qa/READ_BENCHMARK_CARD.md), [Hybrid export guide](../v2b_hybrid_buffers/HYBRID_EXPORT_GUIDE.md)

## Privacy and access

The release carries synthetic imagery, synthetic home programs, benchmark identifiers, and aggregate statistics derived from BabyView. Raw reference images, source filenames, source paths, and subject or session identifiers are excluded. The release checker probes for source names and identifiers and emits counts only. Synthetic seed and home IDs refer to simulator cases.

The tracked quickstart, schema, reference submissions, and Studio media are usable without BabyView access. Full visual Read evaluation and the frozen same-tick scrubber require the synthetic v2a demo archives. The Core policy explorer uses separately provisioned checkpoints, checksum receipts, and optional encoder weights. Live Write and Homes use a compatible project/runtime and the published benchmark binary. [Studio guide](../demo_videos_v2a/WEB_DEMO_GUIDE.md), [Evaluation quickstart](README.md)

## Recommended uses

Use Write for action success by skill and episode family. Use Homes for controlled appearance sensitivity with the same task within a home. Use Read dev for development and test for reporting. Report Q5 pairwise and all-eight agreement together with all-eight correctness. Use Hybrid for aligned reconstruction debugging or export validation on the released sample. Report the benchmark tag, protocol, case fingerprint, agent implementation digest, and per-pillar metrics. Offline reference results are CPU checks of released references, QA scoring, and geometry. Engine results measure action policies under simulation.

## Known limitations

The realism audit measured pooled reset-view distributions. Homes Pro reduced BabyView-encoder FDD from 1.15202 to 1.07069 relative to Core v2a, while web-encoder FDD increased from 1.39569 to 1.41988. Forcing maximum clutter left 79 of 100 matched shared-situation Head images pixel-identical. Homes Pro still had a mean Canny density of 0.02876 against 0.07260 in the aggregate reference. The same pooled real reference was used for situation-level estimates, so those gaps mix scene and activity composition with rendering differences. These statistics support visual comparison and offer limited evidence about dynamic realism, human motor development, or real-world transfer. [Realism audit](../v2b_realism_audit/REALISM_AUDIT_REPORT.md)

Read's frozen source demos were previously used in v2a training. The Read card records exposure to 78 of 135 test episodes in one published v2a budget-50 selection. Held-out claims require checking exposure to source episodes and gold data. Q1–Q4 are restricted to templated multiple-choice tasks. Q5 consistency alone can reward a systematically incorrect answer. The Hybrid harness scores one stationary export, with canonical instance IDs and an exact release graph comparison, so it is sensitive to representation conventions. The rendered Studio showcase provides category-level Write media and one default capture pair per home. Lighting references come from the archived home with the selected preset in the same situation. The live home reset accepts the selected crossed condition. [Read exposure audit](../v2b_read_qa/READ_BENCHMARK_CARD.md), [Hybrid scope](../v2b_hybrid_buffers/HYBRID_EXPORT_GUIDE.md)

## Maintenance and version control

Paper 1 is frozen at the `core-v2a-paper1` tag and commit `bdb0997f7172ed9c650603da9ba1a71b475261db`. Its harness entry uses a 24-case slice of the frozen scenario inventory. Use the frozen report and qualification protocol to reproduce Paper 1. v2b is tied to the `childplay-v2b` tag and unified binary receipt. Report changes to case definitions, references, or metrics through repository issues or pull requests with the affected version and evidence. A changed inventory produces a new case fingerprint. Keep published tables tied to their release and evaluation protocol. [Frozen report](../core_v2a_freeze/summary.md), [v2b release receipt](../childplay_v2b_release/unified_verification.json)

# ChildPlay Stationary Core v2a

**Final benchmark report**  
December 2026 · Della

## 1. Executive summary

BabyView DINOv3’s relative performance depended on the camera, demonstration budget, and transfer split. Its head-versus-fixed interaction with Web DINOv3 was **+4.98 [+1.06, +9.06] pp**, and its lead at 10 demos was **+5.42 [+1.66, +9.17] pp**. BabyView led on held-out categories by **+6.58 [+2.58, +10.50] pp**. The layout split favored Web DINOv3, and Web DINOv3 led over the full factorial when averaged across cells.

| Mode | 7A pooled | 8A log AUC | 8B category | 8C crop top-3 | 8D studio → crop |
| --- | --- | --- | --- | --- | --- |
| State | 84.7 [81.0, 88.0] | 73.8 [71.7, 75.8] | 65.0 [61.8, 68.2] | — | 91.3% → — |
| BabyView DINOv3 | 41.9 [38.9, 45.1] | 24.6 [22.7, 26.6] | 18.2 [15.7, 20.8] | 98.0 [96.5, 99.2] | 32.5% → 35.0% |
| Web DINOv3 | 46.4 [44.1, 48.9] | 24.9 [22.9, 26.9] | 11.6 [8.0, 15.3] | 92.9 [90.4, 95.5] | 40.5% → 37.8% |
| Web DINOv2 | 41.3 [38.1, 44.4] | 22.0 [20.4, 23.6] | 11.8 [9.8, 13.9] | 89.9 [86.9, 92.7] | 40.5% → 37.3% |
| Random DINOv3 | 29.8 [26.8, 33.0] | 19.5 [17.7, 21.4] | 16.1 [13.7, 18.5] | 61.9 [57.6, 65.9] | 27.7% → — |
| Raw RGB | 31.2 [27.1, 35.2] | 21.8 [19.8, 23.8] | 11.5 [9.4, 13.7] | 62.4 [58.1, 66.4] | 49.0% → — |
| Blind | 4.0 [2.5, 5.5] | 6.9 [5.5, 8.4] | 4.2 [2.9, 5.7] | — | 7.5% → — |

Table entries are percentages. Brackets show 95% confidence intervals. The 7A pooled rates reflect each mode’s measured cells. The 8D column uses novel-start reach and lift, with the studio-only references identified in Section 6. A dash marks an unavailable result.

**111,000 verified rollout entries** in the headline accounting combine 33,600 Task 7 entries, 36,000 Task 8 efficiency entries, 21,600 Task 8 held-out entries and 19,800 Task 9 entries. This sum counts 7,200 reused 50-demo evaluations in both 7A and 8A. Task 8 additionally verified 2,400 in-scene rollouts. Experiment 8C uses offline demonstration frames. [Exact estimates, intervals and source hashes](unified_metrics.json)

## 2. Simulator, visual audit and qualification

**Tasks 1–2 · Reset and renderer parity.** The reset audit disabled stale Chaos overlap-leaf caching and enabled deterministic solver ordering in the project config. The first RGB capture now receives a same-tick warm-up. Floor/push matched 78 history pairs and 13 comparisons to the archive. All 73 mirrored Vulkan episodes matched NullRHI physics, and fresh versus persistent policy-bleed tests had zero native deltas. [Reset audit](../reset_audit_v2/report.json)

**Tasks 3–4 · Visual audit and remediation.** Wider and repositioned fixed cameras, a darker matte tray and the revised floor-leg pose addressed workspace cropping, weak contrast and goal occlusion. On the fixed release, 111/111 NullRHI checks matched exactly. Proximity success ended 60 trajectories before physical contact. The median luma comparison uses matched starts in playroom/familiar and plain/neutral. [Paired render audit](../visual_fix_v2a/visibility_report.json) · [Post-fix determinism](../visual_fix_v2a/determinism_check.json)

| Audit metric | Before | After |
| --- | --- | --- |
| Expert successes | 89/90 | 90/90 |
| Exact immediate action replays | 81/90 | 90/90 |
| Median replay duration | 80.3 ms | 82.0 ms |
| Starts below 48 target pixels in either view | 201/400 | 0/400 |
| Observed contacts with zero target pixels in either view | 13/340 | 0/340 |
| Spoon lift luma gap, familiar (head / fixed) | 3.9 / 5.2 | 88.2 / 87.5 |
| Spoon lift luma gap, neutral (head / fixed) | 33.3 / 27.3 | 54.6 / 56.2 |
| Severe familiar spoon lift flags, head | 20/20 | 0/20 |
| Floor leg area in lower head view, start / contact | 12.43% / 14.54% | 0.49% / 1.22% |
| Maximum goal-edge overlap from the leg at reset | 4 px | 0 px |

**Tasks 5–6 · Frozen Core and preflight.** Floor and highchair each support reach, lift, push and open. The qualification gate required at least 95/100 expert successes and 5 exact action replays per pair. 113/132 passed. Negative controls gave 0/117 false positives overall and 0/60 in the eight core scenarios. The frozen dataset has 800 successful expert episodes with 100 per scenario, and every visual cell reuses the same actions and ticks. [Freeze manifest](../core_v2a_freeze/manifest.json) · [Demonstration manifest](../../benchmark_data/v2a/demos/manifest.json)

| Split | Qualified pairs | Expert starts | Exact replay checks |
| --- | --- | --- | --- |
| Train | 42/50 | 5,000 | 250/250 |
| Dev | 22/25 | 2,500 | 125/125 |
| Instance Test | 21/25 | 2,500 | 125/125 |
| Category Test | 28/32 | 3,200 | 160/160 |

The cue-fix sanity run left State at 84.7% macro success against a 90% fallback macro threshold, and Blind at 4.0%. The native cue-grounding preflight remained below its release gate. The completed experiments quantify these residual cue deficits. [Sanity and cue-swap gates](../sanity_v2a_cuefix/report.json)

## 3. Experiment 7A · Visual factorial

Each visual policy trained and ran in its assigned room, finish and camera. Paired conditions share physics and the evaluation start list. The four encoder modes cover all eight visual cells. Raw RGB covers the two playroom/familiar cameras. State and Blind contribute camera-independent reference estimates. Three policy seeds and 50 starts per scenario define the per-cell evaluation.

The BabyView minus Web DINOv3 gap averaged **−4.51 [−7.09, −1.91] pp**. The head-minus-fixed cost was -15.67 pp for BabyView and -20.65 pp for Web DINOv3. Their difference in those effects was **+4.98 [+1.06, +9.06] pp**. BabyView’s relative disadvantage shrank under the head camera, while both encoders had higher absolute success with fixed cameras. The heatmap shows that the camera trend varies across skills and postures. [Figure 1](./fig1_factorial_and_interactions.png) · [Figure 5](./fig5_cell_skill_heatmap.png) · [Task 7 analysis](../factorial_v2a/paired_analysis.json) · [Task 9 paired analysis](../web_dinov3_v2a/paired_analysis.json)

## 4. Experiment 8A · Sample efficiency

The 5, 10, 25, 50 and 100-demo budgets are nested prefixes of the same asset-balanced sequence. The 50-demo reference reuses 7A. At 10 demos BabyView achieved 18.2% against 12.8% for Web DINOv3, a paired lead of **+5.42 [+1.66, +9.17] pp**. At 100 demos the direction reversed with a BabyView-minus-Web gap of −7.83 [−14.50, −1.00] pp. BabyView highchair/lift rose from 4.7% to 72.7%.

Normalized log-budget AUC was **24.6% versus 24.9%** for BabyView and Web DINOv3. Its paired interval, −0.29 [−3.71, +2.85] pp, includes zero. Raw RGB rose to 30.8% at 50 demos and reached 31.1% at 100. The flattening is descriptive. [Figure 2](./fig2_sample_efficiency_curves.png) · [Sample-efficiency analysis](../efficiency_transfer_v2a/efficiency_analysis.json)

## 5. Experiment 8B · Held-out transfer

At 50 demos, novel starts vary the start while retaining the familiar training asset distribution. The instance split holds out variants, the category split holds out categories, and the layout split holds out layouts. The six-mode study and the Web DINOv3 extension use matched eligible starts. All rates macro-average the eight scenarios.

BabyView reached 18.2% on held-out categories, compared with 11.6% for Web DINOv3. Its advantage was **+6.58 [+2.58, +10.50] pp**. On held-out layouts Web DINOv3 led by **+7.67 [+1.67, +13.17] pp**. The reversal across splits describes how the released checkpoints generalize under these benchmark conditions. The individual split intervals address pairwise differences, and the report uses “double dissociation” descriptively. [Figure 3](./fig3_heldout_transfer.png) · [Held-out analysis](../efficiency_transfer_v2a/transfer_analysis.json)

## 6. Experiments 8C and 8D · Cue grounding

**Offline localization.** The reference probe caches all 800 demonstrations. The frame-zero localization assay uses 396 usable paired reach/lift queries with a different same-asset episode as the crop exemplar. BabyView improved from **7.3% to 55.8%** on top-1 and from **25.3% to 98.0%** on top-3. Web DINOv3 reached **92.9%** on crop top-3. The paired BabyView advantage on that probe was +5.05 [+2.53, +7.58] pp. The representation probes also report grouped out-of-fold ridge results for target position, hand-to-target distance and task progress. [Representation probes](../efficiency_transfer_v2a/representation_probes.json) · [Matched offline encoder probes](../web_dinov3_v2a/representation_probes_web_dinov3.json)

**Closed-loop intervention.** The experiment replaced the isolated studio image with a crop drawn from a training scene and refit the action head under each cue regime. Starts, demonstrations, action protocol and frozen encoder remained matched. The cue-swap split reverses target and foil roles in the simulator and scorer. The selected demo shows a matched timeout-to-success recovery. The table reports paired aggregate success gaps across all reach/lift scenarios. Positive gap change favors BabyView.

| Split | BabyView relative to | Studio gap (pp) | Crop gap (pp) | Gap change (pp) |
| --- | --- | --- | --- | --- |
| Novel Start | Web DINOv3 | −8.00 [−18.67, +2.84] | −2.83 [−13.00, +7.33] | +5.17 [−12.50, +20.00] |
| Novel Start | Web DINOv2 | −8.00 [−13.17, −3.00] | −2.33 [−7.67, +3.17] | +5.67 [−0.17, +11.67] |
| Swap Cue | Web DINOv3 | −15.17 [−24.50, −6.17] | −7.50 [−15.83, +1.00] | +7.67 [−6.00, +21.50] |
| Swap Cue | Web DINOv2 | −3.00 [−8.00, +2.17] | −1.50 [−7.33, +4.17] | +1.50 [−4.00, +6.83] |

Task 8 and Task 9 pairwise intervals use their recorded bootstrap designs. The crop-minus-studio changes in these between-encoder gaps all have intervals that include zero. The experiment isolates the effect of the cue regime, including retraining the head, on the benchmark. Random contributes both studio controls. State, RGB and Blind contribute the matched novel-start reference in the headline table. Only BabyView, Web DINOv3 and Web DINOv2 have trained in-scene policies here. [Figure 4](./fig4_cue_grounding_mechanism.png) · [Cue intervention analysis](../efficiency_transfer_v2a/in_scene_cue_ablation.json)

## 7. Demo video suite

The suite uses 1080p H.264 at 15 frames per second with a one-second outcome hold. Videos 1 and 2 come from frozen expert captures and display the verified terminal outcome over the last saved, preterminal view. Video 2 shows the same physics tick across all four room/finish files and both cameras.

| Clip | Runtime | Scenario, start and outcome |
| --- | --- | --- |
| [1. The eight core tasks](../demo_videos_v2a/demo_01_task_demonstrations.mp4) | 21.93 s | floor/reach (37) · floor/lift (43) · floor/push (94) · floor/open (1) · highchair/reach (68) · highchair/lift (67) · highchair/push (261) · highchair/open (52) |
| [2. Same-tick visual factorial](../demo_videos_v2a/demo_02_visual_factorial_cells.mp4) | 3.80 s | floor/push · `train` · start 94 · four paired captures |
| [3. Learning with 5 to 100 demonstrations](../demo_videos_v2a/demo_03_learning_progression.mp4) | 12.13 s | floor/push · `novel_start` · start 100054 · policy 1 · Timeout (85) / Timeout (85) / Success (60) / Success (43)<br>highchair/lift · `novel_start` · start 100004 · policy 2 · Timeout (65) / Timeout (65) / Success (33) / Success (25) |
| [4. Three encoders, matched starts](../demo_videos_v2a/demo_04_encoder_comparison_bv_vs_dv3_vs_dv2.mp4) | 10.60 s | highchair/push · `category_test` · start 120001 · policy 0 · Success (39) / Timeout (85) / Timeout (85)<br>highchair/reach · `novel_start` · start 100029 · policy 0 · Success (8) / Timeout (42) / Timeout (42) |
| [5. Changing the target cue](../demo_videos_v2a/demo_05_studio_vs_inscene_cue.mp4) | 5.40 s | highchair/lift · `novel_start` · start 100011 · policy 1 · Timeout (65) / Success (21) |

Live statuses appear in video panel order, with terminal decision counts in parentheses. Videos 3–5 reproduce the exact recorded outcomes and initial frame hashes for all 16 panels. Video 3 shows slower success at 25 demos on both selected starts. Video 4 selects two examples favorable to BabyView. Video 5 compares the paired policy heads with their original training cue conditions. These selections illustrate the effects reported on aggregate in Sections 3–6. [Video manifest with checkpoints and SHA-256](../demo_videos_v2a/video_manifest.json) · [Contact sheet](../demo_videos_v2a/demo_videos_preview.png)

## 8. Limitations and scope

- **Checkpoint comparison.** BabyView and Web DINOv3 share the ViT-B/16 architecture, action-head design, and benchmark protocol. Pretraining scale, data curation and objective can still differ. This benchmark cannot isolate a causal effect of childhood experience. Web DINOv3 uses the released LVD-1689M checkpoint trained on 1.69 billion web images.
- **Camera treatment.** The stationary fixed cameras use 80° on the floor and 57° at the highchair. The head camera uses 90°. The camera manipulation changes viewpoint, framing and FOV together. Floor head orientation also moves with arm-command-driven lean.
- **Qualification and controls.** Held-out tests generalize within the expert-qualified asset and layout populations. The observations, object geometries and controllers belong to the eight stationary tasks. Table, place, crawl and walk are deferred.
- **Behavioral validation.** Human two-reviewer BabyView coding is pending at 0/40 floor and 0/40 highchair examples. [Human review status](../benchmark_v2/annotation_review.json)
- **Statistical scope.** The quoted intervals are nominal 95% bootstrap intervals. They quantify variability under the recorded resampling design, and simultaneous coverage across all cells or all comparisons is unspecified. Cue localization and closed-loop score use different endpoints and sampled populations.

## 9. Reproducibility and compute ledger

The experiments used 1,600 policy updates, chunk length 4, 2 executed actions per inference, history 1, aligned body encoding and demo-bounded actions. Policy seeds were 0, 1, 2. Bootstrap designs in the frozen sources are preserved. Task 7 crosses policy seeds and resets with shared cell pairing. Task 8 resamples starts within scenario after averaging policy seeds. Task 9 crosses policy seed and scenario-stratified reset resamples. Web DINOv3 cue-group intervals and RGB localization intervals reuse Task 9’s procedure on the verified rollout rows and per-episode probe scores. [Methods and exact metrics](unified_metrics.json)

| Mode | Repository and revision | Weights |
| --- | --- | --- |
| BabyView DINOv3 | `mcxfrank/babyview-dino-vitb16`<br>`48d3c73ccaedcc4d63d3ec5945197994459fd211` | checkpoint |
| Web DINOv3 | `facebook/dinov3-vitb16-pretrain-lvd1689m`<br>`5931719e67bbdb9737e363e781fb0c67687896bc` | checkpoint |
| Web DINOv2 | `facebook/dinov2-base`<br>`f9e44c814b77203eaa57a6bdbbd535f21ede1415` | checkpoint |
| Random DINOv3 | `mcxfrank/babyview-dino-vitb16`<br>`48d3c73ccaedcc4d63d3ec5945197994459fd211` | random seed 191 |

Web DINOv3’s pinned snapshot was offline-unavailable during the initial freeze and verified in Task 9. State, Raw RGB and Blind use no Hugging Face weights. Random uses the pinned BabyView architecture and seed 191. Audit versions were Python 3.12.12, PyTorch 2.10.0+cu130 and Transformers 5.2.0. [Encoder audit record](../core_v2a_freeze/manifest.json) · [Task 9 checkpoint verification](../web_dinov3_v2a/paired_analysis.json)

**Compute and cost.** The new live videos used one ailab H200 with CUDA encoder inference and offscreen Vulkan, adapter 0, `-norhithread`, on `della-i22g1`. The script requested `gpu-short` and a 45-minute limit. Slurm recorded `COMPLETED` with exit code `0:0`, elapsed `00:02:48` and effective QoS `gpu-test`. Task 10 used $0.00 in Lambda compute. The prior v1 cumulative estimate was **$1.62**, plus **$0.00** for v2, for **$1.62 of the $100 ceiling**. The v1 ledger records estimates through confirmed shutdown and has no invoice verification. [Lambda cost ledger](../benchmark_v1/cloud_cost.json)

**Build commands.** Start at the repository root. Use the following environment and Python entry points. Install `imageio` and `imageio-ffmpeg` for the videos, and `WeasyPrint` for the PDF, into a writable dependency directory on Della. The batch script mounts the project and Unreal Engine read-only and permits writes to the new demo output directory. [Render script](../../benchmark_v2/make_demo_videos_v2a.py) · [Batch script](../../benchmark_v2/make_demo_videos_v2a.sbatch) · [Report script](../../benchmark_v2/make_final_report_v2a.py)

```bash
unset HF_TOKEN HUGGING_FACE_HUB_TOKEN
export HF_HOME=/scratch/gpfs/BRENDEN/changho/hf_home
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1
python=/home/cs1095/.conda/envs/dinov3/bin/python
export TASK10_VIDEO_DEPS=/scratch/gpfs/BRENDEN/changho/.task10-python
export PYTHONPATH="$TASK10_VIDEO_DEPS:/scratch/gpfs/BRENDEN/changho/.task10-pdf"
"$python" -B -m pilot.unreal.benchmark_v2.make_demo_videos_v2a frozen
sbatch --qos=gpu-short --output="$PWD/pilot/unreal/results/demo_videos_v2a/slurm-%j.log"     pilot/unreal/benchmark_v2/make_demo_videos_v2a.sbatch
# After the render completes
"$python" -B -m pilot.unreal.benchmark_v2.make_final_report_v2a
```

## Appendix A. Della submissions

Historical launch receipts carry the individual array task IDs, hardware and execution details. The table gives the parent submissions and recorded worker IDs.

| Stage | Slurm job IDs | Source |
| --- | --- | --- |
| Reset audit | 18694117, 18694118, 18694119 | [Reset jobs](../reset_audit_v2/della_jobs.log) |
| Initial visual audit | 18696317, 18696522, 18696524, 18696797, 18696807, 18697050 | [Visual capture receipts](../motion_visibility_audit/report.json) |
| Post-fix visual audit | 18710581, 18710582 | [Visual capture receipts](../visual_fix_v2a/visibility_report.json) |
| Post-fix determinism | 18711607 | [Audit receipt](../visual_fix_v2a/determinism_check.json) |
| Freeze qualification and controls | 18712671, 18712767, 18712768, 18712769, 18712838, 18712839, 18713205 | [Freeze manifest](../core_v2a_freeze/manifest.json) |
| Task 6 preflight and demo collection | 18719333, 18719447, 18719448, 18719449, 18719450, 18719462, 18719463, 18719464, 18719465, 18719466, 18719467, 18719468, 18719469, 18720579, 18720580, 18720581, 18720582, 18720584, 18720585, 18720586, 18720587, 18720588, 18720589, 18720590, 18720591, 18720592, 18720900 | [Task 6 receipts](../sanity_v2a/report.json) |
| Task 6d cue-fix rerun | 18719333, 18722480, 18722481, 18722482, 18722483, 18722612, 18722613, 18722614, 18722615, 18722616, 18722617, 18722618, 18722619, 18722785, 18722787, 18722788, 18722927, 18722928, 18722929, 18722930, 18722931, 18723161, 18724062, 18727084, 18727102 | [Task 6d receipts](../sanity_v2a_cuefix/report.json) |
| Task 7 cache attempts | 18728212, 18728337 | [Submission ledger](../factorial_v2a/slurm_submissions.json) |
| Task 7 fit attempts | 18728343, 18728531 | [Submission ledger](../factorial_v2a/slurm_submissions.json) |
| Task 7 rollouts attempts | 18728345, 18728580, 18732563, 18738925 | [Submission ledger](../factorial_v2a/slurm_submissions.json) |
| Task 7 render device loss attempts | 18729950, 18730055, 18730174, 18731892 | [Submission ledger](../factorial_v2a/slurm_submissions.json) |
| Task 7 videos attempts | 18728375, 18728489 | [Submission ledger](../factorial_v2a/slurm_submissions.json) |
| Task 7 analysis attempts | 18728448, 18728581, 18738926 | [Submission ledger](../factorial_v2a/slurm_submissions.json) |
| Task 8 gates and probes | gate 18732863, probes 18733030, probes 18733284 | [Submission ledger](../efficiency_transfer_v2a/slurm_submissions.json) |
| Task 8 wave 0 | cache-missing 18734594, fit-gpu 18734595, fit-cpu 18734596, rollouts-cpu-transfer 18734597, rollouts-cpu-efficiency 18734598, probes-full 18734599, rollouts-8d 18734600, rollouts-8ab 18734601, finish 18734602 | [Submission ledger](../efficiency_transfer_v2a/slurm_submissions.json) |
| Task 8 wave 1 | rollouts-cpu-transfer 18737623, rollouts-cpu-efficiency 18737624, rollouts-8d 18737625, rollouts-8ab 18737626, finish 18737627 | [Submission ledger](../efficiency_transfer_v2a/slurm_submissions.json) |
| Task 8 wave 2 | rollouts-cpu-transfer 18745293, rollouts-8ab 18745294, finish 18745295 | [Submission ledger](../efficiency_transfer_v2a/slurm_submissions.json) |
| Task 9 wave 0 | cache 18743971, probes 18743972, fit 18743973, rollouts 18743974, finish 18743975 | [Submission ledger](../web_dinov3_v2a/slurm_submissions.json) |
| Task 10 H200 render | 18752132 | [Batch output](../demo_videos_v2a/slurm-18752132.log) |

## Appendix B. Frozen SHA-256 inventory

| Frozen artifact | SHA-256 |
| --- | --- |
| [`Binaries/Linux/libUnrealEditor-ChildReach.so`](../../Binaries/Linux/libUnrealEditor-ChildReach.so) | `9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde` |
| [`Config/DefaultEngine.ini`](../../Config/DefaultEngine.ini) | `6d44727dfed517530ff1fe7918b804717c0eb7167b9a5b0af41fc3deb32ff896` |
| [`Content/PlayV2/arm_skin.bin`](../../Content/PlayV2/arm_skin.bin) | `306b585e72b5d8bd3a267b2d2e3ff5cd8dfe1357e2980bfdd3cdd15a3d547dde` |
| [`Content/PlayV2/assets.json`](../../Content/PlayV2/assets.json) | `45a32d5bd765ff4b7721e9261e7d98436850a5ba517f43a86ea3cb9a2d412cf0` |
| [`Content/PlayV2/chair.bin`](../../Content/PlayV2/chair.bin) | `bcf3e17776757e59525f7b94bfcd07c8019cdfa8fbb56be1d21e156a3ee6f01d` |
| [`Content/PlayV2/floor.bin`](../../Content/PlayV2/floor.bin) | `cc5ee1f0442b779f6f750ed2b19c9fcb203dead6fd07973c8d9c062483922837` |
| [`benchmark/environment.py`](../../benchmark/environment.py) | `3b1b0f3be683cfb1d6496d288f8f0494224884644c4cd2de5f7699e0998d6470` |
| [`benchmark_v2/catalog.py`](../../benchmark_v2/catalog.py) | `aa6a8844784405ddae581c56ca69f6cfccee59bdb04ed6cb70fea78a75d5476f` |
| [`benchmark_v2/environment.py`](../../benchmark_v2/environment.py) | `9b3c43dac2def5276293149329564626a56bdc2c4d7aaedc37650c7c6c0e9f75` |
| [`benchmark_v2/expert.py`](../../benchmark_v2/expert.py) | `f4564a40f3f0bdfe1b25703311d4d5dc58fe6172b31bf45d7c3a2df23d23215c` |
| [`benchmark_v2/negative_controls.py`](../../benchmark_v2/negative_controls.py) | `07fef5d2a787445a343ec04869a4b1ed396247f16e96bb7fb5ee8857e0757d8b` |
| [`benchmark_v2/qualify.py`](../../benchmark_v2/qualify.py) | `14ebec63b5d97615d562bc2f3e6ca3968dbe4e10960441bf403e2ceb693a6304` |
| [`benchmark_v2/qualify_core_v2a.py`](../../benchmark_v2/qualify_core_v2a.py) | `803ccade95b342a74736c7a6be158e8e537727cc41044ac5b223d6f73505dc11` |
| [`benchmark_v2/scenery.py`](../../benchmark_v2/scenery.py) | `8e699f92f824eb0187040db437c58936d50f96e51c4765a7ac1fee19a924dca2` |
| [Frozen 800-demo manifest](../../benchmark_data/v2a/demos/manifest.json) | `394f72e2762c5adde5c9cdbacc1a95dae64ea844f61fc5d0c6596c43fc158b48` |
| [Core freeze manifest](../core_v2a_freeze/manifest.json) | `805bfd6e773996c3c3a8658a68139c5bc7bd32b2aabf3b374e993d4004c53be3` |
| [ailab Vulkan parity receipt](../sanity_v2a/work/vulkan-parity-ailab.json) | `b7dadbb8aabc14c6fbb3e923f3c82178c0237ad40c29440e580629db1bf9ebed` |

## Figure 1. Visual factorial and paired interaction estimates

![Visual factorial and paired interaction estimates](fig1_factorial_and_interactions.png)

## Figure 2. Sample-efficiency curves and 95% confidence bands

![Sample-efficiency curves and 95% confidence bands](fig2_sample_efficiency_curves.png)

## Figure 3. Matched held-out transfer by split

![Matched held-out transfer by split](fig3_heldout_transfer.png)

## Figure 4. Cue-grounding probes and closed-loop intervention

![Cue-grounding probes and closed-loop intervention](fig4_cue_grounding_mechanism.png)

## Figure 5. Signed cell-by-scenario success differences

![Signed cell-by-scenario success differences](fig5_cell_skill_heatmap.png)

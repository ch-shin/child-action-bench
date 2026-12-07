# ChildPlay v3: Data Generation & Evaluation Pipeline Guide

This guide explains the architecture of the **ChildPlay v3** simulator, how verified demonstration datasets are generated, how frozen visual representations are evaluated via the standardized Attentive Probe, and how collaborators can add new encoders or tasks.

---

## 1. Overall Data Generation Architecture

ChildPlay v3 generates physically simulated, visually verified toddler interaction demonstrations in four stages:

```text
[1. Asset & Affordance Catalog]      assets.py · catalog.py · cues.py
               │                     186 objects (31 cats × 6 instances) + 8 fixtures
               ▼
[2. Toddler Embodiment & Homes]      environment.py · babyview_envs.py · babyview_homes_v3.py
               │                     UE 5.8.3 Chaos physics · 4 room themes · Head + Fixed cams
               ▼
[3. Scripted Expert & Collection]    expert.py · collect_v3_dataset.py · collect_v3_ailab.sbatch
               │                     Phase-based IK expert · deterministic seeds · 5,520 demos
               ▼
[4. Physics, Visual & Blind Audit]   audit_v3_dataset.py · blind-policy falsification gate
                                     100% contact-sheet check · Blind mean = 2.6% on 12 tasks
```

### Stage 1 — Asset Catalog, Affordances, and Splits (`catalog.py`, `assets.py`, `cues.py`)
- **Asset inventory:** `pilot/unreal/Content/PlayV2/assets.json` defines **186 catalog objects** across **31 everyday categories** (`6` distinct visual/geometric variants `0..5` per category) plus **8 interactive fixtures** (`6` placement baskets, `1` stacking base, `1` ring-insertion peg).
- **Affordance matching:** Each asset lists physically valid skills (`pour` → cups/bottles/sippies; `roll` → balls/cylinders; `open_book` → hinged books; `pull_drawer` → drawers; `bimanual_lift` → wide bins/baskets).
- **46 scenarios across 4 skill families:**
  - *Basic Manipulation (24):* `reach`, `lift`, `push`, `place`, `open`
  - *Functional Object Use (14):* `roll`, `open_book`, `pour`, `pull_drawer`, `stack`, `insert`
  - *Two-Handed Actions (4):* `bimanual_lift`, `hold_and_open`
  - *Crawling & Walking (4):* `crawl/reach`, `crawl/lift`, `walk/reach`, `walk/lift`
- **Systematic evaluation splits (`SPLITS` in `catalog.py`):**
  - `train` (`variants 0–3`), `dev` (`variant 4`)
  - **Unseen Layout (`novel_start`):** training variants (`0–3`) in unseen positions, slots, and room layouts
  - **Unseen Instance (`instance_test`):** held-out `variant 5` from familiar categories
  - **Unseen Category (`category_test`):** held-out categories withheld entirely from training (`shoe`, `remote`, `toothbrush`, `case`, and `bin` as unseen placement container)
- **Studio Goal Cues (`cues.py`):** Each object has a pre-rendered isolated studio cue image (`Content/PlayV2/cues/<asset>_familiar.png`) paired with scenes containing both a cued target and a distractor foil from a different category.

### Stage 2 — Articulated Toddler Body & Indoor Home Environments (`environment.py`, `babyview_envs.py`)
- **Simulator:** Unreal Engine 5.8.3 with native Chaos rigid-body physics, driven over a local TCP/IPC bridge by `ChildPlay` in `environment.py`.
- **Contexts & postures:** Six stationary home contexts (`floor`, `highchair`, `table`, `shelf`, `book_nook`, `stroller`) and two whole-body locomotion routes (`crawl`, `walk`), rendered across **4 indoor home themes** (`warm_living_room`, `bright_kitchen_dinette`, `wood_play_nook`, `cozy_nursery`).
- **Action spaces:**
  - `7D` single-arm (`dx, dy, dz, droll, dpitch, dyaw, gripper`)
  - `8D` two-handed (`left xyz + grip`, `right xyz + grip`)
  - `9D` crawling/walking + manipulation (`7D arm + 2D planar base velocity/heading`)
- **Synchronized cameras:** Every step can render both the toddler's first-person **Egocentric (`Head`)** RGB view and a matched **Third-Person (`Fixed`)** room view (`168×224` uint8 RGB).

### Stage 3 — Scripted Expert & Shardable Demonstration Collection (`expert.py`, `collect_v3_dataset.py`)
- **Expert controller (`expert.py`):** A deterministic phase-based inverse-kinematics expert computes grasp offsets from exact object bounds/hulls (`opposed_grasp`, lid/book hinges, drawer handles, lower-cup pouring grasps, bimanual handle grasps, and crawl/walk approach waypoints).
- **Deterministic collection (`collect_v3_dataset.py`):**
  - Uses fixed per-split seed bases (`train: 0`, `dev: 64000`, `novel_start: 100000`, `instance_test: 110000`, `category_test: 120000`) and cycles evenly across all 4 indoor room themes.
  - Supports SLURM array sharding (`--shard-index` / `--num-shards`), atomic writes, resume skipping, and automatic retries on rare physics instabilities.
  - **Released dataset (`v3_dataset`):** `46` scenarios × (`100` train + `20` dev) = **`5,520` verified episodes** (`4,600` train + `920` dev).
- **Per-episode directory schema:**
  ```text
  v3_dataset/{train,dev}/<context>/<skill>/ep_0000/
  ├── frames.npz      # head (T,168,224,3), fixed (T,168,224,3), cue (168,224,3), tick (T,)
  ├── controls.npz    # action (T,d_act), proprio (T,12), [left_proprio (T,7)], state (T,21), tick (T,)
  └── episode.json    # scenario, split, seed, env_id, asset, target_slot, instruction, success, n
  ```

### Stage 4 — Quality Verification & Blind-Shortcut Auditing (`audit_v3_dataset.py`)
- Every scenario passes automated qualification (`98.2%` pass rate across `2,352` physics checks, `0` wrong-target demonstrations) and visual contact-sheet inspection (`start` & `terminal` frames in both `Head` and `Fixed` views).
- Before locking canonical benchmark numbers, we run a **blind-policy falsification gate** (training a body-state-only `Blind` policy on 100 demos) to verify that every evaluated task genuinely requires vision. This audit caught a tight-slot shortcut in `table/pull_drawer` (`88%` blind), which we fixed in `catalog.py` (widening horizontal slots to `±6.25 cm` with opposite foil placement), dropping `Blind` to `0.0%` while preserving `60–70%` visual policy success.

---

## 2. Visuomotor Evaluation Pipeline (`attentive_probe.py`)

### Canonical 12-Scenario Evaluation Suite
The canonical benchmark evaluates **12 visually gated scenarios** balanced cleanly (`4 + 4 + 2 + 2`) across all four skill families:
- **Basic Manipulation (4, all with Unseen Category):** `floor/reach`, `floor/lift`, `highchair/place`, `table/push`
- **Functional Object Use (4):** `floor/stack`, `floor/roll`, `highchair/pour`, `table/pull_drawer`
- **Two-Handed Actions (2):** `floor/bimanual_lift`, `table/bimanual_lift`
- **Crawling & Walking (2, both with Unseen Category):** `crawl/lift`, `walk/lift`

### Standardized 1-Layer Attentive Probe
To isolate visual representation quality without confounding head capacity:
1. **Frozen encoder + matched token grid (`VisionBackbone`):** Images are bilinearly resized to `224×224` using each encoder's native normalization. CLS and register tokens are removed, and ViT-B/14 (`16×16`) grids are adaptively pooled to match ViT-B/16 (`14×14`, i.e., `196 × 768` spatial tokens). `Raw RGB` reshapes normalized pixels directly into `16×16×3 = 768`-D patches (exact ViT-B/16 Layer-0 interface, zero CNN layers).
2. **Identical trainable probe (`AttentivePolicy`):** Parameter-free `LayerNorm` → shared Siamese `Linear(768→128)` + fixed 2D sinusoidal positional embeddings → 1-layer 4-head cross-attention queried by `[goal cue, body state, 2 learned queries]` → 2-layer GELU MLP predicting a 4-step action chunk (`chunk_size=4, exec_steps=2`). Every visual model (including `Raw RGB`) trains `375,836`–`379,936` parameters.
3. **Training & rollout:** AdamW (`lr=1e-3 → 1e-4` cosine, `wd=1e-2`, batch `96`, `1,600` updates) across `10, 25, 50, 100` demonstrations and `3` seeds (`0, 1, 2`), evaluated interactively over `20` unseen episodes per split (`novel_start`, `instance_test`, `category_test`).
4. **Built-in sensitivity flags:** `--grid-size 16` (native ViT-B/14 grid check) and `--head-type pooled_mlp` (mean-pooled MLP readout check).

### How to Add a New Visual Encoder (Collaborator Recipe)
Adding a new frozen backbone to `pilot/unreal/benchmark_v2/attentive_probe.py` takes ~15 lines:
1. Add your model key (e.g., `"my-encoder"`) to `BACKBONES` (line 43).
2. In `VisionBackbone.__init__`, load your frozen checkpoint (`eval().requires_grad_(False)`) and set `self.mean`, `self.std`, and `self.kind`.
3. In `VisionBackbone.__call__`, return a spatial patch tensor of shape `(B, grid_size * grid_size, embed_dim)` (if `embed_dim != 768`, pass `embed_dim` through to `AttentivePolicy`).
4. Run via `run_attentive_probe_ailab.sbatch` with `MODES="my-encoder"` — token caching (`_token_cache_14x14`), sharding, resume skipping, and JSON logging work automatically!

---

## 3. Reproducing Paper v3 (`paper/v3/`)

- **Manuscript sources:** `paper/v3/main.tex`, `paper/v3/sections/`, `paper/v3/ref.bib`
- **Deterministic figure scripts:**
  - `paper/v3/figures/make_fig1.py` → `fig1_teaser.{pdf,png}` (renders real `v3_dataset` frames & studio cues)
  - `paper/v3/figures/make_fig2_probe.py` → `fig2_probe.{pdf,png}` (single-column Attentive Probe schematic)
  - `paper/v3/figures/make_experiment_options.py` → computes exact paired bootstrap 95% CIs from canonical JSONs and renders `fig3_scaling`, `fig4_skills_errors`, `fig5_perspective`, and Table 2 LaTeX.
- **Snapshot of exact canonical metrics:** `paper/v3/figures/options/current_metrics_snapshot.json`

---

## 4. Della Cluster (`ailab`) & Shared Storage Notes

- **Shared lab assets (`/scratch/gpfs/BRENDEN/datasets/child-action-bench/`):**
  - `UE_5.8.3/` — Unreal Engine 5.8.3 Linux runtime (default `UE_ROOT` in all `.sbatch` scripts).
  - `v3_dataset/` — Verified `5,520`-episode train/dev dataset + precomputed `_token_cache_14x14/` patch-token caches (default `DATASET`).
  - `canonical/` — Full `2,448/2,448` canonical egocentric (`r01_v3_attentive_8x12`), third-person (`r02_v3_fixed_7x12`), and ablation (`a01_grid16_ablation`, `a02_pooled_mlp_ablation`) JSON results.
  - `demos/` — Full archive of v3 and legacy v2b showcase MP4 videos (compact v3 clips are also committed in `docs/demos/`).
  - Pre-cached HuggingFace weights live at `/scratch/gpfs/BRENDEN/huggingface/hub` (`HF_HUB_CACHE`); when running outside Della with internet access (`HF_HUB_OFFLINE=0`), `attentive_probe.py` automatically downloads checkpoints from HuggingFace Hub.
- **Bubblewrap & Vulkan:** `run_attentive_probe_ailab.sbatch` and `collect_v3_ailab.sbatch` isolate Unreal's DDC/shader cache per job under `$OUT_DIR/_runtime/job_<id>` inside `bwrap` + `xvfb-run` with `CHILD_VULKAN_ADAPTER` auto-detected per GPU. Run `mkdir -p logs` in your submit directory before `sbatch` so SLURM logs write cleanly.
- **Node hygiene:** Known bad/flaky Vulkan nodes (`della-i19g[1-3],della-i20g[1-3],della-i21g1,della-i21g2,della-i22g[1-3],della-i23g2,della-i24g3`) are excluded by default in `#SBATCH --exclude`. Avoid landing >4 concurrent Unreal cold-starts on one node simultaneously.
- **Git hygiene:** Heavy multi-GB artifacts (`v3_dataset/`, `_token_cache_14x14/`, raw canonical rollout JSONs, `UE_5.8.3/`) stay in `/scratch/gpfs/BRENDEN/datasets/child-action-bench/` and are excluded via `.gitignore`.

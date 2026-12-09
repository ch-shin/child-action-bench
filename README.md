# ChildPlay: Evaluating Developmental Visual Representations for Embodied Action

**ChildPlay (v3)** is a physics-simulated egocentric embodied action benchmark for toddlers built on Unreal Engine 5.8.3 (Chaos physics). It evaluates whether visual representations learned from child head-mounted video (e.g., SAYCam, BabyView) support learning everyday manipulation, two-handed actions, and crawling/walking in indoor home environments.

- **Paper draft (CCN 8-page Proceedings):** [`paper/v3/main.pdf`](paper/v3/main.pdf) · sources in [`paper/v3/`](paper/v3/)
- **Interactive Web Page & v3 Demos:** [`docs/index.html`](docs/index.html) · MP4 showcase clips in [`docs/demos/`](docs/demos/)
- **Pipeline & Data Generation Guide:** [`docs/V3_PIPELINE.md`](docs/V3_PIPELINE.md)
- **Experiment Ledger:** [`RESEARCH_LEDGER.md`](RESEARCH_LEDGER.md)

---

## Demos

Four compact **ChildPlay v3** showcase videos are included directly in the repository under [`docs/demos/`](docs/demos/) (and embedded in [`docs/index.html`](docs/index.html)):

| Video | Contents |
| :--- | :--- |
| [`docs/demos/v3_homes_pro_hd_4situations.mp4`](docs/demos/v3_homes_pro_hd_4situations.mp4) | Egocentric & room views across the 4 indoor home themes |
| [`docs/demos/v3_new_skills_and_bimanual.mp4`](docs/demos/v3_new_skills_and_bimanual.mp4) | Two-handed actions (`8D`) and crawling/walking (`9D`) episodes |
| [`docs/demos/v3_new_affordance_skills.mp4`](docs/demos/v3_new_affordance_skills.mp4) | Functional object use (`pour`, `stack`, `roll`, `pull_drawer`) |
| [`docs/demos/v3_diverse_objects_showcase.mp4`](docs/demos/v3_diverse_objects_showcase.mp4) | 31 everyday object categories & systematic generalization splits |

Additional/heavier v3 demo videos are stored on Della at `/scratch/gpfs/BRENDEN/datasets/child-action-bench/demos/`.

### ChildPlay v3 Interactive Studio
Browse v3 demos, paper results, and `v3_dataset` episodes on CPU, or step through all 46 v3 scenarios live in Unreal Engine 5.8.3:

```bash
# CPU-only (v3 demos, canonical results, and v3_dataset episode browser):
python -m pilot.unreal.benchmark_v2.interactive_demo --replay-only

# Live Unreal 5.8.3 arena on a Della GPU node (all 46 v3 scenarios + Homes Pro HD):
mkdir -p logs && sbatch pilot/unreal/benchmark_v2/launch_interactive_demo.sbatch
# Follow the printed SSH tunnel command and open http://127.0.0.1:8765
```

### Updating & Regenerating Videos (v3)
**ChildPlay v3** is the latest version (core code lives in `pilot/unreal/benchmark_v2/`). Which files to edit depends on what you want to change:

- **Showcase `.mp4` clips (`docs/demos/` & `docs/index.html`):** [`render_v3_unified_showcase.py`](pilot/unreal/benchmark_v2/render_v3_unified_showcase.py) (`v3_homes_pro_hd_4situations`, `v3_new_skills_and_bimanual`) and [`render_v3_affordances_showcase.py`](pilot/unreal/benchmark_v2/render_v3_affordances_showcase.py) (`v3_new_affordance_skills`, `v3_diverse_objects_showcase`).
- **Dataset episode frames (`v3_dataset/.../frames.npz`):** [`collect_v3_dataset.py`](pilot/unreal/benchmark_v2/collect_v3_dataset.py) and [`collect_v3_ailab.sbatch`](pilot/unreal/benchmark_v2/collect_v3_ailab.sbatch).
- **Homes Pro HD rooms, lighting, & surfaces:** [`babyview_homes_v3.py`](pilot/unreal/benchmark_v2/babyview_homes_v3.py) (HD styles, inlays, props), [`babyview_envs.py`](pilot/unreal/benchmark_v2/babyview_envs.py) (scene compilation & `light_preset`), [`scenery.py`](pilot/unreal/benchmark_v2/scenery.py) (room layout & furniture), and `pilot/unreal/benchmark_v2/scene_programs/homes_pro/*.json` (palettes).
- **Exposure, resolution, & FPS:** [`environment.py`](pilot/unreal/benchmark_v2/environment.py) (`-BenchEV`, `-BenchGain`) and [`pilot/unreal/benchmark/environment.py`](pilot/unreal/benchmark/environment.py) (`-ResX`, `-ResY`, `-fps`).
- **Tasks, objects, & expert motion:** [`catalog.py`](pilot/unreal/benchmark_v2/catalog.py), [`assets.py`](pilot/unreal/benchmark_v2/assets.py), and [`expert.py`](pilot/unreal/benchmark_v2/expert.py).
- **Avatar, camera pose/FOV, or lighting presets:** C++ sources in `pilot/unreal/Source/ChildReach/` (`ChildPlayMode.cpp`, `ChildPlayPose.cpp`, `ChildCrawlRig.cpp`; requires rebuilding the Unreal target).

---

## Shared Assets & Installation

### Shared Storage (Princeton Della · `brenden` group)
Heavy runtime binaries, pre-collected demonstrations, canonical evaluation outputs, and showcase videos are hosted in shared GPFS storage:

```text
/scratch/gpfs/BRENDEN/datasets/child-action-bench/
├── UE_5.8.3/     # Unreal Engine 5.8.3 Linux runtime (default UE_ROOT)
├── v3_dataset/   # 5,520 verified train/dev demos (Head & Fixed) + 14x14 token caches
├── canonical/    # 2,448/2,448 canonical Head + Fixed probe results & P2a/P2b ablations
└── demos/        # v3 showcase MP4 videos
```

Pre-cached HuggingFace encoder checkpoints are shared at `/scratch/gpfs/BRENDEN/huggingface/hub` (`HF_HUB_CACHE`). All `.sbatch` and paper figure scripts auto-detect `/scratch/gpfs/BRENDEN/datasets/child-action-bench` via `CHILDPLAY_SHARED`.

### External Collaborators (Outside Della)
1. **Python dependencies:** Install PyTorch matching your CUDA toolkit, then:
   ```bash
   pip install -r requirements.txt
   ```
2. **Unreal Engine 5.8.3:** Install Linux Unreal Engine 5.8.3 from Epic Games and set `export UE_ROOT=/path/to/UE_5.8.3`. (All project assets, meshes, scenes, and goal cues live in `pilot/unreal/Content/` in this repo.)
3. **Vision encoders:** `pilot/unreal/benchmark_v2/attentive_probe.py` checks local HuggingFace cache first and automatically downloads from HuggingFace when online (`HF_HUB_OFFLINE=0`). Note that `facebook/dinov3-vitb16-pretrain-lvd1689m` is gated on HuggingFace and requires `hf auth login`.
4. **Demonstrations:** Generate `v3_dataset` from scratch via `pilot/unreal/benchmark_v2/collect_v3_dataset.py` (see [`docs/V3_PIPELINE.md`](docs/V3_PIPELINE.md)).

---

## Repository Map

| Path | Purpose |
| :--- | :--- |
| `pilot/unreal/benchmark_v2/` | **Core v3 simulator, data generator, and evaluation pipeline** *(latest; folder name retained)* |
| ├─ `catalog.py`, `assets.py`, `cues.py` | 46 scenarios, 186 objects (31 categories × 6 instances) + 8 fixtures, affordances, and evaluation splits |
| ├─ `environment.py`, `babyview_envs.py`, `babyview_homes_v3.py`, `scenery.py` | Unreal UE 5.8.3 Chaos interface, articulated toddler body, 4 Homes Pro HD indoor themes, Head & Fixed cameras |
| ├─ `expert.py`, `collect_v3_dataset.py`, `audit_v3_dataset.py` | Scripted IK expert, shardable demonstration collector (`5,520` demos), and visual/physics quality audit |
| ├─ `render_v3_unified_showcase.py`, `render_v3_affordances_showcase.py` | v3 showcase MP4 renderers (`docs/demos/`) |
| ├─ `attentive_probe.py`, `run_attentive_probe_ailab.sbatch` | Standardized 1-layer Cross-Attention Attentive Probe, 9 model interfaces, and SLURM evaluation harness |
| ├─ `interactive_demo.py`, `launch_interactive_demo.sbatch` | ChildPlay v3 Interactive Studio (v3 demos/results, `v3_dataset` browser, and live 46-scenario Unreal arena) |
| └─ `make_r01_report.py`, `make_camera_report.py` | Statistical analysis & paired bootstrap reporting scripts |
| `paper/v3/` | **CCN paper manuscript (`main.tex`, `sections/`, `ref.bib`) and deterministic figure scripts** |
| `docs/` | **Project site (`index.html`), v3 demo clips (`demos/`), and pipeline guide (`V3_PIPELINE.md`)** |
| `requirements.txt` | **Python package requirements** |

---

## Quickstart (Della Cluster)

### 1. Evaluate a Visual Encoder on ChildPlay v3
From the repository root (with your Python environment activated, or set `PYTHON_BIN`):

```bash
mkdir -p logs
sbatch --array=0-1 \
  --export=ALL,NUM_SHARDS=2,CAMERA=head,OUT_DIR=$PWD/runs/my_probe,\
SCENARIOS="floor/reach floor/lift highchair/place table/push",\
MODES="saycam-dino babyview web-dinov2",\
BUDGETS="10 25 50 100",SEEDS="0 1 2",\
SPLITS="novel_start instance_test category_test",EVAL_EPS=20,UPDATES=1600 \
  pilot/unreal/benchmark_v2/run_attentive_probe_ailab.sbatch
```

### 2. Regenerate Paper Figures & Compile `paper/v3/main.pdf`
All main figures and tables in `paper/v3/` are generated deterministically from `/scratch/gpfs/BRENDEN/datasets/child-action-bench/{canonical,v3_dataset}` (overridable via `CHILDPLAY_CANONICAL` and `CHILDPLAY_DATASET_TRAIN`):

```bash
python paper/v3/figures/make_fig1.py
python paper/v3/figures/make_fig2_probe.py
python paper/v3/figures/make_experiment_options.py

cd paper/v3 && pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
```

---

## Canonical Benchmark Snapshot (v3)

Evaluated across **12 visually gated canonical scenarios** (`4` Basic Manipulation, `4` Functional Object Use, `2` Two-Handed Actions, `2` Crawling & Walking) × **4 demonstration budgets** (`10, 25, 50, 100`) × **3 seeds** × **2 cameras** (`1,296` Head + `1,152` Fixed = `2,448` policies; `>120,000` interactive episodes).

**Egocentric (`Head`) Success Rate (%, 100 demonstrations):**

| Model | Unseen Layout | Unseen Instance | Unseen Category | Mean |
| :--- | :---: | :---: | :---: | :---: |
| **SAYCam-DINO** | 44.6 | 37.4 | **48.3** | *43.4* |
| **BabyView-DINO** | 38.5 | 32.1 | 33.3 | 34.6 |
| DINOv1-IN100 | **53.5** | **46.4** | *43.1* | **47.6** |
| Web-DINOv2 | *46.1* | 39.3 | 33.3 | 39.6 |
| Web-DINOv3 | 41.7 | *41.0* | 35.6 | 39.4 |
| CLIP | 28.2 | 25.1 | 22.5 | 25.3 |
| Raw RGB | 20.8 | 14.9 | 17.5 | 17.7 |
| Random ViT | 18.9 | 16.9 | 22.5 | 19.4 |
| Blind | 2.4 | 1.7 | 3.9 | 2.6 |

Key findings:
1. **Everyday experience supports embodied action:** `SAYCam-DINO` outperforms web-scale `Web-DINOv2` and `Web-DINOv3` overall and leads all models on **Unseen Category** (`+12.8` to `+15.0 pp*`), while both developmental models lead Unseen Category in low-data regimes (`25` demos: `BabyView 34.4%`, `SAYCam 30.8%` vs. `Web-DINOv3 18.3%`).
2. **Objective over scale:** Dense self-supervised `DINO` models (including compact `DINOv1-IN100`) beat `Raw RGB` by `+16` to `+31 pp*`, whereas language-supervised `CLIP` trails sharply and is statistically indistinguishable from `Raw RGB` on Unseen Category.
3. **Perspective specificity:** Moving from Third-Person (`Fixed`) to Egocentric (`Head`) reverses rankings within both exact architecture pairs (`SAYCam-DINO` vs. `DINOv1-IN100` DiD `+4.7 pp*`; `BabyView-DINO` vs. `Web-DINOv3` DiD `+6.7 pp*`).

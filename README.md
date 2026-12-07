# ChildPlay: Evaluating Developmental Visual Representations for Embodied Action

**ChildPlay (v3)** is a physics-simulated egocentric embodied action benchmark for toddlers built on Unreal Engine 5.8.3 (Chaos physics). It evaluates whether visual representations learned from child head-mounted video (e.g., SAYCam, BabyView) support learning everyday manipulation, two-handed actions, and crawling/walking in indoor home environments.

- **Paper draft (CCN 8-page Proceedings):** [`paper/v3/main.pdf`](paper/v3/main.pdf) · sources in [`paper/v3/`](paper/v3/)
- **Pipeline & Data Generation Guide:** [`docs/V3_PIPELINE.md`](docs/V3_PIPELINE.md)
- **Experiment Ledger:** [`RESEARCH_LEDGER.md`](RESEARCH_LEDGER.md)

---

## Repository Map

| Path | Purpose |
| :--- | :--- |
| `pilot/unreal/benchmark_v2/` | **Core v3 simulator, data generator, and evaluation pipeline** |
| ├─ `catalog.py`, `assets.py`, `cues.py` | 46 scenarios, 186 objects (31 categories × 6 instances) + 8 fixtures, affordances, and evaluation splits |
| ├─ `environment.py`, `babyview_envs.py`, `babyview_homes_v3.py` | Unreal UE 5.8.3 Chaos interface, articulated toddler body, 4 indoor home themes, Head & Fixed cameras |
| ├─ `expert.py`, `collect_v3_dataset.py`, `audit_v3_dataset.py` | Scripted IK expert, shardable demonstration collector (`5,520` demos), and visual/physics quality audit |
| ├─ `attentive_probe.py`, `run_attentive_probe_ailab.sbatch` | Standardized 1-layer Cross-Attention Attentive Probe, 9 model interfaces, and SLURM evaluation harness |
| └─ `make_r01_report.py`, `make_camera_report.py` | Statistical analysis & paired bootstrap reporting scripts |
| `paper/v3/` | **CCN paper manuscript (`main.tex`, `sections/`, `ref.bib`) and deterministic figure scripts** |
| `docs/V3_PIPELINE.md` | **Detailed collaborator guide: data generation architecture, adding new vision encoders, and reproducing results** |

---

## Quickstart (Della Cluster)

### 1. Environment & Paths
The canonical v3 pipeline runs in `/home/cs1095/.conda/envs/dinov3/bin/python` with Unreal Engine 5.8.3 (`UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3`) and cached HuggingFace checkpoints (`HF_HUB_CACHE=/scratch/gpfs/BRENDEN/huggingface/hub`). See [`docs/V3_PIPELINE.md`](docs/V3_PIPELINE.md) for full Vulkan/bwrap setup and node notes.

### 2. Evaluate a Visual Encoder on ChildPlay v3
To evaluate one or more backbones with the standardized Attentive Probe (`14×14` spatial token parity, 1-layer cross-attention, 4-step action chunking):

```bash
sbatch --array=0-1 \
  --export=ALL,NUM_SHARDS=2,CAMERA=head,OUT_DIR=/path/to/out,\
SCENARIOS="floor/reach floor/lift highchair/place table/push",\
MODES="saycam-dino babyview web-dinov2",\
BUDGETS="10 25 50 100",SEEDS="0 1 2",\
SPLITS="novel_start instance_test category_test",EVAL_EPS=20,UPDATES=1600 \
  pilot/unreal/benchmark_v2/run_attentive_probe_ailab.sbatch
```

### 3. Regenerate Paper Figures & Compile `paper/v3/main.pdf`
All main figures and tables in `paper/v3/` are generated deterministically from canonical JSON results and `v3_dataset` frames:

```bash
/home/cs1095/.conda/envs/dinov3/bin/python paper/v3/figures/make_fig1.py
/home/cs1095/.conda/envs/dinov3/bin/python paper/v3/figures/make_fig2_probe.py
/home/cs1095/.conda/envs/dinov3/bin/python paper/v3/figures/make_experiment_options.py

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

# Research Ledger: ChildPlay v3 Visuomotor Representation Evaluation

*Living provenance tracker for hypotheses, convention locks, `Explore` probes, and `CANONICAL` `Verify`-mode runs on ChildPlay v3 (`v3/unified`, frozen dataset tag `childplay-v3-freeze` @ `884eaa5`).*

---

## 1. Convention Lock (Field Anchors)

- **Anchor Paper(s):**
  - **Attentive Probing over Frozen Patch Tokens:** *V-JEPA* (Bardes et al., 2024) and *For Pre-Trained Vision Models in Motor Control, Not All Policy Learning Methods are Created Equal* (Hu et al., ICML 2023).
  - **Action Chunking Policy Head:** *ACT* (Zhao et al., RSS 2023; `chunk_size=4, exec_steps=2`).
  - **Frozen Visual Backbone Controls & Benchmarking:** *VC-1 / CortexBench* (Majumdar et al., NeurIPS 2023; Parisi et al., 2022).
- **Dataset & Splits:** ChildPlay v3 (`pilot/unreal/results/v3_dataset`, `childplay-v3-freeze` @ `884eaa5`):
  - 46 scenarios (6 indoor setups, 13 affordance-constrained skills, bimanual & crawl/walk locomotion), 190 catalog assets across 31 categories, Homes Pro HD (`bv_hd_*`) indoor rooms.
  - `train`: 4,600 verified demos (`46 × 100`, `100%` audit pass); `dev`: 920 verified demos (`46 × 20`, `100%` audit pass).
  - Closed-loop unseen eval splits (`protocol.json`): `novel_start` (seed base `100000`), `instance_test` (`110000`, held-out variant 5), `category_test` (`120000`, held-out `shoe`, `remote`, `toothbrush`, `case`).
- **Primary Metric & Direction:** Closed-loop episode success rate in Unreal Engine 5.8.3 / Chaos (`↑`), evaluated on identical unseen environment resets per split.
- **Evaluation Harness / Protocol (`fw-v3.0`):**
  - **Frozen backbones** (`eval()`, `requires_grad=False`) using each backbone's **exact native preprocessing normalization** (CLIP mean/std for `clip`; ImageNet mean/std for DINOv1/v2/v3).
  - **Spatial token parity:** All ViT backbones output `(14×14 = 196, D=768)` spatial patch tokens (native `14×14` for ViT-B/16; `adaptive_avg_pool2d` `16×16 → 14×14` for ViT-B/14 so every backbone has identical token count and head compute).
  - **Minimum Viable Attentive Probe (`AttentivePolicy`, `fw-v3.1`):**
    - Standard ViT `224×224` bilinear resize for `head` (`168×224 → 224×224`) and unpadded square `cue` (`168×168 → 224×224`) with NO black padding borders.
    - Parameter-free `LayerNorm(768)` + shared Siamese `token_proj = Linear(768 → 128)` + fixed 2D sinusoidal positional embeddings for `view` patches (`K, V`).
    - 4 query tokens: `[token_proj(LN(mean(cue_patches))), Linear(P→128)(body), 2 learned query tokens]`.
    - 1-layer `nn.MultiheadAttention(embed_dim=128, num_heads=4, dropout=0.1, batch_first=True)` + residual `LayerNorm`.
    - 2-layer MLP (`256 → 256 → chunk_size * action_dim`, `LayerNorm + GELU + Dropout(0.1)`), trained with BC MSE loss on normalized action chunks, `AdamW(lr=1e-3, wd=1e-2)`, cosine schedule, `batch_size=96`, `1600` gradient steps (~230k trainable params).
  - **Matched controls:** `state` (privileged 3D object/goal/foil + privileged bimanual `hand_zones` handle offsets), `random` (frozen random-init ViT-B/16), `rgb` (raw `16×16×3 = 768`-D normalized pixel patches matching ViT-B/16's exact `(196, 768)` token interface with zero extra CNN layers), and `blind` (proprioception-only) use the exact same head, optimizer, chunking, and eval resets.
- **Approved Deviations from Convention:**
  - *Querying the attentive probe with the target `cue` embedding alongside proprioception*: Required because ChildPlay episodes contain two objects (`target` + `foil`) where the target identity is specified by the goal cue image rather than fixed per task.
  - *Pooling ViT-B/14 (`16×16`) to `14×14`*: Matches token count (`N=196`) and attention compute across ViT-B/16 (`babyview`, `web-dinov3`, `clip`, `random`) and ViT-B/14 (`saycam-dino`, `web-dinov2`).

---

## 2. Current Thesis & Versioned Hypotheses (`fw-v3.0`)

- **Current Working Thesis (`fw-v3.0`):** Under a standard, non-arbitrary frozen-patch Attentive Probe, developmentally realistic child-egocentric visual representations (`babyview`, `saycam-dino`) support closed-loop visuomotor control across diverse toddler skills and affordances competitively with web-scale pretrained models (`web-dinov3`, `web-dinov2`, `clip`), especially in low-demonstration egocentric regimes.
- **Active Hypotheses:**
  - **`H1 (v1)` (Sample efficiency & egocentric parity):** At low demo budgets (`10, 25`), `babyview` and `saycam-dino` match or closely approach architecture-matched web backbones (`web-dinov3`, `web-dinov2`, `clip`) on egocentric (`head`) closed-loop manipulation despite orders of magnitude less pretraining data. *Falsified if:* child-egocentric models trail web models by `> 15` pts uniformly at `budget=10, 25` while `state` succeeds.
  - **`H2 (v1)` (Pretraining & generalization):** Pretrained visual backbones substantially outperform `random` and `blind` controls across classic, affordance-specific (`roll`, `open_book`, `pour`, `pull_drawer`), bimanual, and locomotion tasks, with widest gaps on `instance_test` and `category_test`. *Falsified if:* `random` or `blind` matches pretrained models.
  - **`H3 (v1)` (Architecture validity / falsification gate):** A minimal 1-layer Cross-Attention Attentive Probe without hand-crafted similarity heuristics achieves strong closed-loop performance (`state ≥ 70%`, `babyview` clearly above `blind`) across single-arm, affordance, and bimanual tasks. *Falsified if:* `state` fails `< 70%` or `babyview ≤ blind + 10 pts` in `Explore` probe `p01`.
  - **`H4 (v1)` (Camera × Pretraining Interaction):** Child-egocentric encoders (`babyview`, `saycam-dino`) exhibit a smaller egocentric penalty (`head − fixed`) than web-scale encoders (`web-dinov3`, `web-dinov2`, `clip`) trained primarily on third-person photography, testing whether v2a's `+4.98 pp` camera interaction replicates under the v3 Attentive Probe across 12 diverse skills in Homes Pro HD. *Falsified if:* `head − fixed` gap for child-egocentric models is equal to or worse than web models across paired cells.
  - **`H5 (v1)` (Pretrained ViT vs Raw RGB Patches):** Under strict token-interface parity (`196 × 768` raw `16×16×3` patches, zero extra CNN layers), pretrained DINO representations outperform raw RGB patches on both `head` and `fixed` cameras, with largest gains on `instance_test` and `category_test`. *Falsified if:* raw `rgb` patches match pretrained DINO encoders on unseen instances/categories.

### Pivot Log
| Date | Version Change | Triggering Evidence (Run ID) | Why We Pivoted (1 sentence) |
| :--- | :--- | :--- | :--- |
| `2026-12-05` | `fw-v3.0` init | — | Adopted standard V-JEPA / Hu et al. (ICML 2023) 1-layer Cross-Attention Attentive Probe over frozen `14×14` patches, replacing custom v2 `Conv2d(3→16)+GELU` & hand-crafted `cue_similarity` heuristics. |
| `2026-12-05` | `fw-v3.0` → `fw-v3.1` | `p01` | `p01` exposed three concrete defects: (1) zero-padding `168→224` + beige `cue` bars caused spurious row-0 padding-to-padding similarity; (2) 1.0M-param unregularized head (`d_model=256`, separate `view_proj`/`cue_proj`, `wd=2e-4`) severely overfit (`train_mse=0.0002`, `45–60%` wrong-target rate despite `70–80%` total grasp/pour); (3) bimanual `state` lacked privileged `hand_zones` width (`basket` ±8.5 cm vs `wide_bin` ±11.3 cm). Fixed cleanly via standard `224×224` resize, compact shared-proj `d_model=128, nhead=4, dropout=0.1, wd=1e-2`, and privileged bimanual handle offsets for `state`. |

---

## 3. Run Registry (`Explore` Probes vs. `Verify` Canonical Runs)

| Run ID | Mode | Tests | Fw Ver | Anchor Run | Exact Single Diff vs. Anchor | Status | Headline Result | Artifact / Script Path |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `p01` | Explore | `H3 v1` | `fw-v3.0` | — | 5-min falsification probe (`state`, `babyview`, `blind` × 3 scenarios × budgets `25, 100`) | `SUPERSEDED` | `state`: `floor/lift` `80/70%`, `highchair/pour` `85/95%`, `bimanual_lift` `10/5%` (missing `hand_zones`); `babyview` beats `blind` (`0%` everywhere) by `+15–25 pp` (`25/15%` lift, `20/20%` pour, `0/15%` bimanual) with `70–80%` total grasp/pour but `45–60%` wrong-target + `train_mse=0.0002` overfitting. Shard 2 Unreal cold-start timeout. | `pilot/unreal/results/probes/p01_attentive_falsification/` |
| `p02` | Explore | `H3 v1` | `fw-v3.1` | `p01` | Unpadded `224×224` ViT resize + compact shared-proj `d_model=128, nhead=4, dropout=0.1, wd=1e-2` + bimanual `state` `hand_zones` + Unreal startup retry | `DONE (PASS)` | **18/18 clean (`0` timeouts).** `state` (`b=100`): **`90.0%` NS / `88.3%` IT** (`bimanual_lift` `100/100%`, `pour` `90/95%`, `lift` `80/70%`). `blind`: **`0.0%` everywhere**. `babyview`: beats `blind` across all 3 tasks (`+15–30 pp`; `lift b=25` `30/25%`, `lift b=100` `25/25%`, `pour b=100` `25/15%` with wrong-target cut `60/45% → 35/15%`). Gate passed. | `pilot/unreal/results/probes/p02_attentive_v31/` |
| `r01` | Verify | `H1 v1, H2 v1` | `fw-v3.1` | `p02` | Full canonical sweep: 8 matched encoders/controls × 12 representative scenarios × budgets `10, 25, 100` × 2 seeds (`0, 1`) × unseen splits (`novel_start`, `instance_test`, `category_test`, 20 eps/split) = 576 policies | `CANONICAL` | **576/576 complete.** At `b=100` (NS / IT / CT): `state` `81.5 / 79.0 / 58.0%`, **`saycam-dino`** **`51.9 / 43.8 / 49.5%`** (#1 NS & CT), `web-dinov2` `51.5 / 48.5 / 37.0%`, `web-dinov3` `50.2 / 50.4 / 36.0%` (#1 IT), **`babyview`** **`45.4 / 40.6 / 34.5%`**, `clip` `36.2 / 32.7 / 19.5%`, `random` `30.0 / 26.2 / 26.5%`, `blind` `12.5 / 13.8 / 4.5%` (`2.6%` on 10 visually-gated tasks). Significant paired leads (`p<0.05` bootstrap): `SAYCam > Web-DINOv2` (`+6.0* NS, +11.0* CT` at `b=25`; `+12.5* CT` at `b=100`), `BabyView > Web-DINOv3` (`+20.5* CT` at `b=25`), `BabyView > CLIP` (`+9.2* NS, +7.9* IT, +15.0* CT` at `b=100`), `Web-DINOv3 > CLIP` (`+14.0* NS, +17.7* IT, +16.5* CT` at `b=100`). | `pilot/unreal/results/canonical/r01_v3_attentive_8x12/r01_summary.md` |
| `r01_rgb` | Verify | `H5 v1` | `fw-v3.1` | `r01` | Add matched raw `rgb` (`16×16×3 = 768`-D patches, zero CNN layers) on `head` camera × 12 scenarios × budgets `10, 25, 100` × 2 seeds = 72 policies | `CANONICAL` | **72/72 complete (`648/648` head total).** `rgb` (`b=100` NS / IT / CT): **`32.5 / 29.2 / 20.0%`** (`21.0%` on 10 visually-gated tasks, matching `random` `30.0 / 26.2 / 26.5%`). All 4 DINO encoders beat `rgb` by `+11.5 to +29.5 pp*` across all splits, whereas `CLIP − RGB` is non-significant (`+3.8 / +3.5 / -0.5 pp`). | `pilot/unreal/results/canonical/camera_comparison_r01_r02/camera_report.md` |
| `r02` | Verify | `H4 v1, H5 v1` | `fw-v3.1` | `r01` | Matched `fixed` third-person camera sweep: 7 visual modes (`babyview`, `saycam-dino`, `web-dinov3`, `web-dinov2`, `clip`, `random`, `rgb`) × 12 scenarios × budgets `10, 25, 100` × 2 seeds = 504 policies | `CANONICAL` | **504/504 complete (`1,152/1,152` combined).** At `b=100` `fixed` (NS / IT / CT): **`babyview` `54.4`** (#1 NS) `/ 43.8 / 33.5%`, `web-dinov3` `52.7 / 45.4 / 40.5%`, `saycam-dino` `52.5 / 44.2 / 40.5%`, `web-dinov2` `52.1 / 43.3 / 44.0%`, `clip` `43.1 / 39.8 / 21.0%`, `rgb` `37.1 / 32.1 / 21.5%`, `random` `30.2 / 29.0 / 24.0%`. **Camera × Pretraining interaction (all budgets `category_test`):** `SAYCam vs Web-DINOv2` **`+14.7 pp* [+7.3, +22.2]`**, `SAYCam vs Web-DINOv3` **`+14.5 pp* [+6.5, +23.2]`**, `BabyView vs Web-DINOv3` **`+12.8 pp* [+5.3, +21.2]`** (on `category_test` at `b=100`, `SAYCam` gains `+9.0 pp*` on `head` vs `fixed` while `Web-DINOv2/v3` drop `-7.0 / -4.5 pp`). Across all budgets NS+IT, `SAYCam` has the smallest egocentric penalty (`-3.5 pp*`) vs `Web-DINOv3` (`-5.2 pp*`), `Web-DINOv2` (`-5.7 pp*`), `RGB` (`-6.1 pp*`), `CLIP` (`-6.5 pp*`). | `pilot/unreal/results/canonical/camera_comparison_r01_r02/camera_report.md` |

---

## 4. Open Confounders & Reviewer Objections Queue

- [x] **Preprocessing parity:** Confirmed exact native mean/std (`clip` vs ImageNet), register-token drop (`web-dinov3` drops 4 registers), parameter-free `LayerNorm(768)` on frozen tokens, and unpadded `224×224` ViT bilinear resize across all 6 visual backbones.
- [ ] **Patch-grid parity (`14×14` vs `16×16`):** Check whether pooling ViT-B/14 (`saycam-dino`, `web-dinov2`) `16×16 → 14×14` hurts or helps vs native `16×16` on a 1-scenario ablation.
- [ ] **Head-sensitivity ablation (Hu et al., ICML 2023):** Offline `dev` MSE already confirmed Attentive Probe cuts held-out MSE by `32–38%` vs CortexBench-style `pooled_mlp` (`0.0095` vs `0.0140` on `floor/lift`; `0.0091` vs `0.0147` on `highchair/pour`). Still verify closed-loop rank agreement on 2 core skills after `r01`.
- [x] **Cue-reversal / shortcut check (offline):** Verified on `train[80:100]` held-out val for `p02` (`babyview`): swapping `cue` increases `val_mse` by **`+62%`** on `floor/lift` (`0.0089 → 0.0144`) and **`+96%`** on `highchair/pour` (`0.0057 → 0.0112`), proving the Attentive Probe genuinely conditions on `cue`.
- [x] **Blind-solvable task audit (`r01`):** Identified `table/pull_drawer` (`blind=87.5%`) and `book_nook/open_book` (`blind=43.8%`) as having tight spatial priors; reported both full 12-task macro averages and the **10 visually-gated tasks** (`blind=2.6%` at `b=100`, where all encoder rankings hold identically).
- [ ] **Seed variance:** Expand from 2 seeds (`0, 1`) in `r01` to 3 seeds (`0, 1, 2`) for final `CANONICAL` paper tables.

---

## Final Canonical v3 Freeze (`2026-12-07`, 12 Visually-Gated Scenarios × 4 Budgets × 3 Seeds × 2 Cameras)

- **Blind-shortcut closure:** Widened horizontal slots in `table/pull_drawer` (`catalog.py`), verified via `p03` (`state=100%/100%`, `babyview=60%/70%`, `blind=0%/0%`), and verified `table/push` (`state=90/75/70%`, `babyview=40/25/45%`, `blind=0/0/0%`, Unseen Category included) to lock a clean `4+4+2+2=12` canonical suite (`Blind` overall mean = `2.6%`).
- **Completed canonical runs (`2,448 / 2,448`, 0 missing):**
  - `Head` (`r01_v3_attentive_8x12`): **`1,296 / 1,296`** (`9` models × `12` scenarios × `4` budgets `10, 25, 50, 100` × `3` seeds `0, 1, 2`).
  - `Fixed` (`r02_v3_fixed_7x12`): **`1,152 / 1,152`** (`8` visual models × `12` scenarios × `4` budgets `10, 25, 50, 100` × `3` seeds `0, 1, 2`).
  - Ablations: `P2a` (`16×16` native grid, `12/12` complete) and `P2b` (`pooled_mlp` readout, `36/36` complete).
- **Headline 100-demo Egocentric (`Head`) means (Unseen Layout / Unseen Instance / Unseen Category | Mean):**
  - `DINOv1-IN100`: `53.5 / 46.4 / 43.1 | 47.6%`
  - `SAYCam-DINO`: `44.6 / 37.4 / 48.3 | 43.4%` (`#1` on Unseen Category: `+15.0 pp*` vs. `Web-DINOv2`, `+12.8 pp*` vs. `Web-DINOv3`)
  - `Web-DINOv2`: `46.1 / 39.3 / 33.3 | 39.6%`
  - `Web-DINOv3`: `41.7 / 41.0 / 35.6 | 39.4%`
  - `BabyView-DINO`: `38.5 / 32.1 / 33.3 | 34.6%` (`#1` on 25-demo Unseen Category: `34.4%`, `+16.1 pp*` vs. `Web-DINOv3`)
  - `CLIP`: `28.2 / 25.1 / 22.5 | 25.3%`
  - `Random ViT`: `18.9 / 16.9 / 22.5 | 19.4%`
  - `Raw RGB`: `20.8 / 14.9 / 17.5 | 17.7%`
  - `Blind`: `2.4 / 1.7 / 3.9 | 2.6%`
- **Perspective Specificity DiD (`Head − Fixed`, Unseen Category, all 4 budgets × 3 seeds):**
  - `SAYCam-DINO` vs. `DINOv1-IN100`: **`+4.7 pp*` `[+0.3, +9.1]`**
  - `BabyView-DINO` vs. `Web-DINOv3`: **`+6.7 pp*` `[+1.7, +11.9]`**
  - `SAYCam-DINO` vs. `Web-DINOv3`: **`+7.2 pp*` `[+2.0, +12.5]`**

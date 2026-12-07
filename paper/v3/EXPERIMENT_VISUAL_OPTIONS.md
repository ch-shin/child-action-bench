# Section 4 Experiment Tables & Figures — Clean Options for Selection

*Prepared strictly for low-clutter readability (`FIGURE_GUIDE.md`). Generated deterministically by [make_experiment_options.py](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/make_experiment_options.py) across our **12 visually-gated canonical scenarios** (`4` Basic Manipulation: `floor/reach`, `floor/lift`, `highchair/place`, `table/push`; `4` Functional Object Use: `floor/stack`, `floor/roll`, `highchair/pour`, `table/pull_drawer`; `2` Two-Handed: `floor/bimanual_lift`, `table/bimanual_lift`; `2` Crawling & Walking: `crawl/lift`, `walk/lift`) × **4 demonstration budgets (`10, 25, 50, 100`)** × **3 seeds (`0, 1, 2`)**.*

- **Egocentric (`Head`) dataset:** **`1,296 / 1,296` (`100.0%` FINAL — 0 missing!)** · `Blind` mean = **`2.6%`** across all 12 tasks!
- **Third-Person (`Fixed`) dataset:** **`1,152 / 1,152` (`100.0%` FINAL — 0 missing!)** · Total = **`2,448 / 2,448` canonical policies (`>120,000` interactive episodes)**!

---

## Section 4.1 — Everyday Visual Experience and Action Transfer

### Table 2 Options (Main Results — 100% FINAL Head Numbers)

- **Option A — Ultra-Clean Single-Column Table (100 demos, 9 × 4):** [table2_optA_clean_100demo.tex](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/table2_optA_clean_100demo.tex)
  - Simplest possible table: 9 grouped rows × 4 columns (`Layout`, `Instance`, `Category`, `Mean`). Pairs cleanly with Figure 3 carrying the `10 / 25 / 50 / 100` scaling story.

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

- **Option B — Compact Two-Column Low-Data (25 demos) + Full-Data (100 demos) Table:** [table2_optB_low_and_full.tex](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/table2_optB_low_and_full.tex)
  - Highlights *both* the low-data win (`25` demos: `BabyView-DINO` **`34.4%`** `#1` & `SAYCam-DINO` **`30.8%`** `#2` on Unseen Category vs. `DINOv1-IN100 27.5%`, `Web-DINOv2 24.2%`, `Web-DINOv3 18.3%`) and 100-demo results in one tidy table.

### Figure 3 Options (Sample Efficiency across 10 / 25 / 50 / 100 Demos — 100% FINAL)

- **Option A — 3 Clean Panels (`Unseen Layout | Unseen Instance | Unseen Category`):**
  - Preview: [fig3_optA_3panel_scaling.png](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig3_optA_3panel_scaling.png) · PDF: [fig3_optA_3panel_scaling.pdf](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig3_optA_3panel_scaling.pdf)
- **Option B — Ultra-Simple 2 Panels (`Familiar Categories | Unseen Category`) with Direct End Labels (Recommended):**
  - Preview: [fig3_optB_2panel_scaling.png](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig3_optB_2panel_scaling.png) · PDF: [fig3_optB_2panel_scaling.pdf](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig3_optB_2panel_scaling.pdf)
  - Zero legend hunting; smooth 4-point curves (`10, 25, 50, 100`) with soft pink shading where `SAYCam-DINO` leads every web model across all four budgets on Unseen Category (`27% → 31% → 43% → 48%`).

---

## Section 4.2 — What Drives Transfer: Objective and Dataset Composition (100% FINAL)

- **Option A — Single-Column Horizontal Bars (`Gain over Raw RGB`, 100 demos) (Simplest):**
  - Preview: [fig4_optA_rgb_gain_bars.png](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig4_optA_rgb_gain_bars.png) · PDF: [fig4_optA_rgb_gain_bars.pdf](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig4_optA_rgb_gain_bars.pdf)
  - All 5 DINO encoders jump **`+15.8` to `+30.8 pp*`** over Raw RGB on Unseen Category, whereas `CLIP` (`+5.0 pp`) is statistically indistinguishable from Raw RGB.
- **Option B — Two-Panel (`(a) Objective > Scale` + `(b) Controlled ViT-B/14 Comparison`):**
  - Preview: [fig4_optB_2panel_obj_exp.png](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig4_optB_2panel_obj_exp.png) · PDF: [fig4_optB_2panel_obj_exp.pdf](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig4_optB_2panel_obj_exp.pdf)
  - Directly pairs `DINO vs. CLIP` with the exact ViT-B/14 contrast (`SAYCam-DINO` leads `Unseen Category 48%` vs. `DINOv1-IN100 43%` vs. `Web-DINOv2 33%`, while `DINOv1-IN100` excels on familiar layouts/instances — a super interesting, honest result!).

---

## Section 4.3 — Perspective Specificity: Egocentric vs. Third-Person Viewing (100% FINAL)

- **Option A — Single-Column Diverging Bars (`Egocentric − Third-Person`, 95% CI):**
  - Preview: [fig5_optA_diverging_bars.png](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig5_optA_diverging_bars.png) · PDF: [fig5_optA_diverging_bars.pdf](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig5_optA_diverging_bars.pdf)
- **Option B — Two-Panel Slopegraph + Paired Shift Bars (Recommended):**
  - Preview: [fig5_optB_slopegraph.png](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig5_optB_slopegraph.png) · PDF: [fig5_optB_slopegraph.pdf](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig5_optB_slopegraph.pdf)
  - Across all 4 budgets (`10, 25, 50, 100`) × 3 seeds × 6 Unseen Category tasks, **only** the two child-egocentric models (`SAYCam-DINO +2.6 pp`, `BabyView-DINO +2.1 pp`) gain in Egocentric over Third-Person, whereas every static/web model drops (`DINOv1-IN100 -2.2 pp`, `Web-DINOv2 -1.9 pp`, `Web-DINOv3 -4.7 pp*`, `CLIP -4.2 pp`, `Raw RGB -2.3 pp`).

---

## Section 4.4 — Behavioral, Failure-Mode, and Embodiment Analyses

- **Option A — Two-Panel (`(a) Performance by Skill Family` + `(b) Two-Object Grounding Bottleneck`) (Recommended — 100% FINAL):**
  - Preview: [fig6_optA_skills_and_errors.png](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig6_optA_skills_and_errors.png) · PDF: [fig6_optA_skills_and_errors.pdf](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig6_optA_skills_and_errors.pdf)
  - Shows `SAYCam-DINO` & `BabyView-DINO` leading on `Crawling & Walking` (`62% / 59%` vs. `Web-DINOv2 56%`, `CLIP 26%`) and every visual model still hitting `21–23%` wrong-target grasps on two-object tasks.
- **Option B — Single-Column Embodiment Viewpoint Shift (`Egocentric − Third-Person` by Skill Family):**
  - Preview: [fig6_optB_camera_by_skill.png](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig6_optB_camera_by_skill.png) · PDF: [fig6_optB_camera_by_skill.pdf](file:///scratch/gpfs/BRENDEN/changho/child-action-bench/paper/v3/figures/options/fig6_optB_camera_by_skill.pdf)
  - Ultra-clean 4-bar diagnostic: `Crawling & Walking` gains **`+6.5 pp*`** in Egocentric while `Functional Object Use` favors Third-Person (`-12.9 pp*`).

---

## Recommended Simplest High-Impact Combo (Fits 8-Page CCN Cleanly)
- **Sec. 4.1:** **Table 2 Option A** (or Option B if you want 25-demo numbers in the table too) + **Figure 3 Option B** (2-panel 4-budget scaling with direct labels)
- **Sec. 4.2:** **Figure 4 Option B** (shows both `DINO vs. CLIP` and the `SAYCam vs. DINOv1-IN100 vs. Web-DINOv2` ViT-B/14 control!) — or **Option A** if you prefer a 1-column figure
- **Sec. 4.3:** **Figure 5 Option B** (slopegraph + paired 95% CIs)
- **Sec. 4.4:** **Figure 6 Option A** (skill families + wrong-target grounding bottleneck)

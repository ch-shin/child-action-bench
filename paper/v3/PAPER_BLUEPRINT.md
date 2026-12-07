# Paper Blueprint: ChildPlay: Evaluating Developmental Visual Representations for Embodied Action

*Prepared strictly top-down per `CODE_TO_PAPER_GUIDE.md`, `WRITING_GUIDE.md`, `SECTION_CHECKLIST.md`, `READER_MODEL.md`, and `FIGURE_GUIDE.md`. Numbers marked `[FINAL-JSON]` will be filled deterministically once the running 3-seed + `DINOv1-ImageNet100` + updated `pull_drawer`/`open_book` sweeps complete.*

---

## 0. Target Venue & 8-Page Budget (CCN Proceedings Track)

- **Target Venue:** **CCN (Conference on Cognitive Computational Neuroscience) — 8-Page Proceedings Track** (+ unlimited References & Supplementary/Appendix).
- **Why CCN 8-Page is the ideal fit:** Exact target community (`SAYCam`, `BabyView`, developmental SSL, embodied perception-action), and 8 pages comfortably houses *both* the full ChildPlay benchmark design (including a BabyView-vs-ChildPlay ecological compatibility figure) and all empirical analyses (`6 Figures + 2 Tables`) without crowding.

### Page-by-Page Layout Budget (8.0 Pages Main Body)
| Pages | Section(s) | Anchored Visuals / Tables | Target Length |
| :--- | :--- | :--- | ---: |
| **p. 1** | Title, Abstract (4 sents), Sec. 1 Introduction (start) | **Figure 1** (Hybrid Teaser: ChildPlay egocentric toddler scenarios + headline `b=100` & low-data/unseen-category payoff) | ~1.0 p |
| **p. 2** | Sec. 1 Introduction (end + 4 contributions), Sec. 2 Related Work | — | ~1.0 p |
| **p. 3–4** | Sec. 3 The ChildPlay Benchmark (embodiment, 4 skill families, worked `highchair/pour` example, brief verification overview) | **Fig. 2** (BabyView vs. ChildPlay Side-by-Side Egocentric Compatibility) · **Table 1** (Benchmark & Skill-Suite Overview) | ~1.5 p |
| **p. 4–5** | Sec. 4 Evaluation Protocol (9 matched models, `Raw RGB` token parity, compact Attentive Probe overview) | **Fig. 3** (Compact horizontal Attentive Probe strip with real frame + cue thumbnails, ~1.3 in tall) | ~0.8 p |
| **p. 5–7** | Sec. 5 Experiments (`5.1` Everyday Experience & Action Transfer, `5.2` What Drives Transfer: Objective & Experience, `5.3` Perspective Specificity, `5.4` Behavioral, Error & Attention Analyses, `5.5` Robustness Pointer) | **Table 2** (Main 9-Model Results) · **Fig. 4** (Sample Efficiency) · **Fig. 5** (`Pretrained − Raw RGB` & Skill Families) · **Fig. 6** (`Head` vs. `Fixed` Dissociation) · **Fig. 7** (Per-Task Breakdown, Error Modes & Probe Attention — or combine Figs. 5–6 tightly to stay at 6 figs) | ~3.0 p |
| **p. 8** | Sec. 6 Discussion & Conclusion (developmental implications, limitations, future directions) | — | ~0.7 p |
| **p. 9+** | References (unlimited) + Appendix A–C (Extended Related Work, Full Simulator/Audit Specs, Complete 12-Task Tables & Confounder Ablations) | App. Tables A1–A3, App. Figs. A1–A2 | — |

---

## 1. Locked Title & Terminology

- **Title:** *ChildPlay: Evaluating Developmental Visual Representations for Embodied Action*
- **Locked One-Concept-One-Name Glossary (Enforced Across Prose, Figures, Tables & Captions):**
  - Benchmark & framing: **ChildPlay** — an **embodied action benchmark** (never "ChildPlay v3", "v3_dataset", or "Homes Pro HD" in prose; describe as *"photorealistic indoor home environments"*). Use **`embodied action`** for the overall problem, postures, and benchmark; use **`visuomotor`** specifically for continuous vision-to-motor policies and transfer (`visuomotor policy`, `visuomotor transfer`).
  - Policy probe: **Attentive Probe** (frozen spatial patch tokens → parameter-free normalization → 1-layer cross-attention → action-chunked MLP).
  - Perspectives: **Egocentric (`Head`)** vs. **Third-Person (`Fixed`)**.
  - Splits: **Novel Start**, **Unseen Instance**, **Unseen Category**.
  - Skill families: **Classic Manipulation**, **Affordances**, **Bimanual**, **Locomotion**.
  - Models: `SAYCam-DINO`, `BabyView-DINO`, `DINOv1-ImageNet100`, `Web-DINOv3`, `Web-DINOv2`, `CLIP`, and **Minimal Baselines** (`Raw RGB`, `Random ViT`, `Blind`).

---

## 2. Section-by-Section Architecture (8-Page CCN Proceedings Blueprint)

**Self-Contained Main-Text Rule:** The 8-page main text must stand alone as a complete, coherent scientific story without requiring the reader to open the Appendix—every core claim, key control (`DINOv1-ImageNet100`, `Raw RGB`, `Random ViT`, `Blind`), and honest limitation/caveat appears explicitly in the main body. The Appendix holds only exhaustive per-scenario grids, simulator/audit engineering details, and secondary sensitivity checks.

### Abstract (~110 words, 4 sentences — `SECTION_CHECKLIST.md` §1)
1. **Context (1 sent):** Human toddlers learn versatile visual representations from continuous, first-person home experience and immediately deploy them to guide physical actions across objects, tools, and rooms.
2. **Concrete limitation (1 sent):** Yet developmental vision and vision-language models trained on child head-mounted video are evaluated almost exclusively on static image recognition, word-referent grounding, or passive probes, leaving open whether human-scale egocentric experience supports interactive embodied action.
3. **Benchmark & protocol (1 sent):** We introduce **ChildPlay**, a physics-simulated egocentric embodied action benchmark for toddlers spanning 46 indoor home scenarios across 13 everyday manipulation, bimanual, and locomotion skills, and test how well pretrained visual representations support learning visuomotor control from demonstrations.
4. **Main empirical finding (1 sent):** Across tens of thousands of interactive episodes, representations learned from toddler head-camera video perform comparably to or better than web-scale vision models overall, with the largest gains in low-data regimes and generalization to unseen object categories (`[FINAL-JSON: +11–20 pp]`).

---

### Section 1: Introduction (~0.8–1.0 page — `WRITING_GUIDE.md` §2 & `READER_MODEL.md`)
- **Paragraph 1 (Broad buildup → why perception–action evaluation matters):** Open with 1–2 broad sentences grounded in developmental science: early visual development unfolds alongside physical action—as toddlers explore cluttered homes, their visual representations must support not only recognizing objects, but also guiding everyday physical actions such as reaching, manipulating objects, and navigating rooms.
- **Paragraph 2 (Concrete limitation of prior evaluations):** Contrast two disconnected literatures: (i) developmental vision and vision-language models (`SAYCam`, `BabyView`, `CVCL`) are benchmarked on static classification, word-referent grounding, or passive retrieval (ImageNet, Konkle, Things), which omits spatial precision, occlusion, and feedback error compounding; (ii) robotics representation benchmarks (`CortexBench`, `RLBench`, `ManiSkill`) evaluate adult/robot arms in tabletop arenas without developmental embodiment, egocentric toddler viewpoints, or everyday toddler-scale skills. Anchor immediately in **Figure 1 (Hybrid Teaser)**.
- **Paragraph 3 (Motivating question & key observation):** Crystallize the central scientific question: *Is a child's everyday egocentric visual experience rich enough to support learning the everyday physical actions toddlers perform—and how close does it come to massive web-scale pretraining?* Frame web-scale vision models and minimal baselines (`Raw RGB`, `Random ViT`, `Blind`) as reference points around this developmental question. Preview the key design requirement: isolating visual representation quality requires strict head parity (no extra convolutional advantage for raw pixels, matched spatial token grids, and minimal baselines verifying visual dependence).
- **Paragraph 4 (Overview of ChildPlay & headline findings + 4 crisp contributions):**
  1. **Benchmark (`ChildPlay`):** Introduce **ChildPlay**, a physics-simulated egocentric embodied action benchmark for toddlers (46 indoor home scenarios, 190 assets across 31 categories, 13 everyday manipulation, bimanual, and locomotion skills matched to object affordances, `5,520` verified demos, and 3 generalization splits).
  2. **Main finding (Everyday experience supports embodied action):** Representations learned from toddler head-camera video perform comparably to or better than web-scale vision models overall, with the clearest gains in low-data regimes and generalization to unseen object categories.
  3. **Mechanistic analyses (*What drives this transfer?*):** Controlled follow-up analyses dissect why child-egocentric representations transfer so effectively—separating the role of the visual learning objective (`DINO` vs. `CLIP` and `Raw RGB`), dataset composition (`SAYCam` vs. `DINOv1-ImageNet100` and web-scale models), and viewing perspective (matched egocentric vs. third-person camera test).
  4. **Behavioral & failure-mode analyses (*Where do visual representations still fall short?*):** Analyses across skill families, task embodiments (locomotion vs. tabletop manipulation), behavioral failure modes (missed grasps vs. wrong-target selections), and probe spatial attention explain how different models succeed or fail and pinpoint remaining embodied grounding bottlenecks.

---

### Section 2: Related Work (~0.4–0.5 page — 3 compact `\paragraph` blocks, explicit appendix pointer)
- *Opening pointer:* *"We focus on the three areas closest to our scientific question and benchmark; see Appendix A for extended discussion, including robotics visual-representation probes."*
- **`\paragraph{Perception and Action in Human Development.}`** Classic cognitive science distinguishes visual representations for semantic recognition from spatially grounded representations for online physical control (Goodale & Milner, 1992) and emphasizes learning object affordances through active manipulation (Gibson, 1979). Developmental studies further show that infant posture, locomotion, and manual exploration actively shape the child's first-person visual curriculum (Smith et al., 2018; Adolph & Hoch, 2019; Kretch et al., 2014; Bambach et al., 2018). *"These findings motivate evaluating developmental vision models on interactive, affordance-grounded actions across child postures and egocentric viewpoints, rather than static recognition alone."*
- **`\paragraph{Developmental Visual Learning.}`** `SAYCam` (Sullivan et al.; Orhan et al.), `BabyView` (Long et al.), `CVCL` (Vong et al.). Limitation: evaluated almost exclusively on static object recognition, word-referent grounding, or passive offline probes rather than interactive physical action where each movement alters subsequent observations. *"In contrast, we test whether representations learned from child head-camera video support multi-step, interactive manipulation and locomotion."*
- **`\paragraph{Embodied Action Benchmarks.}`** `RLBench`, `ManiSkill`, `Habitat`, `LIBERO`. Limitation: evaluate adult or industrial robot embodiments in tabletop or navigation arenas without developmental postures (seated floor, highchair, crawling, walking), everyday toddler-scale object affordances, or matched egocentric-vs-third-person developmental comparisons. *"In contrast, ChildPlay pairs developmental embodiment with photorealistic home scenes and strictly controlled generalization splits."*

---

### Section 3: The ChildPlay Benchmark (~1.0 page — Conceptual → Concrete)
- **Plain-English roadmap (2 sentences):** State what ChildPlay simulates (a physically articulated toddler body acting inside indoor homes) and how tasks, assets, and generalization splits are organized.
- **Embodiment, Scenes & Everyday Skill Suite:**
  - 6 developmental postures/routes: `Floor`, `Highchair`, `Table`, `Book Nook`, `Shelf`, `Stroller` + `Crawl` and `Walk` locomotion (`7`-DoF single-arm, `8`-DoF bimanual, `9`-DoF locomotion).
  - 4 skill families across 13 skills (46 scenarios total): *Classic* (`reach`, `lift`, `push`, `place`, `open`), *Affordances* (`roll`, `open_book`, `pour`, `pull_drawer`, `stack`, `insert`), *Bimanual* (`bimanual_lift`, `hold_and_open`), and *Embodied Locomotion* (`crawl/lift`, `walk/lift`).
  - 190 photorealistic assets + 6 containers across 31 categories. Tasks respect physical object affordances: pouring uses vessels (cups, bottles), rolling uses round toys (balls, cylinders), opening uses hinged books and boxes, and bimanual lifting uses wide baskets and bins.
- **Observations & Generalization Protocol:**
  - Every episode provides the toddler's first-person **Egocentric (`Head`)** RGB view, body proprioception, and an isolated **Goal Cue** image specifying the target object alongside a distractor foil *(a matched third-person `Fixed` view is also recorded for the perspective-specificity test in Sec. 5.3)*.
  - Three unseen evaluation splits: `Novel Start` (familiar assets, new poses/layouts), `Unseen Instance` (held-out object variants), and `Unseen Category` (held-out categories: `shoe`, `remote`, `toothbrush`, `case`).
- **Ecological Compatibility Figure (`Figure 2` — BabyView vs. ChildPlay, Egocentric Only):** Side-by-side (or paired two-row) visual comparison of real toddler head-camera frames from **BabyView** (face-free everyday interaction moments) directly paired with matched **ChildPlay** egocentric (`Head`) views across 4–5 representative activities (e.g., floor toy play, highchair tray manipulation, opening a picture book, pulling a drawer / tabletop play, and room locomotion), demonstrating visual, viewpoint, and activity compatibility.
- **Concrete Worked Example (`\paragraph{Example.}`):** Trace one episode of `highchair/pour` (toddler seated at tray with target cup, foil mug, and receiving bowl; policy receives egocentric `Head` frame + target cup `Cue` + proprioception; must localize the cued cup, lift without colliding with the foil, transport over the bowl, and tilt wrist roll to pour).
- **Overview Table & High-Level Verification (`Table 1`):** `Table 1` summarizes ChildPlay's postures, skill families, object affordances, and generalization splits (and compares ChildPlay against prior embodied benchmarks). Give only a brief 1–2 sentence overview of task verification—that every scenario and released demonstration is checked for physical feasibility, visual solvability, and absence of blind or target-selection shortcuts—deferring full qualification statistics (`98.2%` pass rate, `2,352` checks, `5,520` audited demos) and visual audit checklists to Appendix B.

---

### Section 4: Evaluation Protocol (~0.6–0.7 page — Minimal, Non-Arbitrary, Zero-Leakage)
- **Plain-English roadmap (2 sentences):** Explain that comparing frozen visual backbones requires an expressive yet standardized policy readout that avoids both under-fitting spatial targets (pure global pooling) and confounding baselines (extra CNN layers on raw RGB).
- **Matched Representation Interface (9 Models):**
  - *Child-egocentric SSL:* `SAYCam-DINO` (ViT-B/14, ~200h toddler video, DINOv1), `BabyView-DINO` (ViT-B/16, ~1k h child video, DINOv3 recipe).
  - *Web-scale & objective-matched SSL:* `DINOv1-ImageNet100` (ViT-B/14, exact DINOv1 objective/architecture control on static web images), `Web-DINOv2` (ViT-B/14, 142M web images), `Web-DINOv3` (ViT-B/16, 1.69B web images).
  - *Language-supervised:* `CLIP` (ViT-B/16, 400M image-text pairs).
  - *Minimal Baselines:* `Raw RGB` (`16×16×3 = 768`-D normalized pixel patches — exact ViT-B/16 Layer-0 interface with **zero extra CNN layers**), `Random ViT` (frozen random-init ViT-B/16), `Blind` (proprioception-only lower bound).
  - Exact native image normalization per encoder, register/CLS dropping, and matched `14×14` spatial patch grid (`N=196, D=768`; native `16×16` grid sensitivity verified in Appendix C).
- **Standard 1-Layer Attentive Probe (`Figure 3` — Compact Horizontal Strip, ~1.3 in tall):**
  - Replace the dense layer-by-layer prose specification with a **small, clean left-to-right architectural strip** (modeled on compact visual strips in *ALCHEmist* / *V-JEPA* / *FIGURE_GUIDE.md* §6 — showing concrete data flow, omitting boilerplate plumbing):
    1. **Concrete Inputs:** real egocentric frame thumbnail + real target-cup goal cue thumbnail + compact proprioception vector.
    2. **Frozen Visual Encoder (snowflake badge):** shared encoder (`SAYCam`, `BabyView`, `DINO`, `CLIP`, or `Raw RGB` patches) outputting a matched `14×14` spatial patch grid.
    3. **Trainable Attentive Probe (accent badge):** 1-layer cross-attention where goal cue + proprioception query the frozen spatial patches, followed by a lightweight action-chunking MLP.
    4. **Action Output:** short action chunk (`chunk=4, exec=2`) stepping the toddler body in ChildPlay.
  - Keep prose to 2–3 plain-English sentences explaining *why* spatial cross-attention + identical `378k`-param head parity is needed (citing V-JEPA, Hu et al. ICML 2023, and ACT); defer exact architectural plumbing (`LayerNorm`, `768→128`, `4 heads`, `dropout=0.1`, optimizer) to Appendix C.

---

### Section 5: Experiments (~2.2–2.5 pages — Strict `Hypothesis → Setup. → Results.` per Subsection)
- **Opening Roadmap & Shared Protocol (1 short paragraph):** Lists the 4 experimental questions (`5.1`–`5.4`), defines the 12-scenario canonical evaluation suite spanning all 4 skill families (`4` Classic, `4` Affordances, `2` Bimanual, `2` Locomotion), demonstration budgets (`10, 25, 100`), 3 training seeds, 20 unseen evaluation resets per split, and paired bootstrap 95% CIs (`5,000` resamples over matched `scenario × seed × reset` tuples; full specs in Appendix C).

- **5.1 Benchmark Validity & Developmental Representation Parity (`C1, C2` → `Table 2` + `Figure 4`)**
  - *Hypothesis (no header):* Frozen child-egocentric representations match architecture-matched web-scale DINO models overall and excel in low-data regimes (`10, 25` demos) and unseen-category generalization, while clearly separating pretrained vision from minimal (`Blind`, `Raw RGB`, `Random ViT`) baselines.
  - *`Setup.`* Egocentric (`Head`) camera across all 9 models, 12 scenarios, 3 budgets, 3 seeds, and 3 unseen splits, highlighting exact within-architecture pairs (`ViT-B/14`: `SAYCam-DINO` vs. `DINOv1-ImageNet100` & `Web-DINOv2`; `ViT-B/16`: `BabyView-DINO` vs. `Web-DINOv3`).
  - *`Results.`* Open with `"Table 2 and Figure 4 show..."` — highlight (i) strong visual gating and dynamic range (`DINO` models `~50%+` vs. `Raw RGB / Random ViT ~20–30%` vs. `Blind ~0–5%` after blind-shortcut fix), (ii) child-egocentric parity at `b=100` and statistically significant low-data / `Unseen Category` leads (`SAYCam > Web-DINOv2`, `SAYCam vs. DINOv1-ImageNet100`, `BabyView > Web-DINOv3` at `b=25`), and (iii) honest caveat: web-scale DINO leads on `b=100` egocentric `Unseen Instance`, driven by fine-grained floor bimanual grasping.

- **5.2 Pretraining Objective Over Dataset Scale (`C3` → `Figure 5`)**
  - *Hypothesis (no header):* Dense self-supervised objectives (DINO), rather than dataset scale or language supervision, are what drive visuomotor transfer above raw pixel patches.
  - *`Setup.`* Paired `Pretrained − Raw RGB` contrasts on both `Head` and `Fixed` cameras at `b=100`, decomposed across the 4 skill families.
  - *`Results.`* Open with `"Figure 5 shows..."` — every DINO encoder beats token-matched `Raw RGB` by `+12 to +30 pp*` across splits and cameras, whereas 400M-pair `CLIP` is statistically indistinguishable from `Raw RGB` on every split (`Head` & `Fixed`) and collapses to `Random ViT` performance on 9-DoF locomotion. Explain the mechanism (language alignment prioritizes global object semantics over dense spatial geometry needed for contact and navigation).

- **5.3 Camera × Pretraining Perspective Dissociation (`C4` → `Figure 6`)**
  - *Hypothesis (no header):* If egocentric visual experience shapes perspective-specific invariances, child-egocentric models should retain stronger generalization in egocentric (`Head`) relative to third-person (`Fixed`) views than web-trained models.
  - *`Setup.`* Matched `Head` vs. `Fixed` factorial across all 8 visual modes (`12` scenarios × `3` budgets × `3` seeds), evaluated via paired `Head − Fixed` shifts and Difference-in-Differences (`(A_head − A_fixed) − (B_head − B_fixed)`).
  - *`Results.`* Open with `"Figure 6 presents..."` — report the clean sign-reversal double dissociation on `Unseen Category` (`SAYCam` & `BabyView` *gain* `+5.5` to `+7.2 pp*` in `Head` view while `Web-DINOv3` & `Web-DINOv2` *drop* `−7.3` to `−7.5 pp*`, giving `+12.8` to `+14.7 pp*` interactions). Honestly report the familiar-category nuance (`NS+IT` overall penalty `−3.5` to `−6.5 pp*`, smallest for `SAYCam`, largest for `CLIP`; `BabyView` rising to `#1` on `Fixed` `Novel Start` via bimanual visibility).

- **5.4 Behavioral, Failure-Mode & Attention Analyses (`C5` → `Figure 7`)**
  - *Hypothesis (no header):* Representation performance and failure modes vary systematically with task embodiment (locomotion vs. tabletop manipulation) and reflect how accurately each representation grounds the cued target object in cluttered egocentric views.
  - *`Setup.`* Per-scenario heatmap (`9 × 12` at `b=100`), a behavioral failure-mode decomposition (missed grasps vs. wrong-target grasps), and qualitative/quantitative spatial attention analysis from the trained Attentive Probe on unseen-category episodes.
  - *`Results.`* Open with `"Figure 7 breaks down..."` — (i) all DINO models prefer `Head` over `Fixed` on 9-DoF locomotion (`crawl`/`walk`) where optic flow/egocentric heading align with action, while preferring `Fixed` on small-object tabletop manipulation; (ii) across two-object tasks (`reach`, `lift`, `place`, `pour`), visual encoders frequently execute valid grasps (`60–85%` total contact) but suffer `15–25%` wrong-target errors, pinpointing cross-viewpoint goal grounding as a key open challenge; (iii) probe spatial attention maps illustrate how developmental vs. web and language-aligned representations localize the target object versus distractors/background clutter.

- **5.5 Brief Robustness Pointer (3 sentences → Appendix C):** Confirm that key rankings hold under (i) native `16×16` vs. `14×14` ViT-B/14 grids, (ii) CortexBench-style `pooled_mlp` readout, and (iii) offline cue-swap sensitivity checks (`+62% / +96%` MSE jump).

---

### Section 6: Discussion & Conclusion (~0.7 page — `SECTION_CHECKLIST.md` §7)
- **Paragraph 1 (Cognitive & developmental implications, 4–5 sentences):** Connect the empirical findings back to developmental vision and computational neuroscience: why continuous, egocentric, human-scale experience builds object-category invariances matched to first-person action, why dense self-supervised learning (`DINO`) succeeds where language-aligned global representations (`CLIP`) fail on physical interaction, and what the perspective dissociation implies for evaluating ecological vision models.
- **Paragraph 2 (Concise contribution recap, 3–4 sentences):** Recap ChildPlay, the frozen Attentive Probe evaluation, and the core findings cleanly without hype.
- **Paragraph 3 (Honest limitations & concrete future directions, 4 sentences):** Acknowledge (i) simulation-to-real gap & frozen single-frame backbone scope (no temporal video memory or end-to-end finetuning) and (ii) the studio-cue-to-egocentric grounding bottleneck. Propose concrete next steps: temporal/video-pretrained developmental models (e.g., V-JEPA on child video), naturalistic in-scene/language goal conditioning, and sim-to-real transfer.

---

## 3. Appendix Plan (Quarantined Verification Layer)
- **App. A:** Extended Related Work (including pretrained visual representations for robotics motor control: `R3M`, `MVP`, `VC-1 / CortexBench`).
- **App. B:** ChildPlay Simulator, Anatomical IK, Homes Pro HD Rooms, 190-Asset Affordance Catalog & Full V3 Quality Audit Checklist (`46`-scenario visual contact sheets).
- **App. C:** Full Hyperparameters, Backbone Checkpoints & Native Normalization Table, Complete 12-Scenario × 3-Budget × 3-Split Tables (`Head` & `Fixed`), and Confounder Ablations (`16×16` vs. `14×14` grid, interactive `pooled_mlp` vs. Attentive Probe, offline cue-swap check).

#!/usr/bin/env python3
"""Generate clean, low-clutter Table & Figure options for Sections 4.1-4.4 of ChildPlay CCN paper.

All numbers are computed deterministically from canonical JSON results.
Re-run this script once remaining overnight sweeps (seed=2, b=50, updated pull_drawer/open_book)
finish to refresh every figure and table automatically.
"""

import json
import os
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

REPO_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_CAN_CANDIDATES = [
    Path("/scratch/gpfs/BRENDEN/datasets/child-action-bench/canonical"),
    REPO_ROOT / "pilot/unreal/results/canonical",
    Path("/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified/pilot/unreal/results/canonical"),
]
CAN = Path(
    os.environ.get(
        "CHILDPLAY_CANONICAL",
        str(next((p for p in _DEFAULT_CAN_CANDIDATES if p.exists()), _DEFAULT_CAN_CANDIDATES[0])),
    )
)
HEAD_DIR = CAN / "r01_v3_attentive_8x12"
FIXED_DIR = CAN / "r02_v3_fixed_7x12"
OUT = Path(__file__).resolve().parent / "options"
OUT.mkdir(parents=True, exist_ok=True)

SC10 = [
    "floor/reach", "floor/lift", "highchair/place",
    "floor/stack", "floor/roll", "highchair/pour",
    "floor/bimanual_lift", "table/bimanual_lift",
    "crawl/lift", "walk/lift",
]
SC12 = SC10 + ["table/pull_drawer", "table/push"]

SKILL_FAMILY = {
    "floor/reach": "Basic\nManip.",
    "floor/lift": "Basic\nManip.",
    "highchair/place": "Basic\nManip.",
    "table/push": "Basic\nManip.",
    "floor/stack": "Functional\nObject Use",
    "floor/roll": "Functional\nObject Use",
    "highchair/pour": "Functional\nObject Use",
    "table/pull_drawer": "Functional\nObject Use",
    "floor/bimanual_lift": "Two-Handed\nActions",
    "table/bimanual_lift": "Two-Handed\nActions",
    "crawl/lift": "Crawling &\nWalking",
    "walk/lift": "Crawling &\nWalking",
}
FAMILIES = ["Basic\nManip.", "Functional\nObject Use", "Two-Handed\nActions", "Crawling &\nWalking"]
TWO_OBJ_TASKS = ["floor/reach", "floor/lift", "highchair/place", "table/push", "highchair/pour", "crawl/lift", "walk/lift"]

MODES = [
    "saycam-dino", "babyview",
    "dino-in100", "web-dinov2", "web-dinov3",
    "clip",
    "rgb", "random", "blind",
]
VISUAL_MODES = [m for m in MODES if m != "blind"]

DISPLAY = {
    "saycam-dino": "SAYCam-DINO",
    "babyview": "BabyView-DINO",
    "dino-in100": "DINOv1-IN100",
    "web-dinov2": "Web-DINOv2",
    "web-dinov3": "Web-DINOv3",
    "clip": "CLIP",
    "rgb": "Raw RGB",
    "random": "Random ViT",
    "blind": "Blind",
}

# Locked paper-wide semantic color palette (FIGURE_GUIDE.md §1)
COLORS = {
    "saycam-dino": "#C0392B",  # Crimson (Child-Ego primary)
    "babyview":    "#D97706",  # Warm Amber (Child-Ego secondary)
    "dino-in100":  "#64748B",  # Slate (Objective control)
    "web-dinov2":  "#2B6CB0",  # Steel Blue (Web SSL ViT-B/14)
    "web-dinov3":  "#0D9488",  # Deep Teal (Web SSL ViT-B/16)
    "clip":        "#7C3AED",  # Muted Purple (Language-supervised)
    "rgb":         "#6B7280",  # Medium Grey (Raw RGB)
    "random":      "#9CA3AF",  # Light Grey (Random ViT)
    "blind":       "#CBD5E1",  # Pale Grey (Blind)
}

MARKERS = {
    "saycam-dino": "o",
    "babyview":    "s",
    "dino-in100":  "^",
    "web-dinov2":  "D",
    "web-dinov3":  "v",
    "clip":        "X",
    "rgb":         "P",
    "random":      ".",
    "blind":       "",
}


def load_records(directory: Path):
    """Return dict[(mode, scenario, budget, seed)] -> json_dict."""
    rec = {}
    for p in directory.glob("*.json"):
        if p.name.startswith("_"):
            continue
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if not isinstance(d, dict) or "mode" not in d or "scenario" not in d:
            continue
        rec[(d["mode"], d["scenario"], int(d["budget"]), int(d["seed"]))] = d
    return rec


def active_scenarios_and_seeds(head_rec, fixed_rec):
    """Pick the largest fully-balanced (scenarios, seeds) set for core budgets 10, 25, 100."""
    # Check if all 12 scenarios have full 3 seeds across core budgets 10, 25, 100
    for scs in (SC12, SC10):
        for seeds in ((0, 1, 2), (0, 1)):
            ok = True
            for m in MODES:
                for sc in scs:
                    for b in (10, 25, 100):
                        for s in seeds:
                            if (m, sc, b, s) not in head_rec:
                                ok = False
                                break
                        if not ok: break
                    if not ok: break
                if not ok: break
            if ok:
                return scs, seeds
    return SC10, (0, 1)


def bootstrap_ci(diffs, n_boot=4000, seed=42):
    arr = np.asarray(diffs, dtype=float)
    if len(arr) == 0:
        return 0.0, 0.0, 0.0
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_boot, len(arr)))
    means = arr[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(arr.mean()), float(lo), float(hi)


def split_mean(rec, mode, scs, budget, seeds, split):
    vals = []
    for sc in scs:
        for s in seeds:
            d = rec.get((mode, sc, budget, s))
            if d and split in d.get("eval", {}):
                vals.append(100.0 * d["eval"][split]["success_rate"])
    return float(np.mean(vals)) if vals else float("nan"), len(vals)


def style_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#334155", labelsize=7.5)
    ax.grid(axis="y", linestyle="--", linewidth=0.5, color="#E2E8F0", alpha=0.9)
    ax.set_axisbelow(True)


# =============================================================================
# SECTION 4.1: SAMPLE EFFICIENCY FIGURES (Options A & B)
# =============================================================================
def make_fig3_options(head_rec, scs, seeds):
    # Check which budgets have sufficient data across the 6 key plotted models
    key_modes = ["saycam-dino", "babyview", "web-dinov2", "web-dinov3", "clip", "rgb"]
    budgets = []
    for b in (10, 25, 50, 100):
        # Include b=50 only if all key_modes have >= 50% of (scs x seeds) available
        ok = all(
            sum((m, sc, b, s) in head_rec for sc in scs for s in seeds) >= max(4, len(scs) * len(seeds) // 2)
            for m in key_modes
        )
        if ok:
            budgets.append(b)
    x_pos = np.arange(len(budgets))

    # --- OPTION A: 3 Clean Side-by-Side Panels (Unseen Layout | Unseen Instance | Unseen Category) ---
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.35), dpi=300, facecolor="white", sharey=True)
    splits = [
        ("novel_start", "Unseen Layout"),
        ("instance_test", "Unseen Instance"),
        ("category_test", "Unseen Category"),
    ]
    for ax, (sp, title) in zip(axes, splits):
        style_axes(ax)
        # Blind dashed anchor
        blind_vals = [split_mean(head_rec, "blind", scs, b, seeds, sp)[0] for b in budgets]
        ax.plot(x_pos, blind_vals, color="#94A3B8", linestyle=":", linewidth=1.1, label="Blind")

        for m in key_modes:
            ys = [split_mean(head_rec, m, scs, b, seeds, sp)[0] for b in budgets]
            lw = 2.0 if m in ("saycam-dino", "babyview") else 1.45
            ls = "--" if m in ("clip", "rgb") else "-"
            z = 5 if m in ("saycam-dino", "babyview") else 3
            ax.plot(
                x_pos, ys, color=COLORS[m], marker=MARKERS[m], markersize=4.5,
                linewidth=lw, linestyle=ls, label=DISPLAY[m], zorder=z,
            )
        ax.set_title(title, fontsize=8.5, fontweight="bold", color="#1E293B", pad=6)
        ax.set_xticks(x_pos)
        ax.set_xticklabels([str(b) for b in budgets])
        ax.set_xlabel("Demonstrations / task", fontsize=7.5, color="#475569")
        ax.set_ylim(0, 62)

    axes[0].set_ylabel("Success Rate (%)", fontsize=8.0, fontweight="bold", color="#1E293B")
    handles, labels = axes[0].get_legend_handles_labels()
    # Reorder so SAYCam & BabyView appear first
    order = [1, 2, 3, 4, 5, 6, 0]
    fig.legend(
        [handles[i] for i in order], [labels[i] for i in order],
        loc="upper center", ncol=7, frameon=False, fontsize=6.9,
        bbox_to_anchor=(0.5, 1.01), handlelength=1.8, columnspacing=0.9,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(OUT / "fig3_optA_3panel_scaling.png", dpi=300, facecolor="white")
    fig.savefig(OUT / "fig3_optA_3panel_scaling.pdf", facecolor="white")
    plt.close(fig)

    # --- OPTION B: Ultra-Clean 2-Panel (Familiar Categories vs. Unseen Category) w/ Direct Labels ---
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.45), dpi=300, facecolor="white", sharey=True)
    panels = [
        ("familiar", "Familiar Categories (Layout + Instance)"),
        ("category_test", "Unseen Category"),
    ]
    focus_modes = ["saycam-dino", "babyview", "web-dinov2", "web-dinov3", "clip", "rgb"]
    for ax, (sp, title) in zip(axes, panels):
        style_axes(ax)
        curves = {}
        for m in focus_modes + ["blind"]:
            ys = []
            for b in budgets:
                if sp == "familiar":
                    v1, _ = split_mean(head_rec, m, scs, b, seeds, "novel_start")
                    v2, _ = split_mean(head_rec, m, scs, b, seeds, "instance_test")
                    ys.append(0.5 * (v1 + v2))
                else:
                    ys.append(split_mean(head_rec, m, scs, b, seeds, sp)[0])
            curves[m] = np.array(ys)

        # Shade where SAYCam leads best web model on Unseen Category
        if sp == "category_test":
            best_web = np.maximum(curves["web-dinov2"], curves["web-dinov3"])
            ax.fill_between(
                x_pos, best_web, curves["saycam-dino"],
                where=(curves["saycam-dino"] >= best_web),
                color="#FEE2E2", alpha=0.65, zorder=1, interpolate=True,
            )

        ax.plot(x_pos, curves["blind"], color="#94A3B8", linestyle=":", linewidth=1.1, zorder=2)
        for m in focus_modes:
            lw = 2.2 if m in ("saycam-dino", "babyview") else 1.45
            ls = "--" if m in ("clip", "rgb") else "-"
            z = 5 if m in ("saycam-dino", "babyview") else 3
            ax.plot(
                x_pos, curves[m], color=COLORS[m], marker=MARKERS[m], markersize=4.8,
                linewidth=lw, linestyle=ls, zorder=z,
            )

        # Direct end-of-line labels with vertical anti-collision spacing!
        ends = [(curves[m][-1], m) for m in focus_modes + ["blind"]]
        ends.sort(key=lambda t: t[0])
        placed_y = []
        min_gap = 4.2
        for y_raw, m in ends:
            y_lab = y_raw
            if placed_y and y_lab < placed_y[-1] + min_gap:
                y_lab = placed_y[-1] + min_gap
            placed_y.append(y_lab)
            fw = "bold" if m in ("saycam-dino", "babyview") else "normal"
            col = COLORS[m] if m != "blind" else "#64748B"
            ax.text(
                x_pos[-1] + 0.08, y_lab, f"{DISPLAY[m]} ({y_raw:.0f}%)",
                fontsize=6.6, fontweight=fw, color=col, va="center", ha="left",
            )

        ax.set_title(title, fontsize=8.5, fontweight="bold", color="#1E293B", pad=6)
        ax.set_xticks(x_pos)
        ax.set_xticklabels([str(b) for b in budgets])
        ax.set_xlabel("Demonstrations / task", fontsize=7.6, color="#475569")
        ax.set_xlim(-0.15, x_pos[-1] + 1.45)
        ax.set_ylim(0, 62)

    axes[0].set_ylabel("Success Rate (%)", fontsize=8.0, fontweight="bold", color="#1E293B")
    fig.tight_layout()
    fig.savefig(OUT / "fig3_optB_2panel_scaling.png", dpi=300, facecolor="white")
    fig.savefig(OUT / "fig3_optB_2panel_scaling.pdf", facecolor="white")
    plt.close(fig)
    return budgets


# =============================================================================
# SECTION 4.2: OBJECTIVE & DATASET COMPOSITION (Options A & B)
# =============================================================================
def make_fig4_options(head_rec, scs, seeds):
    eval_modes = ["saycam-dino", "babyview", "dino-in100", "web-dinov2", "web-dinov3", "clip"]
    b = 100

    # Paired deltas over Raw RGB (mean over Familiar [NS+IT] and Unseen Category [CT])
    fam_stats, ct_stats = {}, {}
    for m in eval_modes:
        fam_diffs, ct_diffs = [], []
        for sc in scs:
            for s in seeds:
                dm = head_rec.get((m, sc, b, s))
                dr = head_rec.get(("rgb", sc, b, s))
                if not (dm and dr): continue
                for sp in ("novel_start", "instance_test"):
                    if sp in dm["eval"] and sp in dr["eval"]:
                        fam_diffs.append(100.0 * (dm["eval"][sp]["success_rate"] - dr["eval"][sp]["success_rate"]))
                if "category_test" in dm["eval"] and "category_test" in dr["eval"]:
                    ct_diffs.append(100.0 * (dm["eval"]["category_test"]["success_rate"] - dr["eval"]["category_test"]["success_rate"]))
        fam_stats[m] = bootstrap_ci(fam_diffs)
        ct_stats[m] = bootstrap_ci(ct_diffs)

    # --- OPTION A: Single-Column Horizontal Bar Chart (Gain over Raw RGB) ---
    fig, ax = plt.subplots(figsize=(3.45, 2.55), dpi=300, facecolor="white")
    style_axes(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", linestyle="--", linewidth=0.5, color="#E2E8F0")

    ys = np.arange(len(eval_modes))[::-1]
    bar_h = 0.34
    ax.axvline(0, color="#475569", linewidth=1.0, zorder=2)

    for y, m in zip(ys, eval_modes):
        fm, flo, fhi = fam_stats[m]
        cm, clo, chi = ct_stats[m]
        ax.barh(y + bar_h / 2, fm, height=bar_h, color=COLORS[m], alpha=0.50, edgecolor=COLORS[m], linewidth=0.7, zorder=3)
        ax.errorbar(fm, y + bar_h / 2, xerr=[[fm - flo], [fhi - fm]], fmt="none", ecolor="#334155", elinewidth=0.9, capsize=2, zorder=4)
        ax.barh(y - bar_h / 2, cm, height=bar_h, color=COLORS[m], alpha=0.95, edgecolor="none", zorder=3)
        ax.errorbar(cm, y - bar_h / 2, xerr=[[cm - clo], [chi - cm]], fmt="none", ecolor="#1E293B", elinewidth=0.9, capsize=2, zorder=4)

        # Direct annotation cleanly to the right of upper CI whisker (never collides with y-axis!)
        ax.text(chi + 1.1, y - bar_h / 2, f"{cm:+.1f}", fontsize=6.4,
                fontweight="bold", color=COLORS[m], va="center", ha="left")

    ax.set_yticks(ys)
    ax.set_yticklabels([DISPLAY[m] for m in eval_modes], fontsize=7.4)
    ax.set_xlabel("Gain over Raw RGB (pp, 100 demos)", fontsize=7.4, fontweight="bold", color="#1E293B")
    ax.set_xlim(-12, 49)
    legend_handles = [
        Patch(facecolor="#64748B", alpha=0.45, edgecolor="#64748B", label="Familiar (Layout + Inst.)"),
        Patch(facecolor="#64748B", alpha=0.95, label="Unseen Category"),
    ]
    ax.legend(handles=legend_handles, loc="upper center", ncol=2, frameon=False,
              fontsize=6.2, bbox_to_anchor=(0.48, 1.16), columnspacing=0.9, handlelength=1.2)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT / "fig4_optA_rgb_gain_bars.png", dpi=300, facecolor="white")
    fig.savefig(OUT / "fig4_optA_rgb_gain_bars.pdf", facecolor="white")
    plt.close(fig)

    # --- OPTION B: 2-Panel (Left: Gain over Raw RGB | Right: Matched ViT-B/14 Experience Control) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.55), dpi=300, facecolor="white", gridspec_kw={"width_ratios": [1.08, 1.0]})

    # Left panel: clean single summary bar (Unseen Category Δ over Raw RGB) — ultra simple!
    style_axes(ax1)
    ax1.grid(axis="y", visible=False)
    ax1.grid(axis="x", linestyle="--", linewidth=0.5, color="#E2E8F0")
    ax1.axvline(0, color="#475569", linewidth=1.0, zorder=2)
    for y, m in zip(ys, eval_modes):
        cm, clo, chi = ct_stats[m]
        ax1.barh(y, cm, height=0.56, color=COLORS[m], alpha=0.92, zorder=3)
        ax1.errorbar(cm, y, xerr=[[cm - clo], [chi - cm]], fmt="none", ecolor="#1E293B", elinewidth=1.0, capsize=2.2, zorder=4)
        ax1.text(chi + 1.2, y, f"{cm:+.1f} pp",
                 fontsize=6.6, fontweight="bold", color=COLORS[m], va="center", ha="left")
    ax1.set_yticks(ys)
    ax1.set_yticklabels([DISPLAY[m] for m in eval_modes], fontsize=7.5)
    ax1.set_xlabel("Unseen Category Gain over Raw RGB (pp)", fontsize=7.4, fontweight="bold", color="#1E293B")
    ax1.set_title("(a) Objective Matters More Than Scale", fontsize=8.1, fontweight="bold", color="#1E293B", pad=6)
    ax1.set_xlim(-12, 54)

    # Right panel: Exact ViT-B/14 controlled comparison (SAYCam vs DINOv1-IN100 vs Web-DINOv2) at b=100
    style_axes(ax2)
    b14_modes = ["saycam-dino", "dino-in100", "web-dinov2"]
    sp_list = [("novel_start", "Unseen\nLayout"), ("instance_test", "Unseen\nInstance"), ("category_test", "Unseen\nCategory")]
    x = np.arange(len(sp_list))
    w = 0.25
    for i, m in enumerate(b14_modes):
        vals = [split_mean(head_rec, m, scs, 100, seeds, sp)[0] for sp, _ in sp_list]
        bars = ax2.bar(x + (i - 1) * w, vals, width=w * 0.92, color=COLORS[m], alpha=0.92, label=DISPLAY[m], zorder=3)
        for bx, v in zip(bars, vals):
            ax2.text(bx.get_x() + bx.get_width() / 2, v + 1.0, f"{v:.0f}", fontsize=6.4,
                     fontweight="bold" if m == "saycam-dino" else "normal", color="#1E293B", ha="center", va="bottom")
    ax2.set_xticks(x)
    ax2.set_xticklabels([lbl for _, lbl in sp_list], fontsize=7.5)
    ax2.set_ylabel("Success Rate (%, 100 demos)", fontsize=7.5, fontweight="bold", color="#1E293B")
    ax2.set_title("(b) Controlled ViT-B/14 Comparison", fontsize=8.1, fontweight="bold", color="#1E293B", pad=6)
    ax2.set_ylim(0, 68)
    ax2.legend(loc="upper center", ncol=3, frameon=False, fontsize=6.3, bbox_to_anchor=(0.5, 0.99), columnspacing=0.8, handlelength=1.2)

    fig.tight_layout()
    fig.savefig(OUT / "fig4_optB_2panel_obj_exp.png", dpi=300, facecolor="white")
    fig.savefig(OUT / "fig4_optB_2panel_obj_exp.pdf", facecolor="white")
    plt.close(fig)
    return fam_stats, ct_stats


# =============================================================================
# SECTION 4.3: PERSPECTIVE SPECIFICITY (Head vs Fixed — Options A & B)
# =============================================================================
def make_fig5_options(head_rec, fixed_rec, scs, seeds):
    persp_modes = ["saycam-dino", "babyview", "dino-in100", "web-dinov2", "web-dinov3", "clip", "rgb"]
    budgets = (10, 25, 50, 100)
    shifts, head_means, fix_means = {}, {}, {}
    for m in persp_modes:
        diffs, hvs, fvs = [], [], []
        for sc in scs:
            for b in budgets:
                for s in seeds:
                    dh = head_rec.get((m, sc, b, s))
                    df = fixed_rec.get((m, sc, b, s))
                    if dh and df and "category_test" in dh["eval"] and "category_test" in df["eval"]:
                        hv = 100.0 * dh["eval"]["category_test"]["success_rate"]
                        fv = 100.0 * df["eval"]["category_test"]["success_rate"]
                        diffs.append(hv - fv)
                        hvs.append(hv)
                        fvs.append(fv)
        shifts[m] = bootstrap_ci(diffs)
        head_means[m] = float(np.mean(hvs)) if hvs else float("nan")
        fix_means[m] = float(np.mean(fvs)) if fvs else float("nan")

    # --- OPTION A: Ultra-Clean Single-Column Diverging Bar Chart ---
    fig, ax = plt.subplots(figsize=(3.45, 2.45), dpi=300, facecolor="white")
    style_axes(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", linestyle="--", linewidth=0.5, color="#E2E8F0")

    ys = np.arange(len(persp_modes))[::-1]
    ax.axvline(0, color="#334155", linewidth=1.0, zorder=3)
    # Soft semantic background tint (left = favors third-person, right = favors egocentric)
    ax.axvspan(0, 22, color="#FEF2F2", alpha=0.45, zorder=0)
    ax.axvspan(-22, 0, color="#EFF6FF", alpha=0.45, zorder=0)

    for y, m in zip(ys, persp_modes):
        mean, lo, hi = shifts[m]
        ax.barh(y, mean, height=0.58, color=COLORS[m], alpha=0.92, zorder=3)
        ax.errorbar(mean, y, xerr=[[mean - lo], [hi - mean]], fmt="none", ecolor="#1E293B", elinewidth=0.95, capsize=2.2, zorder=4)
        sig = "*" if (lo > 0 or hi < 0) else ""
        if mean >= 0:
            ax.text(hi + 0.7, y, f"{mean:+.1f}{sig}", fontsize=6.6, fontweight="bold", color=COLORS[m], va="center", ha="left")
        else:
            ax.text(lo - 0.7, y, f"{mean:+.1f}{sig}", fontsize=6.6, fontweight="bold", color=COLORS[m], va="center", ha="right")

    ax.set_yticks(ys)
    ax.set_yticklabels([DISPLAY[m] for m in persp_modes], fontsize=7.4)
    ax.set_xlabel("Egocentric − Third-Person (pp)", fontsize=7.4, fontweight="bold", color="#1E293B")
    ax.set_xlim(-21.5, 19.5)
    ax.text(-20.5, len(persp_modes) - 0.32, "← Third-Person", fontsize=6.3, color="#2B6CB0", fontweight="bold", va="bottom", ha="left")
    ax.text(18.5, len(persp_modes) - 0.32, "Egocentric →", fontsize=6.3, color="#C0392B", fontweight="bold", va="bottom", ha="right")
    fig.tight_layout()
    fig.savefig(OUT / "fig5_optA_diverging_bars.png", dpi=300, facecolor="white")
    fig.savefig(OUT / "fig5_optA_diverging_bars.pdf", facecolor="white")
    plt.close(fig)

    # --- OPTION B: 2-Panel (Left: Crossing Slopegraph | Right: Paired Shift Bars) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.50), dpi=300, facecolor="white", gridspec_kw={"width_ratios": [1.0, 1.22]})

    # Left: Crossing slopegraph for the 5 DINO models (crystal clear X-crossing!)
    style_axes(ax1)
    slope_modes = ["saycam-dino", "babyview", "dino-in100", "web-dinov2", "web-dinov3"]
    for m in slope_modes:
        lw = 2.2 if m in ("saycam-dino", "babyview") else 1.5
        ax1.plot([0, 1], [fix_means[m], head_means[m]], color=COLORS[m], marker="o", markersize=5.0, linewidth=lw, zorder=4 if m in ("saycam-dino", "babyview") else 3)

    # Non-overlapping labels on right side
    right_pts = sorted([(head_means[m], m) for m in slope_modes])
    placed = []
    for y_raw, m in right_pts:
        y_lab = y_raw
        if placed and y_lab < placed[-1] + 2.8:
            y_lab = placed[-1] + 2.8
        placed.append(y_lab)
        ax1.text(1.06, y_lab, DISPLAY[m], fontsize=6.8, fontweight="bold" if m in ("saycam-dino", "babyview") else "normal",
                 color=COLORS[m], va="center", ha="left")
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(["Third-Person\n(Fixed)", "Egocentric\n(Head)"], fontsize=7.6, fontweight="bold")
    ax1.set_xlim(-0.18, 1.72)
    ax1.set_ylabel("Unseen Category Success (%)", fontsize=7.6, fontweight="bold", color="#1E293B")
    ax1.set_title("(a) Perspective Sign Reversal", fontsize=8.2, fontweight="bold", color="#1E293B", pad=6)

    # Right: Diverging bars with 95% CIs
    style_axes(ax2)
    ax2.grid(axis="y", visible=False)
    ax2.grid(axis="x", linestyle="--", linewidth=0.5, color="#E2E8F0")
    ax2.axvline(0, color="#334155", linewidth=1.0, zorder=3)
    ax2.axvspan(0, 22, color="#FEF2F2", alpha=0.45, zorder=0)
    ax2.axvspan(-22, 0, color="#EFF6FF", alpha=0.45, zorder=0)
    for y, m in zip(ys, persp_modes):
        mean, lo, hi = shifts[m]
        ax2.barh(y, mean, height=0.58, color=COLORS[m], alpha=0.92, zorder=3)
        ax2.errorbar(mean, y, xerr=[[mean - lo], [hi - mean]], fmt="none", ecolor="#1E293B", elinewidth=0.95, capsize=2.2, zorder=4)
        sig = "*" if (lo > 0 or hi < 0) else ""
        ax2.text((hi + 0.7) if mean >= 0 else (lo - 0.7), y, f"{mean:+.1f}{sig}", fontsize=6.5,
                 fontweight="bold", color=COLORS[m], va="center", ha="left" if mean >= 0 else "right")
    ax2.set_yticks(ys)
    ax2.set_yticklabels([DISPLAY[m] for m in persp_modes], fontsize=7.3)
    ax2.set_xlabel("Egocentric − Third-Person (pp)", fontsize=7.5, fontweight="bold", color="#1E293B")
    ax2.set_title("(b) Paired Shift (95% CI)", fontsize=8.2, fontweight="bold", color="#1E293B", pad=6)
    ax2.set_xlim(-21.5, 19.5)

    fig.tight_layout()
    fig.savefig(OUT / "fig5_optB_slopegraph.png", dpi=300, facecolor="white")
    fig.savefig(OUT / "fig5_optB_slopegraph.pdf", facecolor="white")
    plt.close(fig)
    return shifts, head_means, fix_means


# =============================================================================
# SECTION 4.4: SKILL FAMILIES & FAILURE-MODE DIAGNOSTIC (Option A)
# =============================================================================
def make_fig6_optionA(head_rec, scs, seeds):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.55), dpi=300, facecolor="white", gridspec_kw={"width_ratios": [1.18, 1.0]})

    # Left panel: Grouped bars across the 4 Skill Families for 4 representative models (b=100, mean NS+IT)
    style_axes(ax1)
    rep_modes = ["saycam-dino", "babyview", "web-dinov2", "clip"]
    x = np.arange(len(FAMILIES))
    w = 0.19
    for i, m in enumerate(rep_modes):
        vals = []
        for fam in FAMILIES:
            fam_scs = [sc for sc in scs if SKILL_FAMILY[sc] == fam]
            vs = []
            for sc in fam_scs:
                for s in seeds:
                    d = head_rec.get((m, sc, 100, s))
                    if d:
                        for sp in ("novel_start", "instance_test"):
                            if sp in d["eval"]:
                                vs.append(100.0 * d["eval"][sp]["success_rate"])
            vals.append(float(np.mean(vs)) if vs else 0.0)
        ax1.bar(x + (i - 1.5) * w, vals, width=w * 0.90, color=COLORS[m], alpha=0.92, label=DISPLAY[m], zorder=3)

    ax1.set_xticks(x)
    ax1.set_xticklabels(FAMILIES, fontsize=7.0)
    ax1.set_ylabel("Success Rate (%, 100 demos)", fontsize=7.5, fontweight="bold", color="#1E293B")
    ax1.set_title("(a) Performance by Skill Family", fontsize=8.2, fontweight="bold", color="#1E293B", pad=6)
    ax1.set_ylim(0, 88)
    ax1.legend(loc="upper right", ncol=2, frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=6.2)

    # Right panel: Behavioral Failure-Mode Breakdown on Two-Object Tasks (Success | Wrong-Target | Missed Grasp)
    style_axes(ax2)
    ax2.grid(axis="y", visible=False)
    ax2.grid(axis="x", linestyle="--", linewidth=0.5, color="#E2E8F0")
    err_modes = ["saycam-dino", "babyview", "dino-in100", "web-dinov2", "web-dinov3", "clip", "rgb"]
    ys = np.arange(len(err_modes))[::-1]
    two_scs = [sc for sc in TWO_OBJ_TASKS if sc in scs]

    for y, m in zip(ys, err_modes):
        succs, wrongs = [], []
        for sc in two_scs:
            for s in seeds:
                d = head_rec.get((m, sc, 100, s))
                if d:
                    for sp in ("novel_start", "instance_test"):
                        if sp in d["eval"]:
                            succs.append(100.0 * d["eval"][sp]["success_rate"])
                            wrongs.append(100.0 * d["eval"][sp].get("wrong_target_rate", 0.0))
        s_pct = float(np.mean(succs))
        w_pct = float(np.mean(wrongs))
        m_pct = max(0.0, 100.0 - s_pct - w_pct)
        ax2.barh(y, s_pct, height=0.56, color="#2E8B78", alpha=0.92, zorder=3)
        ax2.barh(y, w_pct, left=s_pct, height=0.56, color="#F59E0B", alpha=0.92, zorder=3)
        ax2.barh(y, m_pct, left=s_pct + w_pct, height=0.56, color="#E2E8F0", zorder=3)
        if s_pct >= 14:
            ax2.text(s_pct / 2, y, f"{s_pct:.0f}%", fontsize=6.3, fontweight="bold", color="white", ha="center", va="center", zorder=4)
        if w_pct >= 10:
            ax2.text(s_pct + w_pct / 2, y, f"{w_pct:.0f}%", fontsize=6.3, fontweight="bold", color="#1E293B", ha="center", va="center", zorder=4)

    ax2.set_yticks(ys)
    ax2.set_yticklabels([DISPLAY[m] for m in err_modes], fontsize=7.3)
    ax2.set_xlim(0, 100)
    ax2.set_xlabel("Episode Outcome Breakdown (%)", fontsize=7.5, fontweight="bold", color="#1E293B")
    ax2.set_title("(b) Two-Object Grounding Bottleneck", fontsize=8.2, fontweight="bold", color="#1E293B", pad=6)
    handles = [
        Patch(facecolor="#2E8B78", label="Success"),
        Patch(facecolor="#F59E0B", label="Wrong Target"),
        Patch(facecolor="#E2E8F0", label="Missed / Timeout"),
    ]
    ax2.legend(handles=handles, loc="upper center", ncol=3, frameon=False, fontsize=6.0, bbox_to_anchor=(0.5, -0.22))

    fig.tight_layout()
    fig.savefig(OUT / "fig6_optA_skills_and_errors.png", dpi=300, facecolor="white", bbox_inches="tight")
    fig.savefig(OUT / "fig6_optA_skills_and_errors.pdf", facecolor="white", bbox_inches="tight")
    plt.close(fig)


def make_fig6_optionB(head_rec, fixed_rec, scs, seeds):
    """Option B for Sec 4.4: Single-column Embodiment Viewpoint Effect (Head - Fixed by Skill Family)."""
    fig, ax = plt.subplots(figsize=(3.55, 2.35), dpi=300, facecolor="white")
    style_axes(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", linestyle="--", linewidth=0.5, color="#E2E8F0")
    ax.axvline(0, color="#334155", linewidth=1.0, zorder=3)
    ax.axvspan(0, 26, color="#FEF2F2", alpha=0.40, zorder=0)
    ax.axvspan(-26, 0, color="#EFF6FF", alpha=0.40, zorder=0)

    # Compute Head - Fixed (b=100, Unseen Layout + Unseen Instance mean) across DINO models per skill family
    dino_modes = ["saycam-dino", "babyview", "dino-in100", "web-dinov2", "web-dinov3"]
    fam_colors = ["#3B6E9C", "#2E8B78", "#D97706", "#C0392B"]
    ys = np.arange(len(FAMILIES))[::-1]
    for y, fam, col in zip(ys, FAMILIES, fam_colors):
        fam_scs = [sc for sc in scs if SKILL_FAMILY[sc] == fam]
        diffs = []
        for m in dino_modes:
            for sc in fam_scs:
                for s in seeds:
                    dh = head_rec.get((m, sc, 100, s))
                    df = fixed_rec.get((m, sc, 100, s))
                    if dh and df:
                        for sp in ("novel_start", "instance_test"):
                            if sp in dh["eval"] and sp in df["eval"]:
                                diffs.append(100.0 * (dh["eval"][sp]["success_rate"] - df["eval"][sp]["success_rate"]))
        mn, lo, hi = bootstrap_ci(diffs)
        ax.barh(y, mn, height=0.55, color=col, alpha=0.90, zorder=3)
        ax.errorbar(mn, y, xerr=[[mn - lo], [hi - mn]], fmt="none", ecolor="#1E293B", elinewidth=1.0, capsize=2.4, zorder=4)
        sig = "*" if (lo > 0 or hi < 0) else ""
        if mn >= 0:
            ax.text(hi + 0.9, y, f"{mn:+.1f}{sig}", fontsize=6.8, fontweight="bold", color=col, va="center", ha="left")
        else:
            ax.text(lo - 0.9, y, f"{mn:+.1f}{sig}", fontsize=6.8, fontweight="bold", color=col, va="center", ha="right")

    ax.set_yticks(ys)
    ax.set_yticklabels([f.replace("\n", " ") for f in FAMILIES], fontsize=7.2)
    ax.set_xlabel("Egocentric − Third-Person (pp)", fontsize=7.3, fontweight="bold", color="#1E293B")
    ax.set_xlim(-35, 24)
    ax.text(-33.5, len(FAMILIES) - 0.32, "← Third-Person", fontsize=6.2, color="#2B6CB0", fontweight="bold", va="bottom", ha="left")
    ax.text(22.8, len(FAMILIES) - 0.32, "Egocentric →", fontsize=6.2, color="#C0392B", fontweight="bold", va="bottom", ha="right")
    fig.tight_layout()
    fig.savefig(OUT / "fig6_optB_camera_by_skill.png", dpi=300, facecolor="white")
    fig.savefig(OUT / "fig6_optB_camera_by_skill.pdf", facecolor="white")
    plt.close(fig)


# =============================================================================
# TABLE 2 OPTIONS (LaTeX + Markdown Summary)
# =============================================================================
def build_tables_and_summary(head_rec, fixed_rec, scs, seeds, budgets, fam_stats, ct_stats, shifts):
    # Compute full Table 2 numbers at b=25 and b=100
    rows_25, rows_100 = {}, {}
    for m in MODES:
        r25 = [split_mean(head_rec, m, scs, 25, seeds, sp)[0] for sp in ("novel_start", "instance_test", "category_test")]
        r100 = [split_mean(head_rec, m, scs, 100, seeds, sp)[0] for sp in ("novel_start", "instance_test", "category_test")]
        rows_25[m] = r25 + [float(np.mean(r25))]
        rows_100[m] = r100 + [float(np.mean(r100))]

    def fmt_col(rows_dict, col_idx):
        vals = {m: rows_dict[m][col_idx] for m in MODES}
        ordered = sorted(vals.values(), reverse=True)
        best, second = ordered[0], ordered[1]
        out = {}
        for m, v in vals.items():
            s = f"{v:.1f}"
            if abs(v - best) < 1e-6:
                out[m] = f"\\textbf{{{s}}}"
            elif abs(v - second) < 1e-6:
                out[m] = f"\\underline{{{s}}}"
            else:
                out[m] = s
        return out

    # Option A LaTeX: Ultra-clean single-column 100-demo table (9 rows x 4 cols)
    c100 = [fmt_col(rows_100, i) for i in range(4)]
    tex_optA = [
        "% Table 2 Option A: Ultra-clean single-column 100-demo summary",
        "\\begin{table}[t]",
        "\\centering",
        "\\caption{\\textbf{Egocentric visuomotor success (\\%, 100 demonstrations).} Bold = best, underline = second-best.}",
        "\\label{tab:main_results}",
        "\\scriptsize",
        "\\setlength{\\tabcolsep}{3.5pt}",
        "\\begin{tabular}{@{}lcccc@{}}",
        "\\toprule",
        "\\textbf{Model} & \\textbf{Layout} & \\textbf{Instance} & \\textbf{Category} & \\textbf{Mean} \\\\",
        "\\midrule",
    ]
    groups = [
        ["saycam-dino", "babyview"],
        ["dino-in100", "web-dinov2", "web-dinov3"],
        ["clip"],
        ["rgb", "random", "blind"],
    ]
    for gi, grp in enumerate(groups):
        for m in grp:
            tex_optA.append(f"{DISPLAY[m]} & {c100[0][m]} & {c100[1][m]} & {c100[2][m]} & {c100[3][m]} \\\\")
        if gi < len(groups) - 1:
            tex_optA.append("\\midrule")
    tex_optA += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    (OUT / "table2_optA_clean_100demo.tex").write_text("\n".join(tex_optA) + "\n")

    # Option B LaTeX: Compact Low-Data (25) + Full-Data (100) two-column table
    c25 = [fmt_col(rows_25, i) for i in range(3)]
    tex_optB = [
        "% Table 2 Option B: Compact Low-Data (25 demos) vs. Full-Data (100 demos)",
        "\\begin{table*}[t]",
        "\\centering",
        "\\caption{\\textbf{Egocentric visuomotor success (\\%) in low-data (25 demos) and full-data (100 demos) regimes.} Bold = best, underline = second-best.}",
        "\\label{tab:main_results}",
        "\\footnotesize",
        "\\setlength{\\tabcolsep}{5pt}",
        "\\begin{tabular}{@{}l|ccc|ccc@{}}",
        "\\toprule",
        " & \\multicolumn{3}{c|}{\\textbf{25 Demonstrations (Low-Data)}} & \\multicolumn{3}{c}{\\textbf{100 Demonstrations}} \\\\",
        "\\textbf{Model} & \\textbf{Unseen Layout} & \\textbf{Unseen Instance} & \\textbf{Unseen Category} & \\textbf{Unseen Layout} & \\textbf{Unseen Instance} & \\textbf{Unseen Category} \\\\",
        "\\midrule",
    ]
    for gi, grp in enumerate(groups):
        for m in grp:
            tex_optB.append(
                f"{DISPLAY[m]} & {c25[0][m]} & {c25[1][m]} & {c25[2][m]} & {c100[0][m]} & {c100[1][m]} & {c100[2][m]} \\\\"
            )
        if gi < len(groups) - 1:
            tex_optB.append("\\midrule")
    tex_optB += ["\\bottomrule", "\\end{tabular}", "\\end{table*}"]
    (OUT / "table2_optB_low_and_full.tex").write_text("\n".join(tex_optB) + "\n")

    # Save exact machine-readable metrics snapshot
    snap = {
        "n_scenarios": len(scs),
        "scenarios": scs,
        "seeds": list(seeds),
        "plotted_budgets": budgets,
        "table_25": rows_25,
        "table_100": rows_100,
        "rgb_gain_fam_100": fam_stats,
        "rgb_gain_ct_100": ct_stats,
        "head_minus_fixed_ct": shifts,
    }
    (OUT / "current_metrics_snapshot.json").write_text(json.dumps(snap, indent=2))
    print(f"Built all Table 2 & Fig 3-6 options cleanly on {len(scs)} scenarios x {len(seeds)} seeds (budgets={budgets})!")
    print("\n--- Quick Preview: 100 demos (Unseen Layout / Instance / Category / Mean) ---")
    for m in MODES:
        r = rows_100[m]
        print(f"  {DISPLAY[m]:15s}: {r[0]:5.1f} / {r[1]:5.1f} / {r[2]:5.1f} | Mean={r[3]:5.1f}")
    print("\n--- Quick Preview: 25 demos (Unseen Layout / Instance / Category) ---")
    for m in MODES:
        r = rows_25[m]
        print(f"  {DISPLAY[m]:15s}: {r[0]:5.1f} / {r[1]:5.1f} / {r[2]:5.1f}")
    print("\n--- Quick Preview: Head - Fixed on Unseen Category (10/25/100 pooled) ---")
    for m, (mn, lo, hi) in shifts.items():
        sig = "*" if (lo > 0 or hi < 0) else ""
        print(f"  {DISPLAY[m]:15s}: {mn:+5.1f} pp [{lo:+5.1f}, {hi:+5.1f}]{sig}")


def main():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })
    head_rec = load_records(HEAD_DIR)
    fixed_rec = load_records(FIXED_DIR)
    scs, seeds = active_scenarios_and_seeds(head_rec, fixed_rec)
    budgets = make_fig3_options(head_rec, scs, seeds)
    fam_stats, ct_stats = make_fig4_options(head_rec, scs, seeds)
    shifts, _, _ = make_fig5_options(head_rec, fixed_rec, scs, seeds)
    make_fig6_optionA(head_rec, scs, seeds)
    make_fig6_optionB(head_rec, fixed_rec, scs, seeds)
    build_tables_and_summary(head_rec, fixed_rec, scs, seeds, budgets, fam_stats, ct_stats, shifts)


if __name__ == "__main__":
    main()

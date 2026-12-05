#!/usr/bin/env python3
"""Generate canonical tables, paired bootstrap 95% CIs, and publication plots for ChildPlay v3 r01."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

MODES = ("state", "saycam-dino", "babyview", "web-dinov3", "web-dinov2", "clip", "random", "blind")
MODE_LABELS = {
    "state": "State (Oracle)",
    "saycam-dino": "SAYCam-DINO (ViT-B/14)",
    "babyview": "BabyView-DINO (ViT-B/16)",
    "web-dinov3": "Web-DINOv3 (ViT-B/16)",
    "web-dinov2": "Web-DINOv2 (ViT-B/14)",
    "clip": "CLIP (ViT-B/16)",
    "random": "Random ViT-B/16",
    "blind": "Blind (Proprio)",
}
MODE_COLORS = {
    "state": "#222222",
    "saycam-dino": "#E05A47",
    "babyview": "#F29E4C",
    "web-dinov3": "#2B6CB0",
    "web-dinov2": "#48A9A6",
    "clip": "#805AD5",
    "random": "#718096",
    "blind": "#CBD5E0",
}
FAMILIES = {
    "Classic\n(4 tasks)": ["floor/reach", "floor/lift", "highchair/place", "floor/stack"],
    "Affordances\n(4 tasks)": ["floor/roll", "book_nook/open_book", "highchair/pour", "table/pull_drawer"],
    "Bimanual\n(2 tasks)": ["floor/bimanual_lift", "table/bimanual_lift"],
    "Locomotion\n(2 tasks)": ["crawl/lift", "walk/lift"],
}
SCENARIOS = [sc for grp in FAMILIES.values() for sc in grp]
VISUALLY_GATED = [sc for sc in SCENARIOS if sc not in ("table/pull_drawer", "book_nook/open_book")]
SPLITS = ("novel_start", "instance_test", "category_test")
BUDGETS = (10, 25, 100)


def load_index(res_dir: Path) -> dict:
    idx = {}
    for p in sorted(res_dir.glob("*.json")):
        if p.name.startswith("_") or p.name.startswith("r01_"):
            continue
        r = json.loads(p.read_text())
        if "mode" in r and "eval" in r:
            idx[(r["mode"], r["scenario"], r["budget"], r["seed"])] = r
    return idx


def bootstrap_mean_ci(vals: np.ndarray, n_boot: int = 5000, seed: int = 42):
    vals = np.asarray(vals, dtype=np.float64)
    if len(vals) == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    boot = rng.choice(vals, size=(n_boot, len(vals)), replace=True).mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(vals.mean()), float(lo), float(hi)


def paired_delta_ci(idx: dict, m_a: str, m_b: str, scenarios: list[str], budget: int, split: str, seeds=(0, 1)):
    diffs = []
    for sc in scenarios:
        for s in seeds:
            ra = idx.get((m_a, sc, budget, s))
            rb = idx.get((m_b, sc, budget, s))
            if ra and rb and split in ra["eval"] and split in rb["eval"]:
                diffs.append((ra["eval"][split]["success_rate"] - rb["eval"][split]["success_rate"]) * 100.0)
    return bootstrap_mean_ci(np.array(diffs)), len(diffs)


def mode_split_vals(idx: dict, mode: str, scenarios: list[str], budget: int, split: str, seeds=(0, 1)):
    vals, wts = [], []
    for sc in scenarios:
        for s in seeds:
            r = idx.get((mode, sc, budget, s))
            if r and split in r["eval"]:
                vals.append(r["eval"][split]["success_rate"] * 100.0)
                wts.append(r["eval"][split]["wrong_target_rate"] * 100.0)
    return np.array(vals, dtype=np.float64), np.array(wts, dtype=np.float64)


def make_figures(idx: dict, fig_dir: Path):
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    # Figure 1: Sample efficiency curves (3 panels = 3 splits)
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), sharey=True)
    split_titles = {"novel_start": "Novel Start (12 tasks)", "instance_test": "Unseen Instance (12 tasks)", "category_test": "Unseen Category (5 tasks)"}
    for ax, sp in zip(axes, SPLITS):
        for m in MODES:
            ys, los, his = [], [], []
            for b in BUDGETS:
                vals, _ = mode_split_vals(idx, m, SCENARIOS, b, sp)
                mu, lo, hi = bootstrap_mean_ci(vals)
                ys.append(mu); los.append(mu - lo); his.append(hi - mu)
            ls = "--" if m in ("state", "blind", "random") else "-"
            lw = 2.4 if m in ("saycam-dino", "babyview", "web-dinov3", "web-dinov2") else 1.7
            mk = "o" if m not in ("state", "blind") else "s"
            ax.plot(BUDGETS, ys, label=MODE_LABELS[m], color=MODE_COLORS[m], linestyle=ls, linewidth=lw, marker=mk, markersize=5.5)
        ax.set_xscale("log")
        ax.set_xticks(BUDGETS)
        ax.set_xticklabels([str(b) for b in BUDGETS])
        ax.set_xlabel("Demonstrations per scenario (log scale)")
        ax.set_title(split_titles[sp], fontweight="bold")
        ax.set_ylim(0, 95)
        ax.grid(axis="y", alpha=0.25)
    axes[0].set_ylabel("Closed-loop Success Rate (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.06))
    fig.suptitle("ChildPlay v3 (fw-v3.1): Frozen ViT Attentive Probe Sample Efficiency & Generalization", fontweight="bold", y=1.01)
    fig.tight_layout(rect=[0, 0.08, 1, 0.98])
    fig.savefig(fig_dir / "fig1_sample_efficiency.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: Skill-family breakdown at Budget=100 (novel_start + instance_test mean) + Category Test
    fig, ax = plt.subplots(figsize=(12.5, 4.6))
    groups = list(FAMILIES.keys()) + ["Unseen Cat.\n(5 tasks)"]
    x = np.arange(len(groups))
    plot_modes = ("state", "saycam-dino", "babyview", "web-dinov3", "web-dinov2", "clip", "random", "blind")
    w = 0.095
    for i, m in enumerate(plot_modes):
        heights = []
        for g in groups:
            if g.startswith("Unseen Cat"):
                vals, _ = mode_split_vals(idx, m, SCENARIOS, 100, "category_test")
                heights.append(float(vals.mean()) if len(vals) else 0.0)
            else:
                v1, _ = mode_split_vals(idx, m, FAMILIES[g], 100, "novel_start")
                v2, _ = mode_split_vals(idx, m, FAMILIES[g], 100, "instance_test")
                heights.append(float(np.concatenate([v1, v2]).mean()))
        offset = (i - (len(plot_modes) - 1) / 2) * w
        ax.bar(x + offset, heights, width=w * 0.92, label=MODE_LABELS[m], color=MODE_COLORS[m], edgecolor="white", linewidth=0.4)
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_ylabel("Closed-loop Success Rate (%) at 100 Demos")
    ax.set_ylim(0, 102)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.18))
    ax.set_title("ChildPlay v3 (b=100): Performance by Skill Family (NS+IT Mean) & Unseen Categories", fontweight="bold", pad=42)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_skill_families_b100.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Figure 3: 8 modes x 12 scenarios heatmap at b=100 (NS+IT mean)
    mat = np.zeros((len(MODES), len(SCENARIOS)))
    for i, m in enumerate(MODES):
        for j, sc in enumerate(SCENARIOS):
            v1, _ = mode_split_vals(idx, m, [sc], 100, "novel_start")
            v2, _ = mode_split_vals(idx, m, [sc], 100, "instance_test")
            mat[i, j] = np.concatenate([v1, v2]).mean() if (len(v1) + len(v2)) else np.nan
    fig, ax = plt.subplots(figsize=(13.0, 4.8))
    im = ax.imshow(mat, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
    ax.set_yticks(range(len(MODES)))
    ax.set_yticklabels([MODE_LABELS[m] for m in MODES])
    ax.set_xticks(range(len(SCENARIOS)))
    ax.set_xticklabels([sc.replace("/", "\n") for sc in SCENARIOS], fontsize=8.5)
    for i in range(len(MODES)):
        for j in range(len(SCENARIOS)):
            v = mat[i, j]
            if np.isfinite(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8.5, color="white" if v > 55 else "black", fontweight="bold")
    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cbar.set_label("Success Rate (%)")
    ax.set_title("ChildPlay v3 (b=100): Per-Scenario Closed-Loop Success (Mean of Novel Start & Unseen Instance)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_scenario_heatmap_b100.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results_dir", type=Path)
    args = p.parse_args()
    idx = load_index(args.results_dir)
    n_total = len(idx)
    expected = len(MODES) * len(SCENARIOS) * len(BUDGETS) * 2

    lines = [
        f"# ChildPlay v3 Canonical Evaluation Report (`r01`, `fw-v3.1`)",
        "",
        f"- **Completed runs:** **{n_total} / {expected}** (`8` matched modes × `12` scenarios × `3` budgets × `2` seeds, `20` unseen Homes Pro HD resets/split).",
        f"- **Architecture:** Frozen ViT `14×14` patch tokens → parameter-free `LayerNorm(768)` → shared Siamese `Linear(768→128)` → 1-layer `MultiheadAttention(128, 4, drop=0.1)` → 2-layer ACT-chunked BC MLP (`chunk=4, exec=2`, `1600` steps).",
        "",
    ]

    metrics_out = {"completed": n_total, "expected": expected, "macro": {}, "paired_deltas": {}, "families_b100": {}}

    for b in BUDGETS:
        lines.append(f"## Macro Summary — Budget = {b} Demos (95% Bootstrap CI)")
        lines.append("| Mode | Novel Start (12) | Unseen Instance (12) | Unseen Category (5) | 10 Visually-Gated (NS/IT) |")
        lines.append("| :--- | ---: | ---: | ---: | ---: |")
        metrics_out["macro"][str(b)] = {}
        for m in MODES:
            row = {}
            cells = []
            for sp in SPLITS:
                vals, wts = mode_split_vals(idx, m, SCENARIOS, b, sp)
                mu, lo, hi = bootstrap_mean_ci(vals)
                row[sp] = {"mean": round(mu, 2), "ci_lo": round(lo, 2), "ci_hi": round(hi, 2), "wt": round(float(wts.mean()), 2) if len(wts) else None}
                cells.append(f"**{mu:.1f}%** [{lo:.1f}, {hi:.1f}]" if m in ("saycam-dino", "babyview", "web-dinov3", "web-dinov2") else f"{mu:.1f}% [{lo:.1f}, {hi:.1f}]")
            vg_ns, _ = mode_split_vals(idx, m, VISUALLY_GATED, b, "novel_start")
            vg_it, _ = mode_split_vals(idx, m, VISUALLY_GATED, b, "instance_test")
            vg_mu = float(np.concatenate([vg_ns, vg_it]).mean())
            row["visually_gated_ns_it"] = round(vg_mu, 2)
            metrics_out["macro"][str(b)][m] = row
            lines.append(f"| {MODE_LABELS[m]} | {cells[0]} | {cells[1]} | {cells[2]} | {vg_mu:.1f}% |")
        lines.append("")

    # Paired bootstrap contrasts
    lines.append("## Key Paired Contrasts (Exact Same Scenario × Seed × Reset Pairs, 95% Bootstrap CI)")
    lines.append("| Contrast | Budget | Novel Start Δ (pp) | Instance Test Δ (pp) | Category Test Δ (pp) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: |")
    contrasts = [
        ("saycam-dino", "web-dinov2", "ViT-B/14: SAYCam − Web-DINOv2"),
        ("babyview", "web-dinov3", "ViT-B/16: BabyView − Web-DINOv3"),
        ("babyview", "clip", "ViT-B/16: BabyView − CLIP"),
        ("saycam-dino", "web-dinov3", "SAYCam − Web-DINOv3"),
        ("saycam-dino", "random", "SAYCam − Random ViT"),
        ("babyview", "random", "BabyView − Random ViT"),
        ("web-dinov3", "clip", "ViT-B/16: Web-DINOv3 − CLIP"),
    ]
    for m_a, m_b, label in contrasts:
        for b in (25, 100):
            parts = []
            c_rec = {}
            for sp in SPLITS:
                (mu, lo, hi), n_p = paired_delta_ci(idx, m_a, m_b, SCENARIOS, b, sp)
                c_rec[sp] = {"delta": round(mu, 2), "ci_lo": round(lo, 2), "ci_hi": round(hi, 2), "n": n_p}
                star = "*" if (lo > 0 or hi < 0) else ""
                parts.append(f"{mu:+.1f}{star} [{lo:+.1f}, {hi:+.1f}]")
            metrics_out["paired_deltas"][f"{m_a}_vs_{m_b}_b{b}"] = c_rec
            lines.append(f"| {label} | {b} | {parts[0]} | {parts[1]} | {parts[2]} |")
    lines.append("")

    # Skill family breakdown at b=100
    lines.append("## Skill-Family Breakdown at Budget = 100 (Mean of Novel Start & Unseen Instance)")
    lines.append("| Mode | Classic (4) | Affordances (4) | Bimanual (2) | Locomotion (2) | Unseen Cat. (5) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: |")
    for m in MODES:
        vals_row = []
        f_rec = {}
        for fk, scs in FAMILIES.items():
            v1, _ = mode_split_vals(idx, m, scs, 100, "novel_start")
            v2, _ = mode_split_vals(idx, m, scs, 100, "instance_test")
            mu = float(np.concatenate([v1, v2]).mean())
            f_rec[fk.split("\n")[0]] = round(mu, 2)
            vals_row.append(f"{mu:.1f}%")
        vc, _ = mode_split_vals(idx, m, SCENARIOS, 100, "category_test")
        f_rec["Category"] = round(float(vc.mean()), 2)
        vals_row.append(f"{vc.mean():.1f}%")
        metrics_out["families_b100"][m] = f_rec
        lines.append(f"| {MODE_LABELS[m]} | " + " | ".join(vals_row) + " |")
    lines.append("")

    make_figures(idx, args.results_dir / "figures")
    (args.results_dir / "r01_metrics.json").write_text(json.dumps(metrics_out, indent=2) + "\n")
    (args.results_dir / "r01_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nSaved report & figures to {args.results_dir}")


if __name__ == "__main__":
    main()

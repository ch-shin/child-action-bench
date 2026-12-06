#!/usr/bin/env python3
"""Generate canonical 9-mode head vs fixed camera interaction report, paired bootstrap CIs, and plots."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ALL_MODES = ("state", "saycam-dino", "babyview", "web-dinov3", "web-dinov2", "clip", "random", "rgb", "blind")
VIS_MODES = ("saycam-dino", "babyview", "web-dinov3", "web-dinov2", "clip", "random", "rgb")
MODE_LABELS = {
    "state": "State (Oracle)",
    "saycam-dino": "SAYCam-DINO (B/14)",
    "babyview": "BabyView-DINO (B/16)",
    "web-dinov3": "Web-DINOv3 (B/16)",
    "web-dinov2": "Web-DINOv2 (B/14)",
    "clip": "CLIP (B/16)",
    "random": "Random ViT (B/16)",
    "rgb": "Raw RGB Patches",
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
    "rgb": "#D69E2E",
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
    for p in sorted(res_dir.glob("*__s*.json")):
        r = json.loads(p.read_text())
        if "mode" in r and "eval" in r:
            idx[(r["mode"], r["scenario"], r["budget"], r["seed"])] = r
    return idx


def boot_ci(vals: np.ndarray, n_boot: int = 5000, seed: int = 42):
    vals = np.asarray(vals, dtype=np.float64)
    if len(vals) == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    b = rng.choice(vals, size=(n_boot, len(vals)), replace=True).mean(axis=1)
    lo, hi = np.percentile(b, [2.5, 97.5])
    return float(vals.mean()), float(lo), float(hi)


def get_vals(idx: dict, mode: str, scenarios: list[str], budget: int, split: str, seeds=(0, 1)):
    out = []
    for sc in scenarios:
        for s in seeds:
            r = idx.get((mode, sc, budget, s))
            if r and split in r["eval"]:
                out.append(r["eval"][split]["success_rate"] * 100.0)
    return np.array(out, dtype=np.float64)


def cam_diff_ci(idx_head: dict, idx_fix: dict, mode: str, scenarios: list[str], budgets: tuple[int, ...], splits: tuple[str, ...], seeds=(0, 1)):
    diffs = []
    for sc in scenarios:
        for b in budgets:
            for s in seeds:
                rh = idx_head.get((mode, sc, b, s))
                rf = idx_fix.get((mode, sc, b, s))
                if not (rh and rf):
                    continue
                for sp in splits:
                    if sp in rh["eval"] and sp in rf["eval"]:
                        diffs.append((rh["eval"][sp]["success_rate"] - rf["eval"][sp]["success_rate"]) * 100.0)
    return boot_ci(np.array(diffs)), len(diffs)


def interaction_ci(idx_head: dict, idx_fix: dict, m_a: str, m_b: str, scenarios: list[str], budgets: tuple[int, ...], splits: tuple[str, ...], seeds=(0, 1)):
    """Difference-in-differences: (A_head - A_fixed) - (B_head - B_fixed), positive favors A on head camera."""
    dids = []
    for sc in scenarios:
        for b in budgets:
            for s in seeds:
                rah, raf = idx_head.get((m_a, sc, b, s)), idx_fix.get((m_a, sc, b, s))
                rbh, rbf = idx_head.get((m_b, sc, b, s)), idx_fix.get((m_b, sc, b, s))
                if not (rah and raf and rbh and rbf):
                    continue
                for sp in splits:
                    if all(sp in r["eval"] for r in (rah, raf, rbh, rbf)):
                        da = (rah["eval"][sp]["success_rate"] - raf["eval"][sp]["success_rate"]) * 100.0
                        db = (rbh["eval"][sp]["success_rate"] - rbf["eval"][sp]["success_rate"]) * 100.0
                        dids.append(da - db)
    return boot_ci(np.array(dids)), len(dids)


def paired_delta_ci(idx: dict, m_a: str, m_b: str, scenarios: list[str], budget: int, split: str, seeds=(0, 1)):
    diffs = []
    for sc in scenarios:
        for s in seeds:
            ra, rb = idx.get((m_a, sc, budget, s)), idx.get((m_b, sc, budget, s))
            if ra and rb and split in ra["eval"] and split in rb["eval"]:
                diffs.append((ra["eval"][split]["success_rate"] - rb["eval"][split]["success_rate"]) * 100.0)
    return boot_ci(np.array(diffs)), len(diffs)


def make_figures(idx_h: dict, idx_f: dict, fig_dir: Path):
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    # Fig 1: Head vs Fixed at b=100 across 3 splits (7 visual modes + state/blind lines)
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.9), sharey=True)
    titles = {"novel_start": "Novel Start (12 tasks)", "instance_test": "Unseen Instance (12 tasks)", "category_test": "Unseen Category (5 tasks)"}
    short_labels = {
        "saycam-dino": "SAYCam\n(B/14)",
        "babyview": "BabyView\n(B/16)",
        "web-dinov3": "Web-DINOv3\n(B/16)",
        "web-dinov2": "Web-DINOv2\n(B/14)",
        "clip": "CLIP\n(B/16)",
        "random": "Random\n(B/16)",
        "rgb": "Raw RGB\nPatches",
    }
    x = np.arange(len(VIS_MODES))
    w = 0.36
    b_head = b_fix = l_st = l_bl = None
    for ax, sp in zip(axes, SPLITS):
        h_vals = [get_vals(idx_h, m, SCENARIOS, 100, sp).mean() for m in VIS_MODES]
        f_vals = [get_vals(idx_f, m, SCENARIOS, 100, sp).mean() for m in VIS_MODES]
        st = get_vals(idx_h, "state", SCENARIOS, 100, sp).mean()
        bl = get_vals(idx_h, "blind", SCENARIOS, 100, sp).mean()
        b_head = ax.bar(x - w / 2, h_vals, width=w, color="#2B6CB0", edgecolor="white")
        b_fix = ax.bar(x + w / 2, f_vals, width=w, color="#ED8936", edgecolor="white")
        l_st = ax.axhline(st, color="#222222", linestyle="--", linewidth=1.3)
        l_bl = ax.axhline(bl, color="#A0AEC0", linestyle=":", linewidth=1.5)
        for xi, hv, fv in zip(x, h_vals, f_vals):
            ax.text(xi - w / 2, hv + 1.2, f"{hv:.0f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#2B6CB0")
            ax.text(xi + w / 2, fv + 1.2, f"{fv:.0f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#C05621")
        ax.set_xticks(x)
        ax.set_xticklabels([short_labels[m] for m in VIS_MODES], fontsize=8.0)
        ax.set_title(titles[sp], fontweight="bold")
        ax.set_ylim(0, 96)
        ax.grid(axis="y", alpha=0.25)
    axes[0].set_ylabel("Closed-loop Success Rate (%) at 100 Demos")
    fig.legend(
        [b_head, b_fix, l_st, l_bl],
        ["Head (Egocentric)", "Fixed (Third-Person)", "State (Oracle)", "Blind (Proprio)"],
        loc="upper center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, 0.96),
    )
    fig.suptitle("ChildPlay v3 (fw-v3.1, b=100): Egocentric (Head) vs. Third-Person (Fixed) Camera", fontweight="bold", y=1.02)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(fig_dir / "fig_cam1_head_vs_fixed_b100.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Fig 2: Camera shift (Head - Fixed) forest plot across encoders (NS+IT all budgets, Category all budgets, Category b=100)
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.4), sharey=True)
    y = np.arange(len(VIS_MODES))
    panels = [
        (axes[0], (10, 25, 100), ("novel_start", "instance_test"), "All Budgets: NS + IT (12 tasks)"),
        (axes[1], (10, 25, 100), ("category_test",), "All Budgets: Unseen Category (5 tasks)"),
        (axes[2], (100,), ("category_test",), "Budget = 100: Unseen Category (5 tasks)"),
    ]
    for ax, b_tuple, sp_tuple, ttl in panels:
        ax.axvline(0, color="#4A5568", linestyle="--", linewidth=1.1)
        for i, m in enumerate(VIS_MODES):
            (mu, lo, hi), _ = cam_diff_ci(idx_h, idx_f, m, SCENARIOS, b_tuple, sp_tuple)
            ax.errorbar(mu, i, xerr=[[mu - lo], [hi - mu]], fmt="o", color=MODE_COLORS[m], markersize=7, capsize=4, linewidth=2.2)
            ax.text(hi + 0.7, i, f"{mu:+.1f}", va="center", fontsize=8.5, fontweight="bold")
        ax.set_xlabel("Head − Fixed (pp, 95% CI)")
        ax.set_title(ttl, fontweight="bold")
        ax.grid(axis="x", alpha=0.25)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([MODE_LABELS[m] for m in VIS_MODES])
    axes[0].invert_yaxis()
    fig.suptitle("Camera Shift (Head − Fixed): Child-Egocentric Models Retain/Gain on Unseen Categories in Head View", fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig_cam2_head_minus_fixed.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Fig 3: Per-skill-family Head vs Fixed shift at b=100 for key models
    key_modes = ("saycam-dino", "babyview", "web-dinov3", "web-dinov2", "clip", "rgb")
    fig, axes = plt.subplots(1, 4, figsize=(15.0, 4.0), sharey=True)
    for ax, (fk, scs) in zip(axes, FAMILIES.items()):
        x = np.arange(len(key_modes))
        h_v = [np.concatenate([get_vals(idx_h, m, scs, 100, "novel_start"), get_vals(idx_h, m, scs, 100, "instance_test")]).mean() for m in key_modes]
        f_v = [np.concatenate([get_vals(idx_f, m, scs, 100, "novel_start"), get_vals(idx_f, m, scs, 100, "instance_test")]).mean() for m in key_modes]
        ax.bar(x - 0.19, h_v, width=0.36, color="#2B6CB0", label="Head")
        ax.bar(x + 0.19, f_v, width=0.36, color="#ED8936", label="Fixed")
        ax.set_xticks(x)
        ax.set_xticklabels([m.replace("web-", "W-").replace("saycam-dino", "SAYCam").replace("babyview", "BabyV").upper() for m in key_modes], fontsize=7.5, rotation=25, ha="right")
        ax.set_title(fk.replace("\n", " "), fontweight="bold")
        ax.set_ylim(0, 95)
        ax.grid(axis="y", alpha=0.25)
    axes[0].set_ylabel("Success Rate (%) at b=100 (NS+IT)")
    axes[0].legend(frameon=False, loc="upper right")
    fig.suptitle("Skill-Family Breakdown: Head (Egocentric) vs. Fixed (Third-Person) at 100 Demos", fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig_cam3_skill_families_head_vs_fixed.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--head-dir", type=Path, required=True)
    p.add_argument("--fixed-dir", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    args = p.parse_args()

    idx_h = load_index(args.head_dir)
    idx_f = load_index(args.fixed_dir)
    # Camera-invariant controls (state, blind) copied logically into fixed index for unified tables
    for k, v in idx_h.items():
        if k[0] in ("state", "blind"):
            idx_f[k] = v

    args.out_dir.mkdir(parents=True, exist_ok=True)
    n_h = len(idx_h)
    n_f = sum(1 for k in idx_f if k[0] in VIS_MODES)

    lines = [
        "# ChildPlay v3 Canonical 9-Mode & Camera Interaction Report (`r01` + `r01_rgb` + `r02`, `fw-v3.1`)",
        "",
        f"- **Head camera (`r01` + `r01_rgb`):** **{n_h} / 648** runs (`9` modes × `12` scenarios × `3` budgets × `2` seeds).",
        f"- **Fixed camera (`r02`):** **{n_f} / 504** visual runs (`7` visual modes × `12` scenarios × `3` budgets × `2` seeds; `state`/`blind` shared).",
        "",
    ]

    metrics = {"n_head": n_h, "n_fixed_visual": n_f, "head": {}, "fixed": {}, "camera_shift": {}, "interactions": {}, "rgb_contrasts": {}}

    for cam_name, idx in [("Head (Egocentric)", idx_h), ("Fixed (Third-Person)", idx_f)]:
        key = "head" if "Head" in cam_name else "fixed"
        metrics[key] = {}
        lines.append(f"## {cam_name} — Budget = 100 Demos (95% Bootstrap CI)")
        lines.append("| Mode | Novel Start (12) | Unseen Instance (12) | Unseen Category (5) | 10 Visually-Gated (NS+IT) |")
        lines.append("| :--- | ---: | ---: | ---: | ---: |")
        for m in ALL_MODES:
            cells = []
            rec = {}
            for sp in SPLITS:
                mu, lo, hi = boot_ci(get_vals(idx, m, SCENARIOS, 100, sp))
                rec[sp] = {"mean": round(mu, 2), "lo": round(lo, 2), "hi": round(hi, 2)}
                cells.append(f"{mu:.1f}% [{lo:.1f}, {hi:.1f}]")
            vg = np.concatenate([get_vals(idx, m, VISUALLY_GATED, 100, "novel_start"), get_vals(idx, m, VISUALLY_GATED, 100, "instance_test")]).mean()
            rec["vg_ns_it"] = round(float(vg), 2)
            metrics[key][m] = rec
            lines.append(f"| {MODE_LABELS[m]} | {cells[0]} | {cells[1]} | {cells[2]} | {vg:.1f}% |")
        lines.append("")

    # Camera shift per visual mode
    lines.append("## Camera Shift per Mode (`Head − Fixed`, Paired Bootstrap 95% CI)")
    lines.append("| Mode | All Budgets NS+IT (pp) | b=100 NS (pp) | b=100 IT (pp) | b=100 CT (pp) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: |")
    for m in VIS_MODES:
        (a_mu, a_lo, a_hi), _ = cam_diff_ci(idx_h, idx_f, m, SCENARIOS, BUDGETS, ("novel_start", "instance_test"))
        (n_mu, n_lo, n_hi), _ = cam_diff_ci(idx_h, idx_f, m, SCENARIOS, (100,), ("novel_start",))
        (i_mu, i_lo, i_hi), _ = cam_diff_ci(idx_h, idx_f, m, SCENARIOS, (100,), ("instance_test",))
        (c_mu, c_lo, c_hi), _ = cam_diff_ci(idx_h, idx_f, m, SCENARIOS, (100,), ("category_test",))
        metrics["camera_shift"][m] = {
            "all_b_ns_it": [round(a_mu, 2), round(a_lo, 2), round(a_hi, 2)],
            "b100_ns": [round(n_mu, 2), round(n_lo, 2), round(n_hi, 2)],
            "b100_it": [round(i_mu, 2), round(i_lo, 2), round(i_hi, 2)],
            "b100_ct": [round(c_mu, 2), round(c_lo, 2), round(c_hi, 2)],
        }
        def fmt(mu, lo, hi):
            st = "*" if (lo > 0 or hi < 0) else ""
            return f"{mu:+.1f}{st} [{lo:+.1f}, {hi:+.1f}]"
        lines.append(f"| {MODE_LABELS[m]} | {fmt(a_mu, a_lo, a_hi)} | {fmt(n_mu, n_lo, n_hi)} | {fmt(i_mu, i_lo, i_hi)} | {fmt(c_mu, c_lo, c_hi)} |")
    lines.append("")

    # Difference-in-differences camera x encoder interactions
    lines.append("## Camera × Pretraining Interaction (`(A_head − A_fixed) − (B_head − B_fixed)`, Positive = A Relatively Stronger on Head)")
    lines.append("| Interaction Contrast | All Budgets NS+IT (pp) | All Budgets CT (pp) | b=100 NS+IT (pp) | b=100 CT (pp) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: |")
    pairs = [
        ("babyview", "web-dinov3", "ViT-B/16: BabyView vs Web-DINOv3"),
        ("saycam-dino", "web-dinov2", "ViT-B/14: SAYCam vs Web-DINOv2"),
        ("saycam-dino", "web-dinov3", "SAYCam vs Web-DINOv3"),
        ("babyview", "clip", "ViT-B/16: BabyView vs CLIP"),
        ("babyview", "rgb", "ViT-B/16: BabyView vs Raw RGB"),
        ("saycam-dino", "rgb", "SAYCam vs Raw RGB"),
    ]
    for ma, mb, lbl in pairs:
        (ab_mu, ab_lo, ab_hi), _ = interaction_ci(idx_h, idx_f, ma, mb, SCENARIOS, BUDGETS, ("novel_start", "instance_test"))
        (ac_mu, ac_lo, ac_hi), _ = interaction_ci(idx_h, idx_f, ma, mb, SCENARIOS, BUDGETS, ("category_test",))
        (b1_mu, b1_lo, b1_hi), _ = interaction_ci(idx_h, idx_f, ma, mb, SCENARIOS, (100,), ("novel_start", "instance_test"))
        (bc_mu, bc_lo, bc_hi), _ = interaction_ci(idx_h, idx_f, ma, mb, SCENARIOS, (100,), ("category_test",))
        metrics["interactions"][f"{ma}_vs_{mb}"] = {
            "all_ns_it": [round(ab_mu, 2), round(ab_lo, 2), round(ab_hi, 2)],
            "all_ct": [round(ac_mu, 2), round(ac_lo, 2), round(ac_hi, 2)],
            "b100_ns_it": [round(b1_mu, 2), round(b1_lo, 2), round(b1_hi, 2)],
            "b100_ct": [round(bc_mu, 2), round(bc_lo, 2), round(bc_hi, 2)],
        }
        def fmt(mu, lo, hi):
            st = "*" if (lo > 0 or hi < 0) else ""
            return f"{mu:+.1f}{st} [{lo:+.1f}, {hi:+.1f}]"
        lines.append(f"| {lbl} | {fmt(ab_mu, ab_lo, ab_hi)} | {fmt(ac_mu, ac_lo, ac_hi)} | {fmt(b1_mu, b1_lo, b1_hi)} | {fmt(bc_mu, bc_lo, bc_hi)} |")
    lines.append("")

    # Pretrained vs Raw RGB paired contrasts on both cameras (b=100)
    lines.append("## Pretrained Encoders vs. Raw RGB Patches (`b=100`, Paired Bootstrap 95% CI)")
    lines.append("| Mode vs Raw RGB | Camera | Novel Start Δ (pp) | Instance Test Δ (pp) | Category Test Δ (pp) |")
    lines.append("| :--- | :--- | ---: | ---: | ---: |")
    for cam_lbl, idx in [("head", idx_h), ("fixed", idx_f)]:
        for m in ("saycam-dino", "babyview", "web-dinov3", "web-dinov2", "clip", "random"):
            parts = []
            for sp in SPLITS:
                (mu, lo, hi), _ = paired_delta_ci(idx, m, "rgb", SCENARIOS, 100, sp)
                st = "*" if (lo > 0 or hi < 0) else ""
                parts.append(f"{mu:+.1f}{st} [{lo:+.1f}, {hi:+.1f}]")
            lines.append(f"| {MODE_LABELS[m]} − RGB | {cam_lbl} | {parts[0]} | {parts[1]} | {parts[2]} |")
    lines.append("")

    make_figures(idx_h, idx_f, args.out_dir / "figures")
    (args.out_dir / "camera_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (args.out_dir / "camera_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nSaved camera report & figures to {args.out_dir}")


if __name__ == "__main__":
    main()

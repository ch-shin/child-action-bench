#!/usr/bin/env python3
"""Generate Figure 1 (Option B: Benchmark & Generalization Overview) for ChildPlay CCN paper."""

import os
from pathlib import Path
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

REPO_ROOT = Path(__file__).resolve().parents[3]
_DS_CANDIDATES = [
    Path("/scratch/gpfs/BRENDEN/datasets/child-action-bench/v3_dataset/train"),
    REPO_ROOT / "pilot/unreal/results/v3_dataset/train",
    Path("/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified/pilot/unreal/results/v3_dataset/train"),
]
DS = Path(
    os.environ.get(
        "CHILDPLAY_DATASET_TRAIN",
        str(next((p for p in _DS_CANDIDATES if p.exists()), _DS_CANDIDATES[0])),
    )
)
CUES = REPO_ROOT / "pilot/unreal/Content/PlayV2/cues"
OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)


def crop_square_cue(arr: np.ndarray) -> np.ndarray:
    """Center-crop a 168x224 studio cue frame into a crisp 168x168 square."""
    h, w = arr.shape[:2]
    if w > h:
        x0 = (w - h) // 2
        return arr[:, x0:x0 + h]
    return arr


def load_episode_frame(sc: str, ep_idx: int, t_frac: float):
    fr = np.load(DS / sc / f"ep_{ep_idx:04d}" / "frames.npz")
    head = fr["head"]
    t = min(len(head) - 1, int(len(head) * t_frac))
    cue = crop_square_cue(fr["cue"])
    return head[t], cue


def main():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
        "axes.linewidth": 0.8,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })

    # Two-column full width = 7.0 in; crisp height = 3.65 in with generous breathing room
    fig = plt.figure(figsize=(7.0, 3.65), dpi=300, facecolor="white")

    # Panel section titles (generous separation around divider at x=0.578)
    fig.text(
        0.012, 0.972,
        "(a) Everyday Embodied Skills (Egocentric + Goal Cue)",
        fontsize=8.3, fontweight="bold", color="#1A1A1A", va="top", ha="left",
    )
    fig.text(
        0.598, 0.972,
        "(b) Systematic Evaluation",
        fontsize=8.3, fontweight="bold", color="#1A1A1A", va="top", ha="left",
    )

    # Subtle vertical divider between (a) and (b)
    div = fig.add_axes([0.578, 0.03, 0.002, 0.91])
    div.set_axis_off()
    div.plot([0, 0], [0, 1], color="#D8D8D8", linewidth=0.9)

    # 4 skill families across 4 distinct postures/rooms (all top-left corners open for uniform Cue inset!)
    tiles = [
        ("table/lift", 0, 0.52, "Basic Manipulation", "Standing at table · lift", "#3B6E9C"),
        ("highchair/pour", 2, 0.78, "Functional Object Use", "Highchair tray · pour", "#2E8B78"),
        ("floor/bimanual_lift", 2, 0.54, "Two-Handed Actions", "Seated on floor · two-hand lift", "#D97706"),
        ("crawl/lift", 2, 0.43, "Crawling & Walking", "Crawling · approach & lift", "#C0392B"),
    ]

    # Clean 2x2 geometry inside left half (x: 0.012 .. 0.562)
    col_xs = [0.012, 0.294]
    img_ys = [0.515, 0.055]
    img_w = 0.266
    img_h = 0.365

    for idx, (sc, ep_i, frac, family, sub, accent) in enumerate(tiles):
        r, c = divmod(idx, 2)
        x0, y0 = col_xs[c], img_ys[r]
        head_img, cue_img = load_episode_frame(sc, ep_i, frac)

        ax = fig.add_axes([x0, y0, img_w, img_h])
        ax.imshow(head_img, interpolation="bicubic")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#CCCCCC")
            sp.set_linewidth(0.75)

        # Bold skill family title cleanly above tile; subtitle cleanly below tile (zero collision!)
        fig.text(
            x0 + 0.002, y0 + img_h + 0.010,
            family, fontsize=7.5, fontweight="bold", color=accent, va="bottom", ha="left",
        )
        fig.text(
            x0 + img_w / 2.0, y0 - 0.012,
            sub, fontsize=6.5, color="#4A4A4A", va="top", ha="center",
        )

        # Uniform Goal Cue inset in top-left corner (keeps targets, foils, and hands 100% uncovered)
        iax = ax.inset_axes([0.025, 0.615, 0.275, 0.360])
        iax.imshow(cue_img, interpolation="bicubic")
        iax.set_xticks([])
        iax.set_yticks([])
        for sp in iax.spines.values():
            sp.set_edgecolor("white")
            sp.set_linewidth(1.25)
        iax.text(
            0.07, 0.08, "Cue", transform=iax.transAxes,
            fontsize=5.4, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.14", facecolor="#1A1A1A", edgecolor="none", alpha=0.80),
            va="bottom", ha="left",
        )

    # Panel (b): 3 generalization split cards stacked cleanly (4 thumbnails per card)
    splits = [
        (
            "1. Unseen Layout",
            "Familiar training objects in unseen poses & layouts",
            ["cup_0_familiar.png", "block_0_familiar.png", "vehicle_0_familiar.png", "doll_0_familiar.png"],
            ["cup", "block", "vehicle", "doll"],
            "#3B6E9C", "#F4F7FA", "#D3E0EC",
        ),
        (
            "2. Unseen Instance",
            "Held-out visual variants of familiar categories",
            ["cup_5_familiar.png", "block_5_familiar.png", "vehicle_5_familiar.png", "doll_5_familiar.png"],
            ["cup (new)", "block (new)", "vehicle (new)", "doll (new)"],
            "#D97706", "#FDF8F0", "#F0DEC0",
        ),
        (
            "3. Unseen Category",
            "Held-out object categories withheld from training",
            ["shoe_0_familiar.png", "remote_0_familiar.png", "case_1_familiar.png", "bin_2_familiar.png"],
            ["shoe", "remote", "case", "bin"],
            "#C0392B", "#FDF3F2", "#ECC9C5",
        ),
    ]

    card_x = 0.598
    card_w = 0.390
    card_h = 0.280
    card_ys = [0.635, 0.332, 0.028]

    bg_ax = fig.add_axes([0, 0, 1, 1], zorder=-1)
    bg_ax.set_axis_off()
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)

    for (title, desc, files, labels, accent, fill_col, edge_col), cy in zip(splits, card_ys):
        card = FancyBboxPatch(
            (card_x, cy), card_w, card_h,
            boxstyle="round,pad=0.004,rounding_size=0.012",
            facecolor=fill_col, edgecolor=edge_col, linewidth=0.85,
            transform=bg_ax.transAxes,
        )
        bg_ax.add_patch(card)

        bar = Rectangle(
            (card_x + 0.001, cy + 0.012), 0.006, card_h - 0.024,
            facecolor=accent, edgecolor="none", transform=bg_ax.transAxes,
        )
        bg_ax.add_patch(bar)

        # Clean single-line card header (descriptions live in the caption)
        fig.text(
            card_x + 0.017, cy + card_h - 0.018,
            title, fontsize=7.6, fontweight="bold", color=accent, va="top", ha="left",
        )

        # 4 object thumbnails cleanly centered inside lower part of card
        n_obj = len(files)
        pad_l = 0.018
        pad_r = 0.010
        gap = 0.011
        avail_w = card_w - pad_l - pad_r - gap * (n_obj - 1)
        ow = avail_w / n_obj
        oh = 0.168
        oy = cy + 0.044

        for j, (fn, lbl) in enumerate(zip(files, labels)):
            ox = card_x + pad_l + j * (ow + gap)
            im = np.array(Image.open(CUES / fn).convert("RGB"))
            oax = fig.add_axes([ox, oy, ow, oh])
            oax.imshow(im, interpolation="bicubic")
            oax.set_xticks([])
            oax.set_yticks([])
            for sp in oax.spines.values():
                sp.set_edgecolor("#D8D8D8")
                sp.set_linewidth(0.6)
            fig.text(
                ox + ow / 2.0, oy - 0.009,
                lbl, fontsize=6.1, color="#333333", va="top", ha="center",
            )

    out_png = OUT / "fig1_teaser.png"
    out_pdf = OUT / "fig1_teaser.pdf"
    fig.savefig(out_png, dpi=300, facecolor="white")
    fig.savefig(out_pdf, facecolor="white")
    plt.close(fig)
    print(f"Saved {out_png} and {out_pdf}")


if __name__ == "__main__":
    main()

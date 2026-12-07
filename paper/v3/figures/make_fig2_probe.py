#!/usr/bin/env python3
"""Generate Figure 2: Ultra-clean single-column Attentive Probe diagram (LLaVA-style snowflake/flame icons)."""

import math
import os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Circle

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
OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)


def crop_square(arr: np.ndarray) -> np.ndarray:
    h, w = arr.shape[:2]
    if w > h:
        x0 = (w - h) // 2
        return arr[:, x0:x0 + h]
    return arr


def draw_box(ax, x, y, w, h, fc, ec, lw=1.0, r=0.022, zorder=2):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.0,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def draw_arrow(ax, x1, y1, x2, y2, color="#4A5568", lw=1.1, ls="-", zorder=5):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=4.0,head_width=2.5",
        color=color, linewidth=lw, linestyle=ls,
        mutation_scale=1.0, zorder=zorder,
    )
    ax.add_patch(arr)


def draw_snowflake(ax, cx, cy, r_x, aspect, color="#2B6CB0", zorder=6):
    """Draw a crisp vector 6-arm snowflake icon (PDF-safe, no emoji font dependency)."""
    r_y = r_x * aspect
    for k in range(6):
        ang = math.radians(k * 60 + 30)
        dx, dy = math.cos(ang) * r_x, math.sin(ang) * r_y
        ax.plot([cx, cx + dx], [cy, cy + dy], color=color, lw=1.15, solid_capstyle="round", zorder=zorder)
        # Small chevrons at 62% along each arm
        bx, by = cx + 0.62 * dx, cy + 0.62 * dy
        for sign in (-1, 1):
            ang2 = ang + sign * math.radians(45)
            vx, vy = math.cos(ang2) * r_x * 0.36, math.sin(ang2) * r_y * 0.36
            ax.plot([bx, bx + vx], [by, by + vy], color=color, lw=0.95, solid_capstyle="round", zorder=zorder)


def draw_flame(ax, cx, cy, r_x, aspect, outer="#D9480F", inner="#FBBF24", zorder=6):
    """Draw a crisp vector flame icon (PDF-safe, LLaVA-style trainable marker)."""
    r_y = r_x * aspect
    # Outer flame silhouette (normalized in [-1, 1] x [-1, 1.15])
    pts_outer = np.array([
        [0.00,  1.15],
        [0.32,  0.62],
        [0.62,  0.30],
        [0.78, -0.15],
        [0.68, -0.62],
        [0.36, -0.95],
        [0.00, -1.02],
        [-0.38, -0.95],
        [-0.72, -0.58],
        [-0.80, -0.10],
        [-0.56,  0.38],
        [-0.36,  0.18],
        [-0.22,  0.65],
    ])
    pts_outer[:, 0] = cx + pts_outer[:, 0] * r_x
    pts_outer[:, 1] = cy + pts_outer[:, 1] * r_y
    ax.add_patch(Polygon(pts_outer, closed=True, facecolor=outer, edgecolor="none", zorder=zorder))

    # Inner bright flame core
    pts_inner = np.array([
        [0.00,  0.42],
        [0.30, -0.08],
        [0.36, -0.50],
        [0.18, -0.82],
        [0.00, -0.86],
        [-0.20, -0.80],
        [-0.36, -0.45],
        [-0.24, -0.02],
    ])
    pts_inner[:, 0] = cx + pts_inner[:, 0] * r_x
    pts_inner[:, 1] = cy + pts_inner[:, 1] * r_y
    ax.add_patch(Polygon(pts_inner, closed=True, facecolor=inner, edgecolor="none", zorder=zorder + 1))


def main():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })

    fr = np.load(DS / "highchair/pour/ep_0002/frames.npz")
    head_img = fr["head"][24]
    cue_img = crop_square(fr["cue"])

    # Ultra-clean single-column geometry: 3.35 in wide x 2.15 in tall
    fig_w, fig_h = 3.35, 2.15
    aspect = fig_w / fig_h  # convert x-radius to equal visual y-radius
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=300, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_axis_off()

    # Palette (locked with Figure 1)
    FROZEN_BG, FROZEN_EC, FROZEN_TX = "#EFF6FF", "#3B6E9C", "#1E293B"
    TRAIN_BG, TRAIN_EC, TRAIN_TX = "#FEF2F2", "#C0392B", "#991B1B"
    ACCENT_BLUE = "#3B6E9C"
    OUT_BG, OUT_EC = "#ECFDF5", "#2E8B78"

    # =========================================================================
    # TIER 1: Concrete Inputs (y: 0.72 .. 0.93)
    # =========================================================================
    ex, ey, ew, eh = 0.030, 0.725, 0.285, 0.210
    eax = fig.add_axes([ex, ey, ew, eh], zorder=3)
    eax.imshow(head_img, interpolation="bicubic")
    eax.set_xticks([]); eax.set_yticks([])
    for sp in eax.spines.values():
        sp.set_edgecolor("#94A3B8"); sp.set_linewidth(0.85)
    ax.text(ex + ew / 2, ey + eh + 0.016, "Egocentric View", fontsize=7.0, fontweight="bold",
            color="#1E293B", ha="center", va="bottom")

    cx, cy, cw, ch = 0.375, 0.725, 0.185, 0.210
    cax = fig.add_axes([cx, cy, cw, ch], zorder=3)
    cax.imshow(cue_img, interpolation="bicubic")
    cax.set_xticks([]); cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_edgecolor("#94A3B8"); sp.set_linewidth(0.85)
    ax.text(cx + cw / 2, cy + ch + 0.016, "Goal Cue", fontsize=7.0, fontweight="bold",
            color="#1E293B", ha="center", va="bottom")

    px, py, pw, ph = 0.655, 0.750, 0.315, 0.160
    draw_box(ax, px, py, pw, ph, fc="#F8FAFC", ec="#94A3B8", lw=0.85, r=0.020)
    ax.text(px + pw / 2, py + ph * 0.64, "Body State", fontsize=7.1, fontweight="bold",
            color="#1E293B", ha="center", va="center")
    ax.text(px + pw / 2, py + ph * 0.27, "hand pose, gripper", fontsize=6.0,
            color="#64748B", ha="center", va="center")

    # =========================================================================
    # TIER 2: Frozen Vision Encoder (compact single-line box with snowflake icon!)
    # =========================================================================
    fx, fy, fw, fh = 0.030, 0.495, 0.555, 0.135
    draw_box(ax, fx, fy, fw, fh, fc=FROZEN_BG, ec=FROZEN_EC, lw=1.05, r=0.022)
    draw_snowflake(ax, fx + 0.055, fy + fh / 2, r_x=0.024, aspect=aspect, color="#2B6CB0")
    ax.text(fx + fw * 0.54, fy + fh / 2, "Vision Encoder", fontsize=7.6, fontweight="bold",
            color=FROZEN_TX, ha="center", va="center")

    # Arrows: Egocentric & Cue -> Vision Encoder
    x_ego = ex + ew / 2      # 0.1725
    x_cue = cx + cw / 2      # 0.4675
    draw_arrow(ax, x_ego, ey - 0.005, x_ego, fy + fh + 0.006, color="#475569")
    draw_arrow(ax, x_cue, cy - 0.005, x_cue, fy + fh + 0.006, color="#475569")

    # =========================================================================
    # TIER 3: Trainable Attentive Probe (flame icon) -> Action Chunk Output
    # =========================================================================
    tx, ty, tw, th = 0.030, 0.068, 0.675, 0.295
    draw_box(ax, tx, ty, tw, th, fc=TRAIN_BG, ec=TRAIN_EC, lw=1.05, r=0.022, zorder=1)

    # Crisp vector flame icon + clean label cleanly below inner boxes
    draw_flame(ax, tx + 0.036, ty + 0.038, r_x=0.015, aspect=aspect, outer="#D9480F", inner="#FBBF24")
    ax.text(tx + 0.064, ty + 0.036, "Attentive Probe", fontsize=6.4, fontweight="bold",
            color=TRAIN_TX, ha="left", va="center", zorder=4)

    # Inner modules: Cross-Attention -> MLP
    ax1_x, ax1_y, ax1_w, ax1_h = 0.050, 0.152, 0.380, 0.185
    draw_box(ax, ax1_x, ax1_y, ax1_w, ax1_h, fc="white", ec="#E2A3A0", lw=0.9, r=0.018, zorder=3)
    ax.text(ax1_x + ax1_w / 2, ax1_y + ax1_h * 0.66, "1-Layer Cross-Attn", fontsize=6.8,
            fontweight="bold", color="#1E293B", ha="center", va="center", zorder=4)
    ax.text(ax1_x + ax1_w / 2, ax1_y + ax1_h * 0.28, "Q: cue, body · K,V: scene", fontsize=5.5,
            color="#64748B", ha="center", va="center", zorder=4)

    mx, my, mw, mh = 0.485, 0.152, 0.200, 0.185
    draw_box(ax, mx, my, mw, mh, fc="white", ec="#E2A3A0", lw=0.9, r=0.018, zorder=3)
    ax.text(mx + mw / 2, my + mh / 2, "2-Layer MLP", fontsize=6.8,
            fontweight="bold", color="#1E293B", ha="center", va="center", zorder=4)

    # Action Chunk output box on the right
    ox, oy, ow, oh = 0.750, 0.152, 0.220, 0.185
    draw_box(ax, ox, oy, ow, oh, fc=OUT_BG, ec=OUT_EC, lw=1.0, r=0.018, zorder=3)
    ax.text(ox + ow / 2, oy + oh * 0.66, "Action Chunk", fontsize=6.8,
            fontweight="bold", color="#065F46", ha="center", va="center", zorder=4)
    ax.text(ox + ow / 2, oy + oh * 0.28, "4-step command", fontsize=5.5,
            color="#047857", ha="center", va="center", zorder=4)

    # =========================================================================
    # CLEAN ZERO-CROSSING ROUTING
    # =========================================================================
    # 1. Blue lane: Spatial features straight down into left of Cross-Attn
    draw_arrow(ax, x_ego, fy - 0.004, x_ego, ax1_y + ax1_h + 0.006, color=ACCENT_BLUE, lw=1.15)
    ax.text(x_ego - 0.014, 0.422, "Spatial\nfeatures\n(K, V)", fontsize=5.7,
            color=ACCENT_BLUE, fontweight="bold", ha="right", va="center", linespacing=1.12)

    # 2. Red lane: Cue feature -> clean elbow into Cross-Attn
    x_cue_in = 0.320
    ax.plot([x_cue, x_cue], [fy - 0.004, 0.432], color=TRAIN_EC, lw=1.15, zorder=4)
    ax.plot([x_cue, x_cue_in], [0.432, 0.432], color=TRAIN_EC, lw=1.15, zorder=4)
    draw_arrow(ax, x_cue_in, 0.432, x_cue_in, ax1_y + ax1_h + 0.006, color=TRAIN_EC, lw=1.15)
    ax.text(x_cue - 0.015, 0.460, "Cue (Q)", fontsize=5.8,
            color=TRAIN_TX, fontweight="bold", ha="right", va="center")

    # 3. Slate lane: Body state goes down right lane -> cleanly enters right of Cross-Attn
    x_prop = px + pw / 2     # 0.8125
    x_prop_in = 0.398
    y_bus = 0.392
    ax.plot([x_prop, x_prop], [py - 0.004, y_bus], color="#64748B", lw=1.05, zorder=4)
    ax.plot([x_prop, x_prop_in], [y_bus, y_bus], color="#64748B", lw=1.05, zorder=4)
    draw_arrow(ax, x_prop_in, y_bus, x_prop_in, ax1_y + ax1_h + 0.006, color="#64748B", lw=1.05)
    ax.text(x_prop - 0.018, 0.560, "Body state\n(Q)", fontsize=5.8, color="#475569",
            fontweight="bold", ha="right", va="center", linespacing=1.15)

    # 4. Horizontal flow inside Tier 3
    draw_arrow(ax, ax1_x + ax1_w + 0.005, ax1_y + ax1_h / 2, mx - 0.005, my + mh / 2, color=TRAIN_EC, lw=1.15)
    draw_arrow(ax, mx + mw + 0.005, my + mh / 2, ox - 0.005, oy + oh / 2, color=OUT_EC, lw=1.15)

    # Compact stacked icon key neatly tucked below Action Chunk (Frozen above Trainable)
    kx = 0.768
    draw_snowflake(ax, kx, 0.098, r_x=0.013, aspect=aspect, color="#2B6CB0")
    ax.text(kx + 0.026, 0.098, "Frozen", fontsize=6.1, color="#475569", ha="left", va="center")
    draw_flame(ax, kx, 0.042, r_x=0.012, aspect=aspect, outer="#D9480F", inner="#FBBF24")
    ax.text(kx + 0.026, 0.042, "Trainable", fontsize=6.1, color="#475569", ha="left", va="center")

    out_png = OUT / "fig2_probe.png"
    out_pdf = OUT / "fig2_probe.pdf"
    fig.savefig(out_png, dpi=300, facecolor="white")
    fig.savefig(out_pdf, facecolor="white")
    plt.close(fig)
    print(f"Saved {out_png} and {out_pdf}")


if __name__ == "__main__":
    main()

"""Plot horizontal block motion when at least 80% of its starting red area is visible."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    tracks = json.loads((folder / "tracks.json").read_text())
    fig, axs = plt.subplots(1, 2, sharey=True, figsize=(9, 3.5), constrained_layout=True)
    for ax, name, label in zip(axs, ("touch", "miss"), ("Physical touch", "Near-miss")):
        truth = json.loads((folder / f"{name}_truth.json").read_text())
        t = np.array([f["time_s"] for f in truth["frames"]])
        x = np.array([f["block_xy_px"][0] for f in truth["frames"]])
        ax.plot(t, x[0]-x, color="#222222", linewidth=2, label="MuJoCo projection")
        if truth["contacts"]:
            ax.axvspan(truth["contacts"][0][0], truth["contacts"][-1][0],
                       color="black", alpha=.06)
            ax.text(2.68, 49, "contact", ha="center", va="top", fontsize=8, color="#666666")
        for kind, color, legend in [("depth","#c2582c","Wan with depth"),
                                    ("edges","#007b82","Wan with outlines")]:
            data = tracks[f"{name}_{kind}"]
            start = np.median([p[0] for p in data[:5] if p])
            area = np.median([p[2] for p in data[:5] if p])
            delta = [start-p[0] if p and .80*area <= p[2] <= 1.35*area else np.nan for p in data]
            ax.plot(t, delta, color=color, linestyle="--", linewidth=1.3, label=legend)
        ax.set(title=label, xlabel="Time (s)", xlim=(0, 5.2), ylim=(-10, 52))
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
    axs[0].set_ylabel("Block displacement to the left (px)")
    axs[1].legend(loc="upper left", frameon=False)
    fig.savefig(folder / "block_motion.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()

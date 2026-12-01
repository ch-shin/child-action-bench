"""Verify the executed training budgets, seed pairing, readout size and nested demonstration IDs."""

import argparse
import json
from collections import defaultdict
from itertools import product
from pathlib import Path
import sys

import torch
import transformers

from policy import Head


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("data", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    torch.set_num_threads(1)
    counts = defaultdict(int)
    dimensions = {}
    for mode in ("babyview", "web-dinov2", "random", "rgb", "state", "blind"):
        controls = mode in ("state", "blind")
        expected = Head(mode).eval()
        dimensions[mode] = sum(v.numel() for v in expected.parameters())
        slots = product(
            ("reach", "push"),
            ("plain",) if controls else ("plain", "toy"),
            ("none",) if controls else ("head", "fixed"),
            (10, 50),
            (0, 1, 2),
        )
        for task, finish, view, budget, seed in slots:
            file = (
                args.data
                / "models"
                / mode
                / task
                / finish
                / view
                / f"demo{budget}_seed{seed}.pt"
            )
            info = torch.load(file, map_location="cpu", weights_only=True)
            if (
                list(info["demo_ids"]) != list(range(budget))
                or info["updates"] != 400
                or not isinstance(info["loss"], float)
            ):
                raise ValueError(f"Invalid demonstration metadata for {file}")
            if tuple(
                info[k]
                for k in ("mode", "task", "finish", "view", "budget", "train_seed")
            ) != (mode, task, finish, view, budget, seed):
                raise ValueError(f"Incorrect checkpoint identity for {file}")
            expected.load_state_dict(info["weights"], strict=True)
            if not all(v.isfinite().all() for v in expected.parameters()):
                raise ValueError(f"Invalid parameter in {file}")
            counts[mode] += 1
    report = {
        "verified_fits": dict(counts),
        "trainable_readout_parameters": dimensions,
        "demo_ids": "Exactly range(10) or range(50), paired across conditions.",
        "updates": 400,
        "python": sys.version.split()[0],
        "torch": str(torch.__version__),
        "transformers": transformers.__version__,
    }
    args.output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

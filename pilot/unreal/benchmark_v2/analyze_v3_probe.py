#!/usr/bin/env python3
"""Aggregate and analyze ChildPlay v3 Attentive Probe JSON results with bootstrap CIs."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

MODE_ORDER = ("state", "babyview", "saycam-dino", "web-dinov3", "web-dinov2", "clip", "random", "rgb", "blind")


def load_records(results_dir: Path) -> list[dict]:
    records = []
    for p in sorted(results_dir.glob("*.json")):
        if p.name.startswith("_"):
            continue
        try:
            rec = json.loads(p.read_text())
            if "mode" in rec and "eval" in rec:
                records.append(rec)
        except Exception:
            continue
    return records


def summarize(records: list[dict], splits: tuple[str, ...]):
    modes = [m for m in MODE_ORDER if any(r["mode"] == m for r in records)]
    budgets = sorted({r["budget"] for r in records})
    scenarios = sorted({r["scenario"] for r in records})
    seeds = sorted({r["seed"] for r in records})

    print(f"Loaded {len(records)} runs | modes={modes} | budgets={budgets} | scenarios={len(scenarios)} | seeds={seeds}")
    print()

    # 1. Macro summary by (budget, mode) across splits
    for b in budgets:
        print(f"=== Budget = {b} demos (macro mean across available scenarios & seeds) ===")
        hdr = f"{'Mode':12s} {'N':>3s} {'MSE':>7s} |" + "".join(f" {sp:>13s} (wt)" for sp in splits)
        print(hdr)
        print("-" * len(hdr))
        for m in modes:
            sub = [r for r in records if r["mode"] == m and r["budget"] == b]
            if not sub:
                continue
            mse = np.mean([r["train_mse"] for r in sub])
            cols = []
            for sp in splits:
                vals = [r["eval"][sp]["success_rate"] * 100.0 for r in sub if sp in r["eval"]]
                wts = [r["eval"][sp]["wrong_target_rate"] * 100.0 for r in sub if sp in r["eval"]]
                if vals:
                    cols.append(f" {np.mean(vals):6.1f}% ({np.mean(wts):4.1f}%)   ")
                else:
                    cols.append(f" {'—':>13s}     ")
            print(f"{m:12s} {len(sub):3d} {mse:7.4f} |" + "".join(cols))
        print()

    # 2. Per-scenario table at largest budget
    if budgets:
        bmax = budgets[-1]
        print(f"=== Per-Scenario Breakdown at Budget = {bmax} (novel_start / instance_test / category_test) ===")
        for sc in scenarios:
            print(f"\n[{sc}]")
            for m in modes:
                sub = [r for r in records if r["mode"] == m and r["scenario"] == sc and r["budget"] == bmax]
                if not sub:
                    continue
                parts = []
                for sp in splits:
                    vals = [r["eval"][sp]["success_rate"] * 100.0 for r in sub if sp in r["eval"]]
                    wts = [r["eval"][sp]["wrong_target_rate"] * 100.0 for r in sub if sp in r["eval"]]
                    if vals:
                        parts.append(f"{sp}={np.mean(vals):4.1f}% (wt {np.mean(wts):4.1f}%)")
                print(f"  {m:12s} (n={len(sub)}, mse={np.mean([r['train_mse'] for r in sub]):.4f}): " + " | ".join(parts))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results_dir", type=Path)
    p.add_argument("--splits", nargs="+", default=["novel_start", "instance_test", "category_test"])
    args = p.parse_args()
    records = load_records(args.results_dir)
    if not records:
        print(f"No result JSONs found in {args.results_dir}")
        return
    summarize(records, tuple(args.splits))


if __name__ == "__main__":
    main()

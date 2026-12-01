"""Pair learned-policy outcomes across checkpoints, retaining policy and reset sampling units."""

import argparse, json
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import norm


def wilson(k, n):
    z = norm.ppf(0.975)
    rate = k / n
    den = 1 + z * z / n
    half = z * np.sqrt(rate * (1 - rate) / n + z * z / (4 * n * n)) / den
    center = (rate + z * z / (2 * n)) / den
    return [float(max(0, center - half)), float(min(1, center + half))]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("records", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--reference", default="web-dinov3")
    p.add_argument("--other", default="babyview")
    p.add_argument("--bootstrap", type=int, default=2000)
    a = p.parse_args()
    groups = defaultdict(dict)
    keys = ("scenario", "room", "finish", "view", "budget", "split", "initial_frame")
    for f in sorted(a.records.rglob("*.jsonl")):
        for line in f.open():
            r = json.loads(line)
            cell = tuple(r[k] for k in keys)
            key = (r["policy_seed"], r["reset"], r["mode"])
            if key in groups[cell]:
                raise ValueError(f"Duplicate {cell} {key}")
            groups[cell][key] = r["success"]
    if not groups:
        raise ValueError("No rollout records")
    results = []
    effect_draws = {}
    for cell, data in sorted(groups.items()):
        policies = sorted({k[0] for k in data})
        resets = sorted({k[1] for k in data})
        matrices = {}
        for mode in (a.reference, a.other):
            try:
                matrices[mode] = np.array(
                    [[data[(s, r, mode)] for r in resets] for s in policies]
                )
            except KeyError as e:
                raise ValueError(f"Incomplete paired cell {cell}: {e}") from e
        delta = matrices[a.other] - matrices[a.reference]
        # The same deterministic draw indices across cells preserve common reset/policy pairing.
        draw_rng = np.random.default_rng(942)
        i = draw_rng.integers(len(policies), size=(a.bootstrap, len(policies), 1))
        j = draw_rng.integers(len(resets), size=(a.bootstrap, 1, len(resets)))
        draws = delta[i, j].mean(axis=(1, 2))
        effect_draws[cell] = (policies, resets, draws, delta.mean())
        results.append(
            dict(
                zip(keys, cell),
                reference=a.reference,
                other=a.other,
                policies=policies,
                reset_count=len(resets),
                means={m: float(x.mean()) for m, x in matrices.items()},
                per_policy={
                    m: [
                        dict(
                            seed=s,
                            success=int(row.sum()),
                            n=len(row),
                            wilson_interval=wilson(int(row.sum()), len(row)),
                        )
                        for s, row in zip(policies, x)
                    ]
                    for m, x in matrices.items()
                },
                delta=float(delta.mean()),
                paired_interval=np.quantile(draws, [0.025, 0.975]).tolist(),
            )
        )
    interactions = []
    for axis, low, high in (
        (3, "fixed", "head"),
        (2, "neutral", "familiar"),
        (1, "plain", "playroom"),
    ):
        for cell, (pids, rids, draws, delta) in effect_draws.items():
            if cell[axis] != high:
                continue
            other = list(cell)
            other[axis] = low
            other = tuple(other)
            if other not in effect_draws:
                continue
            op, orr, base, val = effect_draws[other]
            if op != pids or orr != rids:
                raise ValueError("Interaction needs identical policy and reset IDs")
            interactions.append(
                dict(
                    at=dict(zip(keys, cell)),
                    factor=keys[axis],
                    high=high,
                    low=low,
                    delta_delta=float(delta - val),
                    paired_interval=np.quantile(draws - base, [0.025, 0.975]).tolist(),
                )
            )
    curves = []
    curve_groups = defaultdict(list)
    for cell, (pids, rids, draws, delta) in effect_draws.items():
        curve_groups[cell[:4] + cell[5:]].append((cell[4], pids, rids, draws, delta))
    for key, entries in curve_groups.items():
        entries.sort(key=lambda x: x[0])
        if [e[0] for e in entries] != [5, 10, 25, 50, 100]:
            continue
        if any((e[1], e[2]) != (entries[0][1], entries[0][2]) for e in entries):
            raise ValueError("Budget curves need common seeds")
        x = np.log([e[0] for e in entries])
        weights = np.diff(x) / (2 * (x[-1] - x[0]))
        draws = sum(
            w * (lo[3] + hi[3]) for w, lo, hi in zip(weights, entries, entries[1:])
        )
        auc = sum(
            w * (lo[4] + hi[4]) for w, lo, hi in zip(weights, entries, entries[1:])
        )
        curves.append(
            dict(
                cell=dict(zip(keys[:4] + keys[5:], key)),
                normalized_log_budget_auc_difference=float(auc),
                paired_interval=np.quantile(draws, [0.025, 0.975]).tolist(),
            )
        )
    a.output.write_text(
        json.dumps(
            dict(cells=results, interactions=interactions, budget_curves=curves),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()

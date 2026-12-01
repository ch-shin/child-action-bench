"""Paired analysis of the full fixed-seed matrix. An incomplete cell is an error."""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np

from audit_release import check, digest

MODES = ("babyview", "web-dinov2", "random")
TASKS = ("reach", "push")
BUDGETS = (10, 50)
FINISHES = ("plain", "toy")
VIEWS = ("head", "fixed")
SEEDS = (0, 1, 2)


def score_array(root, name, task, finish, view, budget, manifest, protocol_sha):
    outcomes = []
    missed_without_contact = 0
    for seed in SEEDS:
        pre = f"demo{budget}_seed{seed}"
        stem = Path(name) / task / finish / view
        src = root / stem / (pre + "_start100000_n100.json")
        data = json.loads(src.read_text())
        expected = (name, task, finish, view, budget, seed, "cube")
        actual = tuple(
            data[k]
            for k in ("mode", "task", "finish", "view", "budget", "train_seed", "asset")
        )
        check(actual == expected, f"Mislabeled checkpoint {src}")
        check(
            data["model_sha256"]
            == manifest[str(Path("models") / stem / (pre + ".pt"))],
            "Checkpoint fingerprint mismatch",
        )
        check(data["protocol_sha256"] == protocol_sha, "Protocol fingerprint mismatch")
        episodes = data["episodes"]
        check(
            [r["seed"] for r in episodes] == list(range(100000, 100100)),
            "Unpaired held-out starts",
        )
        series = np.asarray([r["success"] for r in episodes])
        check(
            np.isin(series, [0, 1]).all() and series.sum() == data["successes"],
            f"Invalid labels in {src}",
        )
        outcomes.append(series)
        missed_without_contact += sum(
            not r["success"] and r["index_hits"] == 0 for r in episodes
        )
    return np.asarray(outcomes, dtype=float), missed_without_contact


def secondary(root, labels, start, count, manifest, protocol):
    groups = {}
    for src in sorted(root.rglob("*.json")):
        x = json.loads(src.read_text())
        stem = (
            Path(x["mode"])
            / x["task"]
            / x["finish"]
            / x["view"]
            / f"demo{x['budget']}_seed{x['train_seed']}.pt"
        )
        check(
            x["model_sha256"] == manifest[str(Path("models") / stem)]
            and x["protocol_sha256"] == protocol,
            f"Secondary fingerprint mismatch in {src}",
        )
        check(
            x["finish"] == "plain" and x["view"] == "head" and x["budget"] == 50,
            "Wrong exploratory checkpoint",
        )
        series = [r["success"] for r in x["episodes"]]
        check(
            [r["seed"] for r in x["episodes"]] == list(range(start, start + count))
            and sum(series) == x["successes"],
            "Invalid secondary reset IDs or success count",
        )
        key = "|".join(str(x[k]) for k in labels)
        group = groups.setdefault(key, {})
        check(
            x["train_seed"] not in group,
            "Duplicate training seed in a secondary condition",
        )
        group[x["train_seed"]] = series
    arrays = {}
    for key, group in groups.items():
        check(sorted(group) == list(SEEDS), f"Missing seed for {key}")
        arrays[key] = np.array([group[seed] for seed in SEEDS], dtype=float)
    return arrays


def describe(arrays):
    return {
        k: dict(
            starts=v.shape[1],
            per_seed_successes=v.sum(axis=1).astype(int).tolist(),
            percentage=round(100 * v.mean(), 3),
        )
        for k, v in arrays.items()
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    args = p.parse_args()
    manifest = json.loads((args.results / "manifest.json").read_text())[
        "trained_policy_heads"
    ]
    protocol = digest(Path(__file__).with_name("protocol.json"))
    grid = np.empty((3, 2, 2, 2, 2, 3, 100))
    cells = []
    for i, j, k, f, v in product(range(3), range(2), range(2), range(2), range(2)):
        mode, task, budget, finish, view = (
            MODES[i],
            TASKS[j],
            BUDGETS[k],
            FINISHES[f],
            VIEWS[v],
        )
        a, no_contact = score_array(
            args.results / "primary",
            mode,
            task,
            finish,
            view,
            budget,
            manifest,
            protocol,
        )
        grid[i, j, k, f, v] = a
        cells.append(
            dict(
                mode=mode,
                task=task,
                budget=budget,
                finish=finish,
                view=view,
                failures_without_index_contact=no_contact,
                failures_with_index_contact=int(a.size - a.sum() - no_contact),
                per_seed_successes=a.sum(axis=1).astype(int).tolist(),
                percent=round(100 * a.mean(), 3),
            )
        )
    rng = np.random.default_rng(317381)
    n_boot = 5000
    training_draws = rng.integers(3, size=(n_boot, 3, 1))
    scene_draws = rng.integers(100, size=(n_boot, 1, 100))

    def estimate(a):
        check(
            a.shape == (3, 100),
            "Expected three training seeds and 100 ordered scene starts",
        )
        samples = a[training_draws, scene_draws].mean(axis=(1, 2)) * 100
        return dict(
            estimate=round(100 * a.mean(), 3),
            ci95=np.round(np.quantile(samples, [0.025, 0.975]), 3).tolist(),
            per_seed=np.round(a.mean(axis=1) * 100, 3).tolist(),
        )

    rates = []
    for i, mode in enumerate(MODES):
        for k, budget in enumerate(BUDGETS):
            for j, task in enumerate(TASKS):
                rates.append(
                    dict(
                        mode=mode,
                        budget=budget,
                        task=task,
                        **estimate(grid[i, j, k].mean(axis=(0, 1))),
                    )
                )
            rates.append(
                dict(
                    mode=mode,
                    budget=budget,
                    task="balanced",
                    **estimate(grid[i, :, k].mean(axis=(0, 1, 2))),
                )
            )
    effects = []
    for alt in (1, 2):
        gap = grid[0] - grid[alt]
        for j, task in enumerate(TASKS):
            for k, budget in enumerate(BUDGETS):
                cell = gap[j, k]
                for name, a in (
                    ("overall_gap", cell.mean(axis=(0, 1))),
                    ("head_minus_fixed_gap", (cell[:, 0] - cell[:, 1]).mean(axis=0)),
                    ("toy_minus_plain_gap", (cell[1] - cell[0]).mean(axis=0)),
                ):
                    effects.append(
                        dict(
                            comparator=MODES[alt],
                            task=task,
                            budget=budget,
                            contrast=name,
                            **estimate(a),
                        )
                    )
        for k, budget in enumerate(BUDGETS):
            effects.append(
                dict(
                    comparator=MODES[alt],
                    task="balanced",
                    budget=budget,
                    contrast="overall_gap",
                    **estimate(gap[:, k].mean(axis=(0, 1, 2))),
                )
            )
        effects.append(
            dict(
                comparator=MODES[alt],
                task="balanced",
                budget="50-10",
                contrast="change_in_gap",
                **estimate((gap[:, 1] - gap[:, 0]).mean(axis=(0, 1, 2))),
            )
        )
    controls = []
    for name, task, budget in product(("blind", "state"), TASKS, BUDGETS):
        a, _ = score_array(
            args.results / "controls_verified",
            name,
            task,
            "plain",
            "none",
            budget,
            manifest,
            protocol,
        )
        controls.append(dict(mode=name, task=task, budget=budget, **estimate(a)))
    for task, budget in product(TASKS, BUDGETS):
        a, _ = score_array(
            args.results / "pixel_control",
            "rgb",
            task,
            "plain",
            "head",
            budget,
            manifest,
            protocol,
        )
        controls.append(dict(mode="rgb", task=task, budget=budget, **estimate(a)))
    shift_arrays = secondary(
        args.results / "shift" / "babyview",
        ("shift", "observations"),
        120000,
        50,
        manifest,
        protocol,
    )
    transfer_arrays = secondary(
        args.results / "transfer",
        ("mode", "task", "asset"),
        110000,
        100,
        manifest,
        protocol,
    )
    expected = {
        (m, t, a)
        for m in MODES
        for t, a in (
            ("reach", "baby_car"),
            ("reach", "bunny_racer"),
            ("reach", "crayon_box"),
            ("push", "baby_car"),
        )
    }
    check(
        set(transfer_arrays) == {"|".join(v) for v in expected}
        and set(shift_arrays)
        == {f"{s}|{o}" for s in (-1, 1, 0) for o in ("live", "initial")},
        "Incomplete secondary conditions",
    )
    shifts = describe(shift_arrays)
    transfer = describe(transfer_arrays)
    transfer_gaps = []
    for alt, t, a in sorted(expected):
        if alt != "babyview":
            delta = (
                transfer_arrays[f"babyview|{t}|{a}"] - transfer_arrays[f"{alt}|{t}|{a}"]
            )
            transfer_gaps.append(
                dict(comparator=alt, task=t, asset=a, **estimate(delta))
            )
    shift_effects = {}
    for side in (-1, 1, 0):
        delta = shift_arrays[f"{side}|live"] - shift_arrays[f"{side}|initial"]
        sr = rng.integers(50, size=(n_boot, 1, 50))
        boot = 100 * delta[training_draws, sr].mean(axis=(1, 2))
        shift_effects[side] = dict(
            estimate=round(100 * delta.mean(), 3),
            ci95=np.round(np.quantile(boot, [0.025, 0.975]), 3).tolist(),
            per_seed=np.round(100 * delta.mean(axis=1), 3).tolist(),
        )
    sensitivity = []
    for mode, task in product(MODES, TASKS):
        rel = (
            Path(mode) / task / "plain" / "head" / "demo50_seed0_start100000_n100.json"
        )
        original = json.loads((args.results / "primary" / rel).read_text())
        replay = json.loads((args.results / "hardware_replay" / rel).read_text())
        check(
            original["model_sha256"] == replay["model_sha256"]
            and original["protocol_sha256"] == replay["protocol_sha256"] == protocol,
            "GPU replay identity mismatch",
        )
        trial = original["episodes"]
        reference = replay["episodes"]
        check(
            [r["seed"] for r in trial]
            == [r["seed"] for r in reference]
            == list(range(100000, 100100)),
            "GPU replay IDs differ",
        )
        orig_device = original.get(
            "device", "NVIDIA RTX PRO 6000 Blackwell Server Edition"
        )
        check(
            orig_device != replay["device"],
            "GPU replay needs two different device types",
        )
        sensitivity.append(
            dict(
                mode=mode,
                task=task,
                training_seed=0,
                demos=50,
                view="head",
                finish="plain",
                starts=100,
                original_device=orig_device,
                replicate_device=replay["device"],
                original_successes=original["successes"],
                replicate_successes=replay["successes"],
                outcome_agreement=sum(
                    a["success"] == b["success"] for a, b in zip(trial, reference)
                ),
                decision_count_agreement=sum(
                    a["steps"] == b["steps"] for a, b in zip(trial, reference)
                ),
            )
        )
    report = dict(
        version="seated-play-v1",
        primary_episodes=int(grid.size),
        primary_checkpoints=int(grid.size // 100),
        learned_rollouts_by_study={
            "primary": int(grid.size),
            "state_and_hand_controls": 2400,
            "coarse_rgb_control": 1200,
            "target_shift_and_unshifted_pair": sum(
                v.size for v in shift_arrays.values()
            ),
            "mesh_transfer": sum(v.size for v in transfer_arrays.values()),
        },
        starts=100,
        bootstrap="5,000 draws with replacement over training seeds and shared reset IDs. Preserve all paired conditions. Percentile 95% intervals are descriptive with three training seeds.",
        cells=cells,
        rates=rates,
        paired_contrasts=effects,
        controls=controls,
        hardware_sensitivity=sensitivity,
        shift=shifts,
        shift_live_minus_initial=shift_effects,
        transfer_contrasts=transfer_gaps,
        geometry_transfer=transfer,
    )
    dest = args.results / "summary.json"
    temp = dest.with_suffix(".tmp")
    temp.write_text(json.dumps(report, indent=2) + "\n")
    temp.replace(dest)


if __name__ == "__main__":
    main()

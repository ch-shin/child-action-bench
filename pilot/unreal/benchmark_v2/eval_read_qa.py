"""Score ChildPlay-Read answers and matched visual-cell consistency."""

import argparse
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path
from random import Random

CELLS = tuple(
    product(("plain", "playroom"), ("neutral", "familiar"), ("head", "fixed"))
)


def load_jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def load_predictions(path):
    predictions = {}
    for row in load_jsonl(path):
        if row["id"] in predictions:
            raise ValueError(f"Duplicate prediction for {row['id']}")
        if not isinstance(row["answer"], str):
            raise ValueError(f"Answer must be a string for {row['id']}")
        predictions[row["id"]] = row["answer"]
    return predictions


def baselines(rows, calibration, seed=0):
    rng = Random(seed)
    counts = defaultdict(Counter)
    for row in calibration:
        counts[row["family"]][row["options"].index(row["answer"])] += 1
    majority = {
        family: min(histogram, key=lambda i: (-histogram[i], i))
        for family, histogram in counts.items()
    }
    return {
        "random": {
            r["id"]: rng.choice(r["options"])
            for r in sorted(rows, key=lambda r: r["id"])
        },
        "majority": {r["id"]: r["options"][majority[r["family"]]] for r in rows},
        "oracle": {r["id"]: r["answer"] for r in rows},
    }


def normalize(value):
    return " ".join(value.casefold().split())


def evaluate(rows, predictions):
    ids = {row["id"] for row in rows}
    if not rows or len(ids) != len(rows):
        raise ValueError("Gold data must contain unique question IDs")
    if predictions.keys() - ids:
        raise ValueError(
            f"Unknown question IDs: {sorted(predictions.keys() - ids)[:5]}"
        )
    groups = defaultdict(dict)
    totals, correct, valid = Counter(), Counter(), Counter()
    chance = Counter()
    for row in rows:
        prediction = normalize(predictions.get(row["id"], ""))
        options = {normalize(option) for option in row["options"]}
        answer = normalize(row["answer"])
        if answer not in options:
            raise ValueError(f"Invalid gold answer for {row['id']}")
        matched = prediction == answer
        cell = row["room"], row["finish"], row["camera"]
        group = groups[row["family"], row["pair_id"]]
        if cell in group:
            raise ValueError(f"Duplicate visual cell for {row['pair_id']}")
        group[cell] = (prediction if prediction in options else None, matched, answer)
        for key in ("overall", row["family"], "/".join(cell)):
            totals[key] += 1
            correct[key] += matched
            valid[key] += prediction in options
            chance[key] += 1 / len(options)

    def accuracy(key):
        n = totals[key]
        return dict(
            n=n,
            accuracy=correct[key] / n,
            chance=chance[key] / n,
            valid_predictions=valid[key],
        )

    comparisons = tuple(combinations(CELLS, 2))
    agreements = defaultdict(Counter)
    all_correct, all_agree, pair_counts = Counter(), Counter(), Counter()
    for (family, pair_id), group in groups.items():
        if set(group) != set(CELLS) or len({value[2] for value in group.values()}) != 1:
            raise ValueError(f"Incomplete or inconsistent visual pair {pair_id}")
        for key in ("overall", family):
            pair_counts[key] += 1
            all_correct[key] += all(value[1] for value in group.values())
            predictions_in_group = {value[0] for value in group.values()}
            all_agree[key] += (
                len(predictions_in_group) == 1 and None not in predictions_in_group
            )
            for a, b in comparisons:
                agreements[key][a, b] += (
                    group[a][0] is not None and group[a][0] == group[b][0]
                )

    def invariance(key):
        n = pair_counts[key]
        result = dict(
            pairs=n,
            all_eight_correct=all_correct[key] / n,
            all_eight_agree=all_agree[key] / n,
            pairwise_agreement=sum(agreements[key].values()) / (n * len(comparisons)),
        )
        for axis, index in (("room", 0), ("finish", 1), ("camera", 2)):
            edges = [
                (a, b)
                for a, b in comparisons
                if [i for i in range(3) if a[i] != b[i]] == [index]
            ]
            result[f"{axis}_agreement"] = sum(
                agreements[key][edge] for edge in edges
            ) / (n * len(edges))
        return result

    families = sorted(key for key in totals if key.startswith("Q"))
    return dict(
        **accuracy("overall"),
        families={key: accuracy(key) for key in families},
        cells={"/".join(cell): accuracy("/".join(cell)) for cell in CELLS},
        invariance=invariance("overall"),
        family_invariance={key: invariance(key) for key in families},
        cell_pair_agreement={
            f"{'/'.join(a)} vs {'/'.join(b)}": agreements["overall"][a, b] / len(groups)
            for a, b in comparisons
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gold", type=Path)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--predictions", type=Path)
    modes.add_argument("--baseline", choices=("random", "majority", "oracle"))
    parser.add_argument(
        "--calibration", type=Path, help="Labeled dev JSONL for majority"
    )
    parser.add_argument("--seed", type=int, default=0, help="Random baseline seed")
    args = parser.parse_args()
    rows = load_jsonl(args.gold)
    if args.baseline == "majority" and not args.calibration:
        parser.error("--baseline majority requires --calibration")
    if args.predictions:
        predictions = load_predictions(args.predictions)
    else:
        calibration = load_jsonl(args.calibration) if args.calibration else rows
        predictions = baselines(rows, calibration, args.seed)[args.baseline]
    print(json.dumps(evaluate(rows, predictions), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

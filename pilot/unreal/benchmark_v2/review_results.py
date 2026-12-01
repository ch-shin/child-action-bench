"""Aggregate two completed private candidate-review sheets without publishing source identifiers."""

import argparse, csv, json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

FIELDS = (
    "wearer_acting",
    "support_posture",
    "reachable_object",
    "camera_visibility",
    "accept",
)


def load(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    keys = [(r["candidate_situation"], r["video"], r["start_seconds"]) for r in rows]
    if len(set(keys)) != len(rows):
        raise ValueError("Duplicate source in a review form")
    return dict(zip(keys, rows))


def agreement(pairs):
    n = len(pairs)
    a, b = (Counter(x[i] for x in pairs) for i in (0, 1))
    observed = sum(x == y for x, y in pairs) / n
    expected = sum(v * b[key] for key, v in a.items()) / n**2
    return dict(
        agreement=observed,
        kappa=(observed - expected) / (1 - expected) if expected < 1 else None,
    )


def summarize(a, b):
    if a.keys() != b.keys():
        raise ValueError("Review forms cover different source clips")
    output = {}
    for sit in sorted({k[0] for k in a}):
        ids = [k for k in a if k[0] == sit]
        row = {}
        complete = [
            k
            for k in ids
            if all(r[k][field].strip() for r in (a, b) for field in FIELDS)
        ]
        row.update(sampled=len(ids), double_coded=len(complete))
        if complete:
            row["fields"] = {
                f: agreement(
                    [
                        (a[k][f].strip().lower(), b[k][f].strip().lower())
                        for k in complete
                    ]
                )
                for f in FIELDS
            }
            children = defaultdict(list)
            for k in complete:
                ratings = [r[k]["accept"].strip().lower() for r in (a, b)]
                if any(v not in ("yes", "no", "unclear") for v in ratings):
                    raise ValueError("accept uses yes/no/unclear")
                children[Path(a[k]["middle_frame"]).parent.name].append(
                    all(v == "yes" for v in ratings)
                )
            row["child_balanced_both_accept"] = float(
                np.mean([np.mean(vals) for vals in children.values()])
            )
        output[sit] = row
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    a, b = load(args.first), load(args.second)
    output = summarize(a, b)
    args.output.write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()

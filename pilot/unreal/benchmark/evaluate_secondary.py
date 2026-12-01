"""Run prespecified geometry transfer or the paired live/frozen-image reach intervention."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "models",
        type=Path,
        help="The models directory containing encoder subdirectories",
    )
    p.add_argument("results", type=Path)
    p.add_argument("--probe", choices=("shift", "transfer"), required=True)
    p.add_argument("--mode", default="babyview")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--device", default="cuda")
    args = p.parse_args()
    cpus = sorted(os.sched_getaffinity(0))
    if not 1 <= args.workers <= min(3, len(cpus)):
        p.error("Use one to three workers, each with at least one CPU")
    eligible = [
        ("reach", "baby_car"),
        ("reach", "bunny_racer"),
        ("reach", "crayon_box"),
        ("push", "baby_car"),
    ]

    def run(rank):
        affinity = ",".join(str(x) for x in cpus[rank :: args.workers])
        seeds = [str(x) for x in range(rank, 3, args.workers)]
        script = Path(__file__).with_name("policy.py")
        if args.probe == "shift":
            cases = [
                (
                    "reach",
                    [
                        "--shift",
                        str(side),
                        "--observations",
                        feed,
                        "--start",
                        "120000",
                        "--count",
                        "50",
                    ],
                )
                for side in (-1, 1, 0)
                for feed in ("live", "initial")
            ]
        else:
            cases = [
                (task, ["--asset", asset, "--start", "110000", "--count", "100"])
                for task, asset in eligible
            ]
        for task, flags in cases:
            modeldir = args.models / args.mode / task / "plain" / "head"
            cmd = [
                "taskset",
                "-c",
                affinity,
                sys.executable,
                "-u",
                str(script),
                "eval",
                str(modeldir),
                str(args.results / args.probe),
                "--device",
                args.device,
                "--budgets",
                "50",
                "--train-seeds",
                *seeds,
                *flags,
            ]
            subprocess.run(cmd, check=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run, range(args.workers)))


if __name__ == "__main__":
    main()

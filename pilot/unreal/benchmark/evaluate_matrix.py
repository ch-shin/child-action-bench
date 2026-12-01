"""Run the frozen pilot matrix with a bounded number of native Unreal workers on one GPU."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("models", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--modes", nargs="+", default=["babyview", "random", "web-dinov2"])
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--start", type=int, default=100000)
    p.add_argument("--device", default="cuda")
    p.add_argument("--tasks", nargs="+", default=["reach", "push"])
    args = p.parse_args()
    cpus = sorted(os.sched_getaffinity(0))
    if not 1 <= args.workers <= len(cpus):
        p.error("Each worker needs at least one allocated CPU")
    for mode in args.modes:
        for task in args.tasks:
            base = args.models / mode / task
            expected = {
                base / f / v / f"demo{b}_seed{s}.pt"
                for f in ("plain", "toy")
                for v in ("head", "fixed")
                for b in (10, 50)
                for s in (0, 1, 2)
            }
            if not all(path.is_file() for path in expected):
                raise FileNotFoundError(f"Incomplete 24-fit policy set under {base}")
    script = Path(__file__).with_name("policy.py")

    def run(rank):
        affinity = cpus[rank :: args.workers]
        for mode in args.modes:
            cmd = [
                "taskset",
                "-c",
                ",".join(map(str, affinity)),
                sys.executable,
                "-u",
                str(script),
                "eval",
                str(args.models / mode),
                str(args.output),
                "--device",
                args.device,
                "--shard",
                str(rank),
                str(args.workers),
                "--tasks",
                *args.tasks,
                "--count",
                str(args.count),
                "--start",
                str(args.start),
            ]
            subprocess.run(cmd, check=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run, range(args.workers)))


if __name__ == "__main__":
    main()

"""Distribute reproducible, per-asset engineering checks across independent Unreal workers."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
from .catalog import ROUTES, SPLITS, eligible_categories, scenario_ids
from .environment import ChildPlay
from .qualify import run, same_trajectory


@contextmanager
def claim(path):
    with path.open("a+") as lock:
        try:
            fcntl.lockf(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            try:
                yield True
            finally:
                fcntl.lockf(lock, fcntl.LOCK_UN)


def cases(split):
    for name in scenario_ids():
        situation, skill = name.split("/")
        for cat in eligible_categories(ROUTES.get(situation, situation), skill, split):
            for variant in SPLITS[split]:
                yield name, f"{cat}_{variant}"


def worker(output, split, count, start, rank, total, skills):
    with ChildPlay(render=False) as world:
        for idx, (name, asset) in enumerate(cases(split)):
            if idx % total != rank or (skills and name.split("/")[1] not in skills):
                continue
            key = name.replace("/", "_") + "--" + asset
            path = output / (key + ".json")
            with claim(output / ".locks" / (key + ".lock")) as acquired:
                if not acquired:
                    continue
                if path.exists():
                    prior = json.loads(path.read_text())
                    if (prior["count"], prior["start"], prior["split"]) != (
                        count,
                        start,
                        split,
                    ):
                        raise ValueError(f"Incompatible existing check {path}")
                    continue
                rows = []
                for seed in range(start, start + count):
                    states, actions, _ = run(
                        world, name, seed, asset=asset, split=split
                    )
                    end = states[-1]
                    row = {
                        k: end[k]
                        for k in (
                            "success",
                            "wrong_target",
                            "timeout",
                            "step",
                            "contact_tick",
                            "hits",
                            "lifted",
                            "progress",
                            "dwell",
                        )
                    }
                    row["seed"] = seed
                    if seed == start:
                        replay, _, _ = run(
                            world, name, seed, asset=asset, split=split, actions=actions
                        )
                        row["replay_ok"] = same_trajectory(states, replay)
                    rows.append(row)
                artifact = dict(
                    scenario=name,
                    asset=asset,
                    split=split,
                    start=start,
                    count=count,
                    successes=sum(r["success"] for r in rows),
                    rows=rows,
                )
                temp = path.with_suffix(".tmp")
                temp.write_text(json.dumps(artifact, separators=(",", ":")) + "\n")
                temp.replace(path)
                print(name, asset, artifact["successes"], "/", count, flush=True)


def summarize(output, split, count, start):
    results = []
    for name, asset in cases(split):
        path = output / (name.replace("/", "_") + "--" + asset + ".json")
        if not path.exists():
            continue
        item = json.loads(path.read_text())
        if (item["count"], item["start"], item["split"]) != (count, start, split):
            raise ValueError(f"Incompatible audit at {path}")
        ok = item["rows"][0]["replay_ok"]
        results.append(
            dict(
                scenario=name,
                asset=asset,
                successes=item["successes"],
                attempts=count,
                replay_ok=ok,
                expert_gate=count >= 100 and item["successes"] / count >= 0.95 and ok,
            )
        )
    return dict(
        split=split,
        starts=[start, start + count - 1],
        checked=len(results),
        expected=len(list(cases(split))),
        passed=sum(x["expert_gate"] for x in results),
        pairs=results,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--split", default="dev", choices=list(SPLITS))
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--start", type=int, default=64500)
    p.add_argument(
        "--skills", nargs="+", choices=["reach", "lift", "place", "push", "open"]
    )
    p.add_argument("--rank", type=int, default=0)
    p.add_argument("--shards", type=int, default=1)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--summary", action="store_true")
    a = p.parse_args()
    if min(a.count, a.workers, a.shards) <= 0 or not 0 <= a.rank < a.shards:
        p.error("invalid worker configuration")
    a.output.mkdir(exist_ok=True, parents=True)
    if a.summary:
        print(json.dumps(summarize(a.output, a.split, a.count, a.start), indent=2))
        return
    (a.output / ".locks").mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        jobs = [
            pool.submit(
                worker,
                a.output,
                a.split,
                a.count,
                a.start,
                a.rank + a.shards * i,
                a.shards * a.workers,
                a.skills,
            )
            for i in range(a.workers)
        ]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()

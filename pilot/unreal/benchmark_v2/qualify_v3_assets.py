"""Fast parallel -nullrhi Chaos physics qualification for every ChildPlay v3 asset and split."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import os
from pathlib import Path
import time

from .catalog import ASSETS, BIMANUAL_SCENARIOS, SITUATIONS, eligible_categories, scenario_ids
from .environment import ChildPlay
from .expert import Expert

UE_DEFAULT = "/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3"


def _preferred_situation(cat, skill):
    if skill in ("bimanual_lift", "hold_and_open"):
        for sid, cats in BIMANUAL_SCENARIOS.items():
            if sid.endswith(f"/{skill}") and cat in cats:
                return sid.split("/")[0]
    if skill == "open":
        return "highchair" if cat == "snackbox" else "floor"
    if skill == "open_book":
        return "book_nook"
    if skill == "pour":
        return "highchair"
    if skill == "roll":
        return "floor"
    if skill == "stack":
        return "table" if cat == "book" else "floor"
    if skill in ("insert", "pull_drawer"):
        return "floor"
    for sit in ("floor", "highchair", "table", "shelf", "book_nook", "stroller"):
        if cat in SITUATIONS[sit][4] and skill in SITUATIONS[sit][1]:
            return sit
    return "floor"


def _asset_jobs(seeds_per_skill=4):
    jobs = []
    for key, info in sorted(ASSETS.items()):
        if info.get("role") != "catalog":
            continue
        cat = info["category"]
        split = info["split"]
        if cat in ("bin",):
            continue
        affordances = info.get("affordances", [])
        for skill in affordances:
            if cat == "basket" and skill == "reach":
                continue
            if skill == "hold_and_open" and cat == "case":
                continue
            sit = _preferred_situation(cat, skill)
            if not eligible_categories(sit, skill, split):
                continue
            jobs.append((key, f"{sit}/{skill}", split, seeds_per_skill))
    return jobs


def _run_chunk(args):
    worker_id, ue_root, chunk = args
    os.environ["UE_ROOT"] = ue_root
    results = []
    with ChildPlay(render=False, engine=ue_root) as env:
        for key, scenario_id, split, n_seeds in chunk:
            ok = 0
            fails = []
            for k in range(n_seeds):
                seed = 64500 + k
                try:
                    env.reset(scenario_id, seed, camera="none", room="everyday", finish="familiar", split=split, asset=key)
                    expert = Expert(env.spec)
                    done = False
                    trunc = False
                    while not (done or trunc):
                        _, reward, done, trunc = env.step(expert.action(env.audit))
                    if env.audit.get("success"):
                        ok += 1
                    else:
                        fails.append(
                            dict(
                                seed=seed,
                                tick=env.audit.get("tick"),
                                wrong_target=env.audit.get("wrong_target"),
                                progress=env.audit.get("progress"),
                                grip=env.audit.get("grip"),
                                obj_z=round(float(env.audit["object"][2]), 2) if "object" in env.audit else None,
                            )
                        )
                except Exception as exc:
                    fails.append(dict(seed=seed, error=str(exc)))
            results.append(dict(asset=key, scenario=scenario_id, split=split, ok=ok, total=n_seeds, fails=fails))
    return results


def _run_split_check(args):
    worker_id, ue_root, chunk = args
    os.environ["UE_ROOT"] = ue_root
    results = []
    with ChildPlay(render=False, engine=ue_root) as env:
        for scenario_id, split, n_seeds in chunk:
            ok = 0
            fails = []
            for k in range(n_seeds):
                seed = 64600 + k
                try:
                    env.reset(scenario_id, seed, camera="none", room="everyday", finish="familiar", split=split)
                    expert = Expert(env.spec)
                    done = False
                    trunc = False
                    while not (done or trunc):
                        _, reward, done, trunc = env.step(expert.action(env.audit))
                    if env.audit.get("success"):
                        ok += 1
                    else:
                        fails.append(dict(seed=seed, asset=env.spec["asset"], wrong_target=env.audit.get("wrong_target")))
                except Exception as exc:
                    fails.append(dict(seed=seed, error=str(exc)))
            results.append(dict(scenario=scenario_id, split=split, ok=ok, total=n_seeds, fails=fails))
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine", default=os.environ.get("UE_ROOT", UE_DEFAULT))
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--seeds", type=int, default=4)
    p.add_argument("--out", type=Path, default=Path("pilot/unreal/results/v3_asset_qualification.json"))
    args = p.parse_args()

    t0 = time.time()
    jobs = _asset_jobs(args.seeds)
    print(f"Running {len(jobs)} asset-skill checks ({len(jobs) * args.seeds} episodes) across {args.workers} workers...")
    chunks = [jobs[i :: args.workers] for i in range(args.workers)]
    all_res = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(_run_chunk, (wid, args.engine, ch)) for wid, ch in enumerate(chunks) if ch]
        for f in as_completed(futs):
            all_res.extend(f.result())

    all_res.sort(key=lambda r: (r["ok"] / max(r["total"], 1), r["asset"], r["scenario"]))
    tot_ok = sum(r["ok"] for r in all_res)
    tot_n = sum(r["total"] for r in all_res)
    imperfect = [r for r in all_res if r["ok"] < r["total"]]

    # Also verify all 44 scenarios across train / family_test / category_test
    split_jobs = []
    for sid in scenario_ids():
        route, skill = sid.split("/")
        sit = {"crawl": "floor", "walk": "shelf"}.get(route, route)
        for sp in ("train", "dev", "instance_test", "family_test", "category_test"):
            if eligible_categories(sit, skill, sp):
                split_jobs.append((sid, sp, 3))
    print(f"Running {len(split_jobs)} scenario-split checks ({len(split_jobs) * 3} episodes)...")
    s_chunks = [split_jobs[i :: args.workers] for i in range(args.workers)]
    split_res = []
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(_run_split_check, (wid, args.engine, ch)) for wid, ch in enumerate(s_chunks) if ch]
        for f in as_completed(futs):
            split_res.extend(f.result())

    s_ok = sum(r["ok"] for r in split_res)
    s_n = sum(r["total"] for r in split_res)
    s_imp = [r for r in split_res if r["ok"] < r["total"]]

    elapsed = round(time.time() - t0, 1)
    summary = dict(
        elapsed_s=elapsed,
        asset_checks=dict(ok=tot_ok, total=tot_n, rate=round(tot_ok / max(tot_n, 1), 4), imperfect_count=len(imperfect)),
        split_checks=dict(ok=s_ok, total=s_n, rate=round(s_ok / max(s_n, 1), 4), imperfect_count=len(s_imp)),
        imperfect_assets=imperfect,
        imperfect_splits=s_imp,
        all_assets=all_res,
        all_splits=split_res,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\nDONE in {elapsed}s")
    print(f"Asset checks: {tot_ok}/{tot_n} ({100*tot_ok/max(tot_n,1):.2f}%), imperfect={len(imperfect)}/{len(all_res)}")
    print(f"Split checks: {s_ok}/{s_n} ({100*s_ok/max(s_n,1):.2f}%), imperfect={len(s_imp)}/{len(split_res)}")
    for r in imperfect[:25]:
        print(f"  IMP {r['asset']:18s} {r['scenario']:20s} {r['ok']}/{r['total']} fails={r['fails'][:2]}")
    for r in s_imp[:15]:
        print(f"  SPL {r['scenario']:22s} {r['split']:14s} {r['ok']}/{r['total']} fails={r['fails'][:2]}")


if __name__ == "__main__":
    main()

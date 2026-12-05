#!/usr/bin/env python3
"""Shardable Phase 3 dataset collector for ChildPlay v3 (ready for ailab / SLURM multi-GPU runs).

Collects verified expert demonstrations across all ChildPlay v3 scenarios (6 indoor setups,
crawl/walk locomotion, bimanual tasks, and all 13 affordance-constrained skills) rendered in
Homes Pro HD BabyView environments (or classic plain/playroom).

Features:
- Deterministic sharding via --shard-index / --num-shards for SLURM job arrays.
- Atomic writes & automatic resume (skips episodes with existing episode.json).
- Built-in 1.5s per-worker Vulkan PropColor shader warmup (in ChildPlay / reset_babyview_env).
- Saves RGB frames (head + fixed), studio cue, language instructions/paraphrases, actions,
  proprioception (right + left for bimanual), and privileged state.
"""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np

from ..benchmark.collect import policy_frame
from .babyview_envs import home_options, reset_babyview_env
from .catalog import SITUATIONS, ROUTES, eligible_categories, scenario_ids
from .demonstrations import cue_frame, privileged
from .environment import ChildPlay
from .expert import Expert


def _homes_for_scenario(scenario_id: str) -> list[str]:
    route, _ = scenario_id.split("/")
    sit = ROUTES.get(route, route)
    opts = home_options().get(sit, [])
    ids = [h["id"] for h in opts]
    return ids if ids else ["playroom"]


def _build_jobs(
    scenarios: list[str],
    split: str,
    episodes_per_scenario: int,
    seed_offset: int,
    room_mode: str,
):
    jobs = []
    for sc_idx, sc in enumerate(scenarios):
        route, skill = sc.split("/")
        sit = ROUTES.get(route, route)
        if not eligible_categories(sit, skill, split):
            continue
        homes = _homes_for_scenario(sc) if room_mode == "homes_pro" else [room_mode]
        for ep in range(episodes_per_scenario):
            seed = seed_offset + sc_idx * 10000 + ep
            env_id = homes[ep % len(homes)]
            jobs.append((sc, seed, env_id))
    return jobs


def collect_one(world: ChildPlay, root: Path, scenario: str, seed: int, split: str, env_id: str, camera: str, finish: str):
    dest = root / split / scenario / f"seed_{seed:06d}"
    if (dest / "episode.json").is_file():
        return "existing", 0
    dest.parent.mkdir(parents=True, exist_ok=True)

    if env_id.startswith("bv_"):
        obs = reset_babyview_env(
            world,
            scenario,
            seed,
            env_id,
            camera=camera if world.render else "none",
            finish=finish,
            split=split,
        )
    else:
        obs = world.reset(
            scenario,
            seed,
            camera=camera if world.render else "none",
            room=env_id,
            finish=finish,
            split=split,
        )

    expert = Expert(world.spec)
    heads, fixeds = [], []
    actions, proprios, left_proprios, privs, ticks = [], [], [], [], []
    cue = cue_frame(obs["goal_rgb"]) if "goal_rgb" in obs else None
    instruction = obs.get("instruction", "")
    paraphrases = obs.get("instructions_paraphrases", [])

    def _record_obs(o, audit):
        if world.render:
            if "head" in o:
                heads.append(policy_frame(o["head"]))
            if "fixed" in o:
                fixeds.append(policy_frame(o["fixed"]))
        proprios.append(np.asarray(audit["hand_state"], dtype=np.float32))
        if audit.get("bimanual"):
            lp = np.asarray(
                audit["left_palm_cm"] + audit["left_tip_cm"] + [audit["left_aperture_cm"]],
                dtype=np.float32,
            )
            left_proprios.append(lp)
        privs.append(privileged(audit))
        ticks.append(int(audit["tick"]))

    _record_obs(obs, world.audit)
    success = bool(world.audit.get("success", False))
    while not world.ended and not success:
        act = np.asarray(expert.action(world.audit), dtype=np.float32)
        actions.append(act)
        obs, reward, done, _ = world.step(act)
        _record_obs(obs, world.audit)
        success = bool(reward > 0.5 or world.audit.get("success", False))
        if done:
            break

    if not success:
        return "failed", len(actions)

    with TemporaryDirectory(dir=dest.parent, prefix=".tmp-ep-") as tmp:
        ep_dir = Path(tmp) / "ep"
        ep_dir.mkdir()
        arrays = {
            "actions": np.stack(actions) if actions else np.zeros((0, 7), np.float32),
            "proprio": np.stack(proprios),
            "privileged": np.stack(privs),
            "ticks": np.asarray(ticks, dtype=np.int32),
        }
        if left_proprios:
            arrays["left_proprio"] = np.stack(left_proprios)
        if heads:
            arrays["head"] = np.stack(heads)
        if fixeds:
            arrays["fixed"] = np.stack(fixeds)
        if cue is not None:
            arrays["goal_rgb"] = cue
        np.savez_compressed(ep_dir / "trajectory.npz", **arrays)

        meta = {
            "scenario": scenario,
            "split": split,
            "seed": seed,
            "env_id": env_id,
            "finish": finish,
            "camera": camera,
            "asset": world.spec["asset"],
            "pose": world.spec["pose"],
            "skill": world.spec["skill"],
            "bimanual": bool(world.spec.get("bimanual", False)),
            "instruction": instruction,
            "instructions_paraphrases": paraphrases,
            "steps": len(actions),
            "final_tick": ticks[-1],
            "success": True,
        }
        (ep_dir / "episode.json").write_text(json.dumps(meta, indent=2) + "\n")
        ep_dir.replace(dest)
    return "saved", len(actions)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="Dataset output root directory")
    p.add_argument("--split", default="train", help="Protocol split (train, dev, instance_test, family_test, category_test, ...)")
    p.add_argument("--episodes-per-scenario", type=int, default=20)
    p.add_argument("--seed-offset", type=int, default=100000)
    p.add_argument("--room-mode", default="homes_pro", choices=("homes_pro", "playroom", "plain"))
    p.add_argument("--camera", default="both", choices=("head", "fixed", "both"))
    p.add_argument("--finish", default="familiar", choices=("familiar", "neutral"))
    p.add_argument("--scenarios", nargs="*", default=None, help="Optional subset of scenario IDs")
    p.add_argument("--shard-index", type=int, default=0)
    p.add_argument("--num-shards", type=int, default=1)
    p.add_argument("--no-render", action="store_true", help="Physics-only dry run (-nullrhi)")
    p.add_argument("--timeout", type=int, default=300)
    args = p.parse_args()

    scenarios = args.scenarios if args.scenarios else list(scenario_ids())
    all_jobs = _build_jobs(scenarios, args.split, args.episodes_per_scenario, args.seed_offset, args.room_mode)
    shard_jobs = all_jobs[args.shard_index :: args.num_shards]
    args.out.mkdir(parents=True, exist_ok=True)

    print(
        f"[collect_v3] split={args.split} shard={args.shard_index}/{args.num_shards} "
        f"jobs={len(shard_jobs)}/{len(all_jobs)} render={not args.no_render} out={args.out}",
        flush=True,
    )
    t0 = time.time()
    counts = {"saved": 0, "existing": 0, "failed": 0}
    log_path = args.out / f"worker_{args.split}_shard{args.shard_index:03d}.log"
    with ChildPlay(render=not args.no_render, timeout=args.timeout, log=str(log_path)) as world:
        for idx, (sc, seed, env_id) in enumerate(shard_jobs, 1):
            status, steps = collect_one(world, args.out, sc, seed, args.split, env_id, args.camera, args.finish)
            counts[status] += 1
            if idx % 10 == 0 or idx == len(shard_jobs) or status == "failed":
                dt = time.time() - t0
                print(
                    f"  [{idx:4d}/{len(shard_jobs)}] {sc:24s} seed={seed} env={env_id:34s} "
                    f"-> {status:8s} ({steps}s) | saved={counts['saved']} exist={counts['existing']} "
                    f"fail={counts['failed']} ({dt:.1f}s)",
                    flush=True,
                )

    summary = {
        "split": args.split,
        "shard_index": args.shard_index,
        "num_shards": args.num_shards,
        "counts": counts,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    (args.out / f"summary_{args.split}_shard{args.shard_index:03d}.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )
    print(f"[collect_v3] DONE: {summary}", flush=True)


if __name__ == "__main__":
    main()

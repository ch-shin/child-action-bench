#!/usr/bin/env python3
"""Shardable Phase 3 dataset collector for ChildPlay v3 (ailab H200 SLURM-ready).

Collects verified expert demonstrations across all 46 ChildPlay v3 scenarios (6 indoor setups,
crawl/walk locomotion, bimanual tasks, and all 13 affordance-constrained skills) rendered in
Homes Pro HD BabyView environments (or classic plain/playroom).

Features:
- Protocol-aligned deterministic seed ranges per split (matching protocol.json).
- Deterministic sharding via --shard-index / --num-shards for SLURM job arrays.
- Automatic retry on rare physics failures so every scenario fills its exact episode quota.
- Atomic writes & automatic resume (skips episodes with existing episode.json).
- Built-in 1.5s per-worker Vulkan PropColor shader warmup (in ChildPlay / reset_babyview_env).
- Saves controls.npz (action, proprio, left_proprio, state, tick), frames.npz (head, fixed, cue, tick),
  and episode.json metadata.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np

from ..benchmark.collect import policy_frame
from .babyview_envs import home_options, reset_babyview_env
from .catalog import ROUTES, eligible_categories, scenario_ids
from .demonstrations import cue_frame, privileged
from .environment import ChildPlay
from .expert import Expert

SPLIT_SEED_BASES = {
    "train": 0,
    "dev": 64000,
    "novel_start": 100000,
    "instance_test": 110000,
    "family_test": 115000,
    "category_test": 120000,
    "layout_test": 130000,
}


INDOOR_HD_THEMES = (
    "warm_living_room",
    "bright_kitchen_dinette",
    "wood_play_nook",
    "cozy_nursery",
)


def _homes_for_scenario(scenario_id: str) -> list[str]:
    route, _ = scenario_id.split("/")
    sit = ROUTES.get(route, route)
    return [f"bv_hd_{sit}_{theme}" for theme in INDOOR_HD_THEMES]


def _build_jobs(
    scenarios: list[str],
    split: str,
    episodes_per_scenario: int,
    seed_base: int | None,
    room_mode: str,
):
    base = SPLIT_SEED_BASES.get(split, 200000) if seed_base is None else seed_base
    stride = 1000 if split == "train" else 200
    jobs = []
    for sc_idx, sc in enumerate(scenarios):
        route, skill = sc.split("/")
        sit = ROUTES.get(route, route)
        if not eligible_categories(sit, skill, split):
            continue
        homes = _homes_for_scenario(sc) if room_mode == "homes_pro" else [room_mode]
        for ep in range(episodes_per_scenario):
            seed = base + sc_idx * stride + ep
            env_id = homes[ep % len(homes)]
            jobs.append((sc, ep, seed, env_id))
    return jobs


def _rollout(world: ChildPlay, scenario: str, seed: int, split: str, env_id: str, camera: str, finish: str):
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

    def _record_step(o, audit):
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

    success = bool(world.audit.get("success", False))
    while not world.ended and not success:
        state_obs = obs
        state_audit = dict(world.audit)
        act = np.asarray(expert.action(state_audit), dtype=np.float32)
        _record_step(state_obs, state_audit)
        actions.append(act)
        obs, reward, done, _ = world.step(act)
        success = bool(reward > 0.5 or world.audit.get("success", False))
        if done:
            break

    terminal_tick = int(world.audit["tick"])
    return {
        "success": success,
        "actions": actions,
        "proprios": proprios,
        "left_proprios": left_proprios,
        "privs": privs,
        "ticks": ticks,
        "heads": heads,
        "fixeds": fixeds,
        "cue": cue,
        "instruction": instruction,
        "paraphrases": paraphrases,
        "terminal_tick": terminal_tick,
        "spec": dict(world.spec),
    }


def collect_one(
    world: ChildPlay,
    root: Path,
    scenario: str,
    ep_index: int,
    seed: int,
    split: str,
    env_id: str,
    camera: str,
    finish: str,
    max_retries: int = 4,
):
    dest = root / split / scenario / f"ep_{ep_index:04d}"
    if (dest / "episode.json").is_file():
        return "existing", 0, seed
    dest.parent.mkdir(parents=True, exist_ok=True)

    used_seed = seed
    data = None
    for attempt in range(max_retries + 1):
        used_seed = seed if attempt == 0 else seed + 500000 + attempt * 997
        data = _rollout(world, scenario, used_seed, split, env_id, camera, finish)
        if data["success"] and data["actions"]:
            break
    if not data or not data["success"] or not data["actions"]:
        return "failed", len(data["actions"]) if data else 0, used_seed

    with TemporaryDirectory(dir=dest.parent, prefix=".tmp-ep-") as tmp:
        ep_dir = Path(tmp) / "ep"
        ep_dir.mkdir()
        actions = np.stack(data["actions"]).astype(np.float32)
        ctrl = {
            "action": actions,
            "proprio": np.stack(data["proprios"]).astype(np.float32),
            "state": np.stack(data["privs"]).astype(np.float32),
            "tick": np.asarray(data["ticks"], dtype=np.int64),
        }
        if data["left_proprios"]:
            ctrl["left_proprio"] = np.stack(data["left_proprios"]).astype(np.float32)
        np.savez(ep_dir / "controls.npz", **ctrl)

        if data["heads"] or data["fixeds"]:
            frames = {"tick": np.asarray(data["ticks"], dtype=np.int64)}
            if data["heads"]:
                frames["head"] = np.stack(data["heads"])
            if data["fixeds"]:
                frames["fixed"] = np.stack(data["fixeds"])
            if data["cue"] is not None:
                frames["cue"] = data["cue"]
            np.savez_compressed(ep_dir / "frames.npz", **frames)

        spec = data["spec"]
        meta = {
            "scenario": scenario,
            "split": split,
            "ep_index": ep_index,
            "seed": used_seed,
            "requested_seed": seed,
            "env_id": env_id,
            "finish": finish,
            "camera": camera,
            "asset": spec["asset"],
            "layout": spec["layout"],
            "target_slot": spec["slot"],
            "pose": spec["pose"],
            "skill": spec["skill"],
            "bimanual": bool(spec.get("bimanual", False)),
            "instruction": data["instruction"],
            "instructions_paraphrases": data["paraphrases"],
            "action_sha256": hashlib.sha256(actions.tobytes()).hexdigest(),
            "terminal_tick": data["terminal_tick"],
            "n": len(actions),
            "success": True,
        }
        (ep_dir / "episode.json").write_text(json.dumps(meta, indent=2) + "\n")
        try:
            ep_dir.replace(dest)
        except OSError:
            if not (dest / "episode.json").is_file():
                raise
    return "saved", len(actions), used_seed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True, help="Dataset output root directory")
    p.add_argument("--split", default="train", help="Protocol split (train, dev, instance_test, family_test, category_test, ...)")
    p.add_argument("--episodes-per-scenario", type=int, default=100)
    p.add_argument("--seed-base", type=int, default=None)
    p.add_argument("--room-mode", default="homes_pro", choices=("homes_pro", "playroom", "plain"))
    p.add_argument("--camera", default="both", choices=("head", "fixed", "both"))
    p.add_argument("--finish", default="familiar", choices=("familiar", "neutral"))
    p.add_argument("--scenarios", nargs="*", default=None, help="Optional subset of scenario IDs")
    p.add_argument("--shard-index", type=int, default=0)
    p.add_argument("--num-shards", type=int, default=1)
    p.add_argument("--max-retries", type=int, default=8)
    p.add_argument("--no-render", action="store_true", help="Physics-only dry run (-nullrhi)")
    p.add_argument("--timeout", type=int, default=300)
    args = p.parse_args()

    scenarios = args.scenarios if args.scenarios else list(scenario_ids())
    all_jobs = _build_jobs(scenarios, args.split, args.episodes_per_scenario, args.seed_base, args.room_mode)
    shard_jobs = all_jobs[args.shard_index :: args.num_shards]
    args.out.mkdir(parents=True, exist_ok=True)

    print(
        f"[collect_v3] split={args.split} shard={args.shard_index}/{args.num_shards} "
        f"jobs={len(shard_jobs)}/{len(all_jobs)} render={not args.no_render} "
        f"adapter={os.environ.get('CHILD_VULKAN_ADAPTER', 'auto')} out={args.out}",
        flush=True,
    )
    t0 = time.time()
    counts = {"saved": 0, "existing": 0, "failed": 0}
    log_dir = args.out / "_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"worker_{args.split}_shard{args.shard_index:03d}.log"
    with ChildPlay(render=not args.no_render, timeout=args.timeout, log=str(log_path)) as world:
        if not args.no_render:
            # Cold-node Vulkan shader warmup (PropColor + Homes Pro HD textures) once per worker shard
            # so episode #0 never captures gray fallback materials.
            reset_babyview_env(
                world,
                "floor/reach",
                1,
                "bv_hd_floor_warm_living_room",
                camera=args.camera,
                finish=args.finish,
                split="train",
            )
            time.sleep(4.0)
            for _ in range(3):
                world.step(np.zeros(7, dtype=np.float32))
            world.observe("bv_hd_floor_warm_living_room", args.finish, args.camera)
            print("[collect_v3] Vulkan Homes Pro HD shader warmup complete", flush=True)
        for idx, (sc, ep_i, seed, env_id) in enumerate(shard_jobs, 1):
            status, steps, used_seed = collect_one(
                world,
                args.out,
                sc,
                ep_i,
                seed,
                args.split,
                env_id,
                args.camera,
                args.finish,
                max_retries=args.max_retries,
            )
            counts[status] += 1
            if idx % 10 == 0 or idx == len(shard_jobs) or status == "failed":
                dt = time.time() - t0
                rate = idx / max(dt, 1e-3)
                print(
                    f"  [{idx:4d}/{len(shard_jobs)}] {sc:24s} ep={ep_i:04d} seed={used_seed} "
                    f"-> {status:8s} ({steps:3d}s) | saved={counts['saved']} exist={counts['existing']} "
                    f"fail={counts['failed']} ({dt:.1f}s, {rate:.2f} ep/s)",
                    flush=True,
                )

    summary = {
        "split": args.split,
        "shard_index": args.shard_index,
        "num_shards": args.num_shards,
        "jobs": len(shard_jobs),
        "counts": counts,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    (log_dir / f"summary_{args.split}_shard{args.shard_index:03d}.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )
    print(f"[collect_v3] DONE: {summary}", flush=True)


if __name__ == "__main__":
    main()

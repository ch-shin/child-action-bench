"""Check action replay and target-specific hand contact in the egogen floor fixture."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from childviewsim.development.env import CaregiverEnv


HORIZON = 100


def hand_touches(env, target_geom):
    for contact in env.data.contact:
        pair = (int(contact.geom1), int(contact.geom2))
        if target_geom in pair and contact.dist <= 0:
            other = pair[1] if pair[0] == target_geom else pair[0]
            name = env.model.geom(other).name
            if name.startswith(("collision_finger", "collision_metacarpal")):
                return True
    return False


def rollout(env, seed, mode, recorded=()):
    env.reset(seed=seed)
    target = env.model_info["categories"].index("block")
    target_pos = env.data.body(f"toy_{target}").xpos.copy()
    palm_down = Rotation.from_euler("y", -90, degrees=True).as_matrix()
    held = 0
    actions = []
    steps = len(recorded) if mode == "replay" else HORIZON
    for step in range(steps):
        action = np.zeros(9, dtype=np.float32)
        if mode == "expert":
            goal = target_pos.copy()
            goal[2] += 0.09 if step < 35 else 0.002
            action[2:5] = np.clip((goal - env.target_pos) / 0.012, -1, 1)
            rot_error = Rotation.from_matrix(palm_down @ env.target_rot.T).as_rotvec()
            action[5:8] = np.clip(rot_error / 0.05, -1, 1)
        elif mode == "replay":
            action = recorded[step]
        env.step(action)
        actions.append(action)
        held = held + 1 if hand_touches(env, env.toy_gids[target]) else 0
        if held == 2:
            return True, actions
    return False, actions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene_xml", type=Path)
    parser.add_argument("--seeds", type=int, default=12)
    args = parser.parse_args()
    if args.seeds < 2:
        parser.error("At least two seeds are needed for the mismatched-action control.")
    with CaregiverEnv(condition="silent", model_path=args.scene_xml, images=False) as env:
        trials = [rollout(env, seed, "expert") for seed in range(args.seeds)]
        for seed, (success, actions) in enumerate(trials):
            replayed, _ = rollout(env, seed, "replay", actions)
            idle, _ = rollout(env, seed, "idle")
            donor = (seed + 1) % len(trials)
            mismatched, _ = rollout(env, seed, "replay", trials[donor][1])
            print(json.dumps(dict(seed=seed, steps=len(actions), expert=success,
                                  replay=replayed, idle=idle, donor_seed=donor,
                                  mismatched_actions=mismatched)), flush=True)


if __name__ == "__main__":
    main()

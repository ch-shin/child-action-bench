"""Test whether a policy using current RGB recenters the head after a block is moved."""

import argparse
import json
from pathlib import Path
import sys

import mujoco
import numpy as np
from childviewsim.development.env import CaregiverEnv

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "wan_reach"))
from make_pair import initial_state


def target_pixel(rgb):
    red, green, blue = rgb.transpose(2, 0, 1).astype(float)
    is_block = (red > 140) & (red > 1.9*green) & (red > 1.9*blue) & (red-green > 90)
    y, x = np.nonzero(is_block)
    return np.array([np.median(x), np.median(y)]) if len(x) >= 12 else None


def rollout(env, offset, prerecorded=None):
    initial_state(env)
    actions, errors = [], []
    for tick in range(100):
        if tick == 30:
            # External test intervention between observations, invisible to the controller.
            env.data.qpos[env.toy_qids[1]] += offset
            mujoco.mj_forward(env.model, env.data)
        rgb = env.render()
        center = target_pixel(rgb)
        action = np.zeros(9, dtype=np.float32)
        error = None
        if center is not None:
            delta = np.array([rgb.shape[1], rgb.shape[0]]) / 2 - center
            error = float(np.linalg.norm(delta))
            action[:2] = np.clip(delta * [.045, .012], -1, 1)
        if prerecorded is not None:
            action = prerecorded[tick]
        actions.append(action.copy())
        errors.append(error)
        env.step(action)
    if any(e is None for e in errors[-10:]):
        raise RuntimeError("The target was lost in the final measurement interval")
    return actions, dict(block_shift_m=offset, initial_error_px=errors[30],
                         final_ten_mean_error_px=float(np.mean(errors[-10:])),
                         lost_frames=errors.count(None))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scene", type=Path)
    p.add_argument("result", type=Path)
    args = p.parse_args()
    offsets = [-.045,.045]
    with CaregiverEnv(condition="silent", model_path=args.scene, images=False,
                      width=256, height=192) as env:
        feedback, replay, actions = [], [], {}
        for offset in offsets:
            actions[offset], row = rollout(env, offset)
            feedback.append(row)
        for offset in offsets:
            _, row = rollout(env, offset, actions[-offset])
            replay.append(row)
    result = dict(width=256, height=192, hz=20, intervention_tick=30,
                  policy="RGB centroid on native MuJoCo RGB, yaw and pitch commands",
                  feedback=feedback, opposite_branch_replay=replay)
    args.result.write_text(json.dumps(result, indent=2))
    assert all(r["final_ten_mean_error_px"] < 2 for r in feedback)
    assert all(r["final_ten_mean_error_px"] > 20 for r in replay)


if __name__ == "__main__":
    main()

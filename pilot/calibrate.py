"""Run development-set expert, replay, visibility and behavioral cloning checks."""

import argparse
import json
from collections import defaultdict
from contextlib import ExitStack

import gymnasium as gym
import torch
from torch import nn
from mani_skill.utils.structs.pose import Pose

from push import PushExpert

CAMERAS = ("base_camera", "low_camera")
INPUTS = ("state", "proprio", *CAMERAS)
HORIZON = 100


def make_env(obs_mode, renderer):
    return gym.make(
        "ChildViewPush-v0",
        obs_mode=obs_mode,
        sim_backend="cpu",
        render_backend=renderer,
        control_mode="pd_ee_delta_pos",
    )


def color_locations(rgb):
    """Image-space centers and visible flags for the blue block and red goal ring."""
    red, green, blue = rgb[0].float().unbind(dim=-1)
    masks = [
        (blue > red * 1.4) & (blue > green * 1.2),
        (red > green * 1.8) & (red > blue * 1.8),
    ]
    features = []
    for mask in masks:
        pixels = mask.nonzero()
        detection = red.new_zeros(3)
        if pixels.numel():
            detection[:2] = pixels.float().mean(dim=0) / red.new_tensor(mask.shape)
            detection[2] = 1
        features.append(detection)
    return torch.cat(features)


def inputs(obs, task, mode):
    robot = obs["agent"]
    proprio = [robot["qpos"][0], robot["qvel"][0], obs["extra"]["tcp_pose"][0, :3]]
    if mode == "state":
        spatial = torch.cat([task.obj.pose.p[0], task.goal_region.pose.p[0]])
    elif mode == "proprio":
        spatial = proprio[0].new_zeros(6)
    else:
        spatial = color_locations(obs["sensor_data"][mode]["rgb"])
    return torch.cat([*proprio, spatial.to(proprio[0].device)]).cpu()


def audit_visibility(obs, task, counts):
    # Simulator masks are used only to count visible pixels in each sensor.
    for camera in CAMERAS:
        mask = obs["sensor_data"][camera]["segmentation"]
        for name, actor in (("block", task.obj), ("goal", task.goal_region)):
            key = f"{camera}/{name}"
            counts[key].append(int((mask == actor.per_scene_id.item()).sum()))


def replay(env, seed, actions, reverse_goal=False):
    env.reset(seed=seed)
    task = env.unwrapped
    if reverse_goal:
        # Move only the collision-free goal marker to the opposite side of the block.
        pose = task.goal_region.pose
        position = pose.p.clone()
        position[:, :2] = 2 * task.obj.pose.p[:, :2] - position[:, :2]
        task.goal_region.set_pose(Pose.create_from_pq(position, pose.q))
    for action in actions:
        _, _, done, timeout, info = env.step(action)
        if done or timeout:
            break
    return info["success"].item()


def collect(env, replay_env, count):
    observations = defaultdict(list)
    actions = []
    successes = []
    replays = []
    reverse_successes = []
    visibility = defaultdict(list)
    for seed in range(count):
        obs, _ = env.reset(seed=seed)
        task = env.unwrapped
        expert = PushExpert(task)
        frames = defaultdict(list)
        episode = []
        for _ in range(HORIZON):
            for mode in INPUTS:
                frames[mode].append(inputs(obs, task, mode))
            audit_visibility(obs, task, visibility)
            action = expert.action(task)
            episode.append(action)
            obs, _, done, timeout, info = env.step(action)
            if done or timeout:
                break
        if not info["success"].item():
            continue
        successes.append(seed)

        # Execute only the saved actions on a fresh seeded reset. No state forcing.
        if not replay(replay_env, seed, episode):
            continue
        replays.append(seed)
        if replay(replay_env, seed, episode, reverse_goal=True):
            reverse_successes.append(seed)
        for mode in INPUTS:
            observations[mode].append(torch.stack(frames[mode]))
        actions.append(torch.stack(episode).cpu())
    print(json.dumps(dict(attempts=count, expert_successes=successes,
                          replay_successes=replays, reversed_goal_successes=reverse_successes)),
          flush=True)
    for name, pixels in visibility.items():
        print(json.dumps(dict(sensor_actor=name, frames=len(pixels),
                              invisible_frames=pixels.count(0),
                              median_visible_pixels=float(torch.tensor(pixels).median()))))
    return observations, actions


def fit(x, y, seed):
    torch.manual_seed(seed)
    mean = x.mean(0)
    scale = x.std(0).clamp_min(0.01)
    features = (x - mean) / scale
    offset = y.mean(0)
    action_scale = y.std(0).clamp_min(0.01)
    targets = (y - offset) / action_scale
    net = nn.Sequential(
        nn.Linear(x.shape[1], 128),
        nn.ReLU(),
        nn.Linear(128, 128),
        nn.ReLU(),
        nn.Linear(128, 4),
    )
    optimizer = torch.optim.Adam(net.parameters(), lr=0.001)
    for _ in range(1500):
        idx = torch.randint(len(x), (128,))
        loss = nn.functional.mse_loss(net(features[idx]), targets[idx])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    net.eval()

    def act(feature):
        return (net((feature - mean) / scale) * action_scale + offset).clamp(-1, 1)

    return act


@torch.inference_mode()
def evaluate(env, mode, policy, count):
    passed = []
    for seed in range(10000, 10000 + count):
        obs, _ = env.reset(seed=seed)
        for _ in range(HORIZON):
            action = policy(inputs(obs, env.unwrapped, mode))
            obs, _, done, timeout, info = env.step(action)
            if done or timeout:
                break
        if info["success"].item():
            passed.append(seed)
    return passed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budgets", nargs="+", type=int, default=[10, 50])
    parser.add_argument("--eval-episodes", type=int, default=20)
    parser.add_argument("--policy-seed", type=int, default=0)
    parser.add_argument("--render-backend", choices=["cpu", "gpu"], default="cpu")
    args = parser.parse_args()
    if min(args.budgets) < 1 or args.eval_episodes < 1 or max(args.budgets) >= 10000:
        parser.error("Use positive budgets below the evaluation seed range and a positive episode count.")
    with ExitStack() as stack:
        state_env = stack.enter_context(make_env("state_dict", args.render_backend))
        camera_env = stack.enter_context(make_env("rgb+segmentation", args.render_backend))
        xs, ys = collect(camera_env, state_env, max(args.budgets))
        for budget in args.budgets:
            if len(ys) < budget:
                print(f"Only {len(ys)} valid demos for budget {budget}.")
                continue
            for mode in INPUTS:
                policy = fit(torch.cat(xs[mode][:budget]), torch.cat(ys[:budget]), args.policy_seed)
                env = camera_env if mode in CAMERAS else state_env
                passed = evaluate(env, mode, policy, args.eval_episodes)
                print(json.dumps(dict(demos=budget, observation=mode, policy_seed=args.policy_seed,
                                      evaluation_episodes=args.eval_episodes, successes=len(passed),
                                      successful_seeds=passed)), flush=True)


if __name__ == "__main__":
    main()

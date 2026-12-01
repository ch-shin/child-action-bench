"""Fit a frozen-encoder behavior-cloning policy and evaluate it through native Unreal steps."""

import argparse
import hashlib
import json
import math
import os
from collections import deque
from contextlib import nullcontext
from pathlib import Path
from tempfile import NamedTemporaryFile
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from ..benchmark.policy import Features, MODES, REVISIONS
from ..benchmark.collect import policy_frame
from .catalog import (
    CORE,
    SKILLS,
    ASSETS,
    ROUTES,
    eligible_categories,
    resolve,
    scenario_ids,
)
from .demonstrations import cue_frame, privileged
from .environment import ChildPlay

NONVISUAL = ("blind", "state")
BUDGETS = (5, 10, 25, 50, 100)
DEFAULT_UPDATES = 1600
ACTION_HEAD = dict(
    chunk_size=4,
    exec_steps=2,
    history=1,
    body_encoding="aligned",
    action_support="demo",
)
PROPRIO_SIZE = 12
STATE_SIZE = 21
PROPRIO_SCALE = np.array(
    [35.0, 20.0, 20.0, 35.0, 20.0, 20.0, 90.0, 90.0, 90.0, 6.0, 32.0, 65.0],
    np.float32,
)
LEARNING_RATE = 1e-3
MIN_LEARNING_RATE = 1e-4
WEIGHT_DECAY = 2e-4
BATCH_SIZE = 96
STARTS = {
    "novel_start": 100000,
    "instance_test": 110000,
    "family_test": 115000,
    "category_test": 120000,
    "layout_test": 130000,
}
ACTION_SCALE = np.array([1.8] * 3 + [12.0] * 3 + [1.0, 1.0, 1.0], np.float32)


def cue_prototype(cue):
    return cue[:, :, 2:6, 2:6].mean((2, 3))


def cue_similarity(view, prototype):
    return (
        F.normalize(view, dim=1, eps=1e-6)
        * F.normalize(prototype, dim=1, eps=1e-6)[:, :, None, None]
    ).sum(dim=1, keepdim=True)


class ActionHead(nn.Module):
    def __init__(
        self,
        mode,
        actions,
        *,
        chunk_size=ACTION_HEAD["chunk_size"],
        exec_steps=ACTION_HEAD["exec_steps"],
        history=ACTION_HEAD["history"],
        body_encoding=ACTION_HEAD["body_encoding"],
        action_support=ACTION_HEAD["action_support"],
        legacy_visual=False,
    ):
        super().__init__()
        if not 1 <= exec_steps <= chunk_size or history < 1:
            raise ValueError("require 1 <= exec_steps <= chunk_size and history >= 1")
        self.chunk_size = chunk_size
        self.exec_steps = exec_steps
        self.history = history
        self.actions = actions
        self.body_encoding = body_encoding
        self.action_support = action_support
        visual = mode not in NONVISUAL
        self.project = (
            nn.Sequential(nn.Conv2d(3 if mode == "rgb" else 768, 16, 1), nn.GELU())
            if visual
            else None
        )
        n = (PROPRIO_SIZE + actions) * history + (STATE_SIZE if mode == "state" else 0)
        if action_support == "demo":
            self.register_buffer("action_min", torch.zeros(actions))
            self.register_buffer("action_max", torch.zeros(actions))
        self.legacy_visual = legacy_visual
        if visual and not legacy_visual:
            self.log_temperature = nn.Parameter(torch.tensor(10.0).log())
            axis = torch.linspace(-1.0, 1.0, 8)
            y, x = torch.meshgrid(axis, axis, indexing="ij")
            self.register_buffer(
                "cue_grid",
                torch.stack((x.flatten(), y.flatten()), dim=1),
                persistent=False,
            )
            n += 16 * 8 * 8 + 2 * (8 * 8 + 2) + 1
        elif visual:
            n += 16 * 8 * 8 + 16
        self.net = nn.Sequential(
            nn.Linear(n, 256),
            nn.LayerNorm(256),
            nn.GELU(),
            nn.Linear(256, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Linear(128, chunk_size * actions),
        )

    def forward(self, body, view=None, cue=None):
        if self.project is not None:
            view_proj = self.project(view)
            cue_proj = self.project(cue)
            if self.legacy_visual:
                body = torch.cat(
                    (body, view_proj.flatten(1), cue_proj.mean((2, 3))), dim=1
                )
            else:
                cue_proj = cue_prototype(cue_proj)
                raw_sim = cue_similarity(view, cue_prototype(cue)).flatten(1)
                learned_sim = cue_similarity(view_proj, cue_proj).flatten(1)
                temperature = self.log_temperature.clamp(max=math.log(100.0)).exp()
                attn = (raw_sim * temperature).softmax(dim=1)
                cue_xy = attn @ self.cue_grid
                cue_peak = raw_sim.amax(dim=1, keepdim=True)
                learned_xy = (learned_sim * temperature).softmax(dim=1) @ self.cue_grid
                gated = view_proj * cue_proj[:, :, None, None].sigmoid()
                body = torch.cat(
                    (
                        body,
                        gated.flatten(1),
                        cue_xy,
                        cue_peak,
                        raw_sim,
                        learned_xy,
                        learned_sim,
                    ),
                    dim=1,
                )
        return self.net(body).reshape(-1, self.chunk_size, self.actions)


def body_input(mode, proprio, state, prev_action, *, encoding="scaled"):
    p = np.asarray(proprio, dtype=np.float32) / PROPRIO_SCALE
    p = np.concatenate((p, prev_action), axis=-1)
    if mode == "state":
        scale = np.array(
            [
                35.0,
                20.0,
                10.0,
                90.0,
                90.0,
                90.0,
                35.0,
                20.0,
                10.0,
                35.0,
                20.0,
                10.0,
                120.0,
                30.0,
                20.0,
                90.0,
                1.0,
                90.0,
                90.0,
                90.0,
                1.0,
            ],
            np.float32,
        )
        if np.shape(state)[-1] != STATE_SIZE:
            raise ValueError(
                "State controls must be recollected with lid rotation and lifted"
            )
        state = np.asarray(state, np.float32)
        if encoding == "aligned":
            # Express object and foil relative to the commanded hand position,
            # and the goal relative to the object, using the same 21 values.
            q = state.copy()
            anchor = np.asarray(proprio, np.float32)[..., 3:6] + state[..., 12:15]
            q[..., :3] -= anchor
            q[..., 6:9] -= state[..., :3]
            q[..., 9:12] -= anchor
            state = q
            scale[:3] = scale[6:9] = scale[9:12] = 10.0
        return np.concatenate((p, state / scale), axis=-1)
    return p


def add_head_arguments(parser):
    for key in ("chunk_size", "exec_steps", "history"):
        parser.add_argument(
            "--" + key.replace("_", "-"), type=int, default=ACTION_HEAD[key]
        )
    parser.add_argument(
        "--body-encoding",
        choices=("scaled", "aligned"),
        default=ACTION_HEAD["body_encoding"],
    )
    parser.add_argument(
        "--action-support",
        choices=("native", "demo"),
        default=ACTION_HEAD["action_support"],
    )


def checkpoint_head(metadata):
    if "action_head" not in metadata:
        raise ValueError("This policy predates action chunking. Fit a new ActionHead.")
    config = {
        "body_encoding": "scaled",
        "action_support": "native",
        **metadata["action_head"],
    }
    if (
        config["body_encoding"] not in ("scaled", "aligned")
        or config.get("translation", "delta") != "delta"
        or config.get("motion_gain", 1.0) != 1
    ):
        raise ValueError("This experimental checkpoint uses a different rollout head.")
    return {key: config[key] for key in ACTION_HEAD}


def select(demos, scenarios, budget, *, balance_assets=False):
    pools = [
        sorted((demos / sc).glob("*/episode.json"), key=lambda p: int(p.parent.name))
        for sc in scenarios
    ]
    if balance_assets:
        for pool in pools:
            ranks = {}

            def asset_rank(path):
                asset = json.loads(path.read_text())["asset"]
                rank = ranks.get(asset, 0)
                ranks[asset] = rank + 1
                return rank, asset

            pool.sort(key=asset_rank)
    selected = []
    for i in range(budget):
        group = i % len(pools)
        idx = i // len(pools)
        if len(pools[group]) <= idx:
            raise ValueError(
                f"Insufficient paired demonstrations for {scenarios[group]}"
            )
        selected.append(pools[group][idx].parent)
    return selected


def cached(path, view, features, mode, root):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    key = root / mode / REVISIONS.get(mode, "rgb") / digest
    key.mkdir(exist_ok=True, parents=True)

    def build(data, name):
        dest = key / (name + ".npy")
        if not dest.is_file():
            frames = data[name]
            if name == "cue":
                frames = frames[None]
            values = (
                torch.cat(
                    [
                        features(frames[i : i + 16]).cpu()
                        for i in range(0, len(frames), 16)
                    ]
                )
                .half()
                .numpy()
            )
            with NamedTemporaryFile(dir=key, delete=False) as f:
                np.save(f, values)
                temp = Path(f.name)
            os.replace(temp, dest)
        return np.load(dest, mmap_mode="r")

    with np.load(path) as data:
        scene = build(data, view)
        cue = build(data, "cue")
    return scene, cue


def tensor(a, device):
    return torch.as_tensor(np.asarray(a), dtype=torch.float32, device=device)


def train(a, *, features=None):
    scenarios = a.scenarios or [s + "/" + a.skill for s in CORE]
    if len(set(scenarios)) != len(scenarios) or any(
        s.rsplit("/", 1)[1] != a.skill for s in scenarios
    ):
        raise ValueError("choose unique scenarios of the requested skill")
    n = 9 if scenarios[0].split("/")[0] in ("crawl", "walk") else 7
    if any((s.split("/")[0] in ("crawl", "walk")) != (n == 9) for s in scenarios):
        raise ValueError("route and stationary policies have different action spaces")
    paths = select(
        a.demos, scenarios, a.budget, balance_assets=getattr(a, "balance_assets", False)
    )
    device = a.device
    updates = getattr(a, "updates", DEFAULT_UPDATES)
    if updates < 1:
        raise ValueError("updates must be positive")
    torch.manual_seed(a.seed)
    rng = np.random.default_rng(a.seed)
    feats = features if features is not None else Features(a.mode, device)
    config = {name: getattr(a, name, default) for name, default in ACTION_HEAD.items()}
    head = ActionHead(a.mode, n, **config).to(device)
    episodes = []
    manifest = []
    body_width = PROPRIO_SIZE + n
    for path in paths:
        with np.load(path / "controls.npz") as c:
            commands = c["action"] / ACTION_SCALE[:n]
            prev = np.vstack((np.zeros((1, n), np.float32), commands[:-1]))
            body = body_input(
                a.mode,
                c["proprio"],
                c["state"] if a.mode == "state" else None,
                prev,
                encoding=head.body_encoding,
            )
        if head.history > 1:
            padded = np.pad(body[:, :body_width], ((head.history - 1, 0), (0, 0)))
            history = [padded[i : i + len(body)] for i in range(head.history)]
            body = np.concatenate((*history, body[:, body_width:]), axis=-1)
        indices = np.arange(len(commands))[:, None] + np.arange(head.chunk_size)
        chunks = commands[np.minimum(indices, len(commands) - 1)]
        pixels = cue = None
        if a.mode not in NONVISUAL:
            pixels, cue = cached(
                path / f"{a.room}-{a.finish}.npz",
                a.view,
                feats,
                a.mode,
                a.cache,
            )
        episodes.append((body, chunks, pixels, cue))
        manifest.append(json.loads((path / "episode.json").read_text()))
    if head.action_support == "demo":
        commands = np.concatenate([episode[1][:, 0] for episode in episodes])
        head.action_min.copy_(tensor(commands.min(axis=0), device))
        head.action_max.copy_(tensor(commands.max(axis=0), device))
    steps = np.cumsum([len(e[0]) for e in episodes])
    offset = np.r_[0, steps[:-1]]
    opt = torch.optim.AdamW(
        head.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY
    )
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(
        opt, T_max=max(1, updates - 1), eta_min=MIN_LEARNING_RATE
    )
    for _ in range(updates):
        ids = rng.integers(steps[-1], size=BATCH_SIZE)
        which = np.searchsorted(steps, ids, side="right")
        items = [(episodes[i], int(j - offset[i])) for i, j in zip(which, ids)]
        body = tensor(np.stack([e[0][j] for e, j in items]), device)
        target = tensor(np.stack([e[1][j] for e, j in items]), device)
        views = cues = None
        if a.mode not in NONVISUAL:
            views = tensor(np.stack([e[2][j] for e, j in items]), device)
            cues = tensor(np.stack([e[3][0] for e, j in items]), device)
        opt.zero_grad()
        loss = nn.functional.mse_loss(head(body, views, cues), target)
        loss.backward()
        opt.step()
        schedule.step()
    data = {
        k: getattr(a, k)
        for k in ("mode", "room", "finish", "view", "skill", "seed", "budget")
    }
    data.update(
        encoder_revision=REVISIONS.get(a.mode),
        updates=updates,
        action_head=config,
        actions=n,
        scenarios=scenarios,
        demos=manifest,
        weights=head.cpu().state_dict(),
    )
    a.model.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=a.model.parent, delete=False) as out:
        temp = Path(out.name)
        try:
            torch.save(data, out)
            out.flush()
            os.fsync(out.fileno())
            os.link(temp, a.model)
        finally:
            temp.unlink(missing_ok=True)


def evaluation_starts(scenario, split, count, eligible=None):
    if not 0 < count <= 5000:
        raise ValueError("count must fit the 5,000-seed evaluation band")
    if eligible is not None and not any(key[0] == scenario for key in eligible):
        raise ValueError(f"No qualified assets for {scenario} in the supplied split")
    selected = []
    for seed in range(STARTS[split], STARTS[split] + 5000):
        target = resolve(scenario, seed, split=split)["asset"]
        if eligible is not None and (scenario, target) not in eligible:
            continue
        selected.append((seed, target))
        if len(selected) == count:
            return selected
    raise ValueError(f"{scenario} has too few eligible starts in {split}")


@torch.inference_mode()
def evaluate(a, *, features=None, world=None):
    ck = torch.load(a.model, map_location="cpu", weights_only=True)
    mode = ck["mode"]
    device = a.device
    vis = mode not in NONVISUAL
    config = checkpoint_head(ck)
    head = ActionHead(
        mode,
        ck["actions"],
        legacy_visual=vis and "log_temperature" not in ck["weights"],
        **config,
    ).to(device)
    head.load_state_dict(ck["weights"])
    head.eval()
    limits = (
        (head.action_min.cpu().numpy(), head.action_max.cpu().numpy())
        if head.action_support == "demo"
        else None
    )
    feats = features if features is not None else Features(mode, device)
    view = ck["view"] if vis else "none"
    swap_cue = getattr(a, "swap_cue", False)
    if swap_cue and ck["skill"] not in ("reach", "lift"):
        raise ValueError("--swap-cue requires reach or lift")
    a.output.parent.mkdir(exist_ok=True, parents=True)
    eligible = (
        {
            (r["scenario"], r["asset"])
            for r in json.loads(a.eligibility.read_text())["pairs"]
            if r["expert_gate"]
        }
        if a.eligibility
        else set()
    )
    simulator = nullcontext(world) if world is not None else ChildPlay(render=vis)
    with simulator as world, a.output.open("x") as log:
        for sc in ck["scenarios"]:
            situation, skill = sc.split("/")
            if not eligible_categories(
                ROUTES.get(situation, situation), skill, a.split
            ):
                continue
            for seed, _ in evaluation_starts(
                sc, a.split, a.count, eligible if a.eligibility else None
            ):
                obs = world.reset(
                    sc,
                    seed,
                    view,
                    split=a.split,
                    room=ck["room"],
                    finish=ck["finish"],
                    swap_cue=swap_cue,
                )
                cue = feats(cue_frame(obs["goal_rgb"])[None]) if vis else None
                initial = obs
                target = world.spec["asset"]
                start = {
                    key: world.audit[key]
                    for key in (
                        "object",
                        "object_rotation",
                        "foil_position",
                        "foil_rotation",
                        "hand_state",
                    )
                }
                if vis:
                    start["frame_sha256"] = hashlib.sha256(
                        obs[view].tobytes()
                    ).hexdigest()
                start["cue_sha256"] = hashlib.sha256(
                    obs["goal_rgb"].tobytes()
                ).hexdigest()
                body_width = PROPRIO_SIZE + head.actions
                prev = np.zeros(head.actions, np.float32)
                history = deque(
                    [np.zeros(body_width, np.float32)] * head.history,
                    maxlen=head.history,
                )
                scale = ACTION_SCALE[: head.actions]
                while not world.ended:
                    pixels = (
                        feats(
                            policy_frame((initial if a.initial_frame else obs)[view])[
                                None
                            ]
                        )
                        if vis
                        else None
                    )
                    body = body_input(
                        mode,
                        obs["proprio"],
                        privileged(world.audit) if mode == "state" else None,
                        prev,
                        encoding=head.body_encoding,
                    )
                    history.append(body[:body_width])
                    inputs = np.concatenate((*history, body[body_width:]))
                    chunk = (
                        head(tensor(inputs[None], device), pixels, cue)[0].cpu().numpy()
                    )
                    if limits is not None:
                        chunk = np.clip(chunk, *limits)
                    for i, action in enumerate(chunk[: head.exec_steps]):
                        if i and head.history > 1:
                            history.append(
                                body_input("blind", obs["proprio"], None, prev)
                            )
                        obs, *_ = world.step(action * scale)
                        prev = action
                        if world.ended:
                            break
                row = {
                    k: ck[k]
                    for k in ("mode", "skill", "room", "finish", "view", "budget")
                }
                row.update(
                    scenario=sc,
                    reset=seed,
                    policy_seed=ck["seed"],
                    split=a.split,
                    asset=target,
                    foil=world.spec["foil"],
                    target_slot=world.spec["slot"],
                    category=ASSETS[target]["category"],
                    lineage=ASSETS[target]["lineage"],
                    initial_frame=a.initial_frame,
                    swap_cue=swap_cue,
                    updates=ck.get("updates", DEFAULT_UPDATES),
                    action_head=config,
                    start=start,
                    success=int(world.audit["success"]),
                    wrong_target=int(world.audit["wrong_target"]),
                    decisions=world.audit["step"],
                )
                log.write(json.dumps(row) + "\n")
                log.flush()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="command", required=True)
    tr = subs.add_parser("fit")
    tr.add_argument("demos", type=Path)
    tr.add_argument("model", type=Path)
    tr.add_argument("--cache", type=Path, required=True)
    tr.add_argument("--mode", choices=MODES, required=True)
    tr.add_argument("--skill", choices=SKILLS, required=True)
    tr.add_argument("--view", choices=["head", "fixed"], required=True)
    tr.add_argument("--room", choices=["plain", "playroom"], required=True)
    tr.add_argument("--finish", choices=["neutral", "familiar"], required=True)
    tr.add_argument("--budget", type=int, choices=BUDGETS, default=10)
    tr.add_argument("--seed", type=int, default=0)
    tr.add_argument("--updates", type=int, default=DEFAULT_UPDATES)
    tr.add_argument("--balance-assets", action="store_true")
    add_head_arguments(tr)
    tr.add_argument("--scenarios", nargs="+", choices=list(scenario_ids()))
    ev = subs.add_parser("rollout")
    ev.add_argument("model", type=Path)
    ev.add_argument("output", type=Path)
    ev.add_argument("--split", choices=list(STARTS), required=True)
    ev.add_argument("--count", type=int, default=100)
    ev.add_argument(
        "--eligibility",
        type=Path,
        help="per-asset qualification summary for the evaluation split",
    )
    ev.add_argument("--initial-frame", action="store_true")
    ev.add_argument("--swap-cue", action="store_true")
    for sub in (tr, ev):
        sub.add_argument("--device", default="cuda")
    a = p.parse_args()
    (train if a.command == "fit" else evaluate)(a)


if __name__ == "__main__":
    main()

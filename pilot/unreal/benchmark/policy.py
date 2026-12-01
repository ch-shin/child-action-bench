"""Frozen spatial features, a common behavioral-cloning head, and privileged/blind controls."""

import argparse
import fcntl
from contextlib import ExitStack
import json
import sys
import hashlib
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

if __package__:
    from .collect import policy_frame, state_input
    from .environment import ChildReach
else:
    from collect import policy_frame, state_input
    from environment import ChildReach

MODES = ("state", "blind", "rgb", "babyview", "random", "web-dinov3", "web-dinov2")
DEFAULT_BABY = "mcxfrank/babyview-dino-vitb16"
REVISIONS = {
    "web-dinov3": "5931719e67bbdb9737e363e781fb0c67687896bc",
    "babyview": "48d3c73ccaedcc4d63d3ec5945197994459fd211",
    "random": "48d3c73ccaedcc4d63d3ec5945197994459fd211",
    "web-dinov2": "f9e44c814b77203eaa57a6bdbbd535f21ede1415",
}


class Features:
    def __init__(self, mode, device):
        self.mode, self.device = mode, device
        self.model = None
        if mode in ("state", "blind", "rgb"):
            return
        from transformers import AutoConfig, AutoModel
        from huggingface_hub import snapshot_download

        repo = {
            "babyview": DEFAULT_BABY,
            "random": DEFAULT_BABY,
            "web-dinov3": "facebook/dinov3-vitb16-pretrain-lvd1689m",
            "web-dinov2": "facebook/dinov2-base",
        }[mode]
        snapshot = snapshot_download(
            repo, revision=REVISIONS.get(mode), local_files_only=True
        )
        opts = dict(local_files_only=True)
        if mode == "random":
            with torch.random.fork_rng(devices=[]):
                torch.manual_seed(191)
                self.model = AutoModel.from_config(
                    AutoConfig.from_pretrained(snapshot, **opts)
                )
        else:
            self.model = AutoModel.from_pretrained(snapshot, **opts)
        self.model.to(device).eval().requires_grad_(False)

    @torch.inference_mode()
    def __call__(self, frames):
        x = (
            torch.as_tensor(np.asarray(frames).copy(), device=self.device)
            .permute(0, 3, 1, 2)
            .float()
            / 255.0
        )
        mean = x.new_tensor([0.485, 0.456, 0.406])[None, :, None, None]
        std = x.new_tensor([0.229, 0.224, 0.225])[None, :, None, None]
        x = F.pad((x - mean) / std, (0, 0, 28, 28))
        if self.mode == "rgb":
            return F.adaptive_avg_pool2d(x, (8, 8))
        out = self.model(pixel_values=x).last_hidden_state
        n = 224 // self.model.config.patch_size
        patch = out[:, -n * n :, :].transpose(1, 2).reshape(len(x), -1, n, n)
        return F.adaptive_avg_pool2d(patch, (8, 8))


def body_features(proprio, state=None):
    p = np.asarray(proprio, np.float32)
    center = np.array([24, 7, 7, 24, 7, 7, 0, 0, 0], np.float32)
    scale = np.array([8, 8, 6, 8, 8, 6, 24, 24, 24], np.float32)
    body = (p - center) / scale
    if state is None:
        return body
    q = (state - np.array([24, 7, 2, 24, 7, 0], np.float32)) / np.array(
        [8, 8, 3, 8, 8, 3], np.float32
    )
    return np.concatenate([body, q], axis=-1)


class Head(nn.Module):
    def __init__(self, mode):
        super().__init__()
        visual = mode not in ("blind", "state")
        self.readout = (
            nn.Sequential(nn.Conv2d(3 if mode == "rgb" else 768, 16, 1), nn.GELU())
            if visual
            else None
        )
        size = (15 if mode == "state" else 9) + (16 * 8 * 8 if visual else 0)
        self.net = nn.Sequential(
            nn.Linear(size, 128),
            nn.LayerNorm(128),
            nn.GELU(),
            nn.Linear(128, 96),
            nn.GELU(),
            nn.Linear(96, 3),
        )

    def forward(self, body, vision=None):
        if self.readout is not None:
            body = torch.cat([body, self.readout(vision).flatten(1)], dim=1)
        return self.net(body)


def tensor(x, device):
    return torch.as_tensor(x, dtype=torch.float32, device=device)


def prepare_bank(demo_dir, cache, mode, view, features, device):
    ids = []
    bodies = []
    actions = []
    pixels = []
    lengths = []
    for path in sorted(demo_dir.glob("*.npz")):
        with np.load(path) as data:
            ids.append(int(data["seed"]))
            bodies.append(
                body_features(
                    data["proprio"], data["state"] if mode == "state" else None
                )
            )
            actions.append(data["action"])
            lengths.append(len(data["action"]))
            if mode not in ("blind", "state"):
                dest = (
                    cache
                    / mode
                    / demo_dir.parent.name
                    / demo_dir.name
                    / view
                    / (path.stem + ".npy")
                )
                if not dest.is_file():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    imgs = data[view]
                    feats = torch.cat(
                        [
                            features(imgs[i : i + 16]).cpu()
                            for i in range(0, len(imgs), 16)
                        ]
                    )
                    tmp = dest.with_suffix(".tmp")
                    with tmp.open("wb") as f:
                        np.save(f, feats.half().numpy())
                    tmp.replace(dest)
                pixels.append(np.load(dest))
    if not ids:
        raise RuntimeError(f"No demonstrations in {demo_dir}")
    return (
        ids,
        np.cumsum(lengths),
        tensor(np.concatenate(bodies), device),
        tensor(np.concatenate(actions), device),
        torch.as_tensor(np.concatenate(pixels), device=device) if pixels else None,
    )


def train(args):
    device = args.device
    cache = args.output / "feature-cache"
    features = Features(args.mode, device)
    for task in args.tasks:
        for finish in args.finishes:
            for view in args.views:
                bank = prepare_bank(
                    args.demos / task / finish, cache, args.mode, view, features, device
                )
                ids, ends, body, action, vision = bank
                for budget in args.budgets:
                    if len(ids) < budget:
                        raise RuntimeError(f"Only {len(ids)} accepted demonstrations")
                    for seed in args.seeds:
                        path = (
                            args.output
                            / args.mode
                            / task
                            / finish
                            / view
                            / f"demo{budget}_seed{seed}.pt"
                        )
                        if path.exists():
                            continue
                        torch.manual_seed(seed)
                        head = Head(args.mode).to(device)
                        opt = torch.optim.AdamW(
                            head.parameters(), lr=8e-4, weight_decay=2e-4
                        )
                        generator = np.random.default_rng(seed)
                        starts = np.r_[0, ends[:-1]]
                        for step in range(args.updates):
                            # Sample whole episodes uniformly, then a frame from each selected episode.
                            chosen = generator.integers(budget, size=96)
                            idx = torch.as_tensor(
                                generator.integers(starts[chosen], ends[chosen]),
                                device=device,
                            )
                            pred = head(
                                body[idx],
                                vision[idx].float() if vision is not None else None,
                            )
                            loss = F.mse_loss(pred, action[idx])
                            opt.zero_grad(set_to_none=True)
                            loss.backward()
                            opt.step()
                        path.parent.mkdir(parents=True, exist_ok=True)
                        tmp = path.with_suffix(".tmp")
                        torch.save(
                            {
                                "mode": args.mode,
                                "task": task,
                                "finish": finish,
                                "view": view,
                                "budget": budget,
                                "train_seed": seed,
                                "demo_ids": ids[:budget],
                                "updates": args.updates,
                                "loss": float(loss.detach()),
                                "weights": head.cpu().state_dict(),
                            },
                            tmp,
                        )
                        tmp.replace(path)
                print(args.mode, task, finish, view, "trained", flush=True)


@torch.inference_mode()
def evaluate(args):
    models = sorted(args.models.glob("*.pt")) if args.models.is_dir() else [args.models]
    if not models:
        models = sorted(args.models.rglob("*.pt"))
    if not models:
        raise RuntimeError("No policy files selected")
    rank, workers = args.shard
    if not 0 <= rank < workers:
        raise ValueError("Invalid evaluation shard")
    models = models[rank::workers]
    if not models:
        return
    modes = {p.parts[-5] for p in models}
    render = bool(modes - {"state", "blind"})
    if args.test_finish and args.asset == "cube":
        raise ValueError("--test-finish requires a scanned asset")
    args.output.mkdir(parents=True, exist_ok=True)
    feature_cache = {}
    protocol = Path(__file__).with_name("protocol.json")
    protocol_sha = hashlib.sha256(protocol.read_bytes()).hexdigest()
    with ExitStack() as resources:
        env = None
        for path in models:
            info = torch.load(path, weights_only=True, map_location="cpu")
            mode = info["mode"]
            task, finish, view = info["task"], info["finish"], info["view"]
            if (args.train_seeds and info["train_seed"] not in args.train_seeds) or (
                args.budgets and info["budget"] not in args.budgets
            ):
                continue
            if (args.views and view not in args.views) or (
                args.tasks and task not in args.tasks
            ):
                continue
            suffix = "" if args.asset == "cube" else "_" + args.asset
            if args.test_finish == "neutral":
                suffix += "_neutral"
            if args.shift:
                suffix += f"_shift{args.shift:+d}"
            if args.observations != "live":
                suffix += "_" + args.observations
            dst = (
                args.output
                / mode
                / task
                / finish
                / view
                / (path.stem + f"_start{args.start}_n{args.count}{suffix}.json")
            )
            lock_path = (
                args.output
                / ".locks"
                / dst.relative_to(args.output).with_suffix(".lock")
            )
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            with lock_path.open("a") as lock:
                # POSIX record locks coordinate workers across GPFS nodes.
                fcntl.lockf(lock, fcntl.LOCK_EX)
                if env is None and not dst.is_file():
                    env = resources.enter_context(ChildReach(render=render))
                score_checkpoint(
                    env, args, path, info, dst, protocol_sha, feature_cache
                )


def score_checkpoint(env, args, path, info, dst, protocol_sha, feature_cache):
    mode, task, finish, view = (info[key] for key in ("mode", "task", "finish", "view"))
    model_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if dst.is_file():
        saved = json.loads(dst.read_text())
        if (
            saved.get("model_sha256") != model_sha
            or saved.get("protocol_sha256") != protocol_sha
        ):
            raise RuntimeError(
                f"Model or protocol changed for {dst}. Choose a fresh results directory."
            )
        episodes = saved["episodes"]
        if [row["seed"] for row in episodes] != list(
            range(args.start, args.start + args.count)
        ) or saved["successes"] != sum(row["success"] for row in episodes):
            raise RuntimeError(f"Incomplete published score in {dst}")
        journal = dst.with_suffix(".partial")
        if journal.exists():
            # Older distributed runs could leave an extra journal after a complete score.
            for line in journal.read_bytes().splitlines(keepends=True):
                if not line.endswith(b"\n"):
                    continue
                extra = json.loads(line)
                i = extra["seed"] - args.start
                if (
                    not 0 <= i < len(episodes)
                    or extra.pop("model_sha256") != model_sha
                    or extra.pop("protocol_sha256") != protocol_sha
                    or extra != episodes[i]
                ):
                    raise RuntimeError(
                        f"Journal conflicts with completed scores in {dst}"
                    )
            journal.unlink()
        return
    if mode not in feature_cache:
        feature_cache.clear()
        feature_cache[mode] = Features(mode, args.device)
    features = feature_cache[mode]
    head = Head(mode).to(args.device).eval()
    head.load_state_dict(info["weights"])
    dst.parent.mkdir(parents=True, exist_ok=True)
    journal = dst.with_suffix(".partial")
    episodes = []
    if journal.is_file():
        # A preemption can interrupt the final append. Only newline-terminated records are committed.
        with journal.open("r+b") as handle:
            payload = handle.read()
            committed = payload.rfind(b"\n") + 1
            if committed != len(payload):
                handle.truncate(committed)
        for line in payload[:committed].decode("utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if (
                item.pop("model_sha256") != model_sha
                or item.pop("protocol_sha256") != protocol_sha
                or item["seed"] != args.start + len(episodes)
            ):
                raise RuntimeError(f"Unexpected rollout in {journal}")
            episodes.append(item)
    for seed in range(args.start + len(episodes), args.start + args.count):
        vis = mode not in ("state", "blind")
        obs = env.reset(
            seed,
            task,
            finish if args.asset == "cube" else (args.test_finish or "photo"),
            view if vis else "none",
            args.asset,
            args.shift,
        )
        first_vision = (
            features(policy_frame(obs[view])[None])
            if vis and args.observations == "initial"
            else None
        )
        while not env.ended:
            body = body_features(
                obs["proprio"],
                state_input(env.audit) if mode == "state" else None,
            )
            vision = first_vision
            if vis and args.observations == "live":
                vision = features(policy_frame(obs[view])[None])
            action = head(tensor(body[None], args.device), vision)[0].cpu().numpy()
            obs, _, _, _ = env.step(action)
        episodes.append(
            {
                "seed": seed,
                "success": env.audit["success"],
                "steps": env.audit["step"],
                "index_hits": env.audit["index_hits"],
                "other_hits": env.audit["other_hits"],
            }
        )
        with journal.open("a") as progress:
            progress.write(
                json.dumps(
                    dict(
                        episodes[-1],
                        model_sha256=model_sha,
                        protocol_sha256=protocol_sha,
                    )
                )
                + "\n"
            )
    result = {
        "mode": mode,
        "task": task,
        "finish": finish,
        "view": view,
        "asset": args.asset,
        "budget": info["budget"],
        "train_seed": info["train_seed"],
        "successes": sum(r["success"] for r in episodes),
        "episodes": episodes,
        "model_sha256": model_sha,
        "protocol_sha256": protocol_sha,
        "shift": args.shift,
        "test_finish": finish
        if args.asset == "cube"
        else (args.test_finish or "photo"),
        "observations": args.observations,
        "device": torch.cuda.get_device_name(args.device)
        if torch.device(args.device).type == "cuda"
        else "CPU",
        "torch_version": str(torch.__version__),
    }
    tmp = dst.with_suffix(".tmp")
    tmp.write_text(json.dumps(result))
    tmp.replace(dst)
    journal.unlink(missing_ok=True)
    print(
        mode,
        task,
        finish,
        view,
        path.stem,
        result["successes"],
        "/",
        len(episodes),
        flush=True,
        file=sys.stderr,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest="operation", required=True)
    tr = cmds.add_parser("train")
    tr.add_argument("demos", type=Path)
    tr.add_argument("output", type=Path)
    tr.add_argument("--mode", choices=MODES, required=True)
    tr.add_argument("--tasks", nargs="+", default=["reach", "push"])
    tr.add_argument("--finishes", nargs="+", default=["plain", "toy"])
    tr.add_argument("--views", nargs="+", default=["head", "fixed"])
    tr.add_argument("--budgets", nargs="+", type=int, default=[10, 50])
    tr.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    tr.add_argument("--updates", type=int, default=400)
    ev = cmds.add_parser("eval")
    ev.add_argument("models", type=Path)
    ev.add_argument("output", type=Path)
    ev.add_argument("--start", type=int, default=100000)
    ev.add_argument("--count", type=int, default=100)
    ev.add_argument("--asset", default="cube")
    ev.add_argument("--test-finish", choices=["photo", "neutral"])
    ev.add_argument("--shift", type=int, choices=[-1, 0, 1], default=0)
    ev.add_argument("--observations", choices=["live", "initial"], default="live")
    ev.add_argument("--train-seeds", type=int, nargs="+")
    ev.add_argument("--budgets", type=int, nargs="+")
    ev.add_argument("--views", nargs="+")
    ev.add_argument("--tasks", nargs="+")
    ev.add_argument(
        "--shard", type=int, nargs=2, default=[0, 1], metavar=("INDEX", "COUNT")
    )
    for sub in (tr, ev):
        sub.add_argument("--device", default="cpu")
        sub.add_argument("--threads", type=int, default=1)
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    if args.operation == "train":
        train(args)
    else:
        evaluate(args)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Standard 1-layer Cross-Attention Attentive Probe over frozen ViT patch tokens for ChildPlay v3.

Convention anchors (see RESEARCH_LEDGER.md):
- Attentive Probing: V-JEPA (Bardes et al., 2024) & Hu et al. (ICML 2023).
- Action Chunking: ACT (Zhao et al., RSS 2023; chunk_size=4, exec_steps=2).
- Controls & Protocol: VC-1 / CortexBench (Majumdar et al., NeurIPS 2023) & ChildPlay v3 protocol.

Every visual backbone uses its exact native image normalization and outputs a matched 14x14 (196)
grid of 768-D patch tokens passed through parameter-free LayerNorm into an identical 1-layer
Multi-Head Cross-Attention readout + 2-layer BC MLP.
"""

import argparse
from collections import deque
import glob
import hashlib
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from ..benchmark.collect import policy_frame
from .babyview_envs import reset_babyview_env
from .catalog import ROUTES, eligible_categories, resolve
from .collect_v3_dataset import INDOOR_HD_THEMES
from .demonstrations import cue_frame, privileged
from .environment import ChildPlay
from .learning import PROPRIO_SCALE, STARTS, body_input

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
CLIP_MEAN = (0.48145466, 0.4578275, 0.40821073)
CLIP_STD = (0.26862954, 0.26130258, 0.27577711)

BACKBONES = (
    "babyview",
    "saycam-dino",
    "dino-in100",
    "web-dinov3",
    "web-dinov2",
    "clip",
    "random",
    "rgb",
    "state",
    "blind",
)
NONVISUAL = ("state", "blind")
LEFT_PROPRIO_SCALE = np.array([35.0, 20.0, 20.0, 35.0, 20.0, 20.0, 6.0], np.float32)

HF_REPOS = {
    "babyview": ("mcxfrank/babyview-dino-vitb16", "48d3c73ccaedcc4d63d3ec5945197994459fd211"),
    "random": ("mcxfrank/babyview-dino-vitb16", "48d3c73ccaedcc4d63d3ec5945197994459fd211"),
    "web-dinov3": ("facebook/dinov3-vitb16-pretrain-lvd1689m", "5931719e67bbdb9737e363e781fb0c67687896bc"),
    "web-dinov2": ("facebook/dinov2-base", "f9e44c814b77203eaa57a6bdbbd535f21ede1415"),
    "clip": ("openai/clip-vit-base-patch16", None),
}


def action_scale_for(action_dim: int) -> np.ndarray:
    if action_dim == 7:
        return np.array([1.8, 1.8, 1.8, 12.0, 12.0, 12.0, 1.0], np.float32)
    if action_dim == 8:
        return np.array([1.4, 1.4, 1.4, 1.0, 1.4, 1.4, 1.4, 1.0], np.float32)
    if action_dim == 9:
        return np.array([1.8, 1.8, 1.8, 12.0, 12.0, 12.0, 1.0, 1.0, 1.0], np.float32)
    raise ValueError(f"Unsupported action_dim={action_dim}")


class VisionBackbone:
    """Frozen ViT patch extractor outputting matched (B, 196, 768) patch tokens."""

    def __init__(self, mode: str, device: str, grid_size: int = 14):
        self.mode = mode
        self.device = device
        self.grid_size = grid_size
        self.model = None
        self.mean = CLIP_MEAN if mode == "clip" else IMAGENET_MEAN
        self.std = CLIP_STD if mode == "clip" else IMAGENET_STD
        self.kind = "none"
        if mode in NONVISUAL:
            return

        if mode == "rgb":
            # Raw 16x16x3 = 768-D ViT-B/16 pixel patches (exact token-interface parity; zero extra CNN layers).
            self.kind = "rgb_patch"
            return

        offline = os.environ.get("HF_HUB_OFFLINE", "").lower() in ("1", "true", "yes")

        if mode in ("saycam-dino", "dino-in100"):
            from huggingface_hub import hf_hub_download
            import timm

            repo_id = "eminorhan/dino_say_vitb14" if mode == "saycam-dino" else "eminorhan/dino_imagenet100_vitb14"
            filename = "dino_say_vitb14.pth" if mode == "saycam-dino" else "dino_imagenet100_vitb14.pth"
            repo_glob = f"models--{repo_id.replace('/', '--')}/snapshots/*/{filename}"

            candidate_hubs = []
            if os.environ.get("HF_HUB_CACHE"):
                candidate_hubs.append(Path(os.environ["HF_HUB_CACHE"]))
            shared_hub = Path("/scratch/gpfs/BRENDEN/huggingface/hub")
            if shared_hub.exists():
                candidate_hubs.append(shared_hub)
            candidate_hubs.append(Path.home() / ".cache" / "huggingface" / "hub")

            ckpt_path = None
            for hub in candidate_hubs:
                matches = sorted(glob.glob(str(hub / repo_glob)))
                if matches:
                    ckpt_path = matches[0]
                    break
            if ckpt_path is None:
                if offline:
                    raise FileNotFoundError(
                        f"{repo_glob} not found in local HF cache ({candidate_hubs}) while HF_HUB_OFFLINE=1"
                    )
                ckpt_path = hf_hub_download(repo_id=repo_id, filename=filename)

            ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
            sd = ck["teacher"] if isinstance(ck, dict) and "teacher" in ck else ck
            clean = {
                k.replace("module.", "").replace("backbone.", ""): v
                for k, v in sd.items()
                if not k.startswith(("head.", "module.head."))
            }
            m = timm.models.vision_transformer.VisionTransformer(
                img_size=224, patch_size=14, embed_dim=768, depth=12, num_heads=12, num_classes=0
            )
            res = m.load_state_dict(clean, strict=False)
            if res.missing_keys or res.unexpected_keys:
                raise RuntimeError(f"{mode} load mismatch: missing={res.missing_keys} unexpected={res.unexpected_keys}")
            self.model = m.to(device).eval().requires_grad_(False)
            self.kind = "timm_vit14"
            return

        from huggingface_hub import snapshot_download
        from transformers import AutoConfig, AutoModel, CLIPVisionModel

        repo, rev = HF_REPOS[mode]
        try:
            snap = snapshot_download(repo, revision=rev, local_files_only=True)
        except Exception:
            if offline:
                raise
            snap = snapshot_download(repo, revision=rev, local_files_only=False)
        if mode == "clip":
            self.model = CLIPVisionModel.from_pretrained(snap, local_files_only=True).to(device).eval().requires_grad_(False)
            self.kind = "clip"
        elif mode == "random":
            with torch.random.fork_rng(devices=[]):
                torch.manual_seed(191)
                cfg = AutoConfig.from_pretrained(snap, local_files_only=True)
                self.model = AutoModel.from_config(cfg).to(device).eval().requires_grad_(False)
            self.kind = "hf_vit"
        else:
            self.model = AutoModel.from_pretrained(snap, local_files_only=True).to(device).eval().requires_grad_(False)
            self.kind = "hf_vit"

    @torch.inference_mode()
    def __call__(self, frames: np.ndarray) -> torch.Tensor:
        """frames: (B, H, W, 3) uint8 -> returns (B, grid_size*grid_size, 768) float32 on self.device."""
        x = torch.as_tensor(np.asarray(frames).copy(), device=self.device).permute(0, 3, 1, 2).float() / 255.0
        mean = x.new_tensor(self.mean)[None, :, None, None]
        std = x.new_tensor(self.std)[None, :, None, None]
        # Standard ViT bilinear resize to 224x224 (avoids zero-padding border artifacts in patch tokens).
        x = F.interpolate((x - mean) / std, size=(224, 224), mode="bilinear", align_corners=False)

        if self.kind == "rgb_patch":
            # (B, 3, 224, 224) -> (B, 14*14=196, 3*16*16=768) raw normalized RGB patches.
            patch = x.unfold(2, 16, 16).unfold(3, 16, 16)
            patch = patch.permute(0, 2, 3, 1, 4, 5).reshape(x.shape[0], 196, 768)
            n = 14
        elif self.kind == "timm_vit14":
            out = self.model.forward_features(x)  # (B, 1 + 256, 768)
            patch = out[:, 1:, :]
            n = 16
        elif self.kind == "clip":
            out = self.model(pixel_values=x).last_hidden_state  # (B, 1 + 196, 768)
            patch = out[:, 1:, :]
            n = 14
        else:
            out = self.model(pixel_values=x).last_hidden_state
            n = 224 // self.model.config.patch_size
            # Slicing the last n*n tokens cleanly skips CLS + any register tokens (e.g. DINOv3 has 4 registers).
            patch = out[:, -n * n :, :]

        if n != self.grid_size:
            b, _, c = patch.shape
            grid = patch.transpose(1, 2).reshape(b, c, n, n)
            grid = F.adaptive_avg_pool2d(grid, (self.grid_size, self.grid_size))
            patch = grid.flatten(2).transpose(1, 2)
        return patch


def make_2d_sincos_pos_embed(grid_size: int, dim: int) -> torch.Tensor:
    assert dim % 4 == 0
    half = dim // 2
    omega = torch.arange(half // 2, dtype=torch.float32) / (half / 2.0)
    omega = 1.0 / (10000.0**omega)
    ys = torch.arange(grid_size, dtype=torch.float32)
    xs = torch.arange(grid_size, dtype=torch.float32)
    yy, xx = torch.meshgrid(ys, xs, indexing="ij")
    out_y = yy.reshape(-1, 1) * omega[None, :]
    out_x = xx.reshape(-1, 1) * omega[None, :]
    pos = torch.cat([torch.sin(out_y), torch.cos(out_y), torch.sin(out_x), torch.cos(out_x)], dim=1)
    return pos[None, :, :]  # (1, N, dim)


class AttentivePolicy(nn.Module):
    """Standard 1-layer Multi-Head Cross-Attention Attentive Probe + 2-layer ACT-style BC MLP."""

    def __init__(
        self,
        mode: str,
        body_dim: int,
        action_dim: int,
        *,
        embed_dim: int = 768,
        d_model: int = 128,
        nhead: int = 4,
        num_learned_queries: int = 2,
        dropout: float = 0.1,
        grid_size: int = 14,
        head_type: str = "attentive",
        chunk_size: int = 4,
        exec_steps: int = 2,
    ):
        super().__init__()
        self.mode = mode
        self.visual = mode not in NONVISUAL
        self.head_type = head_type
        self.chunk_size = chunk_size
        self.exec_steps = exec_steps
        self.action_dim = action_dim
        self.register_buffer("action_min", torch.zeros(action_dim))
        self.register_buffer("action_max", torch.zeros(action_dim))

        if self.visual:
            # Parameter-free LayerNorm removes raw feature-norm scale confounders across CLIP / DINOv1 / v2 / v3.
            self.token_norm = nn.LayerNorm(embed_dim, elementwise_affine=False)
            # Shared Siamese token projection keeps view & cue tokens in a single visual subspace.
            self.token_proj = nn.Linear(embed_dim, d_model)
            if head_type == "attentive":
                self.body_query_proj = nn.Linear(body_dim, d_model)
                self.learned_queries = nn.Parameter(torch.randn(1, num_learned_queries, d_model) * 0.02)
                self.register_buffer("pos_embed", make_2d_sincos_pos_embed(grid_size, d_model), persistent=False)
                self.cross_attn = nn.MultiheadAttention(d_model, nhead, dropout=dropout, batch_first=True)
                self.attn_norm = nn.LayerNorm(d_model)
                num_queries = 2 + num_learned_queries
                mlp_in = num_queries * d_model + body_dim
            elif head_type == "pooled_mlp":
                # CortexBench-style mean-pooled MLP head over the exact same frozen tokens (head-sensitivity control).
                mlp_in = 2 * d_model + body_dim
            else:
                raise ValueError(f"Unknown head_type={head_type}")
        else:
            mlp_in = body_dim

        self.mlp = nn.Sequential(
            nn.Linear(mlp_in, 256),
            nn.LayerNorm(256),
            nn.GELU(),
            nn.Dropout(dropout if self.visual else 0.0),
            nn.Linear(256, 256),
            nn.LayerNorm(256),
            nn.GELU(),
            nn.Linear(256, chunk_size * action_dim),
        )

    def forward(self, body: torch.Tensor, view_tokens: torch.Tensor | None = None, cue_vec: torch.Tensor | None = None):
        if self.visual:
            if self.head_type == "pooled_mlp":
                v_pool = self.token_proj(self.token_norm(view_tokens).mean(dim=1))
                c_pool = self.token_proj(self.token_norm(cue_vec))
                feat = torch.cat([v_pool, c_pool, body], dim=1)
            else:
                kv = self.token_proj(self.token_norm(view_tokens)) + self.pos_embed
                q_cue = self.token_proj(self.token_norm(cue_vec)).unsqueeze(1)
                q_body = self.body_query_proj(body).unsqueeze(1)
                q_learn = self.learned_queries.expand(body.shape[0], -1, -1)
                q = torch.cat([q_cue, q_body, q_learn], dim=1)
                attn_out, _ = self.cross_attn(q, kv, kv, need_weights=False)
                readout = self.attn_norm(q + attn_out).flatten(1)
                feat = torch.cat([readout, body], dim=1)
        else:
            feat = body
        return self.mlp(feat).reshape(-1, self.chunk_size, self.action_dim)


def make_body_vec(
    mode: str,
    proprio: np.ndarray,
    left_proprio: np.ndarray | None,
    state: np.ndarray,
    prev_action: np.ndarray,
    hand_zones: np.ndarray | None = None,
) -> np.ndarray:
    base = body_input(mode, proprio, state, prev_action, encoding="aligned")
    if left_proprio is not None:
        lp = np.asarray(left_proprio, dtype=np.float32) / LEFT_PROPRIO_SCALE
        parts = [base, lp]
        if mode == "state" and hand_zones is not None:
            # Privileged 3D handle offsets relative to right & left palms (mirrors single-arm aligned state).
            obj = np.asarray(state, dtype=np.float32)[..., :3]
            r_palm = np.asarray(proprio, dtype=np.float32)[..., 3:6]
            l_palm = np.asarray(left_proprio, dtype=np.float32)[..., :3]
            zones = np.asarray(hand_zones, dtype=np.float32)
            r_rel = (obj + zones[0] - r_palm) / 10.0
            l_rel = (obj + zones[1] - l_palm) / 10.0
            parts.extend([r_rel, l_rel])
        return np.concatenate(parts, axis=-1)
    return base


def unpad_cue(cue_img: np.ndarray) -> np.ndarray:
    """Strip the 28px left/right beige canvas bars from cue_frame() to recover the exact 168x168 square render."""
    if cue_img.shape[0] == 168 and cue_img.shape[1] == 224:
        return cue_img[:, 28:196]
    return cue_img


def cache_episode_tokens(ep_dir: Path, camera: str, backbone: VisionBackbone, cache_root: Path):
    """Cache (T, 196, 768) float16 view tokens + (768,) float16 mean cue vector per episode."""
    mode_dir = cache_root / backbone.mode / f"g{backbone.grid_size}_res"
    ep_rel = hashlib.sha256(str(ep_dir.resolve()).encode()).hexdigest()[:16]
    out_file = mode_dir / f"{ep_rel}_{camera}.npz"
    if out_file.is_file():
        with np.load(out_file) as d:
            return d["view"], d["cue"]
    mode_dir.mkdir(parents=True, exist_ok=True)
    with np.load(ep_dir / "frames.npz") as fr:
        frames = fr[camera]
        cue = unpad_cue(fr["cue"])[None]  # (1, 168, 168, 3)
    chunks = [backbone(frames[i : i + 32]).half().cpu().numpy() for i in range(0, len(frames), 32)]
    view_tok = np.concatenate(chunks, axis=0)
    cue_vec = backbone(cue).mean(dim=1)[0].half().cpu().numpy()
    with NamedTemporaryFile(dir=mode_dir, suffix=".npz", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    np.savez(tmp_path, view=view_tok, cue=cue_vec)
    os.replace(tmp_path, out_file)
    return view_tok, cue_vec


def load_demo_dataset(
    dataset_root: Path,
    scenario: str,
    budget: int,
    mode: str,
    camera: str,
    backbone: VisionBackbone,
    cache_root: Path,
    chunk_size: int = 4,
):
    sc_dir = dataset_root / "train" / scenario
    ep_dirs = sorted(p.parent for p in sc_dir.glob("ep_*/episode.json"))[:budget]
    if len(ep_dirs) < budget:
        raise ValueError(f"Only {len(ep_dirs)} demos found for {scenario}, need {budget}")

    bodies, targets, views, cues = [], [], [], []
    action_dim = None
    bimanual = None
    for ep_dir in ep_dirs:
        with np.load(ep_dir / "controls.npz") as ctrl:
            act = ctrl["action"].astype(np.float32)
            prop = ctrl["proprio"].astype(np.float32)
            st = ctrl["state"].astype(np.float32)
            lprop = ctrl["left_proprio"].astype(np.float32) if "left_proprio" in ctrl else None
        if action_dim is None:
            action_dim = act.shape[1]
            bimanual = lprop is not None
        zones = None
        if mode == "state" and bimanual:
            meta = json.loads((ep_dir / "episode.json").read_text())
            zones = np.asarray(resolve(meta["scenario"], meta["seed"], split=meta["split"])["hand_zones"], np.float32)
        scale = action_scale_for(action_dim)
        norm_act = act / scale
        prev = np.vstack([np.zeros((1, action_dim), np.float32), norm_act[:-1]])
        body = make_body_vec(mode, prop, lprop, st, prev, hand_zones=zones)
        T = len(act)
        # Build action chunks (repeat terminal action past T-1, standard ACT padding)
        idx = np.minimum(np.arange(T)[:, None] + np.arange(chunk_size)[None, :], T - 1)
        chunks = norm_act[idx]  # (T, chunk_size, action_dim)
        bodies.append(body)
        targets.append(chunks)
        if mode not in NONVISUAL:
            v_tok, c_vec = cache_episode_tokens(ep_dir, camera, backbone, cache_root)
            views.append(v_tok)
            cues.append(np.repeat(c_vec[None, :], T, axis=0))

    X_body = np.concatenate(bodies, axis=0)
    Y_act = np.concatenate(targets, axis=0)
    X_view = np.concatenate(views, axis=0) if views else None
    X_cue = np.concatenate(cues, axis=0) if cues else None
    return {
        "body": X_body,
        "target": Y_act,
        "view": X_view,
        "cue": X_cue,
        "action_dim": action_dim,
        "bimanual": bimanual,
        "num_demos": len(ep_dirs),
    }


def train_policy(
    data: dict,
    mode: str,
    seed: int,
    device: str,
    *,
    updates: int = 1600,
    batch_size: int = 96,
    lr: float = 1e-3,
    min_lr: float = 1e-4,
    weight_decay: float = 1e-2,
    grid_size: int = 14,
    head_type: str = "attentive",
    chunk_size: int = 4,
    exec_steps: int = 2,
):
    torch.manual_seed(seed)
    np.random.seed(seed)
    body_t = torch.as_tensor(data["body"], dtype=torch.float32, device=device)
    target_t = torch.as_tensor(data["target"], dtype=torch.float32, device=device)
    view_t = torch.as_tensor(data["view"], dtype=torch.float16, device=device) if data["view"] is not None else None
    cue_t = torch.as_tensor(data["cue"], dtype=torch.float16, device=device) if data["cue"] is not None else None

    policy = AttentivePolicy(
        mode,
        body_dim=body_t.shape[1],
        action_dim=data["action_dim"],
        grid_size=grid_size,
        head_type=head_type,
        chunk_size=chunk_size,
        exec_steps=exec_steps,
    ).to(device)
    policy.action_min.copy_(target_t[:, 0, :].amin(dim=0))
    policy.action_max.copy_(target_t[:, 0, :].amax(dim=0))

    opt = torch.optim.AdamW(policy.parameters(), lr=lr, weight_decay=weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=updates, eta_min=min_lr)
    n = body_t.shape[0]
    rng = torch.Generator(device=device)
    rng.manual_seed(seed + 17)

    policy.train()
    last_loss = 0.0
    for step in range(updates):
        idx = torch.randint(0, n, (batch_size,), generator=rng, device=device)
        b_in = body_t[idx]
        v_in = view_t[idx].float() if view_t is not None else None
        c_in = cue_t[idx].float() if cue_t is not None else None
        pred = policy(b_in, v_in, c_in)
        loss = F.mse_loss(pred, target_t[idx])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
        opt.step()
        sched.step()
        if step >= updates - 50:
            last_loss += float(loss.item()) / 50.0
    policy.eval()
    return policy, last_loss


@torch.inference_mode()
def evaluate_closed_loop(
    world: ChildPlay,
    policy: AttentivePolicy,
    backbone: VisionBackbone,
    scenario: str,
    split: str,
    camera: str,
    episodes: int,
    device: str,
):
    route, skill = scenario.split("/")
    sit = ROUTES.get(route, route)
    if not eligible_categories(sit, skill, split):
        return None
    base_seed = STARTS.get(split, 100000)
    homes = [f"bv_hd_{sit}_{theme}" for theme in INDOOR_HD_THEMES]
    scale = action_scale_for(policy.action_dim)
    a_min = policy.action_min.cpu().numpy()
    a_max = policy.action_max.cpu().numpy()

    successes = 0
    wrong_targets = 0
    ep_steps = []
    for i in range(episodes):
        seed = base_seed + i
        env_id = homes[i % len(homes)]
        obs = reset_babyview_env(
            world,
            scenario,
            seed,
            env_id,
            camera=camera if world.render else "none",
            finish="familiar",
            split=split,
        )
        cue_vec = None
        if policy.visual:
            c_img = unpad_cue(cue_frame(obs["goal_rgb"]))[None]
            cue_vec = backbone(c_img).mean(dim=1)  # (1, 768)

        zones = np.asarray(world.spec["hand_zones"], np.float32) if (policy.mode == "state" and "hand_zones" in world.spec) else None
        prev_act = np.zeros(policy.action_dim, np.float32)
        queue: deque[np.ndarray] = deque()
        steps = 0
        ok = bool(world.audit.get("success", False))
        while not world.ended and not ok:
            if not queue:
                audit = world.audit
                prop = np.asarray(audit["hand_state"], np.float32)
                lprop = (
                    np.asarray(audit["left_palm_cm"] + audit["left_tip_cm"] + [audit["left_aperture_cm"]], np.float32)
                    if audit.get("bimanual")
                    else None
                )
                st = privileged(audit)
                b_vec = make_body_vec(policy.mode, prop, lprop, st, prev_act, hand_zones=zones)
                b_t = torch.as_tensor(b_vec[None], dtype=torch.float32, device=device)
                v_t = backbone(policy_frame(obs[camera])[None]) if policy.visual else None
                chunk = policy(b_t, v_t, cue_vec)[0].cpu().numpy()
                chunk = np.clip(chunk, a_min[None, :], a_max[None, :])
                for k in range(policy.exec_steps):
                    queue.append(chunk[k])
            norm_a = queue.popleft()
            prev_act = norm_a
            obs, reward, done, _ = world.step(norm_a * scale)
            steps += 1
            ok = bool(reward > 0.5 or world.audit.get("success", False))
            if done:
                break
        successes += int(ok)
        wrong_targets += int(bool(world.audit.get("wrong_target", False)))
        ep_steps.append(steps)

    return {
        "split": split,
        "episodes": episodes,
        "successes": successes,
        "success_rate": round(successes / max(episodes, 1), 4),
        "wrong_target_rate": round(wrong_targets / max(episodes, 1), 4),
        "mean_steps": round(float(np.mean(ep_steps)), 1),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cache", type=Path, default=None)
    p.add_argument("--scenarios", nargs="+", required=True)
    p.add_argument("--modes", nargs="+", required=True, choices=BACKBONES)
    p.add_argument("--budgets", nargs="+", type=int, default=[25, 100])
    p.add_argument("--seeds", nargs="+", type=int, default=[0])
    p.add_argument("--splits", nargs="+", default=["novel_start", "instance_test", "category_test"])
    p.add_argument("--eval-episodes", type=int, default=20)
    p.add_argument("--camera", default="head", choices=("head", "fixed"))
    p.add_argument("--grid-size", type=int, default=14)
    p.add_argument("--head-type", default="attentive", choices=("attentive", "pooled_mlp"))
    p.add_argument("--updates", type=int, default=1600)
    p.add_argument("--batch-size", type=int, default=96)
    p.add_argument("--shard-index", type=int, default=0)
    p.add_argument("--num-shards", type=int, default=1)
    p.add_argument("--precache-only", action="store_true", help="Only extract & cache frozen backbone tokens (no Unreal).")
    p.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = p.parse_args()

    cache_root = args.cache or (args.dataset / "_token_cache_14x14")
    args.out.mkdir(parents=True, exist_ok=True)

    if args.precache_only:
        vis_modes = [m for m in args.modes if m not in NONVISUAL]
        max_b = max(args.budgets)
        tasks = [(m, sc) for m in vis_modes for sc in args.scenarios]
        my_tasks = tasks[args.shard_index :: args.num_shards]
        print(f"[precache] shard={args.shard_index}/{args.num_shards} pairs={len(my_tasks)}/{len(tasks)} max_budget={max_b}", flush=True)
        bb_cur = None
        mode_cur = None
        for idx, (m, sc) in enumerate(my_tasks, 1):
            if m != mode_cur:
                bb_cur = None
                torch.cuda.empty_cache()
                bb_cur = VisionBackbone(m, args.device)
                mode_cur = m
            t_p = time.time()
            ep_dirs = sorted(p.parent for p in (args.dataset / "train" / sc).glob("ep_*/episode.json"))[:max_b]
            for ep_dir in ep_dirs:
                cache_episode_tokens(ep_dir, args.camera, bb_cur, cache_root)
            print(f"  [{idx}/{len(my_tasks)}] cached {m:11s} {sc:22s} ({len(ep_dirs)} eps, {time.time()-t_p:.1f}s)", flush=True)
        return

    # Build flat job list grouped by (mode, scenario) to maximize backbone & Unreal reuse.
    all_jobs = []
    for mode in args.modes:
        for sc in args.scenarios:
            for budget in args.budgets:
                for seed in args.seeds:
                    all_jobs.append((mode, sc, budget, seed))
    # Contiguous block sharding keeps each (mode, scenario) group together on one shard:
    # avoids redundant backbone loading/token caching and lets state/blind shards run headless.
    total = len(all_jobs)
    base, rem = divmod(total, args.num_shards)
    start = args.shard_index * base + min(args.shard_index, rem)
    end = start + base + (1 if args.shard_index < rem else 0)
    shard_jobs = all_jobs[start:end]
    print(
        f"[attentive_probe] shard={args.shard_index}/{args.num_shards} jobs={len(shard_jobs)}/{len(all_jobs)} "
        f"device={args.device} out={args.out}",
        flush=True,
    )
    if not shard_jobs:
        return

    needs_render = any(m not in NONVISUAL for m, _, _, _ in shard_jobs)
    log_path = args.out / f"eval_worker_shard{args.shard_index:03d}.log"
    backbones: dict[str, VisionBackbone] = {}
    t0 = time.time()

    def _start_world(attempt: int):
        w = ChildPlay(render=needs_render, timeout=180, log=str(log_path))
        w.__enter__()
        if needs_render:
            try:
                reset_babyview_env(
                    w,
                    "floor/reach",
                    1,
                    "bv_hd_floor_warm_living_room",
                    camera=args.camera,
                    finish="familiar",
                    split="train",
                )
                time.sleep(4.0)
                for _ in range(3):
                    w.step(np.zeros(7, dtype=np.float32))
                w.observe("bv_hd_floor_warm_living_room", "familiar", args.camera)
            except Exception:
                w.__exit__(None, None, None)
                raise
        return w

    world = None
    for attempt in range(1, 5):
        try:
            world = _start_world(attempt)
            break
        except Exception as exc:
            print(f"[attentive_probe] shard={args.shard_index} startup attempt {attempt}/4 failed: {exc}", flush=True)
            time.sleep(5.0)
    if world is None:
        raise RuntimeError("Failed to start Unreal worker after 4 attempts")

    try:
        for idx, (mode, sc, budget, seed) in enumerate(shard_jobs, 1):
            sc_tag = sc.replace("/", "__")
            res_path = args.out / f"{mode}__{sc_tag}__b{budget}__s{seed}.json"
            if res_path.is_file():
                print(f"  [{idx}/{len(shard_jobs)}] SKIP existing {res_path.name}", flush=True)
                continue

            if mode not in backbones:
                backbones.clear()
                torch.cuda.empty_cache()
                backbones[mode] = VisionBackbone(mode, args.device, grid_size=args.grid_size)
            bb = backbones[mode]

            t_job = time.time()
            data = load_demo_dataset(args.dataset, sc, budget, mode, args.camera, bb, cache_root)
            policy, train_loss = train_policy(
                data,
                mode,
                seed,
                args.device,
                updates=args.updates,
                batch_size=args.batch_size,
                grid_size=args.grid_size,
                head_type=args.head_type,
            )
            eval_results = {}
            for sp in args.splits:
                for ev_try in range(2):
                    try:
                        r = evaluate_closed_loop(world, policy, bb, sc, sp, args.camera, args.eval_episodes, args.device)
                        break
                    except Exception as exc:
                        print(f"  [retry] eval {mode} {sc} {sp} failed ({exc}); restarting Unreal...", flush=True)
                        try:
                            world.__exit__(None, None, None)
                        except Exception:
                            pass
                        world = _start_world(ev_try + 1)
                if r is not None:
                    eval_results[sp] = r

            record = {
                "mode": mode,
                "scenario": sc,
                "budget": budget,
                "seed": seed,
                "camera": args.camera,
                "grid_size": args.grid_size,
                "head_type": args.head_type,
                "updates": args.updates,
                "train_mse": round(train_loss, 6),
                "num_samples": int(len(data["body"])),
                "eval": eval_results,
                "elapsed_sec": round(time.time() - t_job, 1),
            }
            res_path.write_text(json.dumps(record, indent=2) + "\n")
            summary_str = " ".join(f"{k}={v['success_rate']*100:.0f}%" for k, v in eval_results.items())
            print(
                f"  [{idx:3d}/{len(shard_jobs)}] {mode:11s} {sc:22s} b={budget:3d} s={seed} "
                f"mse={train_loss:.4f} | {summary_str} ({record['elapsed_sec']}s)",
                flush=True,
            )
    finally:
        try:
            world.__exit__(None, None, None)
        except Exception:
            pass

    print(f"[attentive_probe] SHARD DONE in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()

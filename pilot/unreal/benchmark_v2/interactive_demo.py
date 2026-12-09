"""ChildPlay v3 Interactive Studio: v3 demos, dataset browser, and live Unreal arena."""

import argparse
import base64
import json
import os
import signal
import sys
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit

import numpy as np

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    __package__ = "pilot.unreal.benchmark_v2"

from .babyview_envs import LIGHT_PRESETS, reset_babyview_env
from .catalog import (
    BIMANUAL_SCENARIOS,
    CLASSIC_SKILLS,
    NEW_SKILLS,
    ROUTES,
    SPLITS,
    eligible_categories,
    scenario_ids,
)
from .collect_v3_dataset import INDOOR_HD_THEMES, SPLIT_SEED_BASES

REPO_ROOT = Path(__file__).resolve().parents[3]
PROJECT = Path(__file__).resolve().parents[1]
DOCS_DEMOS = REPO_ROOT / "docs/demos"
DOCS_FIGURES = REPO_ROOT / "docs/assets/v3"
METRICS_SNAPSHOT = REPO_ROOT / "paper/v3/figures/options/current_metrics_snapshot.json"
DEFAULT_SHARED = Path(
    os.environ.get("CHILDPLAY_SHARED", "/scratch/gpfs/BRENDEN/datasets/child-action-bench")
)

EVAL_SPLITS = ("train", "dev", "novel_start", "instance_test", "category_test")

THEME_TITLES = {
    "warm_living_room": "Warm Living Room (HD)",
    "bright_kitchen_dinette": "Bright Kitchen Dinette (HD)",
    "wood_play_nook": "Wood Play Nook (HD)",
    "cozy_nursery": "Cozy Nursery (HD)",
}

V3_DEMOS = (
    {
        "file": "v3_homes_pro_hd_4situations.mp4",
        "title": "Four Indoor Home Contexts",
        "caption": "Egocentric and fixed room views across the four Homes Pro HD themes.",
    },
    {
        "file": "v3_new_skills_and_bimanual.mp4",
        "title": "Two-Handed Actions & Locomotion",
        "caption": "Coordinated 8D bimanual lifting and 9D crawling/walking episodes.",
    },
    {
        "file": "v3_new_affordance_skills.mp4",
        "title": "Functional Object Use",
        "caption": "Affordance-matched skills: pouring, stacking, rolling, and pulling drawers.",
    },
    {
        "file": "v3_diverse_objects_showcase.mp4",
        "title": "31 Everyday Object Categories",
        "caption": "186 everyday objects across Unseen Instance and Unseen Category splits.",
    },
)

V3_FIGURES = (
    ("fig1_teaser.png", "Figure 1 · Four Skill Families & Splits"),
    ("fig2_probe.png", "Figure 2 · Standardized 1-Layer Attentive Probe"),
    ("fig3_scaling.png", "Figure 3 · Data Efficiency (10–100 Demos)"),
    ("fig4_skills_errors.png", "Figure 4 · Skill Families & Error Breakdown"),
    ("fig5_perspective.png", "Figure 5 · Egocentric vs. Third-Person Perspective"),
)

LIVE_PRESETS = (
    {
        "label": "Floor · Lift (Nursery HD)",
        "scenario": "floor/lift",
        "split": "dev",
        "seed": 64000,
        "room": "bv_hd_floor_cozy_nursery",
        "finish": "familiar",
        "light_preset": "",
    },
    {
        "label": "Highchair · Pour (Kitchen HD)",
        "scenario": "highchair/pour",
        "split": "dev",
        "seed": 64000,
        "room": "bv_hd_highchair_bright_kitchen_dinette",
        "finish": "familiar",
        "light_preset": "",
    },
    {
        "label": "Table · Pull Drawer (Living Room HD)",
        "scenario": "table/pull_drawer",
        "split": "dev",
        "seed": 64000,
        "room": "bv_hd_table_warm_living_room",
        "finish": "familiar",
        "light_preset": "",
    },
    {
        "label": "Floor · Bimanual Lift (8D)",
        "scenario": "floor/bimanual_lift",
        "split": "dev",
        "seed": 64000,
        "room": "bv_hd_floor_warm_living_room",
        "finish": "familiar",
        "light_preset": "",
    },
    {
        "label": "Crawl · Lift (9D)",
        "scenario": "crawl/lift",
        "split": "dev",
        "seed": 64000,
        "room": "bv_hd_floor_wood_play_nook",
        "finish": "familiar",
        "light_preset": "",
    },
    {
        "label": "Walk · Lift (9D)",
        "scenario": "walk/lift",
        "split": "dev",
        "seed": 64000,
        "room": "bv_hd_shelf_warm_living_room",
        "finish": "familiar",
        "light_preset": "",
    },
    {
        "label": "Unseen Category · Floor Lift",
        "scenario": "floor/lift",
        "split": "category_test",
        "seed": 120000,
        "room": "bv_hd_floor_wood_play_nook",
        "finish": "familiar",
        "light_preset": "",
    },
)

MODEL_LABELS = {
    "saycam-dino": "SAYCam-DINO",
    "babyview": "BabyView-DINO",
    "dino-in100": "DINOv1-IN100",
    "web-dinov2": "Web-DINOv2",
    "web-dinov3": "Web-DINOv3",
    "clip": "CLIP",
    "rgb": "Raw RGB",
    "random": "Random ViT",
    "blind": "Blind",
}


def jpeg(pixels: np.ndarray) -> str:
    from PIL import Image

    buf = BytesIO()
    Image.fromarray(np.asarray(pixels, dtype=np.uint8)).save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def resolve_dataset_dir(explicit: Path | None) -> Path | None:
    candidates = []
    if explicit is not None:
        candidates.append(explicit)
    env_dir = os.environ.get("CHILDPLAY_DATASET")
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.extend(
        [
            DEFAULT_SHARED / "v3_dataset",
            PROJECT / "results/v3_dataset",
        ]
    )
    for path in candidates:
        if path and path.is_dir() and any((path / sp).is_dir() for sp in ("train", "dev")):
            return path.resolve()
    return None


def scenario_family(scenario_id: str) -> str:
    route, skill = scenario_id.split("/")
    if scenario_id in BIMANUAL_SCENARIOS:
        return "Two-Handed Actions (8D)"
    if route in ROUTES:
        return "Crawling & Walking (9D)"
    if skill in NEW_SKILLS:
        return "Functional Object Use (7D)"
    if skill in CLASSIC_SKILLS:
        return "Basic Manipulation (7D)"
    return "Other"


def scenario_action_dim(scenario_id: str) -> int:
    route, _ = scenario_id.split("/")
    if scenario_id in BIMANUAL_SCENARIOS:
        return 8
    if route in ROUTES:
        return 9
    return 7


def rooms_for_scenario(scenario_id: str) -> list[dict]:
    route, _ = scenario_id.split("/")
    sit = ROUTES.get(route, route)
    rooms = [
        {"id": f"bv_hd_{sit}_{theme}", "title": THEME_TITLES[theme]}
        for theme in INDOOR_HD_THEMES
    ]
    rooms.extend(
        [
            {"id": "playroom", "title": "Playroom (Classic)"},
            {"id": "plain", "title": "Plain (Minimal)"},
        ]
    )
    return rooms


def assets_for_scenario(scenario_id: str, split: str) -> list[str]:
    route, skill = scenario_id.split("/")
    sit = ROUTES.get(route, route)
    cats = eligible_categories(sit, skill, split)
    variants = SPLITS[split]
    return [f"{cat}_{v}" for cat in cats for v in variants]


def build_scenario_catalog() -> list[dict]:
    rows = []
    for sc in scenario_ids():
        splits = {}
        for sp in EVAL_SPLITS:
            assets = assets_for_scenario(sc, sp)
            if assets:
                splits[sp] = assets
        rows.append(
            {
                "id": sc,
                "family": scenario_family(sc),
                "action_dim": scenario_action_dim(sc),
                "rooms": rooms_for_scenario(sc),
                "splits": splits,
            }
        )
    return rows


def load_metrics() -> dict | None:
    if not METRICS_SNAPSHOT.is_file():
        return None
    raw = json.loads(METRICS_SNAPSHOT.read_text())
    tables = {}
    for budget_key in ("table_100", "table_25"):
        if budget_key not in raw:
            continue
        rows = []
        for key, vals in raw[budget_key].items():
            rows.append(
                {
                    "id": key,
                    "label": MODEL_LABELS.get(key, key),
                    "novel_start": round(vals[0], 1),
                    "instance_test": round(vals[1], 1),
                    "category_test": round(vals[2], 1),
                    "mean": round(vals[3], 1),
                }
            )
        tables[budget_key] = rows
    return {
        "n_scenarios": raw.get("n_scenarios", 12),
        "scenarios": raw.get("scenarios", []),
        "tables": tables,
    }


class DatasetBrowser:
    """Read-only browser for collected v3_dataset episodes (frames.npz / controls.npz)."""

    def __init__(self, root: Path | None):
        self.root = root

    def summary(self) -> dict:
        if self.root is None:
            return {"available": False, "root": None, "splits": {}}
        splits = {}
        for sp in ("train", "dev"):
            sp_dir = self.root / sp
            if not sp_dir.is_dir():
                continue
            scenarios = []
            for sc in scenario_ids():
                sc_dir = sp_dir / sc
                if sc_dir.is_dir() and any(sc_dir.glob("ep_*/episode.json")):
                    scenarios.append(sc)
            if scenarios:
                splits[sp] = scenarios
        return {
            "available": bool(splits),
            "root": str(self.root),
            "splits": splits,
        }

    def _episode_dir(self, split: str, scenario: str, ep: str) -> Path:
        if self.root is None:
            raise ValueError("v3_dataset is not configured")
        if split not in ("train", "dev"):
            raise ValueError("Invalid split")
        if scenario not in set(scenario_ids()):
            raise ValueError("Invalid scenario")
        if not ep.startswith("ep_") or not ep[3:].isdigit():
            raise ValueError("Invalid episode ID")
        path = (self.root / split / scenario / ep).resolve()
        if not path.is_relative_to(self.root) or not (path / "episode.json").is_file():
            raise ValueError("Episode not found")
        return path

    def list_episodes(self, split: str, scenario: str, limit: int = 100) -> list[dict]:
        if self.root is None:
            raise ValueError("v3_dataset is not configured")
        if split not in ("train", "dev") or scenario not in set(scenario_ids()):
            raise ValueError("Invalid split or scenario")
        sc_dir = self.root / split / scenario
        if not sc_dir.is_dir():
            return []
        rows = []
        for meta_path in sorted(sc_dir.glob("ep_*/episode.json"))[:limit]:
            meta = json.loads(meta_path.read_text())
            rows.append(
                {
                    "ep": meta_path.parent.name,
                    "asset": meta.get("asset", ""),
                    "env_id": meta.get("env_id", ""),
                    "seed": meta.get("seed", 0),
                    "n": meta.get("n", 0),
                    "instruction": meta.get("instruction", ""),
                }
            )
        return rows

    @lru_cache(maxsize=6)
    def _load_episode(self, ep_path_str: str) -> dict:
        ep_dir = Path(ep_path_str)
        meta = json.loads((ep_dir / "episode.json").read_text())
        data = {"meta": meta, "head": None, "fixed": None, "cue": None, "tick": [], "action": [], "proprio": []}
        frames_path = ep_dir / "frames.npz"
        if frames_path.is_file():
            with np.load(frames_path, allow_pickle=False) as f:
                if "head" in f:
                    data["head"] = f["head"].copy()
                if "fixed" in f:
                    data["fixed"] = f["fixed"].copy()
                if "cue" in f:
                    data["cue"] = f["cue"].copy()
                if "tick" in f:
                    data["tick"] = f["tick"].tolist()
        ctrl_path = ep_dir / "controls.npz"
        if ctrl_path.is_file():
            with np.load(ctrl_path, allow_pickle=False) as c:
                if "action" in c:
                    data["action"] = c["action"].copy()
                if "proprio" in c:
                    data["proprio"] = c["proprio"].copy()
                if not data["tick"] and "tick" in c:
                    data["tick"] = c["tick"].tolist()
        return data

    def episode_info(self, split: str, scenario: str, ep: str) -> dict:
        ep_dir = self._episode_dir(split, scenario, ep)
        data = self._load_episode(str(ep_dir))
        n_frames = 0
        if data["head"] is not None:
            n_frames = int(data["head"].shape[0])
        elif data["fixed"] is not None:
            n_frames = int(data["fixed"].shape[0])
        action_dim = int(data["action"].shape[1]) if len(data["action"]) else 0
        return {
            "ep": ep,
            "meta": data["meta"],
            "n_frames": n_frames,
            "action_dim": action_dim,
            "has_head": data["head"] is not None,
            "has_fixed": data["fixed"] is not None,
            "cue": jpeg(data["cue"]) if data["cue"] is not None else None,
        }

    def frame(self, split: str, scenario: str, ep: str, idx: int) -> dict:
        ep_dir = self._episode_dir(split, scenario, ep)
        data = self._load_episode(str(ep_dir))
        n = 0
        if data["head"] is not None:
            n = int(data["head"].shape[0])
        elif data["fixed"] is not None:
            n = int(data["fixed"].shape[0])
        if not 0 <= idx < n:
            raise ValueError(f"Frame index {idx} out of range [0, {n})")
        action = (
            [round(float(v), 4) for v in data["action"][idx]]
            if len(data["action"]) > idx
            else []
        )
        proprio = (
            [round(float(v), 3) for v in data["proprio"][idx]]
            if len(data["proprio"]) > idx
            else []
        )
        return {
            "index": idx,
            "total": n,
            "tick": int(data["tick"][idx]) if len(data["tick"]) > idx else idx,
            "head": jpeg(data["head"][idx]) if data["head"] is not None else None,
            "fixed": jpeg(data["fixed"][idx]) if data["fixed"] is not None else None,
            "action": action,
            "proprio": proprio,
        }


class LiveV3Arena:
    """Single-worker live ChildPlay v3 Unreal Engine arena."""

    def __init__(self):
        self.world = None
        self.expert = None
        self.obs = None
        self.config = None
        self.actions: list[list[float]] = []

    def close(self):
        if self.world is not None:
            self.world.close()
            self.world = None
        self.expert = None
        self.obs = None
        self.config = None
        self.actions = []

    def _ensure_world(self):
        if self.world is None:
            from .environment import ChildPlay

            log = os.environ.get("CHILD_DEMO_UNREAL_LOG")
            self.world = ChildPlay(render=True, timeout=300, log=log)
        return self.world

    def _reset_world(self, cfg: dict, camera: str = "both"):
        world = self._ensure_world()
        room = cfg["room"]
        if room.startswith("bv_"):
            return reset_babyview_env(
                world,
                cfg["scenario"],
                cfg["seed"],
                room,
                camera=camera,
                finish=cfg["finish"],
                split=cfg["split"],
                asset=cfg["asset"],
                light_preset=cfg["light_preset"],
            )
        return world.reset(
            cfg["scenario"],
            cfg["seed"],
            camera=camera,
            room=room,
            finish=cfg["finish"],
            split=cfg["split"],
            asset=cfg["asset"],
        )

    def reset(self, data: dict) -> dict:
        from .expert import Expert

        scenario = data.get("scenario", "floor/lift")
        if scenario not in set(scenario_ids()):
            raise ValueError(f"Unknown v3 scenario: {scenario}")
        split = data.get("split", "dev")
        if split not in EVAL_SPLITS:
            raise ValueError(f"Unsupported split: {split}")
        valid_assets = assets_for_scenario(scenario, split)
        if not valid_assets:
            raise ValueError(f"Scenario {scenario} has no assets in split {split}")
        asset = data.get("asset") or None
        if asset is not None and asset not in valid_assets:
            raise ValueError(f"Asset {asset} is not eligible for {scenario} ({split})")
        valid_rooms = {r["id"] for r in rooms_for_scenario(scenario)}
        default_room = rooms_for_scenario(scenario)[0]["id"]
        room = data.get("room") or default_room
        if room not in valid_rooms:
            raise ValueError(f"Room {room} does not match scenario {scenario}")
        finish = data.get("finish", "familiar")
        if finish not in ("familiar", "neutral"):
            raise ValueError("Finish must be familiar or neutral")
        light_preset = data.get("light_preset") or None
        if light_preset is not None and light_preset not in LIGHT_PRESETS:
            raise ValueError(f"Unknown light_preset: {light_preset}")
        seed_raw = data.get("seed")
        if seed_raw in (None, ""):
            seed = SPLIT_SEED_BASES.get(split, 64000)
        else:
            seed = int(seed_raw)
        if not 0 <= seed < 2**31:
            raise ValueError("Seed must be in [0, 2^31 - 1]")

        cfg = {
            "scenario": scenario,
            "split": split,
            "seed": seed,
            "room": room,
            "finish": finish,
            "light_preset": light_preset if room.startswith("bv_") else None,
            "asset": asset,
        }
        obs = self._reset_world(cfg, camera="both")
        self.config = cfg
        self.obs = obs
        self.actions = []
        self.expert = Expert(self.world.spec)
        return self._payload(last_action=None)

    def step(self, data: dict) -> dict:
        if self.world is None or self.config is None:
            raise ValueError("Reset an episode first")
        if self.world.ended:
            raise ValueError("Episode has ended; reset to start a new one")
        controller = data.get("controller", "expert")
        if controller == "expert":
            action = np.asarray(self.expert.action(self.world.audit), dtype=np.float64)
        elif controller == "human":
            raw = data.get("action")
            if raw is None:
                raise ValueError("Human controller requires an action vector")
            action = np.asarray(raw, dtype=np.float64)
        else:
            raise ValueError("Controller must be expert or human")
        expected = scenario_action_dim(self.config["scenario"])
        if action.shape != (expected,) or not np.isfinite(action).all():
            raise ValueError(f"Expected {expected} finite action values")
        obs, reward, done, timeout = self.world.step(action)
        self.actions.append([float(v) for v in action])
        self.obs = obs
        return self._payload(
            last_action=[round(float(v), 4) for v in action],
            reward=reward,
            done=done,
            timeout=timeout,
        )

    def observe(self, data: dict) -> dict:
        """Restyle the current episode at the exact same tick (room / finish / lighting)."""
        if self.world is None or self.config is None:
            raise ValueError("Reset an episode first")
        valid_rooms = {r["id"] for r in rooms_for_scenario(self.config["scenario"])}
        room = data.get("room") or self.config["room"]
        finish = data.get("finish") or self.config["finish"]
        light_preset = (
            data["light_preset"] or None
            if "light_preset" in data
            else self.config["light_preset"]
        )
        if room not in valid_rooms:
            raise ValueError(f"Room {room} does not match scenario")
        if finish not in ("familiar", "neutral"):
            raise ValueError("Invalid finish")
        if light_preset is not None and light_preset not in LIGHT_PRESETS:
            raise ValueError("Invalid light_preset")

        # Same room and lighting: native zero-cost same-tick restyle.
        if (
            room == self.config["room"]
            and light_preset == self.config["light_preset"]
        ):
            obs = self.world.observe(room, finish, "both")
            self.config = {**self.config, "finish": finish}
            self.obs = obs
            return self._payload(last_action=self.actions[-1] if self.actions else None)

        # Different room or light preset: rebuild stage and deterministically replay actions.
        new_cfg = {
            **self.config,
            "room": room,
            "finish": finish,
            "light_preset": light_preset if room.startswith("bv_") else None,
        }
        actions = list(self.actions)
        obs = self._reset_world(new_cfg, camera="none" if actions else "both")
        for idx, act in enumerate(actions):
            is_last = idx == len(actions) - 1
            if is_last:
                # Re-enable rendering on final step via observe after stepping
                obs, _, _, _ = self.world.step(act)
                obs = self.world.observe(room, finish, "both")
            else:
                obs, _, _, _ = self.world.step(act)
        self.config = new_cfg
        self.obs = obs
        return self._payload(last_action=actions[-1] if actions else None)

    def _payload(self, *, last_action, reward=0.0, done=False, timeout=False) -> dict:
        audit = self.world.audit
        spec = self.world.spec
        success = bool(audit.get("success", False) or reward > 0.5)
        wrong = bool(audit.get("wrong_target", False))
        timed_out = bool(audit.get("timeout", False) or timeout)
        status = (
            "Success"
            if success
            else "Wrong target"
            if wrong
            else "Timeout"
            if timed_out
            else "Running"
        )
        return {
            "config": self.config,
            "asset": spec.get("asset", ""),
            "skill": spec.get("skill", ""),
            "action_dim": scenario_action_dim(self.config["scenario"]),
            "bimanual": bool(spec.get("bimanual", False)),
            "instruction": self.obs.get("instruction", ""),
            "step": len(self.actions),
            "tick": int(audit.get("tick", 0)),
            "status": status,
            "success": success,
            "wrong_target": wrong,
            "timeout": timed_out,
            "ended": bool(self.world.ended or done or success),
            "head": jpeg(self.obs["head"]),
            "fixed": jpeg(self.obs["fixed"]),
            "cue": jpeg(self.obs["goal_rgb"]),
            "last_action": last_action,
        }


class StudioServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, address, *, live: bool, dataset_dir: Path | None):
        self.live = live
        self.lock = Lock()
        self.arena = LiveV3Arena() if live else None
        self.dataset = DatasetBrowser(dataset_dir)
        self.html = Path(__file__).with_name("interactive_demo.html").read_bytes()
        self.meta = self._build_meta()
        super().__init__(address, StudioHandler)

    def _build_meta(self) -> dict:
        demos = [
            {**row, "url": f"/media/demos/{row['file']}"}
            for row in V3_DEMOS
            if (DOCS_DEMOS / row["file"]).is_file()
        ]
        figures = [
            {"file": name, "title": title, "url": f"/media/figures/{name}"}
            for name, title in V3_FIGURES
            if (DOCS_FIGURES / name).is_file()
        ]
        return {
            "version": "ChildPlay v3",
            "mode": "live" if self.live else "replay-only",
            "live": self.live,
            "scenarios": build_scenario_catalog(),
            "splits": list(EVAL_SPLITS),
            "light_presets": list(LIGHT_PRESETS),
            "live_presets": list(LIVE_PRESETS),
            "demos": demos,
            "figures": figures,
            "metrics": load_metrics(),
            "dataset": self.dataset.summary(),
        }


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _send_bytes(self, body: bytes, mime: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self._send_bytes(body, "application/json; charset=utf-8", status)

    def _serve_file(self, path: Path, mime: str):
        if not path.is_file():
            self.send_error(404)
            return
        size = path.stat().st_size
        range_header = self.headers.get("Range")
        if range_header and range_header.startswith("bytes="):
            start_s, _, end_s = range_header[6:].split(",", 1)[0].partition("-")
            start = int(start_s) if start_s else 0
            end = int(end_s) if end_s else size - 1
            start = max(0, min(start, size - 1))
            end = max(start, min(end, size - 1))
            length = end - start + 1
            self.send_response(206)
            self.send_header("Content-Type", mime)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(length))
            self.end_headers()
            with path.open("rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    chunk = f.read(min(262144, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
            return
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.end_headers()
        with path.open("rb") as f:
            while chunk := f.read(262144):
                self.wfile.write(chunk)

    def do_GET(self):
        parsed = urlsplit(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        try:
            if path == "/":
                return self._send_bytes(self.server.html, "text/html; charset=utf-8")
            if path == "/api/meta":
                return self._send_json(self.server.meta)
            if path == "/api/dataset/episodes":
                split = query["split"][0]
                scenario = query["scenario"][0]
                limit = int(query.get("limit", ["100"])[0])
                return self._send_json(
                    {"episodes": self.server.dataset.list_episodes(split, scenario, limit)}
                )
            if path == "/api/dataset/episode":
                return self._send_json(
                    self.server.dataset.episode_info(
                        query["split"][0], query["scenario"][0], query["ep"][0]
                    )
                )
            if path == "/api/dataset/frame":
                return self._send_json(
                    self.server.dataset.frame(
                        query["split"][0],
                        query["scenario"][0],
                        query["ep"][0],
                        int(query["idx"][0]),
                    )
                )
            if path.startswith("/media/demos/"):
                name = Path(path).name
                if name not in {row["file"] for row in V3_DEMOS}:
                    self.send_error(404)
                    return
                return self._serve_file(DOCS_DEMOS / name, "video/mp4")
            if path.startswith("/media/figures/"):
                name = Path(path).name
                if name not in {f for f, _ in V3_FIGURES}:
                    self.send_error(404)
                    return
                return self._serve_file(DOCS_FIGURES / name, "image/png")
            self.send_error(404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (KeyError, ValueError) as exc:
            self._send_json({"error": str(exc)}, 400)
        except OSError as exc:
            self._send_json({"error": str(exc)}, 500)

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/api/live/reset", "/api/live/step", "/api/live/observe"):
            self.send_error(404)
            return
        if not self.server.live or self.server.arena is None:
            self._send_json(
                {"error": "Live Unreal simulator is disabled (server started in replay-only mode)."},
                400,
            )
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b"{}"
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                raise TypeError("Expected JSON object")
            method_name = path.rsplit("/", 1)[1]
            with self.server.lock:
                try:
                    result = getattr(self.server.arena, method_name)(data)
                except (RuntimeError, OSError):
                    self.server.arena.close()
                    raise
            self._send_json(result)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (KeyError, ValueError, TypeError) as exc:
            self._send_json({"error": str(exc)}, 400)
        except (RuntimeError, OSError) as exc:
            self._send_json({"error": str(exc)}, 500)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--live",
        action="store_true",
        help="Enable live Unreal Engine 5.8.3 ChildPlay v3 arena (requires GPU + Vulkan)",
    )
    mode.add_argument(
        "--replay-only",
        action="store_true",
        help="Serve v3 demos, paper results, and dataset browser only (CPU-only, default)",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=None,
        help="Optional path to v3_dataset directory (auto-detected if omitted)",
    )
    args = parser.parse_args()
    dataset_dir = resolve_dataset_dir(args.dataset)
    with StudioServer((args.host, args.port), live=args.live, dataset_dir=dataset_dir) as server:
        print(
            f"ChildPlay v3 Studio ({server.meta['mode']}) at http://{args.host}:{server.server_port}"
            + (f" | dataset={dataset_dir}" if dataset_dir else " | dataset=none"),
            flush=True,
        )

        def stop(_signum, _frame):
            raise KeyboardInterrupt

        signal.signal(signal.SIGTERM, stop)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if server.arena is not None:
                with server.lock:
                    server.arena.close()


if __name__ == "__main__":
    main()

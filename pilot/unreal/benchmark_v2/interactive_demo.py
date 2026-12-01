"""Serve the frozen ChildPlay benchmark and an optional live Unreal arena."""

import argparse
import base64
import json
import os
import re
import shutil
import signal
import sys
from collections import deque
from functools import lru_cache
from hashlib import file_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from itertools import product
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    __package__ = "pilot.unreal.benchmark_v2"

from . import studio_v2b
from .babyview_envs import home_options

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / "results"
DEMOS = PROJECT / "benchmark_data/v2a/demos"
MEDIA = {"videos": RESULTS / "demo_videos_v2a", "figures": RESULTS / "core_v2a_report"}
MEDIA["homes"] = RESULTS / "babyview_envs_v2b"
HOME_MEDIA = ("babyview_envs_showcase.png", "babyview_envs_tour.mp4")
HOME_SCENARIOS = ("book_nook/reach", "patio/push", "table/reach")
REFERENCE = ("playroom", "familiar", "head")
CONDITIONS = tuple(product(("plain", "playroom"), ("neutral", "familiar")))
CELLS = tuple((*cell, view) for cell in CONDITIONS for view in ("head", "fixed"))
MODES = {
    "babyview": "BabyView DINOv3",
    "web-dinov3": "Web DINOv3",
    "web-dinov2": "Web DINOv2",
    "random": "Random DINOv3",
    "rgb": "Raw RGB",
    "state": "State",
    "blind": "Blind",
}
BUDGETS = (5, 10, 25, 50, 100)
SPLITS = ("novel_start", "instance_test", "category_test", "layout_test", "swap_cue")
PRESETS = (
    (
        "Unseen Category",
        "highchair/push",
        "category_test",
        120001,
        0,
        [
            ("babyview", 50, "studio", "head"),
            ("web-dinov3", 50, "studio", "head"),
        ],
    ),
    (
        "10-Demo Few-Shot",
        "highchair/reach",
        "novel_start",
        100029,
        0,
        [
            ("babyview", 10, "studio", "head"),
            ("web-dinov3", 10, "studio", "head"),
        ],
    ),
    (
        "Studio vs In-Scene Cue Recovery",
        "highchair/lift",
        "novel_start",
        100011,
        1,
        [
            ("babyview", 50, "studio", "head"),
            ("babyview", 50, "in_scene", "head"),
        ],
    ),
    (
        "5 → 100 Learning Progression",
        "floor/push",
        "novel_start",
        100054,
        1,
        [("babyview", budget, "studio", "head") for budget in BUDGETS],
    ),
    (
        "Fixed vs Head Viewpoint",
        "highchair/reach",
        "novel_start",
        100029,
        0,
        [("web-dinov3", 50, "studio", view) for view in ("fixed", "head")],
    ),
)


def read(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def jpeg(pixels):
    from PIL import Image

    output = BytesIO()
    Image.fromarray(pixels).save(output, "JPEG", quality=87)
    return "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode()


def checkpoints():
    """Index released fits whose training or rollout receipt records a checksum."""
    matrix = {}
    for study in ("factorial", "efficiency_transfer", "web_dinov3"):
        root = RESULTS / f"{study}_v2a"
        fits = root / "checkpoints"
        for path in sorted(fits.rglob("*.pt")):
            parts = path.relative_to(fits).with_suffix("").parts
            cue, budget = "studio", 50
            cell = REFERENCE
            if study == "factorial":
                *cell, situation, skill, mode, seed = parts
                receipt_dir = "integrity"
            elif study == "efficiency_transfer":
                if parts[0] == "in_scene":
                    cue, *parts = parts
                budget, situation, skill, mode, seed = parts
                receipt_dir = "training"
            else:
                room, finish, view, budget, cue, situation, skill, seed = parts
                cell, mode = (room, finish, view), "web-dinov3"
                receipt_dir = "training"
            receipt = root / receipt_dir / path.relative_to(fits).with_suffix(".json")
            if receipt.is_file():
                key = (f"{situation}/{skill}", *cell, mode, int(budget), cue, int(seed))
                matrix[key] = (path, receipt)
    return matrix


@lru_cache(maxsize=1)
def examples():
    if not (DEMOS / "manifest.json").is_file():
        return {}
    samples = {}
    for scenario, group in read(DEMOS / "manifest.json")["scenarios"].items():
        entries = sorted(
            (e for e in group["episodes"] if e["replay_verified"]), key=lambda e: e["n"]
        )
        samples[scenario] = entries[len(entries) // 2]
    return samples


@lru_cache(maxsize=2)
def captures(scenario):
    import numpy as np

    episode = examples()[scenario]
    root = DEMOS / scenario / str(episode["seed"])
    result = []
    for room, finish in CONDITIONS:
        path = root / f"{room}-{finish}.npz"
        if digest(path) != episode["file_sha256"][path.name]:
            raise RuntimeError(f"Frozen capture checksum differs: {path}")
        with np.load(path, allow_pickle=False) as saved:
            result.append({key: saved[key] for key in ("head", "fixed", "tick", "cue")})
    with np.load(root / "controls.npz", allow_pickle=False) as controls:
        tick = controls["tick"]
        if len(tick) != episode["n"] or any(
            not np.array_equal(cell["tick"], tick) for cell in result
        ):
            raise RuntimeError("Frozen captures disagree on physics ticks")
    return result


@lru_cache(maxsize=64)
def scrub(scenario, frame):
    episode = examples()[scenario]
    if not 0 <= frame < episode["n"]:
        raise ValueError("Frame is outside this demonstration")
    cells = {}
    for (room, finish), capture in zip(CONDITIONS, captures(scenario), strict=True):
        cells[f"{room}/{finish}"] = {
            view: jpeg(capture[view][frame]) for view in ("head", "fixed")
        } | {"cue": jpeg(capture["cue"])}
    return {
        "scenario": scenario,
        "frame": frame,
        "frame_count": episode["n"],
        "tick": int(captures(scenario)[0]["tick"][frame]),
        "seed": episode["seed"],
        "asset": episode["asset"],
        "cells": cells,
        "cue": cells["playroom/familiar"]["cue"],
    }


def presets():
    return [
        {
            "title": title,
            "variants": [
                {
                    "scenario": scenario,
                    "split": split,
                    "room": "playroom",
                    "finish": "familiar",
                    "view": view,
                    "mode": mode,
                    "budget": budget,
                    "cue_regime": cue,
                    "controller": "policy",
                    "policy_seed": policy_seed,
                    "seed": seed,
                }
                for mode, budget, cue, view in variants
            ],
        }
        for title, scenario, split, seed, policy_seed, variants in PRESETS
    ]


class Arena:
    def __init__(self, matrix, device):
        from . import learning
        from . import run_efficiency_transfer_v2a as task8

        self.learning, self.task8 = learning, task8
        self.matrix, self.device = matrix, device
        self.world = None
        self.obs = None
        self.encoders = {}

    def reset(self, data):
        import numpy as np
        import torch

        from .environment import ChildPlay
        from .expert import Expert

        learning = self.learning
        scenario = data.get("scenario", "floor/reach")
        room, finish = data.get("room", "playroom"), data.get("finish", "familiar")
        view = data.get("view", "head")
        split = "swap_cue" if data.get("swap_cue") else data.get("split", "novel_start")
        cue = data.get("cue_regime", "studio")
        controller = data.get("controller", "expert")
        mode = data.get("mode", "babyview")
        if (
            scenario not in examples()
            and scenario not in HOME_SCENARIOS
            or (room, finish, view) not in CELLS
            or split not in SPLITS
            or cue not in ("studio", "in_scene")
            or controller not in ("human", "expert", "policy")
        ):
            raise ValueError("Unknown rollout configuration")
        if split == "swap_cue" and not scenario.endswith(("/reach", "/lift")):
            raise ValueError("Cue reversal requires reach or lift")
        head = encoder = None
        if controller == "policy":
            key = (
                scenario,
                room,
                finish,
                view,
                mode,
                int(data.get("budget", 50)),
                cue,
                int(data.get("policy_seed", 0)),
            )
            if key not in self.matrix:
                raise ValueError("No released checkpoint for this combination")
            path, receipt = self.matrix[key]
            if digest(path) != read(receipt)["checkpoint_sha256"]:
                raise RuntimeError(f"Checkpoint checksum differs: {path}")
            ck = torch.load(path, map_location="cpu", weights_only=True)
            config = learning.checkpoint_head(ck)
            head = learning.ActionHead(mode, ck["actions"], **config).to(self.device)
            head.load_state_dict(ck["weights"])
            head.eval()
            if mode not in learning.NONVISUAL:
                if mode not in self.encoders:
                    self.encoders[mode] = learning.Features(mode, self.device)
                encoder = self.encoders[mode]
                if cue == "in_scene":
                    encoder = self.task8.InSceneFeatures(encoder)
        simulator_split = "novel_start" if split == "swap_cue" else split
        seed = data.get("seed")
        if seed is None or seed == "":
            if scenario not in examples():
                seed = 100000
            elif split in ("novel_start", "swap_cue"):
                seed = self.task8.starts(scenario, split)[0][0]
            else:
                qualified = {
                    (row["scenario"], row["asset"])
                    for row in read(self.task8.eligibility_file(split))["pairs"]
                    if row["expert_gate"]
                }
                seed = learning.evaluation_starts(scenario, split, 1, qualified)[0][0]
        seed = int(seed)
        if not 0 <= seed < 2**31:
            raise ValueError("Seed must be a nonnegative signed 32-bit integer")
        if self.world is None:
            self.world = ChildPlay(
                timeout=120, log=os.environ.get("CHILD_DEMO_UNREAL_LOG")
            )
        if cue == "in_scene":
            # A held-out asset can lack a crop in this training-only bank.
            cue_world = self.task8.InSceneCueWorld(self.world, scenario)
            self.goal_crop = None
            spec = self.task8.resolve(
                scenario,
                seed,
                room,
                finish,
                simulator_split,
                swap_cue=split == "swap_cue",
            )
            if spec["asset"] not in cue_world.evaluation:
                raise ValueError("No frozen in-scene exemplar for this target")
        else:
            cue_world = self.world
        self.obs = None
        obs = cue_world.reset(
            scenario,
            seed,
            "both",
            room=room,
            finish=finish,
            split=simulator_split,
            swap_cue=split == "swap_cue",
            match_rooms=True,
        )
        self.goal_crop = obs["goal_rgb"] if cue == "in_scene" else None
        self.expert = Expert(self.world.spec)
        self.reset_args = (scenario, seed)
        self.reset_style = {
            "room": room,
            "finish": finish,
            "split": simulator_split,
            "swap_cue": split == "swap_cue",
        }
        self.actions = []
        self.native_states = [dict(self.world.audit)]
        self.head, self.encoder = head, encoder
        self.controller, self.mode, self.view = controller, mode, view
        self.room, self.finish, self.seed, self.cue = room, finish, seed, cue
        self.prev = np.zeros(7, np.float32)
        self.history = deque(maxlen=head.history if head else 1)
        if head:
            self.history.extend(
                np.zeros(learning.PROPRIO_SIZE + head.actions, np.float32)
                for _ in range(head.history)
            )
        self.set_observation(obs, refresh_cue=True)
        return self.response()

    def predict(self):
        import numpy as np
        import torch

        head, learning = self.head, self.learning
        if head is None:
            return None, None, None
        body = learning.body_input(
            self.mode,
            self.obs["proprio"],
            learning.privileged(self.world.audit) if self.mode == "state" else None,
            self.prev,
            encoding=head.body_encoding,
        )
        width = learning.PROPRIO_SIZE + head.actions
        history = (*list(self.history)[1:], body[:width], body[width:])
        attention = None

        def capture_input(module, args):
            nonlocal attention
            # ActionHead concatenates these exact tensors before its MLP.
            signals = args[0][0, -133:]
            attention = {
                "cue_xy": signals[:2].tolist(),
                "cue_peak": signals[2].item(),
                "raw_sim_8x8": signals[3:67].reshape(8, 8).tolist(),
                "learned_xy": signals[67:69].tolist(),
                "learned_sim_8x8": signals[69:].reshape(8, 8).tolist(),
            }

        with torch.inference_mode():
            pixels = (
                self.encoder(learning.policy_frame(self.obs[self.view])[None])
                if self.encoder
                else None
            )
            hook = (
                head.net.register_forward_pre_hook(capture_input)
                if self.encoder
                else None
            )
            try:
                chunk = (
                    head(
                        learning.tensor(np.concatenate(history)[None], self.device),
                        pixels,
                        self.cue_features,
                    )[0]
                    .cpu()
                    .numpy()
                )
            finally:
                if hook:
                    hook.remove()
        if head.action_support == "demo":
            chunk = np.clip(
                chunk, head.action_min.cpu().numpy(), head.action_max.cpu().numpy()
            )
        return chunk, attention, body[:width]

    def set_observation(self, obs, *, refresh_cue=False):
        import torch

        if self.goal_crop is not None:
            obs["goal_rgb"] = self.goal_crop
        self.obs = obs
        if refresh_cue:
            with torch.inference_mode():
                pixels = self.goal_crop
                if pixels is None:
                    pixels = self.learning.cue_frame(obs["goal_rgb"])
                self.cue_features = self.encoder(pixels[None]) if self.encoder else None
        self.prediction = self.predict()

    def observe(self, data):
        self.require_episode()
        room, finish = data.get("room", self.room), data.get("finish", self.finish)
        ended = self.world.ended
        if finish not in ("familiar", "neutral"):
            raise ValueError("Unknown finish")
        allowed = {home["id"] for home in self.room_options()}
        if room not in allowed:
            raise ValueError("Room does not match the active situation")
        if room in (self.world.spec["room"], self.world.spec.get("other_room")):
            obs = self.world.observe(room, finish)
        else:
            original_home = next(
                (
                    option
                    for option in (
                        self.world.spec["room"],
                        self.world.spec.get("other_room"),
                    )
                    if option and option.startswith("bv_")
                ),
                None,
            )
            try:
                obs = self.replay_room(room, finish)
            except (RuntimeError, ValueError):
                try:
                    self.replay_room(self.room, self.finish, alternate=original_home)
                except (RuntimeError, ValueError):
                    self.close()
                raise
        self.world.ended |= ended
        self.room, self.finish = room, finish
        self.set_observation(obs, refresh_cue=True)
        return self.response()

    def room_options(self):
        situation = self.reset_args[0].split("/")[0]
        return [
            {"id": "plain", "title": "Plain"},
            {"id": "playroom", "title": "Playroom"},
            *home_options().get(situation, ()),
        ]

    def replay_room(self, room, finish, alternate=None):
        """Rebuild the alternate stage, then resume at the verified native tick."""
        from .babyview_envs import reset_babyview_env

        style = dict(self.reset_style)
        original = style.pop("room")
        camera = "none" if self.actions else "both"
        home = room if room.startswith("bv_") else alternate
        if home:
            reset_babyview_env(
                self.world,
                *self.reset_args,
                home,
                camera,
                primary_room=original,
                **style,
            )
        else:
            self.world.reset(
                *self.reset_args, camera, room=original, match_rooms=True, **style
            )

        # During rewind no counterfactual images are needed, only exact telemetry.
        def check(expected):
            current = self.world.audit
            if any(
                current[key] != value
                for key, value in expected.items()
                if key != "views"
            ):
                raise RuntimeError(
                    "The room could not be reconstructed at the same physical tick"
                )

        check(self.native_states[0])
        for action, expected in zip(self.actions, self.native_states[1:], strict=True):
            self.world.step(action)
            check(expected)
        return self.world.observe(room, finish)

    def apply_action(self, action):
        self.obs, *_ = self.world.step(action)
        self.actions.append(action.copy())
        self.native_states.append(dict(self.world.audit))

    def require_episode(self):
        if self.obs is None or self.world is None:
            raise ValueError("Reset the arena first")

    def step(self, data):
        import numpy as np

        self.require_episode()
        if self.world.ended:
            raise ValueError("Reset the finished episode first")
        decision_attention = None
        if self.controller == "policy":
            chunk, decision_attention, body = self.prediction
            self.history.append(body)
            scale = self.learning.ACTION_SCALE[: self.head.actions]
            for index, action in enumerate(chunk[: self.head.exec_steps]):
                if index and self.head.history > 1:
                    self.history.append(
                        self.learning.body_input(
                            "blind",
                            self.obs["proprio"],
                            None,
                            self.prev,
                            encoding=self.head.body_encoding,
                        )
                    )
                applied = action * scale
                self.apply_action(applied)
                self.prev = action
                if self.world.ended:
                    break
        else:
            chunk = None
            applied = (
                self.expert.action(self.world.audit)
                if self.controller == "expert"
                else np.asarray(data["action"], dtype=float)
            )
            self.apply_action(applied)
        self.set_observation(self.obs)
        return self.response(chunk, applied, decision_attention)

    def response(self, chunk=None, action=None, decision_attention=None):
        audit = self.world.audit
        outcomes = (
            ("success", "Success"),
            ("wrong_target", "Wrong target"),
            ("timeout", "Timeout"),
        )
        return dict(
            **{view: jpeg(self.obs[view]) for view in ("head", "fixed")},
            cue=jpeg(self.obs["goal_rgb"]),
            proprio=self.obs["proprio"].tolist(),
            status=next(
                (label for key, label in outcomes if audit.get(key)), "Playing"
            ),
            ended=self.world.ended,
            tick=audit["tick"],
            step=audit["step"],
            room=self.room,
            rooms=self.room_options(),
            finish=self.finish,
            view=self.view,
            seed=self.seed,
            cue_regime=self.cue,
            asset=self.world.spec["asset"],
            attention=self.prediction[1],
            decision_attention=decision_attention,
            action_chunk=chunk.tolist() if chunk is not None else None,
            action=action.tolist() if action is not None else None,
        )

    def close(self):
        if self.world is not None:
            self.world.close()
            self.world = None
            self.obs = None


class StudioServer(ThreadingHTTPServer):
    def __init__(self, address, live, device):
        self.lock = Lock()
        matrix = checkpoints()
        self.arena = Arena(matrix, device) if live else None
        self.suite = studio_v2b.LiveSuite() if live else None
        videos = read(MEDIA["videos"] / "video_manifest.json")["videos"]
        self.meta = {
            "mode": "live" if live else "replay-only",
            "scenarios": list(examples()),
            "arena_scenarios": list(dict.fromkeys((*examples(), *HOME_SCENARIOS))),
            "babyview_homes": home_options(),
            "home_media": [
                name for name in HOME_MEDIA if (MEDIA["homes"] / name).is_file()
            ],
            "demos": {s: e["n"] for s, e in examples().items()},
            "cells": CELLS,
            "modes": MODES,
            "budgets": BUDGETS,
            "splits": SPLITS,
            "checkpoint_fields": (
                "scenario",
                "room",
                "finish",
                "view",
                "mode",
                "budget",
                "cue_regime",
                "policy_seed",
            ),
            "checkpoints": list(matrix),
            "presets": presets(),
            "metrics": read(MEDIA["figures"] / "unified_metrics.json"),
            "video_preview": (MEDIA["videos"] / "demo_videos_preview.png").is_file(),
            "videos": [
                {k: video[k] for k in ("file", "title", "duration_seconds")}
                for video in videos
                if (MEDIA["videos"] / video["file"]).is_file()
            ],
            "figures": sorted(p.name for p in MEDIA["figures"].glob("fig*.png")),
        }
        self.metadata = json.dumps(self.meta, separators=(",", ":")).encode()
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    def send_headers(self, status, content_type, length, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        for key, value in (extra or {}).items():
            self.send_header(key, str(value))
        self.end_headers()

    def reply(self, body, status=200, content_type="application/json"):
        self.send_headers(status, content_type, len(body))
        self.wfile.write(body)

    def json(self, value, status=200):
        self.reply(json.dumps(value, allow_nan=False).encode(), status)

    def do_GET(self):
        url = urlsplit(self.path)
        try:
            if url.path == "/":
                self.reply(
                    Path(__file__).with_suffix(".html").read_bytes(),
                    content_type="text/html; charset=utf-8",
                )
            elif url.path == "/api/meta":
                self.reply(self.server.metadata)
            elif url.path == "/api/v2b/meta":
                self.json(studio_v2b.metadata())
            elif url.path in ("/api/v2b/home", "/api/v2b/buffer", "/api/v2b/graph"):
                query = parse_qs(url.query)
                view = query.get("view", ["head"])[0]
                if url.path.endswith("/home"):
                    self.json(
                        {"image": jpeg(studio_v2b.home_frame(query["id"][0], view))}
                    )
                elif url.path.endswith("/buffer"):
                    frame = int(query.get("frame", ["0"])[0])
                    self.json(
                        {
                            "image": jpeg(
                                studio_v2b.hybrid_frame(
                                    query["channel"][0], view, frame
                                )
                            )
                        }
                    )
                else:
                    self.json(studio_v2b.evaluation.hybrid_reference()["scene_graph"])
            elif url.path == "/api/scrub":
                query = parse_qs(url.query)
                self.json(
                    scrub(
                        query.get("scenario", ["floor/reach"])[0],
                        int(query.get("frame", ["0"])[0]),
                    )
                )
            elif url.path.startswith("/media/"):
                self.media(url.path)
            else:
                self.json({"error": "Unknown route"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (KeyError, ValueError) as exc:
            self.json({"error": str(exc)}, 400)
        except (OSError, RuntimeError) as exc:
            self.json({"error": str(exc)}, 500)

    def media(self, url):
        match = re.fullmatch(r"/media/(videos|figures|homes|v2b)/([\w.-]+)", url)
        if not match:
            return self.json({"error": "Unknown media"}, 404)
        kind, name = match.groups()
        allowed = (
            studio_v2b.MEDIA
            if kind == "v2b"
            else self.server.meta["figures"]
            if kind == "figures"
            else HOME_MEDIA
            if kind == "homes"
            else [
                "demo_videos_preview.png",
                *(video["file"] for video in self.server.meta["videos"]),
            ]
        )
        if name not in allowed:
            return self.json({"error": "Unknown media"}, 404)
        path = studio_v2b.MEDIA[name] if kind == "v2b" else MEDIA[kind] / name
        if not path.is_file():
            return self.json({"error": "Unknown media"}, 404)
        mime = {".mp4": "video/mp4", ".webm": "video/webm"}.get(
            path.suffix, "image/png"
        )
        with path.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            start, end, status = 0, size - 1, 200
            headers = {"Accept-Ranges": "bytes"}
            requested = self.headers.get("Range")
            if requested:
                span = re.fullmatch(r"bytes=(\d*)-(\d*)", requested)
                if span and any(span.groups()):
                    first, last = span.groups()
                    start = int(first) if first else max(0, size - int(last))
                    end = min(end, int(last)) if first and last else end
                if not span or not any(span.groups()) or not 0 <= start <= end:
                    self.send_headers(
                        416, mime, 0, {"Content-Range": f"bytes */{size}"}
                    )
                    return
                status = 206
                headers["Content-Range"] = f"bytes {start}-{end}/{size}"
            remaining = end - start + 1
            self.send_headers(status, mime, remaining, headers)
            if status == 200:
                shutil.copyfileobj(stream, self.wfile, length=256 * 1024)
            else:
                stream.seek(start)
                while remaining:
                    block = stream.read(min(remaining, 256 * 1024))
                    if not block:
                        break
                    self.wfile.write(block)
                    remaining -= len(block)

    def do_POST(self):
        endpoint = urlsplit(self.path).path
        if endpoint not in (
            "/api/reset",
            "/api/observe",
            "/api/step",
            "/api/v2b/answer",
            "/api/v2b/reset",
            "/api/v2b/step",
        ):
            return self.json({"error": "Unknown route"}, 404)
        arena = (
            self.server.suite if endpoint.startswith("/api/v2b/") else self.server.arena
        )
        if arena is None and endpoint != "/api/v2b/answer":
            return self.json({"error": "This endpoint requires --live"}, 409)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 8192:
                raise ValueError("Invalid request length")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise TypeError("Expected a JSON object")
            if endpoint == "/api/v2b/answer":
                valid = {row["id"]: row for row in studio_v2b.examples().values()}
                row = valid[data["id"]]
                if data.get("answer") not in row["options"]:
                    raise ValueError("Select one of the offered answers")
                return self.json({"correct": data["answer"] == row["answer"]})
            with self.server.lock:
                try:
                    result = getattr(arena, endpoint.rsplit("/", 1)[1])(data)
                except (RuntimeError, OSError):
                    arena.close()
                    raise
            self.json(result)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (KeyError, ValueError, TypeError) as exc:
            self.json({"error": str(exc)}, 400)
        except (RuntimeError, OSError) as exc:
            self.json({"error": str(exc)}, 500)


def live_smoke(server, receipt):
    import math
    import socket
    from datetime import datetime, timezone

    from PIL import Image

    url = f"http://127.0.0.1:{server.server_port}"
    cases = []

    def post(endpoint, data):
        request = Request(
            f"{url}/api/{endpoint}",
            data=json.dumps(data).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=240) as response:
            assert response.status == 200
            result = json.load(response)
        for key in ("head", "fixed", "cue"):
            with Image.open(
                BytesIO(base64.b64decode(result[key].split(",", 1)[1]))
            ) as im:
                assert im.format == "JPEG" and any(
                    lo < hi for lo, hi in im.getextrema()
                ), key
        return result

    def check_attention(attention):
        for name in ("raw_sim_8x8", "learned_sim_8x8"):
            assert len(attention[name]) == 8
            assert all(
                len(row) == 8 and all(map(math.isfinite, row))
                for row in attention[name]
            )
        for name in ("cue_xy", "learned_xy"):
            assert len(attention[name]) == 2
            assert all(math.isfinite(v) and -1 <= v <= 1 for v in attention[name])
        assert math.isfinite(attention["cue_peak"])

    try:
        for controller, mode, cue in (
            ("policy", "babyview", "studio"),
            ("policy", "babyview", "in_scene"),
            ("policy", "web-dinov3", "studio"),
            ("expert", None, "studio"),
            ("human", None, "studio"),
        ):
            initial = post(
                "reset",
                {
                    "controller": controller,
                    "mode": mode,
                    "cue_regime": cue,
                    "scenario": "floor/reach",
                },
            )
            altered = post("observe", {"room": "plain", "finish": "neutral"})
            assert (
                altered["tick"] == initial["tick"]
                and altered["step"] == initial["step"]
            )
            assert (
                altered["head"] != initial["head"]
                and altered["fixed"] != initial["fixed"]
            )
            step = post("step", {"action": [1.8, 0, 0, 0, 0, 0, 1]})
            assert step["tick"] > initial["tick"]
            assert (step["room"], step["finish"]) == ("plain", "neutral")
            if controller == "policy":
                for attention in (
                    initial["attention"],
                    altered["attention"],
                    step["attention"],
                    step["decision_attention"],
                ):
                    check_attention(attention)
                assert len(step["action_chunk"]) == 4
                assert all(
                    len(row) == 7 and all(map(math.isfinite, row))
                    for row in step["action_chunk"]
                )
            cases.append(
                {
                    "controller": controller,
                    "mode": mode,
                    "cue_regime": cue,
                    "seed": initial["seed"],
                    "reset_tick": initial["tick"],
                    "observe_tick": altered["tick"],
                    "step_tick": step["tick"],
                    "status": step["status"],
                    "http_status": 200,
                }
            )
            print("Verified", cases[-1], flush=True)
        from . import sanity_v2a

        device, adapter = sanity_v2a.vulkan_log_device(server.arena.world.log, "ailab")
        assert adapter == int(os.environ["CHILD_VULKAN_ADAPTER"])
        result = {
            "verified": True,
            "cases": cases,
            "node": socket.gethostname(),
            "gpu": device,
            "vulkan_adapter": adapter,
            "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "unreal_log": str(server.arena.world.log),
        }
        tmp = receipt.with_suffix(".tmp")
        tmp.write_text(json.dumps(result, indent=2) + "\n")
        tmp.replace(receipt)
    finally:
        server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--replay-only", action="store_true")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--smoke-receipt", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.smoke_receipt and not args.live:
        parser.error("--smoke-receipt requires --live")
    with StudioServer((args.host, args.port), args.live, args.device) as server:
        print(
            f"ChildPlay {server.meta['mode']} at http://{args.host}:{server.server_port}",
            flush=True,
        )

        def stop(signum, _frame):
            raise KeyboardInterrupt

        signal.signal(signal.SIGTERM, stop)
        try:
            if args.smoke_receipt:
                worker = Thread(target=server.serve_forever, daemon=True)
                worker.start()
                live_smoke(server, args.smoke_receipt)
                worker.join()
            else:
                server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if server.arena is not None:
                with server.lock:
                    server.arena.close()
                    server.suite.close()


if __name__ == "__main__":
    main()

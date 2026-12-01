"""A synchronous Linux client for the native UE 5.8.3 task, with one world per worker."""

import json
import os
import socket
import shlex
import subprocess
import tempfile
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1] / "ChildReach.uproject"
DEFAULT_ENGINE = PROJECT.parents[3] / "egogen/external/unreal/UE_5.8.3"
VIEWS = {"none": 0, "head": 1, "fixed": 2, "both": 3}
TASKS = ("reach", "push")
FINISHES = ("plain", "banded", "toy", "neutral")
ASSETS = ("cube", "baby_car", "bunny_racer", "crayon_box")
ACTION_CM = 1.8


class ChildReach:
    """The policy receives only images and hand state. Evaluators may inspect audit."""

    game_mode = "ChildReachMode"
    observation_header_limit = 4096

    def __init__(
        self, *, render=True, engine=None, log=None, timeout=180, extra_flags=()
    ):
        engine = Path(engine or os.environ.get("UE_ROOT", DEFAULT_ENGINE))
        editor = engine / "Engine/Binaries/Linux/UnrealEditor"
        self.render = render
        self.ended = True
        self.audit = {}
        self.log = (
            Path(log)
            if log
            else Path(tempfile.mkdtemp(prefix="childreach-")) / "unreal.log"
        )
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.log = self.log.resolve()
        self.sock, child = socket.socketpair()
        self.sock.settimeout(timeout)
        self.reader = self.sock.makefile("rb")
        flags = (
            ["-RenderOffscreen", "-vulkan"]
            if render
            else ["-nullrhi", "-ReachGeometryControl"]
        )
        args = [
            str(editor),
            str(PROJECT),
            f"/Engine/Maps/Entry?game=/Script/ChildReach.{self.game_mode}",
            "-game",
            *flags,
            "-nosound",
            "-unattended",
            "-NoSplash",
            "-NoCrashDialog",
            "-usefixedtimestep",
            "-fps=30",
            "-ResX=384",
            "-ResY=288",
            f"-abslog={self.log}",
            f"-ReachClientFD={child.fileno()}",
            *shlex.split(os.environ.get("CHILD_BENCH_FLAGS", "")),
            *extra_flags,
        ]
        try:
            self.process = subprocess.Popen(
                args,
                pass_fds=(child.fileno(),),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
        except BaseException:
            self.reader.close()
            self.sock.close()
            raise
        finally:
            child.close()

    def _exchange(self, command):
        try:
            self.sock.sendall((command + "\n").encode("ascii"))
            line = self.reader.readline(self.observation_header_limit)
            if not line.endswith(b"\n"):
                raise ConnectionError("Unreal closed the observation stream")
            status = json.loads(line)
            obs = {
                "proprio": np.asarray(
                    status["hand_state"] if "hand_state" in status else status["tip"] + status["command"] + status["velocity"], np.float32
                )
            }
            for bit, key in [(1, "head"), (2, "fixed")]:
                if status["views"] & bit:
                    buf = self.reader.read(384 * 288 * 4)
                    if len(buf) != 384 * 288 * 4:
                        raise ConnectionError("Incomplete camera frame")
                    obs[key] = (
                        np.frombuffer(buf, np.uint8)
                        .reshape(288, 384, 4)[:, :, 2::-1]
                        .copy()
                    )
            self.audit = status
            self.ended = bool(status["success"] or status["timeout"])
            return obs
        except (OSError, ValueError) as exc:
            self.close()
            raise RuntimeError(f"Unreal client failed. See {self.log}") from exc

    def reset(
        self, seed, task="reach", finish="plain", views=None, asset="cube", shift=0
    ):
        views = ("both" if self.render else "none") if views is None else views
        if not isinstance(seed, (int, np.integer)) or not 0 <= seed < 2**31:
            raise ValueError("seed must be a nonnegative signed 32-bit integer")
        if views not in VIEWS or (not self.render and views != "none"):
            raise ValueError("Requested camera is unavailable")
        if asset != "cube" and finish == "photo":
            finish = "plain"
        if (asset != "cube" and finish not in ("plain", "neutral")) or (
            asset == "cube" and finish == "neutral"
        ):
            raise ValueError(
                "Scans support photo and neutral finishes. Cubes support plain, banded and toy."
            )
        command = (
            f"reset {seed} {TASKS.index(task)} {FINISHES.index(finish)} {VIEWS[views]}"
        )
        if shift:
            if task != "reach" or asset != "cube" or shift not in (-1, 1):
                raise ValueError("A shift of -1 or +1 requires cube reach")
            return self._exchange(command + f" 0 {shift}")
        return self._exchange(
            command if asset == "cube" else command + f" {ASSETS.index(asset)}"
        )

    def step(self, delta_cm):
        if self.ended:
            raise RuntimeError("Call reset before stepping a finished episode")
        delta = np.asarray(delta_cm, np.float64)
        if delta.shape != (3,) or not np.isfinite(delta).all():
            raise ValueError("action must be a finite 3-vector")
        obs = self._exchange("step " + " ".join(f"{v:.8f}" for v in delta))
        return (
            obs,
            float(self.audit["success"]),
            bool(self.audit["success"]),
            bool(self.audit["timeout"]),
        )

    def close(self):
        self.ended = True
        if self.sock.fileno() >= 0:
            self.reader.close()
            self.sock.close()
        try:
            self.process.wait(timeout=6)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

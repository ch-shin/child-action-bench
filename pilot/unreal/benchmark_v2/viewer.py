"""Serve a local, interactive controller for one Unreal world."""

import argparse, base64, io, json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from PIL import Image
from .capture import pair
from .catalog import scenario_ids, eligible_categories, ROUTES, SPLITS
from .environment import ChildPlay
from .expert import Expert


def encode(image):
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=89)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--crawl-rig",
        action="store_true",
        help="Open the viewer directly on the skeletal crawl-to-reach pilot",
    )
    parser.add_argument(
        "--body-review",
        action="store_true",
        help="Use the close body camera in the external view",
    )
    args = parser.parse_args()
    flags = ["-PlayCrawlRig"]
    scenarios = list(scenario_ids())
    if args.crawl_rig:
        scenarios.remove("crawl/reach")
        scenarios.insert(0, "crawl/reach")
    if args.body_review:
        flags.append("-PlayBodyReview")
    with ChildPlay(extra_flags=flags) as env:
        expert = None

        class Handler(BaseHTTPRequestHandler):
            def reply(self, code, mime, data):
                self.send_response(code)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if self.path == "/":
                    self.reply(
                        200,
                        "text/html; charset=utf-8",
                        Path(__file__).with_name("viewer.html").read_bytes(),
                    )
                elif self.path == "/options":
                    options = {}
                    for scenario in scenarios:
                        sit, skill = scenario.split("/")
                        options[scenario] = {}
                        for split in ("dev", "train", "instance_test", "category_test"):
                            keys = [
                                f"{cat}_{v}"
                                for cat in eligible_categories(
                                    ROUTES.get(sit, sit), skill, split
                                )
                                for v in SPLITS[split]
                            ]
                            if skill != "open":
                                keys += ["cuboid_0", "cylinder_0"]
                            options[scenario][split] = keys
                    self.reply(200, "application/json", json.dumps(options).encode())
                elif self.path == "/scenarios":
                    self.reply(
                        200,
                        "application/json",
                        json.dumps(list(scenario_ids())).encode(),
                    )
                else:
                    self.send_error(404)

            def do_POST(self):
                nonlocal expert
                try:
                    n = int(self.headers.get("Content-Length", "0"))
                    if not 0 < n <= 2048:
                        raise ValueError("invalid request length")
                    a = json.loads(self.rfile.read(n))
                    if self.path == "/reset":
                        asset = a.get("asset") or None
                        geometry = "catalog"
                        if asset in ("cuboid_0", "cylinder_0"):
                            geometry = asset.split("_")[0]
                            asset = None
                        obs = env.reset(
                            a["scenario"],
                            int(a["seed"]),
                            "both",
                            room=a["room"],
                            finish=a["finish"],
                            split=a.get("split", "dev"),
                            asset=asset,
                            geometry=geometry,
                        )
                        expert = Expert(env.spec)
                    elif self.path == "/step" and expert is not None:
                        obs, *_ = env.step(
                            expert.action(env.audit) if a.get("expert") else a["action"]
                        )
                    else:
                        raise ValueError("reset the environment first")
                    result = dict(
                        frame=encode(pair(obs)),
                        cue=encode(Image.fromarray(obs["goal_rgb"])),
                        decision=env.audit["step"],
                        skeletal_rig="crawl_rig" in env.audit,
                        asset=env.spec["asset"],
                        status=(
                            "Success"
                            if env.audit["success"]
                            else (
                                "Wrong target"
                                if env.audit["wrong_target"]
                                else "Timeout" if env.audit["timeout"] else "Playing"
                            )
                        ),
                        ended=env.ended,
                    )
                    self.reply(200, "application/json", json.dumps(result).encode())
                except (ValueError, KeyError, TypeError, RuntimeError) as exc:
                    self.reply(400, "text/plain", str(exc).encode())

            def log_message(self, *args):
                pass

        with HTTPServer(("127.0.0.1", args.port), Handler) as http:
            print(f"ChildPlay at http://127.0.0.1:{args.port}", flush=True)
            http.serve_forever()


if __name__ == "__main__":
    main()

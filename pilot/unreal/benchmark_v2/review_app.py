"""Serve the private ecological-validity coding forms on loopback."""

import argparse
import csv
import fcntl
import hashlib
import json
import mimetypes
import os
import random
import re
import tempfile
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .review_results import FIELDS, summarize

DEFAULT_REVIEW = Path("/scratch/gpfs/BRENDEN/changho/.childplay-review-v2")
RESULTS = Path(__file__).resolve().parents[1] / "results"
IDENTITY = ("candidate_situation", "video", "start_seconds")
COLUMNS = (*IDENTITY, "middle_frame", *FIELDS, "notes")
SITUATIONS = ("floor", "highchair", "book_nook", "patio", "shelf", "stroller", "table")
TARGET = 40
ANSWERS = ("yes", "no", "unclear")


def item_id(row):
    key = tuple(row[field] for field in IDENTITY)
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


def read_form(path):
    with path.open(newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError("Unexpected review CSV header")
        rows = {}
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Malformed review CSV row")
            key = item_id(row)
            if key in rows:
                raise ValueError("Duplicate source in review CSV")
            rows[key] = row
        return rows


def write_form(path, rows):
    with tempfile.NamedTemporaryFile(
        mode="w", newline="", dir=path.parent, delete=False
    ) as out:
        pending = Path(out.name)
        try:
            writer = csv.DictWriter(out, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
            out.flush()
            os.fsync(out.fileno())
            os.replace(pending, path)
        finally:
            pending.unlink(missing_ok=True)


def complete(row):
    return all(row[field].strip() for field in FIELDS)


def demo_form():
    return [
        dict.fromkeys(COLUMNS, "")
        | dict(
            candidate_situation=situation,
            video=f"synthetic_{situation}_{index:02}",
            start_seconds="0",
            middle_frame=f"/synthetic/group_{index % 8}/frame_{index}.jpg",
        )
        for situation in SITUATIONS
        for index in range(TARGET)
    ]


def references():
    """Index generated ChildPlay evidence by situation."""
    media = {}
    cards = {}
    evidence = RESULTS / "visual_fix_v2a" / "evidence"
    for situation in SITUATIONS:
        card = cards[situation] = {}
        stills = sorted(evidence.glob(f"{situation}_*_contact_head_*.png"))
        stills.sort(key=lambda path: not path.name.startswith(f"{situation}_reach_"))
        for head in stills:
            fixed = head.with_name(
                head.name.replace("_contact_head_", "_contact_fixed_")
            )
            if fixed.is_file():
                match = re.fullmatch(
                    rf"{situation}_([^_]+)_(.+)_\d+_contact_head_.+\.png", head.name
                )
                if match is None:
                    continue
                skill, asset = match.groups()
                card.update(skill=skill, object=asset)
                for view, path in (("head", head), ("fixed", fixed)):
                    key = f"{situation}-{view}"
                    media[key] = path
                    card[view] = f"/media?reference={key}"
                break
        episodes = sorted(
            (RESULTS / "benchmark_v2").glob(f"{situation}_*/episode.json")
        )
        episode = next(
            (path for path in episodes if path.parent.name == f"{situation}_reach"),
            episodes[0] if episodes else None,
        )
        if episode is None:
            continue
        config = json.loads(episode.read_text())["config"]
        card.update(clip_skill=config["skill"], clip_object=config["asset"])
        for name, filename in (("clip", "replay.mp4"), ("preview", "start.jpg")):
            path = episode.with_name(filename)
            if path.is_file():
                key = f"{situation}-{name}"
                media[key] = path
                card[name] = f"/media?reference={key}"
    return cards, media


class Review:
    def __init__(self, directory, babyview, demo):
        self.directory = directory
        self.babyview = babyview
        self.demo = demo
        self.cards, self.media = references()
        self.html = Path(__file__).with_suffix(".html").read_bytes()
        with self.lock():
            for reviewer in ("1", "2"):
                path = self.form(reviewer)
                if demo and not path.exists():
                    rows = demo_form()
                    random.Random(934 + int(reviewer)).shuffle(rows)
                    write_form(path, rows)
                read_form(path)

    @contextmanager
    def lock(self):
        with (self.directory / ".review-app.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def form(self, reviewer):
        if not isinstance(reviewer, str) or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}", reviewer
        ):
            raise ValueError(
                "Use 1–40 letters, digits, underscores or hyphens for the reviewer ID"
            )
        return self.directory / f"reviewer_{reviewer}.csv"

    def rows(self, reviewer):
        path = self.form(reviewer)
        if path.exists():
            return read_form(path)
        rows = list(read_form(self.form("1")).items())
        random.Random(reviewer).shuffle(rows)
        return {key: row | dict.fromkeys((*FIELDS, "notes"), "") for key, row in rows}

    def frame(self, row):
        if self.babyview is None:
            return None
        path = Path(row["middle_frame"])
        if not path.is_absolute():
            path = self.babyview / path
        path = path.resolve()
        if (
            path.is_relative_to(self.babyview)
            and path.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
            and path.is_file()
        ):
            return path
        return None

    def items(self, reviewer):
        rows = self.rows(reviewer)
        return {
            "demo": self.demo,
            "babyview_enabled": self.babyview is not None,
            "items": [
                {
                    "id": key,
                    "situation": row["candidate_situation"],
                    "ratings": {field: row[field] for field in FIELDS},
                    "notes": row["notes"],
                    "frame": (
                        f"/media?reviewer={reviewer}&item={key}"
                        if self.frame(row)
                        else None
                    ),
                    "reference": self.cards.get(row["candidate_situation"], {}),
                }
                for key, row in rows.items()
            ],
        }

    def rate(self, body):
        if not isinstance(body, dict):
            raise ValueError("Expected a rating object")
        reviewer, key = body.get("reviewer"), body.get("item")
        changes = body.get("changes")
        if (
            not isinstance(key, str)
            or not isinstance(changes, dict)
            or not changes
            or changes.keys() - {*FIELDS, "notes"}
        ):
            raise ValueError("Specify an item and rubric fields or notes")
        for field, value in changes.items():
            if not isinstance(value, str) or len(value) > 1000:
                raise ValueError("Use text of at most 1,000 characters")
            if field == "notes":
                continue
            if field == "support_posture":
                changes[field] = value.strip()
            elif value not in (*ANSWERS, ""):
                raise ValueError("Choose yes, no or unclear")
        with self.lock():
            rows = self.rows(reviewer)
            if key not in rows:
                raise ValueError("Unknown item")
            rows[key].update(changes)
            write_form(self.form(reviewer), rows.values())
        return {"saved": True, "complete": complete(rows[key])}

    def summary(self):
        with self.lock():
            forms = [self.rows(reviewer) for reviewer in ("1", "2")]
        return summarize(
            *[
                {tuple(row[field] for field in IDENTITY): row for row in rows.values()}
                for rows in forms
            ]
        )


class Handler(BaseHTTPRequestHandler):
    @property
    def review(self):
        return self.server.review

    def log_message(self, *_args):
        pass

    def respond(self, status, kind, size, **extra):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
        )
        for key, value in extra.items():
            self.send_header(key.replace("_", "-"), value)
        self.end_headers()

    def json(self, data, status=200, **extra):
        payload = (json.dumps(data, indent=2) + "\n").encode()
        self.respond(status, "application/json", len(payload), **extra)
        self.wfile.write(payload)

    def local_request(self):
        authority = f"127.0.0.1:{self.server.server_port}"
        origin = self.headers.get("Origin")
        if self.headers.get("Host") != authority or (
            origin and origin != f"http://{authority}"
        ):
            self.json({"error": "Open the app through its loopback URL"}, 403)
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        reviewer = query.get("reviewer", ["1"])[0]
        try:
            if url.path == "/":
                self.respond(200, "text/html; charset=utf-8", len(self.review.html))
                self.wfile.write(self.review.html)
            elif url.path == "/api/items":
                self.json(self.review.items(reviewer))
            elif url.path in ("/api/summary", "/api/export"):
                summary = self.review.summary()
                if url.path == "/api/export":
                    name = (
                        "demo_annotation_review.json"
                        if self.review.demo
                        else "annotation_review.json"
                    )
                    self.json(
                        summary, Content_Disposition=f'attachment; filename="{name}"'
                    )
                else:
                    gates = {
                        sit: "pass"
                        if summary.get(sit, {}).get("double_coded") == TARGET
                        and summary[sit]["sampled"] == TARGET
                        else "pending"
                        for sit in ("floor", "highchair")
                    }
                    self.json({"summary": summary, "gate": gates})
            elif url.path == "/media":
                path = self.review.media.get(query.get("reference", [""])[0])
                if path is None and self.review.babyview is not None:
                    row = self.review.rows(reviewer).get(query.get("item", [""])[0])
                    path = self.review.frame(row) if row else None
                if path is None:
                    self.json({"error": "Media unavailable"}, 404)
                else:
                    self.stream(path)
            else:
                self.json({"error": "Unknown route"}, 404)
        except (ValueError, OSError):
            self.json({"error": "Unable to read the requested review data"}, 400)

    def stream(self, path):
        with path.open("rb") as source:
            size = os.fstat(source.fileno()).st_size
            start, end, status = 0, size - 1, 200
            headers = {"Accept_Ranges": "bytes"}
            requested = self.headers.get("Range")
            if requested:
                match = re.fullmatch(r"bytes=(\d*)-(\d*)", requested)
                if match and match[1]:
                    start = int(match[1])
                    end = min(int(match[2]), end) if match[2] else end
                elif match and match[2]:
                    start = max(0, size - int(match[2]))
                else:
                    start = size
                if start > end:
                    self.respond(416, "text/plain", 0, Content_Range=f"bytes */{size}")
                    return
                status = 206
                headers["Content_Range"] = f"bytes {start}-{end}/{size}"
            remaining = end - start + 1
            self.respond(status, mimetypes.guess_type(path)[0], remaining, **headers)
            source.seek(start)
            try:
                while remaining and (chunk := source.read(min(remaining, 65536))):
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                return

    def do_POST(self):
        if not self.local_request():
            return
        if self.path != "/api/rate":
            self.json({"error": "Unknown route"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if (
                self.headers.get_content_type() != "application/json"
                or not 0 < length <= 16384
            ):
                raise ValueError("Send a JSON rating of at most 16 KiB")
            self.json(self.review.rate(json.loads(self.rfile.read(length))))
        except ValueError as error:
            self.json({"error": str(error)}, 400)
        except OSError:
            self.json({"error": "Could not save rating"}, 500)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    directory = parser.add_mutually_exclusive_group()
    directory.add_argument("--review-dir", type=Path, default=DEFAULT_REVIEW)
    directory.add_argument("--demo-dir", type=Path)
    parser.add_argument("--babyview-root", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    demo = args.demo_dir is not None
    path = (args.demo_dir or args.review_dir).resolve()
    if demo:
        if path == DEFAULT_REVIEW.resolve() or path.is_relative_to(
            DEFAULT_REVIEW.resolve()
        ):
            parser.error("Use a separate directory for demo data")
        path.mkdir(parents=True, exist_ok=True)
        marker = path / ".review-app-demo"
        if not marker.exists():
            if any(path.iterdir()):
                parser.error("Use an empty directory for a new demo")
            marker.touch(exist_ok=False)
    elif (path / ".review-app-demo").exists():
        parser.error("Open this directory with --demo-dir")
    root = args.babyview_root.resolve() if args.babyview_root else None
    if root is not None and not root.is_dir():
        parser.error("--babyview-root must be a directory")
    try:
        review = Review(path, root, demo)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.review = review
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

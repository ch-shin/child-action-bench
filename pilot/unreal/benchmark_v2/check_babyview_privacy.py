"""Check release files against source identifiers without exposing any matches."""

import argparse
import json
import mmap
import os
from pathlib import Path
import re
import subprocess

IMAGE_NAME = re.compile(
    rb"(?<![A-Za-z0-9_.-])[A-Za-z0-9_.-]+\.(?:jpg|jpeg|png)\b", re.IGNORECASE
)
SESSION_ID = re.compile(rb"\bS(?:\d{8}|\d{4})\b")
RAW_PATH = re.compile(rb"/BabyViewImages(?:[/\s\"']|$)")


def scan(root, paths):
    candidates = set()
    ids = set()
    path_hits = 0
    files = 0
    for path in sorted(paths):
        encoded = os.fsencode(path)
        candidates.update(match[0] for match in IMAGE_NAME.finditer(encoded))
        ids.update(match[0] for match in SESSION_ID.finditer(encoded))
        path_hits += bool(RAW_PATH.search(encoded))
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            continue
        files += 1
        with (
            path.open("rb") as stream,
            mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data,
        ):
            candidates.update(match[0] for match in IMAGE_NAME.finditer(data))
            ids.update(match[0] for match in SESSION_ID.finditer(data))
            path_hits += sum(1 for _ in RAW_PATH.finditer(data))
    matches, subject_ids = set(), set()
    for collection in ("BV", "BVPreschool"):
        with os.scandir(os.fsencode(root / collection)) as sessions:
            for session in sessions:
                if session.is_dir(follow_symlinks=False):
                    if SESSION_ID.fullmatch(session.name):
                        subject_ids.update((session.name[:5], session.name))
                    # Releases contain few candidate names, while a session can
                    # contain millions of entries. Probe only candidate names.
                    for candidate in candidates - matches:
                        try:
                            os.lstat(os.path.join(session.path, candidate))
                        except FileNotFoundError:
                            continue
                        matches.add(candidate)
    return {
        "files_scanned": files,
        "raw_path_matches": path_hits,
        "source_image_name_matches": len(matches),
        "session_id_matches": len(ids & subject_ids),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=os.environ.get("BABYVIEW_ROOT"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.root is None:
        parser.error("set BABYVIEW_ROOT or pass --root")
    repo = Path(
        subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"], text=True
        ).strip()
    )
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=repo)
    paths = {repo / os.fsdecode(path) for path in tracked.split(b"\0") if path}
    paths.update(args.output.resolve().rglob("*"))
    try:
        result = scan(args.root, paths)
    except OSError:
        raise SystemExit("Privacy check could not read all inputs") from None
    print(json.dumps(result))
    if any(value for key, value in result.items() if key != "files_scanned"):
        raise SystemExit("Privacy check found restricted text")


if __name__ == "__main__":
    main()

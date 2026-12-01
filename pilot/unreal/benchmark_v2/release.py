"""Verify and index the complete v2 engineering release without evaluating learned policies."""

import argparse
import hashlib
import html
import json
from pathlib import Path
from .audit_catalog import summarize
from .capture import gallery
from .catalog import ASSETS, CORE, PROJECT, CLASSIC_SKILLS, scenario_ids, core_conditions


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    a = p.parse_args()
    out = a.results.resolve()
    expected = set(scenario_ids())
    captures = {}
    for path in out.glob("*/episode.json"):
        d = json.loads(path.read_text())
        spec = d["config"]
        name = spec["scenario"]
        if name in captures:
            raise ValueError(f"duplicate capture for {name}")
        if len(d["states"]) != len(d["actions"]) + 1 or not all(
            len(x) == (9 if spec["route"] else 7) for x in d["actions"]
        ):
            raise ValueError(f"incomplete action log {name}")
        end = d["states"][-1]
        if not (end["success"] or end["wrong_target"] or end["timeout"]):
            raise ValueError(f"unfinished episode {name}")
        if not all(
            (path.parent / k).stat().st_size
            for k in ("cue.png", "start.jpg", "sequence.jpg", "replay.mp4")
        ):
            raise ValueError(f"missing media for {name}")
        captures[name] = dict(
            seed=spec["seed"],
            asset=spec["asset"],
            success=bool(end["success"]),
            decisions=end["step"],
        )
    if set(captures) != expected:
        raise ValueError("Incomplete scenario gallery")
    match = json.loads((out / "controlled/matched_replays.json").read_text())
    combos = {
        (r["scenario"], r["room"], r["finish"], v) for r in match for v in r["views"]
    }
    if (
        combos != set(core_conditions())
        or len(match) != 60
        or not all(r["matched"] and r["method"] == "same native tick" for r in match)
    ):
        raise ValueError("Incomplete matched visual matrix")
    for sit in CORE:
        for skill in CLASSIC_SKILLS:
            rows = [r for r in match if r["scenario"] == sit + "/" + skill]
            if len({tuple(r["ticks"]) for r in rows}) != 1:
                raise ValueError("Mismatched tick sequence")
    vis = json.loads((out / "visibility.json").read_text())
    if {r["scenario"] for r in vis} != expected or any(
        "terminal" not in r["events"] for r in vis
    ):
        raise ValueError("Incomplete visibility audit")
    controls = json.loads((out / "negative_controls.json").read_text())
    if len(controls) != 117 or any(r["success"] for r in controls):
        raise ValueError("Negative-control gate failed")
    private = json.loads((out / "annotation_review.json").read_text())
    if len(private) != 7 or any(v["sampled"] != 40 for v in private.values()):
        raise ValueError("Missing review sample")
    cohort = {}
    table = []
    for folder, split in [("qualification", "dev"), ("qualification_train", "train")]:
        q = summarize(out / folder, split, 100, 64500)
        if q["checked"] != q["expected"]:
            raise ValueError(f"{split}: {q['checked']}/{q['expected']} pairs")
        (out / (folder + "_summary.json")).write_text(json.dumps(q, indent=2) + "\n")
        cohort[split] = dict(
            pairs=q["checked"],
            attempts=q["checked"] * 100,
            passed=q["passed"],
            success_threshold=sum(r["successes"] >= 95 for r in q["pairs"]),
        )
        for r in q["pairs"]:
            href = (
                folder
                + "/"
                + r["scenario"].replace("/", "_")
                + "--"
                + r["asset"]
                + ".json"
            )
            table.append(
                f"<tr><td>{split}</td><td>{html.escape(r['scenario'])}</td><td><a href='{href}'>{html.escape(r['asset'])}</a></td><td>{r['successes']}/100</td><td>{'Passed' if r['replay_ok'] else 'Differed'}</td><td>{'Eligible' if r['expert_gate'] else 'Excluded'}</td></tr>"
            )
    (out / "qualification.html").write_text(
        """<!doctype html><meta charset=utf-8><title>ChildPlay expert qualification</title><style>body{max-width:920px;margin:34px auto;padding:0 16px;color:#19332d;font:16px system-ui}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:6px 9px;border-bottom:1px solid #d8dfdc}thead{position:sticky;top:0;background:white}</style><h1>Expert qualification</h1><p>Each row covers 100 native development starts and one independent action replay. Eligibility requires at least 95 successes and a matching replay. Select an asset to inspect every attempt.</p><table><thead><tr><th>Asset split</th><th>Scenario</th><th>Asset</th><th>Expert</th><th>Replay</th><th>Engineering gate</th></tr></thead><tbody>"""
        + "".join(table)
        + "</tbody></table>"
    )
    gallery(out)
    files = [
        *sorted((PROJECT / "Content/PlayV2").rglob("*")),
        *sorted((PROJECT / "Content/Reach").rglob("*")),
        PROJECT / "Binaries/Linux/libUnrealEditor-ChildReach.so",
        *[
            PROJECT / "benchmark" / name
            for name in ("environment.py", "policy.py", "collect.py", "expert.py")
        ],
        PROJECT / "seated_floor_pose.py",
        PROJECT / "prepare_child.py",
        PROJECT / "prepare_crawl_avatar.py",
        PROJECT / "make_crawl_rig.py",
        PROJECT / "Art/CrawlAvatar.fbx",
        *sorted((PROJECT / "Source/ChildReach").glob("*")),
        *sorted(Path(__file__).parent.glob("*.py")),
        Path(__file__).parent / "protocol.json",
        Path(__file__).parent / "viewer.html",
        PROJECT / "ChildReach.uproject",
        *sorted((PROJECT / "Config").glob("*.ini")),
    ]
    manifest = {str(f.relative_to(PROJECT)): digest(f) for f in files if f.is_file()}
    evidence = json.loads((out / "situation_evidence.json").read_text())
    report = dict(
        version="childplay-v2-development-2026-11-30",
        scenario_count=len(expected),
        core_visual_cells=len(combos),
        ordinary_asset_variants=sum(v["role"] == "catalog" for v in ASSETS.values()),
        geometry_controls=sum(
            v["role"] == "geometry_reference" for v in ASSETS.values()
        ),
        captures=captures,
        qualification=cohort,
        negative_controls=dict(
            attempts=len(controls), false_positives=sum(r["success"] for r in controls)
        ),
        active_hand_annotations=evidence["active_hand_clips"],
        human_review=private,
        policy_training_runs=0,
        new_lambda_cost_usd=0,
        source_sha256=manifest,
    )
    (out / "release.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(cohort))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Quick qualification + simultaneous 2x2 0.5x showcase of ChildPlay v3/unified (v2b + natural avatar)."""

import json
import os
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORKTREE = Path(
    os.environ.get(
        "CHILDPLAY_WORKTREE",
        "/scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v3-unified",
    )
)
OUT = WORKTREE / "pilot/unreal/results/v3_unified_preview"
OUT.mkdir(parents=True, exist_ok=True)

BG = (15, 23, 36)
CARD = (24, 35, 54)
BORDER = (56, 74, 102)
ACCENT = (56, 189, 248)
GREEN = (34, 197, 94)
AMBER = (251, 191, 36)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)


def load_font(size, bold=False):
    for p in (
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_TITLE = load_font(26, True)
F_SUB = load_font(15, False)
F_COL = load_font(18, True)
F_LBL = load_font(14, True)


def write_mp4(path: Path, frames: list[np.ndarray], fps: int = 15, slow_factor: int = 2):
    with imageio.get_writer(
        str(path),
        fps=fps,
        codec="libx264",
        pixelformat="yuv420p",
        quality=8,
        macro_block_size=16,
        ffmpeg_params=["-movflags", "+faststart", "-crf", "17", "-preset", "medium"],
    ) as w:
        for fr in frames:
            for _ in range(slow_factor):
                w.append_data(fr)


def rollout_env(world, scenario: str, seed: int, env_id: str | None = None, render: bool = True):
    from pilot.unreal.benchmark_v2.babyview_envs import reset_babyview_env
    from pilot.unreal.benchmark_v2.expert import Expert

    cam = "both" if render else "none"
    if env_id:
        obs = reset_babyview_env(world, scenario, seed, env_id, camera=cam, finish="familiar", split="train")
    else:
        obs = world.reset(scenario, seed, camera=cam, room="playroom", finish="familiar", split="train")
    expert = Expert(world.spec)
    heads = [obs["head"].copy()] if render else []
    fixeds = [obs["fixed"].copy()] if render else []
    ticks = [int(world.audit["tick"])]
    success = bool(world.audit.get("success", False))
    steps = 1
    while not world.ended and not success:
        obs, reward, done, _ = world.step(expert.action(world.audit))
        if render:
            heads.append(obs["head"].copy())
            fixeds.append(obs["fixed"].copy())
        ticks.append(int(world.audit["tick"]))
        steps += 1
        success = bool(reward > 0.5 or world.audit.get("success", False))
        if done:
            break
    return {"head": heads, "fixed": fixeds, "ticks": ticks, "success": success, "steps": steps}


def compose_2x2_frame(header: str, sub: str, specs: list, results: dict, idx: int) -> np.ndarray:
    W, H = 1600, 960
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    draw.text((28, 16), header, fill=TEXT, font=F_TITLE)
    draw.text((28, 50), sub, fill=MUTED, font=F_SUB)

    all_ok = all(results[k]["success"] for k, *_ in specs)
    summary = "  ·  ".join(
        f"{sc.split('/')[1]}={'OK' if results[k]['success'] else 'FAIL'}({results[k]['steps']}f)"
        for k, sc, *_ in specs
    )
    draw.text((W - 28, 50), summary, fill=(134, 239, 172) if all_ok else AMBER, font=F_SUB, anchor="rt")

    cw, ch = 764, 412
    gx = [24, 812]
    gy = [86, 520]
    pw, ph = 368, 326
    for qi, (key, scenario, seed, env_id, title) in enumerate(specs):
        ep = results[key]
        ai = min(idx, len(ep["fixed"]) - 1)
        done = ai == len(ep["fixed"]) - 1 and ep["success"]
        x0, y0 = gx[qi % 2], gy[qi // 2]
        draw.rounded_rectangle(
            [x0, y0, x0 + cw, y0 + ch],
            radius=12,
            fill=CARD,
            outline=GREEN if done else ACCENT,
            width=2,
        )
        draw.text((x0 + 14, y0 + 10), title, fill=TEXT, font=F_COL)
        badge = f"OK · {ep['ticks'][ai]}t" if done else f"Tick {ep['ticks'][ai]}"
        draw.text((x0 + cw - 14, y0 + 12), badge, fill=(134, 239, 172) if done else ACCENT, font=F_LBL, anchor="rt")
        fx0, fx1, fy = x0 + 10, x0 + 10 + pw + 8, y0 + 42
        img.paste(Image.fromarray(ep["fixed"][ai]).resize((pw, ph), Image.Resampling.LANCZOS), (fx0, fy))
        img.paste(Image.fromarray(ep["head"][ai]).resize((pw, ph), Image.Resampling.LANCZOS), (fx1, fy))
        draw.text((fx0 + 4, fy + ph + 8), "Third-Person Fixed", fill=MUTED, font=F_LBL)
        draw.text((fx1 + 4, fy + ph + 8), "Egocentric Head", fill=MUTED, font=F_LBL)
    return np.asarray(img)


def save_2x2(stem: str, header: str, sub: str, specs: list, results: dict):
    max_n = max(len(results[k]["fixed"]) for k, *_ in specs)
    frames = [compose_2x2_frame(header, sub, specs, results, 0)] * 6
    for idx in range(max_n):
        frames.append(compose_2x2_frame(header, sub, specs, results, idx))
    frames.extend([frames[-1]] * 16)
    write_mp4(OUT / f"{stem}.mp4", frames, fps=15, slow_factor=2)
    still = compose_2x2_frame(header, sub, specs, results, int(0.55 * (max_n - 1)))
    Image.fromarray(still).save(OUT / f"{stem}_still.png")
    print(f"Saved {stem}.mp4 ({len(frames)*2}f @ 15fps = 0.5x)", flush=True)


def main():
    import pilot.unreal.benchmark.environment as b_env
    from pilot.unreal.benchmark_v2.environment import ChildPlay

    b_env.PROJECT = WORKTREE / "pilot/unreal/ChildReach.uproject"

    # 1. Fast nullrhi qualification across expanded v2b skills & situations
    qual_cases = [
        ("floor/reach", 37), ("floor/lift", 43), ("floor/push", 94), ("floor/place", 11), ("floor/open", 1),
        ("floor/stack", 7), ("floor/insert", 7), ("floor/pull_drawer", 7),
        ("floor/bimanual_lift", 7), ("floor/hold_and_open", 7),
        ("highchair/reach", 7), ("highchair/lift", 7), ("highchair/open", 7), ("highchair/stack", 7),
        ("highchair/hold_and_open", 7),
        ("table/reach", 7), ("table/lift", 7), ("table/pull_drawer", 7),
        ("patio/reach", 7), ("patio/lift", 7), ("patio/push", 7),
    ]
    print("=== 1. Fast nullrhi qualification across v3/unified scenarios ===", flush=True)
    qual_report = []
    with ChildPlay(render=False, timeout=180, log=str(OUT / "qual_nullrhi.log")) as w:
        for sc, sd in qual_cases:
            res = rollout_env(w, sc, sd, env_id=None, render=False)
            qual_report.append({"scenario": sc, "seed": sd, "ok": res["success"], "steps": res["steps"]})
            print(f"  [qual] {sc:24s} ok={str(res['success']):5s} steps={res['steps']}", flush=True)

    # 2. Visual showcase 1: 4 situations in Homes Pro HD
    sits_specs = [
        ("floor_lift", "floor/lift", 43, "bv_hd_floor_cozy_nursery", "Floor · Lift (Cozy Nursery HD)"),
        ("highchair_lift", "highchair/lift", 7, "bv_hd_highchair_bright_kitchen_dinette", "Highchair · Lift (Kitchen Dinette HD)"),
        ("table_drawer", "table/pull_drawer", 7, "bv_hd_table_warm_living_room", "Table · Pull Drawer (Living Room HD)"),
        ("patio_push", "patio/push", 7, "bv_hd_patio_sunlit_patio_porch", "Patio · Push (Sunlit Porch HD)"),
    ]
    # 3. Visual showcase 2: New skills + Bimanual on new Floor sit in Homes Pro HD
    skills_specs = [
        ("floor_stack", "floor/stack", 7, "bv_hd_floor_warm_living_room", "Floor · Stack (Living Room HD)"),
        ("floor_insert", "floor/insert", 7, "bv_hd_floor_wood_play_nook", "Floor · Insert (Play Nook HD)"),
        ("floor_bimanual", "floor/bimanual_lift", 7, "bv_hd_floor_cozy_nursery", "Floor · Bimanual Lift (Nursery HD)"),
        ("floor_hold_open", "floor/hold_and_open", 7, "bv_hd_floor_bright_kitchen_dinette", "Floor · Hold & Open (Kitchen HD)"),
    ]

    print("=== 2. Rendering v3/unified Homes Pro HD showcases (0.5x speed) ===", flush=True)
    results = {}
    with ChildPlay(render=True, timeout=300, log=str(OUT / "render_v3_unified.log")) as w:
        for key, sc, sd, env_id, title in sits_specs + skills_specs:
            res = rollout_env(w, sc, sd, env_id=env_id, render=True)
            results[key] = res
            print(f"  [render] {sc:24s} ({env_id}) ok={res['success']} steps={res['steps']}", flush=True)

    save_2x2(
        "v3_homes_pro_hd_4situations",
        "ChildPlay v3/unified  ·  4 Situations in BabyView Homes Pro HD",
        "Natural toddler avatar & soft room lighting ported onto ChildPlay v2b  |  0.5x speed",
        sits_specs,
        results,
    )
    save_2x2(
        "v3_new_skills_and_bimanual",
        "ChildPlay v3/unified  ·  New Skills & Bimanual Control (Floor Sit)",
        "Stack, Insert, Bimanual Lift, Hold & Open in Homes Pro HD  |  0.5x speed",
        skills_specs,
        results,
    )

    summary = {
        "qual_passed": sum(1 for r in qual_report if r["ok"]),
        "qual_total": len(qual_report),
        "qual": qual_report,
        "rendered": [
            {"key": k, "scenario": sc, "env_id": env_id, "ok": results[k]["success"], "steps": results[k]["steps"]}
            for k, sc, sd, env_id, _ in sits_specs + skills_specs
        ],
    }
    (OUT / "v3_unified_report.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"DONE: qual {summary['qual_passed']}/{summary['qual_total']}", flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Render two 0.5x simultaneous 2x2 Homes Pro HD videos showcasing ChildPlay v3 affordances & diverse objects."""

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
OUT = WORKTREE / "pilot/unreal/results/v3_affordances_preview"
OUT.mkdir(parents=True, exist_ok=True)

BG = (15, 23, 36)
CARD = (24, 35, 54)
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


def rollout_env(world, scenario: str, seed: int, env_id: str, split: str, asset: str):
    from pilot.unreal.benchmark_v2.babyview_envs import reset_babyview_env
    from pilot.unreal.benchmark_v2.expert import Expert

    obs = reset_babyview_env(
        world,
        scenario,
        seed,
        env_id,
        camera="both",
        finish="familiar",
        split=split,
        asset=asset,
    )
    expert = Expert(world.spec)
    heads = [obs["head"].copy()]
    fixeds = [obs["fixed"].copy()]
    ticks = [int(world.audit["tick"])]
    success = bool(world.audit.get("success", False))
    steps = 1
    while not world.ended and not success:
        obs, reward, done, _ = world.step(expert.action(world.audit))
        heads.append(obs["head"].copy())
        fixeds.append(obs["fixed"].copy())
        ticks.append(int(world.audit["tick"]))
        steps += 1
        success = bool(reward > 0.5 or world.audit.get("success", False))
        if done:
            break
    return {
        "head": heads,
        "fixed": fixeds,
        "ticks": ticks,
        "success": success,
        "steps": steps,
        "asset": world.spec["asset"],
    }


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
    for qi, (key, scenario, seed, env_id, split, asset, title) in enumerate(specs):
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
    still = compose_2x2_frame(header, sub, specs, results, int(0.65 * (max_n - 1)))
    Image.fromarray(still).save(OUT / f"{stem}_still.png")
    peak = compose_2x2_frame(header, sub, specs, results, max_n - 1)
    Image.fromarray(peak).save(OUT / f"{stem}_peak.png")
    print(f"Saved {stem}.mp4 ({len(frames)*2}f @ 15fps = 0.5x)", flush=True)


def main():
    import pilot.unreal.benchmark.environment as b_env
    from pilot.unreal.benchmark_v2.environment import ChildPlay

    b_env.PROJECT = WORKTREE / "pilot/unreal/ChildReach.uproject"

    # Showcase 1: 3 brand-new affordance skills + bimanual bowl lift
    affordance_specs = [
        ("floor_roll", "floor/roll", 64500, "bv_hd_floor_cozy_nursery", "train", "ball_0", "Floor · Roll (Beach Ball)"),
        ("book_open", "book_nook/open_book", 64500, "bv_hd_book_nook_wood_play_nook", "train", "book_1", "Book Nook · Open Book (2x Illustrated)"),
        ("hc_pour", "highchair/pour", 64500, "bv_hd_highchair_bright_kitchen_dinette", "train", "cup_0", "Highchair · Pour (Handle Grip → Bowl)"),
        ("floor_bi_basket", "floor/bimanual_lift", 64500, "bv_hd_floor_warm_living_room", "train", "basket_0", "Floor · Bimanual Lift (Handled Basket)"),
    ]
    # Showcase 2: Expanded multi-object affordances + real scans + category_test
    diverse_specs = [
        ("floor_stack_box", "floor/stack", 64500, "bv_hd_floor_warm_living_room", "train", "box_2", "Floor · Stack (GSO Gift Box)"),
        ("tbl_bi_basket", "table/bimanual_lift", 64500, "bv_hd_table_cozy_nursery", "train", "basket_0", "Table · Bimanual Lift (Handled Basket)"),
        ("hc_banana", "highchair/lift", 64500, "bv_hd_highchair_bright_kitchen_dinette", "instance_test", "toy_food_5", "Highchair · Lift (Play Banana)"),
        ("floor_shoe", "floor/lift", 64500, "bv_hd_floor_wood_play_nook", "category_test", "shoe_0", "Floor · Category Test (Shoe Scan)"),
    ]

    print("=== Rendering ChildPlay v3 Affordances & Diverse Objects (Homes Pro HD, 0.5x) ===", flush=True)
    results = {}
    import time
    with ChildPlay(render=True, timeout=300, log=str(OUT / "render_v3_affordances.log")) as w:
        # Warm up Vulkan PropColor shader compilation so episode #1 renders full vertex colors from frame 0.
        w.reset("floor/reach", 1, camera="both", room="playroom", finish="familiar", split="train")
        time.sleep(1.5)
        w.observe("playroom", "familiar", "both")
        for key, sc, sd, env_id, sp, asset, title in affordance_specs + diverse_specs:
            res = rollout_env(w, sc, sd, env_id=env_id, split=sp, asset=asset)
            results[key] = res
            print(f"  [render] {sc:24s} asset={asset:12s} ok={res['success']} steps={res['steps']}", flush=True)

    save_2x2(
        "v3_new_affordance_skills",
        "ChildPlay v3  ·  New Object-Specific Affordances (Homes Pro HD)",
        "Roll (ball), Open Book (hinged cover), Pour (mug → bowl), Bimanual Bowl Lift  |  0.5x speed",
        affordance_specs,
        results,
    )
    save_2x2(
        "v3_diverse_objects_showcase",
        "ChildPlay v3  ·  Diversified BabyView Objects & Expanded Affordances",
        "Stack (box), Bimanual Basket Lift, Banana Scan, Held-Out Category Test (Shoe)  |  0.5x speed",
        diverse_specs,
        results,
    )

    summary = [
        {"key": k, "scenario": sc, "asset": asset, "split": sp, "ok": results[k]["success"], "steps": results[k]["steps"]}
        for k, sc, sd, env_id, sp, asset, _ in affordance_specs + diverse_specs
    ]
    (OUT / "report.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("DONE:", sum(1 for r in summary if r["ok"]), "/", len(summary), "OK", flush=True)


if __name__ == "__main__":
    main()

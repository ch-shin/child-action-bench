"""Capture the two camera views under matched finishes and backgrounds, and audit replay."""

import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .capture import pair
from .catalog import CORE, CLASSIC_SKILLS
from .environment import ChildPlay
from .demonstrations import paired_episode, CONDITIONS


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--seed", type=int, default=64000)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = []
    with ChildPlay() as world:
        for situ in CORE:
            for skill in CLASSIC_SKILLS:
                name = f"{situ}/{skill}"
                states, cmds, images = paired_episode(world, name, args.seed, "dev")
                sheet = Image.new("RGB", (768 * 2, 316 * 2), "#f5f3ed")
                draw = ImageDraw.Draw(sheet)
                font = ImageFont.truetype("DejaVuSans.ttf", 17)
                for idx, (room, finish) in enumerate(CONDITIONS):
                    frames = images[(room, finish)]
                    match = len(frames) == len(states)
                    row = dict(
                        scenario=name,
                        seed=args.seed,
                        asset=world.spec["asset"],
                        room=room,
                        finish=finish,
                        views=["head", "fixed"],
                        decisions=len(cmds),
                        success=bool(states[-1]["success"]),
                        matched=match,
                        method="same native tick",
                        ticks=[s["tick"] for s in states],
                    )
                    report.append(row)
                    x, y = idx % 2 * 768, idx // 2 * 316
                    draw.text(
                        (x + 8, y + 4),
                        f"{room}  ·  {finish}                 head camera                                      fixed camera",
                        font=font,
                        fill="#182b27",
                    )
                    sheet.paste(pair(frames[0]), (x, y + 28))
                sheet.save(args.output / f"{situ}_{skill}.jpg", quality=91)
                (args.output / "matched_replays.json").write_text(
                    json.dumps(report, indent=2) + "\n"
                )
                print(name, sum(r["matched"] for r in report[-4:]), "/ 4", flush=True)


if __name__ == "__main__":
    main()

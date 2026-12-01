"""Create a private camera-review packet using authorized held-out child footage in place."""

import argparse
import csv
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFont

from calibrate_view import select_frames


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "private_output",
        type=Path,
        help="A new directory on the authorized BabyView filesystem",
    )
    p.add_argument("--labels", required=True, type=Path)
    p.add_argument("--images", required=True, type=Path)
    p.add_argument(
        "--renders",
        nargs="+",
        required=True,
        type=Path,
        help="One or more candidate directories with camera renders for the same reserved starts",
    )
    p.add_argument("--seed", type=int, default=1789)
    args = p.parse_args()
    out = args.private_output.resolve()
    if out.is_relative_to(Path(__file__).resolve().parents[3]):
        p.error(
            "Store the packet with the restricted reference material outside the benchmark project."
        )
    refs = select_frames(args.labels, args.images)["reserved"]
    rng = random.Random(args.seed)
    keys = sorted(
        {f.relative_to(args.renders[0]) for f in args.renders[0].glob("*_0/*_head.png")}
    )

    def selection(part):
        # One observation per episode, giving early and late poses across episodes.
        return rng.choice(sorted(k for k in keys if k.parent == part))

    sampled = [selection(part) for part in sorted({k.parent for k in keys})]
    if not sampled or any(not (d / k).is_file() for d in args.renders for k in sampled):
        p.error("Camera variants must contain the same reserved starts and decisions.")
    subjects = sorted(refs)
    rng.shuffle(subjects)
    refs_list = [
        rng.choice(refs[subjects[i % len(subjects)]]) for i in range(len(sampled))
    ]
    records = [
        (d / k, reference, i + 1, j + 1)
        for j, d in enumerate(args.renders)
        for i, (k, reference) in enumerate(zip(sampled, refs_list))
    ]
    rng.shuffle(records)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    pages = []
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    font = ImageFont.truetype("DejaVuSans.ttf", 17)
    with (
        (out / "ratings.csv").open("w", newline="") as ratings,
        (out / "coordinator_key.csv").open("w", newline="") as key,
    ):
        rating = csv.writer(ratings)
        decode = csv.writer(key)
        rating.writerow(
            [
                "reviewer",
                "item",
                "framing_1to5",
                "hand_scale_1to5",
                "hand_occlusion_1to5",
                "lighting_1to5",
                "notes",
            ]
        )
        decode.writerow(["item", "paired_reference", "candidate", "render"])
        for index, (render, ref, refid, condition) in enumerate(records, 1):
            page = Image.new("RGB", (1024, 530), "white")
            draw = ImageDraw.Draw(page)
            draw.text(
                (18, 10),
                f"Seated play camera review  /  Item {index:03}",
                fill="black",
                font=title,
            )
            for left, img, label in [
                (16, ref, "Seated-play reference"),
                (520, render, "Candidate camera"),
            ]:
                with Image.open(img) as im:
                    im = im.convert("RGB")
                    im.thumbnail((488, 363))
                    page.paste(
                        im, (left + (488 - im.width) // 2, 67 + (363 - im.height) // 2)
                    )
                draw.text((left, 45), label, font=font, fill="#334455")
            draw.text(
                (18, 450),
                "Rate the match for framing, hand scale, hand occlusion and lighting. Use NA when unobservable.",
                font=font,
                fill="black",
            )
            draw.text(
                (18, 480),
                "1 = very different     3 = partial match     5 = close match",
                font=font,
                fill="black",
            )
            pages.append(page)
            rating.writerow(["", f"{index:03}", "", "", "", "", ""])
            decode.writerow([f"{index:03}", refid, condition, str(render)])
    pages[0].save(
        out / "private_review.pdf",
        save_all=True,
        append_images=pages[1:],
        resolution=120,
    )
    print(
        f"Prepared {len(pages)} items. The coordinator retains the key. Use independent reviewers."
    )


if __name__ == "__main__":
    main()

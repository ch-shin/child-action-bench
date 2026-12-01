"""Prepare the woven mat and matched-color wooden toy finishes for the editable project."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("textures", type=Path, help="egogen assets/bes/textures")
    p.add_argument("art", type=Path)
    p.add_argument("--font", default="DejaVuSans-Bold.ttf")
    args = p.parse_args()
    args.art.mkdir(exist_ok=True, parents=True)
    with Image.open(args.textures / "hessian_230.jpg") as mat:
        mat.thumbnail((1024, 1024))
        mat.convert("RGB").save(args.art / "WovenMat.jpg", quality=94)
        fiber = np.asarray(mat.convert("L"), np.float32)
        fiber = (fiber - np.median(fiber)) * 0.38
        toned = np.clip(fiber[:, :, None] + np.array([96, 87, 76]), 0, 255).astype(
            np.uint8
        )
        Image.fromarray(toned).save(args.art / "LinenMat.jpg", quality=94)
    font = ImageFont.truetype(args.font, 272)
    with Image.open(args.textures / "brown_planks_03.jpg") as boards:
        w, h = boards.size
        # One board with no inter-board seam. Use its brightness variation as the grain.
        crop = boards.crop(
            (int(w * 0.14), int(h * 0.2), int(w * 0.22), int(h * 0.50))
        ).resize((512, 512))
        grain = np.asarray(crop.convert("L"), np.float32)
    grain = np.clip((grain - np.median(grain)) / 160.0, -0.30, 0.30)
    for index, (symbol, paint) in enumerate(
        [("A", [164, 56, 43]), ("B", [51, 123, 72]), ("3", [115, 69, 141])]
    ):
        mask = Image.new("L", (512, 512))
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle((16, 16, 495, 495), radius=26, outline=255, width=30)
        draw.text((256, 255), symbol, fill=255, font=font, anchor="mm")
        alpha = np.asarray(mask, np.float32)[:, :, None] / 255.0
        wood = (1 + grain[:, :, None]) * np.array([183, 145, 96])
        ink = (1 + 0.50 * grain[:, :, None]) * np.array(paint)
        rgb = np.clip((1 - alpha) * wood + alpha * ink, 0, 255).astype(np.uint8)
        Image.fromarray(rgb).save(args.art / f"ToyFace{index}.jpg", quality=95)


if __name__ == "__main__":
    main()

"""Compare the visible red block's motion before and after the reach with the simulated trajectory."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FPS = 512, 384, 20


def read_video(path, ffmpeg):
    data = subprocess.check_output([ffmpeg, "-loglevel", "error", "-i", str(path),
                                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    frames = np.frombuffer(data, np.uint8).reshape(-1, HEIGHT, WIDTH, 3)
    if len(frames) != 105:
        raise ValueError(f"Unexpected number of frames in {path}: {len(frames)}")
    return frames


def red_block(frame):
    # The red block is unique on the beige mat. A fixed ROI excludes image-edge clothing.
    roi = frame[60:285, 65:415].astype(float)
    r, g, b = roi.transpose(2, 0, 1)
    red = (r > 115) & (r-np.maximum(g,b) > 65) & (r > 1.75*g) & (r > 1.60*b) & ((g-b) < .32*(r-b))
    labels, count = ndimage.label(red)
    if not count:
        return None
    sizes = np.bincount(labels.ravel())[1:]
    component = sizes.argmax() + 1
    y, x = np.where(labels == component)
    if len(x) < 65:
        return None
    return [float(np.median(x)+65), float(np.median(y)+60), len(x), float(np.percentile(x, 5)+65)]


def endpoint(centers):
    keep = [row[:2] for row in centers if row is not None]
    return np.median(keep, axis=0) if len(keep) >= 3 else None


def score(track, truth):
    start, end = endpoint(track[:5]), endpoint(track[-5:])
    expected = np.array(truth[-1]["block_xy_px"]) - truth[0]["block_xy_px"]
    result = dict(expected_end_shift_xy=expected.tolist(), detected_frames=sum(p is not None for p in track))
    if start is None or end is None:
        return dict(result, measurable=False, endpoint_pass=False)
    # Partial occlusion moves the visible centroid even for a stationary cube.
    # Only call visible motion when most of its starting area is still visible.
    typical_area = np.median([row[2] for row in track[:5] if row is not None])
    visible = [row is not None and .80*typical_area <= row[2] <= 1.35*typical_area for row in track]
    moving = [vis and np.linalg.norm(np.array(row[:2])-start) >= 6 for row,vis in zip(track,visible)]
    onset = next((i/FPS for i in range(len(track)-2) if all(moving[i:i+3])), None)
    result.update(well_visible_frames=sum(bool(v) for v in visible), first_sustained_visible_shift_s=onset)
    # The hand approaches from the right. The left side sometimes stays
    # visible under partial occlusion. This is a directional, post-hoc check.
    start_left = np.median([row[3] for row in track[:5] if row is not None])
    leftward = [row is not None and row[2] >= .30*typical_area and row[3] <= start_left-6
                for row in track]
    result["first_visible_left_edge_shift_s"] = next(
        (i/FPS for i in range(len(track)-2) if all(leftward[i:i+3])), None)
    shift = end-start
    error = float(np.linalg.norm(shift-expected))
    return dict(result, measurable=True, observed_end_shift_xy=shift.tolist(),
                endpoint_error_px=error, endpoint_pass=bool(error <= (8 if np.linalg.norm(expected)<1 else 10)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--depth-only", action="store_true", help="Review the first pair before the outline run.")
    p.add_argument("--ffmpeg", default="ffmpeg")
    args = p.parse_args()
    folder, ffmpeg = args.folder, args.ffmpeg
    clips, scores, tracks = {}, {}, {}
    kinds = ["sim", "depth"] if args.depth_only else ["sim", "depth", "edges"]
    labels = {"sim": "MuJoCo", "depth": "Wan2.2 with depth", "edges": "Wan2.2 with outlines"}
    for name in ("touch", "miss"):
        truth = json.loads((folder / f"{name}_truth.json").read_text())["frames"]
        for kind in kinds:
            key = f"{name}_{kind}"
            source = folder / "edges" if kind == "edges" else folder
            filename = f"{name}_sim.mp4" if kind == "sim" else f"{name}_wan.mp4"
            clips[key] = read_video(source / filename, ffmpeg)
            tracks[key] = [red_block(frame) for frame in clips[key]]
            scores[key] = score(tracks[key], truth)
    # The source pixels are identical through frame 10. Quantify any divergence
    # in decoded observations before the first differing action takes effect.
    prefix = {}
    for kind in kinds:
        a, b = clips[f"touch_{kind}"][:11], clips[f"miss_{kind}"][:11]
        delta = np.abs(a.astype(np.int16)-b.astype(np.int16))
        prefix[kind] = dict(mean_abs_rgb_0_to_255=float(delta.mean()),
                            by_frame=delta.mean(axis=(1,2,3)).tolist())
    (folder / "common_prefix.json").write_text(json.dumps(prefix, indent=2))
    (folder / "tracks.json").write_text(json.dumps(tracks))
    (folder / "scores.json").write_text(json.dumps(scores, indent=2))
    print(json.dumps(scores, indent=2))
    # Two synchronized rows, each with the native physics reference and generated observation.
    font = ImageFont.truetype("DejaVuSans.ttf", 18)
    header = 32
    w, h = WIDTH*len(kinds), (HEIGHT+header)*2
    enc = subprocess.Popen([ffmpeg, "-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                            "-s",f"{w}x{h}","-r",str(FPS),"-i","-","-c:v","libx264","-threads","2",
                            "-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",
                            str(folder / "comparison.mp4")], stdin=subprocess.PIPE)
    for tick in range(105):
        sheet = Image.new("RGB", (w,h), "#18222d")
        draw = ImageDraw.Draw(sheet)
        for j, name in enumerate(("touch","miss")):
            for k, kind in enumerate(kinds):
                key = f"{name}_{kind}"
                x,y = k*WIDTH,j*(HEIGHT+header)
                label = ("Touch" if j==0 else "Near-miss") + "  /  " + labels[kind]
                draw.text((x+8,y+4), label, fill="white", font=font)
                draw.text((x+430,y+4), f"{tick/FPS:.2f} s", fill="white", font=font)
                sheet.paste(Image.fromarray(clips[key][tick]), (x,y+header))
        enc.stdin.write(sheet.tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("Comparison encoding failed")


if __name__ == "__main__":
    main()

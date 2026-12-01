"""Produce a second matched set of conditioning clips with Canny edges from native RGB."""

import argparse
import subprocess
from pathlib import Path

import numpy as np
from scipy.ndimage import maximum_filter
from skimage.feature import canny

from evaluate import read_video, WIDTH, HEIGHT, FPS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    dest = args.folder / "edges"
    dest.mkdir(exist_ok=True)
    for name in ("touch", "miss"):
        frames = read_video(args.folder / f"{name}_sim.mp4", args.ffmpeg)
        with subprocess.Popen([args.ffmpeg, "-loglevel", "error", "-y", "-f", "rawvideo",
                               "-pix_fmt", "gray", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-crf", "0", "-threads", "2",
                               "-pix_fmt", "yuv420p", str(dest / f"{name}_edges.mp4")],
                              stdin=subprocess.PIPE) as enc:
            for frame in frames:
                luminance = frame @ np.array([.299, .587, .114]) / 255.
                edges = canny(luminance, sigma=1.1, low_threshold=.05, high_threshold=.12)
                enc.stdin.write((maximum_filter(edges, size=3).astype(np.uint8)*255).tobytes())
            enc.stdin.close()
            if enc.wait() != 0:
                raise RuntimeError("Edge video encoding failed")


if __name__ == "__main__":
    main()

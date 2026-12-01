# Child-view reach and near-miss

One seated head-camera view, one red block and two right-hand sweeps. This pilot checks whether a simulation-conditioned video model preserves the outcome of a small change in an action.

## What survived video generation

| Observation | Touch, horizontal shift | Near-miss, horizontal shift | First visible left-edge motion on touch |
| --- | ---: | ---: | ---: |
| Block center projected from MuJoCo | −37.9 px | 0.0 px | Physical contact at 2.394 s |
| Native RGB tracker | −39 px | 0 px | 2.55 s |
| Wan2.2 with depth | −1 px | 0 px | None detected |
| Wan2.2 with outlines | −40 px | 0 px | 2.50 s |

The outline pair passed both endpoint tolerances. Its two-dimensional endpoint error was 2.25 px on the touch and below 0.01 px on the near-miss. The depth pair failed on the touch with 37.16 px error and passed the near-miss with 0.50 px error. The native target was occluded during part of each reach. Gaps in the plotted generated trajectories mark frames where the visible red area fell outside the visibility threshold. At the end of each clip the hand withdrew and the target could be scored. The outline clips introduce bright bands along the wrist and fingers and make the trousers change shading. The pilot establishes the block outcome for one layout and one generation seed. It gives no independent validation of the generated skin-to-block contact surface.

The source RGB, depth and edge clips match exactly for the first 11 frames. Even in that shared interval, decoded Wan outputs for the two branches differ by a mean absolute 3.81/255 for depth and 3.99/255 for outlines. This includes synthesis and video compression. Evaluation of a live policy requires an observation computed from the history available when it acts. The current generator reads the future control sequence.

Four 105-frame clips took 85–88 seconds each after loading on a single Lambda RTX A6000. Peak PyTorch allocation was 13.43 GiB with model CPU offload. Launch through termination request took 15.2 minutes at $1.09 per hour, about $0.28 at that rate, including provisioning. Lambda confirmed the instance was gone after 20.0 minutes total. Counting the entire interval, including teardown, gives $0.36 at the quoted rate. The final invoice was not available. The inputs and outputs were copied back and matched by SHA-256 before terminating the instance.

[Watch all six synchronized clips](comparison.mp4) · [Block motion over time](block_motion.png) · [Endpoint and motion measurements](scores.json) · [Shared-prefix measurements](common_prefix.json)

## Physics and appearance

The neighboring egogen floor fixture supplies the articulated body, motors, collision geometry and free block. Both branches start at seed 0, share the same camera mounted on the head, and run for 104 actions at 20 Hz. Raising the commanded palm height from 0.120 m to 0.140 m during the sweep produces the near-miss. The actions return the hand towards the same resting pose. The two depth videos are pixel-identical through frame 10 inclusive. The camera was deliberately aimed down at the workspace with a 53° vertical field of view. This is a seated, close-up diagnostic selected to keep the small block visible.

The synthetic photograph in `reference.png` was made from the initial MuJoCo rendering with imagegen, preserving the location of the hand and red block. Both branches use the same photograph, neutral prompt, random seed, noise schedule and depth mapping. The inputs contain no BabyView footage. The render controls contain no outcome markers. The depth mapping uses inverse metric depth clipped to 0.18–0.46 m and encodes it losslessly. The text prompt describes a reach and withdrawal and gives no instruction about whether the block should move.

MuJoCo recorded the first touch at 2.394 s with the distal thumb collider. The block moved 35.44 mm horizontally by the end of the clip. The near-miss had zero child–block contacts at 500 Hz and less than 0.01 mm horizontal drift. The block's projected center ended 37.86 px left and 4.70 px up in the touch branch, and within 0.01 px of its starting position in the near-miss. Fingertip overlap in this view is ambiguous during the reach in both branches. Inspect the start and the end with the hand clear, as well as the contact interval.

Each `*_truth.json` records action, palm and block positions, projected block and distal thumb centers, and solver contacts. Positions marked with a tick precede that tick's action. The last frame has no outgoing action. Contact timestamps refer to the end of each 2 ms physics step.

## Image checks

The red-block tracker searches a fixed region of the mat and estimates the center from the largest group of connected red pixels. It compares medians over the first and last five frames to the change in the simulated projected center. The endpoint tolerance set from the physics clips is 10 px for the touch and 8 px for the near-miss. A missing endpoint fails. The tracker also reports the first three consecutive frames with a shift of at least 6 px while 80–135% of the initial red area is visible. Occlusion can delay this observable shift. On the native touch video it appears at 3.80 s, appreciably later than the physical contact. As a post-hoc timing check, the tracker also records the first three frames where the fifth percentile of red-pixel x coordinates moves left by at least 6 px, with at least 30% of the initial red area visible. The fingertip enters from the right, so this edge can remain visible while the hand covers the block center. This measures visible object motion. Physical contact time comes from MuJoCo. Use the synchronized videos to inspect apparent hand contact, finger shape and occlusion separately.

The second pair changes the spatial control to silhouettes and visible edges, extracted uniformly across the entire simulated image. Canny thresholds are 0.05 and 0.12 on unit luminance, followed by a 3 px maximum filter. The edges are encoded losslessly. All generation settings and the reference stay fixed.

## Reproduction

Use Python with the egogen source on its import path, MuJoCo, SciPy, Pillow, NumPy and an FFmpeg build with libx264. The source fixture is `../egogen/assets/development_floor/scene.xml`. From the child-action-bench root:

```bash
PYTHONPATH=../egogen/src MUJOCO_GL=egl EGL_PLATFORM=surfaceless \
  ../egogen/.venv/bin/python pilot/wan_reach/make_pair.py \
  ../egogen/assets/development_floor/scene.xml pilot/wan_reach
```

For inference, use VideoX-Fun at commit `6183d41df8fbeb44f24b6c617efb8ef0ab690052` and the Wan2.2 Fun 5B Control checkpoint at revision `03b7b533ee2580530b0a6d598cab6191e96c09f9`. The generator accepts the local checkpoint directory, VideoX-Fun directory and pilot directory. The last directory must contain the two depth clips and the reference image.

```bash
PYTHONPATH="$VIDEOX_DIR" python pilot/wan_reach/generate_pair.py \
  "$WAN_MODEL_DIR" "$VIDEOX_DIR" pilot/wan_reach
python pilot/wan_reach/make_edges.py pilot/wan_reach
PYTHONPATH="$VIDEOX_DIR" python pilot/wan_reach/generate_pair.py \
  "$WAN_MODEL_DIR" "$VIDEOX_DIR" pilot/wan_reach --condition edges
python pilot/wan_reach/evaluate.py pilot/wan_reach
python pilot/wan_reach/plot_tracks.py pilot/wan_reach
```

The inference run used the Lambda Stack with Python 3.10, PyTorch 2.7.0, torchvision 0.22.0, diffusers 0.35.1, transformers 4.51.3, accelerate 1.10.1 and NumPy 1.26.4. The local outline extractor used scikit-image 0.26.0. Both conditions use bfloat16 with model CPU offload.

[Wan2.2 Fun 5B Control](https://huggingface.co/alibaba-pai/Wan2.2-Fun-5B-Control) · [VideoX-Fun inference example](https://github.com/aigc-apps/VideoX-Fun/blob/6183d41df8fbeb44f24b6c617efb8ef0ab690052/examples/wan2.2_fun/predict_v2v_control_5b.py) · [TouchTwin paper](https://arxiv.org/html/2611.17619v1)

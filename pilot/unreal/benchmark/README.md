# Seated-play action benchmark

Open the [results report](../results/benchmark_v1/benchmark_report.pdf) or the [paired camera preview](../results/benchmark_v1/benchmark_preview.jpg). Two learned-policy videos show the first held-out start for the same 50-demo training seed. The reach succeeds in nine decisions. In the push, the index touches the block and moves it toward the goal, but the policy times out at decision 36. The other camera records the same world at each decision. [Reach video](../results/benchmark_v1/preview/reach_plain_head_seed100000.mp4) · [Push video](../results/benchmark_v1/preview/push_plain_head_seed100000.mp4)

## Run one episode

Use the editable Linux Unreal Engine 5.8.3 installation. A graphics-capable Vulkan device renders RGB. CPU geometry checks use the same native task through NullRHI. On Della we verified offscreen Vulkan on an allocated RTX PRO 6000 and a full 80 GB A100. The MIG A100 was used for CUDA training. NVIDIA specifies that A100 MIG profiles lack graphics API support. [NVIDIA MIG deployment guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/deployment-considerations.html) On a headless compute node, run the commands in an Xvfb session with the NVIDIA Vulkan ICD selected.

On Della, this requests a full 80 GB A100 through the normal scheduler and opens a compute-node shell for a short interactive run.

```bash
srun -A brenden -N1 -n1 -c4 --mem=24G --gres=gpu:a100:1 --constraint=gpu80 -t 00:30:00 --pty bash
```

From `pilot/unreal`, build the editor module if needed. The project includes the imported material, mesh, seated rig and collision assets.

```bash
export UE_ROOT=/path/to/UE_5.8.3
bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development "-Project=$PWD/ChildReach.uproject" -WaitMutex
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES"
export SDL_VIDEODRIVER=x11
xvfb-run -a -s '-screen 0 1024x768x24 -nolisten tcp' python benchmark/validate.py Saved/check-rgb --rgb --branch --start 21000 --count 2 --finishes plain toy
python benchmark/validate.py Saved/check-physics --branch --start 20000 --count 100 --finishes plain toy
```

A reset seeds the free object, goal, hand and head-camera pose. The head and fixed camera frames are 384 × 288 RGB arrays. The 9-vector `proprio` contains fingertip position, commanded position and fingertip velocity. Positions use centimeters and velocities use cm/s. A step commands a relative XYZ displacement. The native task bounds its norm to 1.8 cm and advances three physics ticks. The 36th decision ends any ongoing episode. The example uses the state-aware expert to demonstrate the loop. Learned visual policies read only the selected RGB image and proprioception. Native contacts, object coordinates, scores and camera poses are evaluator-only.

```python
import sys
sys.path.insert(0, "benchmark")
from environment import ChildReach
from expert import Expert

with ChildReach(render=True) as world:
    obs = world.reset(21000, task="push", finish="toy", views="both")
    expert = Expert("push", world.audit)
    while not world.ended:
        obs, reward, terminated, truncated = world.step(expert.action(world.audit))
    print(reward, world.audit["qualifying_tick"])
```

## Reproduce the pilot

The v1 demonstrations, trained policies and scores use the original pose. Set the following in the shell used for v1 collection, replay and evaluation. A fresh environment defaults to the revised seated body.

```bash
export CHILD_BENCH_FLAGS="${CHILD_BENCH_FLAGS:+$CHILD_BENCH_FLAGS }-ReachPoseV1"
```

Python needs NumPy and Pillow for the client, PyTorch and Transformers with DINOv3 support for training, and Matplotlib for the PDF. Cache the pinned snapshots locally using an authorized account before running on an offline compute node. The BabyView model is gated. Its checkpoint stays in the access-controlled Hugging Face cache. The public web DINOv2 checkpoint supplies a secondary comparison. The architecture-matched web DINOv3 comparison awaits authorized weights. [Model and split specification](protocol.json) · [BabyView model card](https://huggingface.co/mcxfrank/babyview-dino-vitb16) · [Web DINOv2 model card](https://huggingface.co/facebook/dinov2-base) · [Web DINOv3 model card](https://huggingface.co/facebook/dinov3-vitb16-pretrain-lvd1689m)

The populated dataset is in `benchmark_data/v1` under `pilot/unreal`. Each NPZ contains synchronized, pre-action head and fixed observations at 224 × 168, expert actions, hand proprioception, object/goal coordinates and a reset ID. Native replay is required before saving. Each task has 54 successful physical trajectories with both surfaces and both cameras. The first 10 and first 50 IDs form nested training subsets. Every primary fit has 400 optimizer updates. The test range is 100000–100099. Development and transfer ranges are separate. The [native reset manifest](../results/benchmark_v1/resets.jsonl) records initial object, goal, hand and camera poses for every training and test start. Full per-policy scores include all 100 episode outcomes.

Run these commands from `pilot/unreal` inside the graphics session for collection and evaluation. Set `DATA` and `RESULTS` to new directories for a fresh run. On Della, `~/.conda/envs/dinov3/bin/python` was used for the policy commands.

```bash
DATA=Saved/my-seated-data
RESULTS=Saved/my-seated-results
python benchmark/collect.py "$DATA/demonstrations" --render --count 54
for mode in babyview web-dinov2 random; do
  python benchmark/policy.py train "$DATA/demonstrations" "$DATA/models" --mode "$mode" --device cuda
done
python benchmark/evaluate_matrix.py "$DATA/models" "$RESULTS/primary" --workers 3 --device cuda
for mode in state blind; do
  python benchmark/policy.py train "$DATA/demonstrations" "$DATA/models" --mode "$mode" --finishes plain --views none
  python benchmark/policy.py eval "$DATA/models/$mode" "$RESULTS/controls_verified"
done
```

A policy checkpoint contains its fitted action head and the exact demo IDs, budget and training seed. A worker journals each completed rollout and resumes on the next seed. Separate workers share a POSIX record lock per score file, verified across two Della nodes. The release counts one record per checkpoint and reset. [Concurrency check](../results/benchmark_v1/concurrency_check.json) Primary and published secondary scores use checkpoints from `benchmark_data/v1/models`. The filenames under `results/benchmark_v1/primary` identify encoder, task, surface, camera, demo budget and policy seed. Compare paired rates through the [per-cell summary](../results/benchmark_v1/summary.json). The [audit](../results/benchmark_v1/audit.json) records positivity, intervention, penetration and visibility checks. The [file manifest](../results/benchmark_v1/manifest.json) fingerprints project content, heads and demonstration files. A coarse 8 × 8 RGB policy provides an additional plain/head control. Its trained readout has 145,347 parameters, compared with 157,587 for each frozen encoder. [Training audit](../results/benchmark_v1/training_check.json)

## Geometry and visual interventions

Three scanned objects are held out of all action demonstrations. They use their own convex collision geometry and support their original photo texture or a neutral surface. Run a development gate before publishing a new object/skill score. For the released set, all three qualify for reach. Only the baby car qualifies for push. The diagnostic output keeps both below-threshold cases. The shift challenge moves the cube 5 cm left or right after decision two. Compare a stream of updated head images with the initial image held fixed, preserving current proprioception. [Per-mesh gates](../results/benchmark_v1/scan_gate) · [Perturbation checks](../results/benchmark_v1/intervention_gate/episodes.jsonl)

```bash
python benchmark/check_interventions.py Saved/my-seated-results/intervention_gate
python benchmark/validate.py Saved/my-seated-results/scan_gate/baby_car --asset baby_car --finishes photo neutral --count 100 --start 65000 --branch
python benchmark/policy.py eval benchmark_data/v1/models/babyview/push/plain/head Saved/my-seated-results/transfer --asset baby_car --budgets 50 --count 100 --start 110000 --device cuda
python benchmark/policy.py eval benchmark_data/v1/models/babyview/reach/plain/head Saved/my-seated-results/shift --shift -1 --observations initial --budgets 50 --start 120000 --count 50 --device cuda
```

Run the complete secondary suites with `python benchmark/evaluate_secondary.py benchmark_data/v1/models results/benchmark_v1 --probe shift --mode babyview` or with `--probe transfer` and a frozen encoder name. The shift suite includes an unshifted paired control. GPU sensitivity replays use the same checkpoint and 100 seed IDs on a second device, with a separate output directory.

The original four native fixtures passed regression checks after adding the task API. An instrumented build also preserved the success/failure labels while exposing the exact qualifying physics tick. [Runtime fingerprints](../results/benchmark_v1/runtime_versions.json) · [Original-fixture regression](../results/benchmark_v1/legacy_regression.json) · [Cross-device checks](../results/benchmark_v1/hardware_check.json)

Regenerate the tables and PDF from the published records with the commands below. The analysis requires the full matrix, coherent hashes, all 100 shared reset IDs, both secondary probes and complete three-seed cells.

```bash
python benchmark/check_heads.py benchmark_data/v1 results/benchmark_v1/training_check.json
python benchmark/audit_release.py results/benchmark_v1 benchmark_data/v1
python benchmark/analyze.py results/benchmark_v1
python benchmark/report.py results/benchmark_v1
```

## Camera review and assets

Aggregate reference measurements use a child-disjoint split and equal child weights. The simulator remains a proxy for seated near-field play. It shows a hand much more often than the sampled real footage. The blinded rating packet compares two camera/lighting configurations to reserved seated-play reference frames. Authorized reviewers independently rate framing, hand scale, occlusion and lighting from 1 to 5, using NA when a feature cannot be assessed. A coordinator retains the randomized decode key and can report paired per-item differences and inter-rater agreement. The private packet and raw reference footage stay outside the benchmark tree. [Reference measurements](../results/benchmark_v1/babyview_view_reference.json) · [Renderer measurements](../results/benchmark_v1/simulated_view.json) · [Calibration trials](../results/benchmark_v1/calibration_trials.json) · [Private packet generator](review_sheet.py)

The project contains derived geometry for the seated child and room furniture from the neighboring egogen asset collection. The scanned baby car, bunny racer and crayon box are from Google LLC under CC BY 4.0. The manifest identifies each source, texture, scale and collision decomposition. Rug and wooden print textures derive from Poly Haven. To regenerate, use `prepare_child.py` for the rig and external head, `prepare_surfaces.py` for the rug and wood albedos, and `prepare_scans.py` with Blender and CoACD 1.0.14 for photo meshes. Import with the editor Python commandlets `make_materials.py`, `make_benchmark_materials.py` and `make_scans.py` in that order. Review upstream asset terms before redistribution. [Scan credits](../Art/Scans.json) · [Google Scanned Objects](https://scanned-objects.google-research.com/) · [Hessian texture](https://polyhaven.com/a/hessian_230) · [Wood texture](https://polyhaven.com/a/brown_planks_03)

The new paid GPU diagnostic used one Lambda A10, confirmed terminated. Its estimated cost was $0.55. Simulator rollouts and policy training used Della. [Cost record](../results/benchmark_v1/cloud_cost.json)

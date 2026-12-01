# ChildPlay v2

For the v2b Studio, leaderboard submissions, and four-pillar evaluation, see the [ChildPlay v2b evaluation kit](../results/v2b_eval_kit/README.md).

Open the [scenario gallery](../results/benchmark_v2/index.html) or [one-image overview](../results/benchmark_v2/overview.jpg) on CPU. Each card has a target cue, a synchronized head/fixed camera video, a start/contact/terminal image and the complete episode log. The clips use a simulator-state expert. The [original proposal](../../../original_plan.pdf) motivates the five skills. The Unreal implementation uses the same child hand controller across visual conditions. This changes the embodiment from the original Panda-arm proposal. The avatar and head-camera mount are viewpoint proxies. [Current research plan](../../../child_view_to_action_research_plan.pdf)

## Run the interactive simulator

On Della, enter the repository and request a graphics-capable compute node. The native projects and installed engine already exist in this workspace. The two-camera viewer needs Vulkan. Geometry-only control works on CPU.

```bash
cd /scratch/gpfs/BRENDEN/changho/child-action-bench
srun -A brenden -N1 -n1 -c4 --mem=24G --gres=gpu:a100:1 --constraint=gpu80 -t 00:30:00 --pty bash
hostname
export SDL_VIDEODRIVER=x11
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.x86_64.json
export VK_ICD_FILENAMES="$VK_DRIVER_FILES"
xvfb-run -a -s '-screen 0 1024x768x24 -nolisten tcp' python -m pilot.unreal.benchmark_v2.viewer
```

Forward port 8765 from the compute node. In a local terminal, replace `ALLOCATED_NODE` with the hostname printed above. Open `http://127.0.0.1:8765` in the local browser.

```bash
ssh -N -J cs1095@della.princeton.edu -L 8765:127.0.0.1:8765 cs1095@ALLOCATED_NODE
```

The viewer opens on the development split used by the gallery. Choose a situation, skill and object, check the target thumbnail, then move or rotate the hand and adjust the grip. **Expert step** advances one decision. **Play expert** runs to termination. Crawl and walk add forward/reverse and yaw controls. Reset changes the start seed or the surrounding room. Stop the viewer with Ctrl-C and exit the compute shell to release the allocation. NumPy, Pillow and SciPy are required. The current editor is installed at `/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3`. Rebuild the native module after C++ edits.

```bash
export UE_ROOT=/scratch/gpfs/BRENDEN/changho/egogen/external/unreal/UE_5.8.3
bash "$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" ChildReachEditor Linux Development "-Project=$PWD/pilot/unreal/ChildReach.uproject" -MaxParallelActions=3 -WaitMutex
```

## Character motion

The latest comparison pairs the previous v2 seated push and skeletal crawl with their revised motion, using the same saved commands and camera settings. The top row shows the body from a common inspection angle. The bottom row shows what the head camera sees as the avatar moves. [Two-scene comparison](../results/posture_motion/motion_comparison.mp4) · [Comparison still](../results/posture_motion/comparison.jpg) · [Replay measurements](../results/posture_motion/audit.json)

In floor sitting, the feet follow the orientation of the shins. One knee stays folded while the other leg extends, and the torso leans into the push while the left wrist stays in place. In the crawl, the hands and knees have different support times. The knees flex as each leg advances, the pelvis and shoulders turn slightly in opposite directions, and the cadence eases as the avatar approaches the ring. The revised right-hand path also moves the simulated finger pads during the approach. The logged base and ring paths and the contact and success ticks matched between versions in both recordings. The seated comparison used the gallery reset sequence. A separate cold-start replay of the earlier seated build missed the ring.

The head view shows the visible fingers during grasping. The body inspection view follows the avatar so the elbows, hips and planted limbs stay in frame. In the floor-lift comparison the two builds received the same 22 commands and recorded matching contact and scoring events. Set `CHILD_BENCH_FLAGS=-PlayBodyReview` when launching the viewer to use the inspection angle in the external view. Use the default fixed camera for benchmark captures. [Four-situation motion review](../results/benchmark_v2/limb_review.mp4) · [Earlier and revised floor lift](../results/benchmark_v2/limb_comparison.jpg)

The default avatar uses a procedural mesh. It now keeps finger segment lengths fixed, uses the Blender skin weights at the wrist, and blends eight authored phases for each approach. The physical controller uses simplified finger pads. The thumb and index track their pad targets within reach, while the three remaining visible fingers curl with grip aperture. The approach animations do not model load transfer or balance.

### Skeletal crawl-to-reach pilot

Open the [four-view replay](../results/crawl_rig_pilot/crawl_to_reach.mp4) or the [three-moment comparison](../results/crawl_rig_pilot/transition.jpg). The top row compares the earlier avatar and the Unreal skeletal rig under identical commands. The bottom row shows the skeletal replay through the head and fixed benchmark cameras. The final segment repeats the handover and reach at half speed.

The benchmark uses the skeletal rig for **crawl / reach** and **crawl / lift**. In the interactive viewer, append `--crawl-rig --body-review` to open directly on crawl / reach with seed 64000 and the close inspection camera. Select **Play expert** to reproduce the approach or use the hand and base controls yourself. Omit `--body-review` for the standard fixed external camera.

The shirt, trousers and skin share the original Blender skeleton. A pelvis-rooted Unreal Full Body IK rig places the support wrists, knees and ankles, and guides the chest and head. The left palm anchors in world coordinates while the pelvis moves toward it and the right palm releases. Finger joints follow the physical thumb and index pads. The body weight shift is animated. Chaos handles the object and fingertip collisions. Support forces and balance remain unmeasured. [Epic Full Body IK](https://dev.epicgames.com/documentation/unreal-engine/control-rig-full-body-ik-in-unreal-engine) · [Control Rig asset](../Content/PlayV2/Crawl/CR_Crawl.uasset)

On the saved 59-command ring approach, both versions recorded first contact at tick 175 and success at tick 176. Across 60 decision observations, left knee flexion ranged from 84° to 121° and right knee flexion ranged from 65° to 118°. The lowest sampled foot skin vertex cleared the local floor or mat by 2.27 mm. Across the 18 observations from handover through contact, the left-palm landmark moved at most 0.32 mm from its initial support point. At the first post-contact observation, the closest sampled distal index skin vertex was 3.75 mm from the visible ring mesh. The physical scorer uses the finger pad and collision geometry. These measurements cover this start. The pose and timing are animator-authored and have yet to be validated against recorded child motion. [Measurements and build hashes](../results/crawl_rig_pilot/audit.json)

The editor-ready assets are in `Content/PlayV2/Crawl`. To regenerate them on Della from the repository root, run the following in the existing Unreal and Blender environments. The FBX importer reconstructs its bind pose during import. Inspect the wrist, knee and foot coordinates in the import log if changing the source skeleton.

```bash
../egogen/.venv/bin/python pilot/unreal/prepare_crawl_avatar.py ../egogen/assets/development_floor pilot/unreal/Art/CrawlAvatar.fbx
"$UE_ROOT/Engine/Binaries/Linux/UnrealEditor-Cmd" "$PWD/pilot/unreal/ChildReach.uproject" -run=pythonscript "-script=$PWD/pilot/unreal/make_crawl_rig.py" -unattended -nop4 -nosound -nullrhi
```

To recapture all three synchronized replays on a graphics-capable node, run `python -m pilot.unreal.benchmark_v2.crawl_review` in the same Vulkan and display environment as the viewer. The command reads the saved action stream, verifies that the two pilot camera runs agree, and writes the video, still and measurements under `pilot/unreal/results/crawl_rig_pilot`.

## Scenario design

| Situation | Body and support | Playable stationary skills |
| --- | --- | --- |
| Floor play | Floor-seated, play mat | Reach, lift, push, place, open |
| High chair | Seated, feeding tray and footrest | Reach, lift, push, place, open |
| Low table | Standing at a child-height surface | Reach, lift, push, place, open |
| Shelf | Standing at a shelf | Reach, lift, place, open |
| Book nook | Seated, low work tray and seating | Reach, lift, place |
| Patio | Floor-seated, outdoor play mat | Reach, lift, push, place |
| Stroller | Seated, stroller tray | Reach, lift |

These are 28 stationary skill–situation pairs. Two routes, crawling to the floor workspace and walking to the shelf, each end in a reach or lift, giving 32 selectable scenarios. The approach starts 34–46 cm behind the workspace stance with a 5–9 cm lateral offset. The agent controls forward motion and heading before completing the manipulation. The walk pairs a bounded kinematic base with a distance-driven stride and planted-foot correction. Both routes track the target workspace with the head camera. Locomotion biomechanics and freely navigable full rooms are outside the validated scope.

The controlled core crosses three situations, five skills, two rooms, two object finishes and two cameras. This gives **120 cells**. Each of the eight visual cells for one situation and skill can use the same native trajectory. The larger everyday catalog has situation-specific surroundings. Layout IDs vary furniture and visible distractors. The patio, chair, shelf and book-nook settings require human assessment for resemblance to the corresponding real contexts. [Same-tick captures](../results/benchmark_v2/controlled/floor_lift.jpg) · [Core comparison records](../results/benchmark_v2/controlled/matched_replays.json)

The inventory contains 60 variants in 15 categories plus two simple geometric references. It includes books, vehicles, rattles, rings, blocks, animal figures, cups, bowls, plates, spoons, baskets, bins and three hinged-container categories. Fourteen imported scans come from Google Scanned Objects. The asset manifest records their source IDs and hashes. Other geometry was authored parametrically. Four variants of one procedural design share a lineage. Only training-disjoint source lineages qualify for the separate family-transfer comparison. The `geometry="cuboid"` and `geometry="cylinder"` options change the mesh and collision for a rigid-object task. The `finish` comparison preserves both. [Manifest](../Content/PlayV2/assets.json) · [Google Scanned Objects](https://scanned-objects.google-research.com/)

## Controls, observations and scores

```python
from pilot.unreal.benchmark_v2.environment import ChildPlay

with ChildPlay(render=False) as world:
    obs = world.reset("highchair/place", seed=64000, camera="none", split="dev")
    obs, reward, terminated, truncated = world.step([0, 0, 1, 0, 0, 0, 1])
```

A decision advances up to three 30 Hz physics ticks. The first three controls are body-frame displacement in cm, bounded to a 1.8 cm norm. The next three are a right-handed rotation vector in degrees, bounded to 12°. Positive local X points forward, positive Y right and positive Z up. Aperture is absolute, from 0 (1.05 cm) to 1 (6 cm). Route actions append two normalized controls for forward speed and yaw. Maximum crawl and walk speeds are 18 and 32 cm/s, and the yaw limit is 65°/s. Both policies and experts use this API. The policy observes the selected RGB frame, target thumbnail and 12 proprioceptive values covering local index position, commanded hand centre, wrist Euler angles, aperture and base velocities. For a paired cue intervention, use the same reach or lift reset twice and set `swap_cue=True` on the second reset. The target and foil exchange scoring roles at their original positions. Native object state is available to the evaluator and privileged controls through `world.audit`.

| Skill | Native success condition |
| --- | --- |
| Reach | Index centre stays within 1.05 cm of the designated collision surface for two physics ticks. |
| Lift | Opposing thumb/index surface contact closes the grip. While held, the lowest collision point rises at least 5 cm above its settled starting height for 15 ticks. |
| Push | At least 1 cm of goal-directed motion during qualifying contact, followed by hand separation, the entire collision shape inside the marked region and 15 stable ticks. |
| Place | The object was lifted, the hand released it, the whole collision geometry fits inside the cavity, and its bottom rests near the receptacle floor for 15 stable ticks. |
| Open | Following target contact or grasp, the physical hinge angle is at least 60° for 15 ticks. |

For push and place, stable means a linear speed below 1 cm/s and angular speed below 18°/s. A wrong-first foil contact terminates with zero reward. Success yields one. The rigid grasp uses a bounded spring to follow the wrist after bilateral contact. Opening uses a constrained Chaos lid and grasp joint. The approach challenge additionally requires a stopped base within arm reach. [Thresholds, horizons and splits](protocol.json) · [Native scorer](../Source/ChildReach/ChildPlayMode.cpp)

## Qualification and review

The gate passed for 84 of 93 development pairs and 157 of 186 training pairs. Every scenario has an eligible object in both splits. The current gallery shows 32 expert successes on the shared development seed. The high-chair plate push timed out in the earlier gallery and succeeded in the new capture. It remains excluded by its 74/100 qualification result. [Earlier plate-push timeout](../results/benchmark_v2/known_failures/highchair_push_seed64000/replay.mp4) The 117 negative controls produced zero false successes.

Each engineering qualification row identifies a scenario, exact asset and development start. The gate requires at least 95 expert successes in 100 attempts and a successful independent action replay on the designated audit start. Contacts and terminal events must agree, along with object, foil and hand poses within the recorded tolerances. Chaos can resolve near-contact events differently in independent runs. New demonstrations therefore receive a separate replay check. In the matched visual comparison Unreal switches materials and the visible room while holding the same physics tick. Both cameras observe that same state. [Browse the qualification table](../results/benchmark_v2/qualification.html) · [Development asset audit](../results/benchmark_v2/qualification_summary.json) · [Training asset audit](../results/benchmark_v2/qualification_train_summary.json) · [Known-negative outcomes](../results/benchmark_v2/negative_controls.json)

The camera audit renders a full scene depth pass and isolated target, goal and foil silhouettes at 224 × 168. The record gives projected and unoccluded pixel counts at the start, contact when recorded, and termination. Inspect low-visibility starts and hand occlusion before freezing visual eligibility. In the recorded development examples, all stationary targets had at least 71 visible head-camera pixels and 20 fixed-camera pixels at reset. The four approach starts had 16–17 and 9 respectively. At termination the target was completely occluded in the fixed view for floor, high-chair and book-nook placement, and in the head view for patio reach and crawling lift. Retain these cases when deciding which observations support a visual claim. [Pixel audit](../results/benchmark_v2/visibility.json)

The candidate situations come from caption matches in 580,967 active-hand clips across 51 children. The counts overlap. The evidence file includes child-balanced fractions. Two private review forms contain the same 40 sampled candidate clips per situation in independent orders. Code each clip for wearer action, posture/support, reachable object, camera visibility and overall acceptance. Use yes/no/unclear for acceptance, agree a posture vocabulary, and record disagreements before adjudication. The two forms are under `/scratch/gpfs/BRENDEN/changho/.childplay-review-v2/`. Human coding and visual scene sign-off are pending. Synthetic galleries can be opened independently of the restricted footage. [Aggregate evidence](../results/benchmark_v2/situation_evidence.json) · [Human review status](../results/benchmark_v2/annotation_review.json)

## Experiments after review

BabyView provides self-supervised visual pretraining. Simulator experts supply the action labels. The released BabyView ViT-B/16 was trained from scratch on about 9.7 million child-view frames sampled at 1 fps, using a batch of 512 and 200,000 updates. Its frozen EMA teacher supplies dense patch features. Compare it descriptively to the web DINOv3 ViT-B/16. Web DINOv2, a same-config random initialization, downsampled RGB, proprioception alone and privileged state are controls. A child-specific pretraining claim requires matched initialization, objective, frame count and updates across child, adult-egocentric and generic exposure. [BabyView model card](https://huggingface.co/mcxfrank/babyview-dino-vitb16) · [Checkpoint revisions and experiment settings](protocol.json)

The collection command saves one action stream, paired observations for all eight visual cells and one target cue per finish. Fit a separate policy per skill and condition. Within a skill, the default training order cycles through the three core situations. The nested budgets are 5, 10, 25, 50 and 100 episodes in total per policy. All encoders use the same accepted episode IDs, 400 updates and batch size 96. Use a CUDA environment with PyTorch, Transformers and the authorized snapshots for frozen-feature fitting. Controls can use CPU. The following commands describe the deferred workflow.

```bash
python -m pilot.unreal.benchmark_v2.demonstrations "$DATA/demos" --eligibility pilot/unreal/results/benchmark_v2/qualification_train_summary.json
python -m pilot.unreal.benchmark_v2.learning fit "$DATA/demos" "$DATA/lift-babyview.pt" --cache "$DATA/features" --skill lift --mode babyview --room plain --finish familiar --view head --budget 10 --seed 0
python -m pilot.unreal.benchmark_v2.learning rollout "$DATA/lift-babyview.pt" "$DATA/rollouts/lift-babyview.jsonl" --split novel_start --eligibility pilot/unreal/results/benchmark_v2/qualification_train_summary.json
python -m pilot.unreal.benchmark_v2.analysis "$DATA/rollouts" "$DATA/paired-results.json" --reference web-dinov3 --other babyview
```

Fresh starts, held-out mesh instances, training-disjoint asset lineages, new categories and held-out layouts have separate seed bands. Family-transfer cells only exist where the catalog contains an independent held-out lineage. For stronger transfer splits, qualify the candidate assets on engineering seeds and freeze the eligible identities before collecting policy outcomes. The analysis pairs policy seed and reset ID, calculates signed encoder-by-camera, finish and room interactions, and integrates the five-point efficiency curve over log budget. The v1 report remains the source for earlier learned-policy results. [V1 report](../results/benchmark_v1/benchmark_report.pdf)

## Asset provenance and rebuilds

Google LLC supplies the 14 scanned source objects under CC BY 4.0. We centre and uniformly scale them, orient vehicle axes, transfer texture colour to vertices, and build convex collision sections for Unreal. The character derives from MPFB / MakeHuman CC0 system assets recorded in the source actor manifest. The imported sofa and painted wooden chair use Poly Haven CC0 assets. The procedural object and furniture dimensions are in the authoring scripts. The new project-authored meshes carry no separately declared public redistribution license in this workspace. [GSO license](https://creativecommons.org/licenses/by/4.0/) · [Poly Haven license](https://polyhaven.com/license) · [Object source IDs and hashes](../Content/PlayV2/assets.json)

From the repository root, regenerate object meshes with a Python environment containing trimesh, SciPy, NumPy and Pillow. Generate the four body poses with Blender Python 4.5 and the existing development-floor bind data. The floor export also writes the right-arm and finger weights. The standing and crawling exports include eight phases of the approach motion. Unreal blends those poses by distance traveled and drives the reaching hand from the live wrist and finger pad positions.

```bash
../egogen/.venv/bin/python -m pilot.unreal.benchmark_v2.assets ../egogen/assets/bes/gso
python -m pilot.unreal.benchmark_v2.cues
for pose in floor chair stand crawl; do
  ../egogen/.venv/bin/python pilot/unreal/prepare_child.py ../egogen/assets/development_floor pilot/unreal/Content/PlayV2 --posture "$pose"
done
```


## Native bimanual scenarios

Use `floor/bimanual_lift` or `table/bimanual_lift` to grasp both handles of a wide bin. Success requires 8 cm of clearance and 11 consecutive 30 Hz physics ticks with both grasps, the bin within 10° of level, and no foil contact. Use `floor/hold_and_open` or `highchair/hold_and_open` to stabilize the base with the left hand while opening the right-hand lid grip. The lid must reach 60° and stay open for nine consecutive physics ticks with both hands engaged and less than 3 cm of base drift. The two variants for each scenario are in the train split.

```python
obs = world.reset("table/bimanual_lift", seed=64500, camera="none")
obs, reward, terminated, truncated = world.step(
    [0.8, 0, 0, 1, 0.8, 0, 0, 1]  # right dx, dy, dz, grip, then left dx, dy, dz, grip
)
```

Translations are in centimetres in the avatar's frame. Grip commands range from 0 (closed) to 1 (open). Pass two four-value vectors as `step(right, left_action=left)` for the same control. Use `reset(..., bimanual=True)` to expose both hands on existing scenarios or supply an eight-value action to enable the left hand during an episode. A compact right-only command leaves the left hand open. The legacy seven- and nine-value commands retain wrist rotation and route control. Bimanual observations add `left_proprio`. Read each hand's world palm and index tip, grip state, contact, aperture, and task measurements from `world.audit`.

The Slurm launchers `bimanual_build.sbatch`, `bimanual_verify.sbatch`, and `bimanual_vulkan.sbatch` build, qualify, and capture from the worktree root. Create `pilot/unreal/results/v2b_bimanual/logs` before submitting. For the Core v2a regression, retain the frozen `ChildReach.uproject`, `Binaries/Linux`, `Content`, and `Config` under `pilot/unreal/results/v2b_bimanual/runtime/frozen` before building. The verifier checks the frozen module SHA-256 before replay.

See the [qualification summary](../results/v2b_bimanual/summary.md) for verified counts and capture links.

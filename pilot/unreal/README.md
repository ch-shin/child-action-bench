# Child-view action benchmark in Unreal

The current benchmark trains frozen visual encoders to reach and push from a simulated seated child’s head camera or a synchronized fixed camera. Open the [results report](results/benchmark_v1/benchmark_report.pdf), [camera preview](results/benchmark_v1/benchmark_preview.jpg) or [learned reach video](results/benchmark_v1/preview/reach_plain_head_seed100000.mp4). The [benchmark guide](benchmark/README.md) covers running an episode, retraining policies and reproducing scores.

The editable project defaults to a seated pose with the left shin turned inward and the right foot beside the play area. The [two-camera comparison](results/seated_pose/seated_comparison.jpg) shows the same start with both poses. The [reach clip](results/seated_pose/revised_reach.mp4) replays the saved v1 fingertip commands with the revised body. To rebuild this body from the original Blender rig, run `prepare_child.py /path/to/egogen/assets/development_floor Content/Reach --floor-pose` using Python with bpy 4.5, NumPy and Pillow. Launch with `-ReachPoseV1` to reproduce v1 visuals.

## Earlier reach fixtures

The original fixture places a Blender-authored seated child beside a free 4 cm red cube. The shoulder, elbow, wrist, five fingertip landmarks and camera mount come from the seated character asset. The mount is 42.1 cm above the play surface. The reach holds the camera at a downward pitch of 73° with a 90° horizontal field of view. These settings describe the original diagnostic fixture. The current seated-play study uses the calibrated camera in the benchmark protocol.

## Packaged Unreal trial

The runtime is UnrealZoo 3.1.3 on Linux with Unreal Engine 5.7. The floor trace lands in a furnished living room in the `SuburbNeighborhood_Day` map. Unreal renders the scene and Chaos advances the cube. Python reads the head camera and sends kinematic fingertip commands. The raw episode records the actual moving component, the digit that swept against it, and the cube's world position. [UnrealZoo runtime](https://huggingface.co/datasets/UnrealZoo/UnrealZoo_UE5) · [UnrealZoo source](https://github.com/UnrealZoo/unrealzoo-gym)

The four runs share an initial target and arm posture. The fixed-target run checks the unperturbed push. The other three move the target 6.5 cm sideways during the reach. The adaptive controller updates its lateral aim from the image, the replay controller holds its pre-shift aim, and the high reach aims above the target. The scored displacement begins after relocation. The known-target control uses the same native collision and motion logic to isolate physics.

On the recorded RGB quartet, the adaptive aim moved 6.3 cm after the 6.5 cm intervention and the block moved 4.2 cm. Replay and high reach both missed. In the two successful pushes the lowest cube corner sank 5.2 and 6.3 mm below the nominal mat surface. Both exceeded the 2 mm tolerance. [RGB frames](results/rgb/reach_comparison.jpg) · [Episode scores](results/rgb/summary.json)

With the Linux game extracted, launch the shell script from its `Linux` directory on a machine with a supported Vulkan GPU. Run the client on the same machine. Use a fresh output directory for each quartet.

```bash
./UnrealZoo_UE5_7.sh SuburbNeighborhood_Day -RenderOffscreen -vulkan -nosound -windowed -ResX=640 -ResY=480 -unrealcvport=9000
```

```bash
python -m pip install unrealcv==1.3.2 numpy scipy pillow
python packaged/run.py Saved/Zoo --port 9000
python packaged/score.py Saved/Zoo
```

The `--geometry-control` option uses known target positions and omits rendering. The native hand colliders are 4.8 mm radius spheres. A sweep is a query against the target collider during the motor command. Displacement is read independently from the free rigid body after the movement. This diagnostic has a fixed forward reach and controls lateral aim. It does not train an encoder or evaluate learned policies. The packaged character uses rigid segments and flat material colors derived from the Blender asset.

## Editable Unreal project

`ChildReach.uproject` ran on the official Linux Unreal Engine 5.8.3 build, changelist 58210709. On a Lambda NVIDIA A10, each of the four conditions completed 96 steps with head-camera RGB and again with known target coordinates. When the block shifted 6.50 cm, the RGB controller adjusted its aim by 6.33 cm. The index finger pushed the free block forward 2.15 cm. The unshifted push moved it 1.93 cm. Replay and high reach both missed, with zero measured block travel. All recorded fingertip contacts in the two pushes came from the index finger. This fixture uses a single room, block and camera pose with a hand-coded red-block tracker. [Head-camera comparison](results/ue_5_8_3/rgb/reach_comparison.jpg) · [RGB scores](results/ue_5_8_3/rgb/summary.json) · [Known-target scores](results/ue_5_8_3/geometry/summary.json) · [Engine verification](results/ue_5_8_3/installation.json)

`ChildReach.uproject` contains the C++ implementation for the official Linux editor. Blender supplies the seated child mesh, its arm weights, skin texture, and the sofa and chair meshes. The native scene uses room-fixed area lights. Chaos simulates the free block and five force-driven fingertips. The scorer checks which fingertip hit, the normal impulse, block displacement, the lowest oriented cube corner, and alignment of the index collider with the rendered rig.

Run from this directory. The first command builds the editor module, imports the assets, starts four fresh Vulkan game processes and scores the RGB episodes. The second exercises the same physics with known target positions on a CPU. Set `REACH_OUTPUT` to choose the episode directory. The default engine path points to this workspace's sibling `egogen/external/unreal/UE_5.8.3` installation.

```bash
bash run.sh
bash run.sh /path/to/UE_5.8.3 --geometry
```

The art and bind pose needed by the editor are included. To regenerate them, run `prepare_child.py /path/to/egogen/assets/development_floor Content/Reach --art-dir Art` and run `prepare_room.py /path/to/egogen/assets/bes Art` with Blender's Python API. Blender-to-Unreal conversion maps forward from +Y to +X and converts meters to centimeters.

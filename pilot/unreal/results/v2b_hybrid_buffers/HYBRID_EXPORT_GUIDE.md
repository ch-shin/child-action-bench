# ChildPlay hybrid geometry export

The exporter pairs ChildPlay decision frames with metric depth, object and semantic masks, surface normals, edge conditioning, and a 3D scene graph. The same geometry can be opened in Blender or used to condition a video renderer. The export covers the frozen v2a stationary tasks and stationary live episodes that use the same camera and rig conventions.

## Export a frozen demo

Run from the repository root with Python, NumPy, SciPy, Numba, Pillow, and access to the Unreal editor. Set `UE_ROOT` if the editor is outside the repository's default engine location. For NumPy builds that use a threaded BLAS, set `MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` to avoid oversubscribing cores on these small matrices.

```bash
python -m pilot.unreal.benchmark_v2.hybrid_export demo \
  pilot/unreal/benchmark_data/v2a/demos/highchair/reach/0 /tmp/childplay-hybrid \
  --room plain --finish familiar
```

This command checks the shared rig and engine configuration against the freeze manifest and verifies the saved action digest. It uses a NullRHI replay to recover the audit fields omitted by the frozen demo format. It compares replayed ticks, proprioception, and privileged state to the demo and checks terminal success. Output is on the 168×224 frame grid. The frozen dataset stores paired RGB only for decisions preceding the terminal state, so the demo export uses those same decisions.

## Export a recorded live episode

Record `world.spec` and one copy of `world.audit` after reset and each `world.step()`. Save `{"config": world.spec, "states": states}` as JSON. For a matched room switch, record the active room and its corresponding pieces in the configuration. A single bundle represents one room throughout the replay. If saving RGB, put the paired `head` and `fixed` arrays and their shared `tick` array in a NumPy archive.

```bash
python -m pilot.unreal.benchmark_v2.hybrid_export live episode.json /tmp/childplay-live \
  --rgb rgb.npz --resolution native
```

Use `--resolution policy` for 168×224. The live exporter resizes native RGB with the benchmark's policy preprocessing and projects geometry directly onto that grid. Omitting `--rgb` produces a geometry-only bundle. Python clients with an episode in memory can call `export_episode(spec, states, output, rgb=rgb, resolution="native")` from `pilot.unreal.benchmark_v2.hybrid_export`. The input must start at reset so the exporter can integrate the seated head motion through each native control tick.

## Bundle format

The leading dimensions of the image arrays are `[decision, view, height, width]`. The view order is head, fixed. RGB and normals add a trailing channel dimension of three.

| Array in `hybrid_bundle.npz` | Encoding |
| --- | --- |
| `depth_cm` | float32 Z distance along the camera forward axis, in centimeters. Zero indicates no mesh hit. |
| `instance` | uint8 stable ID, with 0 for no mesh hit. Look up the actor and semantic class in `scene_graph.json`. |
| `semantic` | uint8 canonical class ID. |
| `normals_camera` | float32 unit vectors in camera axes. Zero marks missing geometry. |
| `edges` | uint8 edge condition, with 255 at instance boundaries, depth jumps greater than 1 cm, and normal changes greater than 25°. |
| `rgb` | Optional uint8 RGB captured on the matching pixel grid. |
| `tick` | int64 simulator tick per decision. |

Semantic IDs are **0** background and unclassified avatar regions, **1** support surface, **2** target object, **3** target lid, **4** foil object and foil lid, **5** exposed child hand/arm, **6** goal marker, **7** room furniture/clutter. The exporter preserves depth for unclassified avatar regions and gives them distinct instance IDs. For image-based conditioning, map normal components from `[-1, 1]` to `[0, 255]` and mask out pixels with zero depth. Use a consistent clip range across an episode when encoding metric depth as an image. The showcase uses Turbo from 0 to 110 cm and saturates larger values. Apply the receiving model's color palette to semantic IDs if needed.

`scene_graph.json` holds per-view `K`, camera-to-world `T_world_cam`, and target, foil, palm, tip, goal, and available lid keypoints. Camera coordinates use right, down, forward. Unreal world coordinates use forward, right, up in centimeters. The basis change between these conventions includes a reflection. Pixel coordinates use image-edge origin, so the first pixel center is `(0.5, 0.5)`. Bounds are the visible pixel rectangle as `[left, top, right_exclusive, bottom_exclusive]` or null when occluded. Point-only audit landmarks, such as the fingertip pad, have no orientation. A goal can have a projected point without visible marker geometry.

`scene_meshes.npz` contains static topology and per-decision posed geometry in world centimeters. The bundled Blender script opens either camera and a chosen decision with those meshes and the scene graph. Its material colors identify semantic classes.

```bash
blender -b --python /tmp/childplay-hybrid/reconstruct_blender.py -- \
  --frame 0 --view fixed --output /tmp/childplay-fixed.blend
```

## Reconstruction fidelity

The exporter uses the frozen camera calibration, rig bind meshes, dual-quaternion arm weights, prop mesh triangles, Unreal-exported static furniture and primitive LOD0 triangles, and the configured room transforms. Depth uses the 0.5 cm Unreal near clip. Static furniture normals follow the mesh facets. Texture, shadows and image postprocessing are supplied by the RGB capture.

The frozen audit reports the index pad, commanded aperture and wrist rotation, but omits the thumb pad. The hand reconstruction estimates the thumb from those fields, so contact can change hand silhouettes. Target lid translation is inferred from the hinge because the audit exposes only lid rotation. An unobserved foil lid uses the closed hinge transform. Actor orientations and floor lean use the precision available in telemetry. Locomotion and alternate debug camera configurations require camera and rig data beyond this audit format.

## Verification

`alignment_report.json` compares exported masks to hand-traced native RGB silhouettes for the eight reset views and four views during interaction. It compares policy-grid pixel counts at every decision to Unreal's independent `-BenchVisibility` depth pass. The RGB annotations include the source frame SHA-256 and persist in `rgb_reference_polygons.json`. Target statistics group the target body and lid. Foil statistics group the foil body and lid. RGB outlines have boundary uncertainty, especially for thin geometry, shadows and small objects. Unreal's depth pass reports counts only and uses a 0.12 cm visibility tolerance.

The H200 capture and analysis can be repeated with these commands. The included RGB annotations apply to the specific recorded frames identified by their digests.

```bash
capture_dir=/absolute/path/to/capture
mkdir -p "$capture_dir"
sbatch --output="$capture_dir/slurm.log" \
  pilot/unreal/benchmark_v2/verify_hybrid_buffers.sbatch "$capture_dir"

out=pilot/unreal/results/v2b_hybrid_buffers
python -m pilot.unreal.benchmark_v2.verify_hybrid_buffers verify \
  "$capture_dir" "$out/rgb_reference_polygons.json" "$out"
```

The sample bundle contains a full native-resolution `highchair/reach` replay with both camera views and the terminal frame.

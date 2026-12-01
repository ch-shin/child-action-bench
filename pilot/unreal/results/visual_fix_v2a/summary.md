# Stationary Core v2a visual fixes

Della NVIDIA A100 Vulkan, dev seeds 64500–64519, 20 pairs. Target counts and images use 224×168 policy resolution.

| Metric | Before | After |
|---|---:|---:|
| Starts below 48 target px in either view | 201/400 | 0/400 |
| Observed contacts with zero target px in either view | 13/340 | 0/340 |
| Matched spoon lift familiar luma gap, head/fixed | 3.9/5.2 | 88.2/87.5 |
| Matched spoon lift neutral luma gap, head/fixed | 33.3/27.3 | 54.6/56.2 |
| Familiar spoon lift severe flags, head | 20/20 | 0/20 |
| Floor leg area, lower head half, median start/contact | 12.43%/14.54% | 0.49%/1.22% |
| Maximum floor leg overlap of a goal edge at start | 4 px | 0 px |

20/20 pairs met the start gate, with 0 zero-pixel starts. 17 pairs met the observed-contact gate, with 340/340 contacts at 10 px or more in both views. Proximity ended 60 episodes before physical contact.
High-chair start medians across both finishes, cameras and rooms span 20.9–101.4/255, with 0 severe flags. The maximum floor leg coverage at start is 1.33%. The 60 floor/push starts have a maximum of 0 leg pixels touching a goal edge.

Fixed camera, Unreal cm. Floor `(53, -16, 48)` aims at `(8, 5, 14)` with 80° horizontal FOV. Chair `(55, -7, 52)` aims at `(24, 9, 12)` with 57° horizontal FOV. Tray linear RGB is `(0.105, 0.075, 0.065)`.
Ankle rotation relative to the parent-relative rest pose is 24.0° right and 23.0° left. The lowest baked vertex is 0.025 cm above the mat. The arm skin and left-support bind data match their previous bytes.
The head and body renders show a clear push-goal edge and a seated forward lean with left-hand support. The ankle and shin surfaces stay above the mat in the review views.

Della NullRHI matched exactly on 111/111 comparisons. The immediate suite covers eight scenarios and both high-chair push utensils. Ruff check and format check passed on four Python files. The installed engine was mounted read-only for the build. Lambda spend was $0.

| SHA-256 | |
|---|---|
| ChildReachEditor module | `9e6a158f3738c2028219f4c7103bb33b70e748e2bc553bee5381e15de968afde` |
| `floor.bin` | `cc5ee1f0442b779f6f750ed2b19c9fcb203dead6fd07973c8d9c062483922837` |
| `arm_skin.bin` | `306b585e72b5d8bd3a267b2d2e3ff5cd8dfe1357e2980bfdd3cdd15a3d547dde` |

[Visibility](visibility_report.json) · [Determinism](determinism_check.json) · [Before and after](three_defects_before_after.jpg) · [Policy views](policy_view_keymoments_fixed.jpg)

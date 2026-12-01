# Child view to action

**Start with the [v2 scenario gallery](pilot/unreal/results/benchmark_v2/index.html)** or the [single-image overview](pilot/unreal/results/benchmark_v2/overview.jpg). Each recording shows synchronized child and fixed camera views. The interactive simulator supports reaching, lifting, pushing, placing and opening across seven everyday situations, plus crawling and walking approaches. [Run the simulator](pilot/unreal/benchmark_v2/README.md) · [Matched room, finish and camera comparison](pilot/unreal/results/benchmark_v2/controlled/floor_lift.jpg)

V2 is available for design review. At least one asset qualified for each of the 32 scenarios. The 100-start expert and independent-replay gate passed for 84 of 93 development pairs and 157 of 186 training pairs. Human review and the v2 learned-policy experiment are pending. [Per-asset qualification table](pilot/unreal/results/benchmark_v2/qualification.html) · [V2 protocol](pilot/unreal/benchmark_v2/protocol.json)

The latest motion comparison shows the previous and revised avatars side by side during a seated ring push and a crawl to reach the ring. Both versions receive the same saved commands. The gallery above retains its original captures. [Watch the comparison](pilot/unreal/results/posture_motion/motion_comparison.mp4) · [Open the comparison still](pilot/unreal/results/posture_motion/comparison.jpg)

## Published v1 pilot

The Unreal Engine benchmark measures how well an agent learns to touch a target or push it into a marked goal from paired seated-head and fixed-camera observations. The first pilot compares frozen BabyView DINOv3, web DINOv2 and an architecture-matched random encoder on shared demonstrations and held-out starts.

- Open the [benchmark report](pilot/unreal/results/benchmark_v1/benchmark_report.pdf) for results, paired comparisons, camera calibration and object-transfer checks.
- See the seated pilot’s [seated pose from both cameras](pilot/unreal/results/seated_pose/seated_comparison.jpg) and [reach replay](pilot/unreal/results/seated_pose/revised_reach.mp4). The v1 recordings show [the original camera views](pilot/unreal/results/benchmark_v1/benchmark_preview.jpg), [a successful learned reach](pilot/unreal/results/benchmark_v1/preview/reach_plain_head_seed100000.mp4) and [a timed-out learned push](pilot/unreal/results/benchmark_v1/preview/push_plain_head_seed100000.mp4).
- Use the [benchmark guide](pilot/unreal/benchmark/README.md) to run the interactive Python environment, reproduce the training or inspect individual trials.
- The [research plan](child_view_to_action_research_plan.pdf) records the scientific questions and decision criteria. The [frozen protocol](pilot/unreal/benchmark/protocol.json) records the executed pilot design.

## V1 scenario coverage

The released Unreal pilot uses one furnished living-room layout, one seated child, and one target at a time. It includes six scored object–skill pairs.

| Target | Reach and touch | Push into a goal | Role |
| --- | --- | --- | --- |
| Cube | Scored | Scored | All action demonstrations and the primary experiment |
| Baby car | Scored | Scored | Held-out mesh |
| Bunny racer | Scored | Below the expert threshold (81/100) | Held-out mesh |
| Crayon box | Scored | Below the expert threshold (54/100) | Held-out mesh |

The primary cube experiment crosses two skills, two cameras (head and fixed), and two finishes (plain and toy print), giving eight experimental conditions. Starts vary the hand, target, head-camera pose and push goal within the same layout. One additional reach challenge shifts the cube 5 cm left or right after the second action. The three scanned props are pictured together in the [object preview](pilot/unreal/results/benchmark_v1/scan_preview.jpg). The [expert audit](pilot/unreal/results/benchmark_v1/audit.json) and [rollout summary](pilot/unreal/results/benchmark_v1/summary.json) record which pairs qualified and received learned-policy scores.

The original proposal describes the five skills and the controlled visual comparisons. The November 30 implementation extends the seated pilot to the catalog above. [Original proposal](original_plan.pdf) · [Current research plan](child_view_to_action_research_plan.pdf)

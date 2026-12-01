"""Pose the original Blender leg bones and return positions on the exported UV topology."""

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree


def mesh_positions(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array(
        [evaluated.matrix_world @ v.co for v in evaluated.data.vertices],
        dtype=np.float32,
    )


def fade(t):
    t = np.clip(t, 0, 1)
    return 1 - t * t * (3 - 2 * t)


def bend_leg(rig, side, ankle, knee_pole, foot_yaw, foot_roll, ankle_flex=None):
    bones = [
        rig.pose.bones[f"{name}.{side}"]
        for name in ("upperleg01", "lowerleg01", "foot")
    ]
    hip, knee, heel = [rig.matrix_world @ b.bone.head_local for b in bones]
    thigh, shin = knee - hip, heel - knee
    # Solve the two-link chain with its anatomical knee as the sole hinge.
    hip = rig.matrix_world @ bones[0].head
    target = Vector(ankle) - hip
    axis = target.normalized()
    along = (thigh.length_squared - shin.length_squared + target.length_squared) / (
        2 * target.length
    )
    across = math.sqrt(thigh.length_squared - along**2)
    pole = Vector(knee_pole) - hip
    thigh_pose = axis * along + (pole - axis * pole.dot(axis)).normalized() * across
    shin_pose = target - thigh_pose

    def frame(segment, normal):
        y = segment.normalized()
        x = normal.normalized()
        return Matrix((x, y, x.cross(y))).transposed()

    # In the standing rest pose knee flexion brings the heel backwards.
    # Keeping that hinge axis for both segments also carries the trouser seam around the knee.
    rest_normal = thigh.cross(shin)
    if rest_normal.dot(thigh.cross(Vector((0, -1, 0)))) < 0:
        rest_normal.negate()
    bent_normal = thigh_pose.cross(shin_pose)
    foot_rotation = Matrix.Rotation(math.radians(foot_yaw), 3, "Z") @ Matrix.Rotation(
        math.radians(foot_roll), 3, "Y"
    )
    rotations = [
        frame(bent, bent_normal) @ frame(rest, rest_normal).transposed()
        for rest, bent in ((thigh, thigh_pose), (shin, shin_pose))
    ]
    if ankle_flex is not None:
        # Flex about the rest foot's lateral axis after transporting it with
        # the shin. A world-space yaw at a bent knee twists the ankle.
        foot_rotation = rotations[1] @ Matrix.Rotation(math.radians(ankle_flex), 3, "X")
    for bone, rotation in zip(bones, [*rotations, foot_rotation]):
        world_rest = rig.matrix_world @ bone.bone.matrix_local
        world = (rotation @ world_rest.to_3x3()).to_4x4()
        world.translation = rig.matrix_world @ bone.head
        bone.matrix = rig.matrix_world.inverted() @ world
        bpy.context.view_layer.update()
    if (rig.matrix_world @ bones[-1].head - Vector(ankle)).length > 0.0001:
        raise ValueError("The leg rig did not reach the authored ankle position")


def stride_sample(phase):
    t = (phase / math.pi) % 2
    if t < 1:
        # Linear stance cancels the advancing body's translation.
        return 1 - 2 * t, 0
    t -= 1
    return -1 - 2 * t + 12 * t**2 - 8 * t**3, math.sin(math.pi * t)


def crawl_stride(rig, side, offset, swing):
    # The weight-bearing contact is the knee. Advance that joint first, then
    # fold the shin behind it while keeping both bone lengths constant.
    tilt = Matrix.Rotation(math.radians(-25), 3, "X")
    hip, knee, heel = [
        tilt @ (rig.matrix_world @ rig.pose.bones[name + "." + side].head)
        for name in ("upperleg01", "lowerleg01", "foot")
    ]
    thigh, shin = knee - hip, heel - knee
    across = 0.024 * swing * (1 if side == "R" else -1)
    x, y = thigh.x + across, thigh.y + 0.031 * offset
    knee = hip + Vector((x, y, -math.sqrt(thigh.length_squared - x * x - y * y)))
    rise = heel.z + 0.019 * swing - knee.z
    horizontal = Vector((shin.x, shin.y, 0)).normalized()
    ankle = knee + horizontal * math.sqrt(shin.length_squared - rise * rise)
    ankle.z += rise
    # The toes sit below the ankle. Leave clearance while the shin changes
    # pitch around the weight-bearing knee in the baked stride.
    ankle.z += 0.010
    return tilt.transposed() @ ankle, tilt.transposed() @ knee


def rest_left_arm(rig, pose, phase):
    bones = [rig.pose.bones[n + ".L"] for n in ("upperarm01", "lowerarm01", "wrist")]
    shoulder, elbow, wrist = [rig.matrix_world @ b.head for b in bones]
    upper, lower = elbow - shoulder, wrist - elbow
    # Wrist height includes the thickness of the palm. The chair tray sits 9 cm
    # above the local origin. The crawl pose is pitched down 25 degrees in Unreal.
    target, yaw, pitch, roll = {
        "play_floor": ((-0.120, 0.103, 0.2005), 2, 0, -6),
        "chair": ((-0.133, 0.202, 0.121), -8, -4, -4),
        "stand": ((-0.142, 0.115, 0.062), 3, -48, -32),
        "crawl": ((-0.131, 0.267, 0.109), 2, 23, 0),
    }[pose]
    target = Vector(target)
    if phase is not None:
        offset, swing = stride_sample(phase)
        if pose == "crawl":
            # Compensate the body pitch to plant the palm during stance.
            tilt = Matrix.Rotation(math.radians(25), 3, "X")
            target += tilt @ Vector((0, 0.031 * offset, 0.025 * swing))
        elif pose == "stand":
            target.y += 0.035 * offset
    delta = target - shoulder
    axis = delta.normalized()
    length = min(delta.length, upper.length + lower.length - 0.0001)
    along = (upper.length_squared - lower.length_squared + length**2) / (2 * length)
    pole = Vector(
        (-0.12, -0.07, -0.11) if pose == "play_floor" else (-0.10, -0.13, -0.06)
    )
    across = (pole - axis * pole.dot(axis)).normalized()
    bent = axis * along + across * math.sqrt(max(0, upper.length_squared - along**2))
    forearm = axis * length - bent
    # Use the evaluated source pose as the bind frame so that lowering the
    # shoulder does not inherit the armature's original standing wrist twist.
    bind = [(rig.matrix_world @ b.matrix).copy() for b in bones]
    hand = (
        Matrix.Rotation(math.radians(yaw), 3, "Z")
        @ Matrix.Rotation(math.radians(pitch), 3, "X")
        @ Matrix.Rotation(math.radians(roll), 3, "Y")
    )
    for b, matrix, rot in zip(
        bones,
        bind,
        [
            upper.rotation_difference(bent).to_matrix(),
            lower.rotation_difference(forearm).to_matrix(),
            hand,
        ],
    ):
        world = (rot @ matrix.to_3x3()).to_4x4()
        world.translation = rig.matrix_world @ b.head
        b.matrix = rig.matrix_world.inverted() @ world
        bpy.context.view_layer.update()


def floor_vertices(child, source, pose="floor", phase=None):
    bpy.ops.wm.open_mainfile(filepath=str((source / "actors.blend").resolve()))
    rig = bpy.data.objects[child["blender_rig"]]
    parts = [p for p in child["meshes"] if not p["head"]]
    # UV seams duplicate vertices in the Unreal export. Match them in the
    # original pose, before bending either leg, so seams stay closed.
    maps = {}
    for name in {p["object"] for p in parts}:
        obj = bpy.data.objects[name]
        original = mesh_positions(obj)
        tree = kdtree.KDTree(len(original))
        for index, point in enumerate(original):
            tree.insert(point, index)
        tree.balance()
        for part in (p for p in parts if p["object"] == name):
            with np.load(source / part["file"]) as mesh:
                matches = [tree.find(point) for point in mesh["vertices"]]
            if max(dist for _, _, dist in matches) > 0.00001:
                raise ValueError(f"Bind mesh does not match {part['file']}")
            maps[part["file"]] = [index for _, index, _ in matches]
        obj.modifiers["Armature"].use_deform_preserve_volume = True
        if all(not p["body_surface"] for p in parts if p["object"] == name):
            segments = {
                g.index
                for g in obj.vertex_groups
                if g.name.startswith(("upperleg02.", "lowerleg"))
            }
            folds = obj.vertex_groups.new(name="Knee and shin folds")
            for vertex in obj.data.vertices:
                weight = sum(g.weight for g in vertex.groups if g.group in segments)
                if weight:
                    folds.add([vertex.index], min(weight, 1), "REPLACE")
            relax = obj.modifiers.new("Relax seated cloth folds", "SMOOTH")
            relax.vertex_group = folds.name
            relax.factor = 0.65
            relax.iterations = 4

    if pose == "crawl":
        # Raise the pelvis around the upper chest; the neck and reaching arm
        # keep their calibrated bind frames and the camera stays at the head.
        root = rig.pose.bones["root"]
        spine = rig.pose.bones["spine01"]
        chest = (rig.matrix_world @ spine.matrix).copy()
        pivot = chest.translation
        rotation = Matrix.Rotation(math.radians(-27), 4, "X")
        turn = Matrix.Translation(pivot) @ rotation @ Matrix.Translation(-pivot)
        root.matrix = (
            rig.matrix_world.inverted() @ turn @ rig.matrix_world @ root.matrix
        )
        bpy.context.view_layer.update()
        spine.matrix = rig.matrix_world.inverted() @ chest
        bpy.context.view_layer.update()
    if pose == "floor":
        bend_leg(rig, "R", (0.247, 0.230, 0.0364), (0.30, 0.14, 0.120), -16, 3)
        bend_leg(rig, "L", (-0.117, 0.168, 0.0406), (-0.28, 0.150, 0.090), -48, -20)
    elif pose == "play_floor":
        # Fold the shins inward beside the seat so the feet clear the workspace.
        bend_leg(rig, "R", (0.104, 0.068, 0.055), (0.23, 0.107, 0.021), 0, 0, 24)
        bend_leg(rig, "L", (-0.105, 0.067, 0.055), (-0.23, 0.104, 0.022), 0, 0, 23)
    else:
        for side, sign in (("R", 1), ("L", -1)):
            ankle, pole = {
                "chair": ((sign * 0.079, 0.136, -0.176), (sign * 0.10, 0.26, 0.035)),
                "stand": ((sign * 0.095, 0.067, -0.254), (sign * 0.11, 0.25, -0.09)),
                "crawl": ((sign * 0.10, -0.128, -0.0630), (sign * 0.105, 0.11, -0.10)),
            }[pose]
            yaw, roll = -sign * 5, 0
            ankle_flex = -54 if pose == "crawl" else None
            if phase is not None:
                offset, swing = stride_sample(phase + (math.pi if side == "L" else 0))
                if pose == "crawl":
                    bend_leg(rig, side, ankle, pole, yaw, roll, ankle_flex)
                    ankle, pole = crawl_stride(rig, side, offset, swing)
                else:
                    x, y, z = ankle
                    ankle = (x, y + 0.043 * offset, z + 0.030 * swing)
            bend_leg(rig, side, ankle, pole, yaw, roll, ankle_flex)
    if pose != "floor":
        rest_left_arm(rig, pose, phase)
    result = {}
    names = [b["name"] for b in child["bones"]]
    posed_bones = np.array(
        [n.startswith(("upperleg", "lowerleg", "foot.", "toe")) for n in names]
    )
    if pose != "floor":
        parents = {b["name"]: b["parent"] for b in child["bones"]}
        for i, name in enumerate(names):
            if pose == "crawl" and (
                name in ("root", "spine05", "spine04", "spine03", "spine02")
                or name.startswith("pelvis.")
            ):
                posed_bones[i] = True
            while name:
                if name == "upperarm01.L":
                    posed_bones[i] = True
                    break
                name = parents[name]
    for part in parts:
        with np.load(source / part["file"]) as mesh:
            points = mesh["vertices"].copy()
            pose_weight = (posed_bones[mesh["indices"]] * mesh["weights"]).sum(axis=1)
        posed = mesh_positions(bpy.data.objects[part["object"]])[maps[part["file"]]]
        # Preserve the bind positions outside the bones authored for this pose.
        mix = np.minimum(pose_weight * 4, 1)[:, None]
        points += mix * (posed - points)
        # Settle the seat fabric onto the mat while keeping the waist attached.
        # The support patch ends before the nearest ankle.
        if pose in ("floor", "play_floor") and not part["body_surface"]:
            radius = np.hypot(points[:, 0], points[:, 1] - 0.01)
            support = fade((radius - 0.045) / 0.050) * fade(
                (points[:, 2] - 0.035) / 0.060
            )
            active = support > 0
            if active.any():
                # Place the lowest seat vertex 0.25 mm above the mat.
                drop = np.min((points[active, 2] - 0.00025) / support[active])
                points[:, 2] -= drop * support
        result[part["file"]] = points
    return result

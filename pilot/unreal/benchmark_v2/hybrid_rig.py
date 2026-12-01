"""Decode the frozen CVR1/CVA1 avatar and reproduce seated dual-quaternion skinning."""

from functools import lru_cache

import numpy as np
from scipy.spatial.transform import Rotation, Slerp


class Reader:
    def __init__(self, path, magic):
        self.data = path.read_bytes()
        if not self.data.startswith(magic):
            raise ValueError(f"Invalid geometry header in {path}")
        self.offset = len(magic)

    def array(self, dtype, *shape):
        result = np.frombuffer(
            self.data, dtype, count=int(np.prod(shape)), offset=self.offset
        ).reshape(shape)
        self.offset += result.nbytes
        return result

    def ints(self, n):
        return self.array("<i4", n)

    def floats(self, *shape):
        return self.array("<f4", *shape)

    def done(self):
        if self.offset != len(self.data):
            raise ValueError("Unexpected bytes following geometry payload")


def rotator(pitch, yaw, roll):
    return Rotation.from_euler("ZYX", [yaw, -pitch, -roll], degrees=True)


def euler_xyz(angles):
    roll, pitch, yaw = angles
    return rotator(pitch, yaw, roll)


def unit(v):
    return v / max(np.linalg.norm(v), 1e-15)


def in_plane(v, axis):
    perpendicular = v - (v @ axis) * axis
    if np.linalg.norm(perpendicular) < 1e-8:
        perpendicular = np.cross(axis, np.eye(3)[np.argmin(abs(axis))])
    return unit(perpendicular)


def between(a, b):
    a, b = unit(a), unit(b)
    w = 1 + a @ b
    if w < 1e-8:
        return Rotation.from_quat([*in_plane(np.eye(3)[np.argmin(abs(a))], a), 0])
    return Rotation.from_quat([*np.cross(a, b), w])


def elbow_position(origin, delta, l1, l2, pole, margin):
    axis = unit(delta)
    span = np.clip(np.linalg.norm(delta), abs(l1 - l2) + margin, l1 + l2 - margin)
    along = (l1**2 - l2**2 + span**2) / (2 * span)
    elbow = (
        origin + axis * along + in_plane(pole, axis) * np.sqrt(max(0, l1**2 - along**2))
    )
    return elbow, origin + axis * span


def quat_mul(a, b):
    av, aw = a[..., :3], a[..., 3:]
    bv, bw = b[..., :3], b[..., 3:]
    return np.concatenate(
        (
            aw * bv + bw * av + np.cross(av, bv),
            aw * bw - (av * bv).sum(axis=-1, keepdims=True),
        ),
        axis=-1,
    )


def dual_skin(vertices, normals, joints, weights, transforms):
    real = np.stack([rot.as_quat() for rot, _ in transforms])
    translations = np.stack([offset for _, offset in transforms])
    dual = 0.5 * quat_mul(np.column_stack((translations, np.zeros(len(real)))), real)
    influenced = real[joints]
    reference = real[joints[np.arange(len(joints)), weights.argmax(1)]]
    signed = weights * np.where(
        np.einsum("nki,ni->nk", influenced, reference) < 0, -1, 1
    )
    q = np.einsum("nk,nki->ni", signed, influenced)
    norm = np.linalg.norm(q, axis=1, keepdims=True)
    q /= norm
    d = np.einsum("nk,nki->ni", signed, dual[joints]) / norm
    conjugate = q * [-1, -1, -1, 1]
    rotation = Rotation.from_quat(q)
    return rotation.apply(vertices) + 2 * quat_mul(d, conjugate)[:, :3], rotation.apply(
        normals
    )


@lru_cache
def read_rig(content, pose):
    rig = Reader(content / f"{pose}.bin", b"CVR1")
    anchors = rig.floats(9, 3).astype(float)
    weights = Reader(content / "arm_skin.bin", b"CVA1")
    knuckles = weights.floats(5, 3, 3).astype(float)
    sections = []
    (count,) = rig.ints(1)
    for _ in range(count):
        n, m = rig.ints(2)
        vertices = rig.floats(n, 13)
        faces = rig.ints(m).reshape(-1, 3)
        if weights.ints(1)[0] != n:
            raise ValueError("Rig and skin weights have different vertex counts")
        joints = weights.array("u1", n, 4)
        influence = weights.floats(n, 4)
        sections.append((vertices, faces, joints, influence))
    support = weights.floats(3, 3) if weights.offset < len(weights.data) else None
    rig.done()
    weights.done()
    return anchors, knuckles, sections, support


@lru_cache
def read_head(path):
    head = Reader(path, b"CVH1")
    (count,) = head.ints(1)
    meshes = []
    for _ in range(count):
        n, m, _ = head.ints(3)
        head.floats(3)
        vertices = head.floats(n, 8)
        faces = head.ints(m).reshape(-1, 3)
        meshes.append((vertices[:, :3], vertices[:, 3:6], faces))
    head.done()
    return meshes


def digit_transforms(bind, wrist, palm, wrist_bind, pads):
    closed = np.clip((6 - np.linalg.norm(pads[0] - pads[1])) / 4.95, 0, 1)
    for digit, points in enumerate(bind):
        at = wrist + palm.apply(points[0] - wrist_bind)
        links = np.diff(points, axis=0)
        lengths = np.linalg.norm(links, axis=1)
        if digit < 2:
            chord = pads[digit] - at
            axis = (
                unit(chord) if np.linalg.norm(chord) > 1e-8 else palm.apply([1, 0, 0])
            )
            pole = [0.3, -1, 0.2] if digit == 0 else [1, 0, 0.55]
            hump = in_plane(palm.apply(pole), axis)

            def endpoint(flex):
                angles = np.array([0, flex, 1.67 * flex])
                return lengths @ np.cos(angles), lengths @ np.sin(angles)

            low, high = 0.0, 1.78
            for _ in range(14):
                mid = (low + high) * 0.5
                if np.hypot(*endpoint(mid)) > np.linalg.norm(chord):
                    low = mid
                else:
                    high = mid
            flex = (low + high) * 0.5
            x, y = endpoint(flex)
            angles = np.arctan2(y, x) - np.array([0, flex, 1.67 * flex])
            directions = np.cos(angles[:, None]) * axis + np.sin(angles[:, None]) * hump
            rotations = [
                between(palm.apply(link), direction) * palm
                for link, direction in zip(links, directions)
            ]
        else:
            hinge = unit(np.cross([0, 0, 1], links[0]))
            angles = (
                np.array([8, 20, 26])
                + closed * np.array([34, 83, 116])
                + (digit - 2) * 2
            )
            rotations = [
                palm * Rotation.from_rotvec(np.deg2rad(angle) * hinge)
                for angle in angles
            ]
        for origin, link, rotation in zip(points, links, rotations):
            yield rotation, at - rotation.apply(origin)
            at += rotation.apply(link)


def skin_meshes(rig, state, trunk, spine, seated):
    anchors, knuckles, sections, support = rig
    shoulder, elbow, wrist = anchors[:3]
    tips = anchors[3:8]
    hand = np.asarray(state["hand_state"][3:6])
    wrist_rotation = euler_xyz(state["hand_state"][6:9])
    index = np.asarray(state["hand_state"][:3])
    aperture = state["hand_state"][9]
    # The frozen audit records the index pad only. Infer the thumb from the
    # commanded aperture and the measured index when a grip sustains a wider gap.
    gap_axis = wrist_rotation.apply([0, 1, 0])
    gap = max(aperture, 2 * ((index - hand) @ gap_axis)) if state["grip"] else aperture
    thumb = hand - gap_axis * gap / 2
    pads = [thumb, index]
    contact = (thumb + index) / 2
    tuck = np.clip((25 - contact[0]) / 7, 0, 1) * np.clip((contact[2] - 10) / 9, 0, 1)
    palm = wrist_rotation * rotator(36 * tuck, -14 * tuck, -18)
    moved = spine + trunk.apply(shoulder - spine)
    delta = contact - palm.apply(tips[:2].mean(axis=0) - wrist) - moved
    e, w = elbow_position(
        moved,
        delta,
        np.linalg.norm(elbow - shoulder),
        np.linalg.norm(wrist - elbow),
        [-0.55, 0.5, -1],
        0.001,
    )
    upper = between(elbow - shoulder, e - moved)
    lower = between(wrist - elbow, w - e)
    identity = Rotation.identity()
    transforms = [(identity, np.zeros(3)) for _ in range(27)]
    transforms[1:4] = [
        (upper, moved - upper.apply(shoulder)),
        (lower, e - lower.apply(elbow)),
        (palm, w - palm.apply(wrist)),
    ]
    bind = np.concatenate((knuckles, tips[:, None]), axis=1)
    transforms[4:19] = list(digit_transforms(bind, w, palm, wrist, pads))
    if seated:
        slerp = Slerp([0, 1], Rotation.concatenate([identity, trunk]))
        for i, rot in enumerate(slerp(1 - 0.2 * np.arange(5))):
            transforms[19 + i] = rot, spine - rot.apply(spine)
        if support is not None:
            a, b, c = support
            s = spine + trunk.apply(a - spine)
            left_elbow, _ = elbow_position(
                s, c - s, np.linalg.norm(a - b), np.linalg.norm(b - c), b - a, 0.01
            )
            for i, src, dst, bind_dir, posed_dir in (
                (24, a, s, b - a, left_elbow - s),
                (25, b, left_elbow, c - b, c - left_elbow),
            ):
                rot = between(bind_dir, posed_dir)
                transforms[i] = rot, dst - rot.apply(src)
    base = np.asarray(state["base"])
    facing = rotator(0, state["base_yaw"], 0)
    for section, (vertices, faces, joints, influence) in enumerate(sections):
        v, n = dual_skin(
            vertices[:, :3], vertices[:, 3:6], joints, influence, transforms
        )
        if not seated:
            stationary = vertices[:, 6] >= 0.99999
            v[stationary], n[stationary] = (
                vertices[stationary, :3],
                vertices[stationary, 3:6],
            )
        arm = ((joints >= 1) & (joints <= 18)) | ((joints >= 24) & (joints <= 26))
        arm_faces = (section == 0) & (
            ((arm * influence).sum(axis=1)[faces].mean(axis=1)) > 0.5
        )
        yield facing.apply(v) + base, facing.apply(n), faces, arm_faces

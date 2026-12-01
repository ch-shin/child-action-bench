import json

import numpy as np
import pytest

from pilot.unreal.benchmark_v2.multistep import (
    HORIZON,
    MultiStep,
    SCENARIOS,
    Sequence,
    contact_distance,
    scene,
)


def audit(step=0, **updates):
    state = {
        "step": step,
        "tick": 3 * step,
        "object": [25, 0, 0],
        "object_rotation": [0, 0, 0],
        "foil_position": [25, 12, 0],
        "foil_rotation": [0, 0, 0],
        "tip": [15, 0, 12],
        "goal": [32.8, 12, 0],
        "grip": 0,
        "progress": 0,
        "wrong_target": 0,
        "success": 0,
        "timeout": 0,
    }
    state.update(updates)
    return state


def push_state(sequence, step, *, in_goal=True, lift=False):
    sequence.update(
        audit(
            step,
            foil_position=[32.8 if in_goal else 25, 12, 0],
            object=[25, 0, 8.1 if lift else 0],
            grip=int(lift),
        )
    )


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_scenes(scenario):
    spec, skills, assets = scene(scenario, 7)
    assert spec["horizon"] == HORIZON
    assert {spec["asset"], spec["foil"]} == set(assets)
    assert spec["start"] != spec["foil_at"]
    assert tuple(scenario.split("/")[1].split("_then_")) == skills
    assert spec == scene(scenario, 7)[0]
    assert spec["start"] != scene(scenario, 8)[0]["start"]


def test_push_then_lift_requires_dwell_and_preserves_the_goal():
    sequence = Sequence(("push", "lift"), ("cuboid_0", "block_0"), audit())
    for step in range(1, 4):
        push_state(sequence, step)
    assert sequence.stage1_step == 3
    push_state(sequence, 4, lift=True)
    push_state(sequence, 5, lift=False)
    assert not sequence.complete
    for step in range(6, 9):
        push_state(sequence, step, lift=True)
    assert sequence.full_step == 8


def test_goal_loss_is_latched():
    sequence = Sequence(("push", "lift"), ("cuboid_0", "block_0"), audit())
    for step in range(1, 4):
        push_state(sequence, step)
    push_state(sequence, 4, in_goal=False, lift=True)
    for step in range(5, 9):
        push_state(sequence, step, lift=True)
    assert sequence.preservation_failed
    assert not sequence.complete


def test_early_lift_disqualifies_a_later_correct_sequence():
    sequence = Sequence(("push", "lift"), ("cuboid_0", "block_0"), audit())
    push_state(sequence, 1, in_goal=False, lift=True)
    for step in range(2, 5):
        push_state(sequence, step)
    for step in range(5, 8):
        push_state(sequence, step, lift=True)
    assert sequence.stage == 1
    assert sequence.order_violation
    assert not sequence.complete


def placed_sequence():
    sequence = Sequence(("lift", "push"), ("block_0", "cuboid_0"), audit())
    for step in range(1, 4):
        sequence.update(audit(step, object=[25, 0, 8.1], grip=1))
    for step in range(4, 7):
        sequence.update(audit(step))
    assert sequence.stage1_step == 6
    return sequence


def test_lift_then_push_requires_directed_displacement_and_steady_hold():
    sequence = placed_sequence()
    sequence.update(audit(7, foil_position=[25, 19, 0]))
    sequence.update(audit(8, foil_position=[25, 19, 0]))
    assert not sequence.complete
    sequence.update(audit(9, foil_position=[31.1, 12, 0]))
    sequence.update(audit(10, foil_position=[31.1, 12, 0]))
    assert not sequence.complete
    sequence.update(audit(11, foil_position=[31.1, 12, 0]))
    assert sequence.full_step == 11


def test_lift_then_push_latches_drift():
    sequence = placed_sequence()
    sequence.update(audit(7, object=[29, 0, 0], foil_position=[31.1, 12, 0]))
    for step in (8, 9):
        sequence.update(audit(step, foil_position=[31.1, 12, 0]))
    assert sequence.preservation_failed
    assert not sequence.complete


def test_lift_then_push_latches_early_push():
    sequence = Sequence(("lift", "push"), ("block_0", "cuboid_0"), audit())
    sequence.update(audit(1, foil_position=[31.1, 12, 0]))
    assert sequence.order_violation


def test_lift_then_reach_requires_placement_before_contact():
    sequence = Sequence(("lift", "reach"), ("block_0", "cuboid_0"), audit())
    for step in range(1, 4):
        sequence.update(audit(step, object=[25, 0, 8.1], grip=1))
    assert sequence.lift_confirmed
    assert sequence.stage == 0
    for step in range(4, 7):
        sequence.update(audit(step))
    assert sequence.stage1_step == 6
    for step in range(7, 10):
        sequence.update(audit(step, tip=[25, 12, 5.5]))
    assert sequence.full_step == 9


def test_reach_distance_uses_unreal_pitch_convention():
    position = np.zeros(3)
    assert contact_distance(
        "cuboid_0", position, [0, 90, 0], [0, 0, 1.65]
    ) == pytest.approx(0)
    assert contact_distance(
        "cuboid_0", position, [0, 90, 0], [1, 0, 0]
    ) == pytest.approx(1)


def test_wrapper_uses_one_reset_and_carries_audit_across_stages():
    world = MultiStep.__new__(MultiStep)
    world.render = False
    commands = []
    states = iter(
        [
            audit(),
            *(audit(step, object=[25, 0, 8.1], grip=1) for step in range(1, 4)),
            audit(4),
            audit(5),
            audit(6),
            audit(7, timeout=1),
        ]
    )

    def exchange(command):
        commands.append(command)
        world.audit = next(states)
        world.ended = bool(world.audit["success"] or world.audit["timeout"])
        return {"proprio": np.zeros(12)}

    world._exchange = exchange
    obs = world.reset("floor/lift_then_push", 7)
    assert obs["stage"] == 0
    assert "First" in obs["instruction"]
    for _ in range(5):
        world.step(np.zeros(7))
    obs, _, terminated, truncated = world.step(np.zeros(7))
    assert obs["stage"] == 1
    assert "Push" in obs["stage_instruction"]
    assert not terminated and not truncated
    _, reward, terminated, truncated = world.step(np.zeros(7))
    assert reward == 0 and not terminated and truncated
    assert json.loads(commands[0])["horizon"] == HORIZON
    assert len(commands) == 8
    assert all(command.startswith("step ") for command in commands[1:])
    with pytest.raises(RuntimeError, match="reset before stepping"):
        world.step(np.zeros(7))

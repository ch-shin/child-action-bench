"""Development task for probing whether a frozen encoder can support goal-directed pushing."""

from dataclasses import replace

import torch
from mani_skill.envs.tasks.tabletop.push_cube import PushCubeEnv
from mani_skill.utils.registration import register_env
from mani_skill.utils.sapien_utils import look_at
from mani_skill.utils.structs.pose import Pose


@register_env("ChildViewPush-v0", max_episode_steps=100)
class ChildViewPush(PushCubeEnv):
    """Push one block into a visible target on one of four sides of its start."""

    goal_radius = 0.045

    @property
    def _default_sensor_configs(self):
        (standard,) = super()._default_sensor_configs
        low = replace(
            standard,
            uid="low_camera",
            pose=look_at([0.42, 0, 0.24], [0, 0, 0.035]),
        )
        return [standard, low]

    def _initialize_episode(self, env_idx, options):
        super()._initialize_episode(env_idx, options)
        directions = torch.tensor(
            [[1, 0], [-1, 0], [0, 1], [0, -1]], device=self.device
        )
        side = torch.randint(4, (len(env_idx),), device=self.device)
        target_pose = self.goal_region.pose
        goal = target_pose.p[env_idx].clone()
        goal[:, :2] = self.obj.pose.p[env_idx, :2] + 0.13 * directions[side]
        self.goal_region.set_pose(Pose.create_from_pq(goal, target_pose.q[env_idx]))

    def evaluate(self):
        info = super().evaluate()
        info["success"] = info["success"] & self.obj.is_static()
        return info


class PushExpert:
    """State-informed waypoints for a single Panda with the pd_ee_delta_pos controller."""

    def __init__(self, task):
        obj = task.obj.pose.p[0]
        goal = task.goal_region.pose.p[0]
        direction = torch.nn.functional.normalize(goal[:2] - obj[:2], dim=0)
        behind = obj[:2] - 0.065 * direction
        end = goal[:2] - 0.036 * direction
        xy = torch.stack([behind, behind, end, end])
        height = obj.new_tensor([0.14, 0.024, 0.024, 0.14])
        self.waypoints = torch.cat([xy, height[:, None]], dim=1)
        self.index = 0

    def action(self, task):
        tcp = task.agent.tcp.pose.p[0]
        error = self.waypoints[self.index] - tcp
        # Small position increments keep the closed fingers in contact during the push.
        if error.norm() < 0.009 and self.index < len(self.waypoints) - 1:
            self.index += 1
            error = self.waypoints[self.index] - tcp
        xyz_command = (error * 10).clamp(-0.14, 0.14)
        return torch.cat([xyz_command, xyz_command.new_tensor([-1.0])])

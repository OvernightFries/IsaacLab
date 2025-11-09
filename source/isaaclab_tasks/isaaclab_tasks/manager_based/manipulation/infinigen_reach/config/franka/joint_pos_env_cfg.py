# Copyright (c) 2022-2025, The Isaac Lab Project Developers.
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

import math
import random

from isaaclab.utils import configclass
import isaaclab.sim as sim_utils

import isaaclab_tasks.manager_based.manipulation.reach.mdp as mdp
from isaaclab_tasks.manager_based.manipulation.infinigen_reach.infinigen_reach_env_cfg import InfinigenReachEnvCfg
from isaaclab_tasks.manager_based.manipulation.infinigen_reach.env_manager import (
    get_env_config,
    get_training_env,
    get_test_env,
)

##
# Pre-defined configs
##
from isaaclab_assets import FRANKA_PANDA_CFG  # isort: skip


##
# Environment configuration
##


@configclass
class FrankaInfinigenReachEnvCfg(InfinigenReachEnvCfg):
    """Base Franka config with environment-specific settings."""

    def __post_init__(self):
        # post init of parent
        super().__post_init__()

        # Select training environment (env_1)
        # Isaac Lab handles parallel cloning via num_envs parameter
        env_name = get_training_env()
        env_config = get_env_config(env_name)

        # Set USD path for this environment
        self.scene.infinigen_env.spawn.usd_path = env_config["usd_path"]

        # switch robot to franka
        self.scene.robot = FRANKA_PANDA_CFG.replace(prim_path="{ENV_REGEX_NS}/Robot")

        # Position and orient robot in the object-rich room
        self.scene.robot.init_state.pos = env_config["robot_pos"]
        # Convert Euler angles (roll, pitch, yaw) to quaternion if rotation is specified
        if "robot_rot" in env_config:
            roll, pitch, yaw = env_config["robot_rot"]
            # Convert Euler (RPY) to quaternion (w, x, y, z)
            cy = math.cos(yaw * 0.5)
            sy = math.sin(yaw * 0.5)
            cp = math.cos(pitch * 0.5)
            sp = math.sin(pitch * 0.5)
            cr = math.cos(roll * 0.5)
            sr = math.sin(roll * 0.5)
            w = cr * cp * cy + sr * sp * sy
            x = sr * cp * cy - cr * sp * sy
            y = cr * sp * cy + sr * cp * sy
            z = cr * cp * sy - sr * sp * cy
            self.scene.robot.init_state.rot = (w, x, y, z)

        # Set reach target ranges around robot
        self.commands.ee_pose.ranges.pos_x = env_config["reach_ranges"]["pos_x"]
        self.commands.ee_pose.ranges.pos_y = env_config["reach_ranges"]["pos_y"]
        self.commands.ee_pose.ranges.pos_z = env_config["reach_ranges"]["pos_z"]

        # override rewards
        self.rewards.end_effector_position_tracking.params["asset_cfg"].body_names = ["panda_hand"]
        self.rewards.end_effector_position_tracking_fine_grained.params["asset_cfg"].body_names = ["panda_hand"]
        self.rewards.end_effector_orientation_tracking.params["asset_cfg"].body_names = ["panda_hand"]

        # override actions
        self.actions.arm_action = mdp.JointPositionActionCfg(
            asset_name="robot", joint_names=["panda_joint.*"], scale=0.5, use_default_offset=True
        )
        # override command generator body
        # end-effector is along z-direction
        self.commands.ee_pose.body_name = "panda_hand"
        self.commands.ee_pose.ranges.pitch = (math.pi, math.pi)

        print(f"[INFO] Using environment: {env_name} ({env_config['room']} with {env_config['num_objects']} objects)")
        print(f"[INFO] Robot position: {env_config['robot_pos']}")
        print(f"[INFO] Reach ranges: X={env_config['reach_ranges']['pos_x']}, "
              f"Y={env_config['reach_ranges']['pos_y']}, Z={env_config['reach_ranges']['pos_z']}")


@configclass
class FrankaInfinigenReachEnvCfg_PLAY(InfinigenReachEnvCfg):
    """Play/Test configuration - uses same env_1 for evaluation."""

    def __post_init__(self):
        # post init of parent
        super().__post_init__()

        # Use test environment (env_1)
        env_name = get_test_env()
        env_config = get_env_config(env_name)

        # Set USD path for test environment
        self.scene.infinigen_env.spawn.usd_path = env_config["usd_path"]

        # switch robot to franka
        self.scene.robot = FRANKA_PANDA_CFG.replace(prim_path="{ENV_REGEX_NS}/Robot")

        # Position and orient robot in the object-rich room
        self.scene.robot.init_state.pos = env_config["robot_pos"]
        # Convert Euler angles (roll, pitch, yaw) to quaternion if rotation is specified
        if "robot_rot" in env_config:
            roll, pitch, yaw = env_config["robot_rot"]
            # Convert Euler (RPY) to quaternion (w, x, y, z)
            cy = math.cos(yaw * 0.5)
            sy = math.sin(yaw * 0.5)
            cp = math.cos(pitch * 0.5)
            sp = math.sin(pitch * 0.5)
            cr = math.cos(roll * 0.5)
            sr = math.sin(roll * 0.5)
            w = cr * cp * cy + sr * sp * sy
            x = sr * cp * cy - cr * sp * sy
            y = cr * sp * cy + sr * cp * sy
            z = cr * cp * sy - sr * sp * cy
            self.scene.robot.init_state.rot = (w, x, y, z)

        # Set reach target ranges around robot
        self.commands.ee_pose.ranges.pos_x = env_config["reach_ranges"]["pos_x"]
        self.commands.ee_pose.ranges.pos_y = env_config["reach_ranges"]["pos_y"]
        self.commands.ee_pose.ranges.pos_z = env_config["reach_ranges"]["pos_z"]

        # override rewards
        self.rewards.end_effector_position_tracking.params["asset_cfg"].body_names = ["panda_hand"]
        self.rewards.end_effector_position_tracking_fine_grained.params["asset_cfg"].body_names = ["panda_hand"]
        self.rewards.end_effector_orientation_tracking.params["asset_cfg"].body_names = ["panda_hand"]

        # override actions
        self.actions.arm_action = mdp.JointPositionActionCfg(
            asset_name="robot", joint_names=["panda_joint.*"], scale=0.5, use_default_offset=True
        )
        # override command generator body
        self.commands.ee_pose.body_name = "panda_hand"
        self.commands.ee_pose.ranges.pitch = (math.pi, math.pi)

        # make a smaller scene for play
        self.scene.num_envs = 4
        self.scene.env_spacing = 5.0
        # disable randomization for play
        self.observations.policy.enable_corruption = False

        print(f"[INFO] PLAY MODE - Using TEST environment: {env_name} ({env_config['room']} with {env_config['num_objects']} objects)")
        print(f"[INFO] Robot position: {env_config['robot_pos']}")
        print(f"[INFO] Reach ranges: X={env_config['reach_ranges']['pos_x']}, "
              f"Y={env_config['reach_ranges']['pos_y']}, Z={env_config['reach_ranges']['pos_z']}")

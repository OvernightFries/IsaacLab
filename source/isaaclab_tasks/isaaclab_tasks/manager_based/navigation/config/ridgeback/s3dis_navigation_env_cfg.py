# Copyright (c) 2022-2025, The Isaac Lab Project Developers.
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""
S3DIS Rooms Navigation environment for Ridgeback robot.

Simplified navigation task adapted from ANYmal navigation.
For now uses flat terrain - S3DIS room loading to be added later.
"""

import math
from pathlib import Path

import isaaclab.sim as sim_utils
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import ArticulationCfg, AssetBaseCfg, RigidObjectCfg
from isaaclab.envs import ManagerBasedRLEnvCfg
from isaaclab.managers import EventTermCfg as EventTerm
from isaaclab.managers import ObservationGroupCfg as ObsGroup
from isaaclab.managers import ObservationTermCfg as ObsTerm
from isaaclab.managers import RewardTermCfg as RewTerm
from isaaclab.managers import SceneEntityCfg
from isaaclab.managers import TerminationTermCfg as DoneTerm
from isaaclab.scene import InteractiveSceneCfg
from isaaclab.sensors import ContactSensorCfg
from isaaclab.terrains import TerrainImporterCfg
from isaaclab.utils import configclass
from isaaclab.utils.assets import ISAAC_NUCLEUS_DIR

import isaaclab_tasks.manager_based.navigation.mdp as nav_mdp


##
# Scene configuration
##


@configclass
class S3DISNavigationSceneCfg(InteractiveSceneCfg):
    """Configuration for S3DIS navigation scene with Ridgeback."""

    # USD Room Environment (physics-enabled S3DIS room with RigidBodyAPI, centered at origin)
    usd_room = AssetBaseCfg(
        prim_path="{ENV_REGEX_NS}/Room",
        spawn=sim_utils.UsdFileCfg(
            usd_path="/home/ubuntu/robotics/pointcloud_pipeline/rl_envs/Area_3_office_1_physics_FIXED.usdc",
            activate_contact_sensors=True,
        ),
    )

    # Ridgeback robot
    robot: ArticulationCfg = ArticulationCfg(
        prim_path="{ENV_REGEX_NS}/Robot",
        spawn=sim_utils.UsdFileCfg(
            usd_path=f"{ISAAC_NUCLEUS_DIR}/Robots/Clearpath/RidgebackFranka/ridgeback_franka.usd",
            activate_contact_sensors=True,
            rigid_props=sim_utils.RigidBodyPropertiesCfg(
                disable_gravity=True,
                max_depenetration_velocity=5.0,
            ),
            articulation_props=sim_utils.ArticulationRootPropertiesCfg(
                enabled_self_collisions=False,
                solver_position_iteration_count=4,
                solver_velocity_iteration_count=0,
            ),
        ),
        init_state=ArticulationCfg.InitialStateCfg(
            pos=(0.0, 0.0, 0.15),  # USD is centered at origin by Isaac Lab
            joint_pos={
                # Base (dummy joints for holonomic control)
                "dummy_base_prismatic_x_joint": 0.0,
                "dummy_base_prismatic_y_joint": 0.0,
                "dummy_base_revolute_z_joint": 0.0,
                # Franka arm (neutral pose)
                "panda_joint1": 0.0,
                "panda_joint2": -0.569,
                "panda_joint3": 0.0,
                "panda_joint4": -2.810,
                "panda_joint5": 0.0,
                "panda_joint6": 2.0,
                "panda_joint7": 0.741,
                "panda_finger_joint.*": 0.035,
            },
        ),
        actuators={
            "base": ImplicitActuatorCfg(
                joint_names_expr=["dummy_base_.*"],
                effort_limit_sim=1000.0,
                stiffness=0.0,
                damping=1e5,
            ),
            "panda_shoulder": ImplicitActuatorCfg(
                joint_names_expr=["panda_joint[1-4]"],
                effort_limit_sim=87.0,
                stiffness=800.0,
                damping=40.0,
            ),
            "panda_forearm": ImplicitActuatorCfg(
                joint_names_expr=["panda_joint[5-7]"],
                effort_limit_sim=12.0,
                stiffness=800.0,
                damping=40.0,
            ),
            "panda_hand": ImplicitActuatorCfg(
                joint_names_expr=["panda_finger_joint.*"],
                effort_limit_sim=200.0,
                stiffness=1e5,
                damping=1e3,
            ),
        },
    )

    # Contact sensor for collision detection
    contact_forces = ContactSensorCfg(
        prim_path="{ENV_REGEX_NS}/Robot/base_link",
        history_length=2,
        update_period=0.0,
        track_air_time=False,
    )

    # Lighting
    light = AssetBaseCfg(
        prim_path="/World/light",
        spawn=sim_utils.DistantLightCfg(
            intensity=3000.0,
            color=(0.75, 0.75, 0.75)
        ),
    )


##
# MDP settings
##


@configclass
class CommandsCfg:
    """Command terms for navigation."""

    # 2D pose command (position + heading)
    pose_command = nav_mdp.UniformPose2dCommandCfg(
        asset_name="robot",
        simple_heading=False,
        resampling_time_range=(10.0, 10.0),
        debug_vis=True,
        ranges=nav_mdp.UniformPose2dCommandCfg.Ranges(
            pos_x=(-1.2, 1.2),  # Room width ~3m (centered at origin)
            pos_y=(-2.2, 2.2),  # Room length ~5.6m (centered at origin)
            heading=(-math.pi, math.pi)
        ),
    )


@configclass
class ActionsCfg:
    """Action terms for navigation."""

    # Direct velocity control for base (simplified - no pre-trained policy)
    # Using joint position action for dummy base joints
    base_velocity = nav_mdp.JointPositionActionCfg(
        asset_name="robot",
        joint_names=["dummy_base_.*"],
        scale=0.5,
        use_default_offset=True,
    )


@configclass
class ObservationsCfg:
    """Observation terms for navigation."""

    @configclass
    class PolicyCfg(ObsGroup):
        """Observations for policy."""

        # Base velocity
        base_lin_vel = ObsTerm(func=nav_mdp.base_lin_vel)
        base_ang_vel = ObsTerm(func=nav_mdp.base_ang_vel)

        # Projected gravity
        projected_gravity = ObsTerm(func=nav_mdp.projected_gravity)

        # Goal command [x, y, heading]
        pose_command = ObsTerm(
            func=nav_mdp.generated_commands,
            params={"command_name": "pose_command"}
        )

        def __post_init__(self):
            self.enable_corruption = True
            self.concatenate_terms = True

    policy: PolicyCfg = PolicyCfg()


@configclass
class RewardsCfg:
    """Reward terms for navigation."""

    # Termination penalty
    termination_penalty = RewTerm(func=nav_mdp.is_terminated, weight=-200.0)

    # Position tracking
    position_tracking = RewTerm(
        func=nav_mdp.position_command_error_tanh,
        weight=1.0,
        params={"std": 2.0, "command_name": "pose_command"},
    )

    # Heading tracking
    heading_tracking = RewTerm(
        func=nav_mdp.heading_command_error_abs,
        weight=-0.5,
        params={"command_name": "pose_command"},
    )


@configclass
class TerminationsCfg:
    """Termination terms for navigation."""

    time_out = DoneTerm(func=nav_mdp.time_out, time_out=True)

    # Base contact (collision)
    base_contact = DoneTerm(
        func=nav_mdp.illegal_contact,
        params={
            "sensor_cfg": SceneEntityCfg("contact_forces", body_names="base_link"),
            "threshold": 1.0
        },
    )


@configclass
class EventCfg:
    """Event terms for navigation."""

    # Reset robot to random pose within office boundaries
    reset_base = EventTerm(
        func=nav_mdp.reset_root_state_uniform,
        mode="reset",
        params={
            "pose_range": {
                "x": (-1.0, 1.0),  # Reset within room bounds (centered at origin)
                "y": (-2.0, 2.0),  # Reset within room bounds
                "yaw": (-math.pi, math.pi)
            },
            "velocity_range": {
                "x": (0.0, 0.0),
                "y": (0.0, 0.0),
                "z": (0.0, 0.0),
                "roll": (0.0, 0.0),
                "pitch": (0.0, 0.0),
                "yaw": (0.0, 0.0),
            },
        },
    )


##
# Environment configuration
##


@configclass
class S3DISNavigationEnvCfg(ManagerBasedRLEnvCfg):
    """S3DIS navigation environment configuration."""

    # Scene settings
    scene: S3DISNavigationSceneCfg = S3DISNavigationSceneCfg(
        num_envs=1,  # Single environment for testing
        env_spacing=5.0
    )

    # MDP settings
    commands: CommandsCfg = CommandsCfg()
    actions: ActionsCfg = ActionsCfg()
    observations: ObservationsCfg = ObservationsCfg()
    rewards: RewardsCfg = RewardsCfg()
    terminations: TerminationsCfg = TerminationsCfg()
    events: EventCfg = EventCfg()

    def __post_init__(self):
        """Post initialization."""
        self.sim.dt = 0.02  # 50 Hz
        self.decimation = 2  # Control at 25 Hz
        self.episode_length_s = 10.0

        # Update sensor periods
        self.scene.contact_forces.update_period = self.sim.dt


@configclass
class S3DISNavigationEnvCfg_PLAY(S3DISNavigationEnvCfg):
    """Configuration for playing trained policy."""

    def __post_init__(self):
        super().__post_init__()

        # Fewer envs for visualization
        self.scene.num_envs = 1

        # Disable observation noise
        self.observations.policy.enable_corruption = False

        # Enable debug visualization
        self.commands.pose_command.debug_vis = True

#!/usr/bin/env python3
# Copyright (c) 2022-2025, The Isaac Lab Project Developers.
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""
Demo script to test Infinigen environment with Franka robot in Isaac Lab.

Usage:
    ./isaaclab.sh -p infinigen_demo.py --env_id 0 --num_envs 4
    ./isaaclab.sh -p infinigen_demo.py --env_id 1 --num_envs 1 --headless

    # With WebRTC streaming (view remotely)
    ./isaaclab.sh -p infinigen_demo.py --env_id 0 --num_envs 4 --livestream 2
"""

import argparse
import torch

from isaaclab.app import AppLauncher

# Add argparse arguments
parser = argparse.ArgumentParser(description="Demo for Infinigen environment with Franka robot")
parser.add_argument("--num_envs", type=int, default=4, help="Number of environments to spawn")
parser.add_argument("--env_id", type=int, default=0, help="Infinigen environment ID (0-4)")

# Append AppLauncher cli args (this will add --headless and other Isaac Lab args)
AppLauncher.add_app_launcher_args(parser)
args_cli = parser.parse_args()

# Launch omniverse app
app_launcher = AppLauncher(args_cli)
simulation_app = app_launcher.app

# Import after app launch
import gymnasium as gym

# Import Infinigen reach environment
import isaaclab_tasks.manager_based.manipulation.infinigen_reach.config.franka  # noqa: F401


def main():
    """Main function to run the demo."""

    # Available Infinigen environments
    env_paths = [
        "/home/ubuntu/robotics/infinigen/training_environments/env_0/usd/export_scene.blend/export_scene_physics.usdc",
        "/home/ubuntu/robotics/infinigen/training_environments/env_1/usd/export_scene.blend/export_scene_physics.usdc",
        "/home/ubuntu/robotics/infinigen/training_environments/env_2/usd/export_scene.blend/export_scene_physics.usdc",
        "/home/ubuntu/robotics/infinigen/training_environments/env_3/usd/export_scene.blend/export_scene_physics.usdc",
        "/home/ubuntu/robotics/infinigen/training_environments/env_4/usd/export_scene.blend/export_scene_physics.usdc",
    ]

    # Validate env_id
    if args_cli.env_id < 0 or args_cli.env_id >= len(env_paths):
        raise ValueError(f"env_id must be between 0 and {len(env_paths)-1}")

    print(f"\n{'='*80}")
    print(f"Loading Infinigen Environment {args_cli.env_id}")
    print(f"Path: {env_paths[args_cli.env_id]}")
    print(f"Number of parallel environments: {args_cli.num_envs}")
    print(f"{'='*80}\n")

    # Import and modify the environment configuration
    from isaaclab_tasks.manager_based.manipulation.infinigen_reach.config.franka.joint_pos_env_cfg import (
        FrankaInfinigenReachEnvCfg_PLAY,
    )

    # Create a custom config with the selected environment
    env_cfg = FrankaInfinigenReachEnvCfg_PLAY()
    env_cfg.scene.infinigen_env.spawn.usd_path = env_paths[args_cli.env_id]
    env_cfg.scene.num_envs = args_cli.num_envs

    # Create environment directly from config
    from isaaclab.envs import ManagerBasedRLEnv
    env = ManagerBasedRLEnv(cfg=env_cfg)

    print("\n[INFO] Environment created successfully!")
    print(f"[INFO] Observation space: {env.observation_space}")
    print(f"[INFO] Action space: {env.action_space}")
    print(f"[INFO] Number of environments: {env.num_envs}")

    # Reset environment
    print("\n[INFO] Resetting environment...")
    obs, _ = env.reset()
    print(f"[INFO] Observation shape: {obs['policy'].shape}")

    # Simulation loop
    print("\n[INFO] Starting simulation loop...")
    print("[INFO] Press Ctrl+C to exit\n")

    count = 0
    try:
        while simulation_app.is_running():
            # Sample random actions
            actions = torch.randn(env.num_envs, env.action_space.shape[1], device=env.device)

            # Step environment
            obs, rewards, dones, truncated, info = env.step(actions)

            # Reset environments that are done
            if torch.any(dones):
                print(f"[Step {count}] Some environments finished. Resetting...")

            count += 1

            # Print progress every 100 steps
            if count % 100 == 0:
                print(f"[Step {count}] Mean reward: {rewards.mean().item():.3f}")

    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user")

    # Close environment
    print("\n[INFO] Closing environment...")
    env.close()
    print("[INFO] Demo completed successfully!")


if __name__ == "__main__":
    main()
    simulation_app.close()

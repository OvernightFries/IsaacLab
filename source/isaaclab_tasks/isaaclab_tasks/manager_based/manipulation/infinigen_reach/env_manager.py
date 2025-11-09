"""Environment configuration manager for Infinigen environments."""

from typing import Dict, Tuple

# Configuration for each environment
# For parallel training, Isaac Lab clones env_1 automatically based on num_envs parameter
ENV_CONFIGS = {
    "env_1": {
        "usd_path": "/home/ubuntu/robotics/infinigen/training_environments/env_1/export_scene_physics.usdc",
        "room": "bedroom",
        "num_objects": 82,
        "robot_pos": (3.70, 12.20, 0.26),  # Standing back from bookshelf
        "robot_rot": (0.0, 0.0, 3.14159),  # Rotated 180 degrees (pi radians) to face opposite direction
        # Reach ranges are in ROBOT BASE FRAME (relative to robot position)
        # Robot is at (3.70, 12.20, 0.26) facing -Y direction (180deg rotation)
        # Bookshelf is at X[2.73, 4.72], Y[11.17, 11.57], Z[0.10, 1.35] in world frame
        # After 180deg rotation: +X robot = -Y world, +Y robot = -X world
        "reach_ranges": {
            "pos_x": (-0.8, 0.8),  # Left-right reach in robot frame
            "pos_y": (0.3, 0.8),  # Forward reach from robot
            "pos_z": (0.0, 0.8),  # Vertical reach from robot base (0.26m high)
        },
    },
}

# Training environment (Isaac Lab handles parallel cloning via num_envs)
TRAINING_ENV = "env_1"

# Test environment (same as training)
TEST_ENV = "env_1"


def get_training_env() -> str:
    """Get the training environment name."""
    return TRAINING_ENV


def get_test_env() -> str:
    """Get the test environment name."""
    return TEST_ENV


def get_env_config(env_name: str) -> Dict:
    """Get configuration for a specific environment."""
    if env_name not in ENV_CONFIGS:
        raise ValueError(f"Environment {env_name} not found. Available: {list(ENV_CONFIGS.keys())}")
    return ENV_CONFIGS[env_name]

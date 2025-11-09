# Copyright (c) 2022-2025, The Isaac Lab Project Developers.
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""
PPO agent configuration for S3DIS rooms navigation with Ridgeback.

Tuned for:
- 4 parallel environments
- Goal-conditioned navigation on flat terrain (S3DIS rooms to be added)
- Direct base velocity control
"""

from isaaclab.utils import configclass

from isaaclab_rl.rsl_rl import RslRlOnPolicyRunnerCfg, RslRlPpoActorCriticCfg, RslRlPpoAlgorithmCfg


@configclass
class S3DISNavigationPPORunnerCfg(RslRlOnPolicyRunnerCfg):
    """Runner configuration for PPO with S3DIS navigation."""

    seed = 42
    device = "cuda:0"
    num_steps_per_env = 256
    max_iterations = 50  # ~10 minutes for quick test
    empirical_normalization = False

    # PPO Algorithm Configuration
    algorithm = RslRlPpoAlgorithmCfg(
        value_loss_coef=1.0,
        use_clipped_value_loss=True,
        clip_param=0.2,
        entropy_coef=0.01,
        num_learning_epochs=5,
        num_mini_batches=4,
        learning_rate=3e-4,
        schedule="adaptive",
        gamma=0.99,
        lam=0.95,
        desired_kl=0.01,
        max_grad_norm=1.0,
    )

    # Policy Network Configuration
    policy = RslRlPpoActorCriticCfg(
        init_noise_std=1.0,
        actor_hidden_dims=[128, 128],
        critic_hidden_dims=[128, 128],
        activation="elu",
    )

    # Logging
    experiment_name = "s3dis_ridgeback_navigation"
    save_interval = 100

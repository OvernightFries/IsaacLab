# Copyright (c) 2022-2025, The Isaac Lab Project Developers.
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""S3DIS rooms navigation environment configurations for Ridgeback robot."""

import gymnasium as gym

from . import agents

##
# Register Gym environments
##

gym.register(
    id="Isaac-Navigation-S3DIS-Ridgeback-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.s3dis_navigation_env_cfg:S3DISNavigationEnvCfg",
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:S3DISNavigationPPORunnerCfg",
    },
)

gym.register(
    id="Isaac-Navigation-S3DIS-Ridgeback-Play-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.s3dis_navigation_env_cfg:S3DISNavigationEnvCfg_PLAY",
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:S3DISNavigationPPORunnerCfg",
    },
)

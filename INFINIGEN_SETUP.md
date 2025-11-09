# Infinigen + Isaac Lab Integration

Successfully integrated Infinigen procedurally generated environments with Isaac Lab for robot training!

## What's Been Set Up

### 1. Isaac Lab Installation
- **Version**: 0.47.7
- **Location**: `/home/ubuntu/robotics/IsaacLab/`
- **Python Environment**: `/home/ubuntu/robotics/env_isaacsim`
- **Frameworks**: PyTorch 2.7.0, stable-baselines3, skrl, rsl-rl, rl-games, ray

### 2. Infinigen Environments
You have **5 procedurally generated training environments** ready to use:
- **env_0**: 1.1GB, 43 static + 30 dynamic objects (dining room)
- **env_1**: 151MB, 42 static + 24 dynamic objects
- **env_2**: 213MB, 38 static + 29 dynamic objects
- **env_3**: 699MB, 39 static + 35 dynamic objects
- **env_4**: 157MB, 41 static + 16 dynamic objects

### 3. Custom Isaac Lab Task
Created a new manipulation task: **Isaac-Infinigen-Reach-Franka**
- **Location**: `source/isaaclab_tasks/isaaclab_tasks/manager_based/manipulation/infinigen_reach/`
- **Robot**: Franka Panda manipulator
- **Task**: End-effector position tracking (reach task)
- **Features**:
  - Loads any of your 5 Infinigen environments
  - GPU-accelerated parallel simulation
  - Supports all Isaac Lab RL frameworks

## How to Use

### Demo Script (Random Policy)

Test the environment with random actions:

```bash
cd /home/ubuntu/robotics/IsaacLab

# Run with environment 0, 4 parallel envs, GUI mode
./isaaclab.sh -p infinigen_demo.py --num_envs 4 --env_id 0

# Run headless (no GUI) with environment 1
./isaaclab.sh -p infinigen_demo.py --num_envs 16 --env_id 1 --headless

# Try different environments (0-4)
./isaaclab.sh -p infinigen_demo.py --env_id 2 --num_envs 8 --headless
```

**What it does:**
- Loads the selected Infinigen environment with physics
- Spawns a Franka robot in the scene
- Runs random actions to demonstrate the environment
- Shows observation/action spaces and reward structure

### Training with RL (RSL-RL PPO)

Train a robot policy with PPO:

```bash
cd /home/ubuntu/robotics/IsaacLab

# Create a training script
./isaaclab.sh -p scripts/rsl_rl/train.py \
    --task Isaac-Infinigen-Reach-Franka-v0 \
    --num_envs 512 \
    --headless
```

### Training with Other Frameworks

**Stable-Baselines3:**
```bash
./isaaclab.sh -p scripts/sb3/train.py \
    --task Isaac-Infinigen-Reach-Franka-v0 \
    --num_envs 256
```

**skrl:**
```bash
./isaaclab.sh -p scripts/skrl/train.py \
    --task Isaac-Infinigen-Reach-Franka-v0 \
    --num_envs 512
```

**RL-Games:**
```bash
./isaaclab.sh -p scripts/rl_games/train.py \
    --task Isaac-Infinigen-Reach-Franka-v0
```

## Environment Details

### Observation Space
- **Joint positions** (9 dims): Robot joint positions
- **Joint velocities** (9 dims): Robot joint velocities
- **Pose command** (7 dims): Target end-effector pose (pos + quat)
- **Previous actions** (7 dims): Last action taken
- **Total**: 32 dimensions

### Action Space
- **Joint position control** (7 dims): Target positions for 7 Franka joints
- Scaled by 0.5 for smoother control

### Reward Components
1. **End-effector position tracking** (-0.2 weight): Distance to target position
2. **Position tracking fine-grained** (+0.1 weight): Tanh-shaped position reward
3. **Orientation tracking** (-0.1 weight): Orientation error
4. **Action smoothness** (-0.0001 weight): L2 penalty on action changes
5. **Joint velocity** (-0.0001 weight): L2 penalty on joint velocities

## Customization

### Switching Environments

Edit the demo script or create your own:

```python
from isaaclab_tasks.manager_based.manipulation.infinigen_reach.config.franka.joint_pos_env_cfg import (
    FrankaInfinigenReachEnvCfg_PLAY,
)

env_cfg = FrankaInfinigenReachEnvCfg_PLAY()

# Change environment path
env_cfg.scene.infinigen_env.spawn.usd_path = \
    "/home/ubuntu/robotics/infinigen/training_environments/env_2/usd/export_scene.blend/export_scene_physics.usdc"

# Adjust parallelization
env_cfg.scene.num_envs = 128

from isaaclab.envs import ManagerBasedRLEnv
env = ManagerBasedRLEnv(cfg=env_cfg)
```

### Modifying the Task

Task configuration files:
- **Base config**: `source/isaaclab_tasks/isaaclab_tasks/manager_based/manipulation/infinigen_reach/infinigen_reach_env_cfg.py`
- **Franka config**: `source/isaaclab_tasks/isaaclab_tasks/manager_based/manipulation/infinigen_reach/config/franka/joint_pos_env_cfg.py`

You can modify:
- Reward weights
- Command ranges (target positions)
- Robot initial position
- Episode length
- Physics parameters

### Adding More Robots

To use a different robot (e.g., UR10):

1. Create `source/isaaclab_tasks/isaaclab_tasks/manager_based/manipulation/infinigen_reach/config/ur_10/`
2. Copy the Franka config structure
3. Replace `FRANKA_PANDA_CFG` with `UR10_CFG` from `isaaclab_assets`
4. Adjust reward body names to match UR10 end-effector

## Performance Tips

- **GPU Memory**: Each environment uses GPU memory. Reduce `num_envs` if you run out
- **Larger scenes** (env_0, env_3): Use fewer parallel environments (8-32)
- **Smaller scenes** (env_1, env_2, env_4): Can handle more parallel environments (64-256)
- **Headless mode**: Always use `--headless` for training to save memory/compute

## Next Steps

1. **Generate more Infinigen environments** for diversity
2. **Train a policy** using one of the RL frameworks
3. **Domain randomization**: Modify the task config to randomize physics properties
4. **Custom tasks**: Create pick-and-place or navigation tasks using the same infrastructure
5. **Multi-environment training**: Train on all 5 environments for better generalization

## Troubleshooting

**Triangle mesh collision warnings**: Normal and expected. PhysX automatically converts dynamic object meshes to convex hulls for better performance.

**ROS2 Bridge error**: Not needed for RL training. Ignore unless you're integrating with ROS2.

**Out of memory**: Reduce `num_envs` or use smaller Infinigen environments.

**Import errors**: Make sure you're using `./isaaclab.sh` to run scripts, not `python` directly.

## File Structure

```
/home/ubuntu/robotics/IsaacLab/
├── infinigen_demo.py                        # Demo script
├── INFINIGEN_SETUP.md                       # This file
└── source/isaaclab_tasks/isaaclab_tasks/manager_based/manipulation/
    └── infinigen_reach/                     # Custom task
        ├── __init__.py
        ├── infinigen_reach_env_cfg.py       # Base environment config
        └── config/
            └── franka/
                ├── __init__.py              # Gym registration
                └── joint_pos_env_cfg.py     # Franka-specific config
```

## Resources

- **Isaac Lab Docs**: https://isaac-sim.github.io/IsaacLab/
- **Isaac Sim Docs**: https://docs.omniverse.nvidia.com/isaacsim/
- **Infinigen**: https://github.com/princeton-vl/infinigen

---

**Status**: ✅ Ready for robot training!

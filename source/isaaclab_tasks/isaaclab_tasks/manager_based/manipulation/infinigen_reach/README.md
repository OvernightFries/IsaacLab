# Infinigen Reach Task

This directory contains the implementation of a robotic reach task using procedurally generated indoor environments from Infinigen.

## What This Directory Does

This is an **IsaacLab task package** that defines a reinforcement learning environment where a Franka Panda robot learns to reach target poses in realistic indoor scenes. It's part of the IsaacLab task library and follows the standard structure for manager-based RL environments.

## Directory Structure

```
infinigen_reach/
├── __init__.py                    # Package marker
├── infinigen_reach_env_cfg.py     # Base environment configuration
├── env_manager.py                 # Environment selection and per-env configs
└── config/                        # Robot-specific configurations
    └── franka/                    # Franka Panda robot configs
        ├── __init__.py            # Gym environment registration
        ├── joint_pos_env_cfg.py   # Joint position control config
        └── agents/                # RL algorithm configurations
            └── rsl_rl_ppo_cfg.py  # PPO hyperparameters
```

## File Descriptions

### Core Files

#### `infinigen_reach_env_cfg.py`
**Purpose**: Defines the base environment configuration for the reach task.

**What it contains**:
- **Scene Configuration** (`InfinigenSceneCfg`)
  - USD file loading for Infinigen environments
  - Robot placeholder (filled by robot-specific configs)
  - Lighting setup

- **MDP Components**:
  - `CommandsCfg`: Reach target pose generation (position + orientation)
  - `ActionsCfg`: Robot action space definition
  - `ObservationsCfg`: What the policy observes (joint states, targets, etc.)
  - `RewardsCfg`: Reward function for reaching targets
  - `TerminationsCfg`: Episode ending conditions
  - `EventCfg`: Reset behaviors
  - `CurriculumCfg`: Progressive difficulty scheduling

- **Environment Settings** (`InfinigenReachEnvCfg`)
  - 16 parallel environments for training
  - 12 second episodes
  - 30 Hz control frequency

**Key design**: This file is **robot-agnostic** - it defines the task structure but doesn't specify which robot to use.

---

#### `env_manager.py`
**Purpose**: Manages multiple Infinigen environment configurations and selection logic.

**What it contains**:
- `ENV_CONFIGS`: Dictionary mapping environment names to configurations
  - USD file paths
  - Robot spawn positions (per environment)
  - Reach target ranges (per environment)
  - Room types and object counts

- **Functions**:
  - `get_random_training_env()`: Returns random env from training set (env_1-3)
  - `get_test_env()`: Returns test environment (env_4)
  - `get_env_config(env_name)`: Gets config for specific environment

**Why it exists**: Different Infinigen environments have different layouts, so robots need to spawn in different positions to be near objects. This file centralizes all per-environment configuration.

**Training vs Testing**:
- Training: Randomly selects from `["env_1", "env_2", "env_3"]`
- Testing: Always uses `"env_4"` (held-out environment)

---

### Configuration Directory (`config/`)

#### `config/franka/__init__.py`
**Purpose**: Registers Gym environments with IsaacLab.

**What it does**:
```python
gym.register(
    id="Isaac-Infinigen-Reach-Franka-v0",        # Training task ID
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    kwargs={
        "env_cfg_entry_point": "...FrankaInfinigenReachEnvCfg",
        "rsl_rl_cfg_entry_point": "...InfinigenReachPPORunnerCfg",
    },
)

gym.register(
    id="Isaac-Infinigen-Reach-Franka-Play-v0",   # Testing task ID
    ...
)
```

**Result**: You can now create the environment with `gym.make("Isaac-Infinigen-Reach-Franka-v0")`

---

#### `config/franka/joint_pos_env_cfg.py`
**Purpose**: Franka Panda robot-specific configuration with joint position control.

**What it contains**:

**`FrankaInfinigenReachEnvCfg`** (Training):
- Inherits from base `InfinigenReachEnvCfg`
- Selects random training environment (env_1-3)
- Loads environment-specific robot position and reach ranges
- Configures Franka robot with joint position control
- Sets end-effector body name (`panda_hand`)
- Configures pitch angle for downward reaching

**`FrankaInfinigenReachEnvCfg_PLAY`** (Testing):
- Similar to training config but uses env_4
- 4 parallel environments instead of 16
- Disables observation noise

**Why separate from base config**: The base config defines the task structure, but this adds Franka-specific details like:
- Which joints to control
- End-effector body name
- Action scaling
- Reward body references

---

#### `config/franka/agents/rsl_rl_ppo_cfg.py`
**Purpose**: Hyperparameter configuration for IsaacLab's existing PPO algorithm.

**IMPORTANT**: This file does NOT implement PPO - it just configures it. The actual PPO implementation comes from IsaacLab's `rsl_rl` library.

```python
from isaaclab_rl.rsl_rl import (
    RslRlOnPolicyRunnerCfg,      # ← IsaacLab's existing runner
    RslRlPpoActorCriticCfg,      # ← IsaacLab's existing network
    RslRlPpoAlgorithmCfg          # ← IsaacLab's existing PPO
)
```

**What it contains** (just hyperparameters for the existing PPO):

**Neural Network Architecture**:
- Actor (policy): [256, 256, 128] with ELU activation
- Critic (value): [256, 256, 128] with ELU activation

**Training Hyperparameters**:
- Learning rate: 0.001 (adaptive schedule)
- Discount factor (γ): 0.99
- GAE lambda (λ): 0.95
- PPO clip: 0.2
- Entropy coefficient: 0.01
- 24 steps per environment per iteration
- 5 training epochs per batch
- 4 mini-batches

**Comparison to IsaacLab's default Franka reach config**:
- Default uses [64, 64] networks → We use [256, 256, 128] (larger for complex Infinigen scenes)
- Default uses 8 learning epochs → We use 5 (faster updates)
- Default uses 0.001 entropy → We use 0.01 (more exploration)

**Why this file exists**: To tune hyperparameters for the specific Infinigen reach task without modifying IsaacLab's core PPO code. Different tasks benefit from different hyperparameters.

---

## How It All Fits Together

### 1. Package Import
```python
import isaaclab_tasks.manager_based.manipulation.infinigen_reach
```
This triggers `__init__.py` which imports the `config/franka/__init__.py`, registering the Gym environments.

### 2. Environment Creation
```python
import gym
env = gym.make("Isaac-Infinigen-Reach-Franka-v0")
```

This:
1. Uses `FrankaInfinigenReachEnvCfg` from `joint_pos_env_cfg.py`
2. Which calls `get_random_training_env()` from `env_manager.py`
3. Which loads env_1, env_2, or env_3 configuration
4. Which inherits from `InfinigenReachEnvCfg` in `infinigen_reach_env_cfg.py`
5. Which defines the base task structure

### 3. Training
```bash
python scripts/rsl_rl/train.py --task Isaac-Infinigen-Reach-Franka-v0
```

This:
1. Creates the environment (steps above)
2. Loads `InfinigenReachPPORunnerCfg` from `rsl_rl_ppo_cfg.py`
3. Creates PPO agent with configured hyperparameters
4. Runs training loop with 16 parallel environments

### 4. Testing
```bash
python scripts/rsl_rl/play.py --task Isaac-Infinigen-Reach-Franka-Play-v0
```

This:
1. Uses `FrankaInfinigenReachEnvCfg_PLAY` (test config)
2. Loads env_4 (held-out test environment)
3. Runs trained policy for evaluation

---

## Why This Structure?

### Separation of Concerns

1. **Task Definition** (`infinigen_reach_env_cfg.py`)
   - What is the task? (Reach target poses)
   - What are the rewards?
   - What does the agent observe?
   - Robot-agnostic

2. **Environment Management** (`env_manager.py`)
   - Which environments exist?
   - Where should robots spawn?
   - What are valid reach ranges?
   - Environment-specific settings

3. **Robot Configuration** (`config/franka/joint_pos_env_cfg.py`)
   - Which robot? (Franka Panda)
   - What control scheme? (Joint position)
   - How to map task to robot specifics?

4. **Algorithm Configuration** (`config/franka/agents/rsl_rl_ppo_cfg.py`)
   - Which RL algorithm? (PPO)
   - What hyperparameters?
   - How many training steps?

### Extensibility

**To add a new robot** (e.g., UR5):
```
config/ur5/
├── __init__.py
├── joint_pos_env_cfg.py    # UR5-specific config
└── agents/
    └── rsl_rl_ppo_cfg.py
```

**To add a new algorithm** (e.g., SAC):
```
config/franka/agents/
├── rsl_rl_ppo_cfg.py       # Existing PPO
└── sac_cfg.py              # New SAC config
```

**To add a new control mode** (e.g., IK):
```
config/franka/
├── joint_pos_env_cfg.py    # Existing
└── ik_env_cfg.py           # New IK control
```

---

## Key Concepts

### Manager-Based RL Environment

IsaacLab uses a "manager-based" architecture where different aspects of the environment are managed by specialized managers:

- **Action Manager**: Processes agent actions → robot commands
- **Observation Manager**: Collects sensor data → agent observations
- **Reward Manager**: Computes rewards from state
- **Termination Manager**: Checks episode end conditions
- **Command Manager**: Generates task goals (reach targets)
- **Event Manager**: Handles resets and randomization

This directory configures all these managers for the reach task.

### Config Inheritance Hierarchy

```
InfinigenReachEnvCfg (base task)
    ↓ inherits
FrankaInfinigenReachEnvCfg (+ Franka robot)
    ↓ inherits
FrankaInfinigenReachEnvCfg_PLAY (+ test settings)
```

Each level adds more specificity without rewriting everything.

---

## Configuration Flow

### Training Configuration Path
```
scripts/rsl_rl/train.py
    ↓ imports
infinigen_reach/__init__.py
    ↓ imports
config/franka/__init__.py
    ↓ registers gym env with
joint_pos_env_cfg.py::FrankaInfinigenReachEnvCfg
    ↓ inherits from
infinigen_reach_env_cfg.py::InfinigenReachEnvCfg
    ↓ uses
env_manager.py::get_random_training_env()
    ↓ returns
env_1, env_2, or env_3 configuration
```

### Test Configuration Path
```
scripts/rsl_rl/play.py
    ↓ uses
joint_pos_env_cfg.py::FrankaInfinigenReachEnvCfg_PLAY
    ↓ uses
env_manager.py::get_test_env()
    ↓ returns
env_4 configuration
```

---

## Common Modifications

### Change Robot Spawn Position

Edit `env_manager.py`:
```python
"env_1": {
    "robot_pos": (7.75, 3.57, 0.16),  # Change these values
    ...
}
```

### Change Reach Target Ranges

Edit `env_manager.py`:
```python
"env_1": {
    "reach_ranges": {
        "pos_x": (7.15, 8.35),  # Change X range
        "pos_y": (2.97, 4.17),  # Change Y range
        "pos_z": (0.35, 0.95),  # Change Z range
    },
}
```

### Change Training Environments

Edit `env_manager.py`:
```python
TRAINING_ENVS = ["env_1", "env_2", "env_3"]  # Add/remove envs
TEST_ENV = "env_4"
```

### Change Reward Weights

Edit `infinigen_reach_env_cfg.py`:
```python
end_effector_position_tracking = RewTerm(
    func=mdp.position_command_error,
    weight=-0.2,  # Change this
    ...
)
```

### Change PPO Hyperparameters

Edit `config/franka/agents/rsl_rl_ppo_cfg.py`:
```python
learning_rate=1.0e-3,  # Change learning rate
num_steps_per_env = 24,  # Change rollout length
```

---

## What This Task Does

**Goal**: Train a robot to reach randomly generated target poses in realistic indoor environments.

**Observations** (28D):
- Joint positions (7D)
- Joint velocities (7D)
- Target position + orientation (7D)
- Previous actions (7D)

**Actions** (7D):
- Joint position targets for 7 joints

**Rewards**:
- Position tracking error (negative)
- Fine-grained position reward (positive when close)
- Orientation tracking error (negative)
- Action smoothness penalties

**Episode**:
- 12 seconds (360 control steps)
- New target every 4 seconds
- Robot tries to reach as many targets as possible

---

## Testing Your Understanding

**Q: If I want to train with all 4 environments instead of 3, which file do I edit?**
A: `env_manager.py` - change `TRAINING_ENVS = ["env_1", "env_2", "env_3", "env_4"]`

**Q: If I want to add a UR5 robot, which files do I create?**
A:
- `config/ur5/__init__.py`
- `config/ur5/joint_pos_env_cfg.py`
- `config/ur5/agents/rsl_rl_ppo_cfg.py`

**Q: If I want to change the reward for reaching the target, which file?**
A: `infinigen_reach_env_cfg.py` - edit `RewardsCfg` class

**Q: If I want to use SAC instead of PPO, what do I do?**
A: Create `config/franka/agents/sac_cfg.py` and register a new gym environment in `config/franka/__init__.py` that points to it

**Q: Where does the robot spawn position get set?**
A: `env_manager.py` defines it per-environment, `joint_pos_env_cfg.py` loads it and applies it

---

## Further Reading

- **IsaacLab Documentation**: https://isaac-sim.github.io/IsaacLab/
- **Manager-Based Environments**: See IsaacLab docs on the manager-based architecture
- **RSL-RL**: https://github.com/leggedrobotics/rsl_rl
- **PPO Paper**: https://arxiv.org/abs/1707.06347

---

**Last Updated**: 2025-11-06

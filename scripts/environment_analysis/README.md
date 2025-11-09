# Environment Analysis Scripts

Utility scripts for analyzing Infinigen USD environments and determining optimal robot placement.

**Note**: These scripts are NOT required for training. They are development tools for analyzing and configuring new environments.

---

## Scripts

### `analyze_all_environments.py` ⭐ **Most Useful**

**Purpose**: Analyze multiple Infinigen environments and recommend robot spawn positions.

**What it does**:
1. Scans env_1 through env_4 USD files
2. Identifies rooms (bedroom, bathroom, kitchen, etc.)
3. Counts manipulable objects per room
4. Calculates optimal robot spawn positions
5. Generates reach target ranges

**Usage**:
```bash
cd /lambda/nfs/robotics/IsaacLab
python scripts/environment_analysis/analyze_all_environments.py
```

**Output**:
```
ENV_1:
  Room: bathroom
  Objects: 30
  Robot: (7.75, 3.57, 0.16)
  Reach X: (7.15, 8.35)
  Reach Y: (2.97, 4.17)
  Reach Z: (0.35, 0.95)
...
```

**When to use**:
- Adding new Infinigen environments (env_5, env_6, etc.)
- Verifying robot placement is correct
- Troubleshooting "robot spawns in empty space" issues

**Next step after running**:
- Copy the output configs into `source/isaaclab_tasks/.../infinigen_reach/env_manager.py`

---

### `analyze_usd_bounds.py`

**Purpose**: Quick analysis of a single USD scene's bounding box.

**What it does**:
- Shows overall scene dimensions (X, Y, Z ranges)
- Identifies floor-like objects
- Suggests robot spawn position for one environment

**Usage**:
```bash
cd /lambda/nfs/robotics/IsaacLab
# Edit the script to change usd_path first
python scripts/environment_analysis/analyze_usd_bounds.py
```

**When to use**:
- Quick check of a new environment's dimensions
- Simpler alternative to analyze_all_environments.py for single env

---

### `find_objects_in_rooms.py`

**Purpose**: Count objects in each room of a specific environment.

**What it does**:
- Defines room bounds based on floor positions
- Counts non-structural objects (excludes walls, floors, windows)
- Shows object distribution across rooms

**Usage**:
```bash
cd /lambda/nfs/robotics/IsaacLab
# Edit the script to set environment path
python scripts/environment_analysis/find_objects_in_rooms.py
```

**When to use**:
- Understanding object distribution in an environment
- Debugging why a room appears empty
- Planning task-specific room selection

---

### `list_all_objects.py`

**Purpose**: List all objects in a USD scene grouped by category.

**What it does**:
- Traverses USD scene hierarchy
- Groups objects by top-level category
- Shows position and size for each object

**Usage**:
```bash
cd /lambda/nfs/robotics/IsaacLab
# Edit the script to set environment path
python scripts/environment_analysis/list_all_objects.py
```

**When to use**:
- Debugging object placement
- Understanding what objects Infinigen generated
- Identifying specific objects for grasping tasks

---

### `infinigen_demo.py`

**Purpose**: Interactive demo to visualize Infinigen environments with Franka robot.

**What it does**:
- Loads an Infinigen environment in Isaac Sim
- Spawns Franka robot(s) in the scene
- Allows manual control and visualization

**Usage**:
```bash
cd /lambda/nfs/robotics/IsaacLab

# View environment 0 with 4 robots
./isaaclab.sh -p scripts/environment_analysis/infinigen_demo.py --env_id 0 --num_envs 4

# Headless mode (no GUI)
./isaaclab.sh -p scripts/environment_analysis/infinigen_demo.py --env_id 1 --num_envs 1 --headless

# With WebRTC streaming (view remotely)
./isaaclab.sh -p scripts/environment_analysis/infinigen_demo.py --env_id 0 --num_envs 4 --livestream 2
```

**When to use**:
- Visual inspection of environments
- Verifying robot placement looks correct
- Demo/presentation purposes
- Testing new environment before training

---

## Typical Workflow: Adding New Environments

### Step 1: Generate Infinigen Environments
```bash
cd /home/ubuntu/robotics/infinigen
# Generate env_5, env_6, etc.
python infinigen_batch_environments.py --num_envs 2 --start_seed 5
```

### Step 2: Analyze Environments
```bash
cd /lambda/nfs/robotics/IsaacLab
python scripts/environment_analysis/analyze_all_environments.py
```

This will analyze env_1-4 and any new environments.

### Step 3: Update Configuration
Copy the printed configuration into `env_manager.py`:

```python
# In: source/isaaclab_tasks/.../infinigen_reach/env_manager.py

ENV_CONFIGS = {
    "env_1": { ... },
    "env_2": { ... },
    "env_3": { ... },
    "env_4": { ... },
    "env_5": {  # ← Add new config
        "usd_path": "/path/to/env_5/...usdc",
        "room": "bedroom",
        "num_objects": 25,
        "robot_pos": (x, y, z),
        "reach_ranges": {
            "pos_x": (x_min, x_max),
            "pos_y": (y_min, y_max),
            "pos_z": (z_min, z_max),
        },
    },
}

# Update training environments list
TRAINING_ENVS = ["env_1", "env_2", "env_3", "env_5"]  # Added env_5
TEST_ENV = "env_4"
```

### Step 4: Test New Environment
```bash
# Visual test
./isaaclab.sh -p scripts/environment_analysis/infinigen_demo.py --env_id 5 --num_envs 1

# Training test
python scripts/rsl_rl/train.py --task Isaac-Infinigen-Reach-Franka-v0 --num_envs 1 --max_iterations 10
```

---

## Common Issues

### "No objects found in any room"
**Cause**: Room bounds don't match actual environment layout
**Solution**: Manually inspect USD file or adjust room bound definitions in the script

### "Robot spawns outside the room"
**Cause**: Floor detection is wrong or room bounds are incorrect
**Solution**:
1. Run `list_all_objects.py` to see actual object positions
2. Run `analyze_usd_bounds.py` to see scene bounds
3. Manually adjust robot position in `env_manager.py`

### "Script can't find USD file"
**Cause**: Wrong path or environment not generated yet
**Solution**: Check that environment exists at:
```
/home/ubuntu/robotics/infinigen/training_environments/env_X/usd/export_scene.blend/export_scene_physics.usdc
```

---

## Dependencies

All scripts require:
- `usd-core` Python package (for USD file parsing)
- Already installed via: `pip install usd-core`

No Isaac Sim dependencies required for analysis scripts (except `infinigen_demo.py`).

---

## Why These Scripts Exist

**Problem**: Each Infinigen environment has different room layouts, sizes, and object placements. Robots need to spawn in rooms with objects, and reach targets need to be within arm's reach.

**Solution**: These scripts automatically analyze USD files to find optimal robot positions, eliminating manual trial-and-error.

**Before these scripts**: Manual inspection of each environment, guessing robot positions, debugging "robot in empty space" issues.

**After these scripts**: Run analysis, copy config, done. Robot spawns in optimal location automatically.

---

## Script Maintenance

### Modifying analyze_all_environments.py

If Infinigen changes room naming conventions:
```python
# Edit room detection logic:
for room_type in ['bedroom', 'bathroom', 'kitchen', 'living_room', 'dining_room']:
    if room_type in path.lower():
        # Add new room types here
```

If you need different reach ranges:
```python
# Edit reach calculation:
reach_radius = 0.6  # Change this value (in meters)
```

### Extending Scripts

To add new analysis features:
1. Copy an existing script as template
2. Modify USD traversal logic
3. Add to this README with usage instructions

---

## Related Documentation

- **Training Setup**: `/home/ubuntu/robotics/README_INFINIGEN_TRAINING.md`
- **Environment Generation**: `/home/ubuntu/robotics/INFINIGEN_ROBOT_TRAINING_PIPELINE.md`
- **Task Implementation**: `../source/isaaclab_tasks/.../infinigen_reach/README.md`

---

**Last Updated**: 2025-11-06

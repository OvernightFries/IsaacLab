#!/usr/bin/env python3
"""Analyze USD scene bounds without Isaac Sim."""

from pxr import Usd, UsdGeom, Gf

# Path to the USD file
usd_path = "/home/ubuntu/robotics/infinigen/training_environments/env_0/usd/export_scene.blend/export_scene_physics.usdc"

# Load the USD file
stage = Usd.Stage.Open(usd_path)

print("=" * 80)
print(f"Analyzing USD scene: {usd_path}")
print("=" * 80)

# Collect all bounds
all_bounds = []

for prim in stage.Traverse():
    if prim.IsA(UsdGeom.Mesh) or prim.IsA(UsdGeom.Xform):
        # Compute bounding box
        bbox_cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), includedPurposes=[UsdGeom.Tokens.default_])
        bbox = bbox_cache.ComputeWorldBound(prim)

        if bbox.GetRange().IsEmpty():
            continue

        bbox_range = bbox.ComputeAlignedRange()
        min_pt = bbox_range.GetMin()
        max_pt = bbox_range.GetMax()

        # Calculate center and size
        center = [(min_pt[i] + max_pt[i]) / 2 for i in range(3)]
        size = [max_pt[i] - min_pt[i] for i in range(3)]

        all_bounds.append({
            'path': str(prim.GetPath()),
            'min': min_pt,
            'max': max_pt,
            'center': center,
            'size': size
        })

# Find overall scene bounds
if all_bounds:
    scene_min_x = min(b['min'][0] for b in all_bounds)
    scene_max_x = max(b['max'][0] for b in all_bounds)
    scene_min_y = min(b['min'][1] for b in all_bounds)
    scene_max_y = max(b['max'][1] for b in all_bounds)
    scene_min_z = min(b['min'][2] for b in all_bounds)
    scene_max_z = max(b['max'][2] for b in all_bounds)

    scene_center_x = (scene_min_x + scene_max_x) / 2
    scene_center_y = (scene_min_y + scene_max_y) / 2
    scene_center_z = (scene_min_z + scene_max_z) / 2

    print("\nOVERALL SCENE BOUNDS:")
    print(f"  X: [{scene_min_x:.2f}, {scene_max_x:.2f}] (size: {scene_max_x - scene_min_x:.2f})")
    print(f"  Y: [{scene_min_y:.2f}, {scene_max_y:.2f}] (size: {scene_max_y - scene_min_y:.2f})")
    print(f"  Z: [{scene_min_z:.2f}, {scene_max_z:.2f}] (size: {scene_max_z - scene_min_z:.2f})")
    print(f"  Center: ({scene_center_x:.2f}, {scene_center_y:.2f}, {scene_center_z:.2f})")

    # Find floor-like objects (large horizontal surfaces near bottom of scene)
    print("\n" + "=" * 80)
    print("LOOKING FOR FLOOR/GROUND:")
    print("=" * 80)

    floor_candidates = []
    for b in all_bounds:
        # Check if it's near the bottom Z and has large XY extent
        if b['min'][2] < scene_min_z + 1.0:  # Within 1m of lowest point
            if b['size'][0] > 2.0 or b['size'][1] > 2.0:  # At least 2m in X or Y
                floor_candidates.append(b)
                print(f"\n{b['path']}")
                print(f"  Position: ({b['center'][0]:.2f}, {b['center'][1]:.2f}, {b['center'][2]:.2f})")
                print(f"  Size: ({b['size'][0]:.2f}, {b['size'][1]:.2f}, {b['size'][2]:.2f})")

    # Suggest robot placement
    if floor_candidates:
        # Use the first large floor candidate
        floor = floor_candidates[0]
        robot_x = floor['center'][0]
        robot_y = floor['center'][1]
        robot_z = floor['max'][2] + 0.05  # 5cm above floor
    else:
        # Fallback: use scene center
        robot_x = scene_center_x
        robot_y = scene_center_y
        robot_z = scene_min_z + 0.05

    print("\n" + "=" * 80)
    print("RECOMMENDED ROBOT SPAWN POSITION:")
    print("=" * 80)
    print(f"  self.scene.robot.init_state.pos = ({robot_x:.2f}, {robot_y:.2f}, {robot_z:.2f})")

    # Suggest reach target ranges (within arm's reach from robot position)
    reach_range = 0.6  # Franka arm reach is about 855mm
    print("\nRECOMMENDED REACH TARGET RANGES:")
    print(f"  pos_x=({robot_x - reach_range:.2f}, {robot_x + reach_range:.2f})")
    print(f"  pos_y=({robot_y - reach_range:.2f}, {robot_y + reach_range:.2f})")
    print(f"  pos_z=({robot_z + 0.2:.2f}, {robot_z + 0.8:.2f})")

    print("\nCURRENT CONFIGURATION IN joint_pos_env_cfg.py:")
    print(f"  Robot position: (2.0, 2.0, 1.0)")
    print(f"  Reach ranges: pos_x=(0.35, 0.65), pos_y=(-0.2, 0.2), pos_z=(0.15, 0.5)")
    print("=" * 80)

else:
    print("No geometry found in scene!")

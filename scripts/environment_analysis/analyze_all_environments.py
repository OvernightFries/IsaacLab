#!/usr/bin/env python3
"""Analyze all Infinigen environments to find object-rich rooms."""

from pxr import Usd, UsdGeom
import json

base_path = "/home/ubuntu/robotics/infinigen/training_environments"
env_configs = {}

for env_num in [1, 2, 3, 4]:
    usd_path = f"{base_path}/env_{env_num}/usd/export_scene.blend/export_scene_physics.usdc"

    print("=" * 80)
    print(f"ANALYZING ENV_{env_num}")
    print("=" * 80)

    try:
        stage = Usd.Stage.Open(usd_path)
    except Exception as e:
        print(f"ERROR: Could not open {usd_path}: {e}")
        continue

    # First pass: find floor objects to determine room bounds
    floor_objects = []
    for prim in stage.Traverse():
        path = str(prim.GetPath())
        if 'floor' in path.lower() and ('bedroom' in path.lower() or 'bathroom' in path.lower() or
                                         'kitchen' in path.lower() or 'living' in path.lower() or
                                         'dining' in path.lower()):
            if prim.IsA(UsdGeom.Mesh) or prim.IsA(UsdGeom.Xform):
                bbox_cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), includedPurposes=[UsdGeom.Tokens.default_])
                bbox = bbox_cache.ComputeWorldBound(prim)
                if not bbox.GetRange().IsEmpty():
                    bbox_range = bbox.ComputeAlignedRange()
                    min_pt, max_pt = bbox_range.GetMin(), bbox_range.GetMax()

                    # Extract room name
                    room_name = None
                    for room_type in ['bedroom', 'bathroom', 'kitchen', 'living_room', 'dining_room']:
                        if room_type in path.lower():
                            room_name = room_type
                            break

                    if room_name:
                        floor_objects.append({
                            'room': room_name,
                            'min_x': min_pt[0], 'max_x': max_pt[0],
                            'min_y': min_pt[1], 'max_y': max_pt[1],
                            'min_z': min_pt[2], 'max_z': max_pt[2]
                        })

    # Build room bounds
    rooms = {}
    for floor in floor_objects:
        room = floor['room']
        if room not in rooms:
            rooms[room] = {
                'x': (floor['min_x'], floor['max_x']),
                'y': (floor['min_y'], floor['max_y']),
                'z': (floor['min_z'], floor['max_z'])
            }

    print(f"\nRooms found: {list(rooms.keys())}")

    # Second pass: count manipulable objects per room
    objects_by_room = {room: [] for room in rooms.keys()}

    for prim in stage.Traverse():
        path = str(prim.GetPath())
        if 'Factory' not in path or '_/' in path:
            continue

        # Skip structural elements
        if 'Door' in path or 'Window' in path or 'wall' in path.lower() or 'floor' in path.lower():
            continue

        if prim.IsA(UsdGeom.Mesh) or prim.IsA(UsdGeom.Xform):
            bbox_cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), includedPurposes=[UsdGeom.Tokens.default_])
            bbox = bbox_cache.ComputeWorldBound(prim)
            if not bbox.GetRange().IsEmpty():
                bbox_range = bbox.ComputeAlignedRange()
                min_pt, max_pt = bbox_range.GetMin(), bbox_range.GetMax()
                cx = (min_pt[0] + max_pt[0]) / 2
                cy = (min_pt[1] + max_pt[1]) / 2
                cz = (min_pt[2] + max_pt[2]) / 2

                # Check which room this object is in
                for room_name, bounds in rooms.items():
                    if (bounds['x'][0] <= cx <= bounds['x'][1] and
                        bounds['y'][0] <= cy <= bounds['y'][1]):
                        objects_by_room[room_name].append({
                            'name': path.split('/')[-1],
                            'x': cx, 'y': cy, 'z': cz
                        })
                        break

    # Find best room (most objects)
    best_room = max(objects_by_room.items(), key=lambda x: len(x[1]))
    room_name, objects = best_room

    print(f"\nObject counts per room:")
    for room, objs in sorted(objects_by_room.items(), key=lambda x: -len(x[1])):
        print(f"  {room}: {len(objs)} objects")

    if objects:
        print(f"\nBEST ROOM: {room_name} with {len(objects)} objects")

        # Calculate room center
        bounds = rooms[room_name]
        room_center_x = (bounds['x'][0] + bounds['x'][1]) / 2
        room_center_y = (bounds['y'][0] + bounds['y'][1]) / 2
        floor_z = bounds['z'][1]  # Top of floor

        # Calculate object bounds
        obj_xs = [obj['x'] for obj in objects]
        obj_ys = [obj['y'] for obj in objects]
        obj_zs = [obj['z'] for obj in objects]

        robot_pos = (round(room_center_x, 2), round(room_center_y, 2), round(floor_z + 0.01, 2))

        reach_radius = 0.6
        reach_ranges = {
            'pos_x': (round(room_center_x - reach_radius, 2), round(room_center_x + reach_radius, 2)),
            'pos_y': (round(room_center_y - reach_radius, 2), round(room_center_y + reach_radius, 2)),
            'pos_z': (round(floor_z + 0.2, 2), round(floor_z + 0.8, 2))
        }

        env_configs[f"env_{env_num}"] = {
            'usd_path': usd_path,
            'room': room_name,
            'num_objects': len(objects),
            'robot_pos': robot_pos,
            'reach_ranges': reach_ranges,
            'room_bounds': {
                'x': (round(bounds['x'][0], 2), round(bounds['x'][1], 2)),
                'y': (round(bounds['y'][0], 2), round(bounds['y'][1], 2))
            }
        }

        print(f"  Robot position: {robot_pos}")
        print(f"  Reach ranges: X={reach_ranges['pos_x']}, Y={reach_ranges['pos_y']}, Z={reach_ranges['pos_z']}")
    else:
        print(f"\nWARNING: No objects found in any room!")

print("\n" + "=" * 80)
print("SUMMARY - ALL ENVIRONMENTS")
print("=" * 80)

for env_name, config in sorted(env_configs.items()):
    print(f"\n{env_name.upper()}:")
    print(f"  Room: {config['room']}")
    print(f"  Objects: {config['num_objects']}")
    print(f"  Robot: {config['robot_pos']}")
    print(f"  Reach X: {config['reach_ranges']['pos_x']}")
    print(f"  Reach Y: {config['reach_ranges']['pos_y']}")
    print(f"  Reach Z: {config['reach_ranges']['pos_z']}")

# Save config to JSON
output_path = "/lambda/nfs/robotics/IsaacLab/environment_configs.json"
with open(output_path, 'w') as f:
    json.dump(env_configs, f, indent=2)

print(f"\n\nConfiguration saved to: {output_path}")
print("=" * 80)

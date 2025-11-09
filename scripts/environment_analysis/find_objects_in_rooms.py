#!/usr/bin/env python3
"""Find which rooms have objects/furniture in the Infinigen scene."""

from pxr import Usd, UsdGeom

# Path to the USD file
usd_path = "/home/ubuntu/robotics/infinigen/training_environments/env_0/usd/export_scene.blend/export_scene_physics.usdc"

# Load the USD file
stage = Usd.Stage.Open(usd_path)

print("=" * 80)
print("ANALYZING ROOMS AND OBJECTS")
print("=" * 80)

# Define room bounds based on floor analysis
rooms = {
    'living_room': {'x': (2.14, 11.93), 'y': (3.50, 13.86), 'z': (0.0, 3.0)},
    'bedroom': {'x': (4.64, 12.86), 'y': (-2.36, 5.00), 'z': (0.0, 3.0)},
    'bathroom': {'x': (1.14, 4.36), 'y': (0.14, 3.50), 'z': (0.0, 3.0)},
    'kitchen': {'x': (0.14, 4.36), 'y': (8.14, 12.50), 'z': (0.0, 3.0)},
    'dining_room': {'x': (2.14, 7.86), 'y': (11.50, 14.86), 'z': (0.0, 3.0)},
}

# Collect all objects (excluding walls, floors, windows, etc.)
exclude_keywords = ['wall', 'floor', 'exterior', 'window', 'skirtingboard', 'World']
objects_by_room = {room: [] for room in rooms.keys()}

for prim in stage.Traverse():
    if prim.IsA(UsdGeom.Mesh):
        path = str(prim.GetPath())

        # Skip structural elements
        if any(keyword.lower() in path.lower() for keyword in exclude_keywords):
            continue

        # Get bounding box
        bbox_cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), includedPurposes=[UsdGeom.Tokens.default_])
        bbox = bbox_cache.ComputeWorldBound(prim)

        if bbox.GetRange().IsEmpty():
            continue

        bbox_range = bbox.ComputeAlignedRange()
        min_pt = bbox_range.GetMin()
        max_pt = bbox_range.GetMax()
        center = [(min_pt[i] + max_pt[i]) / 2 for i in range(3)]
        size = [max_pt[i] - min_pt[i] for i in range(3)]

        # Check which room this object is in
        for room_name, bounds in rooms.items():
            if (bounds['x'][0] <= center[0] <= bounds['x'][1] and
                bounds['y'][0] <= center[1] <= bounds['y'][1] and
                bounds['z'][0] <= center[2] <= bounds['z'][1]):
                objects_by_room[room_name].append({
                    'path': path,
                    'center': center,
                    'size': size
                })
                break

# Display results
print("\nOBJECTS PER ROOM:")
print("=" * 80)

for room_name, objects in objects_by_room.items():
    print(f"\n{room_name.upper()}: {len(objects)} objects")
    if objects:
        print(f"  Room bounds: X={rooms[room_name]['x']}, Y={rooms[room_name]['y']}")
        # Show first few objects
        for obj in objects[:5]:
            print(f"    - {obj['path'].split('/')[-1]}")
            print(f"      Position: ({obj['center'][0]:.2f}, {obj['center'][1]:.2f}, {obj['center'][2]:.2f})")
            print(f"      Size: ({obj['size'][0]:.2f}, {obj['size'][1]:.2f}, {obj['size'][2]:.2f})")
        if len(objects) > 5:
            print(f"    ... and {len(objects) - 5} more objects")

# Recommend best room for robot
print("\n" + "=" * 80)
print("RECOMMENDATION:")
print("=" * 80)

best_room = max(objects_by_room.items(), key=lambda x: len(x[1]))
room_name, objects = best_room

if objects:
    bounds = rooms[room_name]
    room_center_x = (bounds['x'][0] + bounds['x'][1]) / 2
    room_center_y = (bounds['y'][0] + bounds['y'][1]) / 2

    # Calculate average object height to place targets appropriately
    avg_obj_z = sum(obj['center'][2] for obj in objects) / len(objects)

    print(f"\nPlace robot in: {room_name.upper()}")
    print(f"  {len(objects)} objects available for manipulation")
    print(f"\nROBOT SPAWN POSITION:")
    print(f"  self.scene.robot.init_state.pos = ({room_center_x:.2f}, {room_center_y:.2f}, 0.15)")
    print(f"\nREACH TARGET RANGES (around robot):")

    reach_range = 0.6
    print(f"  pos_x=({room_center_x - reach_range:.2f}, {room_center_x + reach_range:.2f})")
    print(f"  pos_y=({room_center_y - reach_range:.2f}, {room_center_y + reach_range:.2f})")
    print(f"  pos_z=({max(0.2, avg_obj_z - 0.3):.2f}, {avg_obj_z + 0.5:.2f})")
    print("=" * 80)
else:
    print("No objects found in any room!")

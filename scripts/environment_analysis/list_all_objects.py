#!/usr/bin/env python3
"""List all objects in the Infinigen scene."""

from pxr import Usd, UsdGeom

# Path to the USD file
usd_path = "/home/ubuntu/robotics/infinigen/training_environments/env_0/usd/export_scene.blend/export_scene_physics.usdc"

# Load the USD file
stage = Usd.Stage.Open(usd_path)

print("=" * 80)
print("ALL PRIMS IN SCENE")
print("=" * 80)

# List all prims
all_prims = []
for prim in stage.Traverse():
    prim_type = prim.GetTypeName()
    path = str(prim.GetPath())

    # Get bounding box if it's a mesh or xform
    if prim.IsA(UsdGeom.Mesh) or prim.IsA(UsdGeom.Xform):
        bbox_cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), includedPurposes=[UsdGeom.Tokens.default_])
        bbox = bbox_cache.ComputeWorldBound(prim)

        if not bbox.GetRange().IsEmpty():
            bbox_range = bbox.ComputeAlignedRange()
            min_pt = bbox_range.GetMin()
            max_pt = bbox_range.GetMax()
            center = [(min_pt[i] + max_pt[i]) / 2 for i in range(3)]
            size = [max_pt[i] - min_pt[i] for i in range(3)]

            all_prims.append({
                'path': path,
                'type': prim_type,
                'center': center,
                'size': size
            })

print(f"\nFound {len(all_prims)} prims with geometry\n")

# Group by top-level names
from collections import defaultdict
by_category = defaultdict(list)

for prim in all_prims:
    # Get the top-level name after /World/
    parts = prim['path'].split('/')
    if len(parts) > 2:
        category = parts[2]
        by_category[category].append(prim)

print("OBJECTS BY CATEGORY:")
print("=" * 80)

for category in sorted(by_category.keys()):
    items = by_category[category]
    print(f"\n{category}: {len(items)} items")

    # Show a sample
    for item in items[:3]:
        print(f"  {item['path']}")
        print(f"    Center: ({item['center'][0]:.2f}, {item['center'][1]:.2f}, {item['center'][2]:.2f})")
        print(f"    Size: ({item['size'][0]:.2f}, {item['size'][1]:.2f}, {item['size'][2]:.2f})")

    if len(items) > 3:
        print(f"  ... and {len(items) - 3} more")

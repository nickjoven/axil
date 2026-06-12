#!/usr/bin/env python3
"""axil/demo_loop.py — the whole loop on a real surface.

ingest (live UIAutomation adherents) -> generated coordinate maps -> pick a
target by any modality -> drive the real Windows cursor to it. The point of
"assume little about the information": no per-app config; the unknown screen
organizes itself, and any modality reaches any element.

Safe by default: prints the resolved target and its pixel point (dry run).
Pass --drive to actually move the cursor — it is read first and RESTORED
afterward. Never clicks.

  python3 demo_loop.py --address 8           # voice: address -> element (dry)
  python3 demo_loop.py --id NewTabButton     # by adherent id
  python3 demo_loop.py --snap 0.5 0.5        # mouse: nearest element to a point
  python3 demo_loop.py --address 8 --drive   # move the real cursor there, restore
"""
import argparse, json, os
from ingest import load_adherents
from surface import address_tree, resolve, snap
import drive

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.join(HERE, "data/surface_snapshot.json")
SAMPLE = os.path.join(HERE, "data/sample_snapshot.json")
SNAP = LIVE if os.path.exists(LIVE) else SAMPLE       # prefer a live capture
ad = load_adherents(SNAP)
surface = json.load(open(SNAP))["surface"]
pos = {i: (x, y) for i, x, y in ad}
tree = address_tree(ad)

ap = argparse.ArgumentParser()
ap.add_argument("--id")
ap.add_argument("--address", help="comma-separated voice address, e.g. 0,2,1")
ap.add_argument("--snap", nargs=2, type=float, metavar=("NX", "NY"))
ap.add_argument("--drive", action="store_true", help="move the real cursor (restored after)")
a = ap.parse_args()

if a.id:
    target, modality = a.id, "id"
elif a.address:
    target, modality = resolve([int(t) for t in a.address.split(",")], tree), "voice"
elif a.snap:
    target, modality = snap(tuple(a.snap), ad), "mouse"
else:
    target, modality = snap((0.5, 0.5), ad), "default(centre)"

if target is None or target not in pos:
    raise SystemExit(f"no adherent for that request (modality={modality})")

nx, ny = pos[target]
px, py = drive.to_pixel(nx, ny, surface)
print(f"surface {surface}  |  {len(ad)} adherents")
print(f"target via {modality:14} -> {target}   norm ({nx:.4f}, {ny:.4f})   pixel ({px}, {py})")

if a.drive:
    orig = drive.get_cursor()
    drive.move_to(nx, ny, surface)
    landed = drive.get_cursor()
    print(f"  cursor: was {orig} -> moved to {landed}  (delta {landed[0]-px},{landed[1]-py})")
    drive.move_to_pixel(*orig)
    print(f"  restored to {drive.get_cursor()}.  no click performed.")
else:
    print("  dry run — pass --drive to move the cursor there (it is restored after).")

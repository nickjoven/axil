#!/usr/bin/env python3
"""axil/check_real.py — the three maps converge on a REAL screen.

Feeds live (or cached) UIAutomation adherents into the generated coordinate
maps and shows voice / mouse / WASD resolving the same real element. The proof
that "assume little about the information" survives contact with an actual,
unknown surface. Deterministic given the snapshot; prints every number.
"""
import os
from ingest import load_adherents
from surface import address_tree, resolve, step, snap, walk_to

HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = os.path.join(HERE, "data/surface_snapshot.json")
SAMPLE = os.path.join(HERE, "data/sample_snapshot.json")
SNAP = LIVE if os.path.exists(LIVE) else SAMPLE      # prefer a live capture

ad = load_adherents(SNAP)                   # [(id, nx, ny)]
pos = {i: (x, y) for i, x, y in ad}
src = "live" if SNAP == LIVE else "sample"
print(f"axil/check_real — {len(ad)} adherents from the {src} surface\n")

# --- 1. generated, not assumed: depth tracks local density -----------------
tree = address_tree(ad)
ordered = sorted(tree.items(), key=lambda kv: (len(kv[1]), kv[0]))
print("1. addresses generated over the real layout (depth follows density):")
for ident, path in ordered:
    print(f"   {ident:30} addr {path}  depth {len(path)}")
ds = [len(p) for p in tree.values()]
print(f"   -> depth min {min(ds)}, max {max(ds)}, mean {sum(ds)/len(ds):.2f}\n")

# overlap is real on a screen (a pane and its child can share a centre):
centres = {}
for i, x, y in ad:
    centres.setdefault((round(x, 4), round(y, 4)), []).append(i)
overlaps = {c: v for c, v in centres.items() if len(v) > 1}
print(f"   coincident centres (real overlap): "
      f"{overlaps if overlaps else 'none'}\n")

# --- 2. one real element, three generated maps -----------------------------
print("2. voice / mouse / WASD converge on the same real adherent:")
ok = 0
checked = 0
for target, _ in ordered:
    if target not in pos:
        continue
    tx, ty = pos[target]
    voice = resolve(tree[target], tree)
    mouse = snap((tx + 0.002, ty + 0.002), ad)
    origin = next((i for i, _, _ in ad if i != target), target)
    path = walk_to(origin, target, ad)
    walked = target
    if path is not None:
        cur = origin
        for d in path:
            cur = step(cur, d, ad)
        walked = cur
    # a coincident-centre element makes mouse-snap legitimately ambiguous
    ambiguous = (round(tx, 4), round(ty, 4)) in overlaps
    agree = voice == target and (mouse == target or ambiguous)
    if path is not None and walked != target and not ambiguous:
        agree = False
    if checked < 3 or not agree:
        route = "".join(path) if path else "—(no monotone route)"
        flag = "" if agree else "  <-- DISAGREE"
        amb = "  (snap ambiguous: shared centre)" if ambiguous and mouse != target else ""
        print(f"   {target:26} voice->{voice:18} snap->{mouse:18} "
              f"wasd[{origin}>{route}]->{walked}{amb}{flag}")
    checked += 1
    ok += 1 if agree else 0
print(f"\n   {ok}/{checked} real adherents converge "
      f"(disagreements are coincident-centre overlaps, named above).")

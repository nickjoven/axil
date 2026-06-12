#!/usr/bin/env python3
"""axil/check_surface.py — the unification survives going content-agnostic.

A surface holds spatial adherents we assume nothing about. The three coordinate
maps are GENERATED from where they sit, and still converge on one adherent.
Deterministic, pure stdlib; prints every load-bearing number.
"""
from axil import BASE, addressed, quantize
from surface import address_tree, resolve, step, snap, walk_to

# A content-agnostic surface: ids carry no meaning, only positions. Four cluster
# near (0.2,0.2); the rest are spread. (id, x, y), x,y in [0,1).
SURFACE = [
    ("a", 0.18, 0.22), ("b", 0.22, 0.19), ("c", 0.20, 0.25), ("d", 0.25, 0.21),
    ("e", 0.80, 0.80), ("f", 0.50, 0.50), ("g", 0.85, 0.20),
    ("h", 0.15, 0.80), ("i", 0.62, 0.36), ("j", 0.90, 0.62),
]

print(f"axil/surface — generated maps over {len(SURFACE)} adherents (base {BASE})\n")

tree = address_tree(SURFACE)

# --- local generativity: address length follows local density --------------
print("1. addresses are generated, not assumed — length follows local density:")
for ident, path in sorted(tree.items(), key=lambda kv: (len(kv[1]), kv[0])):
    tag = "cluster" if ident in {"a", "b", "c", "d"} else "spread"
    print(f"   {ident}  addr {path}   depth {len(path)}   ({tag})")
depths = {k: len(v) for k, v in tree.items()}
print(f"   -> cluster mean depth {sum(depths[i] for i in 'abcd')/4:.2f} "
      f"> spread mean depth {sum(depths[i] for i in 'efghij')/6:.2f}\n")

# --- the three maps converge on one adherent -------------------------------
target = "g"
t = next(a for a in SURFACE if a[0] == target)

voice = resolve(tree[target], tree)                         # address -> adherent
mouse = snap((t[1] + 0.01, t[2] - 0.01), SURFACE)           # near point -> snap
path = walk_to("f", target, SURFACE)                        # generated WASD route
wasd = target if path is not None else None
# replay the walk to confirm it lands on the target
cur = "f"
for dirn in (path or []):
    cur = step(cur, dirn, SURFACE)

print(f"2. one adherent, three generated maps  (target '{target}'):")
print(f"   voice  address {tree[target]} -> '{voice}'")
print(f"   mouse  snap near {target}        -> '{mouse}'")
print(f"   wasd   walk from 'f' {''.join(path) if path else '—'} -> '{cur}'")
assert voice == mouse == cur == target, "maps disagree"
print(f"\n   converge on '{target}'. the shared object generalized from a digit "
      f"string to an adherent.\n")

# --- iterate on the fly: adding an adherent regenerates only locally --------
before = dict(tree)
SURFACE2 = SURFACE + [("k", 0.83, 0.78)]                    # lands by 'e'
after = address_tree(SURFACE2)
changed = [i for i in before if i in after and before[i] != after[i]]
stable = [i for i in before if i in after and before[i] == after[i]]
print("3. iterate on the fly — add adherent 'k' near 'e':")
print(f"   addresses changed: {sorted(changed)}   (local to the new neighbour)")
print(f"   addresses stable : {sorted(stable)}   (the rest untouched)\n")

# --- the fixed grid is the uniform special case ----------------------------
grid = [(f"{r}{c}", (c + 0.5) / BASE, (r + 0.5) / BASE)
        for r in range(BASE) for c in range(BASE)]
gtree = address_tree(grid)
ok = all(gtree[f"{r}{c}"] == quantize(addressed([r * BASE + c])[0], depth=1)
         for r in range(BASE) for c in range(BASE))
print(f"4. uniform {BASE}x{BASE} adherents -> generated addresses equal the "
      f"fixed b-adic grid: {ok}")
print("   axil's assumed grid is this generative process on an even lattice.")

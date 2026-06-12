#!/usr/bin/env python3
"""axil/check.py — the three modalities converge on one coordinate.

Prints every load-bearing number. Deterministic, pure stdlib. A claim the
script does not produce is a bug.
"""
from axil import (BASE, addressed, lattice, continuous, quantize, digits, fuse)


def fmt(p):
    return f"({p[0]:.4f}, {p[1]:.4f})"


def approx(a, b, tol=1e-12):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol


print(f"axil — one coordinate, three parametrizations (base {BASE})\n")

# --- a target cell named three ways ---------------------------------------
addr = [4, 1]                      # centre cell, then its (col=1,row=0) sub-cell
vc, vorigin, vsize = addressed(addr)
print(f"1. voice  address {addr}        -> {fmt(vc)}   cell {vsize:.4f}")

mc = continuous(*vc)               # mouse lands on that point directly
mq = quantize(mc, depth=len(addr))
print(f"2. mouse  point {fmt(mc)}   -> quantizes to address {mq}  "
      f"(== voice: {mq == addr})")

# voice picks the coarse cell [4]; WASD refines within it to the same sub-cell.
coarse = [4]
_, corigin, csize = addressed(coarse)
wc, wcell = lattice("D", BASE, corigin, csize)   # one step right == sub-col 1
print(f"3. wasd   voice{coarse} + 'D'    -> {fmt(wc)}   "
      f"(== voice{addr}: {approx(wc, vc)})")

assert approx(mc, vc) and approx(wc, vc), "modalities disagree"
print("\n   all three resolve the same focus coordinate.\n")

# --- the shared axis: one number, digit bands authored per modality --------
print(f"shared axis = the base-{BASE} coordinate; each modality writes a band "
      f"of its digits:")
for axis, val in (("x", vc[0]), ("y", vc[1])):
    ds = digits(val, depth=4)
    print(f"   {axis} = {val:.4f}   digits {ds}   "
          f"[voice: {ds[0]} | wasd/stick: {ds[1:]}]")

# --- fusion is associative over the digit bands ----------------------------
# voice(high) then walk(low)  ==  voice(high+low)  ==  mouse(point)
print("\nfusion composes the bands (voice-coarse + wasd-fine == voice-fine == mouse):")
f_vw, r_vw = fuse(address=[4], walk="D")
f_vv, r_vv = fuse(address=[4, 1])
f_m, r_m = fuse(point=vc)
print(f"   voice[4]+wasd'D' {fmt(f_vw)} res {r_vw:.4f}")
print(f"   voice[4,1]       {fmt(f_vv)} res {r_vv:.4f}")
print(f"   mouse(point)     {fmt(f_m)} res {r_m:.4f}  (res 0 = exact)")
assert approx(f_vw, f_vv) and approx(f_vv, f_m), "fusion not associative"
print("\n   convergent. the parametrizations are interchangeable on the shared axis.")

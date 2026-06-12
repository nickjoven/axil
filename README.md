# axil

Three ways to say **where** — WASD+mouse, gamepad, voice — are one act in
three parametrizations. `axil` is the layer where they meet: a single focus
coordinate they all author, so an interface can be driven by whichever channel
a body has available. (An *axil* is the angle where a leaf meets the stem —
the join on a shared axis. Working name; rename freely.)

## Status

A coordinate-fusion **core** and a **generative** layer over it, not yet a
driver. `axil.py` is the fixed-grid model; `surface.py` generalizes it to
arbitrary content-agnostic adherents; `check.py` and `check_surface.py` are the
proofs. No OS control is wired yet — that is the next layer (see *Backends*).

## The minimum alphabet

Assume almost nothing about the information. The whole system is three
primitives and a refusal:

- **surface** — an addressable region coordinates live on.
- **coordinate map** — a parametrization (voice / WASD / mouse) that resolves
  an input to a place on a surface.
- **spatial adherent** — anything that adheres to a position, `(id, x, y)`.
  *What it is* — button, word, file, cell — is not our business.

The coordinate maps are **generated from the adherents present, locally and
declaratively**, not assumed: the voice address tree grows deeper only where
adherents cluster, WASD steps to real neighbours, mouse snaps to the nearest.
Add or move an adherent and only the local addresses re-grow. `axil.py`'s fixed
b-adic grid is the special case of this on an even lattice — the assumption is a
consequence, shown in `check_surface.py`.

## The one idea

A focus coordinate is `(x, y)` in the unit square (resolution-independent; a
driver scales it to the real screen at the edge). Each modality is a different
parametrization of a path to it:

| Modality | Native geometry | What it authors |
|---|---|---|
| mouse / analog stick | continuous ℝ² | the coordinate directly — every digit at once |
| WASD / d-pad | integer lattice ℤ² | a band of digits, by stepping |
| voice | addressed labels | the high digits, by naming a sub-cell |

The shared axis is literally the coordinate's **base-`BASE` expansion**. A 3×3
mouse-grid that voice refines (“4, then 1”) is choosing base-3 digits. WASD
steps the same lattice. Mouse is the continuous limit of that digit string.
So the modalities don’t merely share an axis — **each writes a contiguous band
of digits of the same number, and they intersect on the digit string**: voice
the high digits (which coarse cell), stick/WASD the low digits (refine within
it), mouse all of them. Fusion is concatenating the bands.

`check.py` shows one target named three ways collapsing to one coordinate, and
fusion composing the bands (`voice[4] + WASD"D" == voice[4,1] == mouse(point)`).

## What this does and does not show

- It **does** show: the three input geometries are interchangeable views of one
  positional coordinate, and compose associatively over its digits. Every
  number is printed by `check.py`.
- It **does not** show: any actual control of an interface, latency, real input
  capture, or the action channel (click / type / enter — a parallel discrete
  stream, deferred). The model is exact arithmetic; a real driver adds the
  messy edge.

## Shape

```
adapters (one per modality)        →  fuse()  →  drivers (one per surface)
  addressed / lattice / continuous     core        terminal · windows-ui
  — coordinate maps onto the           — the        — canonical intent →
    shared space                         digit         real control
                                         string
```

- **Core** (`axil.py`): pure, deterministic, platform-independent.
- **Backends** (next): a terminal/CLI driver (reachable here) and a Windows-UI
  driver via `powershell.exe` interop (`SetCursorPos`/SendKeys/UIAutomation —
  verified reachable from WSL). Real input: WASD/mouse in a terminal; XInput
  gamepad and Windows Speech on the Windows side.

## Run

```sh
python3 check.py            # the three modalities converge (fixed grid)
python3 check_surface.py    # convergence survives generated, content-agnostic maps
```

## Open / could sharpen

- **Radix per modality.** Voice may want base 9 (one keypad utterance = one
  cell); a d-pad is base-2-ish per axis. Mixed radices still share the axis —
  worth making `BASE` per-band.
- **The action channel.** Buttons/keywords/click are a discrete stream beside
  the coordinate; fuse them on the same arbitration model or keep separate?
- **Arbitration.** When two modalities write the same digit band at once, who
  wins — last-writer, priority, or additive (stick nudges mouse)?

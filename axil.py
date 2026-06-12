"""axil — alternate access layers as one coordinate.

WASD+mouse, gamepad, and voice are three ways to say WHERE. They look unlike
each other, but they are the same act in three parametrizations, and they meet
on one object: a positional (base-`BASE`) coordinate in the unit square.

  continuous  (mouse, analog stick)  the coordinate directly — every digit at once
  lattice     (WASD, d-pad)          integer steps — a band of digits, by walking
  addressed   (voice)               descent into a subdivision — high digits, by naming

The unit square is resolution-independent on purpose; a driver scales it to the
real screen at the edge. A focus coordinate is (x, y) in [0, 1). The shared
axis is that coordinate's base-`BASE` expansion: voice authors the high digits
(which coarse cell), WASD/stick the low digits (refine within it), mouse all of
them. Fusion is concatenating the digit bands — the intersection is the digit
string.

Pure stdlib, deterministic. The companion `check.py` prints every number below.
"""

BASE = 3   # a 3x3 label grid (keypad / mouse-grid); the per-axis radix.


def addressed(labels, base=BASE):
    """Voice / addressed descent. Each label in 0..base*base-1 names a sub-cell
    (row-major: label = row*base + col). A sequence is a positional base-`base`
    address per axis — the high digits of the coordinate. Returns the cell as
    (center, origin, size)."""
    x = y = 0.0
    size = 1.0
    for lab in labels:
        col, row = lab % base, lab // base
        size /= base
        x += col * size
        y += row * size
    return (x + size / 2, y + size / 2), (x, y), size


def lattice(steps, n, origin=(0.0, 0.0), region=1.0):
    """WASD / d-pad. An integer walk on an n-per-axis grid inside `region`,
    starting at `origin`. The low digits, authored by stepping. Off-grid steps
    clamp. Returns (center, cell_size)."""
    moves = {"D": (1, 0), "A": (-1, 0), "S": (0, 1), "W": (0, -1)}
    i = j = 0
    for s in steps:
        d = moves.get(s.upper())
        if d:
            i += d[0]
            j += d[1]
    i = max(0, min(n - 1, i))
    j = max(0, min(n - 1, j))
    cell = region / n
    return (origin[0] + (i + 0.5) * cell, origin[1] + (j + 0.5) * cell), cell


def continuous(x, y):
    """Mouse / analog stick. The coordinate directly — every digit at once."""
    return (x, y)


def quantize(point, depth, base=BASE):
    """Project a continuous point onto the depth-k addressed grid: the address
    (label sequence) whose cell contains it. The continuous -> discrete bridge
    that lets a mouse point be spoken, or a spoken cell be clicked."""
    x, y = point
    labels = []
    size = 1.0
    for _ in range(depth):
        size /= base
        col = min(base - 1, int(x / size))
        row = min(base - 1, int(y / size))
        labels.append(row * base + col)
        x -= col * size
        y -= row * size
    return labels


def digits(value, depth, base=BASE):
    """The base-`base` digits of a coordinate in [0,1) — the shared axis made
    visible. Voice owns the leading digits, WASD/stick the trailing ones."""
    ds = []
    v = value
    for _ in range(depth):
        v *= base
        d = min(base - 1, int(v))
        ds.append(d)
        v -= d
    return ds


def fuse(address=None, walk=None, n=BASE, point=None, base=BASE):
    """The shared axis: one focus coordinate, each modality authoring a band of
    its digits.

      * a continuous `point` overrides everything (it is all the digits);
      * else an `address` sets the coarse cell, and a lattice `walk` refines
        within it (low digits);
      * either may stand alone.

    Returns (focus_coordinate, resolution) — resolution is the cell size, 0.0
    for a continuous point (exact)."""
    if point is not None:
        return continuous(*point), 0.0
    if address is not None:
        center, origin, size = addressed(address, base)
        if walk:
            return lattice(walk, n, origin, size)
        return center, size
    if walk:
        return lattice(walk, n)
    return (0.5, 0.5), 1.0

"""axil/surface.py — the minimum alphabet, made generative.

Assume almost nothing about the information. The only ontology is three
primitives:

  surface           an addressable region (here, the unit square).
  coordinate map    a parametrization that resolves an input to a place on it.
  spatial adherent  anything that adheres to a position: (id, x, y). What it
                    *is* — button, word, file, cell — is not our business.

The coordinate maps are not assumed; they are *generated* from the adherents
present, locally and declaratively:

  addressed (voice)   a base-`BASE` address tree grown by recursively bucketing
                      the adherents over THEIR OWN bounding box. Depth follows
                      local density — a cluster earns longer addresses, empty
                      space earns none. This is the locally-generative core.
  lattice (WASD)      cardinal nearest-neighbour over the adherents: a step
                      moves to the nearest adherent inside a 45-degree wedge.
  continuous (mouse)  snap to the nearest adherent.

axil.py's fixed grid is the special case of this where the adherents are an
even B^k lattice. Pure stdlib, deterministic; `check_surface.py` prints the
numbers.
"""
from axil import BASE


def _bbox(adherents):
    xs = [a[1] for a in adherents]
    ys = [a[2] for a in adherents]
    return min(xs), min(ys), max(xs), max(ys)


def address_tree(adherents, base=BASE, _prefix=()):
    """Locally-generative address tree over spatial adherents.

    Bucket the adherents into a base x base grid over their own bounding box;
    keep the non-empty buckets (each a label = row*base + col, the same scheme
    axil.addressed uses); recurse where a bucket still holds more than one.
    When everything falls in one bucket (a tight cluster), split that bucket by
    spatial order so recursion still makes progress. Returns
    {adherent_id: [label, ...]} — the generated address per adherent, variable
    length by local density."""
    if len(adherents) <= 1:
        return {a[0]: list(_prefix) for a in adherents}
    x0, y0, x1, y1 = _bbox(adherents)
    w = (x1 - x0) or 1e-12
    h = (y1 - y0) or 1e-12
    buckets = {}
    for a in adherents:
        col = min(base - 1, int((a[1] - x0) / w * base))
        row = min(base - 1, int((a[2] - y0) / h * base))
        buckets.setdefault(row * base + col, []).append(a)
    out = {}
    if len(buckets) == 1:                          # clustered: split by order
        only = sorted(next(iter(buckets.values())), key=lambda a: (a[1], a[2]))
        step = max(1, (len(only) + base - 1) // base)
        for k in range(0, len(only), step):
            out.update(address_tree(only[k:k + step], base, _prefix + (k // step,)))
        return out
    for lab in sorted(buckets):                    # separated: recurse per cell
        out.update(address_tree(buckets[lab], base, _prefix + (lab,)))
    return out


def resolve(path, tree):
    """Inverse of the address tree: the adherent a label path denotes."""
    for ident, p in tree.items():
        if p == list(path):
            return ident
    return None


def step(origin_id, direction, adherents):
    """Lattice / WASD map: the nearest adherent from `origin_id` in a cardinal
    direction, within a 45-degree wedge (perpendicular offset <= along-axis
    distance). None if nothing lies that way."""
    vecs = {"D": (1, 0), "A": (-1, 0), "S": (0, 1), "W": (0, -1)}
    dx, dy = vecs[direction.upper()]
    o = next(a for a in adherents if a[0] == origin_id)
    best, best_d = None, None
    for a in adherents:
        if a[0] == origin_id:
            continue
        vx, vy = a[1] - o[1], a[2] - o[2]
        along = vx * dx + vy * dy                  # component toward direction
        if along <= 0:
            continue
        perp = abs(vx * dy - vy * dx)              # perpendicular offset
        if perp > along:                           # outside the wedge
            continue
        d = vx * vx + vy * vy
        if best_d is None or d < best_d:
            best, best_d = a[0], d
    return best


def snap(point, adherents):
    """Continuous / mouse map: the nearest adherent to a free point."""
    px, py = point
    return min(adherents, key=lambda a: (a[1] - px) ** 2 + (a[2] - py) ** 2)[0]


def walk_to(origin_id, target_id, adherents, max_steps=64):
    """A generated navigation: greedily pick the cardinal step that lands
    nearest the target, until reached. Returns the direction path, or None if
    the lattice has no monotone route (honest about the gap)."""
    t = next(a for a in adherents if a[0] == target_id)
    cur, path = origin_id, []
    for _ in range(max_steps):
        if cur == target_id:
            return path
        o = next(a for a in adherents if a[0] == cur)
        best = None
        for dirn in "WASD":
            nxt = step(cur, dirn, adherents)
            if nxt is None:
                continue
            n = next(a for a in adherents if a[0] == nxt)
            d = (n[1] - t[1]) ** 2 + (n[2] - t[2]) ** 2
            if best is None or d < best[0]:
                best = (d, dirn, nxt)
        cur_d = (o[1] - t[1]) ** 2 + (o[2] - t[2]) ** 2
        if best is None or best[0] >= cur_d:       # no step gets us closer
            return None
        path.append(best[1])
        cur = best[2]
    return None

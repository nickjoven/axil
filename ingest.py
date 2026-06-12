"""axil/ingest.py — the screen-capture edge of the coordinate fuser.

`surface.py` is resolution-independent on purpose; it speaks in adherents,
which are (id, x, y) with x, y in [0, 1). This module is the driver that
scales the *real* screen into that unit square. It runs `winsurface.ps1`
(PowerShell + UIAutomation) to photograph the live Windows desktop, reads the
pixel-rect snapshot it prints, and normalizes each adherent's rect centre to
[0, 1) over the captured surface.

  pixel rect (x, y, w, h)  ->  centre  ->  normalized (nx, ny) in [0, 1)
        nx = (x + w/2 - surface.x) / surface.w     (clamped)
        ny = (y + h/2 - surface.y) / surface.h     (clamped)

The raw snapshot is cached to data/surface_snapshot.json so the rest of the
tool (and `load_adherents`) can consume it without re-photographing the
screen. Pure stdlib, deterministic given a snapshot.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PS_SCRIPT = os.path.join(HERE, "winsurface.ps1")
SNAPSHOT = os.path.join(HERE, "data", "surface_snapshot.json")


def _clamp01(v):
    """Clamp into [0, 1) — the half-open unit interval axil coordinates live in."""
    if v < 0.0:
        return 0.0
    if v >= 1.0:
        # nudge just below 1 so the value stays in the half-open interval
        return 0.9999999999
    return v


def normalize(snapshot):
    """Snapshot dict -> list[(id, nx, ny)], de-duplicated by id (first wins).

    Each adherent's pixel rect centre is mapped to [0, 1) over the surface
    rect. A zero-width or zero-height surface degrades gracefully to 0.0."""
    s = snapshot["surface"]
    sx, sy = float(s["x"]), float(s["y"])
    sw = float(s["w"]) or 1.0
    sh = float(s["h"]) or 1.0
    out = []
    seen = set()
    for a in snapshot.get("adherents", []):
        ident = a["id"]
        if ident in seen:
            continue
        seen.add(ident)
        cx = a["x"] + a["w"] / 2.0
        cy = a["y"] + a["h"] / 2.0
        nx = _clamp01((cx - sx) / sw)
        ny = _clamp01((cy - sy) / sh)
        out.append((ident, nx, ny))
    return out


def capture(ps_script=PS_SCRIPT):
    """Run winsurface.ps1 and return its parsed JSON snapshot.

    The PowerShell script text (which contains quotes and newlines) is passed
    as a single inline `-Command` argument; subprocess hands it across the
    arg boundary intact, so no manual quoting is needed."""
    with open(ps_script, "r") as f:
        text = f.read()
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", text],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "winsurface.ps1 failed (exit %d):\n%s" % (proc.returncode, proc.stderr.strip())
        )
    stdout = proc.stdout.strip()
    if not stdout:
        raise RuntimeError("winsurface.ps1 produced no output\nstderr:\n" + proc.stderr.strip())
    try:
        return json.loads(stdout)
    except json.JSONDecodeError as e:
        raise RuntimeError("winsurface.ps1 output was not valid JSON: %s\n%s" % (e, stdout[:500]))


def write_snapshot(snapshot, path=SNAPSHOT):
    """Cache the raw snapshot JSON to disk for downstream consumers."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(snapshot, f, indent=2)
    return path


def load_adherents(path=None):
    """Reusable importable accessor: list[(id, nx, ny)] from a snapshot file.

    Other modules (e.g. surface.py drivers) call this to get adherents without
    touching PowerShell. Defaults to the cached data/surface_snapshot.json."""
    path = path or SNAPSHOT
    with open(path, "r") as f:
        snapshot = json.load(f)
    return normalize(snapshot)


def main():
    snapshot = capture()
    path = write_snapshot(snapshot)
    adherents = normalize(snapshot)

    s = snapshot["surface"]
    mode = snapshot.get("mode", "unknown")
    raw_count = len(snapshot.get("adherents", []))

    print("axil ingest — live surface capture")
    print("  snapshot:       %s" % path)
    print("  surface mode:   %s" % mode)
    print("  surface dims:   x=%d y=%d w=%d h=%d (px)" % (s["x"], s["y"], s["w"], s["h"]))
    print("  adherents:      %d raw, %d after de-dup" % (raw_count, len(adherents)))
    print("  first %d normalized (id  (nx, ny)):" % min(10, len(adherents)))
    for ident, nx, ny in adherents[:10]:
        print("    %-28s (%.4f, %.4f)" % (ident, nx, ny))
    return 0


if __name__ == "__main__":
    sys.exit(main())

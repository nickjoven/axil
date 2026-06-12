"""axil/drive.py — the edge where the unit square meets the real screen.

axil.py keeps the focus coordinate resolution-independent in [0, 1) on purpose;
this is the driver that scales it to physical pixels and moves the actual
Windows cursor there. It is the OUTPUT layer: the coordinate has been fused
upstream, and here a normalized (nx, ny) on a surface rect becomes a Win32
SetCursorPos call.

  surface         a pixel rect {x, y, w, h} on the real screen.
  normalized      (nx, ny) in [0, 1) over that rect.
  pixel point     (surface.x + nx*surface.w, surface.y + ny*surface.h).

We run on WSL2 and reach Windows through powershell.exe. The cursor primitives
are Win32 user32.dll calls (GetCursorPos / SetCursorPos / mouse_event) brought
in with Add-Type DllImport. PowerShell is invoked as a single inline -Command
argument (the `-Command -` stdin form silently no-ops under WSL); we pass the
script as one argv element so no shell quoting is involved.

Pure stdlib, deterministic. The self-test (run as __main__) reads the cursor,
makes two minimal normalized moves on the full primary screen, verifies the
read-back matches the target within a few pixels, and restores the cursor. It
never clicks.
"""
import subprocess
import sys

# The C# shim, added once per powershell process. GetCursorPos / SetCursorPos
# move the pointer; mouse_event presses buttons (used only by click()).
_SHIM = (
    "using System;"
    "using System.Runtime.InteropServices;"
    "public class Axil {"
    "[StructLayout(LayoutKind.Sequential)] public struct POINT { public int X; public int Y; }"
    "[DllImport(\"user32.dll\")] public static extern bool GetCursorPos(out POINT p);"
    "[DllImport(\"user32.dll\")] public static extern bool SetCursorPos(int x, int y);"
    "[DllImport(\"user32.dll\")] public static extern void mouse_event("
    "uint flags, uint dx, uint dy, uint data, IntPtr extra);"
    "}"
)

# mouse_event flag bits (winuser.h).
_MOUSEEVENTF = {
    "left": (0x0002, 0x0004),    # LEFTDOWN, LEFTUP
    "right": (0x0008, 0x0010),   # RIGHTDOWN, RIGHTUP
    "middle": (0x0020, 0x0040),  # MIDDLEDOWN, MIDDLEUP
}


def _ps(body):
    """Run a PowerShell script `body` (with the Axil shim already loaded) as a
    single inline -Command argument and return its stripped stdout.

    The script is passed as one argv element, so WSL/zsh never sees it and no
    shell quoting applies. Add-Type defines the [Axil] class for the body."""
    script = "Add-Type '" + _SHIM + "'\n" + body
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "powershell failed (%d): %s" % (proc.returncode, proc.stderr.strip())
        )
    return proc.stdout.strip()


def get_cursor():
    """Read the current cursor position. Returns (px, py) as integer screen
    pixels in virtual-screen coordinates."""
    out = _ps(
        "$p = New-Object Axil+POINT\n"
        "[void][Axil]::GetCursorPos([ref]$p)\n"
        "Write-Output ('{0} {1}' -f $p.X, $p.Y)"
    )
    x, y = out.split()
    return int(x), int(y)


def to_pixel(nx, ny, surface):
    """Map a normalized (nx, ny) in [0, 1) on `surface` {x, y, w, h} to the
    integer pixel point (px, py). The pure, side-effect-free half of move_to."""
    px = surface["x"] + nx * surface["w"]
    py = surface["y"] + ny * surface["h"]
    return int(round(px)), int(round(py))


def move_to(nx, ny, surface):
    """Move the real cursor to normalized (nx, ny) on `surface` {x, y, w, h}.
    Returns the integer pixel point (px, py) that was set."""
    px, py = to_pixel(nx, ny, surface)
    _ps("[void][Axil]::SetCursorPos(%d, %d)" % (px, py))
    return px, py


def move_to_pixel(px, py):
    """Move the real cursor to an absolute pixel point. Returns (px, py)."""
    px, py = int(px), int(py)
    _ps("[void][Axil]::SetCursorPos(%d, %d)" % (px, py))
    return px, py


def click(button="left"):
    """Press and release a mouse button at the current cursor position via Win32
    mouse_event. Defined for the driver's completeness; the self-test never
    calls it."""
    try:
        down, up = _MOUSEEVENTF[button]
    except KeyError:
        raise ValueError("unknown button: %r" % (button,))
    _ps(
        "[Axil]::mouse_event(%d, 0, 0, 0, [IntPtr]::Zero)\n"
        "[Axil]::mouse_event(%d, 0, 0, 0, [IntPtr]::Zero)" % (down, up)
    )


def primary_surface():
    """The primary virtual screen as a surface {x, y, w, h}, read from Windows
    via [System.Windows.Forms.SystemInformation]::VirtualScreen."""
    out = _ps(
        "Add-Type -AssemblyName System.Windows.Forms\n"
        "$v = [System.Windows.Forms.SystemInformation]::VirtualScreen\n"
        "Write-Output ('{0} {1} {2} {3}' -f $v.X, $v.Y, $v.Width, $v.Height)"
    )
    x, y, w, h = (int(v) for v in out.split())
    return {"x": x, "y": y, "w": w, "h": h}


def _self_test():
    """Move-only safety test: read the original cursor position, make two
    minimal normalized moves on the full primary screen verifying read-back,
    then restore the original position. Never clicks."""
    surface = primary_surface()
    print("primary surface: %s" % surface)

    original = get_cursor()
    print("original cursor: %s" % (original,))

    ok = True
    for nx, ny in ((0.25, 0.25), (0.75, 0.75)):
        target = move_to(nx, ny, surface)
        actual = get_cursor()
        dx, dy = abs(target[0] - actual[0]), abs(target[1] - actual[1])
        match = dx <= 3 and dy <= 3
        ok = ok and match
        print("move (%.2f, %.2f): target=%s actual=%s delta=(%d, %d) %s"
              % (nx, ny, target, actual, dx, dy, "OK" if match else "MISMATCH"))

    move_to_pixel(*original)
    restored = get_cursor()
    rok = abs(restored[0] - original[0]) <= 3 and abs(restored[1] - original[1]) <= 3
    print("restored cursor: %s (original %s) %s"
          % (restored, original, "OK" if rok else "MISMATCH"))

    return ok and rok


def main(argv):
    """CLI: move the cursor to a normalized coordinate on a surface.

      python3 drive.py --to NX NY [--surface X Y W H] [--click]
      python3 drive.py --self-test

    Without --surface the full primary virtual screen is used. --click is off by
    default and performs a left click after moving."""
    if "--self-test" in argv or not argv:
        return 0 if _self_test() else 1

    nx = ny = None
    surface = None
    do_click = False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--to":
            nx, ny = float(argv[i + 1]), float(argv[i + 2])
            i += 3
        elif a == "--surface":
            surface = {
                "x": int(argv[i + 1]), "y": int(argv[i + 2]),
                "w": int(argv[i + 3]), "h": int(argv[i + 4]),
            }
            i += 5
        elif a == "--click":
            do_click = True
            i += 1
        else:
            raise SystemExit("unknown argument: %r" % (a,))

    if nx is None:
        raise SystemExit("usage: drive.py --to NX NY [--surface X Y W H] [--click]")
    if surface is None:
        surface = primary_surface()

    point = move_to(nx, ny, surface)
    print("moved to %s on %s" % (point, surface))
    if do_click:
        click()
        print("clicked left")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

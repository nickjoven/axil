# winsurface.ps1 — capture the real screen surface and its adherents as JSON.
#
# Emits ONE clean JSON object (integer pixel rects, no thousands separators):
#   {"surface":{"x","y","w","h"},
#    "adherents":[{"id","name","type","x","y","w","h"}, ...]}
#
# Adherent source, in order of preference:
#   1. the FOREGROUND window's descendant control elements;
#   2. if fewer than 5 usable controls, the top-level desktop windows.
# Surface is the foreground window's bounding rectangle, or the union of the
# top-level windows (virtual screen) in the fallback. Each adherent carries an
# integer pixel rect; offscreen and zero/negative-size rects are skipped; the
# list is capped at 200.

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class FgWin {
    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();
}
'@

$CAP = 200
$auto = [System.Windows.Automation.AutomationElement]
$tree = [System.Windows.Automation.TreeScope]
$prop = [System.Windows.Automation.AutomationElement]

# A control-element condition for the descendant walk.
$controlCond = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::IsControlElementProperty, $true)

function New-Adherent($el, $idx) {
    # Returns a hashtable for one adherent, or $null if it should be skipped.
    $c = $el.Current
    if ($c.IsOffscreen) { return $null }
    $r = $c.BoundingRectangle
    $w = [int]$r.Width
    $h = [int]$r.Height
    if ($w -le 0 -or $h -le 0) { return $null }

    $name = [string]$c.Name
    if ($name.Length -gt 80) { $name = $name.Substring(0, 80) }

    $type = ""
    try { $type = [string]$c.ControlType.ProgrammaticName } catch { $type = "" }
    if ([string]::IsNullOrEmpty($type)) { $type = [string]$c.LocalizedControlType }

    $aid = [string]$c.AutomationId
    if (-not [string]::IsNullOrEmpty($aid)) {
        $id = $aid
    } elseif (-not [string]::IsNullOrEmpty($name)) {
        $id = "$name#$idx"
    } else {
        $tlabel = $type
        if ([string]::IsNullOrEmpty($tlabel)) { $tlabel = "element" }
        $id = "$tlabel#$idx"
    }

    return @{
        id   = $id
        name = $name
        type = $type
        x    = [int]$r.X
        y    = [int]$r.Y
        w    = $w
        h    = $h
    }
}

$mode = "foreground"
$adherents = @()
$surface = $null

# --- 1. foreground window, descendant controls -----------------------------
$fgHandle = [FgWin]::GetForegroundWindow()
$fgElement = $null
if ($fgHandle -ne [IntPtr]::Zero) {
    try { $fgElement = [System.Windows.Automation.AutomationElement]::FromHandle($fgHandle) } catch { $fgElement = $null }
}

if ($fgElement -ne $null) {
    $fr = $fgElement.Current.BoundingRectangle
    $surface = @{ x = [int]$fr.X; y = [int]$fr.Y; w = [int]$fr.Width; h = [int]$fr.Height }
    try {
        $found = $fgElement.FindAll($tree::Descendants, $controlCond)
    } catch {
        $found = $null
    }
    if ($found -ne $null) {
        $i = 0
        foreach ($el in $found) {
            $a = New-Adherent $el $i
            if ($a -ne $null) {
                $adherents += $a
                if ($adherents.Count -ge $CAP) { break }
            }
            $i++
        }
    }
}

# --- 2. fallback: top-level desktop windows --------------------------------
if ($adherents.Count -lt 5) {
    $mode = "toplevel"
    $adherents = @()
    $root = [System.Windows.Automation.AutomationElement]::RootElement
    $wins = $root.FindAll($tree::Children, [System.Windows.Automation.Condition]::TrueCondition)

    $minX = $null; $minY = $null; $maxX = $null; $maxY = $null
    $i = 0
    foreach ($el in $wins) {
        $a = New-Adherent $el $i
        if ($a -ne $null) {
            $adherents += $a
            $ax = $a.x; $ay = $a.y; $ax2 = $a.x + $a.w; $ay2 = $a.y + $a.h
            if ($minX -eq $null -or $ax  -lt $minX) { $minX = $ax }
            if ($minY -eq $null -or $ay  -lt $minY) { $minY = $ay }
            if ($maxX -eq $null -or $ax2 -gt $maxX) { $maxX = $ax2 }
            if ($maxY -eq $null -or $ay2 -gt $maxY) { $maxY = $ay2 }
            if ($adherents.Count -ge $CAP) { break }
        }
        $i++
    }
    if ($minX -ne $null) {
        $surface = @{ x = [int]$minX; y = [int]$minY; w = [int]($maxX - $minX); h = [int]($maxY - $minY) }
    }
}

if ($surface -eq $null) {
    $surface = @{ x = 0; y = 0; w = 0; h = 0 }
}

# Force adherents to be an array even when it holds 0 or 1 element, so the
# JSON shape is stable.
$out = [ordered]@{
    mode      = $mode
    surface   = $surface
    adherents = @($adherents)
}

$out | ConvertTo-Json -Depth 6 -Compress

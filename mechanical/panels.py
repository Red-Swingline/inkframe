# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Plywood frame: every part is a flat panel cut on a 400 × 415 mm diode laser from ~3 mm plywood.

* **Side plates**: 3 identical layers glued into one ~8 mm plate per side, aligned by dowel holes. They're
  the datum for everything precise: the carriage rods, cutter rods and grit roller go straight through them.
* **Base, back wall, front wall**: span between the plates with through-tabs into slots in every layer.
  They're longer than the laser bed, so each is cut as two halves joined by a glued finger joint, plus a
  doubler strip over the seam.

Every panel is modelled as a 3D solid (for the layout and collision check). `flat()` turns one into a 2D
outline for the cut files (`cutfiles.py`). With `fit=True`, slots and rod holes use the fit values from
params.py (SLOT_W, ROD_HOLE) instead of the nominal sizes, so the tabs and rods fit snugly.
"""
from dataclasses import dataclass, field

from build123d import Align, Box, Cylinder, Pos, Rot, Shape

import params as P

T = P.SHEET_T
TP = P.SIDE_PLATE_T
Z_BASE = 15.0                     # base panel underside: plates stand on their own feet below it
WALL_INSET = 15.0                 # back/front walls sit this far in from the plate edges
FINGER_W, FINGER_D = 20.0, 10.0   # seam finger joint: finger width along the seam, depth across it
DOUBLER_W = 50.0
DOWEL_INSET = 12.0
MIN = (Align.MIN, Align.MIN, Align.MIN)


def box(x0, y0, z0, x1, y1, z1) -> Shape:
    assert x1 > x0 and y1 > y0 and z1 > z0, (x0, y0, z0, x1, y1, z1)
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def x_cyl(x0, x1, y, z, d) -> Shape:
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(d / 2, x1 - x0)


def y_back_wall() -> float:
    """Inner face of the back wall."""
    return P.FRAME_D - WALL_INSET - T


@dataclass
class PlateFeatures:
    """What passes through the side plates, in (y, z) plate coordinates."""
    rods: list = field(default_factory=list)      # (y, z) 8 mm rod centers
    slots: list = field(default_factory=list)     # (y0, z0, y1, z1) rectangular openings (belts)
    holes: list = field(default_factory=list)     # (y, z, d) round holes (bearing carriers)


@dataclass
class Panel:
    name: str
    shape: Shape
    group: str
    thin_axis: int                # 0/1/2 = X/Y/Z: the sheet-thickness direction (for flattening)


@dataclass
class _Spanner:
    """A panel spanning between the side plates: axis 2 (Z) = base, axis 1 (Y) = a wall."""
    name: str
    thin_axis: int
    lo: tuple                     # min corner (y or z ranges set per panel)
    hi: tuple


def _spanners() -> list[_Spanner]:
    yb = y_back_wall()
    top_back = P.FRAME_H - 15
    return [
        # name, thin axis, (y0, z0), (y1, z1) in plate coordinates
        _Spanner("base", 2, (WALL_INSET, Z_BASE), (P.FRAME_D - WALL_INSET, Z_BASE + T)),
        _Spanner("back wall", 1, (yb, Z_BASE + T), (yb + T, top_back)),
        _Spanner("front wall", 1, (WALL_INSET, Z_BASE + T), (WALL_INSET + T, P.FRONT_WALL_H)),
    ]


def _tabs(sp: _Spanner):
    """Tab positions along the panel's long in-plate direction: (a0, a1) intervals."""
    ax = 0 if sp.thin_axis == 2 else 1       # base: tabs spread along Y; walls: along Z
    a0, a1 = sp.lo[ax], sp.hi[ax]
    n = 3 if a1 - a0 > 200 else 2
    out = []
    for i in range(n):
        c = a0 + (a1 - a0) * (i + 0.5) / n
        out.append((c - P.TAB_LEN / 2, c + P.TAB_LEN / 2))
    return ax, out


def _tab_boxes(sp: _Spanner, x0, x1):
    """Tab solids reaching from x0 to x1 (through a side plate)."""
    ax, tabs = _tabs(sp)
    (y0, z0), (y1, z1) = sp.lo, sp.hi
    for a0, a1 in tabs:
        if ax == 0:
            yield box(x0, a0, z0, x1, a1, z1)
        else:
            yield box(x0, y0, a0, x1, y1, a1)


def _slot_boxes(sp: _Spanner, x0, x1, fit: bool):
    """Slots in a side plate layer for this spanner's tabs. With fit=True the thin direction is SLOT_W."""
    ax, tabs = _tabs(sp)
    (y0, z0), (y1, z1) = sp.lo, sp.hi
    shrink = (T - P.SLOT_W) / 2 if fit else 0.0
    grow = 0.1 if fit else 0.0
    for a0, a1 in tabs:
        if ax == 0:      # base: thin in Z
            yield box(x0, a0 - grow, z0 + shrink, x1, a1 + grow, z1 - shrink)
        else:            # wall: thin in Y
            yield box(x0, y0 + shrink, a0 - grow, x1, y1 - shrink, a1 + grow)


def _halves(sp: _Spanner, xi0, xi1):
    """Split a spanner at the middle with a finger joint: returns (left, right) bodies (no tabs)."""
    xm = (xi0 + xi1) / 2
    (y0, z0), (y1, z1) = sp.lo, sp.hi
    along = 0 if sp.thin_axis == 2 else 1          # fingers alternate along Y (base) or Z (walls)
    a0, a1 = (y0, y1) if along == 0 else (z0, z1)
    n = max(3, round((a1 - a0) / FINGER_W) | 1)     # odd count, so both outer fingers belong to the left half
    w = (a1 - a0) / n
    left = box(xi0, y0, z0, xm, y1, z1)
    right = box(xm + FINGER_D, y0, z0, xi1, y1, z1)
    for k in range(n):
        b0, b1 = a0 + k * w, a0 + (k + 1) * w
        f = box(xm, b0, z0, xm + FINGER_D, b1, z1) if along == 0 else box(xm, y0, b0, xm + FINGER_D, y1, b1)
        if k % 2 == 0:
            left += f
        else:
            right += f
    return left, right


def _doubler(sp: _Spanner, xi0, xi1):
    """Strip glued over the seam, on the outside (under the base, outside the walls)."""
    xm = (xi0 + xi1) / 2 + FINGER_D / 2
    (y0, z0), (y1, z1) = sp.lo, sp.hi
    m = 4.0                                          # keep clear of the tabs/edges
    if sp.thin_axis == 2:
        return box(xm - DOUBLER_W / 2, y0 + m, z0 - T, xm + DOUBLER_W / 2, y1 - m, z0)
    if y0 > P.FRAME_D / 2:                           # back wall: doubler behind it
        return box(xm - DOUBLER_W / 2, y1, z0 + m, xm + DOUBLER_W / 2, y1 + T, z1 - m)
    return box(xm - DOUBLER_W / 2, y0 - T, z0 + m, xm + DOUBLER_W / 2, y0, z1 - m)   # front wall: in front


def side_plate_layer(x0: float, feats: PlateFeatures, fit: bool = False) -> Shape:
    """One 2.7 mm layer of a side plate, occupying x0..x0+T."""
    x1 = x0 + T
    plate = box(x0, 0, 0, x1, P.FRAME_D, P.FRAME_H)
    for sp in _spanners():
        for s in _slot_boxes(sp, x0 - 1, x1 + 1, fit):
            plate -= s
    rod = P.ROD_HOLE if fit else P.ROD_D
    for y, z in feats.rods:
        plate -= x_cyl(x0 - 1, x1 + 1, y, z, rod)
    for y0, z0, y1, z1 in feats.slots:
        plate -= box(x0 - 1, y0, z0, x1 + 1, y1, z1)
    for y, z, d in feats.holes:
        plate -= x_cyl(x0 - 1, x1 + 1, y, z, d)
    for y in (DOWEL_INSET, P.FRAME_D - DOWEL_INSET):
        for z in (DOWEL_INSET, P.FRAME_H - DOWEL_INSET):
            plate -= x_cyl(x0 - 1, x1 + 1, y, z, P.DOWEL_D)
    # Feet: cut away the middle of the bottom edge, so the plate stands on two feet below the base.
    plate -= box(x0 - 1, 60, -1, x1 + 1, P.FRAME_D - 60, Z_BASE - 5)
    return plate


def frame(xl: float, xr: float, feats: PlateFeatures, fit: bool = False) -> list[Panel]:
    """All frame panels. xl = left plate's outer face, xr = right plate's inner face."""
    out = []
    for side, xs in (("left", xl), ("right", xr)):
        for k in range(P.SIDE_LAYERS):
            out.append(Panel(f"side plate {side} L{k + 1}", side_plate_layer(xs + k * T, feats, fit), "plates", 0))
    xi0, xi1 = xl + TP, xr
    for sp in _spanners():
        left, right = _halves(sp, xi0, xi1)
        for t in _tab_boxes(sp, xi0 - TP, xi0):
            left += t
        for t in _tab_boxes(sp, xi1, xi1 + TP):
            right += t
        out.append(Panel(f"{sp.name} left", left, "frame", sp.thin_axis))
        out.append(Panel(f"{sp.name} right", right, "frame", sp.thin_axis))
        out.append(Panel(f"{sp.name} doubler", _doubler(sp, xi0, xi1), "frame", sp.thin_axis))
    return out

# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Print carriage: two printed parts.

* **Tray**: holds 4 cartridges in open-backed pockets. Each cartridge's shoulders rest on front/back lips,
  with the nozzle snout through the floor aperture. The tray is the swappable part: a different head means a
  different tray, the same back plate.
* **Back plate**: closes the pockets (the carriage contact PCB mounts on its front face) and carries three
  LM8UU bearing housings on its back: two on the upper rod, one on the lower rod (3-point, no binding). Up
  top it carries the two belt clamps and the encoder reader.

Local frame: x = 0 at head 0's nozzle center, y = 0 on the nozzle line (+Y toward the beam), z = 0 at
the nozzle plate. `geometry()` gives the key local coordinates, so layout.py can place the gantry around them.

Run:  .venv/bin/python carriage.py   → out/stl/carriage_tray.stl, out/stl/carriage_back_plate.stl
"""
from dataclasses import dataclass
from pathlib import Path

from build123d import Align, Axis, Box, Cylinder, Pos, Rot, Shape, export_stl

import params as P

MIN = (Align.MIN, Align.MIN, Align.MIN)
M3_CLEAR, M3_HEAD_D, M3_LOW_HEAD = 3.4, 6.5, 2.2      # DIN 7984 low-head cap screw
INSERT_D, INSERT_DEPTH = 4.0, 6.0                       # M3 heat-set insert pilot hole


def box(x0, y0, z0, x1, y1, z1) -> Shape:
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def x_hole(x0, x1, y, z, d) -> Shape:
    """Cylinder along X from x0 to x1."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(d / 2, abs(x1 - x0))


def y_hole(x, y0, y1, z, d) -> Shape:
    """Cylinder along Y from y0 to y1."""
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(d / 2, abs(y1 - y0))


@dataclass(frozen=True)
class Geometry:
    x0: float          # carriage left/right extent
    x1: float
    y_front: float     # tray front face
    y_split: float     # tray rear face == back plate front face
    y_block: float     # back plate rear face
    y_rod: float       # both rods' center line (Y)
    z_floor: float     # tray underside
    z_tray_top: float
    z_rod_lo: float    # lower rod center
    z_rod_hi: float    # upper rod center
    z_housing0: float  # underside of the lower bearing housing (must clear the pinch rollers)
    z_belt: float      # belt center line
    y_belt: float      # front belt run center
    z_strip: float     # encoder strip center line
    y_strip: float
    z_top: float       # back plate top


def geometry() -> Geometry:
    hw = P.CART_W / 2 + P.CART_CLEAR
    x0 = -hw - P.CARRIAGE_END_WALL
    x1 = (P.N_HEADS - 1) * P.HEAD_PITCH + hw + P.CARRIAGE_END_WALL
    hd = P.CART_D / 2 + P.CART_CLEAR
    y_front, y_split = -hd - P.CARRIAGE_FRONT_WALL, hd
    y_block = y_split + P.BACK_PLATE_T
    rh = P.LM8UU_D / 2 + P.BEARING_WALL                 # housing half-size around a bearing
    y_rod = y_block + rh
    z_floor = P.SHOULDER_Z - P.TRAY_FLOOR
    z_tray_top = P.CART_H - P.CART_TOP_PROUD
    # The lower bearing housing passes over the pinch rollers, which sit under the lower rod (see layout.py).
    z_housing0 = (P.PAPER_T + P.PINCH_D + P.PINCH_ARM_CLEAR) - P.HEAD_GAP
    z_rod_lo = z_housing0 + rh
    z_rod_hi = z_rod_lo + P.ROD_SPACING
    z_belt = z_rod_hi + rh + P.BELT_ABOVE_ROD + P.GT2_W / 2
    z_strip = z_belt + P.GT2_W / 2 + 4 + P.ENCODER_STRIP_H / 2
    y_strip = y_block + 4.0                              # just behind the back plate, in the reader's U-slot
    return Geometry(x0, x1, y_front, y_split, y_block, y_rod, z_floor, z_tray_top, z_rod_lo, z_rod_hi, z_housing0,
                    z_belt, y_rod, z_strip, y_strip, z_strip + P.ENCODER_STRIP_H / 2 + 4)


def tray(g: Geometry) -> Shape:
    body = box(g.x0, g.y_front, g.z_floor, g.x1, g.y_split, g.z_tray_top)
    hw, hd = P.CART_W / 2 + P.CART_CLEAR, P.CART_D / 2 + P.CART_CLEAR
    for i in range(P.N_HEADS):
        cx = i * P.HEAD_PITCH
        # Pocket above the lips, open at the back (closed by the back plate).
        body -= box(cx - hw, -hd, P.SHOULDER_Z, cx + hw, g.y_split + 1, g.z_tray_top + 1)
        # Floor aperture for the nozzle snout; leaves TRAY_LIP front and back for the shoulders.
        body -= box(cx - hw, -hd + P.TRAY_LIP, g.z_floor - 1, cx + hw, hd - P.TRAY_LIP, P.SHOULDER_Z + 0.01)
    for x in insert_xs(g):
        for z in insert_zs(g):
            body -= y_hole(x, g.y_split + 0.01, g.y_split - INSERT_DEPTH, z, INSERT_D)
    return body


def insert_xs(g: Geometry):
    return (g.x0 + P.CARRIAGE_END_WALL / 2, g.x1 - P.CARRIAGE_END_WALL / 2)


def insert_zs(g: Geometry):
    return (g.z_floor + 6, g.z_tray_top - 6)


def back_plate(g: Geometry) -> Shape:
    plate = box(g.x0, g.y_split, g.z_floor, g.x1, g.y_block, g.z_top)
    xc = (g.x0 + g.x1) / 2
    # LM8UU housings: 2 on the upper rod (at the ends), 1 on the lower rod (center). Bore = bearing OD;
    # bearings are pressed in and held with a zip tie through the slot.
    rh = P.LM8UU_D / 2 + P.BEARING_WALL
    L = P.LM8UU_L
    for hx, hz in ((g.x0 + L / 2, g.z_rod_hi), (g.x1 - L / 2, g.z_rod_hi), (xc, g.z_rod_lo)):
        housing = box(hx - L / 2, g.y_block, hz - rh, hx + L / 2, g.y_rod + rh, hz + rh)
        housing -= x_hole(hx - L / 2 - 1, hx + L / 2 + 1, g.y_rod, hz, P.LM8UU_D)
        plate += housing
    # Tray screws: M3 from behind into the tray's heat-set inserts.
    for x in insert_xs(g):
        for z in insert_zs(g):
            plate -= y_hole(x, g.y_split - 1, g.y_block + 1, z, M3_CLEAR)

    # Belt clamps at both ends, above the upper bearing housings, with a slot for the belt's front run.
    for cx0 in (g.x0 + P.LM8UU_L + 1, g.x1 - P.LM8UU_L - 15):
        clamp = box(cx0, g.y_block, g.z_rod_hi + P.LM8UU_D / 2 + P.BEARING_WALL, cx0 + 14, g.y_belt + P.GT2_T / 2 + 2.5, g.z_belt + P.GT2_W / 2 + 2)
        clamp -= box(cx0 - 1, g.y_belt - P.GT2_T / 2 - 0.15, g.z_belt - P.GT2_W / 2 - 0.3,
                     cx0 + 15, g.y_belt + P.GT2_T / 2 + 0.15, g.z_belt + P.GT2_W / 2 + 0.3)
        plate += clamp

    # Encoder reader mount: U-block around the strip, centered on the carriage.
    reader = box(xc - 10, g.y_block, g.z_strip - P.ENCODER_STRIP_H / 2 - 3, xc + 10, g.y_strip + 6, g.z_top)
    reader -= box(xc - 11, g.y_strip - 1.0, g.z_strip - P.ENCODER_STRIP_H / 2 - 1, xc + 11, g.y_strip + 1.0, g.z_top + 1)
    plate += reader
    return plate


def export(out: Path):
    g = geometry()
    out.mkdir(parents=True, exist_ok=True)
    # Print orientations: tray upright as modelled; back plate lying on its flat front face.
    t = tray(g)
    bp = Rot(90, 0, 0) * back_plate(g)
    for name, s in (("carriage_tray", t), ("carriage_back_plate", bp)):
        bb = s.bounding_box()
        s = Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * s
        export_stl(s, str(out / f"{name}.stl"))
        size = s.bounding_box().size
        fits = "fits" if max(size.X, size.Y) <= 220 else "TOO BIG for"
        print(f"{name}: {size.X:.1f} × {size.Y:.1f} × {size.Z:.1f} mm, {s.volume / 1000:.1f} cm³, {fits} a 220 bed")


if __name__ == "__main__":
    export(Path(__file__).parent / "out" / "stl")

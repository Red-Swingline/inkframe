# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Whole-machine layout model: every subsystem as a simple envelope, positioned from params.py.

This is for checking clearances and sizing the frame. The plywood frame panels come from `panels.py` and
are real parts (they export to laser cut files). Everything else is still an envelope that detailed parts
(carriage.py, ...) replace one by one.
"""
from dataclasses import dataclass

from build123d import Align, Box, Color, Compound, Cylinder, Pos, Rot, Shape

import carriage as C
import panels
import params as P

D = P.D
MIN = (Align.MIN, Align.MIN, Align.MIN)


def box(x0, y0, z0, x1, y1, z1) -> Shape:
    assert x1 > x0 and y1 > y0 and z1 > z0, (x0, y0, z0, x1, y1, z1)
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN)


def z_cyl(x, y, z0, z1, d) -> Shape:
    """Cylinder along Z."""
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def y_cyl(x, y0, y1, z, d) -> Shape:
    """Cylinder along Y."""
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(d / 2, y1 - y0)


def x_cyl(x0, x1, y, z, d) -> Shape:
    """Cylinder along X."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(d / 2, x1 - x0)


@dataclass
class Part:
    name: str
    shape: Shape
    color: tuple  # RGB 0..1
    group: str


WOOD = (0.86, 0.72, 0.52)
STEEL = (0.35, 0.35, 0.38)
MOTOR = (0.15, 0.15, 0.17)
PRINTED = (0.95, 0.45, 0.10)
PAPER = (0.97, 0.97, 0.94)
INKS = [(0.0, 0.68, 0.94), (0.93, 0.0, 0.55), (1.0, 0.90, 0.0), (0.1, 0.1, 0.1)]
PCB = (0.1, 0.45, 0.2)


@dataclass(frozen=True)
class Layout:
    """Key positions, so tests/other modules can reason about the geometry."""
    xl: float          # left side plate, outer (left) face
    xr: float          # right side plate, inner face
    y_nozzle: float
    y_rod: float       # carriage rods' center line
    y_grit: float
    x_page0: float     # left edge of the paper
    head0_min: float   # head 0 nozzle X range
    head0_max: float


def compute_layout() -> Layout:
    xl = P.NEMA17_LEN + 5
    xr = xl + P.SIDE_PLATE_T + D.plate_span
    y_nozzle = 120.0
    y_rod = y_nozzle + C.geometry().y_rod
    # Feed roller sits under the carriage's lower rod (like consumer inkjets): the lower bearing housing
    # passes over the pinch rollers.
    y_grit = y_rod
    carriage_min = xl + P.SIDE_PLATE_T + P.CARRIAGE_CLEARANCE
    head0_min = carriage_min - C.geometry().x0
    x_page0 = head0_min + P.ACCEL_MARGIN
    head0_max = head0_min + D.x_travel
    return Layout(xl, xr, y_nozzle, y_rod, y_grit, x_page0, head0_min, head0_max)


def build(carriage_at: float = 0.5, cutter_at: float = 0.0) -> list[Part]:
    """carriage_at: 0 = far left, 1 = parked over the service station.
    cutter_at: 0 = parked left of the paper, 1 = past the right edge (end of a cut)."""
    L = compute_layout()
    W, Dp, H = D.frame_w, D.frame_d, D.frame_h
    parts: list[Part] = []
    add = lambda name, shape, color, group: parts.append(Part(name, shape, color, group))

    # --- Gantry geometry (everything hangs off the carriage's local frame) ----------------------
    g = C.geometry()
    nozzle_z = P.PAPER_Z + P.HEAD_GAP
    T = P.SIDE_PLATE_T
    xi0, xi1 = L.xl + T, L.xr  # side plate inner faces
    belt_z, belt_y0 = nozzle_z + g.z_belt, L.y_nozzle + g.y_belt
    belt_y1 = belt_y0 + P.GT2_PULLEY_PD          # back run, behind the carriage
    x_pulley = L.xl - P.NEMA17 / 2               # X motor outside the left plate, shaft up
    x_idler = L.xr + T + 12

    # Auto cutter: cut line in front of the exit roller; shuttle runs under a 2020 cross member.
    pz = P.PAPER_Z
    y_exit = L.y_nozzle - P.PLATEN_LEN_Y / 2 - 20
    y_cut = y_exit - P.CUT_BEHIND_EXIT               # front (downstream) face of the fixed blade
    sh_y0, sh_y1 = y_cut - 22, y_cut - 1             # shuttle body, in front of the blade plane
    sh_z0, sh_z1 = pz + 5, pz + 40
    cbelt_z = pz + 30
    crod_y = (sh_y0 + sh_y1) / 2
    crod_z = (pz + 26, pz + 26 + P.CUTTER_ROD_SPACING)
    sh_z1 = crod_z[1] + P.LM8UU_D / 2 + 3
    cbelt_y0 = sh_y0 - 3                             # run clamped to the shuttle's front face
    cbelt_y1 = cbelt_y0 - P.GT2_PULLEY_PD
    xc_pulley = L.xl - P.NEMA14 / 2
    xc_idler = L.xr + T + 12
    cut_half_w = P.CUTTER_SHUTTLE_W / 2
    xs_min = xi0 + cut_half_w + 2
    xs_max = L.x_page0 + P.PAPER_WIDTH + P.CUTTER_BLADE_D / 2 + P.CUTTER_OVERRUN
    assert xs_max + cut_half_w < xi1, "cutter can't finish the cut inside the side plates"
    assert xs_min + P.CUTTER_BLADE_D / 2 < L.x_page0, "parked cutter blade overlaps the paper"

    # --- Plywood frame: laminated side plates (the datum), base, walls ----------------------------
    feats = panels.PlateFeatures(
        rods=[(L.y_rod, nozzle_z + g.z_rod_lo), (L.y_rod, nozzle_z + g.z_rod_hi),
              (crod_y, crod_z[0]), (crod_y, crod_z[1])],
        slots=[(belt_y0 - 4, belt_z - P.GT2_W / 2 - 3, belt_y1 + 4, belt_z + P.GT2_W / 2 + 3),
               (cbelt_y1 - 4, cbelt_z - P.GT2_W / 2 - 3, cbelt_y0 + 4, cbelt_z + P.GT2_W / 2 + 3)],
        holes=[(L.y_grit, pz - P.GRIT_D / 2, P.GRIT_D + 8)],     # printed bearing carrier bolts over this
    )
    for p in panels.frame(L.xl, L.xr, feats):
        add(p.name, p.shape, WOOD, p.group)

    # --- Gantry: two 8 mm rods through both side plates ----------------------------------------
    rod_x0 = (xi0 + xi1 - D.rod_len) / 2
    for name, z in (("X rod lower", g.z_rod_lo), ("X rod upper", g.z_rod_hi)):
        add(name, x_cyl(rod_x0, rod_x0 + D.rod_len, L.y_rod, nozzle_z + z, P.ROD_D), STEEL, "gantry")
    add("X motor", box(x_pulley - P.NEMA17 / 2, (belt_y0 + belt_y1) / 2 - P.NEMA17 / 2, belt_z - 12 - P.NEMA17_LEN,
                       x_pulley + P.NEMA17 / 2, (belt_y0 + belt_y1) / 2 + P.NEMA17 / 2, belt_z - 12), MOTOR, "motors")
    for name, x in (("X motor pulley", x_pulley), ("X idler", x_idler)):
        add(name, z_cyl(x, (belt_y0 + belt_y1) / 2, belt_z - 5, belt_z + 5, P.GT2_PULLEY_PD), STEEL, "gantry")
    for name, y in (("belt front run", belt_y0), ("belt back run", belt_y1)):
        add(name, box(x_pulley, y - P.GT2_T / 2, belt_z - P.GT2_W / 2, x_idler, y + P.GT2_T / 2, belt_z + P.GT2_W / 2),
            MOTOR, "gantry")
    strip_z, strip_y = nozzle_z + g.z_strip, L.y_nozzle + g.y_strip
    add("encoder strip", box(xi0, strip_y - 0.1, strip_z - P.ENCODER_STRIP_H / 2, xi1, strip_y + 0.1,
                             strip_z + P.ENCODER_STRIP_H / 2), (0.2, 0.2, 0.25), "gantry")

    # --- Carriage --------------------------------------------------------------------------------
    head0 = L.head0_min + carriage_at * (L.head0_max - L.head0_min)
    place = lambda s: Pos(head0, L.y_nozzle, nozzle_z) * s
    add("carriage tray", place(C.tray(g)), PRINTED, "carriage")
    add("carriage back plate", place(C.back_plate(g)), (0.85, 0.35, 0.05), "carriage")
    xc = head0 + (g.x0 + g.x1) / 2
    for i, (bx, bz) in enumerate(((head0 + g.x0 + P.LM8UU_L / 2, g.z_rod_hi), (head0 + g.x1 - P.LM8UU_L / 2, g.z_rod_hi),
                                  (xc, g.z_rod_lo))):
        b = x_cyl(bx - P.LM8UU_L / 2, bx + P.LM8UU_L / 2, L.y_rod, nozzle_z + bz, P.LM8UU_D)
        b -= x_cyl(bx - P.LM8UU_L / 2 - 1, bx + P.LM8UU_L / 2 + 1, L.y_rod, nozzle_z + bz, P.ROD_D)
        add(f"LM8UU carriage {i}", b, STEEL, "carriage")
    for i in range(P.N_HEADS):
        hx = head0 + i * P.HEAD_PITCH
        add(f"cartridge {'CMYK'[i]}", box(hx - P.CART_W / 2, L.y_nozzle - P.CART_D / 2, nozzle_z,
                                         hx + P.CART_W / 2, L.y_nozzle + P.CART_D / 2, nozzle_z + P.CART_H),
            INKS[i], "carriage")
    # Contact PCB (passive) stands upright on the back plate's front face, above the cartridges' grip zone.
    add("carriage contact PCB", box(head0 + g.x0, L.y_nozzle + g.y_split - 1.6, nozzle_z + P.CART_H + 1,
                              head0 + g.x1, L.y_nozzle + g.y_split, nozzle_z + g.z_top), PCB, "electronics")

    # --- Paper path ------------------------------------------------------------------------------
    add("platen", box(L.x_page0 - 10, L.y_nozzle - P.PLATEN_LEN_Y / 2, pz - 8, L.x_page0 + P.PAPER_WIDTH + 10,
                      min(L.y_nozzle + P.PLATEN_LEN_Y / 2, L.y_grit - P.GRIT_D / 2 - 1), pz), PRINTED, "paper")
    add("grit roller", x_cyl(xi0 - T - 3, xi1 + T + 3, L.y_grit, pz - P.GRIT_D / 2, P.GRIT_D), STEEL, "paper")
    for i in range(3):
        px = L.x_page0 + 15 + i * (P.PAPER_WIDTH - 30) / 2
        add(f"pinch roller {i}", x_cyl(px - 6, px + 6, L.y_grit, pz + P.PAPER_T + P.PINCH_D / 2, P.PINCH_D), STEEL, "paper")
    add("exit roller", x_cyl(xi0, xi1, y_exit, pz - 6, 12), (0.25, 0.25, 0.25), "paper")
    add("feed motor", box(xi1 + T, L.y_grit - P.NEMA17 / 2, 40, xi1 + T + P.NEMA17_LEN, L.y_grit + P.NEMA17 / 2,
                          40 + P.NEMA17), MOTOR, "motors")
    # A full roll's top sits below the paper plane; paper peels off the top and rises onto the entry guide.
    y_roll, z_roll = panels.y_back_wall() - 10 - P.ROLL_OD / 2, pz - P.ROLL_TOP_DROP - P.ROLL_OD / 2
    assert z_roll - P.ROLL_OD / 2 > panels.Z_BASE + P.SHEET_T + 1, "roll hits the base: raise PAPER_Z or shrink ROLL_OD"
    add("paper roll", x_cyl(L.x_page0, L.x_page0 + P.PAPER_WIDTH, y_roll, z_roll, P.ROLL_OD), PAPER, "paper")
    # Spindle drops into printed cradles screwed to the plates' inner faces (no slot through the datum plates).
    add("roll spindle", x_cyl(xi0 + 12, xi1 - 12, y_roll, z_roll, 12), STEEL, "paper")
    for name, x0 in (("roll cradle left", xi0), ("roll cradle right", xi1 - 12)):
        add(name, box(x0, y_roll - 12, z_roll - 14, x0 + 12, y_roll + 12, z_roll - 6), PRINTED, "paper")
    add("entry guide", box(L.x_page0 - 5, L.y_grit + 15, pz - 3, L.x_page0 + P.PAPER_WIDTH + 5, y_roll - P.ROLL_OD / 2 + 10, pz - 1),
        PRINTED, "paper")
    add("paper sheet", box(L.x_page0, y_exit - 40, pz, L.x_page0 + P.PAPER_WIDTH, y_roll, pz + P.PAPER_T), PAPER, "paper")

    # --- Auto cutter -----------------------------------------------------------------------------------
    # The disc's back face rubs the fixed blade's front face (scissor action); its edge dips below the
    # paper plane. After a cut the grit roller back-feeds the paper so the next page starts at the nozzles.
    add("cutter fixed blade", box(xi0, y_cut, pz - P.FIXED_BLADE_H, xi1, y_cut + P.FIXED_BLADE_T, pz), STEEL, "cutter")
    for name, z in (("cutter rod lower", crod_z[0]), ("cutter rod upper", crod_z[1])):
        add(name, x_cyl(rod_x0, rod_x0 + D.rod_len, crod_y, z, P.ROD_D), STEEL, "cutter")
    xs = xs_min + cutter_at * (xs_max - xs_min)
    shuttle = box(xs - P.CUTTER_SHUTTLE_W / 2, sh_y0, sh_z0, xs + P.CUTTER_SHUTTLE_W / 2, sh_y1, sh_z1)
    for z in crod_z:   # LM8UU bores
        shuttle -= x_cyl(xs - P.CUTTER_SHUTTLE_W / 2 - 1, xs + P.CUTTER_SHUTTLE_W / 2 + 1, crod_y, z, P.LM8UU_D)
    add("cutter shuttle", shuttle, PRINTED, "cutter")
    for i, z in enumerate(crod_z):
        b = x_cyl(xs - P.LM8UU_L / 2, xs + P.LM8UU_L / 2, crod_y, z, P.LM8UU_D)
        b -= x_cyl(xs - P.LM8UU_L / 2 - 1, xs + P.LM8UU_L / 2 + 1, crod_y, z, P.ROD_D)
        add(f"LM8UU cutter {i}", b, STEEL, "cutter")
    r = P.CUTTER_BLADE_D / 2
    add("cutter blade", y_cyl(xs, y_cut - P.CUTTER_BLADE_T, y_cut, pz - P.CUTTER_OVERLAP + r, P.CUTTER_BLADE_D),
        (0.85, 0.87, 0.9), "cutter")
    cy_mid = (cbelt_y0 + cbelt_y1) / 2
    add("cutter motor (NEMA14)", box(xc_pulley - P.NEMA14 / 2, cy_mid - P.NEMA14 / 2, cbelt_z - 12 - P.NEMA14_LEN,
                                     xc_pulley + P.NEMA14 / 2, cy_mid + P.NEMA14 / 2, cbelt_z - 12), MOTOR, "motors")
    for name, x in (("cutter pulley", xc_pulley), ("cutter idler", xc_idler)):
        add(name, z_cyl(x, cy_mid, cbelt_z - 5, cbelt_z + 5, P.GT2_PULLEY_PD), STEEL, "cutter")
    for name, y in (("cutter belt front run", cbelt_y1), ("cutter belt rear run", cbelt_y0)):
        add(name, box(xc_pulley, y - P.GT2_T / 2, cbelt_z - P.GT2_W / 2, xc_idler, y + P.GT2_T / 2,
                      cbelt_z + P.GT2_W / 2), MOTOR, "cutter")

    # --- Service station: caps under the heads at the park position ---------------------------------
    s0 = L.head0_max - P.CART_W / 2 - 3
    add("service station", box(s0, L.y_nozzle - P.CART_D / 2 - 5, pz - 30, s0 + D.head_spread + P.CART_W + 6,
                               L.y_nozzle + P.CART_D / 2 + 5, nozzle_z - 0.5), (0.3, 0.3, 0.3), "service")

    # --- Electronics bay -----------------------------------------------------------------------------
    zb = panels.Z_BASE + P.SHEET_T
    add("control board", box(xi0 + 20, 30, zb + 6, xi0 + 180, 130, zb + 7.6), PCB, "electronics")
    return parts


def assembly(parts: list[Part]) -> Compound:
    children = []
    for p in parts:
        s = p.shape
        s.label = p.name
        s.color = Color(*p.color)
        children.append(s)
    return Compound(label="inkframe layout", children=children)

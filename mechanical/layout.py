# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Whole-machine layout model: every subsystem as a simple envelope, positioned from params.py.

This is for checking clearances, sizing the frame and producing the extrusion cut list. It isn't
for manufacturing. Detailed parts (carriage.py, paper_path.py, ...) replace these envelopes one by one.
"""
from dataclasses import dataclass

from build123d import Align, Box, Color, Compound, Cylinder, Pos, Rot, Shape

import carriage as C
import params as P

D = P.D
E = P.EXTRUSION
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


ALU = (0.72, 0.74, 0.78)
PLATE = (0.55, 0.60, 0.68)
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
    y_beam: float      # front face of the 2040 beam
    y_grit: float
    x_page0: float     # left edge of the paper
    head0_min: float   # head 0 nozzle X range
    head0_max: float


def compute_layout() -> Layout:
    xl = E + P.NEMA17_LEN + 10
    xr = xl + P.SIDE_PLATE_T + D.plate_span
    y_nozzle = 120.0
    y_beam = y_nozzle + C.geometry().y_beam
    # Feed roller sits *under* the beam (like consumer inkjets): as close to the nozzles as the
    # pinch rollers allow without reaching under the carriage.
    y_grit = y_beam + P.PINCH_D / 2 + 1
    carriage_min = xl + P.SIDE_PLATE_T + P.CARRIAGE_CLEARANCE
    head0_min = carriage_min - C.geometry().x0
    x_page0 = head0_min + P.ACCEL_MARGIN
    head0_max = head0_min + D.x_travel
    return Layout(xl, xr, y_nozzle, y_beam, y_grit, x_page0, head0_min, head0_max)


def build(carriage_at: float = 0.5, cutter_at: float = 0.0) -> list[Part]:
    """carriage_at: 0 = far left, 1 = parked over the service station.
    cutter_at: 0 = parked left of the paper, 1 = past the right edge (end of a cut)."""
    L = compute_layout()
    W, Dp, H = D.frame_w, D.frame_d, D.frame_h
    parts: list[Part] = []
    add = lambda name, shape, color, group: parts.append(Part(name, shape, color, group))

    # --- Frame: 2020 box ---------------------------------------------------------------------
    for zname, z in (("bottom", 0), ("top", H - E)):
        add(f"frame X {zname} front", box(0, 0, z, W, E, z + E), ALU, "frame")
        add(f"frame X {zname} back", box(0, Dp - E, z, W, Dp, z + E), ALU, "frame")
        add(f"frame Y {zname} left", box(0, E, z, E, Dp - E, z + E), ALU, "frame")
        add(f"frame Y {zname} right", box(W - E, E, z, W, Dp - E, z + E), ALU, "frame")
    for xn, x in (("left", 0), ("right", W - E)):
        for yn, y in (("front", 0), ("back", Dp - E)):
            add(f"frame post {xn} {yn}", box(x, y, E, x + E, y + E, H - E), ALU, "frame")

    # --- Gantry geometry (everything hangs off the carriage's local frame) ----------------------
    g = C.geometry()
    nozzle_z = P.PAPER_Z + P.HEAD_GAP
    T = P.SIDE_PLATE_T
    xi0, xi1 = L.xl + T, L.xr  # side plate inner faces
    belt_z, belt_y0 = nozzle_z + g.z_belt, L.y_nozzle + g.y_belt
    belt_y1 = belt_y0 + P.GT2_PULLEY_PD          # back run, above the beam
    x_pulley = L.xl - P.NEMA17 / 2               # X motor outside the left plate, shaft up
    x_idler = L.xr + T + 12

    # Auto cutter: cut line in front of the exit roller; shuttle runs under a 2020 cross member.
    pz = P.PAPER_Z
    y_exit = L.y_nozzle - P.PLATEN_LEN_Y / 2 - 20
    y_cut = y_exit - P.CUT_BEHIND_EXIT               # front (downstream) face of the fixed blade
    sh_y0, sh_y1 = y_cut - 22, y_cut - 1             # shuttle body, in front of the blade plane
    sh_z0, sh_z1 = pz + 5, pz + 40
    cbelt_z = pz + 30
    cbelt_y0 = sh_y0 - 3                             # run clamped to the shuttle's front face
    cbelt_y1 = cbelt_y0 - P.GT2_PULLEY_PD
    xc_pulley = L.xl - P.NEMA14 / 2
    xc_idler = L.xr + T + 12
    cut_half_w = max(P.CUTTER_SHUTTLE_W, P.MGN9H_BLOCK_L) / 2
    xs_min = xi0 + cut_half_w + 2
    xs_max = L.x_page0 + P.PAPER_WIDTH + P.CUTTER_BLADE_D / 2 + P.CUTTER_OVERRUN
    assert xs_max + cut_half_w < xi1, "cutter can't finish the cut inside the side plates"
    assert xs_min + P.CUTTER_BLADE_D / 2 < L.x_page0, "parked cutter blade overlaps the paper"

    # --- Side plates: precision datum for beam, grit roller, platen ----------------------------
    # Slots let the belt loop pass through to the motor/idler outside the plates.
    def slots(x0):
        x_belt = box(x0 - 1, belt_y0 - 4, belt_z - P.GT2_W / 2 - 3, x0 + T + 1, belt_y1 + 4, belt_z + P.GT2_W / 2 + 3)
        c_belt = box(x0 - 1, cbelt_y1 - 4, cbelt_z - P.GT2_W / 2 - 3, x0 + T + 1, cbelt_y0 + 4, cbelt_z + P.GT2_W / 2 + 3)
        return x_belt + c_belt
    add("side plate left", box(L.xl, 0, E, L.xl + T, Dp, H - E) - slots(L.xl), PLATE, "plates")
    add("side plate right", box(L.xr, 0, E, L.xr + T, Dp, H - E) - slots(L.xr), PLATE, "plates")

    # --- Gantry --------------------------------------------------------------------------------
    beam_z0, rail_zc = nozzle_z + g.z_beam0, nozzle_z + g.z_rail
    add("gantry beam 2040", box(xi0, L.y_beam, beam_z0, xi1, L.y_beam + P.BEAM_D, beam_z0 + P.BEAM_H), ALU, "gantry")
    rail_x0 = (xi0 + xi1 - D.rail_len) / 2
    add("MGN12 rail", box(rail_x0, L.y_beam - P.MGN12_RAIL_H, rail_zc - 6, rail_x0 + D.rail_len, L.y_beam, rail_zc + 6),
        STEEL, "gantry")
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
    add("MGN12H block", box(xc - P.MGN12H_BLOCK_L / 2, L.y_nozzle + g.y_block, rail_zc - P.MGN12H_BLOCK_W / 2,
                            xc + P.MGN12H_BLOCK_L / 2, L.y_beam - P.MGN12_RAIL_H / 2, rail_zc + P.MGN12H_BLOCK_W / 2),
        STEEL, "carriage")
    for i in range(P.N_HEADS):
        hx = head0 + i * P.HEAD_PITCH
        add(f"cartridge {'CMYK'[i]}", box(hx - P.CART_W / 2, L.y_nozzle - P.CART_D / 2, nozzle_z,
                                         hx + P.CART_W / 2, L.y_nozzle + P.CART_D / 2, nozzle_z + P.CART_H),
            INKS[i], "carriage")
    # Carriage board stands upright on the back plate's front face, above the cartridges' grip zone.
    add("carriage board", box(head0 + g.x0, L.y_nozzle + g.y_split - 1.6, nozzle_z + P.CART_H + 1,
                              head0 + g.x1, L.y_nozzle + g.y_split, nozzle_z + g.z_top), PCB, "electronics")

    # --- Paper path ------------------------------------------------------------------------------
    add("platen", box(L.x_page0 - 10, L.y_nozzle - P.PLATEN_LEN_Y / 2, pz - 8, L.x_page0 + P.PAPER_WIDTH + 10,
                      L.y_nozzle + P.PLATEN_LEN_Y / 2, pz), PRINTED, "paper")
    add("grit roller", x_cyl(xi0 - T, xi1 + T, L.y_grit, pz - P.GRIT_D / 2, P.GRIT_D), STEEL, "paper")
    for i in range(3):
        px = L.x_page0 + 15 + i * (P.PAPER_WIDTH - 30) / 2
        add(f"pinch roller {i}", x_cyl(px - 6, px + 6, L.y_grit, pz + P.PAPER_T + P.PINCH_D / 2, P.PINCH_D), STEEL, "paper")
    add("exit roller", x_cyl(xi0, xi1, y_exit, pz - 6, 12), (0.25, 0.25, 0.25), "paper")
    add("feed motor", box(xi1 + T, L.y_grit - P.NEMA17 / 2, 40, xi1 + T + P.NEMA17_LEN, L.y_grit + P.NEMA17 / 2,
                          40 + P.NEMA17), MOTOR, "motors")
    # A full roll's top sits below the paper plane; paper peels off the top and rises onto the entry guide.
    y_roll, z_roll = Dp - E - 15 - P.ROLL_OD / 2, pz - P.ROLL_TOP_DROP - P.ROLL_OD / 2
    assert z_roll - P.ROLL_OD / 2 > E, "roll hits the bottom frame: raise PAPER_Z or shrink ROLL_OD"
    add("paper roll", x_cyl(L.x_page0, L.x_page0 + P.PAPER_WIDTH, y_roll, z_roll, P.ROLL_OD), PAPER, "paper")
    add("roll spindle", x_cyl(xi0 - T, xi1 + T, y_roll, z_roll, 12), STEEL, "paper")
    add("entry guide", box(L.x_page0 - 5, L.y_grit + 15, pz - 3, L.x_page0 + P.PAPER_WIDTH + 5, y_roll - P.ROLL_OD / 2 + 10, pz - 1),
        PRINTED, "paper")
    add("paper sheet", box(L.x_page0, y_exit - 40, pz, L.x_page0 + P.PAPER_WIDTH, y_roll, pz + P.PAPER_T), PAPER, "paper")

    # --- Auto cutter -----------------------------------------------------------------------------------
    # The disc's back face rubs the fixed blade's front face (scissor action); its edge dips below the
    # paper plane. After a cut the grit roller back-feeds the paper so the next page starts at the nozzles.
    add("cutter fixed blade", box(xi0, y_cut, pz - P.FIXED_BLADE_H, xi1, y_cut + P.FIXED_BLADE_T, pz), STEEL, "cutter")
    add("cutter beam 2020", box(xi0, sh_y0 + 0.5, sh_z1 + P.MGN9_TOTAL_H, xi1, sh_y0 + 0.5 + E,
                                sh_z1 + P.MGN9_TOTAL_H + E), ALU, "cutter")
    ry = sh_y0 + 0.5 + E / 2
    add("cutter MGN9 rail", box(xi0 + 5, ry - P.MGN9_RAIL_W / 2, sh_z1 + P.MGN9_TOTAL_H - P.MGN9_RAIL_H,
                                xi1 - 5, ry + P.MGN9_RAIL_W / 2, sh_z1 + P.MGN9_TOTAL_H), STEEL, "cutter")
    xs = xs_min + cutter_at * (xs_max - xs_min)
    add("cutter MGN9H block", box(xs - P.MGN9H_BLOCK_L / 2, ry - 10, sh_z1, xs + P.MGN9H_BLOCK_L / 2, ry + 10,
                                  sh_z1 + P.MGN9_TOTAL_H - P.MGN9_RAIL_H), STEEL, "cutter")
    add("cutter shuttle", box(xs - P.CUTTER_SHUTTLE_W / 2, sh_y0, sh_z0, xs + P.CUTTER_SHUTTLE_W / 2, sh_y1, sh_z1),
        PRINTED, "cutter")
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
    add("main board", box(xi0 + 20, E + 10, E + 2, xi0 + 120, E + 90, E + 3.6), PCB, "electronics")
    return parts


def assembly(parts: list[Part]) -> Compound:
    children = []
    for p in parts:
        s = p.shape
        s.label = p.name
        s.color = Color(*p.color)
        children.append(s)
    return Compound(label="inkframe layout", children=children)

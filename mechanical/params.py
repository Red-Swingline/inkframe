# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Every key dimension of the machine, in mm. Change values here; everything else derives from them.

Coordinates: X = left→right (carriage travel), Y = front→back, Z = up.
Paper enters from the roll at the back and travels toward the front (−Y).
Origin is the front-left-bottom outer corner of the frame.

Values marked MEASURE are placeholders until someone puts calipers on the real part.
"""
from dataclasses import dataclass
from math import ceil

# --- Stock parts -----------------------------------------------------------------------------
EXTRUSION = 20.0                 # 2020 frame
BEAM_H, BEAM_D = 40.0, 20.0      # 2040 gantry beam, 40 tall × 20 deep
NEMA17 = 42.3                    # motor body square
NEMA17_LEN = 40.0
MGN12_RAIL_W, MGN12_RAIL_H = 12.0, 8.0
MGN12H_BLOCK_L, MGN12H_BLOCK_W, MGN12_TOTAL_H = 45.4, 27.0, 13.0
RAIL_STOCK_LENGTHS = [250, 300, 350, 400, 450, 500, 550, 600]
SIDE_PLATE_T = 5.0               # laser-cut aluminium; the paper-path datum

# --- Media -----------------------------------------------------------------------------------
PAPER_WIDTH = 216.0              # Letter / 8.5" roll; A4 (210) fits
ROLL_OD = 100.0
ROLL_CORE_ID = 50.8              # 2" core, common for 8.5" plotter/thermal rolls
ROLL_TOP_DROP = 8.0              # full roll's top sits this far below the paper plane
PAPER_T = 0.2

# --- Heads (HP45) ----------------------------------------------------------------------------
N_HEADS = 4
# Pitch is a whole number of 600 dpi dots so head offsets stay exact in the swath planner.
HEAD_PITCH_DOTS = 624            # must match PlanConfig::hp45_cmyk() in crates/raster
HEAD_PITCH = HEAD_PITCH_DOTS * 25.4 / 600   # 26.42 mm
# HP's package spec is ~26 mm thick, so the bare body is probably 22–23 mm. Everything else is a guess.
CART_W, CART_D, CART_H = 22.5, 44.0, 60.0   # MEASURE: HP45 body envelope (X, Y, Z)
CART_WALL = 2.2                  # printed wall between cartridges
CART_CLEAR = 0.5                 # pocket clearance per side: generic/remanufactured bodies vary; a spring
                                 # latch pushes each cartridge onto the datums, so the pocket never has to be tight
SHOULDER_Z = 6.0                 # MEASURE: nozzle plate → body shoulder that rests on the carriage lips
CART_TOP_PROUD = 10.0            # cartridge sticks out above the tray, to grip for removal
HEAD_GAP = 1.5                   # nozzle plate to paper

# --- Carriage (two printed parts: cartridge tray + back plate) ---------------------------------
CARRIAGE_END_WALL = 8.0          # wide enough for M3 heat-set inserts (tray → back plate screws)
CARRIAGE_FRONT_WALL = 3.0
TRAY_LIP = 2.0                   # front/back lips the cartridge shoulders sit on
TRAY_FLOOR = 3.0
BACK_PLATE_T = 7.0
MGN12H_HOLES = 20.0              # M3 square pattern on the block
GT2_W, GT2_T = 6.0, 1.4
GT2_PULLEY_PD = 12.73            # 20T
BELT_ABOVE_BEAM = 2.0            # belt bottom edge above the beam top
ENCODER_STRIP_H = 6.0

# --- Auto cutter: rotary disc shearing against a fixed steel edge, on its own small axis ---------
CUT_BEHIND_EXIT = 18.0           # exit roller → cut line (exit roller holds the paper during the cut)
CUTTER_BLADE_D = 28.0            # standard 28 mm rotary-cutter replacement blade
CUTTER_BLADE_T = 0.3
CUTTER_OVERLAP = 1.0             # blade edge dips this far below the fixed edge's top
FIXED_BLADE_T, FIXED_BLADE_H = 3.0, 15.0   # ground steel strip
CUTTER_SHUTTLE_W = 30.0
CUTTER_OVERRUN = 5.0             # past the paper edge, so the cut always finishes
MGN9_RAIL_W, MGN9_RAIL_H, MGN9_TOTAL_H, MGN9H_BLOCK_L = 9.0, 6.5, 10.0, 39.9
NEMA14 = 35.2
NEMA14_LEN = 34.0

# --- Motion margins --------------------------------------------------------------------------
ACCEL_MARGIN = 20.0              # carriage run-up beyond the page edge on each side
PARK_GAP = 12.0                  # page edge → first cap of the service station
CARRIAGE_CLEARANCE = 15.0        # carriage envelope → side plate

# --- Paper path ------------------------------------------------------------------------------
PAPER_Z = 130.0                  # height of the paper plane
GRIT_D = 20.0                    # MEASURE: vinyl-cutter grit shaft diameter
PINCH_D = 12.0
PINCH_ARM_CLEAR = 4.0            # pinch arm material between roller and beam underside
PLATEN_LEN_Y = 60.0


@dataclass(frozen=True)
class Derived:
    head_spread: float           # nozzle column of head 0 → head N-1
    carriage_w: float
    x_travel: float
    rail_len: float
    plate_span: float            # inner face to inner face of the side plates
    frame_w: float
    frame_d: float
    frame_h: float


def derive() -> Derived:
    head_spread = (N_HEADS - 1) * HEAD_PITCH
    assert CART_W + 2 * CART_CLEAR + CART_WALL <= HEAD_PITCH, "cartridges don't fit: raise HEAD_PITCH_DOTS (and PlanConfig)"
    carriage_w = head_spread + CART_W + 2 * CART_CLEAR + 2 * CARRIAGE_END_WALL
    # Head 0 must cover the full page width (plus run-up) and also reach the parking caps.
    x_travel = PAPER_WIDTH + 2 * ACCEL_MARGIN + PARK_GAP
    need = x_travel + MGN12H_BLOCK_L
    rail_len = next(l for l in RAIL_STOCK_LENGTHS if l >= need)
    plate_span = x_travel + carriage_w + 2 * CARRIAGE_CLEARANCE
    # Motors sit outside the side plates but inside the frame.
    frame_w = plate_span + 2 * (SIDE_PLATE_T + NEMA17_LEN + 10) + 2 * EXTRUSION
    frame_d = 340.0
    frame_h = 230.0
    return Derived(head_spread, carriage_w, x_travel, rail_len, plate_span, ceil(frame_w), frame_d, frame_h)


D = derive()

if __name__ == "__main__":
    for k, v in D.__dict__.items():
        print(f"{k:>14}: {v:7.1f}")

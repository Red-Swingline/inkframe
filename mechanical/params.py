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

# --- Frame: laser-cut plywood (Falcon 10W: 400 × 415 mm bed, one pass through ~3 mm ply) --------
SHEET_T = 2.7                    # MEASURE: actual plywood thickness (nominal 3 mm Baltic birch)
SLOT_W = round(SHEET_T - 0.05, 2)          # MEASURE with the test coupon: drawn slot width for a snug tab
SIDE_LAYERS = 3                  # side plates are 3 sheets glued (dowel-aligned): stiff, flat datum
SIDE_PLATE_T = SHEET_T * SIDE_LAYERS
SHEET_MAX = (300.0, 395.0)       # largest part: fits a 12×20" sheet (305×508) inside the 400×415 bed
FRAME_D = 340.0                  # side plate depth (Y)
FRAME_H = 235.0                  # side plate height (Z): rods, belt and encoder strip all anchor in the plates
FRONT_WALL_H = 100.0             # front wall stays below the cutter / paper exit
TAB_LEN = 30.0                   # through-tabs into the side plates
DOWEL_D = 3.0                    # alignment pins for laminations (3 mm dowel or M3 screw)

# --- Motion: 8 mm steel rods + LM8UU, like consumer inkjets (no linear rails) -------------------
ROD_D = 8.0
ROD_HOLE = 7.8                   # MEASURE with the test coupon: laser hole for a snug rod fit
ROD_STOCK_LENGTHS = [400, 450, 500]
LM8UU_D, LM8UU_L = 15.0, 24.0
ROD_SPACING = 40.0               # carriage: upper rod above lower rod (resists the cartridges' tipping moment)
NEMA17 = 42.3                    # motor body square
NEMA17_LEN = 40.0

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
BEARING_WALL = 2.5               # printed housing wall around an LM8UU
GT2_W, GT2_T = 6.0, 1.4
GT2_PULLEY_PD = 12.73            # 20T
BELT_ABOVE_ROD = 3.0             # belt bottom edge above the upper bearing housing
ENCODER_STRIP_H = 6.0

# --- Auto cutter: rotary disc shearing against a fixed steel edge, on its own small axis ---------
CUT_BEHIND_EXIT = 18.0           # exit roller → cut line (exit roller holds the paper during the cut)
CUTTER_BLADE_D = 28.0            # standard 28 mm rotary-cutter replacement blade
CUTTER_BLADE_T = 0.3
CUTTER_OVERLAP = 1.0             # blade edge dips this far below the fixed edge's top
FIXED_BLADE_T, FIXED_BLADE_H = 3.0, 15.0   # ground steel strip
CUTTER_SHUTTLE_W = 30.0
CUTTER_OVERRUN = 5.0             # past the paper edge, so the cut always finishes
CUTTER_ROD_SPACING = 20.0        # cutter shuttle: two 8 mm rods, stacked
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
PINCH_ARM_CLEAR = 4.0            # pinch arm material between roller and the carriage's lower bearing
PLATEN_LEN_Y = 60.0


@dataclass(frozen=True)
class Derived:
    head_spread: float           # nozzle column of head 0 → head N-1
    carriage_w: float
    x_travel: float
    rod_len: float               # cut length: flush with both plates' outer faces
    rod_stock: float             # length to buy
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
    plate_span = x_travel + carriage_w + 2 * CARRIAGE_CLEARANCE
    # Rods pass through both side plates and end flush with their outer faces; cut from stock.
    rod_len = round(plate_span + 2 * SIDE_PLATE_T, 1)
    rod_stock = next(l for l in ROD_STOCK_LENGTHS if l >= rod_len)
    # Motors hang on the outside of the side plates.
    frame_w = plate_span + 2 * (SIDE_PLATE_T + NEMA17_LEN + 5)
    return Derived(head_spread, carriage_w, x_travel, rod_len, rod_stock, plate_span, ceil(frame_w), FRAME_D, FRAME_H)


D = derive()

if __name__ == "__main__":
    for k, v in D.__dict__.items():
        print(f"{k:>14}: {v:7.1f}")

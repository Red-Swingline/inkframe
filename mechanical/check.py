# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Sanity checks on the layout: part collisions, paper path clearances, and the parts list.

Run:  .venv/bin/python check.py      (exits non-zero on any failure)
"""
import itertools
import sys
from collections import Counter

import params as P
from layout import build, compute_layout

# Pairs that overlap on purpose (assembled into each other). Matched by name prefix.
ALLOWED = {
    ("carriage tray", "cartridge"),        # cartridges seat in the pockets (lips are checked by geometry)
    ("carriage back plate", "carriage tray"),
    ("carriage back plate", "LM8UU carriage"),   # bearings pressed into the housings
    ("X rod", "side plate"),                      # rods pass through the plates
    ("cutter rod", "side plate"),
    ("X rod", "LM8UU carriage"),
    ("cutter rod", "LM8UU cutter"),
    ("cutter shuttle", "LM8UU cutter"),
    ("X motor pulley", "belt"),
    ("X idler", "belt"),
    ("cutter pulley", "cutter belt"),
    ("cutter idler", "cutter belt"),
    ("cutter blade", "paper sheet"),        # that's the cut
    ("cutter shuttle", "cutter belt rear run"),  # belt clamp

    ("roll spindle", "paper roll"),
    ("roll spindle", "roll cradle"),
}


def allowed(a: str, b: str) -> bool:
    return any((a.startswith(x) and b.startswith(y)) or (a.startswith(y) and b.startswith(x)) for x, y in ALLOWED)


def collisions(parts) -> list[str]:
    errs = []
    for a, b in itertools.combinations(parts, 2):
        if allowed(a.name, b.name):
            continue
        ba, bb = a.shape.bounding_box(), b.shape.bounding_box()
        if any(tuple(ba.max)[i] <= tuple(bb.min)[i] or tuple(bb.max)[i] <= tuple(ba.min)[i]
               for i in range(3)):
            continue
        v = (a.shape & b.shape).volume
        if v > 0.5:
            errs.append(f"COLLISION {a.name!r} ∩ {b.name!r}: {v:.0f} mm³")
    return errs


def cut_list(parts) -> Counter:
    """Laser-cut plywood panels and steel rods."""
    c = Counter()
    for p in parts:
        bb = p.shape.bounding_box()
        if p.group in ("frame", "plates"):
            dims = sorted((bb.size.X, bb.size.Y, bb.size.Z))
            kind = p.name.rsplit(" L", 1)[0] if p.group == "plates" else p.name
            c[("plywood", kind, f"{dims[2]:.0f} × {dims[1]:.0f}")] += 1
        elif "rod" in p.name and "spindle" not in p.name:
            c[("8 mm rod", "", f"{bb.size.X:.0f}")] += 1
    return c


def main() -> int:
    L = compute_layout()
    errs = []
    # Check collisions at both ends of travel and in the middle.
    for at, cut in ((0.0, 0.0), (0.5, 1.0), (1.0, 0.5)):
        errs += [f"[carriage@{at} cutter@{cut}] {e}" for e in collisions(build(at, cut))]
    if L.x_page0 + P.PAPER_WIDTH + P.ACCEL_MARGIN > L.head0_max:
        errs.append("head 0 can't reach past the right page edge")
    parts = build()

    print(f"frame        {P.D.frame_w:.0f} W × {P.D.frame_d:.0f} D × {P.D.frame_h:.0f} H mm")
    print(f"x travel     {P.D.x_travel:.0f} mm, rods {P.D.rod_len} mm (from {P.D.rod_stock} mm stock), carriage {P.D.carriage_w:.1f} mm wide")
    print(f"nozzle→grit  {L.y_grit - L.y_nozzle:.0f} mm (paper unsupported by the drive roller beyond this)")
    print("parts:")
    big = 0
    for (kind, name, size), n in sorted(cut_list(parts).items()):
        print(f"  {n:2d} × {kind:9s} {name:22s} {size} mm")
        if kind == "plywood":
            a, b = sorted(float(v) for v in size.split(" × "))
            if a > P.SHEET_MAX[0] or b > P.SHEET_MAX[1]:
                errs.append(f"{name} ({size}) doesn't fit a {P.SHEET_MAX[0]:.0f} × {P.SHEET_MAX[1]:.0f} sheet")
    for e in errs:
        print(e)
    print("OK" if not errs else f"{len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())

# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Laser cut files for the plywood frame, packed onto 12 × 20" sheets (cut inside the 400 × 415 mm bed).

Run:  .venv/bin/python cutfiles.py   → out/cut/sheet_NN.svg (+ .dxf), out/cut/coupon.svg, out/cut/README.txt

Cut the coupon first. It has slots from SHEET_T-0.20 to SHEET_T+0.10 mm and rod holes from 7.6 to 8.1 mm,
each labelled with a hole count (1 hole = narrowest). Set SLOT_W and ROD_HOLE in params.py to the
ones that fit snugly, then regenerate.
"""
from dataclasses import dataclass
from pathlib import Path

from build123d import Axis, ExportDXF, ExportSVG, Face, Plane, Pos, Rectangle, Circle, Rot, Shape, Unit

import panels
import params as P
from layout import compute_layout, build

OUT = Path(__file__).parent / "out" / "cut"
SHEET_W, SHEET_H = P.SHEET_MAX          # usable area of one sheet
GAP = 3.0


@dataclass
class Flat:
    name: str
    face: Face                          # in XY, min corner at the origin
    w: float
    h: float


def flatten(name: str, shape: Shape, thin_axis: int) -> Flat:
    """Largest face normal to the sheet thickness → a 2D face on XY at the origin."""
    axis = (Axis.X, Axis.Y, Axis.Z)[thin_axis]
    face = max(shape.faces().filter_by(axis), key=lambda f: f.area)
    flat = Plane(face).to_local_coords(face)
    bb = flat.bounding_box()
    flat = Pos(-bb.min.X, -bb.min.Y) * flat
    return Flat(name, flat, bb.size.X, bb.size.Y)


def frame_flats() -> list[Flat]:
    L = compute_layout()
    # Rebuild the frame with fit=True: slots at SLOT_W, rod holes at ROD_HOLE.
    parts = panels.frame(L.xl, L.xr, _features(), fit=True)
    return [flatten(p.name, p.shape, p.thin_axis) for p in parts]


def _features() -> panels.PlateFeatures:
    """The plate features exactly as layout.build() computes them."""
    captured = {}
    orig = panels.frame

    def spy(xl, xr, feats, fit=False):
        captured["f"] = feats
        return orig(xl, xr, feats, fit)

    panels.frame = spy
    try:
        build()
    finally:
        panels.frame = orig
    return captured["f"]


def coupon() -> Flat:
    """Fit-test strip: slot widths and rod hole sizes. Count the small marker holes to read the size."""
    w, h = 150.0, 40.0
    f = Rectangle(w, h, align=None)
    f = Pos(w / 2, h / 2) * f
    slots = [round(P.SHEET_T - 0.20 + 0.05 * i, 2) for i in range(7)]
    for i, sw in enumerate(slots):
        x = 10 + i * 12
        f -= Pos(x, 30) * Rectangle(sw, 15)
        for k in range(i + 1):                      # marker: i+1 tiny holes under the slot
            f -= Pos(x - 3 + (k % 4) * 2, 18 - (k // 4) * 2) * Circle(0.4)
    rods = [7.6, 7.7, 7.8, 7.9, 8.0, 8.1]
    for i, d in enumerate(rods):
        x = 100 + (i % 3) * 16
        y = 28 if i < 3 else 12
        f -= Pos(x, y) * Circle(d / 2)
    return Flat("coupon", f.faces()[0], w, h), slots, rods


def pack(flats: list[Flat]) -> list[list[tuple[Flat, float, float, bool]]]:
    """Shelf packing onto SHEET_W × SHEET_H sheets; parts may rotate 90°."""
    sheets: list[dict] = []
    for f in sorted(flats, key=lambda f: -f.w * f.h):
        placed = False
        for s in sheets:
            if _place(s, f):
                placed = True
                break
        if not placed:
            s = {"shelves": [], "items": []}
            sheets.append(s)
            assert _place(s, f), f"{f.name} ({f.w:.0f} × {f.h:.0f}) doesn't fit on a sheet"
    return [s["items"] for s in sheets]


def _place(s, f) -> bool:
    for rot in (False, True):
        w, h = (f.h, f.w) if rot else (f.w, f.h)
        if w > SHEET_W or h > SHEET_H:
            continue
        for sh in s["shelves"]:                     # existing shelf with room
            if h <= sh["h"] and sh["x"] + w <= SHEET_W:
                s["items"].append((f, sh["x"], sh["y"], rot))
                sh["x"] += w + GAP
                return True
        y = sum(sh["h"] + GAP for sh in s["shelves"])
        if y + h <= SHEET_H:                       # new shelf
            s["shelves"].append({"y": y, "h": h, "x": w + GAP})
            s["items"].append((f, 0.0, y, rot))
            return True
    return False


def write(items, stem: str):
    svg = ExportSVG(unit=Unit.MM, line_weight=0.1)
    dxf = ExportDXF(unit=Unit.MM)
    svg.add_layer("cut", line_color="red")
    dxf.add_layer("cut")
    for f, x, y, rot in items:
        face = f.face
        if rot:
            face = Pos(f.h, 0) * Rot(0, 0, 90) * face
        face = Pos(x, y) * face
        for w in [face.outer_wire()] + face.inner_wires():
            svg.add_shape(w, layer="cut")
            dxf.add_shape(w, layer="cut")
    svg.write(str(OUT / f"{stem}.svg"))
    dxf.write(str(OUT / f"{stem}.dxf"))


def preview(sheets, path: Path):
    """PNG of every sheet, to eyeball before cutting."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(sheets)
    cols = 5
    rows = (n + cols - 1) // cols
    fig, axs = plt.subplots(rows, cols, figsize=(cols * 3.2, rows * 4.2))
    for ax in axs.flat:
        ax.axis("off")
    for ax, (i, items) in zip(axs.flat, enumerate(sheets, 1)):
        ax.add_patch(plt.Rectangle((0, 0), SHEET_W, SHEET_H, fill=False, ec="0.7", ls="--"))
        for f, x, y, rot in items:
            face = Pos(f.h, 0) * Rot(0, 0, 90) * f.face if rot else f.face
            face = Pos(x, y) * face
            for w in [face.outer_wire()] + face.inner_wires():
                for e in w.edges():
                    pts = [e.position_at(t / 24) for t in range(25)]
                    ax.plot([p.X for p in pts], [p.Y for p in pts], "r-", lw=0.6)
            bb = face.bounding_box()
            ax.text((bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2, f.name, ha="center", va="center", fontsize=6)
        ax.set_xlim(-5, SHEET_W + 5)
        ax.set_ylim(-5, SHEET_H + 5)
        ax.set_aspect("equal")
        ax.set_title(f"sheet_{i:02d}", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("sheet_*"):
        old.unlink()
    flats = frame_flats()
    sheets = pack(flats)
    lines = [f"inkframe plywood frame: {len(flats)} parts on {len(sheets)} sheets of "
             f"{P.SHEET_T} mm plywood (12 × 20\"; usable {SHEET_W:.0f} × {SHEET_H:.0f} mm)",
             f"SLOT_W = {P.SLOT_W} mm, ROD_HOLE = {P.ROD_HOLE} mm (set from the coupon before cutting!)", ""]
    for i, items in enumerate(sheets, 1):
        write(items, f"sheet_{i:02d}")
        lines.append(f"sheet_{i:02d}: " + ", ".join(f.name for f, *_ in items))
    preview(sheets, OUT / "preview.png")
    c, slots, rods = coupon()
    write([(c, 0, 0, False)], "coupon")
    lines += ["", "coupon: slots left→right (marker holes 1..7): " + ", ".join(f"{s} mm" for s in slots),
              "        rod holes, top row then bottom row: " + ", ".join(f"{d} mm" for d in rods)]
    (OUT / "README.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

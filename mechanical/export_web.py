# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Export the layout as meshes + key numbers for the interactive web viewer.

Run:  .venv/bin/python export_web.py   → out/web/model.json (+ copies viewer/index.html to out/web/)
"""
import json
import shutil
from pathlib import Path

import params as P
from check import cut_list
from layout import build, compute_layout

OUT = Path(__file__).parent / "out" / "web"
# Parts that move with each slider in the viewer.
MOVERS = {
    "carriage": ("carriage tray", "carriage back plate", "LM8UU carriage", "cartridge", "carriage contact PCB"),
    "cutter": ("cutter shuttle", "cutter blade", "LM8UU cutter"),
}


def mover(name):
    return next((k for k, prefixes in MOVERS.items() if name.startswith(prefixes)), None)


def travel(name_prefix, key):
    """How far a mover's parts shift between slider 0 and 1, measured from the model itself."""
    a = next(p for p in build(**{key: 0.0}) if p.name.startswith(name_prefix)).shape.bounding_box().min.X
    b = next(p for p in build(**{key: 1.0}) if p.name.startswith(name_prefix)).shape.bounding_box().min.X
    return round(b - a, 2)


def mesh(shape):
    verts, faces = shape.tessellate(0.3, 0.25)
    pos = [round(c, 2) for v in verts for c in (v.X, v.Y, v.Z)]
    idx = [i for f in faces for i in f]
    return pos, idx


def main():
    L = compute_layout()
    parts = build(0.0, 0.0)  # both movers at 0; the viewer offsets them
    out = []
    for p in parts:
        pos, idx = mesh(p.shape)
        bb = p.shape.bounding_box()
        out.append({
            "name": p.name,
            "group": p.group,
            "color": [round(c, 3) for c in p.color],
            "mover": mover(p.name),
            "size": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
            "pos": pos,
            "idx": idx,
        })
    D = P.D
    model = {
        "frame": [D.frame_w, D.frame_d, D.frame_h],
        "travel": {"carriage": travel("carriage tray", "carriage_at"), "cutter": travel("cutter shuttle", "cutter_at")},
        "stats": [
            ["Frame", f"{D.frame_w:.0f} × {D.frame_d:.0f} × {D.frame_h:.0f} mm"],
            ["X travel", f"{D.x_travel:.0f} mm"],
            ["Rods (8 mm)", f"4 × {D.rod_len} mm (cut from {D.rod_stock} mm)"],
            ["Frame", f"{P.SHEET_T} mm plywood, laser cut; side plates {P.SIDE_LAYERS} layers"],
            ["Carriage width", f"{D.carriage_w:.1f} mm"],
            ["Head pitch", f"{P.HEAD_PITCH} mm"],
            ["Nozzle → grit roller", f"{L.y_grit - L.y_nozzle:.0f} mm"],
            ["Paper width", f"{P.PAPER_WIDTH:.0f} mm"],
            ["Nozzle → cut line", f"{L.y_nozzle - (L.y_nozzle - P.PLATEN_LEN_Y / 2 - 20 - P.CUT_BEHIND_EXIT):.0f} mm (back-fed after each cut)"],
        ],
        "cuts": [[f"{kind} {name}".strip(), size, n] for (kind, name, size), n in sorted(cut_list(parts).items())],
        "parts": out,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model.json").write_text(json.dumps(model, separators=(",", ":")))
    shutil.copy(Path(__file__).parent / "viewer" / "index.html", OUT / "index.html")
    tris = sum(len(p["idx"]) // 3 for p in out)
    print(f"wrote {OUT}: {len(out)} parts, {tris} triangles, {(OUT / 'model.json').stat().st_size / 1024:.0f} KiB")


if __name__ == "__main__":
    main()

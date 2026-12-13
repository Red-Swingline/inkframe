# SPDX-FileCopyrightText: 2026 the inkframe contributors
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Render the layout to a PNG (iso + front + side + top) and export a colored STEP assembly.

Run:  .venv/bin/python render.py [carriage_at 0..1]   → out/layout.png, out/layout.step
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from build123d import export_step
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import params as P
from layout import assembly, build

OUT = Path(__file__).parent / "out"
LIGHT = np.array([0.4, -0.6, 0.7]) / np.linalg.norm([0.4, -0.6, 0.7])

# (title, elevation, azimuth, groups to hide). The side view is a section with the plates and frame hidden.
VIEWS = [
    ("isometric", 25, -60, set()),
    ("front", 0, -90, set()),
    ("side section (plates, frame hidden)", 0, 0, {"frame", "plates", "motors"}),
    ("top", 90, -90, set()),
]


def triangles(parts):
    tris, cols = [], []
    for p in parts:
        verts, faces = p.shape.tessellate(0.5, 0.3)
        v = np.array([[q.X, q.Y, q.Z] for q in verts])
        for f in faces:
            t = v[list(f)]
            n = np.cross(t[1] - t[0], t[2] - t[0])
            norm = np.linalg.norm(n)
            if norm == 0:
                continue
            shade = 0.45 + 0.55 * abs(np.dot(n / norm, LIGHT))
            tris.append(t)
            cols.append(np.clip(np.array(p.color) * shade, 0, 1))
    return np.array(tris), np.array(cols)


def main():
    at = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
    OUT.mkdir(exist_ok=True)
    parts = build(at)
    export_step(assembly(parts), str(OUT / "layout.step"))

    W, Dp, H = P.D.frame_w, P.D.frame_d, P.D.frame_h
    fig = plt.figure(figsize=(16, 12), dpi=110)
    for i, (title, elev, azim, hide) in enumerate(VIEWS):
        tris, cols = triangles([p for p in parts if p.group not in hide])
        ax = fig.add_subplot(2, 2, i + 1, projection="3d", proj_type="ortho" if title != "isometric" else "persp")
        ax.add_collection3d(Poly3DCollection(tris, facecolors=cols, edgecolors="none", linewidths=0))
        ax.set_xlim(0, W), ax.set_ylim(0, Dp), ax.set_zlim(0, H)
        ax.set_box_aspect((W, Dp, H))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title)
        ax.set_xlabel("X"), ax.set_ylabel("Y"), ax.set_zlabel("Z")
    fig.suptitle(f"inkframe layout: frame {W:.0f}×{Dp:.0f}×{H:.0f} mm, carriage at {at:.0%} of travel")
    fig.tight_layout()
    fig.savefig(OUT / "layout.png")
    print(f"wrote {OUT / 'layout.png'} and {OUT / 'layout.step'}")


if __name__ == "__main__":
    main()

# Mechanical

**Tool: [build123d](https://github.com/gumyr/build123d)** (Python, parametric, OpenCascade kernel). The CAD lives
in git as code, one `params.py` drives the whole machine, and STEP/STL come out of a script.

```sh
cd mechanical
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python check.py        # collision checks at 3 carriage positions + parts list
.venv/bin/python cutfiles.py     # out/cut/: laser cut files (SVG + DXF) for the plywood frame, packed on sheets
.venv/bin/python render.py 0.5   # out/layout.png (4 views) + out/layout.step (open in any CAD)
.venv/bin/python export_web.py   # out/web/: interactive 3D viewer
python3 -m http.server -d out/web 8000   # then open http://localhost:8000
```

| File | What |
|---|---|
| `params.py` | Every key dimension. `MEASURE` = placeholder until checked on the real part. |
| `layout.py` | Whole machine: plywood frame (from `panels.py`) plus envelopes for the gantry, carriage, paper path, service station. |
| `panels.py` | Plywood frame panels: laminated side plates, base and walls with tabs, slots, finger joints and dowel holes. |
| `cutfiles.py` | Flattens the panels and packs them onto 12 × 20" sheets → `out/cut/sheet_NN.svg/.dxf`, a fit-test coupon and a preview PNG. |
| `check.py` | Fails on unintended overlaps. Run it after every params change. |
| `render.py` | Preview PNG + colored STEP assembly. |
| `carriage.py` | Cartridge tray + back plate → `out/stl/*.stl`. |
| `export_web.py`, `viewer/` | Meshes → `out/web/model.json` + a three.js viewer (rotate, toggle groups, carriage slider, section cut). |

## Structure

- **Plywood box, cut on a 10 W diode laser** (one pass through ~3 mm ply). Every part fits a 12 × 20" sheet inside a
  400 × 415 mm bed.
- **Side plates = 3 glued layers (~8 mm)**, aligned with dowels. They're the datum: the carriage rods, cutter rods and
  grit roller go straight through holes cut in the same job, so they're parallel by construction.
- Base, back wall and front wall have through-tabs into the plates. They're longer than the bed, so each is two
  halves with a glued finger joint and a doubler strip over the seam.
- **Fit:** cut `out/cut/coupon.svg` first. Pick the snug slot width and rod hole and set `SLOT_W` / `ROD_HOLE` in
  `params.py`, then regenerate. Plywood thickness varies: measure it and set `SHEET_T`.
- Motion: **8 mm steel rods + LM8UU** (carriage: 2 rods, 3 bearings; cutter: 2 rods, 2 bearings). Motors hang on
  the outside of the plates.
- Paper: roll at the back (spindle in printed cradles) → entry guide → grit roller + 3 pinch rollers (under the lower
  rod) → platen under the heads → exit roller → **auto cutter** → out the front.

## Carriage (`carriage.py`)

Two printed parts. `carriage.py` exports both STLs in print orientation to `out/stl/`:

| Part | Size | Notes |
|---|---|---|
| Tray | 119 × 49 × 47 mm | 4 open-backed pockets at 624-dot (26.42 mm) pitch with 0.5 mm clearance for generic cartridges. Cartridge shoulders rest on front/back lips and the snouts go through the floor. 4× M3 heat-set inserts in the end walls. **The swappable part:** a different head means a different tray. |
| Back plate | 119 × 95 × 27 mm (printed flat) | Closes the pockets; the contact PCB mounts on its front face. Three LM8UU housings on the back (2 on the upper rod, 1 on the lower: a 3-point mount that can't bind), bearings held by zip ties. Belt clamps above the upper housings and the encoder reader on top. |

## Open design issues

1. **Measure an HP45** and update `CART_W/D/H` and `SHOULDER_Z`. The tray is all placeholder geometry until then:
   real cartridges have a datum shoulder, a latch and a contact pad that the pockets need to match.
2. **Contact flex + latch**: how each cartridge is pressed against its contacts. Look at how HP's own pens and the
   HP45 reference controller do it.
3. Belt clamp slots are plain slots. They need teeth or a zip-tie anchor once a belt is test-fitted.
4. Cutter shuttle is an envelope: needs the blade axle, spring preload against the fixed edge, and a belt clamp.
5. Pinch roller arms/springs (pivot behind the beam, arms reaching under it) aren't modelled yet.
6. Service station mechanism (cap lift) is just a block.

## Next parts to detail
Motor mounts and grit-roller bearing carriers (bolt holes in the plates) → `paper_path.py` (pinch arms, platen,
entry guide) → `service_station.py`. Printed parts: PETG (2.85 mm for the Ultimaker 3), fits a 215 × 215 bed,
minimal supports. Small precise parts (cartridge datums, pogo-pin holder) can go on a resin printer.

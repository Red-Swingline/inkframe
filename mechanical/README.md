# Mechanical

**Tool: [build123d](https://github.com/gumyr/build123d)** (Python, parametric, OpenCascade kernel). The CAD lives
in git as code, one `params.py` drives the whole machine, and STEP/STL come out of a script.

```sh
cd mechanical
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python check.py        # collision checks at 3 carriage positions + extrusion cut list
.venv/bin/python render.py 0.5   # out/layout.png (4 views) + out/layout.step (open in any CAD)
.venv/bin/python export_web.py   # out/web/: interactive 3D viewer
python3 -m http.server -d out/web 8000   # then open http://localhost:8000
```

| File | What |
|---|---|
| `params.py` | Every key dimension. `MEASURE` = placeholder until checked on the real part. |
| `layout.py` | Whole machine as simple envelopes: frame, side plates, gantry, carriage, paper path, service station. |
| `check.py` | Fails on unintended overlaps. Run it after every params change. |
| `render.py` | Preview PNG + colored STEP assembly. |
| `carriage.py` | Cartridge tray + back plate → `out/stl/*.stl`. |
| `export_web.py`, `viewer/` | Meshes → `out/web/model.json` + a three.js viewer (rotate, toggle groups, carriage slider, section cut). |

## Structure

- 2020 box frame. **Two 5 mm laser-cut aluminium side plates** hold everything precision-critical (gantry beam,
  grit roller, platen, roll spindle). That keeps the beam and roller parallel without relying on how square the
  extrusion frame was assembled. Laser-cut plates are cheap from online services and good for kits.
- Motors sit outside the side plates but inside the frame, so nothing sticks out of a future enclosure.
- Paper: roll at the back below the paper plane → entry guide → grit roller + 3 pinch rollers (under the beam) →
  platen under the heads → exit roller → **auto cutter** → out the front.

## Carriage (`carriage.py`)

Two printed parts. `carriage.py` exports both STLs in print orientation to `out/stl/`:

| Part | Size | Notes |
|---|---|---|
| Tray | 119 × 49 × 47 mm | 4 open-backed pockets at 624-dot (26.42 mm) pitch with 0.5 mm clearance for generic cartridges. Cartridge shoulders rest on front/back lips and the snouts go through the floor. 4× M3 heat-set inserts in the end walls. **The swappable part:** a different head means a different tray. |
| Back plate | 115 × 74 × 19 mm (printed flat) | Closes the pockets; contact flexes will mount on its front face. 4× M3 low-head screws to the MGN12H block (heads recessed behind cartridges M and Y, so the cartridges have to come out to unbolt it). Belt clamps at both ends and the encoder reader on the back, above the beam. |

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
`paper_path.py` (side plate DXFs for laser cutting, grit roller bearings, pinch arms) → `service_station.py` → `roll_holder.py`.
Printed parts target: PETG, 0.4 mm nozzle, fits a 220×220 bed, minimal supports.

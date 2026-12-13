# inkframe

An open-source, kit-buildable color inkjet printer.

- **Frame:** laser-cut 3 mm plywood (fits a 400 × 415 mm diode-laser bed), 8 mm steel rods + LM8UU bearings, GT2 belts, NEMA17/14 steppers. Printed carriage and brackets.
- **Print heads:** 4× HP45-class thermal inkjet cartridges (TIJ 2.5): genuine, compatible, remanufactured or refilled.
- **No DRM, ever:** no cartridge checks, no ink lockouts, no locked boards. See [`docs/no-drm.md`](docs/no-drm.md).
- **Paper:** roll feed + manual single-sheet slot (v1), rear top-loaded sheet tray module (v2).
- **Electronics:** custom open boards built around the RP2350; firmware in Rust (Embassy).
- **Host:** Linux SBC running a Rust print server (rasterizing, dithering, swath planning), eventually exposed as a
  driverless IPP Everywhere printer.

Status: **design / bring-up**. Nothing here has printed yet.

## Repository layout

| Path | Contents |
|---|---|
| `docs/` | Architecture, decisions log, BOM, roadmap |
| `crates/protocol` | `no_std` wire protocol shared by host and firmware |
| `crates/raster` | Image → CMYK → halftone → nozzle swaths (host-side, fully unit-tested) |
| `host/` | Linux CLI / print server |
| `firmware/control` | RP2350B control board firmware (heads, steppers, encoder) — built separately |
| `firmware/bench-m0` | M0 bench firmware: fire one HP45 from a Pico 2 over USB serial ([guide](docs/m0-bench.md)) |
| `mechanical/` | Parametric CAD (build123d, Python) → STEP/STL |
| `electronics/` | KiCad projects for the custom boards |

## Building

```sh
# host + libraries
cargo test

# firmware (separate target)
cd firmware/control && cargo build --release
cd firmware/bench-m0 && cargo build --release
```

See `docs/architecture.md` to get started, and `LICENSING.md` for licensing (Apache-2.0 software, CERN-OHL-S-2.0 hardware, CC-BY-SA-4.0 docs).

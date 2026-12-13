# Architecture

## Goals

1. **Kit-buildable and cheap:** a laser-cut plywood frame, steel rods, standard steppers and belts, printed parts that any print service can make,
   and a small number of custom PCBs. No special tools beyond hex keys and a soldering iron, ideally not even that.
2. **Fully open:** mechanical CAD, PCBs, firmware, host software and the documentation.
3. **Good-enough color:** 600 dpi CMYK on plain and coated paper, Letter/A4 width.
4. **Driverless:** shows up on the network as a standard printer (IPP Everywhere / AirPrint-style).

## System overview

```
 ┌────────────── Linux host (Pi-class SBC) ──────────────┐
 │  IPP server → rasterize → color mgmt → halftone       │
 │  → swath planner (passes, head offsets, paper steps)   │
 └───────────────┬───────────────────────────────────────┘
                 │ USB (protocol crate, postcard + COBS)
 ┌───────────────▼──────────────────┐ 4× FFC  ┌──────────────────────────┐
 │ Control board (RP2350B, in base) │════════►│ Carriage contact PCB     │
 │ - 4× HP45 drivers (shared addr)  │ 50-pin  │ (passive)                │
 │ - X, feed, cutter, service       │ 1.0 mm  │ - pogo pins, 4× HP45     │
 │   steppers (TMC2209)             │◄────────│ - linear encoder reader  │
 │ - power: 24 V → 12 V, VHD, 5 V   │ encoder │                          │
 │ - sensors                        │         │                          │
 └──────────────────────────────────┘         └──────────────────────────┘
```

### Key idea: nozzles fire on encoder position, not on time

The carriage carries a reader for a 180 lpi (or 150 lpi) linear encoder strip, the same kind used in every
consumer inkjet. The control board counts encoder edges (quadrature, ×4, then interpolated to 600 dpi) and fires
the next column of nozzles each time the carriage crosses a pixel boundary. Because of this:

- The stepper motion only has to be *roughly* constant-velocity. Belt stretch and microstep error don't show up
  in the print.
- Motion and firing run on the same MCU but are decoupled: the motion code moves the carriage from X0 to X1, and
  PIO fires on encoder edges by itself.
- Bidirectional printing becomes a calibration offset per direction.

### Why one board

The earlier plan put a second MCU board on the carriage, to avoid running ~150 head lines over a cable. Sharing the
22 address lines between all four cartridges cuts that to 22 + 4 × 14 = 78 signal lines. Old HP45 DeskJets ran
their heads straight from the main board over a flex cable too. So v0 uses **one control board** in the base and a
**passive** contact PCB on the carriage, joined by four 50-pin FFCs (one per cartridge, with interleaved grounds).
That means one MCU, one firmware and no inter-board protocol. Risk: pulse integrity over ~0.6 m of flat cable. The
scope header and dummy loads are there to check it.

## Print heads: HP45 (TIJ 2.5)

- 300 nozzles in 2 offset columns → 600 dpi native, 1/2" (12.7 mm) swath height.
- Driven by 14 "primitive" (power) lines × 22 "address" lines. Odd primitives feed one nozzle column, even
  primitives the other. Each nozzle fires on its primitive+address intersection: the address goes to ~12 V first
  (it opens an on-head FET), ~2 µs later the primitive pulses ~2 µs at 9–12 V (~30 Ω heater, ~0.4 A), and the
  address drops ~3 µs after the primitive. **The primitive must always turn off before the address**, or the on-head
  FET can be damaged. Addresses cycle 1→22. All values come from hobbyist measurements and are **to be verified on
  hardware** (M0, `docs/m0-bench.md`).
- Reference: Yvo de Haas's HP45 work ([ytec3d.com](https://ytec3d.com/hp45-inkjet-printhead/), info and pad
  map under CC BY-SA 4.0; controller repo under GPL-3.0). We use the published facts but **don't copy the GPL
  circuit or code** into our CERN-OHL / Apache files. Our driver design is our own.
- **No DRM** ([no-drm.md](no-drm.md)): any TIJ 2.5 cartridge fires, from any maker, with any ink. Pockets have
  0.5 mm clearance and spring latches onto datums to suit generic bodies; pulse width is tunable per slot.
- Color: refill HP45 cartridges with C, M, Y and K dye ink, one cartridge per color. Refilling and reselling
  cartridges is legal in the US (patent exhaustion, *Impression Products v. Lexmark*, 2017). For kits we can sell
  refilled cartridges or refill kits.
- **Supply risk:** HP45 production is winding down. The firmware has a `PrintHead` trait so that industrial
  TIJ 2.5 cartridges, which use the same electrical interface, or a different head entirely, can be swapped in.

### Firing on the RP2350

PIO state machines clock nozzle data into the head driver shift/latch chain and generate the precisely timed
address/primitive pulses. The CPU only feeds DMA buffers one column at a time. Encoder edges come in through PIO too
(quadrature decode plus a position compare that triggers firing).

## Paper path

**v1: roll feed + manual single sheet** (one shared path)

- Drive roller: **grit shaft + spring-loaded pinch rollers**. Vinyl-cutter spare parts are cheap, standard and
  designed to grip media with no slip. Driven by a NEMA17 through a GT2 reduction (about 3:1–5:1).
- Platen with a vacuum or a star-wheel exit to keep wet paper from cockling into the heads.
- Roll holder: spindle in two printed cradles on the side plates, plus a drag brake (keeps tension, and lets the roll take back back-fed paper).
- Paper presence sensors (optical) at the entry and before the platen.

**Auto cutter** (built in, v1)

- A rotary shear: a standard 28 mm rotary-cutter refill blade on a printed shuttle shears against a fixed ground
  steel edge, scissor-style. That cuts cleanly through plain, coated and photo paper, and the blade is a cheap,
  common consumable.
- Own axis: two 8 mm rods + LM8UU through the side plates, NEMA14 + GT2 belt, homing by StallGuard (no switch). It's
  independent of the print carriage, so the blade never comes near wet ink or the heads.
- The cut line is 18 mm in front of the exit roller, which holds the paper during the cut. It's 68 mm from the nozzles.
- **No waste:** after the page end reaches the cut line, the cutter makes a full stroke and returns, then the grit roller
  back-feeds 68 mm so the next page's leading edge is at the nozzles. Paper is gripped by the grit roller
  throughout (the grit roller is 50 mm upstream of the nozzles).
- Cut sheets fall out of the front into a catch tray.
- Sheet mode (manual slot / v2 tray): the cutter stays parked.

**v2: rear top-loaded tray module.** Sheets stand vertically (the classic Epson rear tray) and a D-shaped pick
roller with a separation pad feeds one sheet into the same pinch-roller path. It is designed as a bolt-on module, so
v1 kits can be upgraded.

**Feed accuracy is the real image-quality problem.** At 600 dpi a 25 µm error in paper advance causes visible banding.
Mitigations:
1. Calibration print: the host measures the actual feed per step from a printed pattern.
2. Shingling (multi-pass with partial swath overlap) in the swath planner hides residual error.
3. Optional: a rotary encoder on the drive roller (v2).

## Service station (do not skip)

Uncapped thermal heads dry out in minutes to hours. At the end of X travel the carriage parks over:
- **Caps** (rubber, spring-lifted by the carriage itself) to seal the nozzles when idle.
- A **spittoon** (absorbent pad) where the heads fire a few drops per nozzle before each page.
- A **wiper blade** that the heads drag across.

## Dimensions

Generated by `mechanical/check.py` from `mechanical/params.py`. Don't edit these numbers here; change the params.

- Frame **523 W × 340 D × 235 H mm**: 15 plywood parts on 10 sheets of 12 × 20" × 3 mm (`mechanical/cutfiles.py`).
  Side plates are 3 glued layers (~8 mm). Base, back wall and front wall are each two halves with a finger joint.
- X travel 268 mm on **two 8 mm rods** (433 mm, cut from 450 mm stock), 3× LM8UU in the printed back plate.
- Carriage 119 mm wide for 4 cartridges at 624 dots (26.42 mm) pitch, with 0.5 mm pocket clearance for generic
  cartridges. This assumes an HP45 body is about 22.5 mm thick (HP's package spec is ~26 mm); not yet measured.
- Nozzle line → grit roller **40 mm**. The feed roller sits under the lower rod (as in consumer inkjets); the
  lower bearing housing passes over the pinch rollers.
- X drive: a horizontal GT2 loop above the upper rod, through slots in the side plates, with the motor (shaft up)
  outside the left plate and the idler outside the right one. The encoder strip runs above the belt.

## Software

| Layer | Where | Notes |
|---|---|---|
| IPP server | host | Later. Accepts PDF/PWG raster/JPEG. |
| Rasterizer | host | PDF → RGB via an external renderer (MuPDF or Poppler) at 600 dpi. |
| Color | host | v1 naive RGB→CMYK with gray-component replacement; later ICC profiles per paper. |
| Halftone | host (`raster` crate) | Floyd–Steinberg now; blue-noise or error diffusion with ink limits later. |
| Swath planner | host (`raster` crate) | Splits the page into passes, applies per-head X/Y offsets and the paper advance. |
| Protocol | shared (`protocol` crate) | `no_std` serde + postcard, COBS-framed over USB CDC (SBC ↔ control board). |
| Motion | control board firmware | Trapezoidal moves only, no G-code: carriage, paper feed, cutter, service station. |
| Firing | control board firmware | PIO + DMA into the primitive shift registers, /OE pulse timed by PIO, triggered by encoder position. |

## Open questions

- [ ] Verify HP45 pulse width/voltage, address/primitive timing and pulse integrity over the FFC (bring-up on the control board).
- [ ] Encoder strip source and lpi for kits (salvaged vs a new strip from parts suppliers).
- [ ] Swath buffering: one pass for 4 heads is ≈ 760 KB, more than the RP2350's 520 KB SRAM. Stream it over USB
      (12 Mbit/s full-speed is enough at 10 in/s), or add 8 MB PSRAM to the control board.
- [ ] Ink: which dye ink sets are compatible with HP45 thermal firing (kogation, viscosity).
- [x] License chosen (see `LICENSING.md`).
- [ ] Cutter: is the fixed edge a bought ground steel strip, or a laser-cut stainless part with a ground edge? Spring preload on the disc?

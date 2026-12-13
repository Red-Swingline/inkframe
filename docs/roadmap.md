# Roadmap

## M0: one nozzle column fires (bench)
Plan and parts: [`m0-bench.md`](m0-bench.md), [`m0-bom.md`](m0-bom.md). Boards: `electronics/m0`. Firmware: `firmware/bench-m0`.
- [x] Read the reference HP45 material; check its license (GPL-3.0 controller: facts only, no copying)
- [ ] Driver checked on a scope with dummy 33 Ω loads: pulse width, primitive-off-before-address order
- [ ] M0 driver board (all 300 nozzles): KiCad schematic, layout, JLCPCB order
- [ ] Measure the HP45 pad layout (flatbed scan) → `electronics/m0/hp45_pads.csv` → contact board, order
- [ ] Update `bench-m0` for the board pin map (14 primitives, shift-register addresses)
- [ ] Fire a test pattern onto paper by hand-dragging the cartridge; find the working pulse width
- [ ] Record the measured pulse/voltage/timing in `docs/architecture.md` and drop the PLACEHOLDER marks

## M1: one head, one axis
- [ ] Extrusion X axis + carriage + encoder strip
- [ ] Encoder-triggered firing: print a 1/2" black stripe at constant speed
- [ ] Measure the real `column_gap_dots` and update `PlanConfig`

## M2: monochrome pages
- [ ] Paper path v1: grit roller, pinch arms, platen, roll holder
- [ ] Main board firmware (motion + paper feed) on a dev board + TMC2209 breakouts
- [ ] Host sends `protocol` frames over USB; prints a PNG end to end
- [ ] Paper-advance calibration print
- [ ] Auto cutter: shuttle + blade holder design, stroke/return, back-feed after the cut

## M3: color
- [ ] 4-head carriage, alignment calibration pattern (X/Y per head, bidirectional offset)
- [ ] Ink sourcing and refill procedure
- [ ] Test matrix: genuine vs 3+ generic/remanufactured HP45s: fit, nozzle check, pulse tuning
- [ ] Per-slot nozzle-check pattern + pulse tuning in the host
- [ ] Optional bulk ink (CISS) kit: bottles on the frame, tubes into refillable cartridges
- [ ] Service station (cap/wipe/spit)

## M4: custom boards + kit
- [ ] KiCad: main + carriage boards, first fab run
- [ ] PDF input (MuPDF), IPP Everywhere server on the Pi
- [ ] Assembly manual, full BOM with suppliers, kit costing
- [ ] Tray module (v2 paper input)

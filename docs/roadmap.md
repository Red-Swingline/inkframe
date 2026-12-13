# Roadmap

## M0: one nozzle column fires (bench)
- [ ] Read the reference HP45 driver design; confirm pulse width/voltage/topology and its license
- [ ] Breadboard/perfboard driver for 1 HP45 on a Pico 2
- [ ] PIO firing program in `firmware/carriage`; fire a test pattern onto paper by hand-dragging the cartridge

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

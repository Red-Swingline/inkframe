# Bill of materials: v1 draft

Quantities and prices are placeholders to fill in once the CAD is done. The aim is for everything in **Frame**
and **Motion** to come from any 3D-printer/CNC parts supplier.

## Frame
Lengths come from `mechanical/check.py`.

| Part | Qty | Notes |
|---|---|---|
| 2020 extrusion, 567 mm | 4 | Front/back, top and bottom |
| 2020 extrusion, 300 mm | 4 | Depth members, top and bottom |
| 2020 extrusion, 190 mm | 4 | Corner posts |
| 2040 extrusion, 417 mm | 1 | X gantry beam, between the side plates |
| Side plates, 5 mm aluminium, laser-cut | 2 | Datum for the beam, grit roller, platen, roll spindle |
| 2020 extrusion, 417 mm | 1 | Cutter cross member, between the side plates |
| Corner brackets + T-nuts + M5 screws | ~40 | |
| Printed parts (PETG) | set | Roll holders, paper guides, platen, service station, carriage |

## Motion
| Part | Qty | Notes |
|---|---|---|
| NEMA17 stepper, 40 mm | 2 | X carriage, paper feed |
| NEMA14 stepper | 2 | Auto cutter; service station / pick roller (v2) |
| MGN12 rail 350 mm + MGN12H block | 1 | |
| GT2 6 mm belt + 20T pulleys + idler | set | |
| Grit drive shaft, ~427 mm (spans the side plates) | 1 | Vinyl-cutter spare part; check available lengths |
| Pinch rollers with spring arms | 3 | Vinyl-cutter spare part, or printed arm + bearing |
| 608 / 625 bearings | ~8 | |
| GT2 20T idler (toothless OK) | 2 | X and cutter belts, outside right side plate |
| M3 heat-set inserts + M3 screws (incl. 4× M3×8 low-head DIN 7984) | ~20 | Carriage |

## Auto cutter
| Part | Qty | Notes |
|---|---|---|
| MGN9 rail ~400 mm + MGN9H block | 1 | |
| 28 mm rotary cutter replacement blade | 1 (+ spares) | Consumable |
| Ground steel strip, 3 × 15 × 417 mm | 1 | Fixed blade |
| 6 mm GT2 belt, 20T pulley | set | |

## Electronics (custom, open)
| Part | Qty | Notes |
|---|---|---|
| Main board (RP2350B, 4× TMC2209, USB, RS485, 24 V in) | 1 | KiCad in `electronics/main` |
| Carriage board (RP2350B, 4× HP45 drivers, encoder, RS485) | 1 | KiCad in `electronics/carriage` |
| Linear encoder strip 180 lpi + reader (e.g. AEDS-96xx class) | 1 | |
| 24 V PSU, ~100 W | 1 | |
| Linux SBC (Pi 4/5 class) | 1 | Or the user's own PC over USB |
| Optical paper sensors | 2–3 | |

## Consumables
| Part | Qty | Notes |
|---|---|---|
| HP45 cartridges (refillable) | 4 | |
| C/M/Y/K dye ink, thermal-compatible | 4 | |
| Paper roll 8.5" | 1 | |

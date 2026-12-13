# What to order for v0

Rough US prices, December 2026. Things that are ready to order now are listed first.

## Now: frame extrusion (from `mechanical/check.py`)

Order **cut to length, both ends tapped M5**. Tapping costs about $1–2 per end, and lets every joint use either a
corner bracket or an end screw. Ask for ±0.5 mm cut tolerance, which is standard. Suppliers: Misumi (precise,
pricier), OpenBuilds Part Store, or Amazon/AliExpress cut-to-length sellers. Plain 2020/2040 T-slot or V-slot both
work.

| Qty | Profile | Length | Use | Ends |
|---|---|---|---|---|
| 4 | 2020 | 567 mm | Front/back rails, top and bottom | Tapped M5 both ends |
| 4 | 2020 | 300 mm | Depth members, top and bottom | Tapped M5 both ends |
| 4 | 2020 | 190 mm | Corner posts | Tapped M5 both ends |
| 1 | 2020 | 417 mm | Cutter cross member (between side plates) | Tapped M5 both ends, ±0.2 mm cut (Misumi SC) |
| 1 | 2040 | 417 mm | X gantry beam (between side plates) | Both centre holes tapped M5, both ends, ±0.2 mm cut (Misumi SC) |

About 6.3 m of 2020 plus 0.42 m of 2040. Misumi, cut and tapped with ±0.2 mm on the two 417 mm pieces: about $201 before shipping (cart checked 2026-12-13). Cut-to-length sellers on AliExpress/Amazon: roughly $60–100, with looser cuts.

### Frame hardware
| Qty | Part | ~Cost |
|---|---|---|
| 24 | 2020 inside corner brackets (L, slot 6, with M5 screws + T-nuts) | $15 |
| 100 | M5 T-nuts for 2020, **slot 6** (drop-in or roll-in), to fit Misumi 5-series | $10 |
| 100 | M5 × 8 button-head screws | $8 |
| 20 | M5 × 12 button-head screws (end taps through the side plates) | $4 |
| 1 | Set of M5/M4/M3 hex keys (ball end) | $10 |

## Now: things with long shipping or needed for measuring
| Qty | Part | ~Each | Notes |
|---|---|---|---|
| 5 | HP 45 (51645A) black, remanufactured | $20–25 | 4 for the machine (refill later with C/M/Y), 1 to measure and sacrifice |
| 1 | HP45 TIJ holder + 52-pin contact block, *with pogo pins* (e.g. EastSupplier "The Ink Conductor") | ~$25 | Reference for the pad layout and a fallback contact |
| 1 | Orange Pi Zero 3, 1 GB (or a Pi you have) + 16 GB microSD | $25–35 | The network print server |
| 1 | MGN12 rail 350 mm + MGN12H block | $15–25 | |
| 1 | MGN9 rail 400 mm + MGN9H block | $15–20 | Cutter |
| 2 | NEMA17 stepper, 40 mm | $10 | X, paper feed |
| 2 | NEMA14 stepper | $8 | Cutter, service station |
| 1 | GT2 6 mm belt 5 m + 3× 20T pulleys (5 mm bore) + 3× 20T idlers | $15 | |
| 1 | 24 V 150 W power supply (enclosed, Mean Well LRS-150-24 or similar) | $25 | Powers everything |

## After the next design pass (I'll prepare the files)
| Item | ~Cost | Waiting on |
|---|---|---|
| Side plates ×2, 5 mm aluminium, laser-cut (SendCutSend / OSH Cut) | $60–100 | Mounting holes, bearing and rail seats → DXF |
| Printed parts set (PETG, print service) | $40–80 | Carriage, pockets, roll holders, guides, platen, cutter shuttle, service station → STL |
| Grit roller shaft, pinch rollers, bearings (608/625), encoder strip + reader | $40–70 | Paper path detail |
| Cutter blade (28 mm rotary) + ground steel strip 3×15×417 | $15 | |
| Control board, JLCPCB 4-layer, assembled, 2 pcs | $150–250 | KiCad design |
| Carriage contact PCB, 2-layer, with pogo pins, 3 pcs | $40–80 | Measured pad layout |
| 4× 50-pin 1.0 mm FFC, ~600 mm, same-side contacts | $15 | |

## Bring-up tools (if you don't have them)
An oscilloscope (Rigol DHO802 class, ~$230–330) is what lets us check the firing pulses on dummy loads before a
cartridge is connected. Strongly recommended. A multimeter (~$25) and calipers (~$20) too.

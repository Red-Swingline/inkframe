# What to order for v0 (plywood build)

The frame is cut on your own laser and the plastic parts come off your own printers, so orders are mostly
materials. They're spread out so you only buy what the next step needs. Rough US prices, December 2026.

## Step 1: frame and carriage motion (~$105)
| Qty | Part | ~Cost | Notes |
|---|---|---|---|
| 1 pack | **3 mm Baltic birch plywood, 12 × 20"**, 12 sheets | $35–45 | 10 sheets for the frame, plus the fit coupon and spares. "Glowforge size" sheets fit inside the Falcon's 400 × 415 bed |
| 1 | Wood glue (Titebond II or similar) | $5 | Laminating the side plates, finger joints |
| 1 pack | 3 mm wooden dowels (or 12× M3 × 20 screws + nuts) | $5 | Align the 3 layers of each side plate |
| 4 | **8 mm chrome linear rod, 450 mm** | $20–28 | Cut to 433 mm with a hacksaw (or order 433 mm cut-to-length). Usually sold in pairs |
| 1 pack | **LM8UU linear bearings** (10 pack) | $8 | 3 for the carriage, 2 for the cutter, 5 spare |
| 1 | **PETG filament, 2.85 mm, 1 kg** (Polymaker, eSUN, Ultimaker, MatterHackers...) | $25–35 | Carriage, bearing holders, motor mounts, cradles. Plenty left over |

## Step 1b: cartridges, to measure the contact pads (~$45–70)
| Qty | Part | ~Cost | Notes |
|---|---|---|---|
| 2 | HP 45 (51645A) black, remanufactured | $40–50 | One to measure and scan, one to fire. The other 3 colors come later |
| 1 | *Optional:* HP45 TIJ holder + 52-pin contact block, with pogo pins (e.g. EastSupplier "The Ink Conductor") | ~$25 | Second reference for the pad layout |

## Step 2: motors and belts (~$45, once the frame is built)
| Qty | Part | ~Cost |
|---|---|---|
| 2 | NEMA17 stepper, 40 mm (X, paper feed) | $20 |
| 1 | NEMA14 stepper (cutter) | $9 |
| 1 | GT2 6 mm belt 5 m + 3× 20T pulleys (5 mm bore) + 3× 20T idlers | $15 |

## Step 3: electronics (~$180–230, once the board is designed)
| Item | ~Cost |
|---|---|
| Control board, JLCPCB 4-layer, assembled, 2 pcs | $100–150 |
| Carriage contact PCB with pogo pins, 3 pcs | $30–50 |
| 24 V 150 W power supply | $25 |
| Orange Pi Zero 3 (or a Pi you have) + microSD | $25–35 |

## Step 4: paper path and cutter (~$50, parts designed later)
Grit roller shaft and pinch rollers, bearings (608/625), encoder strip + reader, a 28 mm rotary cutter blade and a
ground steel strip, 3 more cartridges (C/M/Y) and ink.

## Total
About **$420–500** for the whole printer, spread over the build. The aluminium design was ~$680–940.

## Tools
Bring-up still benefits from an oscilloscope (Rigol DHO802 class, ~$230–330) to check the firing pulses before a
cartridge is connected. It's not needed until Step 3. A cheaper fallback is a $15 USB logic analyzer, which checks
timing on the 3.3 V side only. A multimeter and calipers (~$20 each) are useful throughout.

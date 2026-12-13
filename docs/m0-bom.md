# M0 bench: shopping list (PCB route)

The M0 test uses our own two boards ([`electronics/m0`](../electronics/m0/README.md)): a driver board and a
pogo-pin contact board. Both are made and assembled by JLCPCB, so there's no breadboard and almost no soldering.
Prices are rough US prices from December 2026. Check stock before ordering.

## Order now: these take longest, and the cartridges are needed to measure the pads

| Qty | Part | ~Each | Notes |
|---|---|---|---|
| 3 | **HP 45 (51645A) black, remanufactured or compatible** | $20–25 | One to measure (scan its pads), one to fire, one spare. Genuine (~$75–90) isn't needed |
| 1 | *Reference:* HP45 cartridge holder + 52-pin contact block for TIJ handheld coders, e.g. EastSupplier "The Ink Conductor" (~$24; the listed variant is **"12.7mm no pogo pin"**, so pick a variant with pins, or buy pins separately) | ~$25 | Not part of our design. We measure its pin block and bracket to check our pad layout and pocket datums. Also a fallback contact if our first contact board is off |
| 2 | **Raspberry Pi Pico 2 H** (SC1632, headers fitted) | $7 | Plugs into the driver board. One spare. SparkFun / Adafruit / Micro Center |
| 1 | Raspberry Pi Debug Probe | $12 | Firmware flashing and live logs |
| 1 | Micro-USB data cable | $5 | The Pico 2 is micro-USB |

## Power (order now)

| Qty | Part | ~Each | Notes |
|---|---|---|---|
| 1 | 12 V 2 A DC adapter, 5.5×2.1 mm barrel | $10 | Address rail. The board will have a matching barrel jack and screw terminals |
| 1 | **Adjustable bench power supply, 0–30 V 0–5 A, current-limited** | $55–70 | VHD (primitive rail, 9–13 V). The current limit is the safety net during bring-up |
| 1 | Banana-to-spade or banana-to-bare-wire test leads | $8 | Bench supply → screw terminal |

## Tools (order now if you don't have them)

| Qty | Part | ~Each | Notes |
|---|---|---|---|
| 1 | **Oscilloscope**, 2-ch ≥50 MHz, e.g. Rigol **DHO802** (or DS1054Z) | $230–330 | Verifies pulse width and the "primitive off before address" order before a cartridge is connected |
| 1 | Digital multimeter | $25 | |
| 1 | Digital calipers, 150 mm | $20 | Cartridge and pocket measurements |
| 1 | Flatbed scanner (any, 1200 dpi) | $0–60 | Most accurate way to measure the pad layout. A multifunction printer's scanner is fine |
| 1 | Small soldering iron kit | $30 | Only for odd jobs (the boards come assembled) |

## Ordered later, once the boards are designed (I'll prepare the files)

| Item | ~Cost | Notes |
|---|---|---|
| **Driver board**: JLCPCB, 4-layer, 5 pcs, 2 assembled | $100–160 | SMD + through-hole assembly, ~1–2 weeks with standard shipping. Gerbers, BOM and placement files from KiCad |
| **Contact board**: JLCPCB, 2-layer, 5 pcs, assembled with pogo pins | $40–80 | After the pads are measured. Pogo pins may be hand-soldered if JLCPCB doesn't stock the chosen pin |
| 3D-printed cartridge pocket (PETG or resin) | $10–20 | Print service, or any printer |
| M3 standoffs and screws kit | $10 | |

## Totals (approximate)

| Group | ~Cost |
|---|---|
| Order now: cartridges, Picos, probe, cable, power | ~$190 |
| Tools including the scope | ~$330–480 |
| Later: boards, pocket, hardware | ~$160–270 |
| **Everything** | **~$680–940** |

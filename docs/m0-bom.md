# M0 bench: shopping list

Everything for [the M0 bench test](m0-bench.md), assuming nothing on hand. Prices are rough US prices from December
2026. Check stock before ordering. `m0-bom-digikey.csv` holds the distributor part, ready for Digi-Key's
BOM/cart upload (Mouser's works too).

## 1. Electronic parts (Digi-Key or Mouser), about $45

| Qty | Part | MPN | ~Each | Notes |
|---|---|---|---|---|
| 15 | MOSFET gate driver, dual, non-inverting, DIP-8 | Microchip **TC4427CPA** | $1.80 | 13 needed + 2 spares |
| 30 | 10 kΩ 1/4 W resistor, through-hole | Yageo CFR-25JB-52-10K | $0.10 | Input pull-downs (26 needed) |
| 5 | 33 Ω 1/2 W resistor, through-hole | Yageo CFR-50JB-52-33R | $0.15 | Dummy heaters (4 needed) |
| 15 | 0.1 µF 50 V X7R ceramic, radial | KEMET C320C104K5R5TA | $0.30 | Decoupling, 1 per driver |
| 15 | 1 µF 25 V+ X7R ceramic, radial | any (parametric search) | $0.40 | Decoupling, 1 per driver |
| 3 | 470 µF 25 V electrolytic, radial | any (parametric search) | $0.50 | One per supply rail + spare |

The two "any" lines are commodity parts. On Digi-Key, filter Ceramic Capacitors by 1 µF / ≥25 V / X7R /
through-hole, and Aluminum Electrolytic by 470 µF / ≥25 V / radial, then sort by price, in-stock only.

## 2. Microcontroller (SparkFun, Adafruit, Micro Center, PiShop), about $25

| Qty | Part | ~Each | Notes |
|---|---|---|---|
| 1 | **Raspberry Pi Pico 2 H** (SC1632, headers fitted) | $7 | Get a second one as a spare if you like. Digi-Key US showed long lead times, so buy from a maker shop |
| 1 | Raspberry Pi Debug Probe | $12 | Optional but makes firmware work much easier (`cargo run`, live logs) |
| 1 | Micro-USB data cable | $5 | The Pico 2 is micro-USB, not USB-C. Must be a data cable, not charge-only |

## 3. Print heads and contacts, about $85

| Qty | Part | ~Each | Notes |
|---|---|---|---|
| 2 | **HP 45 (51645A) black, remanufactured or compatible** | $20–25 | One to test, one spare in case we burn one during tuning. Genuine is ~$75–90 and not needed |
| 3–5 | **HP45 / TIJ 2.5 52-pin spring-pin cartridge socket** (spare part for handheld TIJ coders such as JS12 / 2580; Alibaba, AliExpress) | ~$6.50 | Off-the-shelf cartridge contacts. Buy the **socket/holder only, not a driver board**, with the 52 contacts on pins or a header you can wire to. Ask the seller for a photo of the back and a pinout. Extras are spares and go toward the 4-head carriage |
| 0–1 | *Fallback:* donor printer that takes the HP 45, "for parts" (eBay, thrift store) | $20–40 | Only if the sockets are slow or unsuitable. DeskJet 8xx / 9xx / 1120 / 1220 listings mention HP 45. Check the label inside the lid says "45" |

## 4. Prototyping and power, about $110

| Qty | Part | ~Each | Notes |
|---|---|---|---|
| 1 | Full-size solderless breadboards, 3–4 pack (830 points) | $15 | 13 driver chips + Pico need ~3 boards |
| 1 | Jumper wire kit (M-M, M-F) + pre-cut solid hookup wire kit, 22 AWG | $20 | |
| 1 | 22 AWG stranded wire, a few colors | $10 | Flexible leads from the socket to the breadboard |
| 1 | 12 V 2 A DC power adapter + barrel-jack-to-screw-terminal adapter | $12 | Address rail (fixed 12 V) |
| 1 | **Adjustable bench power supply, 0–30 V 0–5 A** (any brand) | $55–70 | Primitive rail VHD (9–12 V). **Current limit** = safety net if something sticks on |

## 5. Tools (if you don't have them), about $360 with the scope

| Qty | Part | ~Each | Notes |
|---|---|---|---|
| 1 | **Oscilloscope**, 2-channel, ≥50 MHz, e.g. Rigol **DHO802** (or DS1054Z) | $230–330 | Needed for the dummy-load test (step 2 of the bring-up). Comes with probes. It's also the tool you'll use for every board after this |
| 1 | Digital multimeter (auto-ranging) | $25 | Continuity checks: map each socket pin to its cartridge pad; supply voltages |
| 1 | Digital calipers, 150 mm | $20 | Measure the socket and cartridge for the carriage pocket CAD |
| 1 | Temperature-controlled soldering iron kit + 63/37 or lead-free solder | $30 | Wires onto the socket pins |
| 1 | Flush cutters + wire strippers | $15 | Often included in the iron kit |

Software is free: Rust (already installed), `picotool` (`sudo apt install picotool`, or build from Raspberry Pi's
GitHub), `picocom` (`sudo apt install picocom`), and `probe-rs` if you get the Debug Probe.

## Totals (approximate)

| Group | ~Cost |
|---|---|
| Parts, MCU, heads, sockets, prototyping and power | ~$245 |
| Tools without the scope | ~$90 |
| Oscilloscope | ~$230–330 |
| **Everything** | **~$560–660** |

If money is tight, the scope is the one thing not to skip: it's what proves the circuit can't burn a head
before a head is connected. The Debug Probe and second cartridge are the easiest things to drop.

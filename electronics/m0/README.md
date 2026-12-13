# M0 boards: single-HP45 driver + contact board

The M0 bench test as real hardware instead of breadboards: two JLCPCB-assembled boards plus a Pico 2.
It drives **all 300 nozzles** (14 primitives × 22 addresses). It's also the first draft of one head channel on the
carriage board, so the circuit carries over.

Status: **spec**. KiCad schematics and layout come next. Part numbers marked *(check)* must be confirmed against
JLCPCB stock before ordering.

## Why two boards

| Board | Contents | Depends on cartridge pad geometry? |
|---|---|---|
| **Driver board** (~100 × 80 mm, 4-layer) | Pico 2 socket, 14 primitive switches, 22 address drivers, power input and protection, test points | **No.** Can be designed and ordered now |
| **Contact board** (~35 × 45 mm, 2-layer) | Pogo pins matching the HP45 pads, sense resistor pull-ups, connector to the driver board | **Yes.** Waits for the pad layout from a real cartridge |

The contact board plugs into the driver board at 90°, so it stands up like the back wall of a cartridge pocket. A
3D-printed pocket screwed to it holds the cartridge with its nozzles down, ready for the hand-drag test. On the
4-head carriage it becomes the contact wall of each pocket. Revising it after measuring costs a $10 board, not a
re-spin of the driver board.

## Circuit

### Primitives (14×): fast high-side switches

```
VHD (9-13 V) ──┬───────────── S
               │             [P-MOSFET]  AO3407A (check): -30 V, Vgs ±20 V, ~50 mΩ, SOT-23
               │   G ◄── OUT [TC4426 inverting gate driver, VDD = VHD]  (7 dual chips)
               │              IN ◄── Pico GPn ──┬── 10 kΩ to GND
             C bulk                             │
                              D ─────────── primitive pad (≈30 Ω heater → on-head FET → GND)
```

- Inverting driver + input pull-down = **fail-safe off**. A floating, reset or unpowered Pico means a low input,
  a high driver output and the P-FET off. No primitive can turn on while the Pico boots.
- The gate swings between VHD and 0 V, so Vgs = −VHD (≤ 13 V, inside the FET's ±20 V). Edges ≈ tens of ns.
- 14 primitives on GP0..GP13, contiguous, so one PIO state machine drives all of them, as in `bench-m0`.

### Addresses (22×): shift register → gate drivers

- 3× 74HC595 (3.3 V) → 11× TC4427 dual non-inverting drivers (VDD = 12 V) → address pads.
- The 595 chain is clocked by PIO: GP16 data, GP17 clock, GP18 latch, GP19 output-enable (active low, **pulled
  high** so the outputs are off at boot). 10 kΩ pull-downs on every TC4427 input.
- One address is high at a time. The firmware shifts in the next address while the current one is firing, and the
  latch is the only timing-critical edge.

### Power

| Rail | Source | Protection |
|---|---|---|
| VADDR 12 V | 12 V adapter, screw terminal | Polyfuse, reverse-polarity P-FET, TVS |
| VHD 9–13 V | Bench supply (current-limited), screw terminal | Polyfuse, reverse-polarity P-FET, TVS, 2× 470 µF + ceramics at the switches |
| 3.3 V | From the Pico 2 (USB powered) | — |

- Firing all 14 primitives at once would draw about 5.6 A peak. The firmware fires in groups (≤ 5 at once, as
  published) to limit current and heat. Bulk capacitance sits right at the P-FETs.
- VHD is measured on GP28 (ADC through a divider), so test logs record the actual head voltage.
- A power-good LED for each rail.

### Sensing (informational only; see `docs/no-drm.md`)

- **TSR** (temperature sense resistor, ~300 Ω): pull-up to 3.3 V on the contact board → ADC GP26. Head temperature
  for pulse compensation and over-temperature pause.
- **10X resistor** (~300 Ω reference): → ADC GP27, to cancel contact resistance.
- Neither is ever used to identify or refuse a cartridge.

### Pico 2 pin map (replaces the breadboard map in `bench-m0`)

| GPIO | Function |
|---|---|
| GP0..GP13 | Primitives P1..P14 (PIO) |
| GP16..GP19 | Address shift register: data, clock, latch, /OE |
| GP20, GP21 | Encoder A/B (header, for M1) |
| GP22 | Arm/status LED (panel) |
| GP26, GP27 | ADC: TSR, 10X |
| GP28 | ADC: VHD sense |
| GP14, GP15 | Spare (header) |

### Driver ↔ contact board connector

2×25 2.54 mm right-angle header/socket pair (50 pins): 14 primitives, 22 addresses, TSR, 10X, 12 grounds. The
grounds are spread among the primitives to carry the pulse return current.

### Test points and debug

- 2×20 "scope header" with every primitive and address net, plus GND pins at both ends.
- A ground hook (loop) at each end of the board for scope probes.
- Footprint for 4× 33 Ω 1 W dummy loads, connectable to P1..P4 by solder jumpers, so the scope test needs no
  external parts.
- SWD header passthrough for the Raspberry Pi Debug Probe.

## Contact board

- Pogo pins placed at the measured pad centres. Pad map and coordinates go in `electronics/m0/hp45_pads.csv`, which
  the footprint is generated from.
- Pin choice is TBD once the pad pitch is known. We need about 1 mm-diameter SMD spring pins, ~1–1.5 mm travel and
  gold plated. JLCPCB can place them, or they can be hand-soldered.
- Two locating holes for the 3D-printed pocket, which sets the cartridge position against the pins.

## What blocks what

1. Driver board: nothing. Next is the KiCad schematic, then layout, then the JLCPCB order.
2. Contact board: a cartridge in hand, then a flatbed scan of the pad face at 1200 dpi, then `hp45_pads.csv`, then
   the footprint, then the order.
3. Firmware: `bench-m0` gets a pin-map update for this board (shift-register addresses, 14 primitives).

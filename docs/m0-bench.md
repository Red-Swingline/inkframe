# M0 bench: fire one HP45 from a Pico 2

> **Update:** there's no separate M0 rig any more. Cartridges are brought up on the real control board, which has
> dummy-load jumpers and scope test points built in ([`electronics/README.md`](../electronics/README.md)). The
> HP45 facts, safety rules and the bring-up procedure below still apply. The breadboard circuit, parts list and pin
> map are historical, and `firmware/bench-m0` is a starting point for the control firmware's firing code.

Goal: prove that our own driver circuit and firmware can fire an HP45, and **measure** the pulse width and voltages
that work. The numbers in the docs are still hobbyist figures. M0 replaces them with ours, before any PCB is designed
around them.

M0 uses **4 of the 14 primitives × all 22 addresses = 88 of the 300 nozzles**. That covers both nozzle columns and
every address, and fits the Pico 2's 26 free GPIO with no shift registers.

> **Facts vs. copying.** Pin functions, voltages and timing below come from published measurements, mainly Yvo de
> Haas's HP45 work ([ytec3d.com](https://ytec3d.com/hp45-inkjet-printhead/), CC BY-SA 4.0). His controller
> ([GitHub](https://github.com/yvodehaas/HP45-standalone-controller-V4.02)) is GPL-3.0, so we **don't** copy its
> schematic or code into this project. The circuit here is our own.

## How the HP45 fires (what we're driving)

- 14 **primitive** lines feed the heater resistors (~30 Ω each). 22 **address** lines are gates of FETs on the head.
  A nozzle fires where a powered primitive meets an open address. Odd primitives feed one nozzle column, even
  primitives the other.
- Sequence for each address: address → ~12 V; wait ~2 µs; primitive(s) → 9–12 V for ~2 µs (~0.4 A each); primitives
  off; wait ~3 µs; address off. **The primitive must turn off before the address**, or the on-head FET can be
  damaged. A primitive held on longer than a few µs can burn out the nozzle.
- At least ~200 µs between two firings of the same nozzle. The firmware caps the rate at 2 kHz.
- The 52 contact pads are split into odd and even groups. The pad-to-signal map is in the ytec downloads. Copy the pad
  numbers you use into the wiring table below.

## Parts

(Historical breadboard parts list.)

| Qty | Part | Notes |
|---|---|---|
| 1 | Raspberry Pi Pico 2 (RP2350) | With headers |
| 1 | Raspberry Pi Debug Probe | Optional: lets you use `cargo run` and see defmt logs. Without it, flash over USB (below) |
| 13 | **TC4427** (Microchip TC4427CPA, DIP-8) | Dual non-inverting MOSFET gate driver, 4.5–18 V, ~30 ns edges, 3.3 V-logic inputs. 2 for primitives, 11 for addresses |
| 26 | 10 kΩ resistor | **Pull-down on every driver input.** Mandatory, see Safety |
| 13 | 1 µF + 13× 100 nF ceramic | Decoupling, one pair per TC4427, right at the VDD pin |
| 2 | 470 µF 25 V electrolytic | One on each supply rail |
| 4 | 33 Ω 1/2 W resistor | Dummy heaters for the scope test |
| 1 | 12 V 2 A supply | Address rail |
| 1 | Adjustable bench power supply, 0–30 V, current-limited | Primitive rail (VHD), tunable 9–12 V. Set the current limit to ~2 A |
| 1 | Black HP45 cartridge (51645A or compatible) | A cheap compatible one is fine, and also tests no-DRM |
| 1 | HP45 contacts | See "Connecting the cartridge" |
| — | 2–3 breadboards or a perfboard, jumpers | |
| — | Oscilloscope, ≥20 MHz, 2 channels | **Strongly recommended.** Needed to check timing safely before a real head is connected |

Why TC4427 and not a ULN/TBD-style driver array: those turn off in ~2 µs, as long as the whole pulse. The TC4427
switches in tens of ns, so the pulse at the head is the pulse PIO generates. Its output resistance (~7–10 Ω) does drop
some voltage in series with the heater. That's fine for M0, since we tune pulse width and VHD anyway. The carriage
board will use proper high-side MOSFET switches.

## Circuit

```
                    VDD = 12 V adapter (address drivers) / VHD 9-12 V bench supply (primitive drivers)
                          |
Pico GPn ──────┬──── IN [TC4427] OUT ───────────── HP45 pad (address or primitive)
               |
             10 kΩ
               |
              GND ─────────────────────────────── HP45 ground pads, Pico GND, supply GND (common)
```

- **Primitive drivers (2× TC4427):** VDD = VHD from the bench supply. Inputs GP0..GP3 → outputs P-a..P-d.
- **Address drivers (11× TC4427):** VDD = 12 V. Inputs GP4..GP22, GP26..GP28 → outputs A1..A22.
- Every driver input has its own 10 kΩ pull-down to GND.
- Each TC4427 gets 1 µF + 100 nF from VDD to GND at the chip. Use short, thick ground wires from the primitive
  drivers to the head's ground: 4 heaters × 0.4 A = 1.6 A pulses.
- Pico powered from USB. Its GND is joined to the supply GND.

### Wiring table (fill in pad numbers from the HP45 pad map)

| Pico | Signal | HP45 pad | Notes |
|---|---|---|---|
| GP0 | P-a (an odd primitive) | | firmware `mask` bit 0 |
| GP1 | P-b (an even primitive) | | bit 1 |
| GP2 | P-c (an odd primitive) | | bit 2 |
| GP3 | P-d (an even primitive) | | bit 3 |
| GP4…GP22 | A1…A19 | | in address order |
| GP26, GP27, GP28 | A20, A21, A22 | | |
| GND | ground | all ground pads | |
| GP25 | (on-board LED) | — | lit while armed |

Pick 2 odd and 2 even primitives so both columns get tested.

## Connecting the cartridge

Use an off-the-shelf **HP45 / TIJ 2.5 52-pin spring-pin socket**, sold as a spare part for handheld TIJ coders (see
`order-v0.md`). Map each socket pin to its cartridge pad with a multimeter on continuity (pad map from the
ytec downloads), fill in the wiring table, and solder leads to the pins you use. The same socket is the planned
contact part for the carriage: measure it and put its outline in `mechanical/params.py`.

Fallback: the carriage and contact flex from a dead HP printer that takes the HP 45.

## Firmware

```sh
cd firmware/bench-m0
cargo build --release
# Without a probe: hold BOOTSEL, plug in the Pico 2, then
picotool load -x -t elf target/thumbv8m.main-none-eabihf/release/inkframe-bench-m0
# With a Debug Probe:
cargo run --release
```

Then open the serial port: `picocom /dev/ttyACM0` (or `screen /dev/ttyACM0`). Type `help`.

| Command | What it does |
|---|---|
| `status` | Show settings |
| `arm` / `disarm` | Firing only works while armed. LED on = armed. Closing the serial port disarms |
| `pulse <ns>` | Primitive pulse width, clamped to 500–3000 ns |
| `mask <0-15>` | Which primitives fire (bit n = GPn) |
| `addr <1-22\|all>` | Cycle all addresses, or fire only one (for the scope) |
| `rate <hz>` | Cycles per second (each cycle fires every selected nozzle once), max 2000 |
| `fire <n>` | Fire n cycles |
| `sweep <from> <to> <step> <n>` | Fire n cycles at each pulse width, pausing 1 s between steps |

PIO generates the primitive pulse, so a CPU stall or crash can't make it longer. The CPU releases an address only
after PIO reports that the primitive is off. If PIO ever fails to report, the firmware forces the primitives low and
disarms. Bursts stop after 10 s.

## Safety

- **Pull-downs on every driver input.** While the Pico resets or boots, its pins float. Without the pull-down a
  TC4427 can turn on and hold a primitive at full voltage, which destroys the nozzle in milliseconds.
- Power-up order: Pico on USB first, then 12 V / VHD. Power-down: 12 V off first.
- Never connect a real cartridge until the dummy-load test below passes.
- Ink is water-based and conducts. Keep it off the breadboard. Wipe the pads before connecting.

## Bring-up procedure

1. **Logic only (no 12 V).** Flash, connect, `status`. `arm`, `addr 1`, `mask 1`, `rate 1000`, `fire 1000`.
   Scope GP4 (A1) and GP0 (P-a). You should see A1 rise, ~2 µs later P-a pulse for the set width, then A1 fall
   ~3 µs after P-a falls.
2. **Drivers + dummy loads.** Fit 33 Ω from each primitive output to GND. Power 12 V, VHD = 9 V. Repeat step 1,
   scoping the driver **outputs**. Check:
   - the pulse width at the output matches `pulse` (±100 ns)
   - the primitive always falls before the address
   - nothing stays high when you unplug USB with 12 V still on (pull-downs work)
   Then `sweep 1000 2600 200 200` and watch the width change.
3. **Real cartridge, firing in place.** Remove the dummy loads, connect the cartridge, VHD = 9 V, `pulse 1000`.
   Hold paper ~1 mm under the nozzles and `fire 200`. Expect nothing at first.
4. **Find the threshold.** `sweep 1000 2400 100 200`, sliding the paper between steps. Note the first pulse width
   that gives clean dots on every nozzle. Run at about that value + 15%, and don't go past 2.4 µs without a reason.
   If nothing fires by 2.2 µs, raise VHD 0.5 V at a time (max 12 V) and repeat.
5. **Hand-drag test.** `rate 1000`, `fire 2000` while dragging the cartridge slowly across paper: you should get
   4 bands of 22 dots. Missing lines usually mean a bad contact.
6. **Record** VHD, pulse width, threshold, and which cartridge (genuine/compatible/brand) in a table below. Then
   update `docs/architecture.md` and the PLACEHOLDER values in `firmware/control/src/head.rs`.

## Results

| Date | Cartridge | VHD (V) | Threshold pulse (ns) | Working pulse (ns) | Notes |
|---|---|---|---|---|---|
| | | | | | |

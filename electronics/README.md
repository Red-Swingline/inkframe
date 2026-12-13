# Electronics

**Tool: KiCad 9.** Fabrication outputs (Gerbers, BOM, pick-and-place) come from `kicad-cli`, so JLCPCB, PCBWay or
Aisler can make and assemble the boards. Kit builders never solder SMD parts.

## System

```
 LAN / Wi-Fi                 USB                     4× FFC (50-pin, 1.0 mm)
 ───────────►  SBC  ─────────────────► CONTROL BOARD ═══════════════════════► CARRIAGE CONTACT PCB
  IPP print   Orange Pi Zero 3          (in the base)                           (passive: pogo pins
  jobs        runs `inkframe` host      RP2350B, steppers,                       for 4× HP45, encoder
              (raster, queue, IPP)      4× HP45 drivers, power                   reader, connectors)
                   ▲  5 V from the control board
```

One active board. The carriage PCB has no chips except the encoder reader. Old HP45 DeskJets were built the same
way: their main board drove the cartridges over a long flex cable.

## `control/`: the control board (~160 × 100 mm, 4-layer)

### MCU
- **RP2350B** (QFN-80, 48 GPIO, 8 ADC inputs), 16 MB QSPI flash, 12 MHz crystal, USB-C (to the SBC, also for
  flashing), SWD header, BOOTSEL and RESET buttons. **No secure boot, ever** (`docs/no-drm.md`).

### Print heads (4× HP45, 300 nozzles each)
- **Addresses: 22 lines shared by all four cartridges.** All heads step through addresses in lockstep. Each head
  picks its nozzles with its own primitives. 3× 74HC595 → 11× TC4427 (12 V gate drive).
- **Primitives: 14 per head = 56 lines.** 7× 74HC595 chain → 28× TC4426 inverting gate drivers → 56× P-MOSFET
  high-side switches (AO3407A-class, check JLCPCB stock) on VHD.
- **Firing is gated in hardware.** Nozzle data is shifted into the primitive 595s while their outputs are
  disabled. Then a PIO state machine pulls the 595s' shared **/OE low for exactly the pulse width**. Every
  selected nozzle on every head fires together, timed by PIO and not by the CPU.
- **Fail-safe off:** /OE has a pull-up (outputs off at boot/reset), every gate-driver input has a pull-down, and
  the drivers are inverting. Unpowered, resetting or crashed MCU = all P-FETs off. The primitive turns off before
  its address is released, enforced in the PIO program (see `firmware/bench-m0/src/fire.rs`).
- **Current limit:** the firmware fires each address in sub-groups (≤ 5 primitives per head per sub-pulse) to
  limit peak current and heat.
- Sense, **informational only**: each head's TSR (temperature) via an analog mux → ADC; VHD and 24 V on ADCs.
- **Bring-up aids:** solder jumpers that connect 33 Ω 1 W dummy loads to the head-1 primitives, a 2×20 scope
  header (head-1 primitives + all addresses + GND), ground hooks.

### Motion
- 4× **TMC2209** (UART, StealthChop, StallGuard): X carriage, paper feed, cutter, service station. A 5th footprint
  for the v2 tray pick roller.
- Encoder input (quadrature from the carriage PCB) → PIO counter. It triggers firing at every 1/600".
- Inputs: paper present, paper at the platen, cutter home, X home (or StallGuard), lid switch.

### Power
- 24 V in (barrel jack + screw terminal), fuse, reverse-polarity FET, TVS.
- Bucks: **12 V** (addresses, 3 A), **VHD 9–13 V** (primitives, 5 A, set by the MCU through a PWM/DAC trim on the
  feedback node, with a hardware ceiling), **5 V 3 A** (SBC + logic), LDO 3.3 V.
- VHD has its own bulk capacitance right at the P-FETs and a firmware-readable enable. VHD is off whenever the
  board isn't printing.

### Connectors
- 4× 50-pin 1.0 mm FFC to the carriage, one per cartridge slot: 14 primitives, 22 addresses, TSR, 10X, 12 GND.
- 4× stepper (JST-XH 4-pin), sensors (JST-XH), fan, 5 V out to the SBC, SWD.

## `carriage/`: carriage contact PCB (passive)
- Four pogo-pin arrays at 26.42 mm pitch, one per cartridge (pad layout from a measured cartridge: `hp45_pads.csv`).
- 4× FFC connectors, the encoder reader (AEDS-96xx-class, 180 lpi strip), and mounting holes for the printed pockets.

## SBC: Orange Pi Zero 3 (1 GB) or any Pi-class Linux board
- Runs the `inkframe` host: IPP Everywhere print server, rasterizer and queue. USB to the control board.
- Powered from the control board's 5 V header, so the printer needs only one power supply.

## Install (Ubuntu 24.04)
```sh
sudo add-apt-repository ppa:kicad/kicad-9.0-releases && sudo apt install kicad
```

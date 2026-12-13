# Electronics

**Tool: KiCad 9.** Fabrication outputs (Gerbers, BOM, pick-and-place) are generated with `kicad-cli` so any
fab house (JLCPCB/PCBWay/Aisler) can make and assemble the boards, and kit buyers never solder SMD parts.

## Boards

### `m0/`: single-HP45 driver + pogo-pin contact board (bench test; see `m0/README.md`)

### `carriage/`: rides on the carriage
- RP2350B (QFN-80, 48 GPIO), 8 MB flash, optional PSRAM for swath buffering
- 4× HP45 driver channels (14 primitive + 22 address lines each; topology to be proven on the M0 bench, see `docs/m0-bench.md`)
- Linear encoder input (quadrature, 5 V tolerant)
- RS485 transceiver + 24 V in on a single locking connector (flex-rated cable to the main board)
- 24 V → head voltage buck (~12 V, adjustable for tuning), 3.3 V LDO
- Cartridge contacts: flex PCB or spring pins matched to the HP45 contact pad layout

### `main/`: in the base
- RP2350A, USB-C to the host (or a Pi header)
- 4× TMC2209 (X carriage, paper feed, cutter, service station), UART-configured, sensorless homing on X and the cutter
- Footprint for a 5th driver (v2 tray pick roller)
- Inputs: paper sensors ×3, X endstop, lid switch
- RS485 to the carriage, 24 V input with reverse-polarity + fuse

## Install (Ubuntu 24.04)
```sh
sudo add-apt-repository ppa:kicad/kicad-9.0-releases && sudo apt install kicad
```

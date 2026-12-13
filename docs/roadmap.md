# Roadmap: build v0, then fix what breaks

One machine, one control board, one cheap Linux SBC. Build it, power it up and learn from it. No separate test rigs.

## 1. Frame (plywood, cut on your laser)
- [ ] Order plywood, rods, LM8UU, PETG: see [`order-v0.md`](order-v0.md)
- [ ] Measure the plywood thickness → `SHEET_T`; cut `out/cut/coupon.svg`, pick the snug slot and rod hole →
      `SLOT_W`, `ROD_HOLE`; regenerate (`mechanical/cutfiles.py`)
- [ ] Cut the 10 frame sheets; laminate the side plates (dowel-aligned), glue base/walls (finger joints + doublers)
- [ ] Detail and print: motor mounts, grit-roller bearing carriers, roll cradles, pinch arms, platen, cutter shuttle
- [ ] Print the carriage (tray + back plate), fit LM8UU, slide it on the rods

## 2. Control board (one board, in the base)
Spec: [`electronics/README.md`](../electronics/README.md).
- [ ] Carriage contact PCB (passive: pogo pins for 4 cartridges, FFC connectors, encoder reader). Needs the HP45 pad
      layout: measure a cartridge (flatbed scan at 1200 dpi) and/or the reference TIJ holder's pin block
- [ ] Control board KiCad: schematic → layout → JLCPCB assembled order
- [ ] Bring-up on the real machine: dummy-load jumpers + scope test points first, then one cartridge, then four
      (procedure: [`m0-bench.md`](m0-bench.md))

## 3. Firmware (`firmware/`)
- [ ] Control firmware: steppers (TMC2209 over UART), encoder-triggered firing via PIO, USB link to the SBC
- [ ] Find the working pulse width/VHD; record it and drop the PLACEHOLDER marks
- [ ] Per-slot pulse tuning and nozzle check (works with any cartridge: [`no-drm.md`](no-drm.md))

## 4. Network printer (SBC)
- [ ] `inkframe` host on an Orange Pi Zero 3 (or any Pi-class board): print queue, raster pipeline, USB to the board
- [ ] IPP Everywhere (driverless) so Linux, macOS, Windows, iOS and Android find it on the network
- [ ] PDF input (MuPDF)

## Later
- Alignment calibration print (X/Y per head, bidirectional)
- Service station cap/wipe/spit routine
- Bulk ink (CISS) kit
- Kit costing and cost-down (target ~$400–500 retail), assembly manual
- Tray module (v2 paper input)

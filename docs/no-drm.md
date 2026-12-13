# No DRM

inkframe works with **any cartridge that fits the slot and has the right electrical interface**: genuine,
compatible, remanufactured, refilled or home-filled, with any ink you choose. The printer never asks who made
it. This is a design requirement, not a preference, and it applies to every board, firmware build, host release and kit.

## What that means in practice

| Never | Instead |
|---|---|
| Cartridge authentication, ID chips or allow-lists | A slot fires if something is plugged in. `present()` is informational only. |
| Refusing to print on low/unknown ink | The ink estimate (counted drops) is a hint shown to the user. It never blocks a job. |
| Expiry dates, region codes, "genuine supplies" warnings | Nothing. |
| Firmware updates that remove capability | Updates are optional, open source and reversible. Old firmware stays downloadable. |
| Locked boards | The RP2350's secure boot / OTP key lock is **never enabled** on boards we ship. BOOTSEL is exposed, so anyone can flash their own firmware. |
| Cloud accounts or subscriptions | Everything works offline over USB or the local network. |
| Hidden firing limits tied to a brand | Pulse width is **user-tunable per slot** (`SetFiring`) within the driver hardware's safe range. The only limits protect the printer's transistors. |

## Why the HP45 / TIJ 2.5 format

- **No chip.** TIJ 2.5 cartridges have no authentication electronics: just the nozzle-firing matrix and a few
  sense resistors. There's nothing to lock, even by accident.
- **A big third-party market.** Generic "HP 45 compatible" and remanufactured cartridges are sold widely. Industrial
  TIJ 2.5 cartridges (sold for date/batch coding) come in colors and fast-dry inks, and empty refillable
  cartridges exist.
- **Refilling is legal** in the US. Patent rights end at the first sale (*Impression Products v. Lexmark*, 2017).

Cartridge formats with on-head ASICs and proprietary protocols (most current consumer cartridges) are out of scope:
the problem there is undocumented electronics rather than DRM, and supporting them would mean reverse-engineering
each one.

## Making generic cartridges actually work

Being *allowed* isn't enough. A generic cartridge also has to *fit and fire*:

1. **Mechanical tolerance.** Remanufactured bodies vary by a few tenths of a mm. Pockets have 0.5 mm clearance per
   side, and a spring latch pushes each cartridge onto fixed datums. Position comes from the datums, not a tight fit.
   Head spacing is 624 dots (26.42 mm) to leave room for that clearance.
2. **Firing energy.** Clones can need a longer or shorter pulse. Each slot has its own pulse setting, and the host
   will print a nozzle-check pattern per slot to tune it.
3. **Alignment.** Each cartridge's nozzle position varies slightly, so a printed alignment pattern sets the per-head X/Y
   offsets after any cartridge swap.
4. **Bulk ink (planned).** The carriage pockets are open at the top so a continuous ink supply (tubes from bottles
   on the frame into refillable cartridges) can be added. That's the cheapest way to print with any ink.

## What "any ink" can and can't mean

The printer accepts any ink. Physics still applies: thermal heads boil a film of ink to fire, so water-based ink is
what works. Solvent, pigment-heavy or very thick ink may clog or burn out a cartridge. That costs a cheap cartridge,
never the printer: firing a dead or clogged nozzle doesn't harm the driver board.

## Enforcement

- Code review rule: any change that can stop a print because of *which* cartridge or ink is installed is rejected.
  Real faults (paper out, carriage jam, over-temperature on our own board) are fine to stop on.
- `crates/protocol` has no message that lets a device refuse a cartridge, and `ErrorCode::HeadMissing` is documented
  as informational. Keep it that way.

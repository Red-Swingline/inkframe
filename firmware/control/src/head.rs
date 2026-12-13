// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

// Stubs are unused until the head driver hardware exists.
#![allow(dead_code)]

//! Print head abstraction.
//!
//! **No DRM (docs/no-drm.md):** a slot is never refused. `present()` only tells the user whether
//! something is electrically connected. There's no ID check, no ink counter that blocks, no allow-list.
//! Any cartridge with the right electrical interface fires.
//! HP45 is the first implementation; keeping a trait lets industrial
//! TIJ 2.5 cartridges, or a different head entirely, slot in later.

use inkframe_protocol::COLUMN_BYTES;

pub trait PrintHead {
    /// Physical nozzle count.
    const NOZZLES: usize;

    /// True if something is electrically connected in the slot. Informational only: never gate firing on it.
    fn present(&mut self) -> bool;

    /// Set the firing pulse width, clamped to what the driver hardware can do safely. Returns the
    /// applied value. Per-slot, so a generic cartridge can be tuned without affecting the others.
    fn set_pulse_ns(&mut self, pulse_ns: u16) -> u16;

    /// Fire one column: bit `n` of `column` (LSB-first) fires nozzle `n`. Must complete well inside
    /// one encoder pixel period (~170 µs at 10 in/s, 600 dpi).
    fn fire(&mut self, column: &[u8; COLUMN_BYTES]);
}

/// HP45 / TIJ 2.5: 14 primitives × 22 addresses.
///
/// TODO(bring-up): the PIO program that shifts nozzle data into the driver chain and
/// generates the address/primitive pulse sequence. Pulse width and voltage must be verified
/// against the reference design before connecting a real cartridge, because overdriving
/// destroys nozzles.
pub struct Hp45 {
    pulse_ns: u16,
}

impl Hp45 {
    pub const PRIMITIVES: usize = 14;
    pub const ADDRESSES: usize = 22;
    /// Hardware limits for the pulse. PLACEHOLDERS until bring-up: the upper bound protects the
    /// driver transistors, not the cartridge's maker.
    pub const PULSE_NS_MIN: u16 = 800;
    pub const PULSE_NS_MAX: u16 = 3_000;
    pub const PULSE_NS_DEFAULT: u16 = 1_800;

    pub fn new() -> Self {
        Self { pulse_ns: Self::PULSE_NS_DEFAULT }
    }
}

impl PrintHead for Hp45 {
    const NOZZLES: usize = 300;

    fn present(&mut self) -> bool {
        false
    }

    fn set_pulse_ns(&mut self, pulse_ns: u16) -> u16 {
        self.pulse_ns = pulse_ns.clamp(Self::PULSE_NS_MIN, Self::PULSE_NS_MAX);
        self.pulse_ns
    }

    fn fire(&mut self, _column: &[u8; COLUMN_BYTES]) {
        // Intentionally a no-op until the driver hardware exists.
    }
}

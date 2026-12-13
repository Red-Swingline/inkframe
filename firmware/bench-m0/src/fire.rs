// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! HP45 firing on the bench: 4 primitives (PIO, hardware-timed) × 22 addresses (plain GPIO).
//!
//! Safety design:
//! - The **primitive** pulse is the only thing that heats a nozzle. PIO times it in hardware, so a
//!   CPU stall, interrupt or panic can't stretch it. The CPU only clamps the length before
//!   queuing it.
//! - The **address** (on-head FET gate) is set by the CPU before the pulse and released only
//!   after PIO reports the primitives are off. Interrupts can lengthen an address window, which is
//!   harmless, but they can't reverse the order. "Primitive off before address off" protects the
//!   on-head FET.
//! - If PIO doesn't report back in time, we stop the state machine, force the primitives low,
//!   and only then release the address.

use embassy_rp::gpio::{Level, Output};
use embassy_rp::pio::{
    Common, Config, Direction, Instance, LoadedProgram, ShiftConfig, ShiftDirection, StateMachine,
};
use embassy_rp::pio::Pin as PioPin;
use embassy_rp::pio::program::{InstructionOperands, JmpCondition};
use embassy_rp::clocks;

pub const ADDRESSES: usize = 22;
pub const PRIMITIVES: usize = 4;

/// Pulse limits in ns. PLACEHOLDERS from hobbyist measurements (~2 µs nominal): find the real
/// working value on the bench. Overlong pulses can burn out a nozzle.
pub const PULSE_NS_MIN: u32 = 500;
pub const PULSE_NS_MAX: u32 = 3_000;
pub const PULSE_NS_DEFAULT: u32 = 1_800;

/// Address-to-primitive set-up and primitive-to-address hold times, in ns. These come from the
/// published sequence (~2 µs before, ~3 µs after).
pub const ADDR_SETUP_NS: u32 = 2_000;
pub const ADDR_HOLD_NS: u32 = 3_000;

/// Minimum time between two firings of the same nozzle (~200 µs reported), so we cap the rate.
pub const RATE_HZ_MAX: u32 = 2_000;

/// Cycles from `out pins` to `mov pins, null` that are not in the `jmp` loop. See [`program`].
const PIO_OVERHEAD_CYCLES: u32 = 2;

pub struct FirePio<'d, P: Instance> {
    program: LoadedProgram<'d, P>,
}

impl<'d, P: Instance> FirePio<'d, P> {
    /// PIO program, fed two words per pulse: loop count, then the primitive mask.
    ///
    /// Primitives are high for `count + 2` cycles: `out` sets them, the loop runs `count + 1` times,
    /// and `mov pins, null` clears them. Then it pushes a word to tell the CPU they're off.
    pub fn program(common: &mut Common<'d, P>) -> Self {
        let prg = embassy_rp::pio::program::pio_asm!(
            ".wrap_target"
            "    pull block"
            "    mov x, osr"
            "    pull block"
            "    out pins, 4"
            "hold:"
            "    jmp x-- hold"
            "    mov pins, null"
            "    push block"
            ".wrap"
        );
        Self { program: common.load_program(&prg.program) }
    }
}

pub struct Firing<'d, P: Instance, const SM: usize> {
    sm: StateMachine<'d, P, SM>,
    prims: [PioPin<'d, P>; PRIMITIVES],
    addrs: [Output<'d>; ADDRESSES],
    /// Program start, to jump back to after a forced stop.
    origin: u8,
    pub pulse_ns: u32,
    /// Bit n enables primitive n (GPn).
    pub prim_mask: u8,
    /// `None` cycles all 22 addresses; `Some(a)` fires only address `a` (for scope work).
    pub only_addr: Option<usize>,
    pub faults: u32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, defmt::Format)]
pub enum FireError {
    /// PIO didn't report the pulse finished; it was forced off.
    PioTimeout,
}

impl<'d, P: Instance, const SM: usize> Firing<'d, P, SM> {
    pub fn new(
        mut sm: StateMachine<'d, P, SM>,
        prog: &FirePio<'d, P>,
        prims: [PioPin<'d, P>; PRIMITIVES],
        addrs: [Output<'d>; ADDRESSES],
    ) -> Self {
        let refs = [&prims[0], &prims[1], &prims[2], &prims[3]];
        // Drive low before enabling the outputs, so there's no glitch.
        sm.set_pins(Level::Low, &refs);
        sm.set_pin_dirs(Direction::Out, &refs);

        let mut cfg = Config::default();
        cfg.use_program(&prog.program, &[]);
        cfg.set_out_pins(&refs);
        cfg.shift_out = ShiftConfig { threshold: 32, direction: ShiftDirection::Right, auto_fill: false };
        // Full system clock: 1 cycle = 6.67 ns at 150 MHz.
        cfg.clock_divider = 1u8.into();
        sm.set_config(&cfg);
        sm.set_enable(true);

        Self {
            sm,
            prims,
            addrs,
            origin: prog.program.origin,
            pulse_ns: PULSE_NS_DEFAULT,
            prim_mask: 0b1111,
            only_addr: None,
            faults: 0,
        }
    }

    pub fn set_pulse_ns(&mut self, ns: u32) -> u32 {
        self.pulse_ns = ns.clamp(PULSE_NS_MIN, PULSE_NS_MAX);
        self.pulse_ns
    }

    fn ns_to_cycles(ns: u32) -> u32 {
        // clk_sys ≤ 150 MHz and ns ≤ 3000, so this fits in u64 math without overflow concerns.
        ((clocks::clk_sys_freq() as u64 * ns as u64) / 1_000_000_000) as u32
    }

    fn busy_wait_ns(ns: u32) {
        // `asm::delay` waits at least this many cycles. That's fine here: the windows are minimums.
        cortex_m::asm::delay(Self::ns_to_cycles(ns).max(1));
    }

    /// Fire every enabled primitive once on every selected address (one "cycle" = up to 88 nozzles).
    pub fn fire_cycle(&mut self) -> Result<(), FireError> {
        let pulse_ns = self.pulse_ns.clamp(PULSE_NS_MIN, PULSE_NS_MAX);
        let count = Self::ns_to_cycles(pulse_ns).saturating_sub(PIO_OVERHEAD_CYCLES);
        let mask = (self.prim_mask & 0b1111) as u32;
        let range = match self.only_addr {
            Some(a) if a < ADDRESSES => a..a + 1,
            _ => 0..ADDRESSES,
        };
        for a in range {
            self.addrs[a].set_high();
            Self::busy_wait_ns(ADDR_SETUP_NS);
            let r = self.pulse(count, mask);
            Self::busy_wait_ns(ADDR_HOLD_NS);
            // Only now, with the primitives confirmed (or forced) off.
            self.addrs[a].set_low();
            r?;
        }
        Ok(())
    }

    fn pulse(&mut self, count: u32, mask: u32) -> Result<(), FireError> {
        // Drop any stale "done" word, so it can't be mistaken for this pulse finishing.
        while self.sm.rx().try_pull().is_some() {}
        // The TX FIFO is empty between pulses, so both pushes fit without blocking.
        self.sm.tx().push(count);
        self.sm.tx().push(mask);
        // Expected time is ≤ 3 µs. Give it 50 µs before treating it as a fault.
        let deadline = Self::ns_to_cycles(50_000);
        let mut spins = 0u32;
        loop {
            if self.sm.rx().try_pull().is_some() {
                return Ok(());
            }
            spins += 8; // conservative estimate of cycles per iteration
            if spins > deadline {
                self.force_off();
                self.faults += 1;
                return Err(FireError::PioTimeout);
            }
        }
    }

    /// Stop the state machine and drive the primitives low.
    pub fn force_off(&mut self) {
        self.sm.set_enable(false);
        let refs = [&self.prims[0], &self.prims[1], &self.prims[2], &self.prims[3]];
        self.sm.set_pins(Level::Low, &refs);
        self.sm.clear_fifos();
        self.sm.restart();
        // `restart` keeps the program counter: jump back to the top (waiting for a new pulse).
        let jmp = InstructionOperands::JMP { condition: JmpCondition::Always, address: self.origin }.encode();
        // SAFETY: the state machine is stopped and this is a jump into our own loaded program.
        unsafe { self.sm.exec_instr(jmp) };
        self.sm.set_enable(true);
    }

    pub fn all_addresses_low(&mut self) {
        for a in self.addrs.iter_mut() {
            a.set_low();
        }
    }
}

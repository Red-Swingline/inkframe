// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! inkframe control board firmware.
//!
//! Current state: bring-up skeleton. It boots, blinks a heartbeat and logs over defmt/RTT.
//! Planned tasks:
//! - `encoder`: PIO quadrature decode → 600 dpi position, compare-match triggers `fire`
//! - `heads`:   PIO + DMA nozzle firing for 4× HP45
//! - `link`:    USB CDC to the SBC, COBS frames of `inkframe_protocol::Command`
#![no_std]
#![no_main]

mod head;

use defmt::info;
use embassy_executor::Spawner;
use embassy_rp::block::ImageDef;
use embassy_rp::gpio::{Level, Output};
use embassy_time::Timer;
use head::{Hp45, PrintHead};
use {defmt_rtt as _, panic_probe as _};

/// Tells the RP2350 boot ROM this is a valid secure-mode Arm executable.
#[unsafe(link_section = ".start_block")]
#[used]
pub static IMAGE_DEF: ImageDef = ImageDef::secure_exe();

#[embassy_executor::main]
async fn main(_spawner: Spawner) {
    let p = embassy_rp::init(Default::default());
    info!("inkframe control, protocol v{}", inkframe_protocol::PROTOCOL_VERSION);

    let mut heads = [Hp45::new(), Hp45::new(), Hp45::new(), Hp45::new()];
    for (i, h) in heads.iter_mut().enumerate() {
        info!("head {}: present={}", i, h.present());
    }

    // GPIO25 is the LED on the Pico 2 dev board; the real carriage board will define its own.
    let mut led = Output::new(p.PIN_25, Level::Low);
    loop {
        led.toggle();
        Timer::after_millis(500).await;
    }
}

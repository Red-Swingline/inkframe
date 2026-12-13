// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! inkframe M0 bench firmware: fire one HP45 from a Raspberry Pi Pico 2.
//!
//! Open the USB serial port (`picocom /dev/ttyACM0`) and type `help`. Wiring, parts and the
//! bring-up procedure are in `docs/m0-bench.md`.
//!
//! Pins (Pico 2 / RP2350A):
//! - GP0..GP3: primitives P0..P3 (to driver inputs, each with a 10 kΩ pull-down)
//! - GP4..GP22, GP26..GP28: addresses A1..A22
//! - GP25: on-board LED, lit while armed
#![no_std]
#![no_main]

mod fire;

use core::fmt::Write as _;

use defmt::{info, warn};
use embassy_executor::Spawner;
use embassy_futures::join::join;
use embassy_rp::block::ImageDef;
use embassy_rp::gpio::{Level, Output};
use embassy_rp::peripherals::{PIO0, USB};
use embassy_rp::{bind_interrupts, pio, usb};
use embassy_time::{Duration, Instant, Timer};
use embassy_usb::class::cdc_acm::{CdcAcmClass, State};
use embassy_usb::driver::EndpointError;
use fire::{Firing, FirePio};
use heapless::String;
use {defmt_rtt as _, panic_probe as _};

#[unsafe(link_section = ".start_block")]
#[used]
pub static IMAGE_DEF: ImageDef = ImageDef::secure_exe();

bind_interrupts!(struct Irqs {
    USBCTRL_IRQ => usb::InterruptHandler<USB>;
    PIO0_IRQ_0 => pio::InterruptHandler<PIO0>;
});

/// Longest a single `fire`/`sweep` step may run, so one typo can't keep heads firing for minutes.
const MAX_BURST: Duration = Duration::from_secs(10);

#[embassy_executor::main]
async fn main(_spawner: Spawner) {
    let p = embassy_rp::init(Default::default());

    // Address outputs first, all low, before anything else can run.
    let addrs = [
        Output::new(p.PIN_4, Level::Low),
        Output::new(p.PIN_5, Level::Low),
        Output::new(p.PIN_6, Level::Low),
        Output::new(p.PIN_7, Level::Low),
        Output::new(p.PIN_8, Level::Low),
        Output::new(p.PIN_9, Level::Low),
        Output::new(p.PIN_10, Level::Low),
        Output::new(p.PIN_11, Level::Low),
        Output::new(p.PIN_12, Level::Low),
        Output::new(p.PIN_13, Level::Low),
        Output::new(p.PIN_14, Level::Low),
        Output::new(p.PIN_15, Level::Low),
        Output::new(p.PIN_16, Level::Low),
        Output::new(p.PIN_17, Level::Low),
        Output::new(p.PIN_18, Level::Low),
        Output::new(p.PIN_19, Level::Low),
        Output::new(p.PIN_20, Level::Low),
        Output::new(p.PIN_21, Level::Low),
        Output::new(p.PIN_22, Level::Low),
        Output::new(p.PIN_26, Level::Low),
        Output::new(p.PIN_27, Level::Low),
        Output::new(p.PIN_28, Level::Low),
    ];
    let mut led = Output::new(p.PIN_25, Level::Low);

    let pio::Pio { mut common, sm0, .. } = pio::Pio::new(p.PIO0, Irqs);
    let prog = FirePio::program(&mut common);
    let prims = [
        common.make_pio_pin(p.PIN_0),
        common.make_pio_pin(p.PIN_1),
        common.make_pio_pin(p.PIN_2),
        common.make_pio_pin(p.PIN_3),
    ];
    let mut firing = Firing::new(sm0, &prog, prims, addrs);
    info!("inkframe bench-m0 ready; disarmed");

    // USB CDC-ACM serial. 0x1209/0x0001 is the pid.codes test ID, for development only.
    let driver = usb::Driver::new(p.USB, Irqs);
    let mut config = embassy_usb::Config::new(0x1209, 0x0001);
    config.manufacturer = Some("inkframe");
    config.product = Some("inkframe bench-m0");
    config.max_power = 100;
    let mut config_desc = [0u8; 256];
    let mut bos_desc = [0u8; 256];
    let mut msos_desc = [0u8; 0];
    let mut control_buf = [0u8; 64];
    let mut state = State::new();
    let mut builder = embassy_usb::Builder::new(
        driver,
        config,
        &mut config_desc,
        &mut bos_desc,
        &mut msos_desc,
        &mut control_buf,
    );
    let mut class = CdcAcmClass::new(&mut builder, &mut state, 64);
    let mut usb_dev = builder.build();

    let shell = async {
        let mut sh = Shell { armed: false, rate_hz: 500 };
        loop {
            class.wait_connection().await;
            info!("serial connected");
            let _ = sh.session(&mut class, &mut firing, &mut led).await;
            // Disconnected: always disarm.
            sh.armed = false;
            led.set_low();
            firing.all_addresses_low();
            warn!("serial disconnected; disarmed");
        }
    };
    join(usb_dev.run(), shell).await;
}

struct Shell {
    armed: bool,
    rate_hz: u32,
}

type Class<'d> = CdcAcmClass<'d, usb::Driver<'d, USB>>;
type Fire<'d> = Firing<'d, PIO0, 0>;
type Out = String<256>;

impl Shell {
    async fn session(
        &mut self,
        class: &mut Class<'_>,
        firing: &mut Fire<'_>,
        led: &mut Output<'_>,
    ) -> Result<(), EndpointError> {
        send(class, "\r\ninkframe bench-m0. Type `help`. DISARMED.\r\n> ").await?;
        let mut line: String<64> = String::new();
        let mut buf = [0u8; 64];
        loop {
            let n = class.read_packet(&mut buf).await?;
            for &b in &buf[..n] {
                match b {
                    b'\r' | b'\n' => {
                        send(class, "\r\n").await?;
                        let mut out = Out::new();
                        self.run(line.trim(), firing, led, class, &mut out).await?;
                        send(class, &out).await?;
                        send(class, "> ").await?;
                        line.clear();
                    }
                    0x08 | 0x7f => {
                        if line.pop().is_some() {
                            send(class, "\x08 \x08").await?;
                        }
                    }
                    0x20..=0x7e => {
                        if line.push(b as char).is_ok() {
                            class.write_packet(&[b]).await?;
                        }
                    }
                    _ => {}
                }
            }
        }
    }

    async fn run(
        &mut self,
        cmd: &str,
        firing: &mut Fire<'_>,
        led: &mut Output<'_>,
        class: &mut Class<'_>,
        out: &mut Out,
    ) -> Result<(), EndpointError> {
        let mut it = cmd.split_whitespace();
        let Some(word) = it.next() else { return Ok(()) };
        let arg = |s: Option<&str>| s.and_then(|v| v.parse::<u32>().ok());
        match word {
            "help" => {
                send(class, HELP).await?;
            }
            "status" => self.status(firing, out),
            "arm" => {
                self.armed = true;
                led.set_high();
                let _ = write!(out, "ARMED. Primitives will pulse on `fire`/`sweep`.\r\n");
            }
            "disarm" => {
                self.armed = false;
                led.set_low();
                let _ = write!(out, "disarmed\r\n");
            }
            "pulse" => match arg(it.next()) {
                Some(ns) => {
                    let got = firing.set_pulse_ns(ns);
                    let _ = write!(out, "pulse = {} ns{}\r\n", got, if got != ns { " (clamped)" } else { "" });
                }
                None => usage(out, "pulse <ns>"),
            },
            "mask" => match arg(it.next()) {
                Some(m) if m <= 0b1111 => {
                    firing.prim_mask = m as u8;
                    let _ = write!(out, "primitive mask = {:04b} (bit n = GPn)\r\n", m);
                }
                _ => usage(out, "mask <0-15>"),
            },
            "addr" => match it.next() {
                Some("all") => {
                    firing.only_addr = None;
                    let _ = write!(out, "addresses: all 22\r\n");
                }
                v => match arg(v) {
                    Some(a) if (1..=fire::ADDRESSES as u32).contains(&a) => {
                        firing.only_addr = Some(a as usize - 1);
                        let _ = write!(out, "address: A{} only\r\n", a);
                    }
                    _ => usage(out, "addr <1-22|all>"),
                },
            },
            "rate" => match arg(it.next()) {
                Some(hz) if (1..=fire::RATE_HZ_MAX).contains(&hz) => {
                    self.rate_hz = hz;
                    let _ = write!(out, "rate = {} Hz\r\n", hz);
                }
                _ => {
                    let _ = write!(out, "usage: rate <1-{}>\r\n", fire::RATE_HZ_MAX);
                }
            },
            "fire" => match arg(it.next()) {
                Some(n) if n > 0 => {
                    if self.check_armed(out) {
                        self.burst(firing, n, out).await;
                    }
                }
                _ => usage(out, "fire <cycles>"),
            },
            "sweep" => match (arg(it.next()), arg(it.next()), arg(it.next()), arg(it.next())) {
                (Some(from), Some(to), Some(step), Some(n)) if step > 0 && from <= to => {
                    if self.check_armed(out) {
                        let mut ns = from;
                        while ns <= to {
                            let got = firing.set_pulse_ns(ns);
                            let mut o = Out::new();
                            let _ = write!(o, "pulse {} ns: ", got);
                            send(class, &o).await?;
                            o.clear();
                            if !self.burst(firing, n, &mut o).await {
                                send(class, &o).await?;
                                break;
                            }
                            send(class, &o).await?;
                            // Pause so you can slide the paper and see each step as its own band.
                            Timer::after_secs(1).await;
                            ns += step;
                        }
                    }
                }
                _ => usage(out, "sweep <from_ns> <to_ns> <step_ns> <cycles>"),
            },
            _ => {
                let _ = write!(out, "unknown command `{}`; try `help`\r\n", word);
            }
        }
        Ok(())
    }

    fn check_armed(&self, out: &mut Out) -> bool {
        if !self.armed {
            let _ = write!(out, "disarmed: type `arm` first\r\n");
        }
        self.armed
    }

    /// Fire `n` cycles at `rate_hz`. Returns false if it stopped early.
    async fn burst(&mut self, firing: &mut Fire<'_>, n: u32, out: &mut Out) -> bool {
        let period = Duration::from_hz(self.rate_hz as u64);
        let start = Instant::now();
        let mut next = start;
        for i in 0..n {
            if Instant::now() - start > MAX_BURST {
                let _ = write!(out, "stopped after {} cycles (10 s limit)\r\n", i);
                return false;
            }
            if let Err(e) = firing.fire_cycle() {
                warn!("fire fault: {}", e);
                self.armed = false;
                let _ = write!(out, "FAULT {:?} on cycle {}: forced off and DISARMED\r\n", e, i);
                return false;
            }
            next += period;
            Timer::at(next).await;
        }
        let _ = write!(out, "fired {} cycles\r\n", n);
        true
    }

    fn status(&self, firing: &Fire<'_>, out: &mut Out) {
        let _ = write!(
            out,
            "armed={} pulse={} ns mask={:04b} addr={} rate={} Hz faults={}\r\n",
            self.armed,
            firing.pulse_ns,
            firing.prim_mask,
            match firing.only_addr {
                Some(_) => "single",
                None => "all",
            },
            self.rate_hz,
            firing.faults,
        );
        if let Some(a) = firing.only_addr {
            let _ = write!(out, "single address = A{}\r\n", a + 1);
        }
    }
}

fn usage(out: &mut Out, s: &str) {
    let _ = write!(out, "usage: {}\r\n", s);
}

async fn send(class: &mut Class<'_>, s: &str) -> Result<(), EndpointError> {
    for chunk in s.as_bytes().chunks(64) {
        class.write_packet(chunk).await?;
    }
    // A full 64-byte packet needs a zero-length packet after it to end the transfer.
    if s.len().is_multiple_of(64) && !s.is_empty() {
        class.write_packet(&[]).await?;
    }
    Ok(())
}

const HELP: &str = "\
commands:\r
  status                      show settings\r
  arm | disarm                enable firing (LED on while armed)\r
  pulse <ns>                  primitive pulse width, clamped 500..3000\r
  mask <0-15>                 which primitives fire (bit n = GPn)\r
  addr <1-22|all>             cycle all addresses, or hold one (scope work)\r
  rate <hz>                   cycles per second, max 2000\r
  fire <cycles>               fire every selected nozzle <cycles> times\r
  sweep <from> <to> <step> <cycles>   fire a burst at each pulse width\r
Disconnecting the serial port disarms.\r
";

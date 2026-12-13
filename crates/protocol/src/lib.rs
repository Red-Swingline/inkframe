// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! Wire protocol shared by the host, main board and carriage board.
//!
//! **No DRM (see docs/no-drm.md):** nothing in this protocol lets a device refuse a cartridge, ink or
//! refill. Head problems are reported as information; the host and user decide what to do.
//!
//! Frames are postcard-serialized and COBS-encoded, so a `0x00` byte always marks a frame
//! boundary on USB CDC and RS485.
#![no_std]

use serde::{Deserialize, Serialize};

/// Protocol version. Bump it on any incompatible change; devices reject mismatches in `Hello`.
pub const PROTOCOL_VERSION: u16 = 1;

/// Number of nozzles in one HP45-class head.
pub const NOZZLES_PER_HEAD: usize = 300;

/// Bytes needed to hold one firing column (one bit per nozzle, LSB first = nozzle 0).
pub const COLUMN_BYTES: usize = NOZZLES_PER_HEAD.div_ceil(8);

/// Largest frame on the wire, including the COBS overhead. Sized for a `SwathData`
/// chunk of 16 columns.
pub const MAX_FRAME: usize = 1024;

/// Columns per `SwathData` message.
pub const COLUMNS_PER_CHUNK: usize = 16;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum Direction {
    /// Carriage moving away from the service station.
    Forward,
    Reverse,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum Board {
    Main,
    Carriage,
}

/// Host → device commands. `seq` is echoed in the matching [`Response`].
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub enum Command<'a> {
    Hello { seq: u16, version: u16 },
    /// Home the carriage against its endstop and zero the encoder.
    Home { seq: u16 },
    /// Advance the paper by this many microns (negative = reverse).
    FeedPaper { seq: u16, microns: i32 },
    /// Cut the paper at the cut line: one full cutter stroke, then re-park the cutter. The host
    /// feeds the page end to the cut line first and back-feeds afterwards; see docs/architecture.md.
    Cut { seq: u16 },
    /// Firing energy for one cartridge slot. Generic and remanufactured cartridges can need a different
    /// pulse than OEM ones, so this is user-tunable per slot (the host keeps the profile).
    /// The device clamps to the hardware's safe range and reports the value it used.
    SetFiring { seq: u16, head: u8, pulse_ns: u16, dead_time_ns: u16 },
    /// Move the carriage over the service station and cap the heads.
    Park { seq: u16 },
    /// Fire every nozzle `drops` times into the spittoon.
    Spit { seq: u16, drops: u16 },
    /// Swath bitmap for one head. Sent in chunks before `PrintPass`.
    SwathData {
        seq: u16,
        pass_id: u16,
        head: u8,
        /// Index of the first column in this chunk, relative to the head's `x_start`.
        column_offset: u16,
        #[serde(borrow)]
        columns: &'a [u8],
    },
    /// Describes where one head's swath starts. Sent once per head per pass.
    HeadWindow { seq: u16, pass_id: u16, head: u8, x_start_dots: u32, columns: u16 },
    /// Run one carriage pass. The carriage board fires from encoder position.
    PrintPass { seq: u16, pass_id: u16, direction: Direction, x_from_dots: u32, x_to_dots: u32 },
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum ErrorCode {
    BadVersion,
    BadFrame,
    NotHomed,
    BufferFull,
    UnknownPass,
    /// Nothing electrically detected in a slot (open circuit). Informational: printing still runs,
    /// and the other heads are unaffected.
    HeadMissing,
    PaperOut,
    /// The cutter didn't reach its end stop (jammed or blade dull).
    CutterJam,
    Busy,
}

/// Device → host.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum Response {
    HelloAck { seq: u16, version: u16, board: Board },
    Ok { seq: u16 },
    Error { seq: u16, code: ErrorCode },
    /// Unsolicited: a pass has finished.
    PassDone { pass_id: u16 },
    /// Reply to `SetFiring`: the values actually applied after clamping.
    FiringApplied { seq: u16, head: u8, pulse_ns: u16, dead_time_ns: u16 },
}

pub use postcard::Error;

/// Serialize and COBS-encode `msg` into `buf`, returning the frame including its trailing `0x00`.
pub fn encode<'b, T: Serialize>(msg: &T, buf: &'b mut [u8]) -> Result<&'b mut [u8], Error> {
    postcard::to_slice_cobs(msg, buf)
}

/// Decode one COBS frame in place. `frame` may include the trailing `0x00`.
pub fn decode<'a, T: Deserialize<'a>>(frame: &'a mut [u8]) -> Result<T, Error> {
    postcard::from_bytes_cobs(frame)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn round_trip_swath_chunk() {
        let cols = [0xA5u8; COLUMN_BYTES * COLUMNS_PER_CHUNK];
        let cmd = Command::SwathData { seq: 7, pass_id: 3, head: 2, column_offset: 32, columns: &cols };
        let mut buf = [0u8; MAX_FRAME];
        let n = encode(&cmd, &mut buf).unwrap().len();
        assert!(n <= MAX_FRAME);
        assert_eq!(buf[n - 1], 0, "frame must end with the COBS delimiter");
        assert!(buf[..n - 1].iter().all(|&b| b != 0));
        let back: Command = decode(&mut buf[..n]).unwrap();
        assert_eq!(back, cmd);
    }

    #[test]
    fn round_trip_response() {
        let r = Response::Error { seq: 9, code: ErrorCode::PaperOut };
        let mut buf = [0u8; 64];
        let n = encode(&r, &mut buf).unwrap().len();
        assert_eq!(decode::<Response>(&mut buf[..n]).unwrap(), r);
    }
}

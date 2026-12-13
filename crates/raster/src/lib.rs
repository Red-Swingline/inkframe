// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! Host-side image pipeline: RGB page → CMYK planes → halftoned dot bitmaps → per-head swaths.
//!
//! Everything here is pure and deterministic, so it can be tested without hardware.

pub mod bitmap;
pub mod color;
pub mod halftone;
pub mod swath;

pub use bitmap::Bitmap;
pub use color::{separate, CmykPlanes, Plane, RgbImage};
pub use halftone::floyd_steinberg;
pub use swath::{plan, HeadSwath, Pass, PlanConfig};

/// Native addressable resolution of an HP45 head, in dots per inch.
pub const DPI: u32 = 600;

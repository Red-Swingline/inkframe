// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! Naive device-independent RGB → CMYK separation with gray-component replacement (GCR).
//!
//! This is a placeholder until per-paper ICC profiles exist. It's good enough for bring-up and test prints.

/// 8-bit sRGB image, row-major, 3 bytes per pixel.
#[derive(Clone)]
pub struct RgbImage {
    pub width: usize,
    pub height: usize,
    pub data: Vec<u8>,
}

impl RgbImage {
    pub fn new(width: usize, height: usize, data: Vec<u8>) -> Self {
        assert_eq!(data.len(), width * height * 3, "RGB buffer size mismatch");
        Self { width, height, data }
    }

    pub fn filled(width: usize, height: usize, rgb: [u8; 3]) -> Self {
        Self::new(width, height, rgb.repeat(width * height))
    }
}

/// One ink channel at 8 bits per pixel: 0 = no ink, 255 = full coverage.
#[derive(Clone)]
pub struct Plane {
    pub width: usize,
    pub height: usize,
    pub data: Vec<u8>,
}

/// Planes in head order: cyan, magenta, yellow, black.
pub struct CmykPlanes(pub [Plane; 4]);

/// Fraction of the gray component moved from CMY into K (0 = none, 1 = full GCR).
const GCR: f32 = 0.85;

/// Convert one pixel. Returns ink amounts in head order (C, M, Y, K).
pub fn rgb_to_cmyk([r, g, b]: [u8; 3]) -> [u8; 4] {
    let (c, m, y) = (1.0 - r as f32 / 255.0, 1.0 - g as f32 / 255.0, 1.0 - b as f32 / 255.0);
    let k = c.min(m).min(y) * GCR;
    let to_u8 = |v: f32| (v.clamp(0.0, 1.0) * 255.0).round() as u8;
    [to_u8(c - k), to_u8(m - k), to_u8(y - k), to_u8(k)]
}

pub fn separate(img: &RgbImage) -> CmykPlanes {
    let n = img.width * img.height;
    let mut out: [Vec<u8>; 4] = std::array::from_fn(|_| Vec::with_capacity(n));
    for px in img.data.chunks_exact(3) {
        let ink = rgb_to_cmyk([px[0], px[1], px[2]]);
        for (plane, v) in out.iter_mut().zip(ink) {
            plane.push(v);
        }
    }
    CmykPlanes(out.map(|data| Plane { width: img.width, height: img.height, data }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn white_uses_no_ink() {
        assert_eq!(rgb_to_cmyk([255, 255, 255]), [0, 0, 0, 0]);
    }

    #[test]
    fn black_is_mostly_k() {
        let [c, m, y, k] = rgb_to_cmyk([0, 0, 0]);
        assert!(k > 200);
        assert_eq!((c, m, y), (38, 38, 38)); // the remaining 15% rich black
    }

    #[test]
    fn primaries_map_to_single_inks() {
        assert_eq!(rgb_to_cmyk([0, 255, 255]), [255, 0, 0, 0]);
        assert_eq!(rgb_to_cmyk([255, 0, 255]), [0, 255, 0, 0]);
        assert_eq!(rgb_to_cmyk([255, 255, 0]), [0, 0, 255, 0]);
    }
}

// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! Halftoning: 8-bit ink coverage → 1-bit drop placement.

use crate::{Bitmap, Plane};

/// Serpentine Floyd–Steinberg error diffusion.
///
/// Serpentine order (alternating scan direction per row) avoids the diagonal "worm" artifacts of
/// plain raster order. It's deterministic, so identical input gives identical drops.
pub fn floyd_steinberg(plane: &Plane) -> Bitmap {
    let (w, h) = (plane.width, plane.height);
    let mut out = Bitmap::new(w, h);
    // Two rows of accumulated error, padded by one on each side.
    let mut cur = vec![0f32; w + 2];
    let mut next = vec![0f32; w + 2];

    for y in 0..h {
        let ltr = y % 2 == 0;
        for i in 0..w {
            let x = if ltr { i } else { w - 1 - i };
            let want = plane.data[y * w + x] as f32 + cur[x + 1];
            let on = want >= 128.0;
            if on {
                out.set(x, y, true);
            }
            let err = want - if on { 255.0 } else { 0.0 };
            // Index of the pixel "ahead" and "behind" in the current scan direction, in padded coordinates.
            let (ahead, behind) = if ltr { (x + 2, x) } else { (x, x + 2) };
            cur[ahead] += err * 7.0 / 16.0;
            next[behind] += err * 3.0 / 16.0;
            next[x + 1] += err * 5.0 / 16.0;
            next[ahead] += err * 1.0 / 16.0;
        }
        std::mem::swap(&mut cur, &mut next);
        next.fill(0.0);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn flat(w: usize, h: usize, v: u8) -> Plane {
        Plane { width: w, height: h, data: vec![v; w * h] }
    }

    #[test]
    fn extremes_are_exact() {
        assert_eq!(floyd_steinberg(&flat(50, 20, 0)).count_ones(), 0);
        assert_eq!(floyd_steinberg(&flat(50, 20, 255)).count_ones(), 1000);
    }

    #[test]
    fn coverage_matches_tone() {
        for tone in [32u8, 64, 128, 192] {
            let bm = floyd_steinberg(&flat(200, 200, tone));
            let got = bm.count_ones() as f64 / 40_000.0;
            let want = tone as f64 / 255.0;
            assert!((got - want).abs() < 0.01, "tone {tone}: coverage {got:.4} vs {want:.4}");
        }
    }
}

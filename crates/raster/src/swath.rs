// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! Swath planning: slice per-color dot bitmaps into carriage passes and per-head nozzle columns.
//!
//! ## Head model (HP45-class)
//! Nozzles are numbered 0..N from the top of the swath (the paper's leading edge), 1 dot apart vertically.
//! Even nozzles sit in column A. Odd nozzles sit in column B, which trails column A by
//! `column_gap_dots` along X. So at carriage *firing position* `p` (in head-local dots), column A
//! deposits onto pixel column `p` and column B onto pixel column `p - column_gap_dots`.
//!
//! Each head also has a calibrated X/Y offset relative to head 0, measured from an alignment print.

use crate::Bitmap;
use inkframe_protocol::{COLUMN_BYTES, NOZZLES_PER_HEAD};

#[derive(Debug, Clone)]
pub struct PlanConfig {
    pub nozzles: usize,
    /// X distance between the two nozzle columns, in dots. **To be measured on a real HP45.**
    pub column_gap_dots: u32,
    /// Per-head X position of nozzle column A relative to the carriage reference, in dots.
    pub head_x_offset_dots: Vec<u32>,
    /// Per-head vertical misalignment in rows (positive = head sits lower on the page).
    pub head_y_offset_rows: Vec<i32>,
    /// Carriage encoder position (dots) at which head 0 is over the page's left edge.
    pub page_x_origin_dots: u32,
    /// Rows the paper advances between passes. Equal to `nozzles` for single-pass. Smaller values
    /// (shingling) need nozzle masking, which isn't implemented yet.
    pub advance_rows: usize,
}

impl PlanConfig {
    /// Defaults for four HP45 cartridges at a 624-dot (26.42 mm) pitch, matching `HEAD_PITCH_DOTS` in
    /// mechanical/params.py. Per-head offsets are refined by the alignment print.
    pub fn hp45_cmyk() -> Self {
        Self {
            nozzles: NOZZLES_PER_HEAD,
            column_gap_dots: 4,
            head_x_offset_dots: vec![0, 624, 1248, 1872],
            head_y_offset_rows: vec![0; 4],
            page_x_origin_dots: 0,
            advance_rows: NOZZLES_PER_HEAD,
        }
    }
}

/// The columns one head fires during a pass.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct HeadSwath {
    pub head: u8,
    /// Carriage encoder position (dots) of the first column.
    pub x_start_dots: u32,
    /// One bitmask per firing position. Bit `n` (LSB-first within each byte) = fire nozzle `n`.
    pub columns: Vec<[u8; COLUMN_BYTES]>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Pass {
    pub id: u16,
    /// Page row under nozzle 0 of head 0 during this pass. The main board feeds paper by the
    /// difference between consecutive passes' `y_top`. Negative when heads are Y-offset.
    pub y_top: i64,
    /// Only heads with at least one drop. Empty heads are omitted.
    pub heads: Vec<HeadSwath>,
}

/// Plan all passes for a page. `planes` are in head order (head `i` prints `planes[i]`).
/// Passes with no drops at all are skipped; the paper feed absorbs the gap.
pub fn plan(planes: &[Bitmap], cfg: &PlanConfig) -> Vec<Pass> {
    assert!(cfg.nozzles <= NOZZLES_PER_HEAD);
    assert!(cfg.advance_rows == cfg.nozzles, "shingling (advance < nozzles) not implemented yet");
    assert!(planes.len() <= cfg.head_x_offset_dots.len() && planes.len() <= cfg.head_y_offset_rows.len());
    let height = planes.iter().map(Bitmap::height).max().unwrap_or(0);

    // Head h covers page rows [y_top + off_h, y_top + off_h + nozzles). Start low enough that the
    // head with the largest offset still covers row 0, and stop once even the smallest offset is past the page.
    let offs = &cfg.head_y_offset_rows[..planes.len()];
    let min_y_off = offs.iter().copied().min().unwrap_or(0) as i64;
    let max_y_off = offs.iter().copied().max().unwrap_or(0) as i64;
    let mut y_top = -max_y_off;
    let mut passes = Vec::new();

    while y_top + min_y_off < height as i64 {
        let heads: Vec<HeadSwath> = planes
            .iter()
            .enumerate()
            .filter_map(|(h, bm)| head_swath(bm, h, y_top + cfg.head_y_offset_rows[h] as i64, cfg))
            .collect();
        if !heads.is_empty() {
            passes.push(Pass { id: passes.len() as u16, y_top, heads });
        }
        y_top += cfg.advance_rows as i64;
    }
    passes
}

fn head_swath(bm: &Bitmap, head: usize, row0: i64, cfg: &PlanConfig) -> Option<HeadSwath> {
    let gap = cfg.column_gap_dots as i64;
    let positions = bm.width() as i64 + gap;
    let mut columns: Vec<[u8; COLUMN_BYTES]> = (0..positions)
        .map(|p| {
            let mut col = [0u8; COLUMN_BYTES];
            for n in 0..cfg.nozzles {
                let px = if n % 2 == 0 { p } else { p - gap };
                if bm.get(px, row0 + n as i64) {
                    col[n / 8] |= 1 << (n % 8);
                }
            }
            col
        })
        .collect();

    let is_blank = |c: &[u8; COLUMN_BYTES]| c.iter().all(|&b| b == 0);
    let first = columns.iter().position(|c| !is_blank(c))?;
    let last = columns.iter().rposition(|c| !is_blank(c)).unwrap();
    columns.truncate(last + 1);
    columns.drain(..first);

    Some(HeadSwath {
        head: head as u8,
        x_start_dots: cfg.page_x_origin_dots + cfg.head_x_offset_dots[head] + first as u32,
        columns,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cfg(nozzles: usize, gap: u32) -> PlanConfig {
        PlanConfig {
            nozzles,
            column_gap_dots: gap,
            head_x_offset_dots: vec![0, 100],
            head_y_offset_rows: vec![0, 0],
            page_x_origin_dots: 1000,
            advance_rows: nozzles,
        }
    }

    fn fires(col: &[u8; COLUMN_BYTES], n: usize) -> bool {
        col[n / 8] & (1 << (n % 8)) != 0
    }

    #[test]
    fn default_pitch_matches_cad() {
        let params = include_str!("../../../mechanical/params.py");
        let line = params.lines().find(|l| l.starts_with("HEAD_PITCH_DOTS")).expect("HEAD_PITCH_DOTS in params.py");
        let dots: u32 = line.split('=').nth(1).unwrap().split('#').next().unwrap().trim().parse().unwrap();
        let cfg = PlanConfig::hp45_cmyk();
        for (i, &x) in cfg.head_x_offset_dots.iter().enumerate() {
            assert_eq!(x, dots * i as u32, "head {i} offset disagrees with mechanical/params.py");
        }
    }

    #[test]
    fn blank_page_has_no_passes() {
        assert!(plan(&[Bitmap::new(100, 1000)], &cfg(300, 4)).is_empty());
    }

    #[test]
    fn even_and_odd_nozzles_are_staggered_by_column_gap() {
        let mut bm = Bitmap::new(50, 10);
        bm.set(10, 0, true); // row 0 → even nozzle 0, column A
        bm.set(10, 1, true); // row 1 → odd nozzle 1, column B (fires `gap` positions later)
        let passes = plan(&[bm], &cfg(8, 4));
        assert_eq!(passes.len(), 1);
        let s = &passes[0].heads[0];
        assert_eq!(s.x_start_dots, 1000 + 10);
        assert_eq!(s.columns.len(), 5);
        assert!(fires(&s.columns[0], 0) && !fires(&s.columns[0], 1));
        assert!(fires(&s.columns[4], 1) && !fires(&s.columns[4], 0));
    }

    #[test]
    fn every_dot_is_printed_exactly_once() {
        let mut planes = vec![Bitmap::new(37, 53), Bitmap::new(37, 53)];
        for (i, bm) in planes.iter_mut().enumerate() {
            for y in 0..53 {
                for x in 0..37 {
                    if (x * 7 + y * 3 + i) % 5 == 0 {
                        bm.set(x, y, true);
                    }
                }
            }
        }
        let mut c = cfg(8, 3);
        c.head_y_offset_rows = vec![0, -3];
        let passes = plan(&planes, &c);

        // Reconstruct each plane from the passes and compare.
        for (h, original) in planes.iter().enumerate() {
            let mut rebuilt = Bitmap::new(37, 53);
            for pass in &passes {
                let Some(s) = pass.heads.iter().find(|s| s.head as usize == h) else { continue };
                let local0 = s.x_start_dots - c.page_x_origin_dots - c.head_x_offset_dots[h];
                for (i, col) in s.columns.iter().enumerate() {
                    let p = (local0 as usize + i) as i64;
                    for n in 0..c.nozzles {
                        if fires(col, n) {
                            let x = if n % 2 == 0 { p } else { p - c.column_gap_dots as i64 };
                            let y = pass.y_top + c.head_y_offset_rows[h] as i64 + n as i64;
                            assert!(!rebuilt.get(x, y), "dot ({x},{y}) printed twice");
                            rebuilt.set(x as usize, y as usize, true);
                        }
                    }
                }
            }
            assert_eq!(&rebuilt, original, "head {h}");
        }
    }

    #[test]
    fn head_x_offset_shifts_start() {
        let mut k = Bitmap::new(20, 4);
        k.set(0, 0, true);
        let passes = plan(&[Bitmap::new(20, 4), k], &cfg(8, 2));
        assert_eq!(passes[0].heads.len(), 1);
        assert_eq!(passes[0].heads[0].head, 1);
        assert_eq!(passes[0].heads[0].x_start_dots, 1000 + 100);
    }
}

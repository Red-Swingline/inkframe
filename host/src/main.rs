// SPDX-FileCopyrightText: 2026 the inkframe contributors
// SPDX-License-Identifier: Apache-2.0

//! `inkframe plan <image> [out_dir]`: run the full host pipeline on an image (assumed to be at
//! 600 dpi) and write per-ink dot previews plus pass statistics. No printer needed.

use anyhow::{bail, Context, Result};
use inkframe_raster::{floyd_steinberg, plan, separate, Bitmap, PlanConfig, RgbImage, DPI};
use std::path::Path;

const INKS: [(&str, [u8; 3]); 4] =
    [("cyan", [0, 174, 239]), ("magenta", [236, 0, 140]), ("yellow", [255, 230, 0]), ("black", [0, 0, 0])];

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.iter().map(String::as_str).collect::<Vec<_>>().as_slice() {
        ["plan", input] => run_plan(Path::new(input), Path::new("out")),
        ["plan", input, out] => run_plan(Path::new(input), Path::new(out)),
        _ => bail!("usage: inkframe plan <image> [out_dir]"),
    }
}

fn run_plan(input: &Path, out: &Path) -> Result<()> {
    let img = image::open(input).with_context(|| format!("opening {}", input.display()))?.to_rgb8();
    let (w, h) = (img.width() as usize, img.height() as usize);
    println!(
        "{}: {w}×{h} px = {:.2}\"×{:.2}\" at {DPI} dpi",
        input.display(),
        w as f32 / DPI as f32,
        h as f32 / DPI as f32
    );

    let planes = separate(&RgbImage::new(w, h, img.into_raw()));
    let dots: Vec<Bitmap> = planes.0.iter().map(floyd_steinberg).collect();

    std::fs::create_dir_all(out)?;
    for ((name, rgb), bm) in INKS.iter().zip(&dots) {
        let path = out.join(format!("{name}.png"));
        preview(bm, *rgb).save(&path)?;
        println!("  {name:<8} {:>9} drops  → {}", bm.count_ones(), path.display());
    }
    let composite = out.join("composite.png");
    composite_preview(&dots).save(&composite)?;
    println!("  composite preview → {}", composite.display());

    let cfg = PlanConfig::hp45_cmyk();
    let passes = plan(&dots, &cfg);
    let cols: usize = passes.iter().flat_map(|p| &p.heads).map(|s| s.columns.len()).sum();
    println!(
        "{} passes, {} head-swaths, {} firing columns ({:.1} KiB of nozzle data)",
        passes.len(),
        passes.iter().map(|p| p.heads.len()).sum::<usize>(),
        cols,
        (cols * inkframe_protocol::COLUMN_BYTES) as f32 / 1024.0
    );
    Ok(())
}

fn preview(bm: &Bitmap, ink: [u8; 3]) -> image::RgbImage {
    image::RgbImage::from_fn(bm.width() as u32, bm.height() as u32, |x, y| {
        image::Rgb(if bm.get(x as i64, y as i64) { ink } else { [255; 3] })
    })
}

/// Subtractive mix of all inks: each drop multiplies the paper white by the ink's color.
fn composite_preview(dots: &[Bitmap]) -> image::RgbImage {
    let (w, h) = (dots[0].width() as u32, dots[0].height() as u32);
    image::RgbImage::from_fn(w, h, |x, y| {
        let mut px = [255u16; 3];
        for ((_, ink), bm) in INKS.iter().zip(dots) {
            if bm.get(x as i64, y as i64) {
                for c in 0..3 {
                    px[c] = px[c] * ink[c] as u16 / 255;
                }
            }
        }
        image::Rgb(px.map(|v| v as u8))
    })
}


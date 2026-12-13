# inkframe: notes for contributors and agents

- **No DRM, ever.** Read `docs/no-drm.md`. Never add code that refuses, degrades or nags about a cartridge or ink
  because of who made it, an ID, an ink count or a date. Never enable RP2350 secure boot / OTP locking. Head status
  is informational only.
- `mechanical/params.py` is the source of truth for dimensions. After changing it, run `.venv/bin/python check.py`
  (collisions) and `export_web.py` (viewer). `HEAD_PITCH_DOTS` must match `PlanConfig::hp45_cmyk()`, and a Rust
  test enforces that.
- Rust: `cargo test` at the root covers the host and the shared crates. The firmware builds separately:
  `cd firmware/carriage && cargo build --release` (same for `firmware/bench-m0`).
- Values marked `MEASURE` / `PLACEHOLDER` haven't been verified on hardware. Don't treat them as facts.

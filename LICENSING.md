# Licensing

| What | License | Text |
|---|---|---|
| Software: firmware, host tool, Rust crates, the web viewer (`firmware/`, `host/`, `crates/`, `mechanical/viewer/`) | **Apache-2.0** | `LICENSES/Apache-2.0.txt` |
| Hardware: mechanical CAD sources and generated parts, PCBs (`mechanical/`, `electronics/`) | **CERN-OHL-S-2.0** | `LICENSES/CERN-OHL-S-2.0.txt` |
| Documentation and images (`docs/`, the `*.md` files) | **CC-BY-SA-4.0** | `LICENSES/CC-BY-SA-4.0.txt` |

Each source file names its license in an `SPDX-License-Identifier` header. If a file has no header, the table above
decides by directory.

## Why this split

- **Apache-2.0 for the software** lets anyone reuse the code, including in other projects, and grants patent rights.
- **CERN-OHL-S-2.0 for the hardware** lets anyone build, modify and sell inkframe. Anyone who ships a modified version
  must publish their modified design files. Then a vendor can't take the design, close it up and add cartridge
  lock-in without showing everyone what they changed.
- **CC-BY-SA-4.0 for the docs** keeps derived manuals and guides open too.

## The name

None of these licenses grants rights to the name **inkframe** or its logo. You may build, sell and modify the design
under the licenses above. If you sell a modified machine, though, give it a different name, or make clear that it is
"based on inkframe". The name signals the project's promises, including [no DRM](docs/no-drm.md), and only builds that
keep them should carry it.

## Contributing

By contributing, you agree that your contribution is licensed under the license that applies to the files you change.

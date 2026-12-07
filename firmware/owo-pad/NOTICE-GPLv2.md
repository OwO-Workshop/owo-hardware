# GPLv2 / GPL-2.0-or-later Compliance & Source-Offer Notice (OwO Pad QMK/Vial Firmware)

## Source Licensing Boundary

- **Repository C11 core & keyboard definitions (`firmware/owo-pad/core/*`, `firmware/owo-pad/keyboards/owo_pad/*`, `firmware/owo-pad/tests/*`):** Authored by `constdecimalserrno` and licensed under the **Apache License, Version 2.0 (`Apache-2.0`)** (see root [`LICENSE`](../../LICENSE)).
- **Hardware designs (`hardware/`):** Licensed separately under **CERN Open Hardware Licence Version 2 - Permissive (`CERN-OHL-P-2.0`)** (see root [`LICENSE-HARDWARE`](../../LICENSE-HARDWARE)).
- **Upstream QMK / Vial-QMK Firmware:** Compiled **OwO Pad** RP2040 `.uf2` firmware images (such as `owo_pad_vial.uf2`) are built by compiling and linking against upstream **[QMK Firmware](https://github.com/qmk/qmk_firmware)** and **[Vial-QMK](https://github.com/vial-kb/vial-qmk)**, which are licensed under the **GNU General Public License, version 2 or later (`GPL-2.0-or-later`)**.

## Distribution Terms for Compiled `.uf2` Binaries

Whenever a prebuilt **OwO Pad** QMK/Vial `.uf2` firmware binary is distributed — whether as a GitHub Release attachment, via `owo ui hardware` / the static web configurator (`host/web/`), or pre-flashed onto a physical OwO Pad unit — the compiled binary as a whole is governed by **GNU GPLv3 (`GPL-3.0-or-later`)** via upstream QMK/Vial-QMK's `GPL-2.0-or-later` license upgrade clause (required for Apache-2.0 compatibility).

Accordingly, every release or distribution of a compiled `.uf2` binary MUST include or accompany:

1. **Exact Corresponding Source references:**
   - The exact `OwO-Workshop/owo-hardware` release tag / commit SHA containing `firmware/owo-pad/core/*` and `firmware/owo-pad/keyboards/owo_pad/*`.
   - The exact upstream [`vial-kb/vial-qmk`](https://github.com/vial-kb/vial-qmk) commit SHA (and any applied patch set, if any) used to build the distributed `.uf2`.
2. **Exact build instructions** to reproduce the `.uf2` binary from Corresponding Source.
3. **Copy of the GNU GPLv3 license text** (`license_GPLv3.md` in upstream `vial-kb/vial-qmk` — note that upstream's root `LICENSE` file is GPLv2, so combined Apache-2.0 + `GPL-2.0-or-later` binary distributions must include `license_GPLv3.md` per GPLv3 §§4, 6).

## How to Build Corresponding Source (`owo_pad_vial.uf2`)

Full build and flashing steps are maintained in [`firmware/owo-pad/README.md`](README.md). To reproduce a release `.uf2` from Corresponding Source:

1. Check out the exact `OwO-Workshop/owo-hardware` commit/tag named in the release notes.
2. Clone [`vial-kb/vial-qmk`](https://github.com/vial-kb/vial-qmk) at the exact commit SHA recorded in the release notes and initialize submodules (`qmk setup`).
3. Symlink `firmware/owo-pad/keyboards/owo_pad` into `vial-qmk/keyboards/owo_pad`.
4. Compile the RP2040 `.uf2` firmware:
   ```sh
   qmk compile -kb owo_pad -km vial
   ```
   *(If copying `keyboards/owo_pad` instead of symlinking, pass `qmk compile -kb owo_pad -km vial -e OWO_PAD_CORE_DIR=/abs/path/to/firmware/owo-pad/core`.)*

## Corresponding Source Access & Written Offer (GPLv3 §6)

- **Network distributions (GPLv3 §6(d)):** Every GitHub Release or web distribution (including the `host/web/` static web configurator) offering a `.uf2` binary provides equivalent direct network download access to the matching Corresponding Source archive and exact pinned `vial-kb/vial-qmk` commit SHA from the same release page.
- **Physical hardware distributions (GPLv3 §6(b)):** For any pre-flashed OwO Pad hardware unit distributed without the full source bundle inline, `constdecimalserrno` offers to provide the complete Corresponding Source at no charge beyond the reasonable cost of physically performing source distribution, valid for at least **three (3) years** from the date of distribution and for as long as spare parts or customer support are offered for that product model. Open an issue on [`OwO-Workshop/owo-hardware`](https://github.com/OwO-Workshop/owo-hardware/issues) referencing the firmware version or commit SHA to request the exact Corresponding Source bundle.

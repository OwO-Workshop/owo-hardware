# GPLv2 / GPL-2.0-or-later Compliance & Source-Offer Notice (OwO Pad QMK/Vial Firmware)

## Source Licensing Boundary

- **Repository C11 core & keyboard definitions (`firmware/owo-pad/core/*`, `firmware/owo-pad/keyboards/owo_pad/*`, `firmware/owo-pad/tests/*`):** Authored by `constdecimalserrno` and licensed under the **Apache License, Version 2.0 (`Apache-2.0`)** (see root [`LICENSE`](../../LICENSE)).
- **Hardware designs (`hardware/`):** Licensed separately under **CERN Open Hardware Licence Version 2 - Permissive (`CERN-OHL-P-2.0`)** (see root [`LICENSE-HARDWARE`](../../LICENSE-HARDWARE)).
- **Upstream QMK / Vial-QMK Firmware:** Compiled **OwO Pad** RP2040 `.uf2` firmware images (such as `owo_pad_vial.uf2`) are built by compiling and linking against upstream **[QMK Firmware](https://github.com/qmk/qmk_firmware)** and **[Vial-QMK](https://github.com/vial-kb/vial-qmk)**, which are licensed under the **GNU General Public License, version 2 or later (`GPL-2.0-or-later`)**.

## Distribution Terms for Compiled `.uf2` Binaries

Whenever a prebuilt **OwO Pad** QMK/Vial `.uf2` firmware binary is distributed — whether as a GitHub Release attachment, via OwO Studio, or pre-flashed onto a physical OwO Pad unit — the compiled binary as a whole is governed by the **GNU General Public License** (`GPL-2.0-or-later`; combined with Apache-2.0 sources under GPLv3 terms per GPL-2.0-or-later upgrade compatibility).

Accordingly, every release or distribution of a compiled `.uf2` binary MUST include or accompany:

1. **Exact Corresponding Source references:**
   - The exact `OwO-Workshop/owo-hardware` release tag / commit SHA containing `firmware/owo-pad/core/*` and `firmware/owo-pad/keyboards/owo_pad/*`.
   - The exact upstream [`vial-kb/vial-qmk`](https://github.com/vial-kb/vial-qmk) commit SHA (and any applied patch set, if any) used to build the distributed `.uf2`.
2. **Exact build instructions** to reproduce the `.uf2` binary from Corresponding Source.
3. **Copy of the GNU GPL license text** (included in the upstream `vial-kb/vial-qmk` source tree and mirrored alongside distributed release artifacts).

## How to Build Corresponding Source (`owo_pad_vial.uf2`)

Full build and flashing steps are maintained in [`firmware/owo-pad/README.md`](README.md). To reproduce a release `.uf2` from Corresponding Source:

1. Check out the exact `OwO-Workshop/owo-hardware` commit/tag named in the release notes.
2. Clone [`vial-kb/vial-qmk`](https://github.com/vial-kb/vial-qmk) at the exact commit SHA recorded in the release notes and initialize submodules (`qmk setup`).
3. Symlink `firmware/owo-pad/keyboards/owo_pad` into `vial-qmk/keyboards/owo_pad` (if copying instead of symlinking, pass `OWO_PAD_CORE_DIR=/abs/path/to/firmware/owo-pad/core`).
4. Compile the RP2040 `.uf2` firmware:
   ```sh
   qmk compile -kb owo_pad -km vial
   ```

## Written Offer for Corresponding Source

For any pre-flashed OwO Pad hardware unit or standalone `.uf2` binary distributed without the full source bundle inline, `constdecimalserrno` offers to provide the complete Corresponding Source for at least **three (3) years** from the date of distribution at no charge beyond the cost of physically performing source distribution:

- **Direct download:** Every GitHub Release of `OwO-Workshop/owo-hardware` carrying a `.uf2` binary publishes the matching source archive and pinned `vial-kb/vial-qmk` commit SHA.
- **Request via GitHub:** Open an issue on [`OwO-Workshop/owo-hardware`](https://github.com/OwO-Workshop/owo-hardware/issues) referencing the firmware release version or commit SHA to request the exact Corresponding Source bundle.

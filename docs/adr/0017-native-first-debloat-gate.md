---
status: accepted
---

# Native-First De-Bloat Gate & CI Override Ratchet (`ADR-0017`)

`OwO-Workshop/owo-hardware` enforces a **monotonically non-increasing ratchet** on legacy exploratory scripts, MCAD god-file bloat, unchecked TypeScript double-casts (`as unknown as`), and silent error-drop sites via `scripts/check-override-ratchet.py` and `scripts/override-ceiling.json` in GitHub Actions CI.

---

## Context & Problem Statement

Following the FOSS CAD migration (`ADR-0014`), the headless `owo ui hardware` unification (`ADR-0016`), and the `v0.3.0` release, an audit of `OwO-Workshop/owo-hardware` identified four structural debt surfaces:

1. **Superseded Exploratory Blender Scripts (`62,328 LOC`):** 34 exploratory scripts under `hardware/{blowout,slim-wedges,buildable,mockups,feasibility}/` remain in the tree despite being superseded by `hardware/mcad/` (`build123d`) and `hardware/viewer-assets/`.
2. **Duplicated MCAD Drawing Helpers (`7,024 LOC`):** `hardware/mcad/owo-pad/build_pad_mcad.py` (`3,954 LOC`) and `hardware/mcad/owo-terminal/build_terminal_mcad.py` (`3,070 LOC`) duplicate 2D SVG/Cairo engineering drawing helpers.
3. **Unchecked TypeScript Double-Casts (`27` in `host/**/src/**/*.ts`):** `as unknown as` bypasses strict TypeScript checking at transport and DOM boundaries.
4. **Silent Error-Drop Paths (`4` audited sites):** Swallowed promise rejections (`pad-hid-transport.ts`, `serial-adapter.ts`), uncounted COBS sync/overflow drops (`cobs-crc.ts`), and silent early return on invalid board pinout (`firmware/main/app_main.c`).

Without an automated CI gate, cleanup waves can silently regress as new features land.

---

## Decision

1. **Tracked Ratchet Ceilings (`scripts/override-ceiling.json`):**
   - `legacy_blender_py_loc`: total `.py` lines under `hardware/{blowout,slim-wedges,buildable,mockups,feasibility}/` (baseline `62328`, target `0`).
   - `mcad_god_files_loc`: combined lines of `hardware/mcad/owo-pad/build_pad_mcad.py` and `hardware/mcad/owo-terminal/build_terminal_mcad.py` (baseline `7024`).
   - `ts_as_unknown_as_src`: occurrences of `as unknown as` in non-test `host/**/src/**/*.ts` files (baseline `27`).
   - `silent_drop_sites`: audited silent-drop sites across `host/` and `firmware/` (baseline `4`, target `0`).

2. **Blocking CI Gate (`scripts/check-override-ratchet.py`):**
   - Runs in `.github/workflows/ci.yml` on every pull request and push to `main`.
   - Fails the build if any measured metric exceeds its ceiling in `scripts/override-ceiling.json`.
   - Every de-bloat wave must lower the corresponding ceiling in the same PR so regressions are permanently blocked.

3. **Native-First Surface Preservation:**
   - `host/web/hardware-ui.html`, `host/web/src/viewer/scene-3d.ts`, and `.github/workflows/deploy-pages.yml` remain green throughout every de-bloat wave.

---

## Consequences

- **Positive:** Prevents re-introduction of dead exploratory scripts, god-file growth, and silent error drops with zero external dependencies (Python 3 stdlib only, <1 s runtime).
- **Trade-off:** Intentional increases to any tracked metric require an explicit ceiling adjustment and review justification in `scripts/override-ceiling.json`.

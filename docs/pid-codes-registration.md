# OwO Pad `pid.codes` USB PID Registration Pack

**OwO Pad** currently ships with the official `pid.codes` test PID (`VID 0x1209`, `PID 0x0002`) so development builds never squat on an unallocated production PID. Registering a permanent open-source PID requires a single external pull request by a maintainer to [`pidcodes/pidcodes.github.com`](https://github.com/pidcodes/pidcodes.github.com) (outside `OwO-Workshop/*`).

## Verified Candidate PID & Preflight Status

- **VID:** `0x1209` (`pid.codes` open-source hardware/software VID)
- **Candidate PID:** `0x4F50` (`"OP"` in ASCII — verified unused in `pidcodes/pidcodes.github.com/1209/` with zero conflicting open PRs, outside reserved `0xxx`/`1xxx` ranges, uppercase 4-hex matching `test/validate_pids.py`)
- **Prerequisites satisfied in `OwO-Workshop/owo-hardware`:**
  - Public repository with modifiable ECAD schematics & 4-layer PCB layouts (`hardware/ecad/`, `CERN-OHL-P-2.0` in `LICENSE-HARDWARE`)
  - Open-source RP2040 QMK/Vial USB HID firmware (`firmware/owo-pad/`, `Apache-2.0` in `LICENSE` + `GPL-2.0-or-later` notice in `firmware/owo-pad/NOTICE-GPLv2.md`)

## Ready-to-Submit `pidcodes/pidcodes.github.com` Files

These two files match `pidcodes/pidcodes.github.com/test/validate_pids.py` (`layout`, `title`, `owner`, `license`, `site`, `source`, uppercase 4-hex folder name, UTF-8 without BOM):

### 1. `org/OwO-Workshop/index.md`

```markdown
---
layout: org
title: OwO Workshop
site: https://github.com/OwO-Workshop
---
Open-source developer hardware and local-first tools (The OwO Line), licensed under CERN-OHL-P-2.0 and Apache-2.0.
```

### 2. `1209/4F50/index.md`

```markdown
---
layout: pid
title: OwO Pad
owner: OwO-Workshop
license: CERN-OHL-P-2.0 (hardware), Apache-2.0 / GPL-2.0-or-later (QMK/Vial firmware)
site: https://github.com/OwO-Workshop/owo-hardware
source: https://github.com/OwO-Workshop/owo-hardware
---
An open-source CNC aluminum 3-key hot-swap mechanical companion keypad powered by an RP2040 running QMK/Vial WebHID firmware with 7x SK6812MINI-E RGB LEDs and dual-mode USB-C / 5-pin magnetic pogo dock connectivity.
```

## One-Time Human Submission Steps

1. Fork `https://github.com/pidcodes/pidcodes.github.com` into your GitHub account.
2. Add `org/OwO-Workshop/index.md` and `1209/4F50/index.md` above (re-check `1209/4F50` is still unused at submission time).
3. Run `python3 test/validate_pids.py` inside your fork to confirm `No errors found!`.
4. Open a PR against `pidcodes/pidcodes.github.com` titled `Register OwO-Workshop and OwO Pad (1209:4F50)`.

## Post-Merge Atomic Swap Checklist (Once `pid.codes` Merges `0xXXXX`)

Do not assign the permanent PID in firmware until the `pidcodes/pidcodes.github.com` PR is merged. Once merged with assigned PID `0xXXXX`:

1. Replace `0x0002` with `0xXXXX` across:
   - `firmware/owo-pad/keyboards/owo_pad/keyboard.json` (`"pid": "0xXXXX"`)
   - `firmware/owo-pad/keyboards/owo_pad/keymaps/vial/vial.json` (`"productId": "0xXXXX"`)
   - `firmware/owo-pad/README.md` (update VID/PID note)
   - `docs/mfg-prep/03-owo-pad-schematic-and-pinout.md` (update example `vial.json` `productId`)
2. Lock the strict check in `firmware/owo-pad/tests/validate_qmk_vial_json.py` (default `OWO_PAD_REQUIRE_OFFICIAL_PID=1` on).
3. Verify:
   ```bash
   OWO_PAD_REQUIRE_OFFICIAL_PID=1 make -C firmware/owo-pad test
   npm --prefix host run ci
   ```

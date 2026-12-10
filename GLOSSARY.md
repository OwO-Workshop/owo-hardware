# OwO (OwO Terminal & OwO Pad)

Shared vocabulary for the **OwO** desktop AI companion hardware, firmware, and host ecosystem *(repository: `OwO-Workshop/owo-hardware`)*.

## Language

### Product & Mechanics

**OwO**:
The open-source desktop AI companion product family uniting **OwO Terminal** and **OwO Pad** in a matching matte-black CNC aluminum industrial design.
_Avoid_: UWU ecosystem, desk gadget kit, macro display bundle

**OwO Terminal**:
The open-source desktop visual & rear-firing audio AI companion terminal (locked **`S1-Audio (V3)`** Pure `02` Slim Cyberdeck Wedge, **`78.0 × 67.0 × 50.0 mm`**, `2.41"` AMOLED, factory-sealed rear-firing `Same Sky CES-693118-34L200` `300 Hz` speaker behind a rear CNC micro-dot grille, 4-port USB 2.0 hub, coplanar **Ambient RGB**, zero external buttons/dial/tally LEDs per `ADR-0011`) that docks magnetically with **OwO Pad**—or pairs via rear Hub Port 1 USB-C with a **Wooting UwU Stealth** or any USB-C peripheral—to read as a single miniature desktop computer. *(Formerly `UWU-terminal`.)*
_Avoid_: companion screen, macro pad monitor, smart dock

**OwO Pad**:
The matching CNC bead-blasted matte-black anodized aluminum detachable `2×1` smooth-top 3-key mechanical companion keypad (`78.0 × 40.0 × 20.0 mm`, `28.6–29.0 mm` to XDA PBT caps, `72.0 × 34.5 mm` 4-layer **Matte Black LPI + ENIG `2U"` + White silkscreen** PCB at `Z = 7.30–8.90 mm`) featuring 5-pin MX hot-swap sockets (`Kailh CPG151101S11`) + **`1.5 mm` Matte Black LPI + ENIG `2U"` + White silkscreen FR-4 switch plate** (Tier-1 RGB clear-housing `Cherry MX2A-G1NB` 5-pin PCB-mount tactile Brown baseline and 100% hot-swap compatible with `TTC Silent Bluish White V2` or any 3/5-pin MX switch), a **Weighted Base** (`3.5 mm` exterior brass skirt), a coplanar `Z = 4.5–6.7 mm` addressable RGB **Diffuser Rim** (`7×` dual-side `SK6812MINI-E`), rear 5-pin magnetic pogo docking onto **OwO Terminal** (`Mill-Max 399-10-105-10-008000` at **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top with `10 kΩ` `POGO_DOCK_ID` to `GND` per `ADR-0012`), and a standalone rear USB-C port (`X = -27.5 mm, Z = 10.0 mm`) for detached desk use.
_Avoid_: donor keypad, macro dongle, add-on numpad

**Magnetic Pogo Dock**:
The front-mounted **5-pin** magnetic spring-contact USB 2.0 + resistive dock-ID interface (`5V`, `D-`, `D+`, `GND`, `POGO_DOCK_ID`, co-lowered `Mill-Max 829-22-005-20-001101` / `399-10-105-10-008000`, `12.70 mm` width at **`Z_pogo = 10.17 mm`** contact centerline / `11.44 mm` insulator top on `Z = 7.30–8.90 mm` PCB, `829` requiring `2× Ø1.45 mm` min NPTH alignment holes and clearing `Z ≤ 4.20 mm` brass pocket by `+1.47 mm` from tail tip `Z = 5.67 mm`; captive blind `Ø8.0 × 3.0 mm` N52 magnets behind `0.50 mm` Al skin + `1.00 mm` Ni-plated `1018` steel bolted L-flange keeper, per `ADR-0012`) on **OwO Terminal** Hub Port 4 (protected by shared `TI TPS2553DBVR` + `ST USBLC6-2SC6`). OwO Pad ties Pin 5 (`POGO_DOCK_ID`) to `GND` through a shared `10 kΩ` resistor; Terminal pulls Pin 5 up to `+3V3_SYSTEM` via `10 kΩ` into an `ESP32-S3` ADC (`10 kΩ / 100 nF` RC filter) and enables `POGO_DOCK_POWER_ENABLE` (`10 kΩ` pull-down) only inside the `1.35–1.95 V` window (`~1.65 V` nominal), rejecting open circuits (`> 2.8 V`) and dead shorts / conductive foreign objects (`< 0.5 V`) with zero Hall sensor and zero pop-out risk.
_Avoid_: charging pins, magnetic plug, snap connector

**UwU Stealth**:
The third-party Wooting 3-key Hall-effect keypad with RGB underglow supported for 100% backwards-compatibility via **OwO Terminal**'s rear Hub Port 1 USB-C port (and optional underside cable pass-through groove).
_Avoid_: keypad module, macro pad, donor board

**Hidden Coupling**:
The clean, cable-free (or concealed-routing) mechanical and electrical docking interface between **OwO Terminal** and its companion keypad—specifically the front **Magnetic Pogo Dock** for **OwO Pad**, or the rear Hub Port 1 USB-C with underside pass-through groove for a **Wooting UwU Stealth** or other USB-C peripheral.
_Avoid_: dongle bridge, pass-through pigtail, external loop

**Weighted Base**:
The dense machined `C36000` satin-brass (or stainless steel) bottom plate (`3.5 mm` exterior skirt at `Z = 1.0–4.5 mm` on both halves, with extra Terminal ballast strictly inside the milled internal base cavity) paired with a recessed `1.0 mm` silicone foot pad that anchors **OwO Terminal** and **OwO Pad** stably on a desk during keypresses.
_Avoid_: bottom lid, stand, baseplate cover

**Diffuser Rim**:
The thin `2.2 mm` smoky-translucent polycarbonate rim locked strictly coplanar at **`Z = 4.5–6.7 mm`** (`0.60 mm` architectural inset) between the anodized aluminum shell and **Weighted Base** on both **OwO Terminal** and **OwO Pad** to form one continuous laser-level **Ambient RGB** light bar across the docked pair (and harmonize with the **UwU Stealth**).
_Avoid_: LED strip window, acrylic bezel, light ring

### Electronics

**Single Motherboard**:
The solitary `70.0 × 48.0 mm` **OwO Terminal** 4-layer **Black & Gold** (**Matte Black LPI solder mask + ENIG `2U"` immersion gold + White silkscreen**, optional DRC-safe exposed-ENIG gold branding accents) main PCB (`Z = 7.30–8.90 mm`) organized into cleanly decoupled functional sub-blocks (USB hub/IO, MCU, display + rails, rear audio, Ambient RGB) so future revisions can swap or extend subsystems independently.
_Avoid_: carrier board, daughterboard stack, mainboard sandwich

**Tier-1 BOM Policy**:
The sourcing standard restricting PCB parts to standard packages and high-stock, multi-year-longevity Tier-1 manufacturers so builders and turnkey fabs can reproduce builds 3+ years out.
_Avoid_: approved vendor list, cheap BOM, jellybean-only rule

**Unbrickable Auto-Reset**:
The dedicated USB-to-UART hardware reset path on **OwO Terminal** (`CP2102N-A02-GQFN24R` → `UART0` + `DTR`/`RTS`, with `33.0 kΩ / 49.9 kΩ` VBUS divider and `VREGIN = VDD = 3V3_SYS`) that guarantees reliable firmware flashing and factory recovery purely over USB without any external physical buttons.
_Avoid_: software bootloader, magic baud reset, buttonless DFU

**Recovery Pads**:
Hidden internal PCB test pads (`GND`, `EN`, `GPIO0`) exposed only when the **OwO Terminal** enclosure is opened for bench-level hardware recovery.
_Avoid_: debug header, hidden reset buttons, service pins

**Ambient RGB**:
The software-current-capped (`≤150–200 mA` on **OwO Terminal** `6× SK6812MINI-E`; `≤148.2 mA` on **OwO Pad** `7×` dual-side `SK6812MINI-E`) addressable RGB underglow LEDs driven via a `TI SN74LV1T34DBVR` 3.3V→5V level shifter through the coplanar `Z = 4.5–6.7 mm` **Diffuser Rim** to reflect **Avatar State** or sync with **OwO Pad** / **UwU Stealth**.
_Avoid_: RGB bling, case glow, gamer strip

**Sealed Acoustic Chamber** *(Deprecated / superseded per `ADR-0011`)*:
Historical `ADR-0003` / `ADR-0009` DIY airtight internal bulkhead volume and passive radiator; replaced in v1 by a drop-in factory-sealed pre-enclosed rear-firing **`Same Sky CES-693118-34L200`** (`300 Hz`) speaker seated against the rear CNC micro-dot grille via a `1.0 mm` Poron/EPDM perimeter gasket (zero DIY chamber, zero shell O-rings, zero polyfill).
_Avoid_: speaker cavity, ported box, buzzer housing

### Firmware, Protocol & Host

**Avatar State**:
A named visual expression or animation loop rendered on the **OwO Terminal** display to reflect agent or system mood and activity.
_Avoid_: face mode, sprite preset, skin

**Status Card**:
A structured text, terminal, or telemetry layout displayed on screen in place of or alongside an **Avatar State**.
_Avoid_: dashboard widget, notification toast, info screen

**Foley Clip** *(Active in v1 per `ADR-0011`)*:
Short `.wav` tactile audio asset paired with **Avatar States** and system notifications, played over ESP32-S3 I2S (`300 Hz` 2nd-order firmware HPF) through the `MAX98357AETE+T` Class-D amplifier and factory-sealed rear-firing `Same Sky CES-693118-34L200` speaker.
_Avoid_: chime, alert beep, ringtone

**Wire Protocol**:
The open, documented USB serial protocol used by host tools to drive **Avatar States**, animations, **Status Cards**, **Foley Clips**, raw display frames, **Ambient RGB**, and device management on **OwO Terminal**.
_Avoid_: proprietary API, binary RPC, firmware command bus

**Web Configurator**:
The Wooting-style, zero-install static browser application (`host/web/`, hosted on GitHub Pages) serving as the public interactive demo and non-Mac browser recovery fallback for **OwO Terminal** (WebSerial: visuals, status cards, Foley clips, RGB, local `.bin` flashing, **Factory Wipe**) and **OwO Pad** (Vial WebHID: keymaps, macros, RGB sync)—never hosted on either device. On Apple Silicon macOS, primary configuration runs through `owo ui hardware` (`terminal` / `pad`).
_Avoid_: captive portal, on-device web server, desktop companion app

**One-CLI Hardware Surface**:
The unified [`OwO Control`](https://github.com/OwO-Workshop/owo-control) host interface backed by `owo-hw-broker` + `owod` exposing schema-driven CLI commands (`owo hardware <action>` via `abilities.get` -> `command.invoke`), the local WebView configurator (`owo ui hardware`), and zero-network stdio MCP routing (`owo mcp --service hardware` / `owo mcp --profile hardware`), defaulting to `allow` (full agent-user parity including `espflash`, `system_factory_wipe`, and Vial EEPROM writes: `vial_set_keymap`, `vial_set_macro_buffer`, `vial_reset_eeprom`) unless restricted via opt-in `prompt-user` Micro-Approval Cards (`owo ui approve`) or `deny` in `~/.config/owo/mcp-policy.toml` (`RULE-036` and confirm tokens remain enforced). *(Replaces the retired standalone Node.js Mini MCP package.)*
_Avoid_: Host Bridge, agent daemon, background service

**Factory Wipe**:
A one-click USB-initiated reset that erases user settings, optional Wi-Fi credentials, and custom avatars/Foley clips, restoring **OwO Terminal** to a clean gift-ready stock state.
_Avoid_: soft reboot, NVS clear, hard reset

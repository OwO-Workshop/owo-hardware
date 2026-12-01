# OwO (OwO Terminal & OwO Pad)

Shared vocabulary for the **OwO** desktop AI companion hardware, firmware, and host ecosystem *(repository: `constdecimalserrno/owo-terminal`)*.

## Language

### Product & Mechanics

**OwO**:
The open-source desktop AI companion product family uniting **OwO Terminal** and **OwO Pad** in a matching matte-black CNC aluminum industrial design.
_Avoid_: UWU ecosystem, desk gadget kit, macro display bundle

**OwO Terminal**:
The open-source speakerless desktop visual AI companion terminal (locked `S1` Pure `02` Slim Cyberdeck Wedge, `78.0 × 58.0 × 47.0 mm`, `2.41"` AMOLED, 4-port USB 2.0 hub, coplanar **Ambient RGB** per `ADR-0010`) that docks magnetically with **OwO Pad**—or pairs via rear Hub Port 1 USB-C with a **Wooting UwU Stealth** or any USB-C peripheral—to read as a single miniature desktop computer. *(Formerly `UWU-terminal`.)*
_Avoid_: companion screen, macro pad monitor, smart dock

**OwO Pad**:
The matching CNC bead-blasted matte-black anodized aluminum detachable `2×1` smooth-top 3-key mechanical companion keypad (`78.0 × 40.0 × 20.0 mm`, `28.2 mm` to XDA PBT caps) featuring 5-pin MX hot-swap sockets (`Kailh CPG151101S11`, shipping stock with `TTC Silent Bluish White V2` quiet tactile switches), a **Weighted Base** (`3.5 mm` exterior brass skirt), a coplanar `Z = 4.5–6.7 mm` addressable RGB **Diffuser Rim**, rear 4-pin magnetic pogo docking onto **OwO Terminal**, and a standalone rear USB-C port for detached desk use.
_Avoid_: donor keypad, macro dongle, add-on numpad

**Magnetic Pogo Dock**:
The front-mounted 4-pin magnetic spring-contact USB 2.0 interface (`5V`, `D-`, `D+`, `GND`, `Mill-Max 829` / `399`, keyed `±16.5 mm` N52 magnets, `TI DRV5032` Hall-effect safety switch) on **OwO Terminal** Hub Port 4 (protected by shared `TI TPS2553` + `ST USBLC6-2SC6`) that lets **OwO Pad** snap flush onto the front of **OwO Terminal** with zero cables.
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
The solitary `70.0 × 48.0 mm` **OwO Terminal** 4-layer ENIG main PCB organized into cleanly decoupled functional sub-blocks (USB hub/IO, MCU, display + rails, Ambient RGB) so future revisions can swap or extend subsystems independently.
_Avoid_: carrier board, daughterboard stack, mainboard sandwich

**Tier-1 BOM Policy**:
The sourcing standard restricting PCB parts to standard packages and high-stock, multi-year-longevity Tier-1 manufacturers so builders and turnkey fabs can reproduce builds 3+ years out.
_Avoid_: approved vendor list, cheap BOM, jellybean-only rule

**Unbrickable Auto-Reset**:
The dedicated USB-to-UART hardware reset path on **OwO Terminal** (`CP2102N` → `UART0` + `DTR`/`RTS`) that guarantees reliable firmware flashing and factory recovery purely over USB without any external physical buttons.
_Avoid_: software bootloader, magic baud reset, buttonless DFU

**Recovery Pads**:
Hidden internal PCB test pads (`GND`, `EN`, `GPIO0`) exposed only when the **OwO Terminal** enclosure is opened for bench-level hardware recovery.
_Avoid_: debug header, hidden reset buttons, service pins

**Ambient RGB**:
The software-current-capped (≤150–200 mA on **OwO Terminal**) addressable RGB underglow LEDs driven from one `ESP32-S3` RMT GPIO via a `TI SN74LV1T34` 3.3V→5V level shifter through the coplanar `Z = 4.5–6.7 mm` **Diffuser Rim** to reflect **Avatar State** or sync with **OwO Pad** / **UwU Stealth**.
_Avoid_: RGB bling, case glow, gamer strip

**Sealed Acoustic Chamber** *(Deprecated / v2-optional per `ADR-0010` — dropped for v1)*:
Historical v0/ADR-0009 airtight internal speaker volume paired with a miniature passive radiator; removed from v1 when **OwO Terminal** locked the speakerless `S1` slim cyberdeck form factor.
_Avoid_: speaker cavity, ported box, buzzer housing

### Firmware, Protocol & Host

**Avatar State**:
A named visual expression or animation loop rendered on the **OwO Terminal** display to reflect agent or system mood and activity.
_Avoid_: face mode, sprite preset, skin

**Status Card**:
A structured text, terminal, or telemetry layout displayed on screen in place of or alongside an **Avatar State**.
_Avoid_: dashboard widget, notification toast, info screen

**Foley Clip** *(Deprecated / v2-optional per `ADR-0010` — dropped for v1)*:
Historical short `.wav` audio asset paired with **Avatar States**; removed from v1 firmware, **Wire Protocol**, **Web Configurator**, and **Mini MCP** when onboard speaker hardware was dropped.
_Avoid_: chime, alert beep, ringtone

**Wire Protocol**:
The open, documented USB serial protocol used by host tools to drive **Avatar States**, animations, **Status Cards**, raw display frames, **Ambient RGB**, and device management on **OwO Terminal**.
_Avoid_: proprietary API, binary RPC, firmware command bus

**Web Configurator**:
The Wooting-style, zero-install static browser application hosted on GitHub Pages that configures **OwO Terminal** (over WebSerial: visuals, status cards, RGB, firmware flashing, **Factory Wipe**) and **OwO Pad** (over Vial WebHID: keymaps, macros, RGB sync)—never hosted on either device.
_Avoid_: captive portal, on-device web server, desktop companion app

**Mini MCP**:
The lightweight host-side MCP server—installed via a single Claude command with a GitHub URL—that bridges AI sessions and local workflows to **OwO Terminal** over the **Wire Protocol**.
_Avoid_: Host Bridge, agent daemon, background service

**Factory Wipe**:
A one-click USB-initiated reset that erases user settings, optional Wi-Fi credentials, and custom avatars, restoring **OwO Terminal** to a clean gift-ready stock state.
_Avoid_: soft reboot, NVS clear, hard reset

# OwO (OwO Terminal & OwO Pad)

Shared vocabulary for the **OwO** desktop AI companion hardware, firmware, and host ecosystem *(repository: `constdecimalserrno/owo-terminal`)*.

## Language

### Product & Mechanics

**OwO**:
The open-source desktop AI companion product family uniting **OwO Terminal** and **OwO Pad** in a matching matte-black CNC aluminum industrial design.
_Avoid_: UWU ecosystem, desk gadget kit, macro display bundle

**OwO Terminal**:
The open-source desktop visual and audio AI companion terminal (`2.41"` AMOLED, sealed Foley acoustics, 4-port USB 2.0 hub, Ambient RGB) that docks magnetically with **OwO Pad**—or pairs via rear Hub Port 1 USB-C with a **Wooting UwU Stealth** or any USB-C peripheral—to read as a single miniature desktop computer. *(Formerly `UWU-terminal`.)*
_Avoid_: companion screen, macro pad monitor, smart dock

**OwO Pad**:
The matching CNC bead-blasted matte-black anodized aluminum detachable 3-key mechanical companion keypad featuring 5-pin MX hot-swap sockets (`Kailh CPG151101S11`, shipping stock with quiet tactile switches), a **Weighted Base**, an addressable RGB **Diffuser Rim**, rear 4-pin magnetic pogo docking onto **OwO Terminal**, and a standalone rear USB-C port for detached desk use.
_Avoid_: donor keypad, macro dongle, add-on numpad

**Magnetic Pogo Dock**:
The front-mounted 4-pin magnetic spring-contact USB 2.0 interface (`5V`, `D-`, `D+`, `GND`) on **OwO Terminal** Hub Port 4 (protected by shared `TI TPS2553` + `ST USBLC6-2SC6`) that lets **OwO Pad** snap flush onto the front of **OwO Terminal** with zero cables.
_Avoid_: charging pins, magnetic plug, snap connector

**UwU Stealth**:
The third-party Wooting 3-key Hall-effect keypad with RGB underglow supported for 100% backwards-compatibility via **OwO Terminal**'s rear Hub Port 1 USB-C port (and optional underside cable pass-through groove).
_Avoid_: keypad module, macro pad, donor board

**Hidden Coupling**:
The clean, cable-free (or concealed-routing) mechanical and electrical docking interface between **OwO Terminal** and its companion keypad—specifically the front **Magnetic Pogo Dock** for **OwO Pad**, or the rear Hub Port 1 USB-C with underside pass-through groove for a **Wooting UwU Stealth** or other USB-C peripheral.
_Avoid_: dongle bridge, pass-through pigtail, external loop

**Weighted Base**:
The dense machined metal bottom plate with a recessed silicone foot pad that anchors **OwO Terminal** and **OwO Pad** stably on a desk during keypresses.
_Avoid_: bottom lid, stand, baseplate cover

**Diffuser Rim**:
The thin smoky-translucent polycarbonate rim or rear light-pipe integrated between the anodized aluminum shell and **Weighted Base** on **OwO Terminal** and **OwO Pad** to diffuse **Ambient RGB** underglow cleanly across the desk (and harmonize with the **UwU Stealth**).
_Avoid_: LED strip window, acrylic bezel, light ring

### Electronics & Acoustics

**Single Motherboard**:
The solitary **OwO Terminal** main PCB organized into cleanly decoupled functional sub-blocks (USB hub/IO, MCU, display + rails, audio amp, Ambient RGB) so future revisions can swap subsystems independently.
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

**Sealed Acoustic Chamber**:
The airtight internal speaker volume paired with a miniature passive radiator that gives **OwO Terminal** warm, non-tinny desktop Foley sound.
_Avoid_: speaker cavity, ported box, buzzer housing

**Ambient RGB**:
The software-current-capped (≤150–200 mA on **OwO Terminal**) addressable RGB underglow LEDs driven from one `ESP32-S3` RMT GPIO via a 3.3V→5V level shifter to reflect **Avatar State** or sync with **OwO Pad** / **UwU Stealth**.
_Avoid_: RGB bling, case glow, gamer strip

### Firmware, Protocol & Host

**Avatar State**:
A named visual expression or animation loop rendered on the **OwO Terminal** display to reflect agent or system mood and activity.
_Avoid_: face mode, sprite preset, skin

**Status Card**:
A structured text, terminal, or telemetry layout displayed on screen in place of or alongside an **Avatar State**.
_Avoid_: dashboard widget, notification toast, info screen

**Foley Clip**:
A short audio asset stored on or triggered over USB to pair tactile, expressive sound effects with **Avatar States** and host events.
_Avoid_: chime, alert beep, ringtone

**Wire Protocol**:
The open, documented USB serial protocol used by host tools to drive **Avatar States**, animations, **Status Cards**, raw display frames, **Foley Clips**, **Ambient RGB**, and device management on **OwO Terminal**.
_Avoid_: proprietary API, binary RPC, firmware command bus

**Web Configurator**:
The Wooting-style, zero-install static browser application hosted on GitHub Pages that configures **OwO Terminal** (over WebSerial: visuals, Foley, RGB, firmware flashing, **Factory Wipe**) and **OwO Pad** (keymaps, macros, RGB sync)—never hosted on either device.
_Avoid_: captive portal, on-device web server, desktop companion app

**Mini MCP**:
The lightweight host-side MCP server—installed via a single Claude command with a GitHub URL—that bridges AI sessions and local workflows to **OwO Terminal** over the **Wire Protocol**.
_Avoid_: Host Bridge, agent daemon, background service

**Factory Wipe**:
A one-click USB-initiated reset that erases user settings, optional Wi-Fi credentials, custom avatars, and **Foley Clips**, restoring **OwO Terminal** to a clean gift-ready stock state.
_Avoid_: soft reboot, NVS clear, hard reset

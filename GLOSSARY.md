# UWU-terminal

Shared vocabulary for the UWU-terminal desktop companion hardware, firmware, and host ecosystem.

## Language

### Product & Mechanics

**UWU-terminal**:
The open-source desktop visual and audio AI companion terminal that docks with a Wooting UwU Stealth to read as a single miniature desktop computer.
_Avoid_: companion screen, macro pad monitor, smart dock

**UwU Stealth**:
The paired Wooting 3-key Hall-effect keypad with RGB underglow that plugs directly into UWU-terminal.
_Avoid_: keypad module, macro pad, donor board

**Hidden Coupling**:
The recessed mechanical and USB-C interface that joins the UWU-terminal enclosure to the UwU Stealth without an exposed external jumper cable.
_Avoid_: dongle bridge, pass-through pigtail, external loop

**Weighted Base**:
The dense machined metal bottom plate with a recessed silicone foot pad that anchors UWU-terminal stably on a desk during keypresses.
_Avoid_: bottom lid, stand, baseplate cover

**Diffuser Rim**:
The thin smoky-translucent polycarbonate rim or rear light-pipe integrated between the anodized aluminum shell and **Weighted Base** to diffuse **Ambient RGB** underglow in the visual language of the **UwU Stealth**.
_Avoid_: LED strip window, acrylic bezel, light ring

### Electronics & Acoustics

**Single Motherboard**:
The solitary main PCB organized into cleanly decoupled functional sub-blocks (USB hub/IO, MCU, display + rails, audio amp) so future revisions can swap subsystems independently.
_Avoid_: carrier board, daughterboard stack, mainboard sandwich

**Tier-1 BOM Policy**:
The sourcing standard restricting motherboard parts to standard packages and high-stock, multi-year-longevity Tier-1 manufacturers so builders and turnkey fabs can reproduce builds 3+ years out.
_Avoid_: approved vendor list, cheap BOM, jellybean-only rule

**Unbrickable Auto-Reset**:
The dedicated USB-to-UART hardware reset path that guarantees reliable firmware flashing and factory recovery purely over USB without any external physical buttons.
_Avoid_: software bootloader, magic baud reset, buttonless DFU

**Recovery Pads**:
Hidden internal PCB test pads exposed only when the enclosure is opened for bench-level hardware recovery.
_Avoid_: debug header, hidden reset buttons, service pins

**Sealed Acoustic Chamber**:
The airtight internal speaker volume paired with a miniature passive radiator that gives UWU-terminal warm, non-tinny desktop Foley sound.
_Avoid_: speaker cavity, ported box, buzzer housing

**Ambient RGB**:
The software-current-capped (≤150–200 mA) addressable RGB underglow LEDs driven from one `ESP32-S3` RMT GPIO via a 3.3V→5V level shifter to reflect **Avatar State** or match the **UwU Stealth**.
_Avoid_: RGB bling, case glow, gamer strip

### Firmware, Protocol & Host

**Avatar State**:
A named visual expression or animation loop rendered on the terminal display to reflect agent or system mood and activity.
_Avoid_: face mode, sprite preset, skin

**Status Card**:
A structured text, terminal, or telemetry layout displayed on screen in place of or alongside an Avatar State.
_Avoid_: dashboard widget, notification toast, info screen

**Foley Clip**:
A short audio asset stored on or triggered over USB to pair tactile, expressive sound effects with Avatar States and host events.
_Avoid_: chime, alert beep, ringtone

**Wire Protocol**:
The open, documented USB serial protocol used by host tools to drive Avatar States, animations, Status Cards, raw display frames, Foley Clips, and device management.
_Avoid_: proprietary API, binary RPC, firmware command bus

**Web Configurator**:
The Wooting-style, zero-install static browser application hosted on GitHub Pages that talks to UWU-terminal over WebSerial for configuration, firmware flashing, and Factory Wipe.
_Avoid_: captive portal, on-device web server, desktop companion app

**Mini MCP**:
The lightweight host-side MCP server—installed via a single Claude command with a GitHub URL—that bridges AI sessions and local workflows to UWU-terminal over the Wire Protocol.
_Avoid_: Host Bridge, agent daemon, background service

**Factory Wipe**:
A one-click USB-initiated reset that erases user settings, optional Wi-Fi credentials, custom avatars, and Foley Clips, restoring the terminal to a clean gift-ready stock state.
_Avoid_: soft reboot, NVS clear, hard reset

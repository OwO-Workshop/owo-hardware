---
status: accepted
---

# OwO Product Family Rebrand and Detachable OwO Pad (Hub Port 4 Magnetic Pogo Dock)

The project adopts the **OwO** product family brand—comprising **OwO Terminal** (the desktop AMOLED + Foley audio AI companion) and **OwO Pad** (a matching CNC matte-black detachable 3-key hot-swap mechanical companion keypad)—decoupling product identity from Wooting's `UwU` trademark while keeping **100% backwards-compatibility** with a real **Wooting UwU Stealth** (or any USB-C keypad/peripheral) via **OwO Terminal**'s rear Hub Port 1 USB-C. To enable zero-cable flush docking for **OwO Pad**, **OwO Terminal** activates the previously idle **Port 4** on its `Microchip USB2514B` 4-port USB 2.0 hub as a front **4-pin Magnetic Pogo Dock** (`5V`, `D-`, `D+`, `GND`) protected by the exact same `TI TPS2553` + `ST USBLC6-2SC6` IC pair used on Port 1—adding zero new unique silicon to the Tier-1 BOM.

## Considered Options

- **Keep `UWU-terminal` branding tied exclusively to Wooting UwU Stealth:** Rejected because centering the brand around another company's trademark creates naming friction for an open-source product line and forces gift recipients to source a separate third-party keypad to complete the desktop experience.
- **Drop Wooting UwU Stealth compatibility altogether:** Rejected because `USB2514B` Port 1 and its rear downstream USB-C port (`TPS2553` + `USBLC6-2SC6`, with a clean underside cable pass-through groove when used) already serve arbitrary USB-C peripherals; preserving it lets existing UwU Stealth owners dock seamlessly at zero incremental silicon cost.
- **Dock OwO Pad via a rigid front USB-C plug or external jumper cable:** Rejected because rigid front USB-C mating transmits keypress forces into the connector and risks mechanical misalignment, while an external jumper breaks the single-piece desktop look. Activating idle Hub Port 4 as a self-aligning front **Magnetic Pogo Dock** snaps flush with zero cables and zero connector strain.
- **Soldered switches or custom Hall-effect PCB on OwO Pad:** Rejected because 5-pin MX hot-swap sockets (`Kailh CPG151101S11`) shipped stock with a high-quality quiet tactile switch deliver a refined gift-ready typing feel out of the box while letting recipients swap any MX-compatible switch or keycap freely.

## Consequences

- **USB2514B 4-port allocation is now 100% utilized:** Port 1 → rear downstream USB-C (`TPS2553` + `USBLC6-2SC6`, Wooting UwU Stealth or any USB-C peripheral); Port 2 → `ESP32-S3-WROOM-1-N16R8` native USB; Port 3 → `Silicon Labs CP2102N` UART0 + `DTR`/`RTS` Unbrickable Auto-Reset; Port 4 → front 4-pin **Magnetic Pogo Dock** (`5V`, `D-`, `D+`, `GND`, dedicated `TPS2553` + `USBLC6-2SC6`, zero new unique IC part numbers).
- **OwO Terminal enclosure (`#8`) gains a front recessed Magnetic Pogo Dock** (alignment magnets + 4-pin pogo header pocket) while retaining rear Hub Port 1 USB-C and an optional clean underside cable pass-through groove for UwU Stealth / third-party USB-C devices.
- **OwO Pad becomes a first-class sibling hardware/firmware design:** matching CNC bead-blasted matte-black anodized aluminum shell, **Weighted Base**, smoky polycarbonate **Diffuser Rim** with addressable RGB underglow, dual-mode connectivity (rear 4-pin magnetic pogo dock AND own rear USB-C port for standalone detached desk use), 3× `Kailh CPG151101S11` 5-pin MX hot-swap sockets with quiet tactile stock switches, and zero-install GitHub Pages **Web Configurator** support (keymaps, macros, RGB sync — never an on-device web server).
- **Single-cable power budget remains protected:** Both downstream user ports (Port 1 rear USB-C and Port 4 front Magnetic Pogo Dock) are independently current-limited by `TI TPS2553DBVR` so typical operation (one active keypad docked at a time plus Terminal AMOLED, Ambient RGB, and Foley peaks) stays safely inside a 1.5A host USB-C budget.
- **Repository slug:** GitHub repository renamed to `constdecimalserrno/owo-terminal`; all product-facing docs, ADRs, specs, and glossary adopt **OwO Terminal** and **OwO Pad**.

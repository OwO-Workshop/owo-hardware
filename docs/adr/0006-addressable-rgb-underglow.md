---
status: accepted
---

# Addressable RGB Underglow with Smoky Diffuser Rim

UWU-terminal integrates 4–8 addressable RGB LEDs (baseline: 6× reverse-mount `SK6812MINI-E`, or `WS2812B-2020` / `SK6812-3535`) driven by one `ESP32-S3` RMT GPIO through a Tier-1 3.3V→5V single-gate level shifter (`TI SN74LV1T34`, with diode-drop fallback), diffused through a thin smoky-translucent polycarbonate **Diffuser Rim** (or rear light-pipe) that mirrors the **UwU Stealth** rear diffuser aesthetic. Firmware enforces a software current cap of **≤150–200 mA** so **Ambient RGB** stays comfortably inside the single-cable 5V USB-C power budget alongside the `ESP32-S3`, `RM690B0` AMOLED, `MAX98357A` Foley peaks, and docked UwU Stealth, while remaining fully programmable via the **Wire Protocol**, **Web Configurator**, and **Mini MCP** (including reactive **Avatar State** modes such as idle breathe, thinking pulse, success, error, and UwU RGB matching).

## Considered Options

- **No onboard RGB (rely solely on docked UwU Stealth underglow):** Rejected because the UwU Stealth's rear diffuser sits only under the keypad; adding a matching smoked **Diffuser Rim** on UWU-terminal unifies the two halves visually and provides ambient desk-level feedback for **Avatar States** even from peripheral vision.
- **Direct 3.3V ESP32-S3 GPIO drive without level shifting:** Rejected because 5V addressable LEDs specify `VIH ≥ 0.7 × VDD` (~3.5V), making unshifted 3.3V data marginal across USB VBUS tolerance and temperature; a single `SOT-23-5` TI `SN74LV1T34` adds deterministic noise margin for ~$0.18.
- **Uncapped full-brightness RGB ring (>400 mA):** Rejected because 6–8 LEDs at full white (~60 mA each) would consume 360–480 mA and risk tripping the host USB-C 1.5A power budget during simultaneous UwU Stealth RGB + `MAX98357A` Foley peaks.

## Consequences

- **Single Motherboard** schematic and PCB layout must reserve one RMT-capable `ESP32-S3` GPIO, `TI SN74LV1T34` (`SOT-23-5`), series data damping + local decoupling, and reverse-mount LED footprints/keepouts aligned with the **Diffuser Rim** light path.
- Firmware must enforce a global software current/brightness limiter (≤150–200 mA max) across all **Wire Protocol**, **Web Configurator**, and **Mini MCP** RGB commands.
- Enclosure CAD (`hardware/`) must incorporate a thin smoky-translucent polycarbonate **Diffuser Rim** or rear light-pipe between the bead-blasted matte-black anodized aluminum shell and **Weighted Base** without compromising the **Sealed Acoustic Chamber** seal.

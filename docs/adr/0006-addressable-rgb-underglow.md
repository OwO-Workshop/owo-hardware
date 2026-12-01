---
status: accepted
---

# Addressable RGB Underglow with Coplanar Smoky Diffuser Rim

OwO Terminal and OwO Pad each integrate 4–8 addressable RGB LEDs (baseline: 6× reverse-mount `SK6812MINI-E`, or `WS2812B-2020` / `SK6812-3535`) driven on the Terminal by one `ESP32-S3` RMT GPIO through a Tier-1 3.3V→5V single-gate level shifter (`TI SN74LV1T34`, with diode-drop fallback), diffused through a thin smoky-translucent polycarbonate **Diffuser Rim** that mirrors the **UwU Stealth** rear diffuser aesthetic. Firmware enforces a software current cap of **≤150–200 mA** so **Ambient RGB** stays comfortably inside the single-cable 5V USB-C power budget alongside the `ESP32-S3`, `RM690B0` AMOLED, `MAX98357A` Foley peaks, and docked keypad, while remaining fully programmable via the **Wire Protocol**, **Web Configurator**, and **Mini MCP** (including reactive **Avatar State** modes such as idle breathe, thinking pulse, success, error, and Pad/UwU RGB matching).

## Mandatory Coplanar Light-Bar Z-Datum (Locked Across Both Halves)

To guarantee that a docked **OwO Terminal + OwO Pad** pair forms **one continuous, unbroken, laser-level LED light bar** with zero vertical step across the front magnetic dock seam, both units lock the exact same exterior lower plinth stackup from the desk surface (`Z = 0.0 mm`) across all enclosure variants (including `ADR-0009` and speakerless slim wedges):

| Layer | Locked Z-Band | Thickness | Design Rule (Both `OwO Terminal` & `OwO Pad`) |
|---|---:|---:|---|
| **Recessed Silicone Foot** | `Z = 0.0–1.0 mm` | `1.0 mm` | Flush desk gap concealing bottom fasteners on both halves |
| **Exterior Satin-Brass Skirt (`Weighted Base`)** | `Z = 1.0–4.5 mm` | `3.5 mm` | Identical `3.5 mm` visible exterior skirt on both halves; **any extra Terminal ballast sits strictly inside the internal base pocket** (`> Z = 4.5 mm`), never raising the exterior brass-to-diffuser seam |
| **Smoky Polycarbonate `Diffuser Rim`** | **`Z = 4.5–6.7 mm`** | **`2.2 mm`** | **Strictly coplanar `Z = 4.5–6.7 mm` on BOTH `OwO Terminal` and `OwO Pad`** (`0.6 mm` inset architectural reveal) so docked underglow reads as a single uninterrupted light bar |

## Considered Options

- **No onboard RGB (rely solely on docked UwU Stealth underglow):** Rejected because the UwU Stealth's rear diffuser sits only under the keypad; adding a matching smoked **Diffuser Rim** on OwO Terminal unifies the two halves visually and provides ambient desk-level feedback for **Avatar States** even from peripheral vision.
- **Mismatched exterior brass/diffuser heights between Terminal and Pad (e.g., `5.0 mm` Terminal brass vs. `3.5 mm` Pad brass):** Rejected because raising the Terminal's exterior brass skirt shifts its diffuser band upward (`Z = 6.0–8.5 mm` vs. `4.5–6.7 mm`), creating a visible staircase break in the LED line at the dock seam. Extra Terminal mass belongs strictly inside the milled internal base pocket while the exterior skirt stays locked at `Z = 1.0–4.5 mm`.
- **Direct 3.3V ESP32-S3 GPIO drive without level shifting:** Rejected because 5V addressable LEDs specify `VIH ≥ 0.7 × VDD` (~3.5V), making unshifted 3.3V data marginal across USB VBUS tolerance and temperature; a single `SOT-23-5` TI `SN74LV1T34` adds deterministic noise margin for ~$0.18.
- **Uncapped full-brightness RGB ring (>400 mA):** Rejected because 6–8 LEDs at full white (~60 mA each) would consume 360–480 mA and risk tripping the host USB-C 1.5A power budget during simultaneous keypad RGB + `MAX98357A` Foley peaks.

## Consequences

- **Single Motherboard** schematic and PCB layout must reserve one RMT-capable `ESP32-S3` GPIO, `TI SN74LV1T34` (`SOT-23-5`), series data damping + local decoupling, and reverse-mount LED footprints/keepouts aligned with the `Z = 4.5–6.7 mm` **Diffuser Rim** light path.
- Firmware must enforce a global software current/brightness limiter (≤150–200 mA max) across all **Wire Protocol**, **Web Configurator**, and **Mini MCP** RGB commands.
- Enclosure CAD (`hardware/`) for **both `OwO Terminal` and `OwO Pad`** must enforce the exact coplanar plinth datum (`1.0 mm` silicone foot `Z = 0–1.0 mm` → `3.5 mm` exterior satin-brass skirt `Z = 1.0–4.5 mm` with internal-only extra Terminal ballast → **`2.2 mm` smoky polycarbonate Diffuser Rim strictly at `Z = 4.5–6.7 mm`**) without compromising the **Sealed Acoustic Chamber** seal on acoustic revisions.

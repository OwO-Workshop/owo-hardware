---
status: partially-superseded
superseded-by: 0011-v3-rear-audio-s1-and-p0-hardware-locks
---

# 2.41-inch 4:3 AMOLED and Sealed Passive-Radiator Foley Acoustics

> **Status: Partially superseded by [`ADR-0011`](./0011-v3-rear-audio-s1-and-p0-hardware-locks.md)** (previously `ADR-0010`) — The `2.41"` `600×450` `RM690B0` QSPI AMOLED remains **Active** (with Mouser-stocked 2nd-source `American Bright LED AB-J240-A800R`), and v1 Foley audio is **Active** via a factory-sealed rear-firing `Same Sky CES-693118-34L200` (`300 Hz`) + `MAX98357AETE+T` behind a rear CNC micro-dot grille — replacing the legacy DIY sealed acoustic chamber, Dayton driver/passive radiator, O-rings, and `470 µF` electrolytic capacitor.

UWU-terminal pairs a non-touch `2.41"` `600×450` (4:3 landscape) `RM690B0` QSPI AMOLED (~311 PPI) with an `Analog Devices MAX98357A` I2S Class-D amplifier driving a 30–40 mm high-excursion speaker inside a **Sealed Acoustic Chamber** tuned with a miniature passive radiator. The 4:3 AMOLED gives infinite blacks that blend invisibly into the matte-black CNC bezel at classic desktop-terminal proportions, while the sealed passive-radiator chamber delivers warm, tactile **Foley Clips** instead of tinny buzzer audio.

## Considered Options

- **IPS LCD or square/round watch display:** Rejected because IPS backlight bleed ruins the floating-avatar look against matte-black anodized aluminum, and 4:3 landscape matches miniature retro/desktop terminal ergonomics better than round or narrow-strip screens.
- **Touchscreen glass:** Rejected to keep the front glass smudge-free and enforce zero external controls (all input lives on the UwU Stealth and host).
- **Tiny 15–20 mm smartphone/laptop speaker without sealed volume:** Rejected because thin drivers sound harsh and shrill on Foley effects, undermining the gift-grade feel.

## Consequences

- Touch lines on the `RM690B0` module stay unconnected in hardware and firmware.
- Early firmware graphics and protocol development can start immediately on an off-the-shelf Waveshare `2.41"` AMOLED dev board before the v1 Single Motherboard is fabricated.
- Enclosure CAD must reserve airtight internal acoustic volume, elastomeric driver isolation, and a clean aperture for the miniature passive radiator alongside the CNC **Weighted Base**.

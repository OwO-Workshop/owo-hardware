---
status: partially-superseded
superseded-by: 0010-speakerless-s1-pure-02-slim-wedge
---

# 2.41-inch 4:3 AMOLED and Sealed Passive-Radiator Foley Acoustics

> **Status: Partially superseded by [`ADR-0010`](./0010-speakerless-s1-pure-02-slim-wedge.md)** — `2.41"` `RM690B0` AMOLED remains **Active**; Audio/Foley dropped for v1.

UWU-terminal pairs a non-touch `2.41"` `600×450` (4:3 landscape) `RM690B0` QSPI AMOLED (~311 PPI) with an `Analog Devices MAX98357A` I2S Class-D amplifier driving a 30–40 mm high-excursion speaker inside a **Sealed Acoustic Chamber** tuned with a miniature passive radiator. The 4:3 AMOLED gives infinite blacks that blend invisibly into the matte-black CNC bezel at classic desktop-terminal proportions, while the sealed passive-radiator chamber delivers warm, tactile **Foley Clips** instead of tinny buzzer audio.

## Considered Options

- **IPS LCD or square/round watch display:** Rejected because IPS backlight bleed ruins the floating-avatar look against matte-black anodized aluminum, and 4:3 landscape matches miniature retro/desktop terminal ergonomics better than round or narrow-strip screens.
- **Touchscreen glass:** Rejected to keep the front glass smudge-free and enforce zero external controls (all input lives on the UwU Stealth and host).
- **Tiny 15–20 mm smartphone/laptop speaker without sealed volume:** Rejected because thin drivers sound harsh and shrill on Foley effects, undermining the gift-grade feel.

## Consequences

- Touch lines on the `RM690B0` module stay unconnected in hardware and firmware.
- Early firmware graphics and protocol development can start immediately on an off-the-shelf Waveshare `2.41"` AMOLED dev board before the v1 Single Motherboard is fabricated.
- Enclosure CAD must reserve airtight internal acoustic volume, elastomeric driver isolation, and a clean aperture for the miniature passive radiator alongside the CNC **Weighted Base**.

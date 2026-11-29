---
status: accepted
---

# Single Modular Motherboard with Tier-1 BOM Policy

UWU-terminal uses a **Single Motherboard** partitioned into four cleanly decoupled schematic and layout sub-blocks (USB Hub/IO, MCU, Display + rails, Audio I2S) populated exclusively with high-stock Tier-1 parts (`Espressif`, `Microchip`, `TI`, `Silicon Labs`, `Analog Devices`, `ST`) in standard `0603` / `SOIC` / `QFN` / `SOT-23` packages. This keeps assembly reliable at PCBWay, avoids fragile board-to-board interconnects, and ensures both personal gift builds and any future Wooting productization remain sourceable 3+ years out.

## Considered Options

- **Multi-PCB stacked carrier + daughterboards:** Rejected because inter-board connectors add cost, height inside a tight desktop enclosure, and mechanical failure points. An off-the-shelf adapter is permitted only if recessed Hidden Coupling geometry strictly demands it.
- **Cheapest LCSC / single-source hobbyist ICs (e.g., CH340, SL2.1A, generic bucks):** Rejected because undocumented silicon, erratic stock, and driver quirks undermine gift reliability and disqualify the design from serious OEM adoption.

## Consequences

- Schematic sheets and PCB placement must enforce clean electrical and physical boundaries around the Display + rails and Audio I2S sub-blocks so a future motherboard revision can swap panels or amplifiers without re-engineering the hub or MCU.
- Unit silicon cost is slightly higher than bargain hobbyist parts, offset by lower assembly risk, zero board-to-board harnesses, and 12-year MCU longevity (`ESP32-S3-WROOM-1-N16R8`).

# Mini 3-Key MacBook Pro — Variation `v03`: 3.5" 3:2 Studio Pro

**Concept:** Widened `88.0 mm` Space Black CNC unibody with iconic MacBook Pro micro-drilled top-firing flank speaker grilles, a commanding **`3.5" 3:2` display (`73.5 × 49.0 mm`)** in a razor-thin `7.0 mm` lid, and a stepped/recessed 3-key mechanical keyboard deck that allows **100% flush 4-sided clamshell closure** over full-travel MX switches.

## Exact Dimensions & Geometry

| Metric | Value | Notes |
|---|---|---|
| **Closed footprint (W × D)** | **`88.0 × 58.0 mm`** | Flush 4-sided clamshell (`1.52:1` MBP-like proportion) |
| **Closed height (total / body)** | **`32.65 mm`** / `31.65 mm` | Includes `1.0 mm` circular silicone feet + `0.25 mm` gasket seal |
| **Open dimensions @ 110° (W × D × H)** | **`88.0 × 81.7 × 78.0 mm`** | Lid reclined `20°` back from vertical; lower spine clears rear I/O |
| **Lid dimensions (W × H × T)** | **`88.0 × 58.0 × 7.0 mm`** | Bead-blasted Space Black 6061 aluminum w/ debossed glossy `OwO` top emblem |
| **Active display area (3.5" 3:2)** | **`73.5 × 49.0 mm`** | `3.48"` (`~3.5"`) diagonal, exact `3:2` aspect, **`3,601.5 mm²`** (`2.00×` area of `2.41"` baseline) |
| **Bezels (Side / Top & Bottom)** | **`7.25 mm`** / **`4.50 mm`** | Symmetrical edge-to-edge obsidian cover glass |
| **Screen-to-Lid Area Ratio** | **`70.56%`** | `3,601.5 / 5,104.0 mm²` (up from `44.39%` on `75 × 54 mm` 2.41" baseline) |
| **Vertical Base Stack** | `1.0` feet / `3.4` brass / `2.1` RGB / `18.9` alu | Satin C360 brass Weighted Base (`Z = 1.0–4.4 mm`), smoky PC RGB Diffuser Rim (`Z = 4.4–6.5 mm`), raised CNC deck (`Z = 25.4 mm`) |
| **Stepped Keyboard Deck** | `60.8 × 30.4 mm` @ `Z = 20.6 mm` | Recessed `4.8 mm` below the `25.4 mm` speaker flanks; backlit switch well @ `Z = 17.6 mm` |
| **Keycap Clearance When Closed** | **`0.85 mm`** glass-to-rim (`0.60 mm` nominal) | 3× XDA PBT keycaps on `19.05 mm` pitch (rim `Z = 24.80 mm`, dish `Z = 24.22 mm`) tuck cleanly beneath the `Z = 25.65 mm` closed glass plane |
| **Flank Speaker Grilles** | **250 CNC micro-holes** (125 / side) | `5 × 25` staggered `Ø0.84 mm` arrays flanking both sides of the 3-key well (`X = ±33.4..40.6 mm`, `Y = -17.2..+21.8 mm`) |
| **Hand Scale Audit (`MediumRightHand`)** | **0 collisions, `0.20–0.30 mm` contact** | Key 1: `0.298 mm`, Key 2: `0.204 mm`, Key 3: `0.206 mm`; `0` triangle overlaps vs shell/keycaps; wrist lowest `Z = +2.70 mm` above desk |

## Honest Display Sourcing Note (`3.5" 3:2` AMOLED vs IPS / MIPI-DSI / RGB)

While the `3.5" 3:2` (`73.5 × 49.0 mm`) canvas is transformative visually—comfortably fitting both the glowing OwO companion face AND a live agent telemetry/code pane side-by-side—sourcing requires an explicit engineering trade-off versus the baseline `2.41"` QSPI `RM690B0` AMOLED:

1. **No off-the-shelf Tier-1 `3.5" 3:2` QSPI AMOLED exists at low MOQ.** Almost all low-MOQ `3.5"` panels (`70–74 × 48–50 mm` active area) are **IPS TFT LCDs** (`480×320` HVGA or `720×480` / `960×640` 3:2) using `ILI9488`, `ST7796`, or `NV3052C` controllers over SPI, 16-bit RGB parallel, or 2-lane MIPI-DSI.
   - **Pros:** Widely stocked ($8–$18), 5+ year industrial supply longevity, easy mechanical fit inside `88 × 58 × 7 mm`.
   - **Cons:** Backlight bleed prevents true `#000000` bezel fusion unless optically bonded with a dark anti-reflective cover lens; higher backlight current (`150–250 mA` at full brightness) squeezes the USB-C 500 mA / 1.5 A power budget alongside RGB + speaker peaks.
2. **High-res `3.5"` IPS (`720×480` / `960×640`) or smartphone/handheld `3.5"–4.0"` AMOLEDs require MIPI-DSI.**
   - `ESP32-S3` lacks a native MIPI-DSI peripheral (and its RGB parallel interface becomes PSRAM-bandwidth-bound above `480×320`–`800×480`).
   - Adopting a true MIPI-DSI AMOLED (e.g., `3.81"`–`4.0"` handheld OLED class, `$22–$38` BOM) or high-DPI MIPI-DSI `3.5" 3:2` IPS would motivate stepping the MCU to **`ESP32-P4`** (native 2-lane MIPI-DSI) or adding a bridge IC (`SSD2828`) — a deliberate departure from the v1 `ESP32-S3-WROOM-1-N16R8` + QSPI `RM690B0` baseline in `docs/SPEC.md`.

## Estimated Acoustic Chamber Volume Gained (`88.0 mm` Width)

Widening the chassis from `75.0 mm` to `88.0 mm` creates **two full-length side acoustic wings** (`13.6 mm` wide external / `~10.0 mm` internal cavity each) directly linked to the rear acoustic deck:

- **Left & Right Flank Cavities:** `2 × (10.0 mm W × 48.0 mm L × 14.5 mm H) ≈ 13.9 cm³` gross (`~12.0 cm³` net after ribs/gaskets).
- **Rear Acoustic Bridge (`Y = +12..+33 mm`):** `83.0 mm W × 18.0 mm D × 13.5 mm H ≈ 20.2 cm³` gross (`~10–13 cm³` net after mainboard, dual rear USB-C ports, and hinge clutch pocket).
- **Total Net Sealed Acoustic Volume:** **`~22–25 cm³`** vs `~11–13 cm³` in a cramped `75 mm` rear base — a **`+10 to +12 cm³` gain (~1.9× cavity volume)**.
- **Acoustic Payoff:** Supports either twin top-firing `12×25 mm` / `15×28 mm` high-excursion racetrack drivers mounted directly beneath the left & right MacBook Pro grilles with a shared rear passive radiator, or a central `28×40 mm` high-excursion driver ported forward into both top-firing flank grilles for wide stereo-like nearfield desk presence.

## Magnetic Dock Width Compatibility Note

Baseline **OwO Pad** and **Wooting UwU Stealth** are **`75.0 mm` wide**, whereas `v03` widens the Studio Pro unibody to **`88.0 mm`**:

- **U-Frame Acoustic Saddle (modeled here):** The `88.0 mm` Terminal wraps around the recessed `60.8 mm` center keyboard bay via its two `13.6 mm` acoustic speaker flanks so the flank speaker grilles are **100% acoustically live** (sealed directly to the Terminal's internal speaker chamber with zero audio across pogo pins). A matching compact **`60 mm` Studio Pro 3-key Pad Core** docks magnetically inside the bay via the centered 4-pin pogo header; legacy **`75 mm` OwO Pad** or **Wooting UwU Stealth** units cannot nest inside the `60.8 mm` bay and instead connect cleanly over **Rear Hub Port 1 USB-C** (preserving 100% electrical and Web Configurator compatibility).
- **Alternative Flat Front Seam (`Y = +12 mm`):** Keeps the standard centered 4-pin pogo dock (`2.54 mm` pitch + `±15.5 mm` N52 magnets) exposed across a flat front wall so a legacy `75 mm` OwO Pad snaps on directly (leaving `6.5 mm` side step-ins), while a matching `88 mm` OwO Pad sits flush—at the cost of moving the flank speaker grilles onto the detachable Pad (limiting them to passive vents or gasketed pass-through ducts).

## Renders

- [`01-open-docked.png`](01-open-docked.png) — Hero 3/4 view open at `110°` showing the `3.5" 3:2` split Studio Pro UI, flank micro-drilled speaker grilles, stepped 3-key XDA mechanical deck, satin-brass Weighted Base, and smoky RGB Diffuser Rim.
- [`02-folded-closed.png`](02-folded-closed.png) — Folded shut (`0°`) 3/4 view showing the flush `88.0 × 58.0 × 32.65 mm` Space Black ingot, seamless debossed glossy `OwO` top emblem, front thumb scoop, brass lower reveal, and soft standby RGB glow.
- [`03-hand-scale.png`](03-hand-scale.png) — Elevated 3/4 view with verified `MediumRightHand` resting Index/Middle/Ring fingertips cleanly (`0.20–0.30 mm`, `0` collisions) on the 3 keys, demonstrating how large and legible the `3.5" 3:2` screen reads behind a real adult hand.

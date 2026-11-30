# Mini 3-Key MacBook Pro Variation `v06` — Stealth Cyberdeck Clamshell (`2.8"` 4:3 Tall + Brass Hinge Pods)

Bridges rugged **ThinkPad / Cyberdeck industrial grit** with the **folding Mini 3-Key MacBook Pro** clamshell architecture. Pairs a tall retro-square `2.8"` 4:3 display inside a bold chamfered matte-black CNC 6061 aluminum lid with **exposed machined satin-brass twin hinge knuckles/pods**, CNC side acoustic vents, a recessed flush 3-key MX `OwO Pad` deck, and a `100%` flat-folding `29.8 mm` closed profile.

## Renders

| View | File | Highlights |
|---|---|---|
| Hero Open (`110°`) | [01-open-docked.png](./01-open-docked.png) | Bold chamfered lid open `110°`, glowing `2.8"` 4:3 pure-black OLED (`◉ ◡ ◉` + retro telemetry + `OwO CYBER • 2.8" 4:3`), exposed satin-brass twin hinge pods, CNC flank acoustic slots, recessed 3-key deck w/ emerald/cyan/amber RGB underglow |
| Folded Shut (`0°`) | [02-folded-closed.png](./02-folded-closed.png) | **100% flat-shut** `29.8 mm` matte-black chamfered cyberdeck brick, gleaming satin-brass twin hinge pods at rear corners, CNC top lid perimeter groove + debossed `OwO` + corner status LED dot, emerald-teal standby RGB Diffuser Rim |
| Hand Scale (50th-pct Adult) | [03-hand-scale.png](./03-hand-scale.png) | Verified `MediumRightHand` (`medium_hand.blend`) resting Index/Middle/Ring fingertips cleanly (`0.07–0.14 mm` gap, `0` collisions) on the 3 recessed keys |

## Exact Mechanical Dimensions

| Dimension | Value | Notes |
|---|---|---|
| **Closed Footprint (`W × D × H`)** | **`78.0 × 57.0 × 29.8 mm`** | Lid (`78.0 × 52.0 × 7.0 mm`) sits 100% flush with front edge (`Y = -26.5 mm`), resting on `0.20 mm` corner silicone micro-bumpers above the `22.6 mm` base deck (`22.8 → 29.8 mm`); rear `5.0 mm` bolster houses exposed `Ø9.2 mm` brass hinge pods (`Z = 20.6 → 29.8 mm`) |
| **Open Envelope (`110°`, `W × D × H`)** | **`78.0 × 74.1 × 74.9 mm`** | `Y ∈ [-26.5, +47.6] mm`, `Z ∈ [0.0, 74.9] mm`; `20°` recline past vertical |
| **OwO Pad (Front Detachable Deck)** | `78.0 × 26.5 × 22.6 mm` | Detaches cleanly at `Y = 0.0 mm` (4-pin Mill-Max magnetic pogo dock + dual `Ø6.0 mm` N52 alignment magnets + standalone rear USB-C at `X = -27.5 mm`) |
| **OwO Terminal (Rear Base)** | `78.0 × 30.5 × 22.6 mm` | Houses USB2514B hub, ESP32-S3, CP2102N, sealed acoustic chamber, dual rear USB-C (`X = ±20.0 mm`), rear bass vent, and twin flank CNC acoustic slots |
| **Shared Lower Z-Stack** | `1.0` feet + `3.2` brass + `2.2` PC diffuser + `16.2` CNC alu = `22.6 mm` | Continuous horizon across both Pad and Terminal |
| **Recessed Flush MX Key Well** | `59.6 × 20.4 mm`, floor `Z = 14.0 mm` | `8.6 mm` deep CNC pocket; low-profile sculpted XDA/DSA PBT keycaps (`18.1 × 18.1 mm`, `19.05 mm` pitch) sit at `Z = 22.10 mm` rim (`21.75 mm` dish) — **`0.50 mm` recessed below the `22.60 mm` deck rim**, giving `0.70 mm` closed-lid glass clearance |
| **Display Lid (`W × H × T`)** | **`78.0 × 52.0 × 7.0 mm`** | `1.55 mm × 45°` machined cyberdeck perimeter chamfers, `R2.4 mm` outer corners, `0.48 mm` recessed top armor groove + 3 rear ribs + micro status LED |
| **Active Display Area (`2.8"` 4:3)** | **`56.9 × 42.7 mm`** (`24.30 cm²`) | Exact `4:3` (`1.333:1`, `71.1 mm` / `2.80"` diagonal); **`+35.1%` active area** vs baseline `2.41"` (`48.96 × 36.72 mm`, `17.98 cm²`) |
| **Screen-to-Lid Ratio** | **`59.9%`** | `2429.6 mm² / 4056.0 mm²` (`4.50 mm` top bezel, `4.80 mm` bottom chin, `10.55 mm` armored side rails framing the chamfered shell) |

## Honest `2.8"` 4:3 Panel Sourcing Assessment

> **Supply-Chain Trade-Off vs. Spec Baseline (`2.41"` RM690B0 QSPI AMOLED):**
> While `56.9 × 42.7 mm` (`2.8"` 4:3) feels dramatically bigger and more terminal-authentic (`+35.1%` area over `2.41"`), **true off-the-shelf `2.8"` 4:3 QSPI AMOLED panels are NOT a standard catalog commodity** as of 2025–2026:
> 1. **Catalog `2.8"` 4:3 panels are predominantly IPS/TFT LCD** (e.g., `640×480` VGA IPS RGB/SPI or `320×240` `ILI9341`/`ST7789` TFT — cheap, abundant, exact `56.9 × 42.7 mm` active area, but backlight glow replaces true `#000000` OLED blacks and requires backlight boost driver).
> 2. **Closest off-the-shelf QSPI/MIPI AMOLEDs** are the spec-baseline **`2.41"` `600×450` (`RM690B0`, exact 4:3, `48.96 × 36.72 mm`)** or **`2.8"` 1:1 square (`480×480`) / 16:9 widescreen AMOLEDs** (which shift aspect ratio away from classic 4:3).
> 3. **Recommended path if `v06` advances to EVT:** Either (a) adopt a high-contrast **`2.8"` `640×480` IPS** with an optical dark-tinted polaroid AR cover glass for the cyberdeck look, or (b) scale the `v06` chamfered brass-hinge-pod lid down ~10% (`72 × 46 × 7.0 mm`) around the guaranteed-stock **`2.41"` `600×450` `RM690B0` QSPI AMOLED** (`54.3%` screen-to-lid) to keep true zero-black OLED + single-lane QSPI ESP32-S3 compatibility.

## Acoustic Chamber & Thermal / I/O Packaging

- **OwO Terminal Internal Volume:** Outer rear base (`78.0 × 30.5 × 22.6 mm`) minus `1.0 mm` feet, `3.2 mm` brass plinth, `2.2 mm` diffuser channel, `1.6 mm` mainboard PCB (`Z = 6.6–8.2 mm`), and `2.0 mm` CNC walls yields **`~21.5 cm³` gross cavity** (`72.0 × 24.5 × 12.2 mm`).
- **Sealed Acoustic Chamber:** Dedicating the center-right/flank bays (clear of rear USB-C ports at `X = ±20.0 mm` and pogo header at `Y = 0`) leaves **`~13.8 cm³` net sealed acoustic volume**.
- **Driver & Vent Topology:** Accommodates a compact **`28 mm` round** or **`30 × 20 mm` racetrack** high-excursion neodymium speaker driven by `MAX98357A` I2S, coupled to a **`22 × 10 mm` rear mini passive radiator** (venting behind the 5 rear stadium slots) plus **dual 5-slot CNC flank acoustic vents** (`X = ±39.0 mm`, `Y ∈ [4.5, 18.5] mm`) with dark woven acoustic mesh backing and subtle top-deck relief slots.

## Twin-Knuckle Brass Hinge & FPC Routing Notes

- **Exposed Twin Satin-Brass Pods:** Left (`X ∈ [-38.4, -26.2] mm`) and right (`X ∈ [+26.2, +38.4] mm`) CNC-turned C360 satin-brass cylinders (`Ø9.2 mm`, `12.2 mm` wide each) with lathe micro-grooves, flush stainless hex axle end-caps, and brass yoke straps into the lid spine. Houses dual off-the-shelf **`Ø5.0–6.0 mm` steel torque friction hinges** (`~0.18–0.22 N·m` combined torque, easily holding the `~48 g` aluminum+glass lid rock-solid at `0°–135°` with one-hand opening via the `19 mm` front thumb notch).
- **Concealed Central Clutch (`X ∈ [-25.6, +25.6] mm`, `Ø7.4 mm`):** Dark anodized central barrel sits cleanly between the two brass pods, routing a **`12 mm` wide Kapton display FPC** in a `270°` gentle service loop with `R ≥ 2.5 mm` bend radius — zero exposed flex cables in either `0°` closed or `110°` open positions.
- **Flat-Fold MX Key Well Trade-Off:** Achieving `29.8 mm` total closed thickness with genuine 5-pin MX hot-swap sockets (`Kailh CPG151101S11`) requires using **short-profile sculpted PBT keycaps (`7.6 mm` tall, e.g., DSA / low-profile XDA)** plus an ultra-thin `2.2 mm` recessed brass under-plate directly beneath the `OwO Pad` PCB (`Z = 5.0–6.6 mm`), keeping total switch+cap stack flush at `Z = 22.10 mm` (`0.50 mm` below the `22.60 mm` deck rim).

## Ergonomic Hand-Scale Verification (`MediumRightHand`)

Evaluated directly on the Subsurf-level-2 rigged mesh (`medium_hand.blend`, 50th-percentile ANSUR II adult right hand, translated `Y = -13.2 mm`, `Z = -5.91 mm`):

| Check | Measured Result | Status |
|---|---|---|
| Index fingertip → Key 1 dish (`Z = 21.75 mm`) | `min Z = 21.89 mm` (**`+0.14 mm`** gap) | PASS (`< 0.3 mm`) |
| Middle fingertip → Key 2 dish (`Z = 21.75 mm`) | `min Z = 21.82 mm` (**`+0.07 mm`** gap) | PASS (`< 0.3 mm`) |
| Ring fingertip → Key 3 dish (`Z = 21.75 mm`) | `min Z = 21.83 mm` (**`+0.08 mm`** gap) | PASS (`< 0.3 mm`) |
| Lowest wrist surface vs. desk (`Z = 0.0 mm`) | `min Z = +0.11 mm` (**`0`** desk collisions) | PASS |
| Pad aluminum rim / Terminal / Keycap penetration | `pad_rim = 0`, `term = 0`, `keycap_pen = 0` | PASS |

## Reproducibility

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --python-exit-code 1 \
  --python hardware/mockups/mbp-variants/v06-thinkpad-cyber-clamshell/build_mockup.py
```

# Concept C — "Pedestal Tilt-Head Mini CRT" (`03-pedestal-mini-crt`)

Evolution of Prototype 05 into the locked **OwO Terminal + OwO Pad** hardware architecture: a sculpted matte-black CNC miniature CRT display head cantilevered `18 mm` above an ultra-heavy satin-brass weighted pedestal that flush-docks magnetically with the shared **OwO Pad**.

## Renders

- [01-hero-docked.png](01-hero-docked.png) — 3/4 hero studio view (docked, glowing 2.41" 4:3 AMOLED `( ◕ ◡ ◕ )`, Diffuser Rim, satin-brass Weighted Base, per-key XDA glow)
- [02-detached-pogo.png](02-detached-pogo.png) — OwO Pad slid `35.0 mm` forward & rotated `12°`, exposing Terminal 4-pin gold `Mill-Max` pogo dock (`2.54 mm` pitch), `2× Ø6 mm` N52 magnets, `1.0 mm` alignment step, and Pad flush gold target pads + recessed standalone rear USB-C (`X = -24 mm`)
- [03-rear-io-acoustics.png](03-rear-io-acoustics.png) — Rear 3/4 view showing tapered CRT acoustic bustle, circular CNC micro-perforated speaker/PR grille, machined aluminum neck, and `2×` recessed rear USB-C ports (Host Upstream + Hub Port 1 Downstream)
- [04-side-profile.png](04-side-profile.png) — `135 mm` telephoto side profile emphasizing the `12°` upward-tilted CRT head floating cleanly over the heavy brass pedestal and flush `20.0 mm` pedestal-to-Pad alignment

---

## Exact Outer Dimensions (`mm`)

| Subassembly / Feature | Width (`X`) | Depth (`Y`) | Height (`Z`) | Notes |
| --- | ---: | ---: | ---: | --- |
| **OwO Terminal — Weighted Pedestal Base** | `75.0` | `72.0` | `20.0` | `1.0 mm` silicone desk gap + `6.5 mm` chamfered satin-brass plinth + `2.5 mm` smoky PC Diffuser Rim + `10.0 mm` matte-black 6061-T6 aluminum skirt |
| **OwO Terminal — Machined Neck / Stem** | `26.0` | `18.0` | `~18.0` clear gap | Rises from rear-center of pedestal (`Y = 44–62 mm`, `30×22 mm` stepped base collar); leaves `44 mm` cantilevered shadow deck in front |
| **OwO Terminal — Mini CRT Display Head** | `78.0` | `64.0` | `58.0` | Tilted upward `12°`; rear bustle tapers cleanly to `59.2 × 45.4 mm`; zero physical buttons or knobs |
| **OwO Terminal — Total Assembly** | `78.0` | `72.0` | `93.8` | Front CRT overhang stays within pedestal footprint (`Y = +1.7..+70.3 mm`), keeping CG centered directly over the `6.5 mm` brass base |
| **2.41" 4:3 Landscape AMOLED (`RM690B0`)** | `48.96` active | — | `36.72` active | Inside `51.56 × 38.72 mm` cover glass seated `4.6 mm` deep in chamfered CNC CRT bezel |
| **OwO Pad (Shared Standard)** | `75.0` | `56.6` | `20.0` (`28.2` top of keycaps) | `1.0 mm` desk gap + `3.5 mm` brass plinth + `2.2 mm` Diffuser Rim + `13.3 mm` alu shell; `3×` XDA PBT keycaps (`18.1 × 18.1 × 8.6 mm` on `19.05 mm` pitch) |
| **Combined Docked Footprint** | `78.0` max (`75.0` base) | `128.85` | `93.8` | `0.25 mm` visual magnetic parting seam at `Y = 0` (`Pad` rear face `Y = -0.25 mm`) |

### Magnetic Pogo Dock Datum (Collision-Free)
- **Horizontal datum:** `Z = 15.6 mm` for `4×` gold `Mill-Max` pogo pins/target pads (`2.54 mm` pitch, `X = ±1.27, ±3.81 mm`) and flanking `2× Ø6.0 mm` N52 magnets (`X = ±22.0 mm`).
- **Alignment step:** `31.0 × 1.0 × 1.3 mm` centered CNC step at `Z = 10.75 mm` (`X ∈ [-15.5, +15.5]`), keeping full clearance from the Pad's recessed standalone USB-C port (`X = -24.0 mm, Z = 9.4 mm`, `1.4 mm` solid aluminum wall below the left N52 magnet).

---

## Estimated Sealed Acoustic Chamber Volume (`cm³`)

The tapered rear CRT bustle provides a dedicated, physically isolated sealed speaker + passive-radiator cavity behind the AMOLED bulkhead:

- **Head outer envelope (`78×58 mm` front bezel tapering over `40 mm` bustle to `59.2×45.4 mm`):** `~236 cm³` gross external volume.
- **Internal cavity behind display bulkhead (`2.5 mm` CNC 6061 wall, `12.0 mm` front allocation for AMOLED glass/bezel recess/bulkhead → `49.5 mm` internal acoustic depth):**
  - Front bulkhead cross-section: `73.0 × 53.0 mm` (`38.69 cm²`)
  - Rear bustle interior cross-section: `54.2 × 40.4 mm` (`21.90 cm²`)
  - Gross internal frustum: `(4.95 / 3) × (38.69 + 21.90 + √(38.69 × 21.90)) ≈ 148.0 cm³`
- **Internal displacements:**
  - `32–40 mm` high-excursion driver basket + magnet: `-11.0 cm³`
  - Rear passive radiator suspension clearance + internal sealing ribs/bosses: `-7.0 cm³`
  - Speaker leads + acoustic gasket/neck grommet: `-2.0 cm³`
- **Estimated Net Sealed Acoustic Volume:** **`~128 cm³`** (right inside the `125–150 cm³` target band, giving markedly richer low-mid warmth than compact wedge enclosures).

---

## CNC Machining & Single-Motherboard vs. Pedestal Routing Tradeoffs

### 1. Single-Motherboard Constraint Tradeoff (Honest Assessment)
The project baseline calls for a **single modular motherboard** inside OwO Terminal. Concept C physically separates the **Pedestal Base** (rear USB-C Host + Hub Port 1, `USB2514B` hub, `TPS2553` + `USBLC6-2SC6`, front pogo dock, ambient RGB LEDs) from the **elevated CRT Display Head** (`RM690B0` QSPI AMOLED + speaker/PR acoustic chamber) across an `18 mm` vertical aluminum neck.

- **Option 1 — Mainboard in Pedestal + High-Flex FPC/Harness up Neck (Recommended for Concept C):**
  - Keeps **one single PCB** (`~64 × 58 mm`) flat inside the `75 × 72 × 20 mm` pedestal housing all Tier-1 silicon (`USB2514B`, `ESP32-S3-WROOM-1`, `CP2102N`, `MAX98357A`, `TPS2553`, `SN74LV1T34`, RGB LEDs, rear USB-C, and right-angle pogo header).
  - Routes two clean harnesses through a hollowed `14 × 8 mm` vertical channel inside the `26 × 18 mm` CNC neck:
    1. Shielded/impedance-controlled QSPI + power FPC (`~75–90 mm` long) to the `RM690B0` AMOLED panel (must validate `40–80 MHz` QSPI signal integrity and EMI over an ~85 mm flex run, or step QSPI clock to `40 MHz` which still easily drives `600×450` at 30–60 fps).
    2. Twisted-pair 2-wire speaker lead (`JST-GH 2-pin`) from the pedestal `MAX98357A` through a silicone-potted airtight grommet into the CRT head's sealed acoustic chamber.
  - **Pros:** Preserves the **single-PCB BOM & single PCBA assembly**, keeps heat and RF (`ESP32-S3` antenna) cleanly separated from the sealed speaker magnet, and maximizes internal acoustic volume (`~128 cm³`) in the CRT head.
  - **Cons:** Adds a custom extended display FPC (or FPC interposer + extension flex) and manual blind-threading assembly step through the neck during build.
- **Option 2 — Split Two-Board Architecture (Pedestal I/O Board + Head MCU/Audio Board):**
  - **Rejected unless QSPI flex EMI fails bench testing:** adds a second PCB, board-to-board flex connectors, higher PCBA NRE, and sacrifices `~15–20 cm³` of sealed acoustic volume inside the CRT head.

### 2. CNC Machining & Cost Tradeoffs (PCBWay 6061-T6 + Brass)
- **Part Count (Terminal):** 5 primary machined/molded mechanical parts — (1) `6.5 mm` satin-brass Weighted Base plinth, (2) smoky PC Diffuser Rim, (3) Pedestal aluminum skirt + integral or bolted neck stem, (4) CRT front bezel/bustle shell, (5) CRT rear perforated acoustic backplate with perimeter silicone O-ring seal.
- **Machining Complexity:**
  - The tapered CRT bustle (`78×58 → 59.2×45.4 mm`) with deep chamfered front bezel and internal hollow cavity requires **3+2 / 5-axis CNC** or multi-setup 3-axis flip milling with ball-end surfacing on the exterior taper — adding roughly **+$18–$28/unit** over a simple 2.5D faceted prism shell at prototype/small-batch volumes (and ~$4–$7/unit at 500+ qty).
  - Splitting the neck as a separate CNC column bolted from below (pedestal) and above (CRT head) with locating dowel pins keeps both the pedestal skirt and CRT shell strictly 3-axis friendly and simplifies internal flex threading.
  - The heavy `6.5 mm` brass plinth (`~265 g` raw brass mass on the Terminal alone) dramatically lowers the center of gravity, completely eliminating tip-back risk when plugging rear USB-C cables or snapping OwO Pad on/off.
- **Acoustic Sealing:** The rear circular micro-perforated backplate (`Ø35 mm` perforated zone over an internal passive radiator or driver) seals against the CRT bustle via a recessed `Ø1.5 mm` silicone O-ring groove + `4× M2` black-oxide Torx fasteners, while the neck wire pass-through uses a molded silicone plug so the `~128 cm³` chamber remains airtight.

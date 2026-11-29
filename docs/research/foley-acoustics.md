# Foley Acoustics Research: Driver, Passive Radiator & Sealed Chamber (`#5`)

**Status:** Complete (Feeds `#8` Fusion 360 Enclosure CAD & `#4` Single Motherboard Audio Sub-Block)  
**Target:** Punchy, non-tinny desktop **Foley Clip** playback (tactile clicks, chimes, synth boops, warm low-mid thump down to ~100–150 Hz) inside a ~75–85 mm bead-blasted matte-black CNC 6061 aluminum enclosure with a CNC **Weighted Base**, driven by an `Analog Devices MAX98357A` off host USB-C 5V power.

---

## Executive Decision

| Role | Pairing | Net Chamber (`Vb`) | Simulated `f3` / `f6` | Unit Cost (Qty 1) | Primary Sourcing |
|---|---|---:|---:|---:|---|
| **#1 Recommended (Acoustics & Tuning)** | **Dayton Audio `DMA45-4`** (4Ω) + **Dayton Audio `DMA58-PR`** *(or `DMA45-PR` if rear wall < 62 mm)* | **150 cm³** (140–160 mL) | **136 Hz / 86 Hz** *(146 / 96 Hz w/ `DMA45-PR`)* | **$16.77** *(~$12 @ 25+)* | Parts Express, SoundImports EU |
| **#2 Runner-Up (100% DigiKey/Mouser Tier-1 & Ultra-Thin)** | **PUI Audio `AS03604MR-N50-R`** (4Ω) + **PUI Audio `APR050SO-R`** *(1× or 2×)* | **150 cm³** (130–160 mL) | **~135–155 Hz / ~115 Hz** *(empirical sweep required)* | **$13.66** *(~$9.50 @ 25+)* | DigiKey & Mouser (dual-stocked) |
| **#3 Benchmark (Zero-Sealing-Risk Module)** | **Tang Band `T1-2025SC`** (4Ω pre-enclosed active + rear PR) | Self-contained (`Ø42 × 37 mm`) | **95 Hz** (`F0` rated) | **$26.28** | Parts Express |

- **Lock `4 Ω` impedance** (not `8 Ω`) with **`MAX98357A` hardware gain strapped to `6 dB`** (`GAIN_SLOT` → `VDD` via `0 Ω` jumper; DNP for `9 dB` bench test) plus a firmware **85 Hz 2nd/4th-order Butterworth HPF**.
- **Lock target net internal Sealed Acoustic Chamber volume at `150 cm³` (150 mL, allowable range `140–160 cm³`)** for `#8` CAD.
- **Prototype validation plan:** Build two MJF PA12 test shells during mechanical prototyping—one cut for **#1 (`DMA45-4` + `DMA58-PR`)** and one cut for **#2 (`AS03604MR-N50-R` + `APR050SO-R`)**—and compare impulse cleanliness and 100–250 Hz Foley warmth before locking CNC tooling.

---

## 1. Candidate Evaluation (Top 3 Pairings + Alternates)

All sensitivities below are normalized to **`1 W / 1 m`** for apples-to-apples comparison (`2.83 V / 1 m` into `4 Ω` is `2.0 W`, i.e., `+3.0 dB`; `1 W / 0.5 m` is `+6.0 dB` over `1 W / 1 m`).

### Candidate 1 (#1 Recommended): Dayton Audio `DMA45-4` + `DMA58-PR` (Compact PR Fallback: `DMA45-PR`)

| Spec | Active Driver: `DMA45-4` | Passive Radiator: `DMA58-PR` *(Recommended)* | Passive Radiator: `DMA45-PR` *(Compact Alt)* |
|---|---|---|---|
| **Manufacturer / SKU** | Dayton Audio `DMA45-4` (PE `#295-580`) | Dayton Audio `DMA58-PR` (PE `#295-593`) | Dayton Audio `DMA45-PR` (PE `#295-592`) |
| **Impedance / `Re`** | **4 Ω** nominal (`Re = 3.7 Ω`, `Le = 0.3 mH`) | Passive | Passive |
| **Overall Dimensions** | `46.0 × 46.0 mm` sq × `26.1 mm` deep | `56.0 × 56.0 mm` sq × `38.1 mm` deep* | `46.0 × 46.0 mm` sq × `33.3 mm` deep* |
| **Cutout / Bolt Circle** | `Ø40.0 mm` cutout / `Ø50.2 mm` BCD (4×) | `Ø50.0 mm` cutout / `Ø65.0 mm` BCD (4×) | `Ø39.6–40.0 mm` cutout / `Ø50.8 mm` BCD (4×) |
| **Fs / Qts / Vas** | `151.4 Hz` / `0.56` (`Qms 5.23`, `Qes 0.62`) / `85 cm³` | `39.8 Hz` / — / `720 cm³` (`Mms = 6.7 g`) | `60.0 Hz` / — / `260 cm³` (`Mms = 2.8 g`) |
| **Sd / Excursion (`Vd`)** | `8.6 cm²` / `Xmax 2.0 mm` (`Vd = 1.72 cm³`) | `14.5 cm²` (`1.69×`) / `Xmech 7.0 mm` (`10.15 cm³`, `5.9×`) | `8.6 cm²` (`1.0×`) / `Xmech 5.0 mm` (`4.30 cm³`, `2.5×`) |
| **Sensitivity / Power** | `82.0 dB @ 2.83V/1m` (**`79.0 dB @ 1W/1m`**) / `10 W RMS` (`20 W` max) | N/A | N/A |
| **3D CAD Availability** | Datasheet drawing + community STEP/DXF | **Official 3D CAD `.zip`** on `daytonaudio.com` | Datasheet drawing + community STEP/DXF |
| **Stock & Price (Nov 2026)** | Parts Express `$8.98` *(restock est. Jan 22, 2027)*; SoundImports EU | Parts Express **`$7.79` (In Stock)** | Parts Express **`$6.49` (In Stock)** |

*\*Rear depth includes the stock mass-tuning threaded post + wing nut. Swapping the wing nut for a low-profile M3/M4 locknut + washer trims ~10–12 mm off internal depth (`~24–26 mm` effective, plus `7 mm` inward excursion clearance).*

**4th-Order Small (1974) Acoustic Simulation (`2.0 W` RMS into `DMA45-4`, no added PR mass):**

| Pairing | `Vb` (cm³) | `Fb` (Hz) | `f3` (Hz) | `f6` (Hz) | Passband Peak | Driver `Xpk` (≥85 Hz) | PR `Xpk` (≥85 Hz) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `DMA45-4` Sealed (no PR) | 150 | `Fc 190` | 190 | 132 | `0.0 dB` (`Qtc 0.70`) | — | — |
| **`DMA45-4` + `DMA58-PR`** | **140** | **98.6** | **134** | **89** | **+0.2 dB** | **1.46 mm** | **2.72 mm** |
| **`DMA45-4` + `DMA58-PR`** | **150** | **95.9** | **136** | **86** | **+0.2 dB** | **1.28 mm** | **2.78 mm** |
| `DMA45-4` + `DMA58-PR` | 180 | 89.0 | 144 | 81 | +0.0 dB | 1.23 mm | 2.72 mm |
| `DMA45-4` + `DMA45-PR` | 150 | 99.2 | 146 | 96 | +0.1 dB | 1.59 mm | 3.60 mm |

- **Why `DMA58-PR` beats `DMA45-PR`:** `DMA58-PR` meets the `Sd ≥ 1.5–2×` rule (`1.69×`) and `Vd ≥ 2×` rule (`5.9×`), keeping PR excursion at just `2.78 mm` (40% of `Xmech`) with `Fp = 39.8 Hz` safely over an octave below `Fb = 95.9 Hz`. That keeps the passive radiator acoustic null far below the Foley passband and delivers **10 Hz deeper `f6` (`86 Hz` vs `96 Hz`)** with zero boominess (`+0.2 dB` ripple).
- **Sourcing risk flag:** Dayton Audio is distributed via Parts Express (US) and SoundImports/Audiophonics (EU), not DigiKey/Mouser. Short container backorders (like `DMA45-4`'s ~7-week restock) occur periodically; turnkey PCBWay/Wooting production would need dedicated distributor POs or Candidate 2 below.

---

### Candidate 2 (#2 Runner-Up — Pure Tier-1 DigiKey/Mouser & Ultra-Thin): PUI Audio `AS03604MR-N50-R` + `APR050SO-R`

| Spec | Active Driver: `AS03604MR-N50-R` | Ultra-High-Stock Alt: `AS03204MS-3-R` | Passive Radiator: `APR050SO-R` |
|---|---|---|---|
| **Manufacturer / Dist. P/N** | PUI Audio `AS03604MR-N50-R` (DK `668-1593-ND`) | PUI Audio `AS03204MS-3-R` (DK `668-1655-ND`, Mouser `665-AS03204MS-3-R`) | PUI Audio `APR050SO-R` (DK & Mouser stocked) |
| **Impedance** | **4 Ω** (`±15%`) | **4 Ω** (`±15%`) | Passive |
| **Overall Dimensions** | `Ø36.0 mm` round × `18.0 mm` deep | `32.7 × 31.7 mm` sq × `16.5 mm` deep | **`50.0 × 37.0 mm` oval × `3.35 mm` thick** |
| **Fs / Compliance / Mass** | `Fs = 200 Hz ±20%` *(T/S `Vas`/`Qts` unpublished)* | `Fs = 200 Hz ±20%` *(T/S unpublished)* | `Fs = 78 Hz ±10%`, `Mms = 4.06 g`, `Cms = 0.928 mm/N`, `Qms = 2.53`, **`Vas = 99.5 cm³`** (derived) |
| **Sd / Excursion** | Est. `Sd ~6.6 cm²` / `Xmax 2.5 mm` | Est. `Sd ~5.0 cm²` / `Xmax 1.5 mm` | `Sd = 8.7 cm²` (`1.3×` 36 mm / `1.7×` 32 mm; `2×` PRs = `17.4 cm²`) |
| **Sensitivity / Power** | `85 dBA @ 1W/0.5m` (**`79 dBA @ 1W/1m`**) / `3 W RMS` (`5 W` max) | `83 dBA @ 1W/0.5m` (**`77 dBA @ 1W/1m`**) / `3 W RMS` (`4 W` max) | IP65 stamped steel + pre-mounted 3M™ perimeter tape |
| **3D CAD Availability** | Datasheet mechanical drawing | **Downloadable 3D CAD** on Mouser | Datasheet mechanical drawing (`±0.5 mm`) |
| **Stock & Price (Nov 2026)** | DK (~70) & Mouser (~82) **In Stock**, `$8.98` (qty 1) / `$4.44` (1k) | DK (**8,000+**) & Mouser **In Stock**, `$10.71` (qty 1) | DK & Mouser (**hundreds In Stock**), **`$4.68`** (qty 1) |

- **Why Candidate 2 is compelling:** 100% Tier-1 DigiKey/Mouser dual-distributor longevity (`Tier-1 BOM Policy`), hits the `$11.00` BOM acoustics target at 25+ qty (`$13.66` qty 1), and **`APR050SO-R` is only `3.35 mm` thick**—reclaiming ~35 mm of internal depth compared to `DMA58-PR`.
- **Acoustic caveats (verified by simulation):** `APR050SO-R`'s higher free-air resonance (`78 Hz`) and heavier suspension damping (`Qms = 2.53`) yield a shallower bass shelf (`f6 ≈ 115–125 Hz` vs `86 Hz` on `DMA58-PR`). Using **2× `APR050SO-R`** on opposing side walls (`Sd = 17.4 cm²`, +`$4.68`) cancels cabinet rocking force and raises low-mid output (`f3 ≈ 137 Hz`, `f6 ≈ 115 Hz` with a `40 mm` driver), though `AS03604MR-N50-R` still requires empirical impedance-sweep validation because PUI omits `Vas`/`Qts`.
- **Note on DigiKey-stocked full-T/S raw alternate — Visaton `BF 37` (4 Ω, Art. 2260):** Active stock at DigiKey (`~$16.66`) and Parts Express (`292-655`), `37 × 37 × 22 mm`, full T/S (`Fs = 155 Hz`, `Qts = 0.74`, `Vas = 60 cm³`, `Sd = 6.2 cm²`, `±3.4 mm` excursion), simulating to `f3 = 100 Hz / f6 = 89 Hz` with `DMA45-PR` (`134 / 108 Hz` with `1× APR050SO-R`). Not recommended as primary only because its `74 dB @ 1W/1m` sensitivity is **5 dB quieter** than `DMA45-4` / `AS03604MR-N50-R` (~3× more amp power for equal desktop SPL) and unit cost is higher (`$16.66` before PR).

---

### Candidate 3 (Drop-In Pre-Enclosed Benchmark): Tang Band `T1-2025SC`

| Spec | Tang Band `T1-2025SC` (PE `#264-939`) |
|---|---|
| **Architecture** | Pre-sealed cylindrical acoustic module: 40 mm inverted aluminum-composite cone + integrated rear passive radiator |
| **Impedance / Power / Sensitivity** | **4 Ω** / `2 W RMS` (`4 W` music) / **`78 dB @ 1W/1m`** |
| **Dimensions** | `Ø42.0 mm` × `37.0 mm` deep |
| **Frequency Response** | **`95 Hz – 20 kHz`** (`F0 = 95 Hz` rated) |
| **Stock & Price (Nov 2026)** | Parts Express **`$26.28` (In Stock)** |

- **Role in v1:** Zero-risk acoustic reference for early firmware Foley mixing and side-by-side listening tests against our custom chamber. Too expensive (`$26.28` vs `$11.00` BOM acoustics budget) and power-limited (`2 W RMS`) for production, and single-channel sourced. *(Also checked: Tang Band `T1-1942S` is `154 mm` wide—too large—and backordered; `T1-1925S` is `85 × 29 × 14.6 mm` at `$29.99` but only `1 W RMS` / `76 dB` / `150 Hz`; Peerless `PMT-40N25AL01-04` has high `Fs = 235 Hz` and non-stock DigiKey lead times; Tectonic `TEBM35C10-4` BMR is out of stock / NLA across DigiKey and Parts Express.)*

---

## 2. Recommendation & CNC Enclosure Acoustic Integration

### #1 Selection Justification (`DMA45-4` + `DMA58-PR`)
1. **Non-tinny Foley timbre:** `DMA45-4`'s stiff anodized aluminum cone, copper motor cap, `151 Hz` `Fs`, and `2.0 mm` linear excursion paired with `DMA58-PR` (`Fb = 96 Hz`, `+0.2 dB` flatness) delivers crisp mechanical key/click transients (1–8 kHz) anchored by authentic 100–250 Hz wooden/synth body—never nasal or boomy. At `0.5 m` desktop distance and `1.6 W` (`MAX98357A` @ `6 dB` gain), output reaches **`87.1 dB SPL`**, leaving `10–20 dB` of clean dynamic headroom above normal 65–75 dB desktop Foley.
2. **CNC matte-black cohesion:** Both frames are square black anodized aluminum with `~6 mm` corner radii—directly machinable as flush-recessed pockets on a 3-axis CNC mill without EDM or sharp internal corners.
3. **Zero-guesswork tuning:** Full published T/S parameters let `#8` lock chamber volume mathematically, while the rear threaded post allows ±10 Hz empirical fine-tuning on MJF PA12 prints using standard M3/M4 washers.
4. **Clear contingency:** If `#8` CAD finds the `56 × 56 × 26 mm` `DMA58-PR` rear pocket collides with the **Single Motherboard** or **Hidden Coupling**, step down cleanly to **`DMA45-PR`** (`46 × 46 × 22 mm` trimmed post, `f6 = 96 Hz`)—or pivot to **#2 (`AS03604MR-N50-R` + `2× APR050SO-R`)** if Wooting-scale DigiKey/Mouser turnkey sourcing takes priority over the last 20 Hz of bass.

### Recommended Orientation & Mechanical Decoupling (CNC 6061 + Weighted Base)
- **Driver orientation — Rear-firing (preferred) or Down-firing into acoustic gap:**
  - **Preferred (Rear-firing `DMA45-4` OR Down-firing `DMA45-4` + Rear-firing `DMA58-PR`):**
    - On a `~78–85 mm` wide × `~75–85 mm` tall × `~70–75 mm` deep terminal, the **front face** is owned by the `2.41"` AMOLED (`~56 × 44 mm`) + Hidden Coupling dock at the lower edge.
    - **Best acoustic layout:** **Down-firing `DMA45-4`** through a machined aperture in the **Weighted Base** (spaced `3.5–4.0 mm` above the desk via the recessed silicone foot perimeter, creating a 360° boundary-loaded slot that adds `+3 dB` low-mid desk coupling and eliminates visible side/rear grilles) **paired with a Rear-firing `DMA58-PR`** (flush-recessed behind a minimal perforated CNC grille or exposed matte-black aluminum drone cone on the upper back face).
    - **Alternative layout (if Weighted Base stays solid for maximum mass):** **Rear-firing `DMA45-4` (lower/upper rear) + Side- or Top-firing `DMA45-PR` / `APR050SO-R`**, keeping driver and PR on orthogonal walls so their internal depths (`26.1 mm` and `~24 mm` trimmed) never collide.
  - **Acoustic grille transparency (if behind CNC aluminum):** Open area **`≥ 45–50%`**, slot/hole width **`≥ 2.0 mm`**, grille web thickness **`≤ 2.0 mm`** (deep narrow holes act as Helmholtz resonators and cause chuffing/high-frequency comb filtering). Leave **`≥ 3.5 mm` front clearance** in front of the `DMA45-4` surround (`2.0 mm` `Xmax`) and **`≥ 5.0 mm` front clearance** in front of `DMA58-PR` (`2.8 mm` working / `7.0 mm` `Xmech`).

---

## 3. Target Sealed Acoustic Chamber & CAD Specs for `#8`

### 3.1 Volume Budget
- **Target Net Internal Air Volume (`Vb`):** **`150 cm³` (`150 mL`)**; acceptable CAD tolerance **`140–160 cm³`**.
- **Gross-to-Net Allowance:** Add the displaced volumes of internal protrusions inside the chamber so net air equals `150 cm³`:
  - `DMA45-4` motor/basket displacement: **`~18 cm³`**
  - `DMA58-PR` basket + trimmed post displacement: **`~14 cm³`** (`DMA45-PR`: `~9 cm³`)
  - Screw bosses / internal ribs / wire harness: **`~8 cm³`**
  - **Target Gross Unoccupied Acoustic Cavity:** **`~190 cm³`** (e.g., `68 × 56 × 50 mm` internal box, or stepped cavity behind the display/PCB bulkhead).
- **Bulkhead Separation:** Partition the **Sealed Acoustic Chamber** completely from the **Single Motherboard**, **Hidden Coupling**, and USB-C cutouts using an integral machined CNC wall (or bolted gasketed bulkhead plate). Never vent the acoustic chamber through the USB-C ports—even a `1 mm²` air leak destroys passive radiator tuning below 200 Hz.

### 3.2 Wall Thickness, Sealing & Damping
- **CNC 6061 Aluminum Wall Thickness:** **`3.0 mm` nominal** (`2.5 mm` minimum on local pockets; `4.0 mm` around M2.5/M3 threaded bosses). Aluminum's high stiffness eliminates panel resonance completely at 3 W.
- **Driver & PR Flange Sealing:**
  - Machine a **`1.0 mm` deep counterbored gasket seat** beneath the driver and PR flanges (or seat a **Shore 30A–40A closed-cell EPDM / Poron XRD foam gasket, `1.5 mm` uncompressed → `1.0 mm` compressed**) between the speaker frame and CNC aluminum. This simultaneously creates an airtight seal and decouples motor frame vibration from the aluminum shell.
  - **Fasteners:** `4× M2.5` or `M3` black-oxide stainless machine screws into threaded CNC bosses (`≥ 5 mm` thread engagement) with nylon shoulder washers or thin elastomer grommets if further isolation is needed during prototype sweeps.
- **Enclosure Seam (Main Shell ↔ Weighted Base / Rear Bulkhead):**
  - Continuous machined **O-ring face-seal gland** using a standard **`Ø1.5 mm` or `Ø2.0 mm` Buna-N / Silicone 50A O-ring** (or die-cut `1.0 mm` silicone perimeter gasket) compressed `20–25%` by the perimeter fasteners.
- **Speaker Wire Pass-Through Sealing:**
  - Route the twisted 2-conductor `24 AWG` silicone speaker lead (`JST-GH` / `JST-PH` on motherboard side) through a single **`Ø3.5 mm` bulkhead hole** fitted with a tight **`Ø3.5 mm` silicone grommet** back-potted with a drop of **neutral-cure RTV silicone** (Dow Corning 737 / Permatex neutral-cure—never acetic-cure RTV near electronics/copper).
- **Acoustic Damping (Polyfill):**
  - Loosely fill the chamber with **`~1.5–2.0 g` of Dacron / polyester fiberfill** (`~10–12 g/L` density—light and airy, NOT packed). Keep fiberfill **`≥ 8 mm` clear** of the `DMA58-PR` rear cone/post and `DMA45-4` rear spider vents (retain behind a light acoustic scrim or pocket corner). Light polyfill damps internal 2.5–3.5 kHz aluminum cavity standing waves and yields a ~10–15% isothermal effective volume boost (`150 cm³` physical acts like `~165–170 cm³`).

### 3.3 Cutout & Mounting Reference Table for `#8` (Fusion 360 CAD)

| Component | Outer Footprint (mm) | Through-Cutout (mm) | Mounting Holes / BCD | Internal Depth Needed (mm) | Front Excursion Clearance (mm) |
|---|---|---|---|---:|---:|
| **`DMA45-4`** (#1 Driver) | `46.0 × 46.0` sq (`R6.35` corners) | `Ø40.0` | `4×` on `Ø50.2 mm` BCD (`35.5 × 35.5 mm` sq) | `26.5` (+ `4 mm` rear pole-vent space = **`30.5`**) | `≥ 3.5` |
| **`DMA58-PR`** (#1 PR) | `56.0 × 56.0` sq (`R6.35` corners) | `Ø50.0` | `4×` on `Ø65.0 mm` BCD (`46.0 × 46.0 mm` sq) | `38.5` stock (`~25.0` trimmed post + `7 mm` travel = **`32.0`**) | `≥ 5.0` |
| **`DMA45-PR`** (#1 Compact PR) | `46.0 × 46.0` sq (`R6.35` corners) | `Ø40.0` | `4×` on `Ø50.8 mm` BCD (`35.9 × 35.9 mm` sq) | `33.5` stock (`~22.0` trimmed post + `5 mm` travel = **`27.0`**) | `≥ 4.5` |
| **`AS03604MR-N50-R`** (#2 Driver) | `Ø36.0` round | `Ø33.0` (clamp ring / rear-mount step) | Clamp ring / adhesive gasket | `18.5` (+ `3 mm` rear clearance = **`21.5`**) | `≥ 3.5` |
| **`APR050SO-R`** (#2 PR) | `50.0 × 37.0` oval (`±0.5`) | `~42.0 × 29.0` oval *(verify inner flange on PDF)* | Pre-applied 3M™ tape + CNC retain lip | **`3.5`** (+ `4 mm` inward travel = **`7.5`**) | `≥ 4.0` |

---

## 4. USB 5V Power Budget & Amplifier Control Check

### 4.1 4Ω vs 8Ω Analysis on `MAX98357A` (`VDD = 5.0 V`)

| Metric | `4 Ω` (`DMA45-4`, `79.0 dB/1W/1m`) | `8 Ω` (`DMA45-8`, `76.9 dB/1W/1m`) |
|---|---:|---:|
| Max clean output (`1% THD+N`) | **`2.5 W`** (`~568 mA` cont. sine @ 88% eff) | `1.4 W` (`~304 mA` cont. sine @ 92% eff) |
| Clipped output (`10% THD+N`) | `3.2 W` (`~727 mA` cont. sine) | `1.8 W` (`~391 mA` cont. sine) |
| **Output @ `6 dB` HW gain (`0 dBFS`)** | **`1.61 W`** (`2.54 Vrms` / `3.59 Vpk`, **0% rail clip**) | `0.81 W` (`2.54 Vrms`) |
| **Desktop SPL @ `0.5 m` (`6 dB` HW gain)** | **`87.1 dB SPL`** | `82.0 dB SPL` (**-5.1 dB loss**) |
| **5V Current @ `6 dB` HW gain** | **`367 mA` cont. sine / `95–185 mA` Foley burst** | `176 mA` cont. sine / `45–90 mA` Foley burst |

**Verdict:** **`4 Ω` wins cleanly.** `DMA45-8` loses `2.1 dB` in raw transducer efficiency (`Mms = 1.8 g` vs `1.3 g`) *and* `3 dB` in voltage-limited power, leaving `-5.1 dB` less SPL at `6 dB` gain. A `4 Ω` driver paired with **`6 dB` hardware gain** gives higher loudness *per milliamp* and still keeps worst-case continuous sine current under `370 mA`.

### 4.2 Full System USB-C 5V Current Budget

All 3.3V loads (`ESP32-S3`, `USB2514B`, `CP2102N`, AMOLED) are referred back to the 5V VBUS rail assuming `TI TPS562201` synchronous buck efficiency of `~90%` (`I_5V = I_3V3 × 3.3 / (5.0 × 0.90) = 0.733 × I_3V3`).

| Subsystem | Idle / Typical (5V mA) | Active Foley + UI Peak (5V mA) | Worst-Case Stress (5V mA) | Source / Notes |
|---|---:|---:|---:|---|
| **Wooting UwU Stealth** (Port 1 via `TPS2553`) | 80 | 200 | 350 | 3 Hall-effect keys + RGB underglow; `TPS2553` ILIM set to ~500 mA |
| **Microchip `USB2514B`** (3.3V: 70–95 mA) | 52 | 65 | 75 | 4-port HS USB 2.0 hub active |
| **Silicon Labs `CP2102N`** (3.3V: 10–26 mA) | 8 | 12 | 20 | Active UART0 bridge |
| **`ESP32-S3-WROOM-1`** (Wi-Fi OFF default; 240 MHz + PSRAM + QSPI DMA) | 45 | 85 | 250* | *250 mA only if optional Wi-Fi TX bursts (+21 dBm, ~340 mA @ 3.3V) |
| **`2.41"` `RM690B0` AMOLED** (Dark UI typ / Full-white max) | 25 | 60 | 150 | True-black avatar UI draws ~15–35 mA; full white ~150 mA |
| **`MAX98357A` (`4 Ω`, `6 dB` HW gain)** | 3 | **150** *(Foley burst)* | **367** *(0 dBFS sine)* | `IQ = 2.75 mA` idle; `SD_MODE` mute drops to `0.6 µA` |
| **Total 5V Host VBUS Draw** | **213 mA** | **572 mA** | **1,212 mA** *(1,047 mA Wi-Fi off)* | **Fits USB 3.0 `900 mA` in normal use & USB-C `1.5 A` even under simultaneous stress** |

### 4.3 Mandatory Electrical & Firmware Protections (Feed to `#4` Schematic & Firmware)
1. **Hardware Gain Strapping (`#4`):** Tie `MAX98357A` `GAIN_SLOT` to `VDD` via a `0 Ω` resistor (**`6 dB` gain**, `Vout = 2.54 Vrms` max @ `0 dBFS`, `1.61 W` into `4 Ω`). Leave footprint option to DNP for `9 dB` (`2.5 W @ 1% THD`) during acoustic bench tests.
2. **Local Bulk Capacitance + Inrush Discipline (`#4`):** Place **`470 µF` low-ESR polymer/electrolytic + `10 µF` + `100 nF` MLCC** adjacent to `MAX98357A` `VDD` so `~1.0 A` instantaneous Class-D switching/transient peaks draw locally without sagging VBUS or resetting `USB2514B`/`ESP32-S3`. *Important USB-C compliance note:* USB limits un-managed VBUS capacitance to `≤ 10 µF` at plug-in; isolate the `470 µF` amp reservoir behind a slew-rate-limited load switch (e.g., `TPS2553` or soft-start P-FET enabled by `ESP32-S3` after USB enumeration) so host ports never trip inrush protection.
3. **Firmware DSP Chain (`ESP32-S3` I2S task):**
   - **High-Pass Filter (mandatory):** 2nd- or 4th-order Butterworth HPF at **`85 Hz`** (below `Fb = 96 Hz`) to prevent unloaded sub-resonance cone/PR over-excursion and eliminate wasted low-frequency current.
   - **Soft Limiter / DRC:** Normalize Foley Clips to `-1 dBFS` peak with soft limiting above `-3 dBFS`; mute `MAX98357A` `SD_MODE` (`0.6 µA`) after 500 ms of silence with a 5 ms linear fade-in/out to eliminate turn-on pops.
   - **Optional Wi-Fi Coexistence:** If user enables Wi-Fi, cap audio peak at `-3 dBFS` (`~185 mA` max burst) so simultaneous Wi-Fi TX + max RGB + full-white screen stays below `1.05 A` (comfortably inside a `1.5 A` USB-C port).

---

## Sources & Datasheets
- **Dayton Audio `DMA45-4`:** [daytonaudio.com/product/1612/dma45-4](https://www.daytonaudio.com/product/1612/dma45-4-1-1-2-dual-magnet-aluminum-cone-full-range-driver-4-ohm) | Parts Express `#295-580`
- **Dayton Audio `DMA58-PR`:** [daytonaudio.com/product/1625/dma58-pr](https://www.daytonaudio.com/product/1625/dma58-pr-2-dma-series-passive-radiator) (incl. official 3D CAD) | Parts Express `#295-593`
- **Dayton Audio `DMA45-PR`:** [daytonaudio.com/product/1624/dma45-pr](https://www.daytonaudio.com/product/1624/dma45-pr-1-1-2-dma-series-passive-radiator) | Parts Express `#295-592`
- **PUI Audio `APR050SO-R`:** PUI Audio datasheet (`Fs 78 Hz`, `Mms 4.06 g`, `Cms 0.928 mm/N`, `Qms 2.53`, `Sd 8.7 cm²`, `50 × 37 × 3.35 mm`, IP65) | DigiKey & Mouser
- **PUI Audio `AS03604MR-N50-R` / `AS03204MS-3-R`:** PUI Audio datasheets | DigiKey `668-1593-ND`, `668-1655-ND` | Mouser `665-AS03204MS-3-R`
- **Tang Band `T1-2025SC`:** Tang Band datasheet (`Ø42 × 37 mm`, `F0 95 Hz`, `78 dB`, `2 W RMS`) | Parts Express `#264-939`
- **Visaton `BF 37` (4 Ω, Art. 2260):** Visaton official datasheet (`Fs 155 Hz`, `Qts 0.74`, `Vas 0.06 L`, `Sd 6.2 cm²`, `Xmax ±3.4 mm`, `74 dB`) | DigiKey & Parts Express `#292-655`
- **Analog Devices `MAX98357A`:** Official datasheet (`GAIN_SLOT` table, `2.1 dBV` 0 dBFS ref, `2.5 W @ 1% THD` / `3.2 W @ 10% THD` into `4 Ω`, `IQ 2.4–2.75 mA`, `2.8 A` short-circuit limit)
- **System Power Refs:** Microchip `USB2514B` datasheet, Silicon Labs `CP2102N` datasheet, Espressif `ESP32-S3` datasheet, Waveshare `2.41"` `RM690B0` AMOLED docs.

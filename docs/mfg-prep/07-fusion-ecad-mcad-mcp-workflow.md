# 07 — Fusion Electronics (EAGLE) + Fusion 360 MCP Toolchain & ECAD↔MCAD Workflow

**Document Scope:** Step-by-step execution blueprint for **Issue `#6` (Fusion 360 + Fusion Electronics MCP Toolchain Setup)**, the **closed-loop ECAD↔MCAD workflow** locking **`OwO Terminal S1`** (`78.0 × 58.0 × 47.0 mm`, `70.0 × 48.0 mm` PCB) and **`OwO Pad`** (`78.0 × 40.0 × 20.0 mm`, `72.0 × 34.5 mm` PCB) per [`ADR-0010`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md) and [`ADR-0005`](../adr/0005-fusion360-pcbway-and-open-licensing.md), native file archiving into Git, **PCBWay** export validation, and the **ME-friend collaborative review workflow**.

> **Status:** Blueprint only (pre-installation). No packages, add-ins, or Fusion files have been modified on this host yet.

---

## 0. Verified Local Mac mini Baseline

Confirmed on this host before starting Issue `#6`:

| Prerequisite | Verified Local State | Notes |
|---|---|---|
| **Autodesk Fusion** | `2705.1.11` at `~/Applications/Autodesk Fusion.app` | Unified Fusion Desktop (MCAD + Fusion Electronics / EAGLE) |
| **Fusion Add-Ins Dir (Primary)** | `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns` | Empty, ready; standard API Add-Ins path scanned by Fusion on macOS |
| **Fusion Add-Ins Dir (Alt)** | `~/Library/Application Support/Autodesk/FusionAddins` | Empty, ready; verify after install which path Fusion `2705.1.11` scans |
| **Python / `uv`** | `python3 3.14.7`, `uv 0.13.7` | Exceeds Python `≥3.12` requirement for `fusion-electronics-mcp` |
| **Node.js / `npx`** | `node v24.19.0`, `npx 11.17.0` | Ready for `npx mcp-remote` bridge if needed for stdio MCP clients |
| **External Tools Staging Dir** | `/Volumes/Tabletop/.tmp/fusion-mcp-stage/` *(temp)* or `~/tools/fusion-mcp/` *(persistent)* | Keep cloned third-party MCP repos **outside** `uwu-terminal` Git tree (pin only `.dru`, `.cam`, and `.flbr` assets inside `hardware/ecad/`) |

---

## 1. Issue `#6` Exact Setup Plan — Agent-Staged vs. Human-Clicked in Fusion GUI

Because Autodesk Fusion is a macOS desktop GUI application requiring signed-in Autodesk Identity and explicit Add-In activation, Issue `#6` splits cleanly into **Phase A (Agent CLI Staging)**, **Phase B (Human Fusion GUI Clicks — ~3 minutes)**, and **Phase C (Automated Smoke Tests)**.

### 1.1 Responsibility Split Matrix

| Step | Action | Owner |
|---|---|---|
| **A1** | Install `groundplane-studio/fusion-electronics-mcp[render]` in an isolated `uv` tool/venv | **Agent (CLI)** |
| **A2** | Run `fusion-electronics-mcp install-addin` & verify landed macOS `AddIns` path | **Agent (CLI)** |
| **A3** | Clone `groundplane-studio/fusion-libraries` (`.flbr`) to local staging dir | **Agent (CLI)** |
| **A4** | Clone `AutodeskFusion360/FusionMCPSample` & copy `Fusion MCP Addin/` into `API/AddIns/` | **Agent (CLI)** |
| **A5** | Clone `pcbway/PCBWay-Design-Rules` & copy verified 4-layer `.dru` into `hardware/ecad/rules/` | **Agent (CLI)** |
| **A6** | Register both MCP servers (`fusion-electronics` + `fusion-mcad`) in MCP client configs | **Agent (CLI)** |
| **B1** | Launch Autodesk Fusion, sign in, create `OwO-Terminal-v1` Fusion Team project | **Human (Fusion GUI)** |
| **B2** | Enable & start BOTH add-ins in `Utilities → Add-Ins` (`Shift+S`) + check **Run on Startup** | **Human (Fusion GUI)** |
| **B3** | Upload `groundplane-studio/fusion-libraries` `.flbr` files into Fusion Data Panel & enable in Library Manager | **Human (Fusion GUI)** |
| **B4** | Verify PCBWay 4-layer `.dru` loads cleanly in a test 2D PCB (`Rules DRC/ERC → DRC → Load...`) | **Human (Fusion GUI)** |
| **C1** | Run `fusion-electronics-mcp doctor`, `localhost:9100` probe, and minimal MCP round-trip smoke tests | **Agent (CLI / MCP)** |

---

### 1.2 Phase A — Agent-Stageable CLI Commands

> Keep third-party MCP clones in a persistent local directory outside this repo (e.g., `~/tools/fusion-mcp/`). Never commit upstream MCP server source code into `uwu-terminal`.

#### A1 & A2. Install `groundplane-studio/fusion-electronics-mcp` + Companion Add-In (ECAD)

Install via `uv tool` (cleanly isolated from system Python `3.14`, automatically exposing the `fusion-electronics-mcp` binary on PATH; fallback to a dedicated `.venv` if Python `3.14` wheel builds fail on `matplotlib`, pinning `--python 3.12`):

```bash
mkdir -p ~/tools/fusion-mcp
uv tool install --python 3.12 "fusion-electronics-mcp[render] @ git+https://github.com/groundplane-studio/fusion-electronics-mcp.git"
```

Deploy the bundled Fusion companion add-in (required for saving `.flbr` libraries, triggering **Push to 3D PCB**, and avoiding Fusion's built-in MCP dialog cancellation bugs):

```bash
fusion-electronics-mcp install-addin
ls -la ~/Library/Application\ Support/Autodesk/Autodesk\ Fusion\ 360/API/AddIns/
ls -la ~/Library/Application\ Support/Autodesk/Autodesk\ Fusion/API/AddIns/ 2>/dev/null || true
```

> **macOS Path Guardrail (`Fusion 2705.1.11`):** Newer Fusion installers sometimes create `Autodesk Fusion/API/AddIns/` while existing Mac mini installs scan `Autodesk Fusion 360/API/AddIns/`. Confirm which folder `install-addin` wrote to; if it wrote to `Autodesk Fusion/API/AddIns/` and Fusion does not list it in `Shift+S`, copy or symlink the add-in folder into `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/`.

#### A3. Stage `groundplane-studio/fusion-libraries` (Footprint & Symbol Base Libraries)

```bash
git clone https://github.com/groundplane-studio/fusion-libraries.git ~/tools/fusion-mcp/fusion-libraries
ls -la ~/tools/fusion-mcp/fusion-libraries/
```

**OwO Tier-1 Footprint / Symbol Mapping Policy:**
- **Reuse from `groundplane-studio/fusion-libraries`:** Standard `0603` R/C passives, power symbols (`+5V`, `+3V3`, `+3V6_ELVDD`, `-3V6_ELVSS`, `GND`), schematic title frames, and common SOT-23/QFN footprints. **Important:** `fusion-libraries` defaults passive variants to JLCPCB/LCSC part numbers—for **PCBWay turnkey PCBA** (`hardware/BOM.md`), populate the `MANUFACTURER`, `MPN`, `SUPPLIER`, and `SUPPLIER_PN` attributes on every schematic symbol (Yageo/Murata `0603` + DigiKey/Mouser/LCSC SKUs) so BOM exports pass `validate_pcbway_package.py` cleanly.
- **Project-Dedicated Custom Library (`hardware/ecad/libraries/owo-v1-components.flbr`):** Keep all mission-critical Tier-1 silicon and mechanical-datum connectors in one version-controlled Fusion library with **verified manufacturer 3D STEP models attached** so `Push to 3D PCB` gives millimeter-accurate interference checks:
  - **Terminal `S1`:** `ESP32-S3-WROOM-1-N16R8` (w/ antenna keepout), `USB2514B-AEZC` (QFN-36), `CP2102N-A02-GQFN28` (QFN-28), `TPS562201DDCR` (SOT-23-6), `TPS2553DBVR` (SOT-23-6), `USBLC6-2SC6` (SOT-23-6), `LM27762DSSR` (12-WSON `3×2 mm`, window-pane thermal paste), `TPS7A2033PDBVR` (SOT-23-5), `SN74LV1T34DBVR` (SOT-23-5), `DRV5032` (SOT-23-3), `SK6812MINI-E` (reverse-mount w/ `46 Milling` cutout), `Hirose FH35C-45S-0.3SHW(50)` (0.3 mm staggered 45-pin ZIF w/ Hirose recommended paste aperture), `GCT USB4105-GF-A` (16-pin USB-C w/ `46 Milling` TH shield slots), `Mill-Max 829-22-004-20-001101` (front 4-pin R/A spring pogo).
  - **OwO Pad `2×1`:** `RP2040` (QFN-56), `GD25Q16ETIGR` (SOP-8), `TPS2116DRLR` (SOT-583), `TS3USB221ARSER` (UQFN-10), `Kailh CPG151101S11` (5-pin MX hot-swap socket w/ MX center/stabilizer drill holes), `Mill-Max 399-10-104-10-008000` (rear 4-pin flush target strip), plus shared `GCT USB4105-GF-A`, `TPS7A2033PDBVR`, `USBLC6-2SC6`, `SN74LV1T34DBVR`, `SK6812MINI-E`.
  - *(Note: `fusion-electronics-mcp` includes EasyEDA/LCSC conversion helpers to bootstrap footprints quickly, but every fine-pitch / mechanical footprint — especially `FH35C-45S`, `LM27762DSSR`, `USB4105-GF-A`, `Kailh CPG151101S11`, and `Mill-Max 829/399` — **MUST** be verified pin-for-pin and datum-for-datum against official manufacturer datasheets + official vendor `.step` models before layout!)*

#### A4. Stage `AutodeskFusion360/FusionMCPSample` (MCAD Parametric & Inspection MCP)

```bash
git clone https://github.com/AutodeskFusion360/FusionMCPSample.git ~/tools/fusion-mcp/FusionMCPSample
ls -la ~/tools/fusion-mcp/FusionMCPSample/
```

Copy the add-in directory (containing `Fusion MCP Addin.py`, `Fusion MCP Addin.manifest`, `mcp_server.py`, and `task_manager.py`) into the active Mac mini Fusion `AddIns` folder:

```bash
cp -R ~/tools/fusion-mcp/FusionMCPSample/"Fusion MCP Addin" \
  ~/Library/Application\ Support/Autodesk/Autodesk\ Fusion\ 360/API/AddIns/
```

*(Verify the exact folder name inside the cloned repo before copying; Fusion requires the `.manifest` basename to match the folder and `.py` entrypoint name.)*

#### A5. Stage `pcbway/PCBWay-Design-Rules` (4-Layer `.dru`)

```bash
git clone https://github.com/pcbway/PCBWay-Design-Rules.git ~/tools/fusion-mcp/PCBWay-Design-Rules
find ~/tools/fusion-mcp/PCBWay-Design-Rules -maxdepth 3 -iname "*.dru"
```

Copy the official Eagle 4-layer `.dru` file into the repo (when Issue `#6` executes) at:
`hardware/ecad/rules/pcbway-4layer-1.6mm-enig.dru`

*(See **Section 1.5** below for exact 4-layer stackup string, minimum clearance/drill values, and fine-pitch `FH35C` adjustments to verify inside that `.dru` before routing.)*

#### A6. Register Both MCP Servers in Client Configs

Both add-ins run cleanly side-by-side inside a single Autodesk Fusion session without port conflicts:
- **`fusion-electronics-mcp`** runs as a **stdio MCP server** talking to its companion Fusion add-in over `127.0.0.1` with a per-session token (leave Fusion's built-in experimental *Preferences → General → API → Fusion MCP Server* **OFF** so it does not compete with the companion add-ins).
- **`FusionMCPSample`** exposes an **HTTP MCP endpoint** on **`http://localhost:9100/`** (tools: `execute_api_script`, `get_api_documentation`, `get_screenshot`, prompt helpers).

**Claude Code CLI registration:**

```bash
# 1. ECAD (Fusion Electronics — stdio)
claude mcp add fusion-electronics -- $(which fusion-electronics-mcp)

# 2. MCAD (Autodesk FusionMCPSample — HTTP or stdio via mcp-remote)
claude mcp add --transport http fusion-mcad http://localhost:9100/
```

**Generic `mcpServers` JSON (Claude Desktop / Antigravity / Cursor):**

```json
{
  "mcpServers": {
    "fusion-electronics": {
      "command": "/Users/constdecimalserrno/.local/bin/fusion-electronics-mcp"
    },
    "fusion-mcad": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://localhost:9100/"]
    }
  }
}
```
*(Or `"url": "http://localhost:9100/"` directly in clients with native Streamable HTTP/SSE MCP support; confirm the exact resolved binary path via `which fusion-electronics-mcp` after `uv tool install`.)*

---

### 1.3 Phase B — Human-Clicked Steps in Autodesk Fusion GUI (~3 Minutes)

1. **Launch & Sign In:** Open `~/Applications/Autodesk Fusion.app` (`2705.1.11`) and confirm Autodesk license/Hub sign-in.
2. **Create Cloud Project Structure:** In the **Data Panel** (top-left grid icon), create one dedicated Fusion Team project **`OwO-Terminal-v1`** with folders:
   - `00-Master-Skeleton`
   - `01-ECAD-Terminal`
   - `02-ECAD-Pad`
   - `03-MCAD-Terminal`
   - `04-MCAD-Pad`
   - `05-System-Assembly`
   - `06-Libraries`
   - `07-Drawings`
3. **Start Both Add-Ins (`Utilities → Add-Ins`, shortcut `Shift + S`):**
   - Switch to the **Add-Ins** tab.
   - Select the **`fusion-electronics-mcp`** companion add-in → check **Run on Startup** → click **Run**.
   - Select **`Fusion MCP Addin`** (`FusionMCPSample`) → check **Run on Startup** → click **Run**.
   - Confirm no Python traceback pops up in Fusion's Text Commands pane (`View → Show Text Commands`, `Option + Cmd + C`).
4. **Upload Base Libraries:**
   - Open `06-Libraries` in the Data Panel → click **Upload** → select the `.flbr` files from `~/tools/fusion-mcp/fusion-libraries/`.
   - Open **Library → Open Library Manager** → **In Use** tab → enable the uploaded `.flbr` libraries (and later `owo-v1-components.flbr`).
5. **Confirm Native MCP Toggle Is Off:** Go to **Preferences → General → API** and confirm Autodesk's experimental built-in MCP toggle is **unchecked** (preventing conflicts with `FusionMCPSample` and `fusion-electronics-mcp`).

---

### 1.4 Phase C — Verification & Smoke-Test Commands

With Autodesk Fusion open and both add-ins running:

```bash
# 1. Verify Fusion Electronics MCP server + companion add-in bridge
fusion-electronics-mcp doctor

# 2. Verify FusionMCPSample HTTP server is listening on localhost:9100
lsof -nP -iTCP:9100 -sTCP:LISTEN
curl -i -s --max-time 3 http://localhost:9100/ | head -n 20

# 3. Verify Claude Code sees both MCP servers connected
claude mcp list
```

**Functional End-to-End Smoke Tests (via agent MCP tool calls):**
1. **MCAD Smoke Test (`fusion-mcad`):** Call `get_screenshot` on the active empty Fusion design and execute a read-only `execute_api_script` returning `app.version` (`2705.1.11`) and active document name.
2. **ECAD Smoke Test (`fusion-electronics`):** Open a throwaway Electronics Design in a scratch project, verify the MCP can read layers/DRC status, then close without saving.

---

### 1.5 Loading PCBWay 4-Layer `.dru` into Fusion Electronics (Before Routing a Single Trace!)

Never route a single trace on default EAGLE/Fusion rules (`6 mil` loose 2-layer defaults will either trigger PCBWay EQs or fail to route the `0.3 mm` pitch `FH35C-45S` FPC and `12-WSON` `LM27762DSSR`).

**Exact Load Sequence (per board: `owo-terminal-mobo.fbrd` and `owo-pad-pcb.fbrd`):**
1. Open the 2D PCB (`.fbrd`) after deriving its board profile from `master-skeleton.f3d` (Section 2).
2. In the top toolbar, go to **`RULES DRC/ERC` → `DRC`**.
3. Open the **`File`** tab → click **`Load...`** → select **`hardware/ecad/rules/pcbway-4layer-1.6mm-enig.dru`**.
4. **Verify & Lock Every Critical Tab Before Clicking `Apply`:**

| DRC Tab | Required OwO v1 Setting (PCBWay 4-Layer FR-4 `1.6 mm`, ENIG) | Rationale / PCBWay Capability Check |
|---|---|---|
| **Layers** | Setup string **`(1*2+15*16)`**; Copper `1 oz` (`0.035 mm`) L1/L4, `0.5 oz` (`0.0175 mm`) L2/L3; Dielectric total `1.6 mm` (`~0.20 mm` L1–L2 / L3–L4 prepreg, `~1.065 mm` core) | Standard PCBWay 4-layer stackup; L2 = Solid GND reference for L1 `90 Ω` USB 2.0 diff pairs |
| **Clearance** | Global Wire/Pad/Via **`≥0.127 mm` (`5 mil`)** *(PCBWay 4L capability floor is `4 mil / 0.10 mm` with zero upcharge; use `5 mil` globally and allow `4 mil` only for `FH35C` / `LM27762` fanout)* | Zero manufacturing upcharge & high PCBA yield |
| **Distance** | Copper-to-Dimension **`≥0.30 mm`** (`0.25 mm` PCBWay min); Copper-to-Hole **`≥0.30 mm`** | Prevents edge copper burrs and NPTH short EQs |
| **Sizes** | Min Width **`0.127 mm` (`5 mil`)** (`0.10 mm` local min); Min Drill **`0.30 mm`** (`0.20 mm` PCBWay floor; `0.30 mm` drill / `0.60 mm` pad standard signal via) | Zero microvia upcharge; robust 4-layer plating |
| **Annular Ring** | Min **`0.15 mm` (`6 mil`)** on outer & inner via/pad rings | Meets PCBWay Class 2 breakout spec |
| **Masks** | Solder mask expansion **`0.05 mm` (`2 mil`)**; verify `≥0.08 mm` matte-black solder mask dam *(or gang-open mask on `0.3 mm` pitch `FH35C-45S` per Hirose datasheet)* | Matte-black mask needs `≥0.08–0.10 mm` slivers to avoid peeling EQs |
| **Net Classes** *(Design Rules → Net Classes)* | - **`USB_DIFF_90`**: Width `~0.20–0.22 mm`, Diff Gap `~0.10–0.15 mm` *(re-verify exact values in PCBWay Impedance Calculator for chosen `1.6 mm` 4L stackup!)*, Clearance `0.25 mm`<br>- **`PWR_5V` / `PWR_3V3`**: Width `≥0.50 mm` (or copper pour)<br>- **`QSPI_DISP`**: `50 Ω` single-ended (`33 Ω` series damping, length-matched `±2 mm`) | Guarantees `90 Ω ±10%` USB 2.0 signal integrity from Host USB-C → `USB2514B` → Port 1 / ESP32 / CP2102N / Port 4 Pogo |

5. Click **`Apply`** (saves `.dru` parameters directly into the `.fbrd` file) and run **`Check`** immediately on the blank derived outline to confirm `0` errors before placing parts.

---

## 2. Closed-Loop ECAD ↔ MCAD Sync Workflow (Zero Connector Misalignment!)

### 2.1 Avoiding Fusion's #1 Trap: Circular Reference Deadlock

If you model the enclosure inside `shell.f3d`, run **Derive PCB** directly from a sketch inside `shell.f3d`, and then try to **Insert** the 3D PCB back into `shell.f3d`, **Fusion rejects it with a circular dependency error**.

To get **100% associative zero-misalignment ECAD↔MCAD sync** with **zero circular references**, enforce this **3-Tier Top-Down Master Skeleton Architecture**:

```mermaid
flowchart TD
    SKEL["00-Master-Skeleton<br/>owo-s1-master-skeleton.f3d<br/>(Parameters + World Origin X=0, Y=0, Z=0<br/>+ Locked PCB Outlines + Connector & Hole Datums)"]

    subgraph ECAD["Branch A: ECAD (Fusion Electronics)"]
        T_3D["owo-terminal-mobo-3d.f3d<br/>(Derived 3D PCB: 70.0 × 48.0 mm)"]
        T_2D["owo-terminal-mobo.fbrd / .fsch<br/>(2D Layout + Schematic + PCBWay .dru)"]
        P_3D["owo-pad-pcb-3d.f3d<br/>(Derived 3D PCB: 72.0 × 34.5 mm)"]
        P_2D["owo-pad-pcb.fbrd / .fsch<br/>(2D Layout + Schematic + PCBWay .dru)"]
    end

    subgraph MCAD["Branch B: MCAD Parts (Derived from Skeleton)"]
        T_MCAD["Terminal Parts (.f3d)<br/>Shell · Brass Base · Diffuser Rim · Silicone Foot"]
        P_MCAD["Pad Parts (.f3d)<br/>Shell · Brass Base · Diffuser Rim · FR-4 Plate · Foot"]
    end

    ASSY["05-System-Assembly<br/>owo-system-assembly.f3d<br/>(Inserts Branch A + Branch B + AMOLED + Switches + Magnets)"]
    CHK["Inspect → Interference & Section Analysis<br/>(Must = 0 Collisions Across All Datums)"]
    REL["PCBWay Export Pipeline<br/>Gerbers/BOM/CPL + Single-Body STEP + 2D PDFs"]

    SKEL -->|"Create → Derive PCB<br/>(Board Profile + Holes + Keepouts)"| T_3D
    SKEL -->|"Create → Derive PCB<br/>(Board Profile + Holes + Keepouts)"| P_3D
    T_3D <-->|"Link to 2D PCB ↔ Push to 3D PCB"| T_2D
    P_3D <-->|"Link to 2D PCB ↔ Push to 3D PCB"| P_2D

    SKEL -->|"Insert Derive<br/>(Outer Envelope + Cutouts + Bosses)"| T_MCAD
    SKEL -->|"Insert Derive<br/>(Outer Envelope + Cutouts + Bosses)"| P_MCAD

    T_3D --> ASSY
    P_3D --> ASSY
    T_MCAD --> ASSY
    P_MCAD --> ASSY

    ASSY --> CHK
    CHK -->|"Clash Found? Update Skeleton<br/>or Reposition Non-Datum Parts"| SKEL
    CHK -->|"0 Interferences + 0 DRC Errors"| REL
```

---

### 2.2 Exact Locked Master Datum Table (`owo-s1-master-skeleton.f3d`)

Every sketch in `owo-s1-master-skeleton.f3d` uses one unified global coordinate system matching [`docs/adr/0010-speakerless-s1-pure-02-slim-wedge.md`](../adr/0010-speakerless-s1-pure-02-slim-wedge.md) and [`docs/blowout/s01-final/ASSEMBLY.md`](../blowout/s01-final/ASSEMBLY.md):
- **`X = 0.00 mm`:** Centerline symmetry plane of both Terminal and Pad (`+X` right, `-X` left when facing the screen).
- **`Y = 0.00 mm`:** Flush magnetic dock seam (`+Y` into OwO Terminal `[0.0, +58.0]`; `-Y` into OwO Pad `[0.0, -40.0]`).
- **`Z = 0.00 mm`:** Desk surface (bottom of recessed silicone foot pads).

#### Table A — Global Coplanar Plinth Stack (Shared by BOTH Units)

| Plinth Datum | Locked Z-Band | Dimensions | Associative Rule |
|---|---|---|---|
| Silicone Foot Desk Gap | `Z = 0.00 → 1.00 mm` | Term `70×50`, Pad `70×32` (`1.45 mm` thick in `0.45 mm` recess) | Conceals bottom Torx CSK fasteners |
| Satin-Brass `C36000` Exterior Skirt | `Z = 1.00 → 4.50 mm` | `3.50 mm` visible skirt on BOTH halves | Extra Terminal brass ballast (`→ Z = 6.20 mm`) sits strictly inside interior cavity |
| **Coplanar Smoky PC Diffuser Rim** | **`Z = 4.50 → 6.70 mm`** | `2.20 mm` tall, `0.60 mm` inset (`76.8×56.8` / `76.8×38.8 mm`) | **`0.00 mm` vertical step across `Y = 0` dock seam** |
| CNC 6061-T6 Matte-Black Upper Shell | `Z = 6.70 → 47.00 mm` (Term) / `20.00 mm` (Pad) | `2.50 mm` nominal side walls; `0.50 mm` exterior chamfers | `6×` Terminal flank ribs (`Z = 13.5–38.8 mm`, `1.15 × 1.65 mm`) |

#### Table B — `OwO Terminal S1` Locked PCB & Connector Datums (`70.0 × 48.0 × 1.6 mm`)

| Feature / Component | World Coordinate (`X, Y, Z` mm) | PCB-Local Datum (Origin = Bottom-Left `(-35.0, +5.0)`) | ECAD↔MCAD Lock Rule |
|---|---|---|---|
| **Board Outline (`20 Dimension`)** | `X ∈ [-35.0, +35.0]`, `Y ∈ [+5.0, +53.0]`, `Z = [7.30, 8.90]` | `70.00 × 48.00 mm`, origin `(0, 0)` at `(-35.0, +5.0)` | Derived directly from `SKETCH_TERM_PCB_OUTLINE`; `+1.5 mm` X / `+2.5 mm` Y clearance inside `73.0 × 53.0 mm` CNC cavity |
| **Rear Host USB-C (`J1`, `GCT USB4105-GF-A`)** | `X = -14.00`, `Y_wall = +58.00`, `Z_center = 10.50` | `X_pcb = 21.00`, rear edge overhang/recess matched to `+58.0` wall | **LOCKED** in `.fbrd`! PCB top `8.90 + 1.60` receptacle centerline = `10.50 mm` exact |
| **Rear Port 1 USB-C (`J2`, `GCT USB4105-GF-A`)** | `X = +14.00`, `Y_wall = +58.00`, `Z_center = 10.50` | `X_pcb = 49.00`, mirrored to `J1` | **LOCKED** in `.fbrd`! (`+2.0 mm` solid alu below cutout above `Z = 6.7` Diffuser Rim) |
| **Front 4-Pin Pogo (`J3`, `Mill-Max 829-22-004`)** | `X = 0.00`, `Y_face = 0.00`, `Z_center = 14.80` | `X_pcb = 35.00`, front edge | **LOCKED** in `.fbrd`! **⚠️ Verify Z-offset (`14.80 − 8.90 = 5.90 mm`)** in skeleton step: confirm `Mill-Max 829` right-angle pin height vs. vertical carrier/sub-board before deriving! |
| **Keyed N52 Magnets (`2× Ø6×3 mm`) + `DRV5032`** | `X = ±16.50`, `Y = 0.00`, `Z = 14.80` (`N`-L / `S`-R) | `DRV5032` Hall IC directly behind `X = -16.50` (`X_pcb = 18.50`) | Keep magnetic shield/inductors `≥8 mm` away from `DRV5032`; front magnet pockets live in CNC shell (`Y = 0`) |
| **Display ZIF (`J4`, `Hirose FH35C-45S-0.3SHW(50)`)** | Centered under `35.0°` ramp pocket (`Y_glass = [3.42, 35.14]`) | Aligned straight beneath CNC FPC pass-through slot (`<20 mm` static drop) | **LOCKED** in `.fbrd`! Confirm `Z_max_SMT ≤ 11.50 mm` vs. `Z_pocket_min = 20.56 mm` (**`≥+9.06 mm` headroom**) |
| **`ESP32-S3-WROOM-1-N16R8` RF Antenna** | Facing **`-X` Diffuser Rim** (`X ≈ -35.0`) | `≥15 mm` copper/ground-plane keepout under PCB meander antenna | Must face smoky PC Diffuser Rim — never shielded behind solid aluminum |
| **`6× SK6812MINI-E` Underglow LEDs** | Perimeter aligned to `Z = 4.50–6.70 mm` Diffuser Rim | Reverse-mount bottom-emitting cutouts on `46 Milling` | Keep `≥1.5 mm` from board edge & mounting screw heads |
| **4× PCB Mounting Holes (`M2.5`)** | `X = ±30.50`, `Y = 10.00` (front) & `Y = 48.50–50.00` (rear) | `4× Ø2.70 mm` NPTH + `Ø5.50 mm` courtyard | **⚠️ Pre-Derive Check:** At `Y_pcb ∈ [+5.0, +53.0]`, `Y = 50.0` sits `3.0 mm` from rear edge (`0.5 mm` past `Ø5.0` pan-head edge). Lock rear PCB standoff at **`Y = 48.50 mm`** (or decouple from `Y = 50.0` shell-base screw) in `master-skeleton.f3d` before deriving! |

#### Table C — `OwO Pad 2×1` Locked PCB & Connector Datums (`72.0 × 34.5 × 1.6 mm`)

| Feature / Component | World Coordinate (`X, Y, Z` mm) | PCB-Local Datum (Origin = Bottom-Left `(-36.0, -37.25)`) | ECAD↔MCAD Lock Rule |
|---|---|---|---|
| **Board Outline (`20 Dimension`)** | `X ∈ [-36.0, +36.0]`, `Y ∈ [-37.25, -2.75]`, `Z = [6.80, 8.40]` | `72.00 × 34.50 mm`, origin `(0, 0)` at `(-36.0, -37.25)` | Derived directly from `SKETCH_PAD_PCB_OUTLINE` |
| **3× MX Switches (`Kailh CPG151101S11`)** | `X = -19.05, 0.00, +19.05`, `Y_keys = -22.50` | `X_pcb = 16.95, 36.00, 55.05`, `Y_pcb = 14.75` | **LOCKED** in `.fbrd`! Drives both PCB footprints AND `1.5 mm` FR-4 switch plate (`14.0 × 14.0 mm` cutouts, `Z = 11.90–13.40 mm`, rear-cleared at `Y = -11.0 mm`) |
| **Standalone Rear USB-C (`J1`, `GCT USB4105-GF-A`)** | `X = -26.00`, `Y_wall = 0.00`, `Z_center = 10.00` | `X_pcb = 10.00`, rear edge (`+6.53 mm` clear of left inner wall) | **LOCKED** in `.fbrd`! PCB top `8.40 + 1.60` receptacle centerline = `10.00 mm` exact |
| **Rear 4-Pin Target (`J2`, `Mill-Max 399-10-104`)** | `X = 0.00`, `Y_face = 0.00`, `Z_center = 14.80` | `X_pcb = 36.00`, rear edge | **LOCKED** in `.fbrd`! Must mate coaxially with Terminal `Mill-Max 829` (`Z = 14.80 mm`; confirm `6.40 mm` riser/carrier height above `Z = 8.40 mm` PCB top in skeleton!) |
| **Keyed N52 Magnets (`2× Ø6×3 mm`)** | `X = ±16.50`, `Y = 0.00`, `Z = 14.80` (`S`-L / `N`-R) | Keepout zone on rear bay beneath magnets | Opposite polarity to Terminal (`S`-L / `N`-R) |
| **6× `SK6812MINI-E` LEDs** | 3× south-facing per-key (`Y < -22.50`) + 3× perimeter underglow | Reverse-mount `46 Milling` cutouts | Aligned to switch LED slots & coplanar `Z = 4.50–6.70 mm` Diffuser Rim |
| **4× Base/PCB Fastener Clearance (`M2.0`)** | `X = ±33.00`, `Y = -33.20` & `Y = -13.00` | `4× Ø2.20 mm` NPTH or corner relief notches | Verify `M2.0` screw bosses clear `J1` USB-C (`X = -26.0`) and `Kailh` switch sockets (`X = ±19.05, Y = -22.5`) |

---

### 2.3 Exact Step-by-Step Execution Order (Strict Lock Sequence)

Follow these 7 steps strictly in order — **never invert Steps 1 and 2**:

1. **Step 1 — Author `owo-s1-master-skeleton.f3d` (`00-Master-Skeleton/`):**
   - Define every dimension in **Modify → Change Parameters** (`term_w=78`, `term_d=58`, `term_h=47`, `ramp_deg=35`, `plinth_foot=1.0`, `plinth_brass=3.5`, `plinth_rgb=2.2`, `term_pcb_w=70`, `term_pcb_d=48`, `pad_pcb_w=72`, `pad_pcb_d=34.5`, `usbc_x=14`, `pad_usbc_x=-26`, `dock_z=14.8`, `mag_x=16.5`, `key_pitch=19.05`, `key_y=-22.5`, etc.).
   - Create named datum sketches:
     - `SKETCH_MASTER_PROFILE_YZ` (side cross-section of Terminal `35.0°` ramp + AMOLED pocket + coplanar `Z = 4.5–6.7 mm` plinth + `OwO Pad` `20.0 mm` profile).
     - `SKETCH_TERM_PCB_OUTLINE` (`70.0 × 48.0 mm` closed profile on `Z = 7.30 mm` offset construction plane, including `4×` mounting holes, `2×` rear USB-C centerline points, `Mill-Max 829` point, `FH35C` slot projection, and `ESP32` antenna keepout).
     - `SKETCH_PAD_PCB_OUTLINE` (`72.0 × 34.5 mm` closed profile on `Z = 6.80 mm` offset construction plane, including `3×` switch centers, `GCT USB4105` centerline at `X = -26.0`, `Mill-Max 399` center, and `4×` `M2.0` boss holes).
   - Save a named milestone version **`v1-skeleton-locked`**.

2. **Step 2 — Derive Both 3D PCBs Directly from Master Skeleton (`Branch A`):**
   - From `owo-s1-master-skeleton.f3d`, run **`Create → Derive`** (selecting ONLY `SKETCH_TERM_PCB_OUTLINE` + parameters) into a new document `01-ECAD-Terminal/owo-terminal-mobo-3d.f3d`, then invoke **`Create → Create PCB → Derive PCB`** selecting the closed `70.0 × 48.0 mm` profile, mounting holes, and board thickness `1.60 mm`, placing the **X-origin / Y-origin explicitly at the bottom-left corner** (`(-35.0, +5.0)` in world coords → `(0.0, 0.0)` in ECAD coords).
   - Repeat for `02-ECAD-Pad/owo-pad-pcb-3d.f3d` (`72.0 × 34.5 × 1.60 mm`, origin at `(-36.0, -37.25)` → `(0.0, 0.0)`).
   - Link each 3D PCB to its Electronics Design + 2D PCB (`.fbrd`) + Schematic (`.fsch`) via **`Link to 2D PCB`**.

3. **Step 3 — Load PCBWay `.dru` & Lock Mechanical Components in 2D PCB (`.fbrd`):**
   - Load `hardware/ecad/rules/pcbway-4layer-1.6mm-enig.dru` (Section 1.5) and verify `0` DRC errors.
   - Place every mechanically constrained part (`J1`/`J2` USB-C, `Mill-Max 829`/`399`, `FH35C-45S`, `DRV5032`, `3× Kailh CPG151101S11`, `6× SK6812MINI-E`, mounting holes) at the exact coordinates from Tables B & C.
   - Immediately run Fusion Electronics **`LOCK`** on every mechanical-datum component so auto-placement or routing nudges can never drift a port by `0.1 mm`.
   - Complete schematic capture, component placement, `90 Ω` USB diff-pair routing, L2 solid GND pour, via stitching, and **DRC (`0` errors, `0` unrouted airwires)**.

4. **Step 4 — `Push to 3D PCB` (ECAD → MCAD):**
   - Click **`Push to 3D PCB`** in Fusion Electronics (or trigger via `fusion-electronics-mcp`).
   - Visually inspect that **every IC, connector, crystal, inductor, switch socket, and pogo header renders its real 3D STEP body** (zero missing grey placeholder blocks on tall components like `ESP32-S3-WROOM-1`, `GCT USB4105`, `Mill-Max 829/399`, `4×4 mm` buck inductor, `FH35C`, `Kailh` sockets).
   - Save milestone **`v1-pcba-routed`**.

5. **Step 5 — Model Enclosure Parts Derived from Master Skeleton (`Branch B`):**
   - Create separate single-part `.f3d` documents (one manufacturable body per file, matching PCBWay's single-body STEP rule!) via **`Insert → Derive`** from `owo-s1-master-skeleton.f3d`:
     - Terminal: `owo-term-shell.f3d` (`6061-T6`), `owo-term-base.f3d` (`C36000` brass), `owo-term-diffuser.f3d` (`PC`), `owo-term-foot.f3d` (silicone).
     - Pad: `owo-pad-shell.f3d` (`6061-T6`), `owo-pad-base.f3d` (`C36000` brass), `owo-pad-diffuser.f3d` (`PC`), `owo-pad-plate.f3d` (`1.5 mm` FR-4), `owo-pad-foot.f3d` (silicone).
   - Model **tap-drill minor diameters** for internal threads (`M2.5 → Ø2.05 mm`, `M2.0 → Ø1.60 mm`) in solid bodies and reserve thread specifications for the 2D PDF drawings (Section 3.3).

6. **Step 6 — Assemble & Run Interference + Section Analysis (`05-System-Assembly/`):**
   - Create `owo-system-assembly.f3d` and **Insert into Current Design** all Branch A 3D PCBs + all Branch B enclosure parts + vendor STEP models for the `2.41"` AMOLED glass/FPC, `3× TTC` switches, `3× XDA` keycaps, `4× N52` magnets, and Torx fasteners (all grounded/jointed to the shared global origin).
   - Run **`Inspect → Interference`**:
     - Select **All Components**; check **Include Coincident Faces** (inspect intentional mates like brass-to-diffuser separately from illegal overlaps).
     - **Gate:** **`0` unintentional body interferences** (`>0.00 mm³`) between any PCB component and any CNC wall, boss, AMOLED backing wall, FR-4 switch plate, or Diffuser Rim.
   - Run **`Inspect → Section Analysis`** across 5 mandatory cut planes:
     1. **`Y = 0.00 mm` Dock Seam:** Verify `0.00 mm` step across `Z = 1.0–4.5` brass & `Z = 4.5–6.7` Diffuser Rim + coaxial `Mill-Max 829 ↔ 399` plunger compression (`~0.5–1.0 mm` nominal stroke) + `X = ±16.5 mm` N52 magnet flushness.
     2. **`X = ±14.00 mm` Terminal Rear USB-C:** Verify `GCT USB4105` tongue recess depth, shell bezel clearance (`+0.20–0.30 mm` around plug overmold), and `+2.0 mm` solid aluminum lip above Diffuser Rim.
     3. **`X = 0.00 mm` Centerline Sagittal Cut:** Verify `≥+9.0 mm` vertical clearance from PCB top (`Z ≤ 11.5 mm`) to lowest AMOLED backing wall (`Z = 20.56 mm`) and smooth `<20 mm` static `FH35C` FPC curve.
     4. **`X = -26.00 mm` Pad Standalone USB-C:** Verify `+6.53 mm` left-wall clearance and zero clash with `M2.0` corner boss or FR-4 switch plate (`Y = -11.0 mm` rear relief).
     5. **`Y = -22.50 mm` Pad Switch Axis:** Verify `Kailh` bottom socket clearance over brass base pocket (`Z = 3.7 mm`), `3.5 mm` Poron foam, `1.5 mm` FR-4 plate, and `TTC` switch snap depth.

7. **Step 7 — Closed-Loop ECO Rule (Handling Any Change Later):**
   - **Rule:** Never break associativity by moving a locked connector in `.fbrd` without updating `owo-s1-master-skeleton.f3d` first.
   - **Change flow:** Edit parameter/sketch in `owo-s1-master-skeleton.f3d` → Save → **Get Latest** in both Branch A (`Push/Pull 2D↔3D PCB`) and Branch B (enclosure parts) → **Get Latest** in `owo-system-assembly.f3d` → Re-run **DRC** (`0` errors) + **Inspect → Interference** (`0` clashes).

---

## 3. Native File Archiving & PCBWay Export Pipeline

### 3.1 Exact Repository Folder Structure (`hardware/`)

Because Autodesk Fusion is cloud-first, every PR that modifies CAD or ECAD **MUST export native Fusion files locally** and commit them alongside open interchange formats per [`ADR-0005`](../adr/0005-fusion360-pcbway-and-open-licensing.md). Keep raw native sources in `hardware/ecad/` & `hardware/mcad/`, and keep immutable turnkey submission bundles in `hardware/releases/<rev>/`:

```text
hardware/
├── BOM.md                                       # Locked v1 Tier-1 BOM (source of truth for MPNs & pricing)
├── ecad/                                        # Native Fusion Electronics sources + pinned rules/CAM
│   ├── rules/
│   │   └── pcbway-4layer-1.6mm-enig.dru         # Pinned PCBWay 4-layer DRC ruleset
│   ├── cam/
│   │   └── pcbway-4layer-rs274x.cam             # Pinned Fusion CAM job (RS-274X, positive mask, GL2/GL3, GKO=20+46)
│   ├── libraries/
│   │   └── owo-v1-components.flbr               # Versioned Tier-1 footprints + verified 3D STEP packages
│   ├── terminal/                                # OwO Terminal S1 Single Motherboard (70.0 × 48.0 mm)
│   │   ├── owo-terminal-mobo.fsch               # Native schematic
│   │   ├── owo-terminal-mobo.fbrd               # Native 4-layer PCB layout
│   │   ├── owo-terminal-mobo-3d.f3z             # Archived 3D PCB + linked design snapshot
│   │   └── owo-terminal-mobo-schematic.pdf      # Vector schematic PDF for GitHub PR & ME/EE review
│   └── pad/                                     # OwO Pad 2×1 Hot-Swap PCB (72.0 × 34.5 mm)
│       ├── owo-pad-pcb.fsch                     # Native schematic
│       ├── owo-pad-pcb.fbrd                     # Native 4-layer PCB layout
│       ├── owo-pad-pcb-3d.f3z                   # Archived 3D PCB + linked design snapshot
│       └── owo-pad-pcb-schematic.pdf            # Vector schematic PDF
├── mcad/                                        # Native Fusion 360 sources + open STEP & 2D drawings
│   ├── skeleton/
│   │   └── owo-s1-master-skeleton.f3d           # Single source of truth for all ECAD↔MCAD datums
│   ├── terminal/
│   │   ├── owo-term-shell.f3d                   # 6061-T6 S1 shell (78×58×47 mm, 35.0° ramp, 6× flank ribs)
│   │   ├── owo-term-shell.step                  # AP214/AP242 single solid body
│   │   ├── owo-term-shell-drawing.pdf           # 2D CNC drawing (ISO 2768-m, tolerances, threads, rack/mask)
│   │   ├── owo-term-base.f3d                    # C36000 brass base (3.5 mm skirt + internal ballast)
│   │   ├── owo-term-base.step
│   │   ├── owo-term-base-drawing.pdf
│   │   ├── owo-term-diffuser.f3d                # Smoky PC Diffuser Rim (Z = 4.5–6.7 mm, 76.8×56.8 mm)
│   │   ├── owo-term-diffuser.step
│   │   ├── owo-term-diffuser-drawing.pdf
│   │   └── owo-term-foot.f3d                    # Recessed 70×50 mm silicone desk foot (+ .step/.dxf)
│   ├── pad/
│   │   ├── owo-pad-shell.f3d                    # 6061-T6 2×1 smooth-top shell (78×40×20 mm)
│   │   ├── owo-pad-shell.step
│   │   ├── owo-pad-shell-drawing.pdf
│   │   ├── owo-pad-base.f3d                     # C36000 brass base (3.5 mm skirt, Z = 3.7 mm pocket)
│   │   ├── owo-pad-base.step
│   │   ├── owo-pad-base-drawing.pdf
│   │   ├── owo-pad-diffuser.f3d                 # Smoky PC Diffuser Rim (Z = 4.5–6.7 mm, 76.8×38.8 mm)
│   │   ├── owo-pad-diffuser.step
│   │   ├── owo-pad-diffuser-drawing.pdf
│   │   ├── owo-pad-plate.f3d                    # 1.5 mm matte-black FR-4 switch plate (71.6×24.4 mm)
│   │   └── owo-pad-plate.step                   # (+ Gerber/DXF for PCBWay FR-4 routing)
│   └── assembly/
│       ├── owo-system-assembly.f3z              # Full linked Fusion archive (Terminal + Pad + 3D PCBs)
│       └── owo-system-assembly.step             # Tool-independent AP242 assembly for ME review & Blender Phase C
└── releases/
    └── v1.0-revA/
        ├── pcbway/                              # OwO Terminal S1 Turnkey Release (feeds validate_pcbway_package.py directly!)
        │   ├── 01-pcb-pcba/
        │   │   ├── owo-term-mobo-v1.0-revA-gerbers.zip        # Flat ZIP: .GTL .GL2 .GL3 .GBL .GTS .GBS .GTO .GBO .GTP .GKO + PTH/NPTH .DRL + FAB-NOTES.txt
        │   │   ├── owo-term-mobo-v1.0-revA-BOM.xlsx           # Normalized Tier-1 turnkey BOM (with DNP on Recovery Pads)
        │   │   ├── owo-term-mobo-v1.0-revA-CPL.csv            # mm, bottom-left (0,0), Top/Bottom, SMT/Hybrid only
        │   │   ├── owo-term-mobo-v1.0-revA-Assembly-Top.pdf   # Pin-1 markers, FH35C Pin 1/45, reverse-mount LEDs, DNP
        │   │   ├── owo-term-mobo-v1.0-revA-Assembly-Bottom.pdf
        │   │   └── FAB-NOTES.txt                              # Identical copy to one inside Gerber ZIP
        │   ├── 02-cnc-aluminum-shell/
        │   │   ├── owo-term-shell-v1.0-revA.step              # Single solid body AP214/AP242
        │   │   └── owo-term-shell-v1.0-revA-drawing.pdf       # 6061-T6, #120–#150 bead blast + Type II matte-black anodize
        │   ├── 03-cnc-weighted-base/
        │   │   ├── owo-term-base-v1.0-revA.step
        │   │   └── owo-term-base-v1.0-revA-drawing.pdf        # C36000 satin brass + matte clear lacquer / PVD, foot recess
        │   ├── 04-diffuser-rim/
        │   │   ├── owo-term-diffuser-v1.0-revA.step
        │   │   └── owo-term-diffuser-v1.0-revA-drawing.pdf    # As-machined frosted PC + smoky tint, Z=4.5–6.7 datum
        │   └── 05-mjf-prototype/                              # Early fit/dock prototype spin (HP PA12 dyed black, +0.15–0.20 mm clearance)
        │       ├── owo-term-shell-mjf-v1.0-revA.3mf
        │       └── owo-term-shell-mjf-v1.0-revA.stl
        └── pcbway-pad/                          # OwO Pad 2×1 Turnkey Release (exact same schema → passes validate_pcbway_package.py!)
            ├── 01-pcb-pcba/                     # owo-pad-v1.0-revA-gerbers.zip, BOM.xlsx, CPL.csv, Assembly PDFs, FAB-NOTES.txt
            ├── 02-cnc-aluminum-shell/           # owo-pad-shell-v1.0-revA.step + -drawing.pdf
            ├── 03-cnc-weighted-base/            # owo-pad-base-v1.0-revA.step + -drawing.pdf
            ├── 04-diffuser-rim/                 # owo-pad-diffuser-v1.0-revA.step + -drawing.pdf
            └── 05-mjf-prototype/                # owo-pad-shell-mjf-v1.0-revA.3mf + .stl (optional)
```

*(Note on `OwO Pad` `1.5 mm` FR-4 Switch Plate: fabricate as a 0-copper matte-black FR-4 PCB outline via PCBWay PCB quote using a sibling `01b-fr4-switch-plate/` Gerber ZIP or standard CNC/laser cut from `owo-pad-plate.step`.)*

---

### 3.2 Export-to-Validator Pipeline (Zero-EQ PCBWay Gate)

1. **Export ECAD (`01-pcb-pcba/`):**
   - Run Fusion Electronics **`MANUFACTURING → CAM Processor`** with pinned `hardware/ecad/cam/pcbway-4layer-rs274x.cam`:
     - **RS-274X** (not Gerber X2), **Positive polarity** on all layers ("Negative image" **unchecked**), origin **`(0,0)` at bottom-left**.
     - Verify `.GTL`, `.GL2`, `.GL3`, `.GBL`, `.GTS`, `.GBS`, `.GTO`, `.GBO`, `.GTP` (+ `.GBP` only if bottom SMT — e.g. `OwO Pad` bottom `Kailh` sockets & LEDs!), `.GKO` combining **`20 Dimension` + `46 Milling`** (USB-C shield slots + `SK6812MINI-E` cutouts), and separate Excellon **PTH** (`44 Drills`) & **NPTH** (`45 Holes`) `.DRL` files.
   - Zip Gerber/drill files + `FAB-NOTES.txt` **flat** (zero nested subdirectories) into `*-gerbers.zip`.
   - Export Pick-and-Place CSV (`MANUFACTURING → CAM Processor → Assembly → Pick and Place`, `Output Type = CSV`, `Include Headers`, mm units, merge Top/Bottom if double-sided, remove THT-only and `DNP` rows).
   - Export BOM CSV from schematic, normalize to the 8 required columns (`Line #`, `Designator`, `Qty`, `Manufacturer`, `MPN`, `Description`, `Package`, `Type`) + `Supplier`, `Supplier PN`, `Remarks`, and save as `.xlsx`.
   - Export vector `Assembly-Top.pdf` / `Assembly-Bottom.pdf` with Pin-1 dots, `FH35C` Pin 1 vs Pin 45, reverse-mount `SK6812MINI-E` orientation, and `DNP` shading on `GND`/`EN`/`GPIO0` Recovery Pads.
   - **Pre-Flight Gerber Viewer Check:** Upload `*-gerbers.zip` to PCBWay's Online Gerber Viewer to visually verify outline, USB-C slots, LED cutouts, and drills.

2. **Export MCAD (`02`–`05`):**
   - From each single-part `.f3d`, export **one solid body per `.step`** (`AP214` or `AP242`) + paired **2D Engineering Drawing `.pdf`** from Fusion's Drawing workspace (ISO `2768-m` metals / `2768-c` PC, boxed critical tolerances, tapped thread callouts + mask/chase note, `#120–#150` bead-blast + Type II matte-black anodize with **internal racking points**, and bare/masked faces).
   - For early fit checks (`05-mjf-prototype/`), export `.3mf` (chord deviation `≤0.01 mm`) + binary `.stl` fallback using MJF-offset variant (`+0.15–0.20 mm` clearances, brass heat-set insert bosses).

3. **⚠️ `ADR-0010` Cleanup Note for `FAB-NOTES.txt` & 2D Drawings:**
   - The existing `.claude/skills/pcbway-package/references/` templates pre-date `ADR-0010` and still mention legacy acoustic items (`MAX98357A`, `470 µF` bulk cap, `150 cm³` sealed chamber O-ring/gaskets, `DMA45-4`/`DMA58-PR`). When generating `v1.0-revA` `FAB-NOTES.txt` and CNC 2D PDFs, **omit all audio/O-ring callouts** and **include** `Mill-Max 829`/`399`, `TI DRV5032`, keyed `Ø6×3 mm` N52 magnet pockets, `6×` CNC flank ribs, and the mandatory coplanar **`Z = 4.50–6.70 mm` Diffuser Rim** datum. *(Track updating the skill reference files as a small follow-up ticket.)*

4. **Run the Deterministic Validation Gate (Must Exit `0` / `GREEN`):**

```bash
# Full OwO Terminal S1 release validation (PCB/PCBA + 3 CNC parts + optional MJF)
python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py hardware/releases/v1.0-revA/pcbway

# Full OwO Pad 2×1 release validation (uses identical schema!)
python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py hardware/releases/v1.0-revA/pcbway-pad

# Partial prototype spins (before CNC drawings or before PCB layout are ready)
python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py --pcb-only hardware/releases/v1.0-revA/pcbway
python3 .claude/skills/pcbway-package/scripts/validate_pcbway_package.py --mjf-only hardware/releases/v1.0-revA/pcbway
```

---

### 3.3 ME-Friend Collaborative Review Workflow

Designed so an external Mechanical Engineer can review, measure, section, and redline `OwO Terminal S1` and `OwO Pad` with **zero friction** whether or not they use Autodesk Fusion daily:

#### Tier 1 — Live Browser Review (Zero Install via Fusion Team Share Link)
1. In Fusion Data Panel, right-click **`05-System-Assembly/owo-system-assembly.f3d`** → **Share Public Link** (enable *View in browser*, *Section Analysis*, *Measure*, and *Download* if trusted; set password if private pre-launch).
2. ME friend inspects clearances, section cuts, and exploded stackups directly in any browser using Fusion Viewer's built-in **Measure** and **Section** tools and drops pinned comments directly on 3D geometry.
3. *(Optional Co-Editing)* If the ME friend wants to edit drafts/chamfers/DFM fillets directly in Fusion, invite their Autodesk ID to the **`OwO-Terminal-v1`** Fusion Team project as an **Editor** — enforcing the golden rule: **only edit via versioned milestones (`v1.0-me-dfm-pass`) and never decouple sketches from `owo-s1-master-skeleton.f3d`**.

#### Tier 2 — Tool-Independent Offline Review Bundle (Git PR Artifacts)
Every hardware review PR attaches / commits:
1. **`hardware/mcad/assembly/owo-system-assembly.step`** (opens cleanly in SolidWorks, NX, Creo, Onshape, FreeCAD, or Fusion) + **`owo-system-assembly.f3z`** (full native Fusion archive with parametric timeline).
2. **All 6 CNC 2D Engineering Drawings (`.pdf`)** (`term-shell`, `term-base`, `term-diffuser`, `pad-shell`, `pad-base`, `pad-diffuser`) so tolerances, threads, finishes, and masking can be redlined directly in Preview/Acrobat/GitHub.
3. **Interference Check & Section Cut Screenshots** (saved in PR description from Fusion `Inspect → Interference` = `0` clashes + the 5 Section Analysis planes from Section 2.3).

#### Tier 3 — GitHub PR ME Review Checklist (Copy into Hardware Review PRs)

```markdown
### ME / DFM Review Checklist (`OwO Terminal S1` + `OwO Pad 2×1` — `ADR-0010`)
- [ ] **Coplanar Plinth Datum (`Z = 0.0–6.7 mm`):** `1.0 mm` foot, `3.5 mm` exterior brass skirt, `2.2 mm` smoky PC Diffuser Rim (`0.60 mm` inset) align with `0.00 mm` step across `Y = 0` dock seam.
- [ ] **ECAD↔MCAD Zero Interference:** Fusion `Inspect → Interference` reports `0` clashes across `70×48 mm` Terminal PCBA, `72×34.5 mm` Pad PCBA, AMOLED stack, `1.5 mm` FR-4 plate, and CNC housings.
- [ ] **Connector & Dock Alignment:** Rear Terminal USB-C (`X = ±14.0, Z = 10.5`), Pad USB-C (`X = -26.0, Z = 10.0`), `Mill-Max 829 ↔ 399` (`X = 0, Z = 14.8`), and keyed `Ø6×3 mm` N52 magnets (`X = ±16.5, Z = 14.8`) have verified `+0.15–0.25 mm` plug/mating clearances and valid plunger stroke.
- [ ] **3-Axis CNC Manufacturability:** No impossible sharp internal vertical corners (all internal pocket fillets `≥R1.5–2.0 mm`); `6×` flank ribs (`1.15 × 1.65 mm`, `L/D < 1.2`) and `35.0°` sine-plate AMOLED pocket (`52.16 × 39.32 × 0.65 mm`, `±0.05 mm`) clean in 3-axis setups.
- [ ] **Threads, Finish & Masking on 2D PDFs:** Every `M2.5`/`M2.0` blind hole specifies tap-drill depth, thread depth, and anodize mask/chase callout; `#120–#150` bead-blast + Type II matte-black anodize designates **internal racking points**; brass base specifies matte clear lacquer or PVD.
- [ ] **Validator Green:** `validate_pcbway_package.py` exits `0` (`GREEN`) on both `hardware/releases/<rev>/pcbway/` and `hardware/releases/<rev>/pcbway-pad/`.
```

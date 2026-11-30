# Industrial Design & Photorealistic Rendering Pipeline Research (`OwO Terminal` / `OwO Pad`)

Evaluation of **Vizcom** (`vizcom.com` / `vizcom.ai`), **Autodesk Fusion 360 Native Rendering**, **KeyShot**, **Blender Cycles**, and **Gemini (`gemini-3-pro-image`)** for industrial design ideation, multi-view geometric consistency, and CAD-accurate product visualization.

---

## Executive Verdict

| Question | Verdict |
|---|---|
| **Official Vizcom MCP / REST API / CLI?** | **None.** Vizcom has no official MCP server, no public developer REST API, no SDK, and no CLI. Only one unofficial community MCP exists (`wilsonreal747/vizcom-mcp`), which relies on session/internal auth and is too fragile for production automation. |
| **Official Vizcom CAD Plugin?** | **Yes — Autodesk Fusion 360 only.** Official bidirectional add-in (`Utilities > Add-Ins > Vizcom` ↔ `Settings > Plugins`) pushes Fusion bodies into Vizcom as 3D layers and exports Vizcom Studio 3D layers back into Fusion as polygon meshes. No official LiveLink plugin for Blender or Rhino. |
| **Why do Gemini renders drift across views?** | Pure 2D image models synthesize pixels in latent space with no 3D B-rep or metric camera matrix, re-hallucinating chamfers, bezel ratios, parting lines, and dock clearances on every camera change. |
| **Recommended Pipeline** | **Phase A (Ideation):** Gemini for rapid 0→1 form divergence; optional Vizcom + Fusion plugin on rough CAD blockouts for CMF/silhouette refinement.<br>**Phase B (CAD & Multi-View Truth):** **Autodesk Fusion 360** `.f3d` + scripted **Local Render** (`RenderManager.rendering.startLocalRender` via `FusionMCPSample`) for zero-drift engineering views.<br>**Phase C (Hero / Gift-Grade Renders):** Export frozen `.step` to **Blender Cycles** (OpenCASCADE STEP Importer + scripted headless studio `.blend`) for $0, film-grade 4K stills and 360° turntables. Skip KeyShot (`$1,299/yr`) unless commercial ID volume justifies LiveLinking. |

---

## 1. Vizcom: MCP, API, Integrations, Formats & Pricing

### 1.1 MCP Server, Public API & CLI Status

| Surface | Status | Details & Caveats |
|---|---|---|
| **Official Vizcom MCP** | **None** | Vizcom does not publish an official MCP server on GitHub, npm, or PyPI. |
| **Public REST API / SDK / CLI** | **None** | Vizcom operates as a closed web/app workspace (`vizcom.com`). Even Enterprise seats focus on SSO, audit logs, security controls, and custom credit contracts rather than a self-serve public developer API. |
| **Community MCP (`wilsonreal747/vizcom-mcp`)** | **Unofficial / Experimental** | Indexed on Glama/MCP registries. Exposes tools including `vizcom_render_pipeline` (upload PNG + submit render, consuming account credits), `vizcom_get_result`, `vizcom_download_result`, `vizcom_edit_region` (masked local edits), and `vizcom_read_board`. **Risk:** Because Vizcom has no public developer API, unofficial wrappers depend on extracted web session cookies or undocumented internal endpoints—brittle against web updates and exposed to ToS/session-expiry breakage. Do not build core repo automation around it. |

### 1.2 Official CAD / DCC Plugins

| Tool | Official Vizcom Plugin? | Workflow Details |
|---|---|---|
| **Autodesk Fusion 360** | **Yes (Official, Bidirectional)** | Connect Autodesk account in Vizcom (`Settings > Plugins`) and install the Autodesk App Store add-in (`Utilities > Add-Ins > Vizcom`).<br>• **Fusion → Vizcom:** Select solid bodies in Fusion and push them into a Vizcom canvas as 3D layers to explore CMF, lighting, and form language anchored to exact blockout proportions.<br>• **Vizcom → Fusion:** Right-click a **Studio 3D layer** → `Export to Autodesk Fusion`. **Limitation:** Transfers polygon mesh geometry (not parametric sketch/feature history); useful as a visual sculpt/underlay reference, not direct CNC B-rep. |
| **Blender** | **No official LiveLink** | Manual mesh exchange via `FBX`, `GLB`, `OBJ`, or `STL`. Vizcom offers "Edit Ready" quad-topology mesh export presets suited for downstream Blender hard-surface cleanup. |
| **Rhino** | **No official LiveLink** | Manual `OBJ`/`FBX`/`GLB` round-tripping (or third-party bridge tools like VizMaker for Rhino). |

### 1.3 Import / Export Formats & Multi-View Features

- **Imports:**
  - **2D:** Sketch/reference images (`PNG`, `JPEG`).
  - **3D (up to 150 MB in Workbench & Studio):** `GLB`, `GLTF` (drop with `.bin` + textures), `FBX`, `OBJ`, `STL`, plus direct Autodesk Fusion bodies via plugin.
- **Exports (2D, Video & Archives):**
  - `PNG` (transparency supported), `JPEG`, `SVG` (vector linework), layered **`PSD`** (Studio layer-per-layer export), `MP4` (Original / 2K / 4K), `GIF`, and `.viz` project archives.
  - Resolution upscaling up to `2K`, `4K`, or `8K` (paid plans).
- **Exports (3D — Paid Plan Required):**
  - `GLB` (with textures), `FBX` (DCC/Blender), `OBJ` (Studio), `STL` (geometry-only 3D print), and `USDZ` (AR/XR).
  - **No parametric CAD export:** Vizcom **does not export `STEP`, `IGES`, or native `.f3d` solids**. Any Vizcom-generated 3D mesh must be reverse-engineered or remodeled parametrically in Fusion 360 before PCBWay CNC/MJF quoting.
- **Multi-View & Turnaround Capabilities:**
  - **"New View"** lets designers orbit an existing concept via named view-cube orientations or **Free View** camera controls (Pro & Enterprise support batch-generating up to **6 views** at once), plus 2D-to-3D mesh generation and `MP4`/`GIF` turntable exports.
  - Because multi-view generation is still AI-synthesized (unless anchored to an imported 3D mesh layer), small detail drift can still occur between views compared to true CAD raytracing—importing a Fusion 3D blockout fixes the macro proportions.

### 1.4 Pricing & Feature Gating

| Tier | Price | Monthly Credits | Key Capabilities & Gating |
|---|---|---|---|
| **Starter (Free)** | `$0` | `800 / mo` | Basic AI ideation tools, standard queue, unlimited viewers. **Gated out:** 3D mesh export, 4K/8K exports, batch 6-view Free View, Live Render, and private workspace guarantees. |
| **Professional (Pro)** | **`$49 / user / mo`**<br>(`$480 / user / yr` annual) | `20,000 / mo`<br>(+ rollover add-on packs) | Priority queue, **3D export (`GLB`/`FBX`/`OBJ`/`STL`/`USDZ`)**, **4K exports**, **Live Render**, multi-image & batch multi-view (up to 6 views), full design privacy. |
| **Education** | `$0` (verified students/educators) | `15,000 / mo` | Priority queue + add-on credit access. |
| **Enterprise** | Custom (Contact Sales) | Custom | Unlimited seats/teams, SSO, audit/access logs, advanced exports, custom privacy/security SLA. Still no public self-serve REST API. |

---

## 2. Autodesk Fusion 360 Native Rendering vs. KeyShot vs. Blender Cycles

### 2.1 Fusion 360 Built-In Render Workspace (Local + Cloud)

Because `OwO Terminal` / `OwO Pad` mechanical CAD lives in **Autodesk Fusion 360** (`.f3d`), the built-in **Render Workspace** renders directly from exact manufacturable B-rep solids—zero translation errors, exact `0.01 mm` chamfers, true USB-C/magnetic dock clearances, and instant updates whenever a dimension changes.

- **Local Rendering (In-Canvas & Local Render):**
  - Included on **all** Fusion plans (including **Fusion Personal / Free**), running on local CPU/GPU up to **`4,000 × 4,000 px`**.
  - Ideal for rapid, zero-cost engineering verification, exploded assembly checks, and consistent orthographic/isometric documentation plates.
- **Autodesk Cloud Rendering & 360° Turntables:**
  - Offloads heavy raytracing and 360° **Turntable** sequences to Autodesk servers, returning finished frames to the in-app Rendering Gallery.
  - **Licensing & Cost Catch:** **Cloud Rendering and Cloud Turntables are NOT included in Fusion Personal (Free).** Commercial/paid subscribers pay per job in **Autodesk Flex Tokens**, scaled by megapixels, quality preset (`Standard` vs. `Final`), and frame count (multi-frame 360° turntables burn tokens rapidly; exact cost displays in the Render dialog before submission).
- **Scene & Material Fidelity for `OwO Terminal` / `OwO Pad`:**
  - **Environment Lighting:** Supports built-in studio rigs plus **custom `.hdr` / `.exr` HDRI environments**, ground plane reflection/roughness, and calibrated focal length / depth-of-field cameras.
  - **Anodized 6061 Aluminum & Brushed Brass/Steel Weighted Base:** Built-in `Anodized Aluminum` and brushed metal libraries render clean, physically plausible specular roll-off, though surfaces look slightly "CAD-sterile" unless customized with subtle roughness/bump maps.
  - **Smoky Polycarbonate Diffuser Rim + Ambient RGB:** Tinted translucent polycarbonate paired with recessed internal emissive LED bodies accurately refracts and casts colored glow onto the desk surface when converged with full raytracing (In-Canvas Final / Local Render).
  - **Critical Gotcha — Emissive OLED Screen (`RM690B0` 600×450):** **Fusion Decals CANNOT emit light.** Placing an Avatar State PNG as a Decal produces a flat, dark, lifeless screen behind glass.
    - **Required Workaround:** Isolate the exact `2.41"` active display area via **Split Face** (or a `0.1 mm` recessed screen body behind a clear glass cover lens) → apply `Other > Emissive` appearance → open **Edit > Advanced** → load the `600×450` PNG as the emissive texture map → adjust **Texture Map Controls** and luminance (nits/lumens) so the OLED illuminates adjacent anodized bezel chamfers naturally.

### 2.2 Head-to-Head Comparison: Fusion Native vs. KeyShot vs. Blender Cycles

| Dimension | Fusion 360 Native Render | KeyShot Studio Pro | Blender Cycles |
|---|---|---|---|
| **Cost** | Included w/ Fusion (Local free; Cloud = Paid + Flex Tokens) | **`$1,299 / yr`** Pro (`$1,599 / yr` Business) | **`$0`** (Free & Open Source) |
| **CAD Geometry Sync** | **Native `.f3d`** (zero export) | **Official Fusion LiveLinking plugin** (push CAD updates preserving materials/cameras + `.bip` export) | Manual `.step` export via **OpenCASCADE STEP Importer** extension (or `.fbx`/`.obj`); re-import on major CAD changes |
| **Photorealism Ceiling** | **Good (Engineering / Clean Studio)** — accurate geometry & reflections, limited micro-imperfections/volumetrics | **Excellent (Commercial ID Gold Standard)** — effortless studio HDRIs, caustics, physical anodized/glass shaders | **Maximum (Film / Hero Marketing)** — full path tracing, Apple Silicon Metal / OptiX GPU, OIDN denoiser, true glass Fresnel, volumetric PC diffusion, subtle desk storytelling |
| **Smoky PC Diffuser + OLED Glow** | Good with emissive screen workaround; basic bloom/volumetrics | Excellent physical translucency & caustics out-of-the-box | Best-in-class Principled BSDF glass (`Transmission=1.0`, `12+` transmission bounces), volumetric scatter, and compositor subtle glare |
| **Setup & Learning Curve** | **Lowest** (already inside CAD) | **Low–Medium** (purpose-built for ID) | **Medium–Steep** initially, then **one-click repeatable** once a studio `.blend` template exists |
| **Automation / Headless Batching** | Fusion Python API (`startLocalRender`) + Fusion MCP | KeyShot Scripting (Python, paid tier) | **Best** — native headless CLI (`blender --background --python`) + Blender MCP servers |

*Blender CAD-import checklist (avoiding common mesh shading bugs):* export exact **`.step`** from Fusion (preserves mathematical curves & mm scale) → import via Blender's **STEP Importer** extension → verify scene units = `Millimeters` → recalculate normals (`Shift+N`) if flipped → apply **Shade Auto Smooth (`30°–40°`)** → bump Cycles **Max Bounces (Transmission / Glossy)** to `12+` for clean smoky polycarbonate & cover glass.

### 2.3 Fusion 360 & Blender API / MCP Hooks for Automated Multi-View Renders

- **Autodesk Fusion 360 Python API (`adsk.fusion`):**
  - Rendering is scripted via `design.renderManager` (workspace/scene state) and its child **`Rendering`** object (`render_manager.rendering`), NOT directly on `RenderManager`:
    ```python
    render_mgr = design.renderManager
    render_mgr.activateRenderWorkspace()
    rendering = render_mgr.rendering
    # Configure resolution/quality on `rendering`, then iterate saved cameras:
    future = rendering.startLocalRender("/path/to/view_front.png", camera)  # returns RenderFuture
    ```
  - Enables deterministic batch generation of matched multi-view suites (`front`, `rear`, `side`, `3/4 hero`, `docked`, `undocked`, `exploded`) straight from `.f3d` without Flex Token spend.
- **Autodesk Fusion MCP Servers:**
  - **Official (`AutodeskFusion360/FusionMCPSample`):** Exposes `get_screenshot` (view presets: `front`, `back`, `left`, `right`, `top`, `bottom`, isometric) for instant shaded CAD checks, plus **`execute_api_script`**, which can run the `renderManager.rendering.startLocalRender(...)` batch loop inside a live Fusion session.
  - **Community:** `frankhommers/autodesk-fusion-mcp` (`capture_viewport` with transparent backgrounds/anti-aliasing + `get_viewport`/`set_viewport` camera control) and `faust-machines/fusion360-mcp-server` (`render_view`).
- **Blender Headless CLI & MCP:**
  - **Headless CLI:** `blender --background studio_rig.blend --python render_suite.py -- --step revA.step --out renders/` renders GPU-accelerated (Metal/OptiX) Cycles 4K hero shots and 360° turntables unattended.
  - **MCP Ecosystem:** `ahujasid/mcp-for-blender` (live interactive Blender control) and `sandraschi/blender-mcp` (FastMCP headless automation) allow agent-driven camera, shader, and batch Cycles control.

---

## 3. Why Gemini Drifts Across Views & Recommended Pipeline

### 3.1 Why Pure Text/Image AI Models Cannot Hold Millimeter Multi-View Consistency

Models like **`gemini-3-pro-image`** operate in 2D image/latent space with **no persistent 3D B-rep solid, no parametric constraint solver, and no calibrated camera projection matrix**. Even when conditioned on reference shots and explicit dimensions (`75.00 × 56.60 × 20.00 mm` keypad envelope, `7.48 mm` USB-C bore centerline, `4:3` `2.41"` OLED):
- Every new camera angle re-samples edge chamfers, corner fillet radii, screen-to-bezel ratios, Weighted Base step heights, and dock seam gaps from learned visual priors (`±5–20%` geometric drift).
- Small mechanical features (recessed USB-C tongue clearance, magnetic dock parting line, passive radiator vent geometry, Diffuser Rim thickness) silently mutate between front, rear, and docked renders.

Each tool class solves a fundamentally different phase of industrial design:
1. **Gemini (`gemini-3-pro-image`)** — *0→1 Conceptual Divergence:* Instant, cheap exploration of silhouettes, vibes, screen UI concepts, and form metaphors. Zero CAD truth.
2. **Vizcom** — *1→2 Form & CMF Refinement (Sketch/Mesh-Anchored):* Anchors AI rendering to a real 2D sketch or imported Fusion 3D blockout mesh, cutting macro proportion drift while rapidly testing finishes, lighting, and silhouette tweaks. Still **mesh/pixel-level**, never manufacturable `.step` geometry.
3. **Fusion 360 Native Render & Blender Cycles** — *2→3 Engineering Truth & Hero Photorealism:* 100% mathematically locked to the exact PCBWay CNC/MJF `.f3d`/`.step` CAD assembly. Guaranteed zero geometric drift across every angle, docked/undocked state, exploded view, and 360° turntable.

### 3.2 Opinionated Recommended Pipeline for `OwO Terminal` + `OwO Pad`

```text
Phase A: Ideation (0→1)          Phase B: Exact CAD (1→2)             Phase C: Hero Renders (2→3)
┌─────────────────────────┐      ┌──────────────────────────────┐     ┌──────────────────────────────┐
│ Gemini (3-pro-image)    │      │ Autodesk Fusion 360 (.f3d)   │     │ Blender Cycles (Headless)    │
│ • Broad silhouettes     │ ───► │ • Exact PCB/USB/magnet CAD   │ ──► │ • Frozen .step import        │
│ • Avatar State UI ideas │      │ • Fusion Local Render API    │     │ • Studio .blend material rig │
│                         │      │   (via FusionMCPSample)      │     │ • 4K stills + 360° turntable │
│ Optional: Vizcom +      │ ◄──► │ • Zero-drift multi-view DFM  │     │ • $0 cost, 100% reproducible │
│ Fusion Plugin (blockout │      │   plates (emissive OLED fix) │     └──────────────────────────────┘
│ CMF/seam exploration)   │      └──────────────────────────────┘
└─────────────────────────┘
```

#### Phase A — Rapid Silhouette, Magnetic Dock & CMF Ideation
- **Use Gemini (`gemini-3-pro-image`)** for fast, parallel agent-driven divergence (exploring terminal silhouettes, docked `OwO Pad` ergonomics, and screen Avatar State graphics). Accept geometric variance here—never waste iterations trying to force CAD-exact turnarounds from a 2D generator.
- **Use Vizcom selectively (optional accelerator, not mandatory):** Once a candidate silhouette is blocked out as a rough 5-minute solid in Fusion 360, push the blockout via the **official Vizcom Autodesk Fusion plugin** (`Utilities > Add-Ins > Vizcom`) to test chamfer language, magnetic dock seam hiding, Diffuser Rim glow balance, and matte-black/brass CMF variations without building shaders yet. Start on Vizcom **Starter (Free)**; only pay for **Pro (`$49/mo`)** during an active 1–2 month ID sprint if you need 4K exports, batch 6-view Free View, or 3D mesh export. **Do not install unofficial Vizcom MCP wrappers.**

#### Phase B — Exact Manufacturable CAD & Zero-Drift Multi-View Reviews
- **Single Source of Truth:** Build all manufacturable enclosures, **Weighted Base**, **Diffuser Rim**, **Sealed Acoustic Chamber**, magnetic/USB-C **Hidden Coupling**, and **Single Motherboard** 3D PCB in **Autodesk Fusion 360** (`.f3d`).
- **Automated Multi-View Rendering:** Use **Fusion 360 Local Render** (`design.renderManager.rendering.startLocalRender`) scripted via `AutodeskFusion360/FusionMCPSample` (`execute_api_script`) against a locked set of named cameras (`hero_3q`, `front_ortho`, `rear_io`, `docked_side`, `undocked_coupling`, `exploded_bom`).
  - Always use the **Split Face + Emissive Appearance** texture workflow for the `RM690B0` AMOLED (never Decals).
  - Skip Autodesk Cloud Rendering Flex Tokens during iteration—local renders on Apple Silicon/desktop hardware are free and deterministic.

#### Phase C — Gift-Grade Photoreal Marketing & Launch Renders
- **Tool Choice:** **Blender Cycles** (`$0`) over KeyShot (`$1,299/yr`). For an open-source hardware project targeting Wooting-grade industrial presentation, KeyShot's annual license is hard to justify when Blender Cycles equals or exceeds its photorealism and can be committed to the repo as a reproducible script + `.blend` studio rig.
- **Workflow on Frozen Revisions (`revA`, `revB`, `v1.0`):**
  1. Export exact assembly **`.step`** from Fusion 360 (clean component hierarchy: `shell_6061`, `weighted_base_brass`, `diffuser_rim_pc`, `oled_emitter`, `oled_cover_glass`, `owo_pad_body`, `keycaps`).
  2. Import via Blender's **OpenCASCADE STEP Importer** into a reusable studio `.blend` template containing pre-tuned Cycles shaders (micro-beaded matte-black anodized 6061, anisotropic brushed brass, volumetric smoky PC + internal `SK6812` RGB emitters, emissive `600×450` OLED behind glossy Fresnel cover glass, matte desk surface).
  3. Run `blender --background studio.blend --python scripts/render_release.py` to output matched 4K hero shots (docked + undocked + dark-desk RGB glow + exploded view) and a smooth 360° MP4 turntable with zero geometric drift.
- **When to reconsider KeyShot:** Only if `OwO Terminal` scales into a commercial hardware line with a dedicated ID team updating Fusion geometry daily and needing real-time LiveLink hero renders faster than re-running a `.step` → Blender script.

---

## References (Primary Sources)

- Vizcom Pricing & Plans: `https://www.vizcom.com/pricing`
- Vizcom 3D Import/Export & Autodesk Fusion Plugin Docs: `https://www.vizcom.com` (`Settings > Plugins` / `Utilities > Add-Ins > Vizcom`)
- Unofficial Community Vizcom MCP (for reference / caveat): `wilsonreal747/vizcom-mcp` (Glama MCP Registry)
- Autodesk Fusion Render Workspace, Cloud Rendering & Flex Tokens: `https://help.autodesk.com` (Fusion Render Workspace / Personal Plan limits)
- Autodesk Fusion API (`adsk.fusion.RenderManager`, `Rendering.startLocalRender`, `RenderFuture`): `https://help.autodesk.com`
- Official Autodesk Fusion MCP Sample: `https://github.com/AutodeskFusion360/FusionMCPSample`
- Community Fusion MCPs: `https://github.com/frankhommers/autodesk-fusion-mcp`, `https://github.com/faust-machines/fusion360-mcp-server`
- KeyShot Pricing & Official Autodesk Fusion LiveLinking Plugin: `https://www.keyshot.com`
- Blender Cycles + STEP Importer + Headless Automation / MCP: `https://github.com/ahujasid/mcp-for-blender`, `https://github.com/sandraschi/blender-mcp`

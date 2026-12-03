---
status: accepted
---

# Fusion 360 + PCBWay Toolchain and Dual Open-Source Licensing

Mechanical and PCB design run in **Autodesk Fusion 360 + Fusion Electronics (EAGLE)** with MCP automation (`groundplane-studio/fusion-electronics-mcp` and `AutodeskFusion360/FusionMCPSample`), targeting **PCBWay** for turnkey PCBA, MJF PA12 prototypes, and final CNC bead-blasted matte-black anodized aluminum + CNC brass/stainless **Weighted Base**. Hardware is licensed under the full **CERN-OHL-P-2.0** licence (`LICENSE-HARDWARE`), software and firmware under **Apache-2.0** (`LICENSE`), and compiled OwO Pad QMK/Vial `.uf2` binaries carry a GPLv2 / `GPL-2.0-or-later` compliance & source-offer notice (`firmware/owo-pad/NOTICE-GPLv2.md`). Contributions follow No-CLA Inbound = Outbound governance (`CONTRIBUTING.md`, `SECURITY.md`, `TRADEMARK.md`).

## Considered Options

- **KiCad + FreeCAD/Onshape:** Rejected in favor of unified ECAD/MCAD co-design inside Fusion 360 with active MCP tooling, while still committing open `.step` models and standard Gerber/BOM/CPL outputs so non-Fusion users can inspect and fabricate without lock-in.
- **Copyleft hardware license (CERN-OHL-S / GPL):** Rejected because permissive CERN-OHL-P-2.0 and Apache-2.0 remove legal friction (while adding explicit patent grant protection) if Wooting or commercial hardware partners want to adopt or productize OwO Terminal.
- **Vizcom (AI 3D/CMF render workspace):** Rejected / dropped because it is a closed web app with no official MCP server, REST API, or CLI for agent-driven headless execution.

## Consequences

- Every hardware release must commit native sources (`.fsch`, `.fbrd`, `.f3d`) alongside tool-independent `.step` files and turnkey PCBWay fabrication packages (Gerbers, drill, BOM, CPL, finish drawings).
- Enclosure prototypes run first in low-cost MJF PA12 black nylon (after narrowing 8 concept prototypes) before locking CNC aluminum and Weighted Base machining.
- **Blender vs. Fusion 360 Boundary:** Headless **Blender Cycles** (Python CLI, Apple Silicon Metal GPU) owns Phase A millimeter-scale 3D mockups/visual iteration and Phase C frozen-`.step` 4K hero stills & 360° turntables; **Autodesk Fusion 360 + Fusion Electronics** remains the sole source of truth for manufacturable B-rep CAD (`.f3d`/`.step`, 2D CNC tolerance PDFs) and 4-layer ECAD (`.fsch`/`.fbrd`) sent to PCBWay.

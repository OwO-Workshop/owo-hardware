OwO Pad 2x1 — Companion 1.5 mm FR-4 Switch Plate Fabrication Specification
==========================================================================
Board Dimensions   : 71.60 x 24.40 mm (4x open R2.60 mm corner boss clearance notches)
Layer Count        : 2-Layer FR-4 (TG150+) — intentionally NON-COPPER mechanical switch plate
Finished Thickness : 1.50 mm +/- 0.10 mm (CRITICAL for MX switch snap clips!)
Solder Mask        : Matte Black LPI (both sides, full coverage / zero mask openings)
Surface Finish     : Lead-Free HASL (cost-optimized for zero-copper FR-4 switch plate; Matte Black LPI covers 100% of both sides)
Silkscreen         : White (top legend only; .GTO — .GBO intentionally empty)
CAM / EQ Directive : INTENTIONALLY NON-COPPER MECHANICAL FR-4 SWITCH PLATE. Do NOT place an
                     engineering query (EQ) hold for empty copper (.GTL/.GBL), empty solder mask
                     (.GTS/.GBS), or zero drill hits (-NPTH.DRL). Manufacture as 2-layer 1.50 mm
                     +/- 0.10 mm FR-4 core (0 oz / bare FR-4 or fully etched) coated with Matte
                     Black LPI solder mask on both sides + White top silkscreen. Route all outer
                     profile notches and internal cutouts per .GKO (and 1:1 mm reference .DXF)
                     using <= 1.60 mm diameter router bit.
Cutouts (.GKO/.DXF): 3x 14.00 x 14.00 mm MX switch cutouts with R0.85 mm (1.70 mm dia) 45-deg
                     corner dogbone reliefs (<= 1.60 mm router bit compatible; clears corners to
                     <= R0.30 mm Cherry MX max while preserving 11.60 mm flat snap-clip walls).
Corner Notches     : 4x open R2.60 mm concave corner cutouts centered at H1..H4 (X=2.80/68.80,
                     Y=2.20/22.40) clearing extended Ø4.60 mm shell bosses by +0.30 mm radial
                     (floating plate registered by 3x MX switches + 3.5 mm Poron plate foam;
                     zero M2.0 mounting holes or spacers).
2D Milling Profile : OwO-Pad-Switch-Plate-1p5mm.dxf (1:1 scale, millimeters, Edge.Cuts) included
                     alongside Gerbers and inside OwO-Pad-Switch-Plate-1p5mm-gerbers.zip.

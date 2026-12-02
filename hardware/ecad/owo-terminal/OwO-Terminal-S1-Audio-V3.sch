<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE eagle SYSTEM "eagle.dtd">
<eagle version="9.6.2">
  <drawing>
    <settings>
      <setting alwaysvectorfont="no" />
      <setting verticaltext="up" />
    </settings>
    <grid distance="0.1" unitdist="inch" unit="inch" style="lines" multiple="1" display="yes" altdistance="0.01" altunitdist="inch" altunit="inch" />
    <layers>
      <layer number="1" name="Top" color="4" fill="1" visible="yes" active="yes" />
      <layer number="2" name="Route2" color="16" fill="1" visible="yes" active="yes" />
      <layer number="15" name="Route15" color="23" fill="1" visible="yes" active="yes" />
      <layer number="16" name="Bottom" color="1" fill="1" visible="yes" active="yes" />
      <layer number="17" name="Pads" color="2" fill="1" visible="yes" active="yes" />
      <layer number="18" name="Vias" color="2" fill="1" visible="yes" active="yes" />
      <layer number="19" name="Unrouted" color="6" fill="1" visible="yes" active="yes" />
      <layer number="20" name="Dimension" color="24" fill="1" visible="yes" active="yes" />
      <layer number="21" name="tPlace" color="7" fill="1" visible="yes" active="yes" />
      <layer number="22" name="bPlace" color="7" fill="1" visible="yes" active="yes" />
      <layer number="23" name="tOrigins" color="15" fill="1" visible="yes" active="yes" />
      <layer number="24" name="bOrigins" color="15" fill="1" visible="yes" active="yes" />
      <layer number="25" name="tNames" color="7" fill="1" visible="yes" active="yes" />
      <layer number="26" name="bNames" color="7" fill="1" visible="yes" active="yes" />
      <layer number="27" name="tValues" color="7" fill="1" visible="yes" active="yes" />
      <layer number="28" name="bValues" color="7" fill="1" visible="yes" active="yes" />
      <layer number="29" name="tStop" color="7" fill="3" visible="yes" active="yes" />
      <layer number="30" name="bStop" color="7" fill="6" visible="yes" active="yes" />
      <layer number="31" name="tCream" color="7" fill="4" visible="yes" active="yes" />
      <layer number="32" name="bCream" color="7" fill="5" visible="yes" active="yes" />
      <layer number="35" name="tGlue" color="7" fill="4" visible="yes" active="yes" />
      <layer number="36" name="bGlue" color="7" fill="5" visible="yes" active="yes" />
      <layer number="39" name="tKeepout" color="4" fill="11" visible="yes" active="yes" />
      <layer number="40" name="bKeepout" color="1" fill="11" visible="yes" active="yes" />
      <layer number="41" name="tRestrict" color="4" fill="10" visible="yes" active="yes" />
      <layer number="42" name="bRestrict" color="1" fill="10" visible="yes" active="yes" />
      <layer number="43" name="vRestrict" color="2" fill="10" visible="yes" active="yes" />
      <layer number="44" name="Drills" color="7" fill="1" visible="yes" active="yes" />
      <layer number="45" name="Holes" color="7" fill="1" visible="yes" active="yes" />
      <layer number="46" name="Milling" color="3" fill="1" visible="yes" active="yes" />
      <layer number="48" name="Document" color="7" fill="1" visible="yes" active="yes" />
      <layer number="49" name="Reference" color="7" fill="1" visible="yes" active="yes" />
      <layer number="51" name="tDocu" color="7" fill="1" visible="yes" active="yes" />
      <layer number="52" name="bDocu" color="7" fill="1" visible="yes" active="yes" />
      <layer number="91" name="Nets" color="2" fill="1" visible="yes" active="yes" />
      <layer number="92" name="Busses" color="1" fill="1" visible="yes" active="yes" />
      <layer number="93" name="Pins" color="2" fill="1" visible="yes" active="yes" />
      <layer number="94" name="Symbols" color="4" fill="1" visible="yes" active="yes" />
      <layer number="95" name="Names" color="7" fill="1" visible="yes" active="yes" />
      <layer number="96" name="Values" color="7" fill="1" visible="yes" active="yes" />
      <layer number="97" name="Info" color="7" fill="1" visible="yes" active="yes" />
      <layer number="98" name="Guide" color="6" fill="1" visible="yes" active="yes" />
    </layers>
    <schematic xreflabel="%F%N/%S.%C%R" xrefpart="/%S.%C%R">
      <libraries>
        <library name="OwO-Custom-Parts">
          <description>Project-dedicated custom Fusion Electronics library for OwO Terminal S1-Audio (V3) and 2x1 OwO Pad (ADR-0011, ADR-0012). 100% datasheet-verified, zero generic/community library parts.</description>
          <packages>
            <package name="CRYSTAL_SMD_3225_4PAD_ABM8">
              <description>Abracon ABM8 SMD-3225 4-pad ceramic crystal (3.2x2.5x0.80 mm) per abracon-abm8.pdf p.2. Top view: Pin 1 XTAL1 (BL), Pin 2 GND (BR), Pin 3 XTAL2 (TR), Pin 4 GND (TL).</description>
              <smd name="1" x="-1.15" y="-0.875" dx="1.3" dy="1.05" layer="1" />
              <smd name="2" x="1.15" y="-0.875" dx="1.3" dy="1.05" layer="1" />
              <smd name="3" x="1.15" y="0.875" dx="1.3" dy="1.05" layer="1" />
              <smd name="4" x="-1.15" y="0.875" dx="1.3" dy="1.05" layer="1" />
              <wire x1="-1.6" y1="-1.25" x2="1.6" y2="-1.25" width="0.12" layer="51" />
              <wire x1="1.6" y1="-1.25" x2="1.6" y2="1.25" width="0.12" layer="51" />
              <wire x1="1.6" y1="1.25" x2="-1.6" y2="1.25" width="0.12" layer="51" />
              <wire x1="-1.6" y1="1.25" x2="-1.6" y2="-1.25" width="0.12" layer="51" />
              <wire x1="-2.05" y1="-1.7" x2="2.05" y2="-1.7" width="0.08" layer="39" />
              <wire x1="2.05" y1="-1.7" x2="2.05" y2="1.7" width="0.08" layer="39" />
              <wire x1="2.05" y1="1.7" x2="-2.05" y2="1.7" width="0.08" layer="39" />
              <wire x1="-2.05" y1="1.7" x2="-2.05" y2="-1.7" width="0.08" layer="39" />
              <circle x="-2.2" y="-1.65" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2.25" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2.25" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="ESP32_S3_WROOM_1_MODULE_41PIN">
              <description>Espressif ESP32-S3-WROOM-1-N16R8 (18.0 x 25.5 x 3.1 mm) per Datasheet v1.8 Fig 10-1/11-1. Side pads Y=+5.26..-11.25 (7.49 mm top edge to Pin 1/40 center, 1.50 mm bottom edge to Pin 14/27 center), 9-pad 3x3 thermal GND matrix (60% paste), 6.0 x 18.0 mm antenna restrict zone (Y=+6.75..+12.75), and 9.5 x 23.0 mm ADR-0011 board RF keepout outline (Y=+6.75..+16.25) on layer 48 Document.</description>
              <smd name="1" x="-8.75" y="5.26" dx="1.5" dy="0.9" layer="1" />
              <smd name="2" x="-8.75" y="3.99" dx="1.5" dy="0.9" layer="1" />
              <smd name="3" x="-8.75" y="2.72" dx="1.5" dy="0.9" layer="1" />
              <smd name="4" x="-8.75" y="1.45" dx="1.5" dy="0.9" layer="1" />
              <smd name="5" x="-8.75" y="0.18" dx="1.5" dy="0.9" layer="1" />
              <smd name="6" x="-8.75" y="-1.09" dx="1.5" dy="0.9" layer="1" />
              <smd name="7" x="-8.75" y="-2.36" dx="1.5" dy="0.9" layer="1" />
              <smd name="8" x="-8.75" y="-3.63" dx="1.5" dy="0.9" layer="1" />
              <smd name="9" x="-8.75" y="-4.9" dx="1.5" dy="0.9" layer="1" />
              <smd name="10" x="-8.75" y="-6.17" dx="1.5" dy="0.9" layer="1" />
              <smd name="11" x="-8.75" y="-7.44" dx="1.5" dy="0.9" layer="1" />
              <smd name="12" x="-8.75" y="-8.71" dx="1.5" dy="0.9" layer="1" />
              <smd name="13" x="-8.75" y="-9.98" dx="1.5" dy="0.9" layer="1" />
              <smd name="14" x="-8.75" y="-11.25" dx="1.5" dy="0.9" layer="1" />
              <smd name="15" x="-6.985" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="16" x="-5.715" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="17" x="-4.445" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="18" x="-3.175" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="19" x="-1.905" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="20" x="-0.635" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="21" x="0.635" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="22" x="1.905" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="23" x="3.175" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="24" x="4.445" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="25" x="5.715" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="26" x="6.985" y="-12.5" dx="0.9" dy="1.5" layer="1" />
              <smd name="27" x="8.75" y="-11.25" dx="1.5" dy="0.9" layer="1" />
              <smd name="28" x="8.75" y="-9.98" dx="1.5" dy="0.9" layer="1" />
              <smd name="29" x="8.75" y="-8.71" dx="1.5" dy="0.9" layer="1" />
              <smd name="30" x="8.75" y="-7.44" dx="1.5" dy="0.9" layer="1" />
              <smd name="31" x="8.75" y="-6.17" dx="1.5" dy="0.9" layer="1" />
              <smd name="32" x="8.75" y="-4.9" dx="1.5" dy="0.9" layer="1" />
              <smd name="33" x="8.75" y="-3.63" dx="1.5" dy="0.9" layer="1" />
              <smd name="34" x="8.75" y="-2.36" dx="1.5" dy="0.9" layer="1" />
              <smd name="35" x="8.75" y="-1.09" dx="1.5" dy="0.9" layer="1" />
              <smd name="36" x="8.75" y="0.18" dx="1.5" dy="0.9" layer="1" />
              <smd name="37" x="8.75" y="1.45" dx="1.5" dy="0.9" layer="1" />
              <smd name="38" x="8.75" y="2.72" dx="1.5" dy="0.9" layer="1" />
              <smd name="39" x="8.75" y="3.99" dx="1.5" dy="0.9" layer="1" />
              <smd name="40" x="8.75" y="5.26" dx="1.5" dy="0.9" layer="1" />
              <smd name="EPAD_1" x="-2.9" y="-3.86" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-3.25" y1="-4.21" x2="-2.55" y2="-3.51" layer="31" />
              <smd name="EPAD_2" x="-1.5" y="-3.86" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-1.85" y1="-4.21" x2="-1.15" y2="-3.51" layer="31" />
              <smd name="EPAD_3" x="-0.1" y="-3.86" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-0.45" y1="-4.21" x2="0.25" y2="-3.51" layer="31" />
              <smd name="EPAD_4" x="-2.9" y="-2.46" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-3.25" y1="-2.81" x2="-2.55" y2="-2.11" layer="31" />
              <smd name="EPAD_5" x="-1.5" y="-2.46" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-1.85" y1="-2.81" x2="-1.15" y2="-2.11" layer="31" />
              <smd name="EPAD_6" x="-0.1" y="-2.46" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-0.45" y1="-2.81" x2="0.25" y2="-2.11" layer="31" />
              <smd name="EPAD_7" x="-2.9" y="-1.06" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-3.25" y1="-1.41" x2="-2.55" y2="-0.71" layer="31" />
              <smd name="EPAD_8" x="-1.5" y="-1.06" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-1.85" y1="-1.41" x2="-1.15" y2="-0.71" layer="31" />
              <smd name="EPAD_9" x="-0.1" y="-1.06" dx="0.9" dy="0.9" layer="1" cream="no" />
              <rectangle x1="-0.45" y1="-1.41" x2="0.25" y2="-0.71" layer="31" />
              <rectangle x1="-9" y1="6.75" x2="9" y2="12.75" layer="41" />
              <rectangle x1="-9" y1="6.75" x2="9" y2="12.75" layer="42" />
              <rectangle x1="-9" y1="6.75" x2="9" y2="12.75" layer="43" />
              <wire x1="-11.5" y1="6.75" x2="11.5" y2="6.75" width="0.12" layer="48" />
              <wire x1="11.5" y1="6.75" x2="11.5" y2="16.25" width="0.12" layer="48" />
              <wire x1="11.5" y1="16.25" x2="-11.5" y2="16.25" width="0.12" layer="48" />
              <wire x1="-11.5" y1="16.25" x2="-11.5" y2="6.75" width="0.12" layer="48" />
              <text x="0" y="9.75" size="0.9" layer="48" align="center">ADD_L2_L3_POLYGON_CUTOUTS_9P5X23MM</text>
              <wire x1="-9" y1="-12.75" x2="9" y2="-12.75" width="0.12" layer="51" />
              <wire x1="9" y1="-12.75" x2="9" y2="12.75" width="0.12" layer="51" />
              <wire x1="9" y1="12.75" x2="-9" y2="12.75" width="0.12" layer="51" />
              <wire x1="-9" y1="12.75" x2="-9" y2="-12.75" width="0.12" layer="51" />
              <wire x1="-9.8" y1="-13.55" x2="9.8" y2="-13.55" width="0.08" layer="39" />
              <wire x1="9.8" y1="-13.55" x2="9.8" y2="13.55" width="0.08" layer="39" />
              <wire x1="9.8" y1="13.55" x2="-9.8" y2="13.55" width="0.08" layer="39" />
              <wire x1="-9.8" y1="13.55" x2="-9.8" y2="-13.55" width="0.08" layer="39" />
              <circle x="-10.1" y="5.95" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="14.1" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-14.1" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="GCT_USB4105_GF_A_USBC_16PIN">
              <description>GCT USB4105-GF-A 16-pin USB 2.0 Type-C receptacle (8.94x7.35x3.31 mm H, 1.73 mm centerline, 0.95 mm shell stakes) per GCT Rev B4 Sheet 1/2: 12 SMD pads @ Y=+4.755, 4 vertical R90 PTH shield slots @ Y=0 / +4.18 (layer 46 Milling), 2x Ø0.65 mm NPTH locating holes @ (±2.89, +3.68), PCB_EDGE @ Y=-2.60 mm. 4-LAYER NOTE: Pull back non-GND L3 pours &gt;=0.50 mm from the 4 plated Milling slots.</description>
              <smd name="A1_B12" x="-3.2" y="4.755" dx="0.6" dy="1.15" layer="1" />
              <smd name="A4_B9" x="-2.4" y="4.755" dx="0.6" dy="1.15" layer="1" />
              <smd name="B8" x="-1.75" y="4.755" dx="0.3" dy="1.15" layer="1" />
              <smd name="A5" x="-1.25" y="4.755" dx="0.3" dy="1.15" layer="1" />
              <smd name="B7" x="-0.75" y="4.755" dx="0.3" dy="1.15" layer="1" />
              <smd name="A6" x="-0.25" y="4.755" dx="0.3" dy="1.15" layer="1" />
              <smd name="A7" x="0.25" y="4.755" dx="0.3" dy="1.15" layer="1" />
              <smd name="B6" x="0.75" y="4.755" dx="0.3" dy="1.15" layer="1" />
              <smd name="A8" x="1.25" y="4.755" dx="0.3" dy="1.15" layer="1" />
              <smd name="B5" x="1.75" y="4.755" dx="0.3" dy="1.15" layer="1" />
              <smd name="B4_A9" x="2.4" y="4.755" dx="0.6" dy="1.15" layer="1" />
              <smd name="B1_A12" x="3.2" y="4.755" dx="0.6" dy="1.15" layer="1" />
              <pad name="SHIELD_1" x="-4.32" y="0" drill="0.6" diameter="1" shape="long" rot="R90" />
              <pad name="SHIELD_2" x="4.32" y="0" drill="0.6" diameter="1" shape="long" rot="R90" />
              <pad name="SHIELD_3" x="-4.32" y="4.18" drill="0.6" diameter="1.05" shape="long" rot="R90" />
              <pad name="SHIELD_4" x="4.32" y="4.18" drill="0.6" diameter="1.05" shape="long" rot="R90" />
              <wire x1="-4.62" y1="-0.4" x2="-4.02" y2="-0.4" width="0.1" layer="46" curve="180" />
              <wire x1="-4.02" y1="-0.4" x2="-4.02" y2="0.4" width="0.1" layer="46" />
              <wire x1="-4.02" y1="0.4" x2="-4.62" y2="0.4" width="0.1" layer="46" curve="180" />
              <wire x1="-4.62" y1="0.4" x2="-4.62" y2="-0.4" width="0.1" layer="46" />
              <wire x1="4.02" y1="-0.4" x2="4.62" y2="-0.4" width="0.1" layer="46" curve="180" />
              <wire x1="4.62" y1="-0.4" x2="4.62" y2="0.4" width="0.1" layer="46" />
              <wire x1="4.62" y1="0.4" x2="4.02" y2="0.4" width="0.1" layer="46" curve="180" />
              <wire x1="4.02" y1="0.4" x2="4.02" y2="-0.4" width="0.1" layer="46" />
              <wire x1="-4.62" y1="3.63" x2="-4.02" y2="3.63" width="0.1" layer="46" curve="180" />
              <wire x1="-4.02" y1="3.63" x2="-4.02" y2="4.73" width="0.1" layer="46" />
              <wire x1="-4.02" y1="4.73" x2="-4.62" y2="4.73" width="0.1" layer="46" curve="180" />
              <wire x1="-4.62" y1="4.73" x2="-4.62" y2="3.63" width="0.1" layer="46" />
              <wire x1="4.02" y1="3.63" x2="4.62" y2="3.63" width="0.1" layer="46" curve="180" />
              <wire x1="4.62" y1="3.63" x2="4.62" y2="4.73" width="0.1" layer="46" />
              <wire x1="4.62" y1="4.73" x2="4.02" y2="4.73" width="0.1" layer="46" curve="180" />
              <wire x1="4.02" y1="4.73" x2="4.02" y2="3.63" width="0.1" layer="46" />
              <hole x="-2.89" y="3.68" drill="0.65" />
              <hole x="2.89" y="3.68" drill="0.65" />
              <wire x1="-5.2" y1="-2.6" x2="5.2" y2="-2.6" width="0.15" layer="48" />
              <text x="0" y="-3.05" size="0.7" layer="48" align="top-center">PCB_EDGE</text>
              <wire x1="-4.47" y1="-2.6" x2="4.47" y2="-2.6" width="0.12" layer="51" />
              <wire x1="4.47" y1="-2.6" x2="4.47" y2="4.75" width="0.12" layer="51" />
              <wire x1="4.47" y1="4.75" x2="-4.47" y2="4.75" width="0.12" layer="51" />
              <wire x1="-4.47" y1="4.75" x2="-4.47" y2="-2.6" width="0.12" layer="51" />
              <wire x1="-5.15" y1="-2.95" x2="5.15" y2="-2.95" width="0.08" layer="39" />
              <wire x1="5.15" y1="-2.95" x2="5.15" y2="5.65" width="0.08" layer="39" />
              <wire x1="5.15" y1="5.65" x2="-5.15" y2="5.65" width="0.08" layer="39" />
              <wire x1="-5.15" y1="5.65" x2="-5.15" y2="-2.95" width="0.08" layer="39" />
              <text x="0" y="5.95" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-3.95" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="HIROSE_FH35C_45PIN_0P3MM_STAGGERED">
              <description>Hirose FH35C-45S-0.3SHW(50) 45-pos 0.30 mm staggered back-flip ZIF FPC connector (15.1x3.35x0.90 mm closed, 4.20 mm actuator open) per Hirose Catalog pp.3-4/12. Odd row (+Y FRONT/FPC-entry): 0.30x0.80 @ Y=+1.400; Even row (-Y REAR/actuator): 0.30x0.65 @ Y=-1.475 (2.150 mm inner copper gap, 3.600 mm outer span, 2.875 mm C-to-C). Outer-aligned 0.10 mm stencil paste (2.400 mm inner paste gap). Hold-down tabs 46/47: 0.40x0.95 @ (±7.30, +1.125) w/ 0.30x0.70 outer-aligned paste. PHYSICAL GATE #22: confirm Pin-1 before Gerber freeze.</description>
              <smd name="1" x="-6.6" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-6.715" y1="1.15" x2="-6.485" y2="1.8" layer="31" />
              <smd name="2" x="-6.3" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-6.415" y1="-1.8" x2="-6.185" y2="-1.25" layer="31" />
              <smd name="3" x="-6" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-6.115" y1="1.15" x2="-5.885" y2="1.8" layer="31" />
              <smd name="4" x="-5.7" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-5.815" y1="-1.8" x2="-5.585" y2="-1.25" layer="31" />
              <smd name="5" x="-5.4" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-5.515" y1="1.15" x2="-5.285" y2="1.8" layer="31" />
              <smd name="6" x="-5.1" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-5.215" y1="-1.8" x2="-4.985" y2="-1.25" layer="31" />
              <smd name="7" x="-4.8" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-4.915" y1="1.15" x2="-4.685" y2="1.8" layer="31" />
              <smd name="8" x="-4.5" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-4.615" y1="-1.8" x2="-4.385" y2="-1.25" layer="31" />
              <smd name="9" x="-4.2" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-4.315" y1="1.15" x2="-4.085" y2="1.8" layer="31" />
              <smd name="10" x="-3.9" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-4.015" y1="-1.8" x2="-3.785" y2="-1.25" layer="31" />
              <smd name="11" x="-3.6" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-3.715" y1="1.15" x2="-3.485" y2="1.8" layer="31" />
              <smd name="12" x="-3.3" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-3.415" y1="-1.8" x2="-3.185" y2="-1.25" layer="31" />
              <smd name="13" x="-3" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-3.115" y1="1.15" x2="-2.885" y2="1.8" layer="31" />
              <smd name="14" x="-2.7" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-2.815" y1="-1.8" x2="-2.585" y2="-1.25" layer="31" />
              <smd name="15" x="-2.4" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-2.515" y1="1.15" x2="-2.285" y2="1.8" layer="31" />
              <smd name="16" x="-2.1" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-2.215" y1="-1.8" x2="-1.985" y2="-1.25" layer="31" />
              <smd name="17" x="-1.8" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-1.915" y1="1.15" x2="-1.685" y2="1.8" layer="31" />
              <smd name="18" x="-1.5" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-1.615" y1="-1.8" x2="-1.385" y2="-1.25" layer="31" />
              <smd name="19" x="-1.2" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-1.315" y1="1.15" x2="-1.085" y2="1.8" layer="31" />
              <smd name="20" x="-0.9" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-1.015" y1="-1.8" x2="-0.785" y2="-1.25" layer="31" />
              <smd name="21" x="-0.6" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-0.715" y1="1.15" x2="-0.485" y2="1.8" layer="31" />
              <smd name="22" x="-0.3" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="-0.415" y1="-1.8" x2="-0.185" y2="-1.25" layer="31" />
              <smd name="23" x="0" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="-0.115" y1="1.15" x2="0.115" y2="1.8" layer="31" />
              <smd name="24" x="0.3" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="0.185" y1="-1.8" x2="0.415" y2="-1.25" layer="31" />
              <smd name="25" x="0.6" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="0.485" y1="1.15" x2="0.715" y2="1.8" layer="31" />
              <smd name="26" x="0.9" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="0.785" y1="-1.8" x2="1.015" y2="-1.25" layer="31" />
              <smd name="27" x="1.2" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="1.085" y1="1.15" x2="1.315" y2="1.8" layer="31" />
              <smd name="28" x="1.5" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="1.385" y1="-1.8" x2="1.615" y2="-1.25" layer="31" />
              <smd name="29" x="1.8" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="1.685" y1="1.15" x2="1.915" y2="1.8" layer="31" />
              <smd name="30" x="2.1" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="1.985" y1="-1.8" x2="2.215" y2="-1.25" layer="31" />
              <smd name="31" x="2.4" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="2.285" y1="1.15" x2="2.515" y2="1.8" layer="31" />
              <smd name="32" x="2.7" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="2.585" y1="-1.8" x2="2.815" y2="-1.25" layer="31" />
              <smd name="33" x="3" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="2.885" y1="1.15" x2="3.115" y2="1.8" layer="31" />
              <smd name="34" x="3.3" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="3.185" y1="-1.8" x2="3.415" y2="-1.25" layer="31" />
              <smd name="35" x="3.6" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="3.485" y1="1.15" x2="3.715" y2="1.8" layer="31" />
              <smd name="36" x="3.9" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="3.785" y1="-1.8" x2="4.015" y2="-1.25" layer="31" />
              <smd name="37" x="4.2" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="4.085" y1="1.15" x2="4.315" y2="1.8" layer="31" />
              <smd name="38" x="4.5" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="4.385" y1="-1.8" x2="4.615" y2="-1.25" layer="31" />
              <smd name="39" x="4.8" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="4.685" y1="1.15" x2="4.915" y2="1.8" layer="31" />
              <smd name="40" x="5.1" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="4.985" y1="-1.8" x2="5.215" y2="-1.25" layer="31" />
              <smd name="41" x="5.4" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="5.285" y1="1.15" x2="5.515" y2="1.8" layer="31" />
              <smd name="42" x="5.7" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="5.585" y1="-1.8" x2="5.815" y2="-1.25" layer="31" />
              <smd name="43" x="6" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="5.885" y1="1.15" x2="6.115" y2="1.8" layer="31" />
              <smd name="44" x="6.3" y="-1.475" dx="0.3" dy="0.65" layer="1" cream="no" />
              <rectangle x1="6.185" y1="-1.8" x2="6.415" y2="-1.25" layer="31" />
              <smd name="45" x="6.6" y="1.4" dx="0.3" dy="0.8" layer="1" cream="no" />
              <rectangle x1="6.485" y1="1.15" x2="6.715" y2="1.8" layer="31" />
              <smd name="46" x="-7.3" y="1.125" dx="0.4" dy="0.95" layer="1" cream="no" />
              <rectangle x1="-7.5" y1="0.9" x2="-7.2" y2="1.6" layer="31" />
              <smd name="47" x="7.3" y="1.125" dx="0.4" dy="0.95" layer="1" cream="no" />
              <rectangle x1="7.2" y1="0.9" x2="7.5" y2="1.6" layer="31" />
              <wire x1="-7.55" y1="-1.675" x2="7.55" y2="-1.675" width="0.12" layer="51" />
              <wire x1="7.55" y1="-1.675" x2="7.55" y2="1.675" width="0.12" layer="51" />
              <wire x1="7.55" y1="1.675" x2="-7.55" y2="1.675" width="0.12" layer="51" />
              <wire x1="-7.55" y1="1.675" x2="-7.55" y2="-1.675" width="0.12" layer="51" />
              <wire x1="-7.55" y1="-2.525" x2="7.55" y2="-2.525" width="0.1" layer="48" />
              <wire x1="-8.1" y1="-2.8" x2="8.1" y2="-2.8" width="0.08" layer="39" />
              <wire x1="8.1" y1="-2.8" x2="8.1" y2="2.4" width="0.08" layer="39" />
              <wire x1="8.1" y1="2.4" x2="-8.1" y2="2.4" width="0.08" layer="39" />
              <wire x1="-8.1" y1="2.4" x2="-8.1" y2="-2.8" width="0.08" layer="39" />
              <circle x="-6.6" y="2.25" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2.05" size="0.65" layer="48" align="bottom-center">FPC_ENTRY_SIDE_(+Y_ODD_1..45)</text>
              <text x="0" y="-2.1" size="0.65" layer="48" align="top-center">BACK_FLIP_ACTUATOR_(-Y_EVEN_2..44)</text>
              <text x="0" y="2.95" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-3.25" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="INDUCTOR_SMD_4441_SPM4020T">
              <description>TDK SPM4020T-3R3M-LR (4.4x4.1x2.0 mm, p.3) &amp; 2nd-source Bourns SRP4020TA-3R3M (2.2 mm max H, p.1) unified dual-source land pattern: 1.775x2.40 mm pads @ X=±1.7125 mm (exact 1.65 mm TDK inner gap, exact 5.20 mm Bourns outer span).</description>
              <smd name="1" x="-1.7125" y="0" dx="1.775" dy="2.4" layer="1" />
              <smd name="2" x="1.7125" y="0" dx="1.775" dy="2.4" layer="1" />
              <wire x1="-2.2" y1="-2.05" x2="2.2" y2="-2.05" width="0.12" layer="51" />
              <wire x1="2.2" y1="-2.05" x2="2.2" y2="2.05" width="0.12" layer="51" />
              <wire x1="2.2" y1="2.05" x2="-2.2" y2="2.05" width="0.12" layer="51" />
              <wire x1="-2.2" y1="2.05" x2="-2.2" y2="-2.05" width="0.12" layer="51" />
              <wire x1="-2.95" y1="-2.55" x2="2.95" y2="-2.55" width="0.08" layer="39" />
              <wire x1="2.95" y1="-2.55" x2="2.95" y2="2.55" width="0.08" layer="39" />
              <wire x1="2.95" y1="2.55" x2="-2.95" y2="2.55" width="0.08" layer="39" />
              <wire x1="-2.95" y1="2.55" x2="-2.95" y2="-2.55" width="0.08" layer="39" />
              <text x="0" y="3.1" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-3.1" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="JST_SM02B_GHS_TB_RA_2PIN">
              <description>JST SM02B-GHS-TB 2-pin 1.25 mm side-entry R/A SMT GH header (5.75x4.05x4.25 mm mated H) per eGH.pdf p.2. Mates with GHR-02V-S for Same Sky CES-693118-34L200 rear speaker.</description>
              <smd name="1" x="-0.625" y="1.85" dx="0.6" dy="1.7" layer="1" />
              <smd name="2" x="0.625" y="1.85" dx="0.6" dy="1.7" layer="1" />
              <smd name="M1" x="-2.475" y="-1.35" dx="1" dy="2.7" layer="1" />
              <smd name="M2" x="2.475" y="-1.35" dx="1" dy="2.7" layer="1" />
              <wire x1="-2.875" y1="-2.7" x2="2.875" y2="-2.7" width="0.12" layer="51" />
              <wire x1="2.875" y1="-2.7" x2="2.875" y2="2.7" width="0.12" layer="51" />
              <wire x1="2.875" y1="2.7" x2="-2.875" y2="2.7" width="0.12" layer="51" />
              <wire x1="-2.875" y1="2.7" x2="-2.875" y2="-2.7" width="0.12" layer="51" />
              <wire x1="-3.325" y1="-3.15" x2="3.325" y2="-3.15" width="0.08" layer="39" />
              <wire x1="3.325" y1="-3.15" x2="3.325" y2="3.15" width="0.08" layer="39" />
              <wire x1="3.325" y1="3.15" x2="-3.325" y2="3.15" width="0.08" layer="39" />
              <wire x1="-3.325" y1="3.15" x2="-3.325" y2="-3.15" width="0.08" layer="39" />
              <circle x="-1.45" y="2.95" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="3.7" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-3.7" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
              <wire x1="-0.825" y1="3.25" x2="-0.425" y2="3.25" width="0.15" layer="21" />
              <wire x1="-0.625" y1="3.05" x2="-0.625" y2="3.45" width="0.15" layer="21" />
            </package>
            <package name="MILL_MAX_829_5PIN_RA_POGO_THT">
              <description>Mill-Max 829-22-005-20-001101 5-pin 2.54 mm R/A THT spring pogo header (ADR-0012: Pin #0929, 0.635 mm tail, Ø0.90 mm PTH &gt;= 0.84 mm min / Ø1.65 mm pad, 2x Ø1.50 mm NPTH alignment holes @ (±5.08, -3.76) per p.4, asymmetric -Y plungers to Y=-10.54 mm). Plunger centerline Z_pogo = 10.17 mm (1.27 mm above Z=8.90 mm PCB top; 11.44 mm insulator top).</description>
              <pad name="1" x="-5.08" y="0" drill="0.9" diameter="1.65" shape="square" />
              <pad name="2" x="-2.54" y="0" drill="0.9" diameter="1.65" shape="round" />
              <pad name="3" x="0" y="0" drill="0.9" diameter="1.65" shape="round" />
              <pad name="4" x="2.54" y="0" drill="0.9" diameter="1.65" shape="round" />
              <pad name="5" x="5.08" y="0" drill="0.9" diameter="1.65" shape="round" />
              <hole x="-5.08" y="-3.76" drill="1.5" />
              <hole x="5.08" y="-3.76" drill="1.5" />
              <wire x1="-5.4" y1="0.32" x2="5.4" y2="0.32" width="0.12" layer="51" />
              <wire x1="5.4" y1="0.32" x2="5.4" y2="-3.28" width="0.12" layer="51" />
              <wire x1="-5.4" y1="-3.28" x2="-5.4" y2="0.32" width="0.12" layer="51" />
              <wire x1="-6.35" y1="-7.47" x2="6.35" y2="-7.47" width="0.12" layer="51" />
              <wire x1="6.35" y1="-7.47" x2="6.35" y2="-3.28" width="0.12" layer="51" />
              <wire x1="6.35" y1="-3.28" x2="-6.35" y2="-3.28" width="0.12" layer="51" />
              <wire x1="-6.35" y1="-3.28" x2="-6.35" y2="-7.47" width="0.12" layer="51" />
              <wire x1="-5.58" y1="-7.47" x2="-5.58" y2="-10.54" width="0.1" layer="51" />
              <wire x1="-5.58" y1="-10.54" x2="-4.58" y2="-10.54" width="0.1" layer="51" />
              <wire x1="-4.58" y1="-10.54" x2="-4.58" y2="-7.47" width="0.1" layer="51" />
              <wire x1="-3.04" y1="-7.47" x2="-3.04" y2="-10.54" width="0.1" layer="51" />
              <wire x1="-3.04" y1="-10.54" x2="-2.04" y2="-10.54" width="0.1" layer="51" />
              <wire x1="-2.04" y1="-10.54" x2="-2.04" y2="-7.47" width="0.1" layer="51" />
              <wire x1="-0.5" y1="-7.47" x2="-0.5" y2="-10.54" width="0.1" layer="51" />
              <wire x1="-0.5" y1="-10.54" x2="0.5" y2="-10.54" width="0.1" layer="51" />
              <wire x1="0.5" y1="-10.54" x2="0.5" y2="-7.47" width="0.1" layer="51" />
              <wire x1="2.04" y1="-7.47" x2="2.04" y2="-10.54" width="0.1" layer="51" />
              <wire x1="2.04" y1="-10.54" x2="3.04" y2="-10.54" width="0.1" layer="51" />
              <wire x1="3.04" y1="-10.54" x2="3.04" y2="-7.47" width="0.1" layer="51" />
              <wire x1="4.58" y1="-7.47" x2="4.58" y2="-10.54" width="0.1" layer="51" />
              <wire x1="4.58" y1="-10.54" x2="5.58" y2="-10.54" width="0.1" layer="51" />
              <wire x1="5.58" y1="-10.54" x2="5.58" y2="-7.47" width="0.1" layer="51" />
              <wire x1="-6.35" y1="-9.84" x2="6.35" y2="-9.84" width="0.08" layer="48" />
              <wire x1="-6.35" y1="-9.14" x2="6.35" y2="-9.14" width="0.08" layer="48" />
              <text x="0" y="-5.35" size="0.8" layer="48" align="center">PLUNGERS_FACE_-Y</text>
              <wire x1="0" y1="-4.6" x2="0" y2="-6.8" width="0.15" layer="21" />
              <wire x1="-0.7" y1="-6.1" x2="0" y2="-6.8" width="0.15" layer="21" />
              <wire x1="0.7" y1="-6.1" x2="0" y2="-6.8" width="0.15" layer="21" />
              <wire x1="-6.85" y1="-10.8" x2="6.85" y2="-10.8" width="0.08" layer="39" />
              <wire x1="6.85" y1="-10.8" x2="6.85" y2="1.2" width="0.08" layer="39" />
              <wire x1="6.85" y1="1.2" x2="-6.85" y2="1.2" width="0.08" layer="39" />
              <wire x1="-6.85" y1="1.2" x2="-6.85" y2="-10.8" width="0.08" layer="39" />
              <circle x="-5.08" y="1.45" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="1.85" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-11.35" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="MOUNTING_HOLE_M2_5_NPTH_2P7MM">
              <description>Terminal M2.5 clearance NPTH mounting hole (Ø2.70 mm drill, Ø5.60 mm keepout &amp; L1/L4 copper restrict).</description>
              <hole x="0" y="0" drill="2.7" />
              <circle x="0" y="0" radius="2.25" width="0.15" layer="21" />
              <circle x="0" y="0" radius="2.8" width="0.1" layer="39" />
              <circle x="0" y="0" radius="2.8" width="0" layer="41" />
              <circle x="0" y="0" radius="2.8" width="0" layer="42" />
              <text x="0" y="3.1" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
            </package>
            <package name="OPTICAL_FIDUCIAL_ENIG_1P0MM">
              <description>PCBWay optical alignment fiducial (Ø1.00 mm ENIG copper, Ø2.00 mm tStop, Ø3.00 mm keepout &amp; tRestrict).</description>
              <smd name="FID" x="0" y="0" dx="1" dy="1" layer="1" roundness="100" stop="no" cream="no" />
              <circle x="0" y="0" radius="1" width="0" layer="29" />
              <circle x="0" y="0" radius="1.5" width="0.1" layer="39" />
              <circle x="0" y="0" radius="1.5" width="0" layer="41" />
              <text x="0" y="1.75" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
            </package>
            <package name="QFN24_4X4MM_0P50MM_EPAD2P55">
              <description>Silicon Labs QFN-24 4.0x4.0x0.75 mm (NOT QFN-28), 0.50 mm pitch per Rev 1.5 Table 7.2 pp.39-40: 0.30x0.85 mm perimeter pads @ ±1.95 mm, 2.55x2.55 mm EPAD w/ 2x2 0.90x0.90 mm tCream on 1.20 mm pitch.</description>
              <smd name="1" x="-1.95" y="1.25" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="7" x="-1.25" y="-1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="13" x="1.95" y="-1.25" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="19" x="1.25" y="1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="2" x="-1.95" y="0.75" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="8" x="-0.75" y="-1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="14" x="1.95" y="-0.75" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="20" x="0.75" y="1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="3" x="-1.95" y="0.25" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="9" x="-0.25" y="-1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="15" x="1.95" y="-0.25" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="21" x="0.25" y="1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="4" x="-1.95" y="-0.25" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="10" x="0.25" y="-1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="16" x="1.95" y="0.25" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="22" x="-0.25" y="1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="5" x="-1.95" y="-0.75" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="11" x="0.75" y="-1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="17" x="1.95" y="0.75" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="23" x="-0.75" y="1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="6" x="-1.95" y="-1.25" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="12" x="1.25" y="-1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="18" x="1.95" y="1.25" dx="0.85" dy="0.3" layer="1" roundness="25" />
              <smd name="24" x="-1.25" y="1.95" dx="0.3" dy="0.85" layer="1" roundness="25" />
              <smd name="25" x="0" y="0" dx="2.55" dy="2.55" layer="1" cream="no" />
              <rectangle x1="-1.05" y1="-1.05" x2="-0.15" y2="-0.15" layer="31" />
              <rectangle x1="0.15" y1="-1.05" x2="1.05" y2="-0.15" layer="31" />
              <rectangle x1="-1.05" y1="0.15" x2="-0.15" y2="1.05" layer="31" />
              <rectangle x1="0.15" y1="0.15" x2="1.05" y2="1.05" layer="31" />
              <wire x1="-2" y1="-2" x2="2" y2="-2" width="0.12" layer="51" />
              <wire x1="2" y1="-2" x2="2" y2="2" width="0.12" layer="51" />
              <wire x1="2" y1="2" x2="-2" y2="2" width="0.12" layer="51" />
              <wire x1="-2" y1="2" x2="-2" y2="-2" width="0.12" layer="51" />
              <wire x1="-2.675" y1="-2.675" x2="2.675" y2="-2.675" width="0.08" layer="39" />
              <wire x1="2.675" y1="-2.675" x2="2.675" y2="2.675" width="0.08" layer="39" />
              <wire x1="2.675" y1="2.675" x2="-2.675" y2="2.675" width="0.08" layer="39" />
              <wire x1="-2.675" y1="2.675" x2="-2.675" y2="-2.675" width="0.08" layer="39" />
              <circle x="-2.725" y="2.725" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="3.225" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-3.225" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="QFN36_6X6MM_0P50MM_EPAD3P7">
              <description>Microchip 36-Lead QFN (Legacy; pin/footprint-identical to 36-SQFN /M2) 6.0x6.0x0.90 mm, 0.50 mm pitch per DS00001692E pp.48-49: GD/GE=4.60 mm (0.28x0.90 mm pads @ ±2.75 mm), 3.70x3.70 mm EPAD w/ 3x3 paste. Append -TR for Tape &amp; Reel (USB2514B-AEZC-TR / USB2514BI-AEZG-TR).</description>
              <smd name="1" x="-2.75" y="2" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="10" x="-2" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="19" x="2.75" y="-2" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="28" x="2" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="2" x="-2.75" y="1.5" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="11" x="-1.5" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="20" x="2.75" y="-1.5" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="29" x="1.5" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="3" x="-2.75" y="1" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="12" x="-1" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="21" x="2.75" y="-1" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="30" x="1" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="4" x="-2.75" y="0.5" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="13" x="-0.5" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="22" x="2.75" y="-0.5" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="31" x="0.5" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="5" x="-2.75" y="0" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="14" x="0" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="23" x="2.75" y="0" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="32" x="0" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="6" x="-2.75" y="-0.5" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="15" x="0.5" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="24" x="2.75" y="0.5" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="33" x="-0.5" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="7" x="-2.75" y="-1" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="16" x="1" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="25" x="2.75" y="1" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="34" x="-1" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="8" x="-2.75" y="-1.5" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="17" x="1.5" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="26" x="2.75" y="1.5" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="35" x="-1.5" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="9" x="-2.75" y="-2" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="18" x="2" y="-2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="27" x="2.75" y="2" dx="0.9" dy="0.28" layer="1" roundness="25" />
              <smd name="36" x="-2" y="2.75" dx="0.28" dy="0.9" layer="1" roundness="25" />
              <smd name="37" x="0" y="0" dx="3.7" dy="3.7" layer="1" cream="no" />
              <rectangle x1="-1.6295" y1="-1.6295" x2="-0.6902" y2="-0.6902" layer="31" />
              <rectangle x1="-1.6295" y1="-0.4696" x2="-0.6902" y2="0.4696" layer="31" />
              <rectangle x1="-1.6295" y1="0.6902" x2="-0.6902" y2="1.6295" layer="31" />
              <rectangle x1="-0.4696" y1="-1.6295" x2="0.4696" y2="-0.6902" layer="31" />
              <rectangle x1="-0.4696" y1="-0.4696" x2="0.4696" y2="0.4696" layer="31" />
              <rectangle x1="-0.4696" y1="0.6902" x2="0.4696" y2="1.6295" layer="31" />
              <rectangle x1="0.6902" y1="-1.6295" x2="1.6295" y2="-0.6902" layer="31" />
              <rectangle x1="0.6902" y1="-0.4696" x2="1.6295" y2="0.4696" layer="31" />
              <rectangle x1="0.6902" y1="0.6902" x2="1.6295" y2="1.6295" layer="31" />
              <wire x1="-3" y1="-3" x2="3" y2="-3" width="0.12" layer="51" />
              <wire x1="3" y1="-3" x2="3" y2="3" width="0.12" layer="51" />
              <wire x1="3" y1="3" x2="-3" y2="3" width="0.12" layer="51" />
              <wire x1="-3" y1="3" x2="-3" y2="-3" width="0.12" layer="51" />
              <wire x1="-3.65" y1="-3.65" x2="3.65" y2="-3.65" width="0.08" layer="39" />
              <wire x1="3.65" y1="-3.65" x2="3.65" y2="3.65" width="0.08" layer="39" />
              <wire x1="3.65" y1="3.65" x2="-3.65" y2="3.65" width="0.08" layer="39" />
              <wire x1="-3.65" y1="3.65" x2="-3.65" y2="-3.65" width="0.08" layer="39" />
              <circle x="-3.55" y="3.55" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="4.2" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-4.2" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="SK6812MINI_E_REVERSE_MOUNT_CUTOUT">
              <description>Opsco SK6812MINI-E reverse-mount addressable RGB LED per Rev02 p.4 Sec.4 (Top solder-side / back-of-LED view = CW). Pin 1 VDD (TR), Pin 2 DOUT (BR), Pin 3 GND chamfer (BL!), Pin 4 DIN (TL). 3.60x3.20 mm (R0.40) Layer 46 Milling cutout clears 3.30x2.90 mm max square body with 0.30 mm copper-to-milling DRC clearance.</description>
              <smd name="1" x="2.8" y="0.75" dx="1.4" dy="0.82" layer="1" />
              <smd name="2" x="2.8" y="-0.75" dx="1.4" dy="0.82" layer="1" />
              <smd name="3" x="-2.8" y="-0.75" dx="1.4" dy="0.82" layer="1" />
              <smd name="4" x="-2.8" y="0.75" dx="1.4" dy="0.82" layer="1" />
              <wire x1="-1.4" y1="-1.6" x2="1.4" y2="-1.6" width="0.1" layer="46" />
              <wire x1="1.4" y1="-1.6" x2="1.8" y2="-1.2" width="0.1" layer="46" curve="90" />
              <wire x1="1.8" y1="-1.2" x2="1.8" y2="1.2" width="0.1" layer="46" />
              <wire x1="1.8" y1="1.2" x2="1.4" y2="1.6" width="0.1" layer="46" curve="90" />
              <wire x1="1.4" y1="1.6" x2="-1.4" y2="1.6" width="0.1" layer="46" />
              <wire x1="-1.4" y1="1.6" x2="-1.8" y2="1.2" width="0.1" layer="46" curve="90" />
              <wire x1="-1.8" y1="1.2" x2="-1.8" y2="-1.2" width="0.1" layer="46" />
              <wire x1="-1.8" y1="-1.2" x2="-1.4" y2="-1.6" width="0.1" layer="46" curve="90" />
              <wire x1="-2.05" y1="-1.65" x2="-1.65" y2="-2.05" width="0.15" layer="21" />
              <wire x1="-3.6" y1="-1.6" x2="3.6" y2="-1.6" width="0.12" layer="51" />
              <wire x1="3.6" y1="-1.6" x2="3.6" y2="1.6" width="0.12" layer="51" />
              <wire x1="3.6" y1="1.6" x2="-3.6" y2="1.6" width="0.12" layer="51" />
              <wire x1="-3.6" y1="1.6" x2="-3.6" y2="-1.6" width="0.12" layer="51" />
              <wire x1="-4" y1="-2" x2="4" y2="-2" width="0.08" layer="39" />
              <wire x1="4" y1="-2" x2="4" y2="2" width="0.08" layer="39" />
              <wire x1="4" y1="2" x2="-4" y2="2" width="0.08" layer="39" />
              <wire x1="-4" y1="2" x2="-4" y2="-2" width="0.08" layer="39" />
              <circle x="3.85" y="1.45" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2.55" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2.55" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="SMD_0603_METRIC_1608">
              <description>Custom verified IPC-7351B 0603 (1608 metric) SMD resistor/capacitor land pattern (courtyard ±1.50x±0.75 mm).</description>
              <smd name="1" x="-0.8" y="0" dx="0.9" dy="0.95" layer="1" roundness="10" />
              <smd name="2" x="0.8" y="0" dx="0.9" dy="0.95" layer="1" roundness="10" />
              <wire x1="-0.8" y1="-0.425" x2="0.8" y2="-0.425" width="0.12" layer="51" />
              <wire x1="0.8" y1="-0.425" x2="0.8" y2="0.425" width="0.12" layer="51" />
              <wire x1="0.8" y1="0.425" x2="-0.8" y2="0.425" width="0.12" layer="51" />
              <wire x1="-0.8" y1="0.425" x2="-0.8" y2="-0.425" width="0.12" layer="51" />
              <wire x1="-1.5" y1="-0.75" x2="1.5" y2="-0.75" width="0.08" layer="39" />
              <wire x1="1.5" y1="-0.75" x2="1.5" y2="0.75" width="0.08" layer="39" />
              <wire x1="1.5" y1="0.75" x2="-1.5" y2="0.75" width="0.08" layer="39" />
              <wire x1="-1.5" y1="0.75" x2="-1.5" y2="-0.75" width="0.08" layer="39" />
              <text x="0" y="1.3" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-1.3" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="SMD_0805_METRIC_2012">
              <description>Custom verified IPC-7351B 0805 (2012 metric) SMD bulk MLCC land pattern (courtyard ±1.75x±0.95 mm).</description>
              <smd name="1" x="-0.95" y="0" dx="1.05" dy="1.35" layer="1" roundness="10" />
              <smd name="2" x="0.95" y="0" dx="1.05" dy="1.35" layer="1" roundness="10" />
              <wire x1="-1" y1="-0.625" x2="1" y2="-0.625" width="0.12" layer="51" />
              <wire x1="1" y1="-0.625" x2="1" y2="0.625" width="0.12" layer="51" />
              <wire x1="1" y1="0.625" x2="-1" y2="0.625" width="0.12" layer="51" />
              <wire x1="-1" y1="0.625" x2="-1" y2="-0.625" width="0.12" layer="51" />
              <wire x1="-1.75" y1="-0.95" x2="1.75" y2="-0.95" width="0.08" layer="39" />
              <wire x1="1.75" y1="-0.95" x2="1.75" y2="0.95" width="0.08" layer="39" />
              <wire x1="1.75" y1="0.95" x2="-1.75" y2="0.95" width="0.08" layer="39" />
              <wire x1="-1.75" y1="0.95" x2="-1.75" y2="-0.95" width="0.08" layer="39" />
              <text x="0" y="1.5" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-1.5" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="SOT23_3_0P95MM_PITCH">
              <description>Standard 3-pin SOT-23 (onsemi Case 318 Style 6), 0.95 mm half-pitch, 1.95 mm vertical span.</description>
              <smd name="1" x="-0.95" y="-0.975" dx="0.56" dy="0.95" layer="1" roundness="15" />
              <smd name="2" x="0.95" y="-0.975" dx="0.56" dy="0.95" layer="1" roundness="15" />
              <smd name="3" x="0" y="0.975" dx="0.56" dy="0.95" layer="1" roundness="15" />
              <wire x1="-1.45" y1="-0.65" x2="1.45" y2="-0.65" width="0.12" layer="51" />
              <wire x1="1.45" y1="-0.65" x2="1.45" y2="0.65" width="0.12" layer="51" />
              <wire x1="1.45" y1="0.65" x2="-1.45" y2="0.65" width="0.12" layer="51" />
              <wire x1="-1.45" y1="0.65" x2="-1.45" y2="-0.65" width="0.12" layer="51" />
              <wire x1="-1.7" y1="-1.7" x2="1.7" y2="-1.7" width="0.08" layer="39" />
              <wire x1="1.7" y1="-1.7" x2="1.7" y2="1.7" width="0.08" layer="39" />
              <wire x1="1.7" y1="1.7" x2="-1.7" y2="1.7" width="0.08" layer="39" />
              <wire x1="-1.7" y1="1.7" x2="-1.7" y2="-1.7" width="0.08" layer="39" />
              <circle x="-1.6" y="-1.8" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2.25" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2.25" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="SOT23_5_0P95MM_PITCH">
              <description>Standard 5-pin SOT-23 (TI DBV0005A per SBVS338H p.57 / SCLS743E p.24), 0.95 mm pitch, 2.60 mm row C-to-C (1.10x0.60 mm pads @ ±1.30 mm), ±2.10x±1.70 mm courtyard.</description>
              <smd name="1" x="-1.3" y="0.95" dx="1.1" dy="0.6" layer="1" roundness="15" />
              <smd name="2" x="-1.3" y="0" dx="1.1" dy="0.6" layer="1" roundness="15" />
              <smd name="3" x="-1.3" y="-0.95" dx="1.1" dy="0.6" layer="1" roundness="15" />
              <smd name="4" x="1.3" y="-0.95" dx="1.1" dy="0.6" layer="1" roundness="15" />
              <smd name="5" x="1.3" y="0.95" dx="1.1" dy="0.6" layer="1" roundness="15" />
              <wire x1="-0.8" y1="-1.45" x2="0.8" y2="-1.45" width="0.12" layer="51" />
              <wire x1="0.8" y1="-1.45" x2="0.8" y2="1.45" width="0.12" layer="51" />
              <wire x1="0.8" y1="1.45" x2="-0.8" y2="1.45" width="0.12" layer="51" />
              <wire x1="-0.8" y1="1.45" x2="-0.8" y2="-1.45" width="0.12" layer="51" />
              <wire x1="-2.1" y1="-1.7" x2="2.1" y2="-1.7" width="0.08" layer="39" />
              <wire x1="2.1" y1="-1.7" x2="2.1" y2="1.7" width="0.08" layer="39" />
              <wire x1="2.1" y1="1.7" x2="-2.1" y2="1.7" width="0.08" layer="39" />
              <wire x1="-2.1" y1="1.7" x2="-2.1" y2="-1.7" width="0.08" layer="39" />
              <circle x="-2.15" y="1.65" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2.25" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2.25" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="SOT23_6_0P95MM_PITCH">
              <description>Standard 6-pin SOT-23 (TI DBV/DDC, ST SOT23-6L), 0.95 mm pitch, 2.30 mm row center-to-center.</description>
              <smd name="1" x="-1.15" y="0.95" dx="1.1" dy="0.58" layer="1" roundness="15" />
              <smd name="2" x="-1.15" y="0" dx="1.1" dy="0.58" layer="1" roundness="15" />
              <smd name="3" x="-1.15" y="-0.95" dx="1.1" dy="0.58" layer="1" roundness="15" />
              <smd name="4" x="1.15" y="-0.95" dx="1.1" dy="0.58" layer="1" roundness="15" />
              <smd name="5" x="1.15" y="0" dx="1.1" dy="0.58" layer="1" roundness="15" />
              <smd name="6" x="1.15" y="0.95" dx="1.1" dy="0.58" layer="1" roundness="15" />
              <wire x1="-0.8" y1="-1.45" x2="0.8" y2="-1.45" width="0.12" layer="51" />
              <wire x1="0.8" y1="-1.45" x2="0.8" y2="1.45" width="0.12" layer="51" />
              <wire x1="0.8" y1="1.45" x2="-0.8" y2="1.45" width="0.12" layer="51" />
              <wire x1="-0.8" y1="1.45" x2="-0.8" y2="-1.45" width="0.12" layer="51" />
              <wire x1="-1.95" y1="-1.7" x2="1.95" y2="-1.7" width="0.08" layer="39" />
              <wire x1="1.95" y1="-1.7" x2="1.95" y2="1.7" width="0.08" layer="39" />
              <wire x1="1.95" y1="1.7" x2="-1.95" y2="1.7" width="0.08" layer="39" />
              <wire x1="-1.95" y1="1.7" x2="-1.95" y2="-1.7" width="0.08" layer="39" />
              <circle x="-2" y="1.65" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2.25" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2.25" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="TEST_PAD_ENIG_1P6MM_DNP">
              <description>Unpopulated Ø1.60 mm ENIG bench recovery/SWD test pad (DNP; place on &gt;=2.54 mm pitch).</description>
              <smd name="1" x="0" y="0" dx="1.6" dy="1.6" layer="1" roundness="100" cream="no" />
              <circle x="0" y="0" radius="1.15" width="0.15" layer="21" />
              <circle x="0" y="0" radius="1.25" width="0.08" layer="39" />
              <text x="0" y="1.5" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
            </package>
            <package name="TQFN16_3X3MM_0P50MM_EPAD1P1">
              <description>Analog Devices TQFN-16 3.0x3.0x0.75 mm (Outline 21-0136 T1633-4, pp.35/37), 0.50 mm pitch: 0.28x0.80 mm perimeter pads @ ±1.40 mm, 1.10x1.10 mm EPAD w/ 2x2 0.42x0.42 mm tCream (58.3%, strictly inside ±0.55 mm).</description>
              <smd name="1" x="-1.4" y="0.75" dx="0.8" dy="0.28" layer="1" roundness="25" />
              <smd name="5" x="-0.75" y="-1.4" dx="0.28" dy="0.8" layer="1" roundness="25" />
              <smd name="9" x="1.4" y="-0.75" dx="0.8" dy="0.28" layer="1" roundness="25" />
              <smd name="13" x="0.75" y="1.4" dx="0.28" dy="0.8" layer="1" roundness="25" />
              <smd name="2" x="-1.4" y="0.25" dx="0.8" dy="0.28" layer="1" roundness="25" />
              <smd name="6" x="-0.25" y="-1.4" dx="0.28" dy="0.8" layer="1" roundness="25" />
              <smd name="10" x="1.4" y="-0.25" dx="0.8" dy="0.28" layer="1" roundness="25" />
              <smd name="14" x="0.25" y="1.4" dx="0.28" dy="0.8" layer="1" roundness="25" />
              <smd name="3" x="-1.4" y="-0.25" dx="0.8" dy="0.28" layer="1" roundness="25" />
              <smd name="7" x="0.25" y="-1.4" dx="0.28" dy="0.8" layer="1" roundness="25" />
              <smd name="11" x="1.4" y="0.25" dx="0.8" dy="0.28" layer="1" roundness="25" />
              <smd name="15" x="-0.25" y="1.4" dx="0.28" dy="0.8" layer="1" roundness="25" />
              <smd name="4" x="-1.4" y="-0.75" dx="0.8" dy="0.28" layer="1" roundness="25" />
              <smd name="8" x="0.75" y="-1.4" dx="0.28" dy="0.8" layer="1" roundness="25" />
              <smd name="12" x="1.4" y="0.75" dx="0.8" dy="0.28" layer="1" roundness="25" />
              <smd name="16" x="-0.75" y="1.4" dx="0.28" dy="0.8" layer="1" roundness="25" />
              <smd name="17" x="0" y="0" dx="1.1" dy="1.1" layer="1" cream="no" />
              <rectangle x1="-0.5" y1="-0.5" x2="-0.08" y2="-0.08" layer="31" />
              <rectangle x1="0.08" y1="-0.5" x2="0.5" y2="-0.08" layer="31" />
              <rectangle x1="-0.5" y1="0.08" x2="-0.08" y2="0.5" layer="31" />
              <rectangle x1="0.08" y1="0.08" x2="0.5" y2="0.5" layer="31" />
              <wire x1="-1.5" y1="-1.5" x2="1.5" y2="-1.5" width="0.12" layer="51" />
              <wire x1="1.5" y1="-1.5" x2="1.5" y2="1.5" width="0.12" layer="51" />
              <wire x1="1.5" y1="1.5" x2="-1.5" y2="1.5" width="0.12" layer="51" />
              <wire x1="-1.5" y1="1.5" x2="-1.5" y2="-1.5" width="0.12" layer="51" />
              <wire x1="-2.15" y1="-2.15" x2="2.15" y2="-2.15" width="0.08" layer="39" />
              <wire x1="2.15" y1="-2.15" x2="2.15" y2="2.15" width="0.08" layer="39" />
              <wire x1="2.15" y1="2.15" x2="-2.15" y2="2.15" width="0.08" layer="39" />
              <wire x1="-2.15" y1="2.15" x2="-2.15" y2="-2.15" width="0.08" layer="39" />
              <circle x="-2.15" y="2.15" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2.7" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2.7" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="WSON12_DSS0012B_2X3MM_EPAD">
              <description>Texas Instruments DSS0012B 12-WSON (2.0x3.0x0.75 mm, 0.50 mm pitch) per ti-lm27762.pdf p.28. Exposed thermal pad 1.00x2.65 mm with 1x3 window-pane solder paste (~58% coverage).</description>
              <smd name="1" x="-0.95" y="1.25" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="12" x="0.95" y="1.25" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="2" x="-0.95" y="0.75" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="11" x="0.95" y="0.75" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="3" x="-0.95" y="0.25" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="10" x="0.95" y="0.25" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="4" x="-0.95" y="-0.25" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="9" x="0.95" y="-0.25" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="5" x="-0.95" y="-0.75" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="8" x="0.95" y="-0.75" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="6" x="-0.95" y="-1.25" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="7" x="0.95" y="-1.25" dx="0.5" dy="0.25" layer="1" roundness="20" />
              <smd name="13" x="0" y="0" dx="1" dy="2.65" layer="1" cream="no" />
              <rectangle x1="-0.3808" y1="-1.167" x2="0.3808" y2="-0.4943" layer="31" />
              <rectangle x1="-0.3808" y1="-0.3364" x2="0.3808" y2="0.3364" layer="31" />
              <rectangle x1="-0.3808" y1="0.4943" x2="0.3808" y2="1.167" layer="31" />
              <wire x1="-1" y1="-1.5" x2="1" y2="-1.5" width="0.12" layer="51" />
              <wire x1="1" y1="-1.5" x2="1" y2="1.5" width="0.12" layer="51" />
              <wire x1="1" y1="1.5" x2="-1" y2="1.5" width="0.12" layer="51" />
              <wire x1="-1" y1="1.5" x2="-1" y2="-1.5" width="0.12" layer="51" />
              <wire x1="-1.45" y1="-1.95" x2="1.45" y2="-1.95" width="0.08" layer="39" />
              <wire x1="1.45" y1="-1.95" x2="1.45" y2="1.95" width="0.08" layer="39" />
              <wire x1="1.45" y1="1.95" x2="-1.45" y2="1.95" width="0.08" layer="39" />
              <wire x1="-1.45" y1="1.95" x2="-1.45" y2="-1.95" width="0.08" layer="39" />
              <circle x="-1.6" y="1.7" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2.5" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2.5" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
          </packages>
          <symbols>
            <symbol name="ABRACON_ABM8_24MHZ_CRYSTAL_SYMBOL">
              <wire x1="-17.78" y1="-5.08" x2="17.78" y2="-5.08" width="0.254" layer="94" />
              <wire x1="17.78" y1="-5.08" x2="17.78" y2="5.08" width="0.254" layer="94" />
              <wire x1="17.78" y1="5.08" x2="-17.78" y2="5.08" width="0.254" layer="94" />
              <wire x1="-17.78" y1="5.08" x2="-17.78" y2="-5.08" width="0.254" layer="94" />
              <pin name="CRYSTAL_TERMINAL_1_XTAL1" x="-22.86" y="2.54" length="middle" direction="pas" rot="R0" />
              <pin name="CASE_SHIELD_GROUND_PIN2" x="-22.86" y="0" length="middle" direction="pwr" rot="R0" />
              <pin name="CRYSTAL_TERMINAL_2_XTAL2" x="22.86" y="2.54" length="middle" direction="pas" rot="R180" />
              <pin name="CASE_SHIELD_GROUND_PIN4" x="22.86" y="0" length="middle" direction="pwr" rot="R180" />
              <text x="-17.78" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-17.78" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER_SYMBOL">
              <wire x1="-22.86" y1="-12.7" x2="22.86" y2="-12.7" width="0.254" layer="94" />
              <wire x1="22.86" y1="-12.7" x2="22.86" y2="12.7" width="0.254" layer="94" />
              <wire x1="22.86" y1="12.7" x2="-22.86" y2="12.7" width="0.254" layer="94" />
              <wire x1="-22.86" y1="12.7" x2="-22.86" y2="-12.7" width="0.254" layer="94" />
              <pin name="I2S_SERIAL_DATA_INPUT_DIN" x="-27.94" y="10.16" length="middle" direction="in" rot="R0" />
              <pin name="I2S_BIT_CLOCK_BCLK" x="-27.94" y="7.62" length="middle" direction="in" rot="R0" />
              <pin name="I2S_LEFT_RIGHT_CLOCK_LRCLK" x="-27.94" y="5.08" length="middle" direction="in" rot="R0" />
              <pin name="SHUTDOWN_AND_CHANNEL_SD_MODE" x="-27.94" y="2.54" length="middle" direction="in" rot="R0" />
              <pin name="GAIN_AND_TDM_SLOT_SELECT" x="-27.94" y="0" length="middle" direction="in" rot="R0" />
              <pin name="POWER_SUPPLY_5V_VDD_P7" x="-27.94" y="-2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="POWER_SUPPLY_5V_VDD_P8" x="-27.94" y="-5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="GROUND_PIN3" x="-27.94" y="-7.62" length="middle" direction="pwr" rot="R0" />
              <pin name="GROUND_PIN11" x="-27.94" y="-10.16" length="middle" direction="pwr" rot="R0" />
              <pin name="SPEAKER_CLASS_D_OUTPUT_POSITIVE" x="27.94" y="10.16" length="middle" direction="out" rot="R180" />
              <pin name="SPEAKER_CLASS_D_OUTPUT_NEGATIVE" x="27.94" y="7.62" length="middle" direction="out" rot="R180" />
              <pin name="GROUND_PIN15" x="27.94" y="5.08" length="middle" direction="pwr" rot="R180" />
              <pin name="GROUND_EXPOSED_THERMAL_PAD" x="27.94" y="2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="NO_CONNECT_PIN5" x="27.94" y="0" length="middle" direction="nc" rot="R180" />
              <pin name="NO_CONNECT_PIN6" x="27.94" y="-2.54" length="middle" direction="nc" rot="R180" />
              <pin name="NO_CONNECT_PIN12" x="27.94" y="-5.08" length="middle" direction="nc" rot="R180" />
              <pin name="NO_CONNECT_PIN13" x="27.94" y="-7.62" length="middle" direction="nc" rot="R180" />
              <text x="-22.86" y="13.97" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-22.86" y="-15.24" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="BENCH_TEST_PAD_SYMBOL">
              <circle x="0" y="0" radius="1.27" width="0.254" layer="94" />
              <pin name="TEST_POINT" x="-5.08" y="0" visible="pin" length="middle" direction="pas" />
              <text x="0" y="1.778" size="1.524" layer="95" align="bottom-center">&gt;NAME</text>
            </symbol>
            <symbol name="ESP32_S3_WROOM_1_N16R8_MCU_SYMBOL">
              <wire x1="-22.86" y1="-27.94" x2="22.86" y2="-27.94" width="0.254" layer="94" />
              <wire x1="22.86" y1="-27.94" x2="22.86" y2="27.94" width="0.254" layer="94" />
              <wire x1="22.86" y1="27.94" x2="-22.86" y2="27.94" width="0.254" layer="94" />
              <wire x1="-22.86" y1="27.94" x2="-22.86" y2="-27.94" width="0.254" layer="94" />
              <pin name="GROUND_PIN1" x="-27.94" y="25.4" length="middle" direction="pwr" rot="R0" />
              <pin name="POWER_3V3_INPUT" x="-27.94" y="22.86" length="middle" direction="pwr" rot="R0" />
              <pin name="CHIP_ENABLE_EN" x="-27.94" y="20.32" length="middle" direction="in" rot="R0" />
              <pin name="GPIO4_AMBIENT_RGB_DATA" x="-27.94" y="17.78" length="middle" direction="io" rot="R0" />
              <pin name="GPIO5_POGO_DOCK_ID_ADC_SENSE" x="-27.94" y="15.24" length="middle" direction="io" rot="R0" />
              <pin name="GPIO6_AUDIO_I2S_BCLK" x="-27.94" y="12.7" length="middle" direction="io" rot="R0" />
              <pin name="GPIO7_AUDIO_I2S_LRCLK" x="-27.94" y="10.16" length="middle" direction="io" rot="R0" />
              <pin name="GPIO15_AUDIO_I2S_DIN" x="-27.94" y="7.62" length="middle" direction="io" rot="R0" />
              <pin name="GPIO16_AUDIO_AMP_SD_MODE" x="-27.94" y="5.08" length="middle" direction="io" rot="R0" />
              <pin name="GPIO17_DISPLAY_VDD_ENABLE" x="-27.94" y="2.54" length="middle" direction="io" rot="R0" />
              <pin name="GPIO18_DISPLAY_EL_ENABLE" x="-27.94" y="0" length="middle" direction="io" rot="R0" />
              <pin name="GPIO8_DISPLAY_RESET_N" x="-27.94" y="-2.54" length="middle" direction="io" rot="R0" />
              <pin name="GPIO19_NATIVE_USB_D_NEGATIVE" x="-27.94" y="-5.08" length="middle" direction="io" rot="R0" />
              <pin name="GPIO20_NATIVE_USB_D_POSITIVE" x="-27.94" y="-7.62" length="middle" direction="io" rot="R0" />
              <pin name="GPIO3_STRAPPING_JTAG" x="-27.94" y="-10.16" length="middle" direction="io" rot="R0" />
              <pin name="GPIO46_STRAPPING_BOOT_LOG" x="-27.94" y="-12.7" length="middle" direction="io" rot="R0" />
              <pin name="GPIO9_DISPLAY_QSPI_DATA3" x="-27.94" y="-15.24" length="middle" direction="io" rot="R0" />
              <pin name="GPIO10_DISPLAY_QSPI_CHIP_SELECT_N" x="-27.94" y="-17.78" length="middle" direction="io" rot="R0" />
              <pin name="GPIO11_DISPLAY_QSPI_DATA0" x="-27.94" y="-20.32" length="middle" direction="io" rot="R0" />
              <pin name="GPIO12_DISPLAY_QSPI_CLOCK" x="-27.94" y="-22.86" length="middle" direction="io" rot="R0" />
              <pin name="GPIO13_DISPLAY_QSPI_DATA1" x="-27.94" y="-25.4" length="middle" direction="io" rot="R0" />
              <pin name="GPIO14_DISPLAY_QSPI_DATA2" x="27.94" y="25.4" length="middle" direction="io" rot="R180" />
              <pin name="GPIO21_DISPLAY_TEARING_EFFECT" x="27.94" y="22.86" length="middle" direction="io" rot="R180" />
              <pin name="GPIO47_SPARE" x="27.94" y="20.32" length="middle" direction="io" rot="R180" />
              <pin name="GPIO48_SPARE" x="27.94" y="17.78" length="middle" direction="io" rot="R180" />
              <pin name="GPIO45_STRAPPING_VDD_SPI" x="27.94" y="15.24" length="middle" direction="io" rot="R180" />
              <pin name="GPIO0_BOOT_MODE_STRAPPING" x="27.94" y="12.7" length="middle" direction="io" rot="R180" />
              <pin name="DO_NOT_CONNECT_OCTAL_PSRAM_IO35" x="27.94" y="10.16" length="middle" direction="nc" rot="R180" />
              <pin name="DO_NOT_CONNECT_OCTAL_PSRAM_IO36" x="27.94" y="7.62" length="middle" direction="nc" rot="R180" />
              <pin name="DO_NOT_CONNECT_OCTAL_PSRAM_IO37" x="27.94" y="5.08" length="middle" direction="nc" rot="R180" />
              <pin name="GPIO38_AUDIO_POWER_ENABLE" x="27.94" y="2.54" length="middle" direction="io" rot="R180" />
              <pin name="GPIO39_JTAG_MTCK" x="27.94" y="0" length="middle" direction="io" rot="R180" />
              <pin name="GPIO40_JTAG_MTDO" x="27.94" y="-2.54" length="middle" direction="io" rot="R180" />
              <pin name="GPIO41_JTAG_MTDI" x="27.94" y="-5.08" length="middle" direction="io" rot="R180" />
              <pin name="GPIO42_JTAG_MTMS" x="27.94" y="-7.62" length="middle" direction="io" rot="R180" />
              <pin name="GPIO44_UART0_RECEIVE_RXD0" x="27.94" y="-10.16" length="middle" direction="io" rot="R180" />
              <pin name="GPIO43_UART0_TRANSMIT_TXD0" x="27.94" y="-12.7" length="middle" direction="io" rot="R180" />
              <pin name="GPIO2_SPARE" x="27.94" y="-15.24" length="middle" direction="io" rot="R180" />
              <pin name="GPIO1_SPARE" x="27.94" y="-17.78" length="middle" direction="io" rot="R180" />
              <pin name="GROUND_PIN40" x="27.94" y="-20.32" length="middle" direction="pwr" rot="R180" />
              <pin name="GROUND_THERMAL_PAD_41" x="27.94" y="-22.86" length="middle" direction="pwr" rot="R180" />
              <text x="-22.86" y="29.21" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-22.86" y="-30.48" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="GCT_USB4105_USB_C_RECEPTACLE_SYMBOL">
              <wire x1="-20.32" y1="-10.16" x2="20.32" y2="-10.16" width="0.254" layer="94" />
              <wire x1="20.32" y1="-10.16" x2="20.32" y2="10.16" width="0.254" layer="94" />
              <wire x1="20.32" y1="10.16" x2="-20.32" y2="10.16" width="0.254" layer="94" />
              <wire x1="-20.32" y1="10.16" x2="-20.32" y2="-10.16" width="0.254" layer="94" />
              <pin name="USB_VBUS_POWER_A4_B9" x="-25.4" y="7.62" length="middle" direction="pwr" rot="R0" />
              <pin name="USB_VBUS_POWER_B4_A9" x="-25.4" y="5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="USB_DATA_POSITIVE_DP1_A6" x="-25.4" y="2.54" length="middle" direction="io" rot="R0" />
              <pin name="USB_DATA_POSITIVE_DP2_B6" x="-25.4" y="0" length="middle" direction="io" rot="R0" />
              <pin name="USB_DATA_NEGATIVE_DN1_A7" x="-25.4" y="-2.54" length="middle" direction="io" rot="R0" />
              <pin name="USB_DATA_NEGATIVE_DN2_B7" x="-25.4" y="-5.08" length="middle" direction="io" rot="R0" />
              <pin name="CONFIG_CHANNEL_CC1_A5" x="25.4" y="7.62" length="middle" direction="io" rot="R180" />
              <pin name="CONFIG_CHANNEL_CC2_B5" x="25.4" y="5.08" length="middle" direction="io" rot="R180" />
              <pin name="SIDEBAND_USE_SBU1_A8" x="25.4" y="2.54" length="middle" direction="nc" rot="R180" />
              <pin name="SIDEBAND_USE_SBU2_B8" x="25.4" y="0" length="middle" direction="nc" rot="R180" />
              <pin name="GROUND_A1_B12" x="25.4" y="-2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="GROUND_B1_A12" x="25.4" y="-5.08" length="middle" direction="pwr" rot="R180" />
              <pin name="CHASSIS_SHIELD_GROUND" x="25.4" y="-7.62" length="middle" direction="pwr" rot="R180" />
              <text x="-20.32" y="11.43" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-20.32" y="-12.7" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="HIROSE_FH35C_45PIN_DISPLAY_ZIF_SYMBOL">
              <wire x1="-25.4" y1="-33.02" x2="25.4" y2="-33.02" width="0.254" layer="94" />
              <wire x1="25.4" y1="-33.02" x2="25.4" y2="33.02" width="0.254" layer="94" />
              <wire x1="25.4" y1="33.02" x2="-25.4" y2="33.02" width="0.254" layer="94" />
              <wire x1="-25.4" y1="33.02" x2="-25.4" y2="-33.02" width="0.254" layer="94" />
              <pin name="PIN01_GROUND" x="-30.48" y="30.48" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN02_GROUND" x="-30.48" y="27.94" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN03_DISPLAY_NEGATIVE_3V6_ELVSS" x="-30.48" y="25.4" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN04_DISPLAY_NEGATIVE_3V6_ELVSS" x="-30.48" y="22.86" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN05_GROUND" x="-30.48" y="20.32" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN06_DISPLAY_POSITIVE_3V6_ELVDD" x="-30.48" y="17.78" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN07_DISPLAY_POSITIVE_3V6_ELVDD" x="-30.48" y="15.24" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN08_GROUND" x="-30.48" y="12.7" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN09_DISPLAY_ANALOG_3V3_VCI" x="-30.48" y="10.16" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN10_GROUND" x="-30.48" y="7.62" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN11_DISPLAY_LOGIC_3V3_VDDIO" x="-30.48" y="5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN12_GROUND" x="-30.48" y="2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN13_SECONDARY_TE1_NC" x="-30.48" y="0" length="middle" direction="nc" rot="R0" />
              <pin name="PIN14_SWIRE_UNUSED" x="-30.48" y="-2.54" length="middle" direction="nc" rot="R0" />
              <pin name="PIN15_DISPLAY_TEARING_EFFECT_TE" x="-30.48" y="-5.08" length="middle" direction="out" rot="R0" />
              <pin name="PIN16_DISPLAY_RESET_ACTIVE_LOW_RESX" x="-30.48" y="-7.62" length="middle" direction="in" rot="R0" />
              <pin name="PIN17_GROUND" x="-30.48" y="-10.16" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN18_DISPLAY_QSPI_DATA0_SDI" x="-30.48" y="-12.7" length="middle" direction="io" rot="R0" />
              <pin name="PIN19_DISPLAY_QSPI_DATA1_DCX" x="-30.48" y="-15.24" length="middle" direction="io" rot="R0" />
              <pin name="PIN20_DISPLAY_QSPI_CLOCK_SCL" x="-30.48" y="-17.78" length="middle" direction="in" rot="R0" />
              <pin name="PIN21_DISPLAY_QSPI_CHIP_SELECT_CSX" x="-30.48" y="-20.32" length="middle" direction="in" rot="R0" />
              <pin name="PIN22_DISPLAY_QSPI_DATA2_D0" x="-30.48" y="-22.86" length="middle" direction="io" rot="R0" />
              <pin name="PIN23_DISPLAY_QSPI_DATA3_D1" x="-30.48" y="-25.4" length="middle" direction="io" rot="R0" />
              <pin name="PIN24_PARALLEL_D2_NC" x="-30.48" y="-27.94" length="middle" direction="nc" rot="R0" />
              <pin name="PIN25_PARALLEL_D3_NC" x="30.48" y="30.48" length="middle" direction="nc" rot="R180" />
              <pin name="PIN26_PARALLEL_D4_NC" x="30.48" y="27.94" length="middle" direction="nc" rot="R180" />
              <pin name="PIN27_PARALLEL_D5_NC" x="30.48" y="25.4" length="middle" direction="nc" rot="R180" />
              <pin name="PIN28_PARALLEL_D6_NC" x="30.48" y="22.86" length="middle" direction="nc" rot="R180" />
              <pin name="PIN29_PARALLEL_D7_NC" x="30.48" y="20.32" length="middle" direction="nc" rot="R180" />
              <pin name="PIN30_GROUND" x="30.48" y="17.78" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN31_INTERFACE_MODE_IM1_HIGH" x="30.48" y="15.24" length="middle" direction="in" rot="R180" />
              <pin name="PIN32_INTERFACE_MODE_IM0_LOW" x="30.48" y="12.7" length="middle" direction="in" rot="R180" />
              <pin name="PIN33_GROUND" x="30.48" y="10.16" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN34_GROUND" x="30.48" y="7.62" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN35_MIPI_D0P_NC" x="30.48" y="5.08" length="middle" direction="nc" rot="R180" />
              <pin name="PIN36_MIPI_D0N_NC" x="30.48" y="2.54" length="middle" direction="nc" rot="R180" />
              <pin name="PIN37_GROUND" x="30.48" y="0" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN38_GROUND" x="30.48" y="-2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN39_MIPI_CLKP_NC" x="30.48" y="-5.08" length="middle" direction="nc" rot="R180" />
              <pin name="PIN40_MIPI_CLKN_NC" x="30.48" y="-7.62" length="middle" direction="nc" rot="R180" />
              <pin name="PIN41_GROUND" x="30.48" y="-10.16" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN42_GROUND" x="30.48" y="-12.7" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN43_FACTORY_OTP_MTP_NC" x="30.48" y="-15.24" length="middle" direction="nc" rot="R180" />
              <pin name="PIN44_GROUND" x="30.48" y="-17.78" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN45_GROUND" x="30.48" y="-20.32" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN46_MECHANICAL_RETENTION_TAB_LEFT" x="30.48" y="-22.86" length="middle" direction="pwr" rot="R180" />
              <pin name="PIN47_MECHANICAL_RETENTION_TAB_RIGHT" x="30.48" y="-25.4" length="middle" direction="pwr" rot="R180" />
              <text x="-25.4" y="34.29" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-25.4" y="-35.56" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="JST_SM02B_GHS_TB_SPEAKER_HEADER_SYMBOL">
              <wire x1="-17.78" y1="-5.08" x2="17.78" y2="-5.08" width="0.254" layer="94" />
              <wire x1="17.78" y1="-5.08" x2="17.78" y2="5.08" width="0.254" layer="94" />
              <wire x1="17.78" y1="5.08" x2="-17.78" y2="5.08" width="0.254" layer="94" />
              <wire x1="-17.78" y1="5.08" x2="-17.78" y2="-5.08" width="0.254" layer="94" />
              <pin name="SPEAKER_POSITIVE_PIN1" x="-22.86" y="2.54" length="middle" direction="pas" rot="R0" />
              <pin name="SPEAKER_NEGATIVE_PIN2" x="-22.86" y="0" length="middle" direction="pas" rot="R0" />
              <pin name="MOUNTING_TAB_LEFT_M1" x="22.86" y="2.54" length="middle" direction="pas" rot="R180" />
              <pin name="MOUNTING_TAB_RIGHT_M2" x="22.86" y="0" length="middle" direction="pas" rot="R180" />
              <text x="-17.78" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-17.78" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="MECHANICAL_MOUNTING_HOLE_SYMBOL">
              <circle x="0" y="0" radius="1.905" width="0.254" layer="94" />
              <circle x="0" y="0" radius="0.889" width="0.254" layer="94" />
              <text x="0" y="2.54" size="1.524" layer="95" align="bottom-center">&gt;NAME</text>
            </symbol>
            <symbol name="MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB_SYMBOL">
              <wire x1="-22.86" y1="-27.94" x2="22.86" y2="-27.94" width="0.254" layer="94" />
              <wire x1="22.86" y1="-27.94" x2="22.86" y2="27.94" width="0.254" layer="94" />
              <wire x1="22.86" y1="27.94" x2="-22.86" y2="27.94" width="0.254" layer="94" />
              <wire x1="-22.86" y1="27.94" x2="-22.86" y2="-27.94" width="0.254" layer="94" />
              <pin name="USB_UPSTREAM_D_NEGATIVE_USBDM_UP" x="-27.94" y="25.4" length="middle" direction="io" rot="R0" />
              <pin name="USB_UPSTREAM_D_POSITIVE_USBDP_UP" x="-27.94" y="22.86" length="middle" direction="io" rot="R0" />
              <pin name="USB_UPSTREAM_VBUS_DETECT" x="-27.94" y="20.32" length="middle" direction="in" rot="R0" />
              <pin name="CRYSTAL_24MHZ_INPUT_XTALIN" x="-27.94" y="17.78" length="middle" direction="in" rot="R0" />
              <pin name="CRYSTAL_24MHZ_OUTPUT_XTALOUT" x="-27.94" y="15.24" length="middle" direction="out" rot="R0" />
              <pin name="HUB_RESET_ACTIVE_LOW_RESET_N" x="-27.94" y="12.7" length="middle" direction="in" rot="R0" />
              <pin name="TRANSCEIVER_BIAS_RESISTOR_RBIAS" x="-27.94" y="10.16" length="middle" direction="pas" rot="R0" />
              <pin name="CORE_REGULATOR_FILTER_CRFILT" x="-27.94" y="7.62" length="middle" direction="pas" rot="R0" />
              <pin name="PLL_REGULATOR_FILTER_PLLFILT" x="-27.94" y="5.08" length="middle" direction="pas" rot="R0" />
              <pin name="STRAP_SDA_NON_REMOVABLE_1" x="-27.94" y="2.54" length="middle" direction="io" rot="R0" />
              <pin name="STRAP_SCL_CONFIG_SELECT_0" x="-27.94" y="0" length="middle" direction="io" rot="R0" />
              <pin name="STRAP_HS_IND_CONFIG_SELECT_1" x="-27.94" y="-2.54" length="middle" direction="io" rot="R0" />
              <pin name="STRAP_SUSP_IND_NON_REMOVABLE_0" x="-27.94" y="-5.08" length="middle" direction="io" rot="R0" />
              <pin name="FACTORY_TEST_TIE_TO_GROUND" x="-27.94" y="-7.62" length="middle" direction="in" rot="R0" />
              <pin name="ANALOG_POWER_3V3_VDDA33_P5" x="-27.94" y="-10.16" length="middle" direction="pwr" rot="R0" />
              <pin name="ANALOG_POWER_3V3_VDDA33_P10" x="-27.94" y="-12.7" length="middle" direction="pwr" rot="R0" />
              <pin name="ANALOG_POWER_3V3_VDDA33_P29" x="-27.94" y="-15.24" length="middle" direction="pwr" rot="R0" />
              <pin name="ANALOG_POWER_3V3_VDDA33_P36" x="-27.94" y="-17.78" length="middle" direction="pwr" rot="R0" />
              <pin name="DIGITAL_POWER_3V3_VDD33_P15" x="-27.94" y="-20.32" length="middle" direction="pwr" rot="R0" />
              <pin name="DIGITAL_POWER_3V3_VDD33_P23" x="-27.94" y="-22.86" length="middle" direction="pwr" rot="R0" />
              <pin name="PORT1_DOWNSTREAM_D_NEGATIVE" x="27.94" y="25.4" length="middle" direction="io" rot="R180" />
              <pin name="PORT1_DOWNSTREAM_D_POSITIVE" x="27.94" y="22.86" length="middle" direction="io" rot="R180" />
              <pin name="PORT1_POWER_ENABLE_PRTPWR1" x="27.94" y="20.32" length="middle" direction="out" rot="R180" />
              <pin name="PORT1_OVERCURRENT_SENSE_OCS_N1" x="27.94" y="17.78" length="middle" direction="in" rot="R180" />
              <pin name="PORT2_DOWNSTREAM_D_NEGATIVE" x="27.94" y="15.24" length="middle" direction="io" rot="R180" />
              <pin name="PORT2_DOWNSTREAM_D_POSITIVE" x="27.94" y="12.7" length="middle" direction="io" rot="R180" />
              <pin name="PORT2_POWER_ENABLE_PRTPWR2" x="27.94" y="10.16" length="middle" direction="out" rot="R180" />
              <pin name="PORT2_OVERCURRENT_SENSE_OCS_N2" x="27.94" y="7.62" length="middle" direction="in" rot="R180" />
              <pin name="PORT3_DOWNSTREAM_D_NEGATIVE" x="27.94" y="5.08" length="middle" direction="io" rot="R180" />
              <pin name="PORT3_DOWNSTREAM_D_POSITIVE" x="27.94" y="2.54" length="middle" direction="io" rot="R180" />
              <pin name="PORT3_POWER_ENABLE_PRTPWR3" x="27.94" y="0" length="middle" direction="out" rot="R180" />
              <pin name="PORT3_OVERCURRENT_SENSE_OCS_N3" x="27.94" y="-2.54" length="middle" direction="in" rot="R180" />
              <pin name="PORT4_DOWNSTREAM_D_NEGATIVE" x="27.94" y="-5.08" length="middle" direction="io" rot="R180" />
              <pin name="PORT4_DOWNSTREAM_D_POSITIVE" x="27.94" y="-7.62" length="middle" direction="io" rot="R180" />
              <pin name="PORT4_POWER_ENABLE_PRTPWR4" x="27.94" y="-10.16" length="middle" direction="out" rot="R180" />
              <pin name="PORT4_OVERCURRENT_SENSE_OCS_N4" x="27.94" y="-12.7" length="middle" direction="in" rot="R180" />
              <pin name="GROUND_EXPOSED_THERMAL_PAD" x="27.94" y="-15.24" length="middle" direction="pwr" rot="R180" />
              <text x="-22.86" y="29.21" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-22.86" y="-30.48" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="MILL_MAX_829_5PIN_SPRING_POGO_HEADER_SYMBOL">
              <wire x1="-17.78" y1="-7.62" x2="17.78" y2="-7.62" width="0.254" layer="94" />
              <wire x1="17.78" y1="-7.62" x2="17.78" y2="7.62" width="0.254" layer="94" />
              <wire x1="17.78" y1="7.62" x2="-17.78" y2="7.62" width="0.254" layer="94" />
              <wire x1="-17.78" y1="7.62" x2="-17.78" y2="-7.62" width="0.254" layer="94" />
              <pin name="PIN1_POWER_5V_VBUS" x="-22.86" y="5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN2_USB_D_MINUS" x="-22.86" y="2.54" length="middle" direction="io" rot="R0" />
              <pin name="PIN3_USB_D_PLUS" x="-22.86" y="0" length="middle" direction="io" rot="R0" />
              <pin name="PIN4_GROUND" x="-22.86" y="-2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="PIN5_POGO_DOCK_ID" x="-22.86" y="-5.08" length="middle" direction="io" rot="R0" />
              <text x="-17.78" y="8.89" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-17.78" y="-10.16" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="ONSEMI_MMBT3904_NPN_TRANSISTOR_SYMBOL">
              <wire x1="-12.7" y1="-5.08" x2="12.7" y2="-5.08" width="0.254" layer="94" />
              <wire x1="12.7" y1="-5.08" x2="12.7" y2="5.08" width="0.254" layer="94" />
              <wire x1="12.7" y1="5.08" x2="-12.7" y2="5.08" width="0.254" layer="94" />
              <wire x1="-12.7" y1="5.08" x2="-12.7" y2="-5.08" width="0.254" layer="94" />
              <pin name="BASE" x="-17.78" y="2.54" length="middle" direction="in" rot="R0" />
              <pin name="COLLECTOR" x="17.78" y="2.54" length="middle" direction="pas" rot="R180" />
              <pin name="EMITTER" x="17.78" y="0" length="middle" direction="pas" rot="R180" />
              <text x="-12.7" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-12.7" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED_SYMBOL">
              <wire x1="-17.78" y1="-5.08" x2="17.78" y2="-5.08" width="0.254" layer="94" />
              <wire x1="17.78" y1="-5.08" x2="17.78" y2="5.08" width="0.254" layer="94" />
              <wire x1="17.78" y1="5.08" x2="-17.78" y2="5.08" width="0.254" layer="94" />
              <wire x1="-17.78" y1="5.08" x2="-17.78" y2="-5.08" width="0.254" layer="94" />
              <pin name="POWER_5V_VDD" x="-22.86" y="2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="DATA_INPUT_DIN" x="-22.86" y="0" length="middle" direction="in" rot="R0" />
              <pin name="DATA_OUTPUT_DOUT" x="22.86" y="2.54" length="middle" direction="out" rot="R180" />
              <pin name="GROUND_CHAMFER_PIN3" x="22.86" y="0" length="middle" direction="pwr" rot="R180" />
              <text x="-17.78" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-17.78" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="OPTICAL_FIDUCIAL_SYMBOL">
              <circle x="0" y="0" radius="1.27" width="0.254" layer="94" />
              <wire x1="-1.905" y1="0" x2="1.905" y2="0" width="0.1524" layer="94" />
              <wire x1="0" y1="-1.905" x2="0" y2="1.905" width="0.1524" layer="94" />
              <text x="0" y="2.286" size="1.524" layer="95" align="bottom-center">&gt;NAME</text>
            </symbol>
            <symbol name="PASSIVE_CAPACITOR_SYMBOL">
              <wire x1="-0.635" y1="-1.778" x2="-0.635" y2="1.778" width="0.254" layer="94" />
              <wire x1="0.635" y1="-1.778" x2="0.635" y2="1.778" width="0.254" layer="94" />
              <wire x1="-2.54" y1="0" x2="-0.635" y2="0" width="0.254" layer="94" />
              <wire x1="0.635" y1="0" x2="2.54" y2="0" width="0.254" layer="94" />
              <pin name="TERMINAL_1" x="-5.08" y="0" visible="off" length="short" direction="pas" />
              <pin name="TERMINAL_2" x="5.08" y="0" visible="off" length="short" direction="pas" rot="R180" />
              <text x="-2.54" y="2.286" size="1.524" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-2.54" y="-3.556" size="1.524" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="PASSIVE_RESISTOR_SYMBOL">
              <wire x1="-2.54" y1="-0.889" x2="2.54" y2="-0.889" width="0.254" layer="94" />
              <wire x1="2.54" y1="-0.889" x2="2.54" y2="0.889" width="0.254" layer="94" />
              <wire x1="2.54" y1="0.889" x2="-2.54" y2="0.889" width="0.254" layer="94" />
              <wire x1="-2.54" y1="0.889" x2="-2.54" y2="-0.889" width="0.254" layer="94" />
              <pin name="TERMINAL_1" x="-5.08" y="0" visible="off" length="short" direction="pas" />
              <pin name="TERMINAL_2" x="5.08" y="0" visible="off" length="short" direction="pas" rot="R180" />
              <text x="-2.54" y="1.524" size="1.524" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-2.54" y="-2.794" size="1.524" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="SHIELDED_POWER_INDUCTOR_SYMBOL">
              <wire x1="-2.54" y1="0" x2="-1.27" y2="0" width="0.254" layer="94" curve="-180" />
              <wire x1="-1.27" y1="0" x2="0" y2="0" width="0.254" layer="94" curve="-180" />
              <wire x1="0" y1="0" x2="1.27" y2="0" width="0.254" layer="94" curve="-180" />
              <wire x1="1.27" y1="0" x2="2.54" y2="0" width="0.254" layer="94" curve="-180" />
              <wire x1="-2.54" y1="1.27" x2="2.54" y2="1.27" width="0.254" layer="94" />
              <pin name="WINDING_1" x="-5.08" y="0" visible="off" length="short" direction="pas" />
              <pin name="WINDING_2" x="5.08" y="0" visible="off" length="short" direction="pas" rot="R180" />
              <text x="-2.54" y="1.778" size="1.524" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-2.54" y="-2.54" size="1.524" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE_SYMBOL">
              <wire x1="-22.86" y1="-17.78" x2="22.86" y2="-17.78" width="0.254" layer="94" />
              <wire x1="22.86" y1="-17.78" x2="22.86" y2="17.78" width="0.254" layer="94" />
              <wire x1="22.86" y1="17.78" x2="-22.86" y2="17.78" width="0.254" layer="94" />
              <wire x1="-22.86" y1="17.78" x2="-22.86" y2="-17.78" width="0.254" layer="94" />
              <pin name="USB_DATA_POSITIVE_DP" x="-27.94" y="15.24" length="middle" direction="io" rot="R0" />
              <pin name="USB_DATA_NEGATIVE_DN" x="-27.94" y="12.7" length="middle" direction="io" rot="R0" />
              <pin name="USB_VBUS_SENSE_DIVIDER_INPUT" x="-27.94" y="10.16" length="middle" direction="in" rot="R0" />
              <pin name="REGULATOR_INPUT_VREGIN" x="-27.94" y="7.62" length="middle" direction="pwr" rot="R0" />
              <pin name="DIGITAL_SUPPLY_VDD" x="-27.94" y="5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="IO_SUPPLY_VIO" x="-27.94" y="2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="RESET_ACTIVE_LOW_RSTB" x="-27.94" y="0" length="middle" direction="in" rot="R0" />
              <pin name="GROUND_PIN2" x="-27.94" y="-2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="GROUND_EXPOSED_THERMAL_PAD" x="-27.94" y="-5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="NO_CONNECT_PIN10" x="-27.94" y="-7.62" length="middle" direction="nc" rot="R0" />
              <pin name="NO_CONNECT_PIN16" x="-27.94" y="-10.16" length="middle" direction="nc" rot="R0" />
              <pin name="USB_SUSPEND_ACTIVE_LOW_OUTPUT" x="-27.94" y="-12.7" length="middle" direction="out" rot="R0" />
              <pin name="USB_SUSPEND_OUTPUT" x="-27.94" y="-15.24" length="middle" direction="out" rot="R0" />
              <pin name="UART_TRANSMIT_TXD" x="27.94" y="15.24" length="middle" direction="out" rot="R180" />
              <pin name="UART_RECEIVE_RXD" x="27.94" y="12.7" length="middle" direction="in" rot="R180" />
              <pin name="UART_REQUEST_TO_SEND_RTS" x="27.94" y="10.16" length="middle" direction="out" rot="R180" />
              <pin name="UART_DATA_TERMINAL_READY_DTR" x="27.94" y="7.62" length="middle" direction="out" rot="R180" />
              <pin name="UART_CLEAR_TO_SEND_CTS" x="27.94" y="5.08" length="middle" direction="in" rot="R180" />
              <pin name="UART_DATA_SET_READY_DSR" x="27.94" y="2.54" length="middle" direction="in" rot="R180" />
              <pin name="UART_DATA_CARRIER_DETECT_DCD" x="27.94" y="0" length="middle" direction="in" rot="R180" />
              <pin name="UART_RING_INDICATOR_RI_CLK" x="27.94" y="-2.54" length="middle" direction="io" rot="R180" />
              <pin name="GPIO0_TRANSMIT_TOGGLE" x="27.94" y="-5.08" length="middle" direction="io" rot="R180" />
              <pin name="GPIO1_RECEIVE_TOGGLE" x="27.94" y="-7.62" length="middle" direction="io" rot="R180" />
              <pin name="GPIO2_RS485_CONTROL" x="27.94" y="-10.16" length="middle" direction="io" rot="R180" />
              <pin name="GPIO3_WAKEUP" x="27.94" y="-12.7" length="middle" direction="io" rot="R180" />
              <text x="-22.86" y="19.05" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-22.86" y="-20.32" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="ST_USBLC6_2SC6_USB2_ESD_PROTECTION_SYMBOL">
              <wire x1="-20.32" y1="-5.08" x2="20.32" y2="-5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="-5.08" x2="20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="5.08" x2="-20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="-20.32" y1="5.08" x2="-20.32" y2="-5.08" width="0.254" layer="94" />
              <pin name="DATA_LINE_1_CONNECTOR_SIDE" x="-25.4" y="2.54" length="middle" direction="io" rot="R0" />
              <pin name="GROUND" x="-25.4" y="0" length="middle" direction="pwr" rot="R0" />
              <pin name="DATA_LINE_2_CONNECTOR_SIDE" x="-25.4" y="-2.54" length="middle" direction="io" rot="R0" />
              <pin name="DATA_LINE_1_CONTROLLER_SIDE" x="25.4" y="2.54" length="middle" direction="io" rot="R180" />
              <pin name="VBUS_CLAMP_RAIL" x="25.4" y="0" length="middle" direction="pwr" rot="R180" />
              <pin name="DATA_LINE_2_CONTROLLER_SIDE" x="25.4" y="-2.54" length="middle" direction="io" rot="R180" />
              <text x="-20.32" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-20.32" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="SUPPLY_AUDIO_AMPLIFIER_5V_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="AUDIO_AMPLIFIER_5V" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">AUDIO_AMPLIFIER_5V</text>
            </symbol>
            <symbol name="SUPPLY_DISPLAY_LOGIC_3V3_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="DISPLAY_LOGIC_3V3" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">DISPLAY_LOGIC_3V3</text>
            </symbol>
            <symbol name="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="DISPLAY_NEGATIVE_3V6_ELVSS" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">DISPLAY_NEGATIVE_3V6_ELVSS</text>
            </symbol>
            <symbol name="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="DISPLAY_POSITIVE_3V6_ELVDD" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">DISPLAY_POSITIVE_3V6_ELVDD</text>
            </symbol>
            <symbol name="SUPPLY_GROUND_GND_SYMBOL">
              <wire x1="-1.905" y1="-2.54" x2="1.905" y2="-2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="-3.175" x2="1.27" y2="-3.175" width="0.254" layer="94" />
              <wire x1="-0.635" y1="-3.81" x2="0.635" y2="-3.81" width="0.254" layer="94" />
              <pin name="GND" x="0" y="0" visible="off" length="short" direction="sup" rot="R270" />
              <text x="0" y="-5.08" size="1.524" layer="96" align="top-center">GND</text>
            </symbol>
            <symbol name="SUPPLY_POGO_DOCK_PORT4_5V_VBUS_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="POGO_DOCK_PORT4_5V_VBUS" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">POGO_DOCK_PORT4_5V_VBUS</text>
            </symbol>
            <symbol name="SUPPLY_SYSTEM_3V3_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="SYSTEM_3V3" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">SYSTEM_3V3</text>
            </symbol>
            <symbol name="SUPPLY_USB_HOST_5V_VBUS_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="USB_HOST_5V_VBUS" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">USB_HOST_5V_VBUS</text>
            </symbol>
            <symbol name="SUPPLY_USB_PORT1_5V_VBUS_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="USB_PORT1_5V_VBUS" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">USB_PORT1_5V_VBUS</text>
            </symbol>
            <symbol name="TI_LM27762_BIPOLAR_AMOLED_PMIC_SYMBOL">
              <wire x1="-22.86" y1="-10.16" x2="22.86" y2="-10.16" width="0.254" layer="94" />
              <wire x1="22.86" y1="-10.16" x2="22.86" y2="10.16" width="0.254" layer="94" />
              <wire x1="22.86" y1="10.16" x2="-22.86" y2="10.16" width="0.254" layer="94" />
              <wire x1="-22.86" y1="10.16" x2="-22.86" y2="-10.16" width="0.254" layer="94" />
              <pin name="POWER_INPUT_5V_VIN" x="-27.94" y="7.62" length="middle" direction="pwr" rot="R0" />
              <pin name="POSITIVE_LDO_ENABLE_EN_POS" x="-27.94" y="5.08" length="middle" direction="in" rot="R0" />
              <pin name="NEGATIVE_LDO_ENABLE_EN_NEG" x="-27.94" y="2.54" length="middle" direction="in" rot="R0" />
              <pin name="FLYING_CAPACITOR_POSITIVE_C1P" x="-27.94" y="0" length="middle" direction="pas" rot="R0" />
              <pin name="FLYING_CAPACITOR_NEGATIVE_C1N" x="-27.94" y="-2.54" length="middle" direction="pas" rot="R0" />
              <pin name="GROUND_PIN4" x="-27.94" y="-5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="GROUND_EXPOSED_THERMAL_PAD" x="-27.94" y="-7.62" length="middle" direction="pwr" rot="R0" />
              <pin name="POSITIVE_REGULATED_OUTPUT_ELVDD" x="27.94" y="7.62" length="middle" direction="pwr" rot="R180" />
              <pin name="POSITIVE_FEEDBACK_INPUT_FB_POS" x="27.94" y="5.08" length="middle" direction="in" rot="R180" />
              <pin name="NEGATIVE_REGULATED_OUTPUT_ELVSS" x="27.94" y="2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="NEGATIVE_FEEDBACK_INPUT_FB_NEG" x="27.94" y="0" length="middle" direction="in" rot="R180" />
              <pin name="CHARGE_PUMP_RESERVOIR_CP" x="27.94" y="-2.54" length="middle" direction="pas" rot="R180" />
              <pin name="POWER_GOOD_OPEN_DRAIN_PGOOD" x="27.94" y="-5.08" length="middle" direction="oc" rot="R180" />
              <text x="-22.86" y="11.43" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-22.86" y="-12.7" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER_SYMBOL">
              <wire x1="-20.32" y1="-5.08" x2="20.32" y2="-5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="-5.08" x2="20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="5.08" x2="-20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="-20.32" y1="5.08" x2="-20.32" y2="-5.08" width="0.254" layer="94" />
              <pin name="LOGIC_INPUT_3V3_A" x="-25.4" y="2.54" length="middle" direction="in" rot="R0" />
              <pin name="NO_CONNECT_PIN1" x="-25.4" y="0" length="middle" direction="nc" rot="R0" />
              <pin name="GROUND" x="-25.4" y="-2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="SUPPLY_VOLTAGE_5V_VCC" x="25.4" y="2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="LEVEL_SHIFTED_OUTPUT_5V_Y" x="25.4" y="0" length="middle" direction="out" rot="R180" />
              <text x="-20.32" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-20.32" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH_SYMBOL">
              <wire x1="-20.32" y1="-5.08" x2="20.32" y2="-5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="-5.08" x2="20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="5.08" x2="-20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="-20.32" y1="5.08" x2="-20.32" y2="-5.08" width="0.254" layer="94" />
              <pin name="POWER_INPUT_IN" x="-25.4" y="2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="ENABLE_ACTIVE_HIGH" x="-25.4" y="0" length="middle" direction="in" rot="R0" />
              <pin name="GROUND" x="-25.4" y="-2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="POWER_OUTPUT_OUT" x="25.4" y="2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="OVERCURRENT_FAULT_N" x="25.4" y="0" length="middle" direction="oc" rot="R180" />
              <pin name="CURRENT_LIMIT_SET_ILIM" x="25.4" y="-2.54" length="middle" direction="pas" rot="R180" />
              <text x="-20.32" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-20.32" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR_SYMBOL">
              <wire x1="-20.32" y1="-5.08" x2="20.32" y2="-5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="-5.08" x2="20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="5.08" x2="-20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="-20.32" y1="5.08" x2="-20.32" y2="-5.08" width="0.254" layer="94" />
              <pin name="POWER_INPUT_5V_VIN" x="-25.4" y="2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="ENABLE_ACTIVE_HIGH_EN" x="-25.4" y="0" length="middle" direction="in" rot="R0" />
              <pin name="GROUND" x="-25.4" y="-2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="SWITCH_NODE_OUTPUT_SW" x="25.4" y="2.54" length="middle" direction="out" rot="R180" />
              <pin name="BOOTSTRAP_GATE_DRIVE_VBST" x="25.4" y="0" length="middle" direction="pas" rot="R180" />
              <pin name="OUTPUT_VOLTAGE_FEEDBACK_VFB" x="25.4" y="-2.54" length="middle" direction="in" rot="R180" />
              <text x="-20.32" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-20.32" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="TI_TPS7A2033_LOW_NOISE_3V3_LDO_SYMBOL">
              <wire x1="-20.32" y1="-5.08" x2="20.32" y2="-5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="-5.08" x2="20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="20.32" y1="5.08" x2="-20.32" y2="5.08" width="0.254" layer="94" />
              <wire x1="-20.32" y1="5.08" x2="-20.32" y2="-5.08" width="0.254" layer="94" />
              <pin name="POWER_INPUT_IN" x="-25.4" y="2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="ENABLE_ACTIVE_HIGH_EN" x="-25.4" y="0" length="middle" direction="in" rot="R0" />
              <pin name="GROUND" x="-25.4" y="-2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="REGULATED_3V3_OUTPUT_OUT" x="25.4" y="2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="NO_CONNECT_PIN4" x="25.4" y="0" length="middle" direction="nc" rot="R180" />
              <text x="-20.32" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-20.32" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
          </symbols>
          <devicesets>
            <deviceset name="ABRACON_ABM8_24MHZ_CRYSTAL" prefix="Y" uservalue="no">
              <description>Abracon ABM8-24.000MHZ-B2-T 24.000 MHz Crystal (±20 ppm, 18 pF CL, SMD-3225 4-pad) for USB2514B (pair w/ 2x 27 pF C0G load caps).</description>
              <gates>
                <gate name="G$1" symbol="ABRACON_ABM8_24MHZ_CRYSTAL_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="CRYSTAL_SMD_3225_4PAD_ABM8">
                  <connects>
                    <connect gate="G$1" pin="CRYSTAL_TERMINAL_1_XTAL1" pad="1" />
                    <connect gate="G$1" pin="CRYSTAL_TERMINAL_2_XTAL2" pad="3" />
                    <connect gate="G$1" pin="CASE_SHIELD_GROUND_PIN2" pad="2" />
                    <connect gate="G$1" pin="CASE_SHIELD_GROUND_PIN4" pad="4" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Abracon LLC" constant="no" />
                      <attribute name="MPN" value="ABM8-24.000MHZ-B2-T" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="535-9127-1-ND / 815-ABM8-24-B2-T" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="NDK NX3225SA-24.000M-STD-CSR-1" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/abracon-abm8.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER" prefix="U" uservalue="no">
              <description>Analog Devices MAX98357AETE+T Filterless I2S Class-D Audio Amplifier (TQFN-16 Outline 21-0136 T1633-4, 1.10x1.10 mm EPAD, Tape &amp; Reel). 0R R_GAIN-&gt;VDD = 6 dB.</description>
              <gates>
                <gate name="G$1" symbol="ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="TQFN16_3X3MM_0P50MM_EPAD1P1">
                  <connects>
                    <connect gate="G$1" pin="I2S_SERIAL_DATA_INPUT_DIN" pad="1" />
                    <connect gate="G$1" pin="I2S_BIT_CLOCK_BCLK" pad="16" />
                    <connect gate="G$1" pin="I2S_LEFT_RIGHT_CLOCK_LRCLK" pad="14" />
                    <connect gate="G$1" pin="SHUTDOWN_AND_CHANNEL_SD_MODE" pad="4" />
                    <connect gate="G$1" pin="GAIN_AND_TDM_SLOT_SELECT" pad="2" />
                    <connect gate="G$1" pin="POWER_SUPPLY_5V_VDD_P7" pad="7" />
                    <connect gate="G$1" pin="POWER_SUPPLY_5V_VDD_P8" pad="8" />
                    <connect gate="G$1" pin="GROUND_PIN3" pad="3" />
                    <connect gate="G$1" pin="GROUND_PIN11" pad="11" />
                    <connect gate="G$1" pin="SPEAKER_CLASS_D_OUTPUT_POSITIVE" pad="9" />
                    <connect gate="G$1" pin="SPEAKER_CLASS_D_OUTPUT_NEGATIVE" pad="10" />
                    <connect gate="G$1" pin="GROUND_PIN15" pad="15" />
                    <connect gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" pad="17" />
                    <connect gate="G$1" pin="NO_CONNECT_PIN5" pad="5" />
                    <connect gate="G$1" pin="NO_CONNECT_PIN6" pad="6" />
                    <connect gate="G$1" pin="NO_CONNECT_PIN12" pad="12" />
                    <connect gate="G$1" pin="NO_CONNECT_PIN13" pad="13" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Analog Devices" constant="no" />
                      <attribute name="MPN" value="MAX98357AETE+T" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="MAX98357AETE+TCT-ND / 700-MAX98357AETE+T" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="None (NOT tray suffix +)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/adi-max98357a.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="BENCH_RECOVERY_TEST_PAD_DNP" prefix="TP" uservalue="yes">
              <description>Unpopulated Ø1.60 mm ENIG bench recovery/SWD pad (place on &gt;=2.54 mm pitch; Terminal GND/EN/GPIO0; Pad GND/BOOTSEL/RUN/SWCLK/SWDIO).</description>
              <gates>
                <gate name="G$1" symbol="BENCH_TEST_PAD_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="TEST_PAD_ENIG_1P6MM_DNP">
                  <connects>
                    <connect gate="G$1" pin="TEST_POINT" pad="1" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="PCB Feature" constant="no" />
                      <attribute name="MPN" value="DNP_ENIG_TEST_PAD_1P6MM" constant="no" />
                      <attribute name="SUPPLIER" value="PCBWay" constant="no" />
                      <attribute name="SUPPLIER_PN" value="DNP" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="None" constant="no" />
                      <attribute name="DATASHEET" value="docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="CAPACITOR_0603_100NF" prefix="C" uservalue="no">
              <description>100 nF 25V X7R ±10% 0603 — SHARED: Universal IC HF decoupling, 13x SK6812MINI-E, TPS562201 VBST, 5x USBLC6-2SC6, MAX98357A VDD, FPC rails.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_CAPACITOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Murata" constant="no" />
                      <attribute name="MPN" value="GRM188R71E104KA01D" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-1524-1-ND / C1591" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10B104KA8NNNC" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM188" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="CAPACITOR_0603_10UF" prefix="C" uservalue="no">
              <description>10 µF 10V X5R ±10% 0603 — SHARED: Terminal ESP32 3V3, VBUS_P4, OLED ELVDD/ELVSS/VDD3V3; Pad TPS2116 VIN1/VIN2 (&lt;=10 uF inrush) &amp; 3V3_SYS bulk.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_CAPACITOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Murata" constant="no" />
                      <attribute name="MPN" value="GRM188R61A106ME69D" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-10476-1-ND / C19702" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10A106MP8NNNC" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM188" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="CAPACITOR_0603_1UF" prefix="C" uservalue="no">
              <description>1.0 µF 25V X7R ±10% 0603 — SHARED: Terminal USB2514B CRFILT/PLLFILT/RESET_N, ESP32 EN, CP2102N, LM27762 C_FLY, TPS7A2033 IN; Pad RP2040 VREG_VIN/VOUT, TPS7A2033 IN, Flash VCC.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_CAPACITOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Murata" constant="no" />
                      <attribute name="MPN" value="GRM188R71E105KA12D" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-10474-1-ND / C15849" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10B105KA8NNNC" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM188" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="CAPACITOR_0603_27PF" prefix="C" uservalue="no">
              <description>27 pF 50V C0G/NP0 ±5% 0603 — Terminal: Crystal load caps for USB2514B Abracon ABM8-24.000MHZ-B2-T (24 MHz, CL=18 pF; C1=C2=2*18-8.5≈27 pF per DS00001692E p.44 Fig 7-2).</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_CAPACITOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Murata" constant="no" />
                      <attribute name="MPN" value="GRM1885C1H270JA01D" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-1410-1-ND / C1653" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10C270JB8NNNC" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM188" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="CAPACITOR_0603_2UF2" prefix="C" uservalue="no">
              <description>2.2 µF 16V X7R ±10% 0603 — SHARED: Terminal LM27762 VIN &amp; CP negative reservoir; Pad TPS7A2033 3.3V output.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_CAPACITOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Murata" constant="no" />
                      <attribute name="MPN" value="GRM188R71C225KE15D" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-10475-1-ND / C23630" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10B225KO8NNNC" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM188" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="CAPACITOR_0603_4UF7" prefix="C" uservalue="no">
              <description>4.7 µF 10V X5R ±10% 0603 — Terminal: TPS562201 VIN (keeps unswitched 5V_VBUS strictly 9.2 uF &lt;= 10 uF USB 2.0 spec) + USB2514B VDD33 bulk.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_CAPACITOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Murata" constant="no" />
                      <attribute name="MPN" value="GRM188R61A475KA73D" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-5523-1-ND / C19666" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10A475KP8NNNC" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM188" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="CAPACITOR_0805_22UF" prefix="C" uservalue="no">
              <description>22 µF 10V X5R ±20% 0805 — SHARED (ADR-0011): Terminal 2x 22 uF MAX98357A audio rail behind 3rd TPS2553 + 2x TPS562201 3V3_SYS + 1x VBUS_P1; Pad 1x TPS2116 5V_SYS switchover holdup.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_CAPACITOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0805_METRIC_2012">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Murata" constant="no" />
                      <attribute name="MPN" value="GRM21BR61A226ME51L" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-10483-1-ND / C45783" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL21A226MPQNNNE" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM21B" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="ESP32_S3_WROOM_1_N16R8_MCU" prefix="U" uservalue="no">
              <description>Espressif ESP32-S3-WROOM-1-N16R8 (16 MB Flash, 8 MB Octal PSRAM). GPIO35-37 strictly NC.</description>
              <gates>
                <gate name="G$1" symbol="ESP32_S3_WROOM_1_N16R8_MCU_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="ESP32_S3_WROOM_1_MODULE_41PIN">
                  <connects>
                    <connect gate="G$1" pin="GROUND_PIN1" pad="1" />
                    <connect gate="G$1" pin="POWER_3V3_INPUT" pad="2" />
                    <connect gate="G$1" pin="CHIP_ENABLE_EN" pad="3" />
                    <connect gate="G$1" pin="GPIO4_AMBIENT_RGB_DATA" pad="4" />
                    <connect gate="G$1" pin="GPIO5_POGO_DOCK_ID_ADC_SENSE" pad="5" />
                    <connect gate="G$1" pin="GPIO6_AUDIO_I2S_BCLK" pad="6" />
                    <connect gate="G$1" pin="GPIO7_AUDIO_I2S_LRCLK" pad="7" />
                    <connect gate="G$1" pin="GPIO15_AUDIO_I2S_DIN" pad="8" />
                    <connect gate="G$1" pin="GPIO16_AUDIO_AMP_SD_MODE" pad="9" />
                    <connect gate="G$1" pin="GPIO17_DISPLAY_VDD_ENABLE" pad="10" />
                    <connect gate="G$1" pin="GPIO18_DISPLAY_EL_ENABLE" pad="11" />
                    <connect gate="G$1" pin="GPIO8_DISPLAY_RESET_N" pad="12" />
                    <connect gate="G$1" pin="GPIO19_NATIVE_USB_D_NEGATIVE" pad="13" />
                    <connect gate="G$1" pin="GPIO20_NATIVE_USB_D_POSITIVE" pad="14" />
                    <connect gate="G$1" pin="GPIO3_STRAPPING_JTAG" pad="15" />
                    <connect gate="G$1" pin="GPIO46_STRAPPING_BOOT_LOG" pad="16" />
                    <connect gate="G$1" pin="GPIO9_DISPLAY_QSPI_DATA3" pad="17" />
                    <connect gate="G$1" pin="GPIO10_DISPLAY_QSPI_CHIP_SELECT_N" pad="18" />
                    <connect gate="G$1" pin="GPIO11_DISPLAY_QSPI_DATA0" pad="19" />
                    <connect gate="G$1" pin="GPIO12_DISPLAY_QSPI_CLOCK" pad="20" />
                    <connect gate="G$1" pin="GPIO13_DISPLAY_QSPI_DATA1" pad="21" />
                    <connect gate="G$1" pin="GPIO14_DISPLAY_QSPI_DATA2" pad="22" />
                    <connect gate="G$1" pin="GPIO21_DISPLAY_TEARING_EFFECT" pad="23" />
                    <connect gate="G$1" pin="GPIO47_SPARE" pad="24" />
                    <connect gate="G$1" pin="GPIO48_SPARE" pad="25" />
                    <connect gate="G$1" pin="GPIO45_STRAPPING_VDD_SPI" pad="26" />
                    <connect gate="G$1" pin="GPIO0_BOOT_MODE_STRAPPING" pad="27" />
                    <connect gate="G$1" pin="DO_NOT_CONNECT_OCTAL_PSRAM_IO35" pad="28" />
                    <connect gate="G$1" pin="DO_NOT_CONNECT_OCTAL_PSRAM_IO36" pad="29" />
                    <connect gate="G$1" pin="DO_NOT_CONNECT_OCTAL_PSRAM_IO37" pad="30" />
                    <connect gate="G$1" pin="GPIO38_AUDIO_POWER_ENABLE" pad="31" />
                    <connect gate="G$1" pin="GPIO39_JTAG_MTCK" pad="32" />
                    <connect gate="G$1" pin="GPIO40_JTAG_MTDO" pad="33" />
                    <connect gate="G$1" pin="GPIO41_JTAG_MTDI" pad="34" />
                    <connect gate="G$1" pin="GPIO42_JTAG_MTMS" pad="35" />
                    <connect gate="G$1" pin="GPIO44_UART0_RECEIVE_RXD0" pad="36" />
                    <connect gate="G$1" pin="GPIO43_UART0_TRANSMIT_TXD0" pad="37" />
                    <connect gate="G$1" pin="GPIO2_SPARE" pad="38" />
                    <connect gate="G$1" pin="GPIO1_SPARE" pad="39" />
                    <connect gate="G$1" pin="GROUND_PIN40" pad="40" />
                    <connect gate="G$1" pin="GROUND_THERMAL_PAD_41" pad="EPAD_1 EPAD_2 EPAD_3 EPAD_4 EPAD_5 EPAD_6 EPAD_7 EPAD_8 EPAD_9" route="all" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Espressif Systems" constant="no" />
                      <attribute name="MPN" value="ESP32-S3-WROOM-1-N16R8" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="1965-ESP32-S3-WROOM-1-N16R8CT-ND / C2913202" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="None (do NOT sub WROOM-1U)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/esp32-s3-wroom-1.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="GCT_USB4105_USB_C_RECEPTACLE" prefix="J" uservalue="no">
              <description>GCT USB4105-GF-A 16-Pin USB 2.0 Type-C Receptacle (12 SMD pads + 4 PTH 46 Milling shield slots + 2 NPTH holes).</description>
              <gates>
                <gate name="G$1" symbol="GCT_USB4105_USB_C_RECEPTACLE_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="GCT_USB4105_GF_A_USBC_16PIN">
                  <connects>
                    <connect gate="G$1" pin="USB_VBUS_POWER_A4_B9" pad="A4_B9" />
                    <connect gate="G$1" pin="USB_VBUS_POWER_B4_A9" pad="B4_A9" />
                    <connect gate="G$1" pin="USB_DATA_POSITIVE_DP1_A6" pad="A6" />
                    <connect gate="G$1" pin="USB_DATA_POSITIVE_DP2_B6" pad="B6" />
                    <connect gate="G$1" pin="USB_DATA_NEGATIVE_DN1_A7" pad="A7" />
                    <connect gate="G$1" pin="USB_DATA_NEGATIVE_DN2_B7" pad="B7" />
                    <connect gate="G$1" pin="CONFIG_CHANNEL_CC1_A5" pad="A5" />
                    <connect gate="G$1" pin="CONFIG_CHANNEL_CC2_B5" pad="B5" />
                    <connect gate="G$1" pin="SIDEBAND_USE_SBU1_A8" pad="A8" />
                    <connect gate="G$1" pin="SIDEBAND_USE_SBU2_B8" pad="B8" />
                    <connect gate="G$1" pin="GROUND_A1_B12" pad="A1_B12" />
                    <connect gate="G$1" pin="GROUND_B1_A12" pad="B1_A12" />
                    <connect gate="G$1" pin="CHASSIS_SHIELD_GROUND" pad="SHIELD_1 SHIELD_2 SHIELD_3 SHIELD_4" route="all" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="GCT (Global Connector Technology)" constant="no" />
                      <attribute name="MPN" value="USB4105-GF-A" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="2073-USB4105-GF-ACT-ND / 640-USB4105-GF-A" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="USB4105-GF-A-120" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/gct-usb4105-gf-a.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="HIROSE_FH35C_45PIN_DISPLAY_ZIF" prefix="J" uservalue="no">
              <description>Hirose FH35C-45S-0.3SHW(50) 45-Pin 0.30 mm Staggered AMOLED ZIF FPC Connector (0.10 mm stencil paste). Flagged for #22 Pin-1 dry-fit confirmation.</description>
              <gates>
                <gate name="G$1" symbol="HIROSE_FH35C_45PIN_DISPLAY_ZIF_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="HIROSE_FH35C_45PIN_0P3MM_STAGGERED">
                  <connects>
                    <connect gate="G$1" pin="PIN01_GROUND" pad="1" />
                    <connect gate="G$1" pin="PIN02_GROUND" pad="2" />
                    <connect gate="G$1" pin="PIN03_DISPLAY_NEGATIVE_3V6_ELVSS" pad="3" />
                    <connect gate="G$1" pin="PIN04_DISPLAY_NEGATIVE_3V6_ELVSS" pad="4" />
                    <connect gate="G$1" pin="PIN05_GROUND" pad="5" />
                    <connect gate="G$1" pin="PIN06_DISPLAY_POSITIVE_3V6_ELVDD" pad="6" />
                    <connect gate="G$1" pin="PIN07_DISPLAY_POSITIVE_3V6_ELVDD" pad="7" />
                    <connect gate="G$1" pin="PIN08_GROUND" pad="8" />
                    <connect gate="G$1" pin="PIN09_DISPLAY_ANALOG_3V3_VCI" pad="9" />
                    <connect gate="G$1" pin="PIN10_GROUND" pad="10" />
                    <connect gate="G$1" pin="PIN11_DISPLAY_LOGIC_3V3_VDDIO" pad="11" />
                    <connect gate="G$1" pin="PIN12_GROUND" pad="12" />
                    <connect gate="G$1" pin="PIN13_SECONDARY_TE1_NC" pad="13" />
                    <connect gate="G$1" pin="PIN14_SWIRE_UNUSED" pad="14" />
                    <connect gate="G$1" pin="PIN15_DISPLAY_TEARING_EFFECT_TE" pad="15" />
                    <connect gate="G$1" pin="PIN16_DISPLAY_RESET_ACTIVE_LOW_RESX" pad="16" />
                    <connect gate="G$1" pin="PIN17_GROUND" pad="17" />
                    <connect gate="G$1" pin="PIN18_DISPLAY_QSPI_DATA0_SDI" pad="18" />
                    <connect gate="G$1" pin="PIN19_DISPLAY_QSPI_DATA1_DCX" pad="19" />
                    <connect gate="G$1" pin="PIN20_DISPLAY_QSPI_CLOCK_SCL" pad="20" />
                    <connect gate="G$1" pin="PIN21_DISPLAY_QSPI_CHIP_SELECT_CSX" pad="21" />
                    <connect gate="G$1" pin="PIN22_DISPLAY_QSPI_DATA2_D0" pad="22" />
                    <connect gate="G$1" pin="PIN23_DISPLAY_QSPI_DATA3_D1" pad="23" />
                    <connect gate="G$1" pin="PIN24_PARALLEL_D2_NC" pad="24" />
                    <connect gate="G$1" pin="PIN25_PARALLEL_D3_NC" pad="25" />
                    <connect gate="G$1" pin="PIN26_PARALLEL_D4_NC" pad="26" />
                    <connect gate="G$1" pin="PIN27_PARALLEL_D5_NC" pad="27" />
                    <connect gate="G$1" pin="PIN28_PARALLEL_D6_NC" pad="28" />
                    <connect gate="G$1" pin="PIN29_PARALLEL_D7_NC" pad="29" />
                    <connect gate="G$1" pin="PIN30_GROUND" pad="30" />
                    <connect gate="G$1" pin="PIN31_INTERFACE_MODE_IM1_HIGH" pad="31" />
                    <connect gate="G$1" pin="PIN32_INTERFACE_MODE_IM0_LOW" pad="32" />
                    <connect gate="G$1" pin="PIN33_GROUND" pad="33" />
                    <connect gate="G$1" pin="PIN34_GROUND" pad="34" />
                    <connect gate="G$1" pin="PIN35_MIPI_D0P_NC" pad="35" />
                    <connect gate="G$1" pin="PIN36_MIPI_D0N_NC" pad="36" />
                    <connect gate="G$1" pin="PIN37_GROUND" pad="37" />
                    <connect gate="G$1" pin="PIN38_GROUND" pad="38" />
                    <connect gate="G$1" pin="PIN39_MIPI_CLKP_NC" pad="39" />
                    <connect gate="G$1" pin="PIN40_MIPI_CLKN_NC" pad="40" />
                    <connect gate="G$1" pin="PIN41_GROUND" pad="41" />
                    <connect gate="G$1" pin="PIN42_GROUND" pad="42" />
                    <connect gate="G$1" pin="PIN43_FACTORY_OTP_MTP_NC" pad="43" />
                    <connect gate="G$1" pin="PIN44_GROUND" pad="44" />
                    <connect gate="G$1" pin="PIN45_GROUND" pad="45" />
                    <connect gate="G$1" pin="PIN46_MECHANICAL_RETENTION_TAB_LEFT" pad="46" />
                    <connect gate="G$1" pin="PIN47_MECHANICAL_RETENTION_TAB_RIGHT" pad="47" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Hirose Electric" constant="no" />
                      <attribute name="MPN" value="FH35C-45S-0.3SHW(50)" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="HFV145CT-ND / 798-FH35C-45S-0.3SHW50" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="FH35C-45S-0.3SHW(99)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/hirose-fh35c.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="PENDING_PHYSICAL_DRY_FIT_CONFIRMATION_ISSUE_#22" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="JST_SM02B_GHS_TB_SPEAKER_HEADER" prefix="J" uservalue="no">
              <description>JST SM02B-GHS-TB 2-Pin 1.25 mm Side-Entry R/A SMT GH Speaker Header (4.25 mm mated H, mates GHR-02V-S for Same Sky CES-693118-34L200).</description>
              <gates>
                <gate name="G$1" symbol="JST_SM02B_GHS_TB_SPEAKER_HEADER_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="JST_SM02B_GHS_TB_RA_2PIN">
                  <connects>
                    <connect gate="G$1" pin="SPEAKER_POSITIVE_PIN1" pad="1" />
                    <connect gate="G$1" pin="SPEAKER_NEGATIVE_PIN2" pad="2" />
                    <connect gate="G$1" pin="MOUNTING_TAB_LEFT_M1" pad="M1" />
                    <connect gate="G$1" pin="MOUNTING_TAB_RIGHT_M2" pad="M2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="JST Sales America" constant="no" />
                      <attribute name="MPN" value="SM02B-GHS-TB" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="455-1566-1-ND / 306-SM02B-GHS-TB" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="SM02B-GHS-TB(LF)(SN)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/jst-gh-series.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB" prefix="U" uservalue="no">
              <description>Microchip USB2514B-AEZC 4-port Hi-Speed USB 2.0 Hub (36-QFN Legacy; pin/footprint-identical to 36-SQFN /M2). Pin 30=USBDM_UP, Pin 31=USBDP_UP per DS00001692E p.9.</description>
              <gates>
                <gate name="G$1" symbol="MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="QFN36_6X6MM_0P50MM_EPAD3P7">
                  <connects>
                    <connect gate="G$1" pin="USB_UPSTREAM_D_NEGATIVE_USBDM_UP" pad="30" />
                    <connect gate="G$1" pin="USB_UPSTREAM_D_POSITIVE_USBDP_UP" pad="31" />
                    <connect gate="G$1" pin="USB_UPSTREAM_VBUS_DETECT" pad="27" />
                    <connect gate="G$1" pin="CRYSTAL_24MHZ_INPUT_XTALIN" pad="33" />
                    <connect gate="G$1" pin="CRYSTAL_24MHZ_OUTPUT_XTALOUT" pad="32" />
                    <connect gate="G$1" pin="HUB_RESET_ACTIVE_LOW_RESET_N" pad="26" />
                    <connect gate="G$1" pin="TRANSCEIVER_BIAS_RESISTOR_RBIAS" pad="35" />
                    <connect gate="G$1" pin="CORE_REGULATOR_FILTER_CRFILT" pad="14" />
                    <connect gate="G$1" pin="PLL_REGULATOR_FILTER_PLLFILT" pad="34" />
                    <connect gate="G$1" pin="STRAP_SDA_NON_REMOVABLE_1" pad="22" />
                    <connect gate="G$1" pin="STRAP_SCL_CONFIG_SELECT_0" pad="24" />
                    <connect gate="G$1" pin="STRAP_HS_IND_CONFIG_SELECT_1" pad="25" />
                    <connect gate="G$1" pin="STRAP_SUSP_IND_NON_REMOVABLE_0" pad="28" />
                    <connect gate="G$1" pin="FACTORY_TEST_TIE_TO_GROUND" pad="11" />
                    <connect gate="G$1" pin="ANALOG_POWER_3V3_VDDA33_P5" pad="5" />
                    <connect gate="G$1" pin="ANALOG_POWER_3V3_VDDA33_P10" pad="10" />
                    <connect gate="G$1" pin="ANALOG_POWER_3V3_VDDA33_P29" pad="29" />
                    <connect gate="G$1" pin="ANALOG_POWER_3V3_VDDA33_P36" pad="36" />
                    <connect gate="G$1" pin="DIGITAL_POWER_3V3_VDD33_P15" pad="15" />
                    <connect gate="G$1" pin="DIGITAL_POWER_3V3_VDD33_P23" pad="23" />
                    <connect gate="G$1" pin="PORT1_DOWNSTREAM_D_NEGATIVE" pad="1" />
                    <connect gate="G$1" pin="PORT1_DOWNSTREAM_D_POSITIVE" pad="2" />
                    <connect gate="G$1" pin="PORT1_POWER_ENABLE_PRTPWR1" pad="12" />
                    <connect gate="G$1" pin="PORT1_OVERCURRENT_SENSE_OCS_N1" pad="13" />
                    <connect gate="G$1" pin="PORT2_DOWNSTREAM_D_NEGATIVE" pad="3" />
                    <connect gate="G$1" pin="PORT2_DOWNSTREAM_D_POSITIVE" pad="4" />
                    <connect gate="G$1" pin="PORT2_POWER_ENABLE_PRTPWR2" pad="16" />
                    <connect gate="G$1" pin="PORT2_OVERCURRENT_SENSE_OCS_N2" pad="17" />
                    <connect gate="G$1" pin="PORT3_DOWNSTREAM_D_NEGATIVE" pad="6" />
                    <connect gate="G$1" pin="PORT3_DOWNSTREAM_D_POSITIVE" pad="7" />
                    <connect gate="G$1" pin="PORT3_POWER_ENABLE_PRTPWR3" pad="18" />
                    <connect gate="G$1" pin="PORT3_OVERCURRENT_SENSE_OCS_N3" pad="19" />
                    <connect gate="G$1" pin="PORT4_DOWNSTREAM_D_NEGATIVE" pad="8" />
                    <connect gate="G$1" pin="PORT4_DOWNSTREAM_D_POSITIVE" pad="9" />
                    <connect gate="G$1" pin="PORT4_POWER_ENABLE_PRTPWR4" pad="20" />
                    <connect gate="G$1" pin="PORT4_OVERCURRENT_SENSE_OCS_N4" pad="21" />
                    <connect gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" pad="37" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Microchip Technology" constant="no" />
                      <attribute name="MPN" value="USB2514B-AEZC" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="USB2514B-AEZC-ND / 886-USB2514B-AEZC" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="USB2514B-AEZC-TR / USB2514BI-AEZG-TR / USB2514BT/M2 (NEVER commercial -AEZG)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/microchip-usb2514b.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="MILL_MAX_829_5PIN_SPRING_POGO_HEADER" prefix="J" uservalue="no">
              <description>Mill-Max 829-22-005-20-001101 5-Pin 2.54 mm R/A Spring Pogo Header (ADR-0012: 5V, D-, D+, GND, POGO_DOCK_ID; Z_pogo=10.17 mm plunger centerline / 11.44 mm insulator top; Ø0.90 mm PTH + 2x Ø1.50 mm NPTH).</description>
              <gates>
                <gate name="G$1" symbol="MILL_MAX_829_5PIN_SPRING_POGO_HEADER_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="MILL_MAX_829_5PIN_RA_POGO_THT">
                  <connects>
                    <connect gate="G$1" pin="PIN1_POWER_5V_VBUS" pad="1" />
                    <connect gate="G$1" pin="PIN2_USB_D_MINUS" pad="2" />
                    <connect gate="G$1" pin="PIN3_USB_D_PLUS" pad="3" />
                    <connect gate="G$1" pin="PIN4_GROUND" pad="4" />
                    <connect gate="G$1" pin="PIN5_POGO_DOCK_ID" pad="5" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Mill-Max Manufacturing Corp." constant="no" />
                      <attribute name="MPN" value="829-22-005-20-001101" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="ED90351-ND / 575-8292200520001101" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="None (direct mating pair w/ 399-10-105-10-008000)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/mill-max-829-22-005-20-001101.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="MOUNTING_HOLE_M2_5_NPTH" prefix="H" uservalue="no">
              <description>OwO Terminal V3 M2.5 clearance NPTH mounting hole (Ø2.70 mm drill, Ø5.60 mm keepout &amp; L1/L4 copper restrict).</description>
              <gates>
                <gate name="G$1" symbol="MECHANICAL_MOUNTING_HOLE_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="MOUNTING_HOLE_M2_5_NPTH_2P7MM">
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="PCB Feature" constant="no" />
                      <attribute name="MPN" value="NPTH_MOUNTING_HOLE_M2_5" constant="no" />
                      <attribute name="SUPPLIER" value="PCBWay" constant="no" />
                      <attribute name="SUPPLIER_PN" value="DNP" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="None" constant="no" />
                      <attribute name="DATASHEET" value="docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="ONSEMI_MMBT3904_NPN_TRANSISTOR" prefix="Q" uservalue="no">
              <description>onsemi MMBT3904LT1G General-Purpose NPN Transistor (SOT-23 Case 318 Style 6: 1=B, 2=E, 3=C). Qty 2x per ADR-0012 (auto-reset only).</description>
              <gates>
                <gate name="G$1" symbol="ONSEMI_MMBT3904_NPN_TRANSISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SOT23_3_0P95MM_PITCH">
                  <connects>
                    <connect gate="G$1" pin="BASE" pad="1" />
                    <connect gate="G$1" pin="COLLECTOR" pad="3" />
                    <connect gate="G$1" pin="EMITTER" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="onsemi" constant="no" />
                      <attribute name="MPN" value="MMBT3904LT1G" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="MMBT3904LT1GOSCT-ND / C20526" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Diodes MMBT3904-7-F / Nexperia PMBT3904,215" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/onsemi-mmbt3904lt1g.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" prefix="D" uservalue="no">
              <description>Opsco SK6812MINI-E Reverse-Mount 3228 Addressable RGB LED (CW Top solder-side: 1=VDD TR, 2=DOUT BR, 3=GND BL chamfer, 4=DIN TL) w/ 3.60x3.20 mm (R0.40) Milling Cutout.</description>
              <gates>
                <gate name="G$1" symbol="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SK6812MINI_E_REVERSE_MOUNT_CUTOUT">
                  <connects>
                    <connect gate="G$1" pin="POWER_5V_VDD" pad="1" />
                    <connect gate="G$1" pin="DATA_INPUT_DIN" pad="4" />
                    <connect gate="G$1" pin="DATA_OUTPUT_DOUT" pad="2" />
                    <connect gate="G$1" pin="GROUND_CHAMFER_PIN3" pad="3" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Opsco Optoelectronics" constant="no" />
                      <attribute name="MPN" value="SK6812MINI-E" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C5149201" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="SK6812MINI-EA / WS2812B-Mini-E" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/opsco-sk6812mini-e.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="OPTICAL_FIDUCIAL_MARK_1MM" prefix="FID" uservalue="no">
              <description>PCBWay optical alignment fiducial (Ø1.00 mm bare ENIG copper, Ø2.00 mm tStop, Ø3.00 mm keepout &amp; tRestrict).</description>
              <gates>
                <gate name="G$1" symbol="OPTICAL_FIDUCIAL_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="OPTICAL_FIDUCIAL_ENIG_1P0MM">
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="PCB Feature" constant="no" />
                      <attribute name="MPN" value="OPTICAL_FIDUCIAL_1P0MM" constant="no" />
                      <attribute name="SUPPLIER" value="PCBWay" constant="no" />
                      <attribute name="SUPPLIER_PN" value="DNP" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="None" constant="no" />
                      <attribute name="DATASHEET" value="docs/mfg-prep/04-pcb-stackup-and-pcba-dfm.md" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_0R" prefix="R" uservalue="no">
              <description>0 Ω Jumper 1/10W 0603 — Terminal: MAX98357A R_GAIN to VDD (6 dB = 1.61 W 0% clip per ADR-0011).</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603JR-070RL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C21189 / 311-0.0GRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="KOA RK73Z1JTTD" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_100K" prefix="R" uservalue="no">
              <description>100 kΩ ±1% 1/10W 0603 — SHARED: Terminal USB2514B CFG_SEL/NON_REM/VBUS_DET, TPS562201 EN, TPS2553 P1 EN PD, LM27762 FB+/FB- bottom; Pad TPS2116 PR1 bottom.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-07100KL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C25803 / 311-100KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF1003V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_10K" prefix="R" uservalue="no">
              <description>10.0 kΩ ±1% 1/10W 0603 — SHARED (ADR-0012): Terminal POGO_DOCK_ID 10k pull-up + Pad POGO_DOCK_ID 10k pull-down (0 new SKUs!), USB2514B OCS_N1-4 &amp; RESET_N, TPS562201 R2, 2x MMBT3904 auto-reset, ESP32 EN/IO0, CP2102N RSTb, MAX98357A/Audio EN PD, Display enables/RESX/IM1, RGB PD, Pad RUN/CS#/ST PU.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-0710KL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C25804 / 311-10.0KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF1002V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_12K" prefix="R" uservalue="no">
              <description>12.0 kΩ ±1% 1/10W 0603 — Terminal: Mandatory USB2514B Pin 35 RBIAS ±1% precision transceiver bias resistor.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-0712KL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C22790 / 311-12.0KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF1202V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_1K0" prefix="R" uservalue="no">
              <description>1.00 kΩ ±1% 1/10W 0603 — SHARED: Terminal CP2102N UART0 TX/RX isolation (eliminates 330 Ω SKU); Pad RP2040 XOUT damping, BOOTSEL tap, USB_SRC_DET series.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-071KL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C21190 / 311-1.00KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF1001V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_200K" prefix="R" uservalue="no">
              <description>200 kΩ ±1% 1/10W 0603 — Terminal: LM27762 FB+ (+3.60 V) + consolidated FB- (-3.66 V, eliminates one-off 196 kΩ SKU inside AMOLED spec).</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-07200KL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C25811 / 311-200KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF2003V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_220R" prefix="R" uservalue="no">
              <description>220 Ω ±1% 1/10W 0603 — SHARED: SN74LV1T34 -&gt; first SK6812MINI-E DIN series damping on both boards.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-07220RL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C22962 / 311-220HRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF2200V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_33K" prefix="R" uservalue="no">
              <description>33.0 kΩ ±1% 1/10W 0603 — Terminal: TPS562201 R1 (3.302 V exact) + consolidated top leg of CP2102N VBUS divider (33.0k/49.9k -&gt; 3.01 V, eliminates 22.1k SKU).</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-0733KL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C22980 / 311-33.0KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF3302V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_33R" prefix="R" uservalue="no">
              <description>33.0 Ω ±1% 1/10W 0603 — Terminal: AMOLED RM690B0 QSPI CLK/CS/D0-D3/RST series damping within 5 mm of ESP32-S3.</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-0733RL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C23140 / 311-33.0HRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF33R0V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_49K9" prefix="R" uservalue="no">
              <description>49.9 kΩ ±1% 1/10W 0603 — Terminal: 3x TPS2553DBVR R_ILIM (490 mA min / 520 mA typ per SLVS841G p.7) + consolidated CP2102N VBUS bottom divider (eliminates 44.2k &amp; 47.5k SKUs).</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-0749K9L" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C23183 / 311-49.9KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF4992V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_56K" prefix="R" uservalue="no">
              <description>56.0 kΩ ±1% 1/10W 0603 — Terminal: Port 1 Rear Downstream USB-C CC1/CC2 Rp pull-ups to switched VBUS_P1 (Default 500 mA USB-C DFP spec).</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-0756KL" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C23201 / 311-56.0KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF5602V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_5K1" prefix="R" uservalue="no">
              <description>5.10 kΩ ±1% 1/10W 0603 — SHARED: Mandatory independent USB-C CC1/CC2 Rd sink pulldowns (Terminal Host J1 + Pad J1).</description>
              <gates>
                <gate name="G$1" symbol="PASSIVE_RESISTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SMD_0603_METRIC_1608">
                  <connects>
                    <connect gate="G$1" pin="TERMINAL_1" pad="1" />
                    <connect gate="G$1" pin="TERMINAL_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Yageo" constant="no" />
                      <attribute name="MPN" value="RC0603FR-075K1L" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC / DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C23186 / 311-5.10KHRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF5101V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE" prefix="U" uservalue="no">
              <description>Silicon Labs CP2102N-A02-GQFN24R USB-to-UART0 Bridge (4x4 mm QFN-24, NOT QFN-28). Pin 15=SUSPENDb, Pin 17=SUSPEND per Rev 1.5 pp.29-30. Requires 33k/49.9k VBUS divider.</description>
              <gates>
                <gate name="G$1" symbol="SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="QFN24_4X4MM_0P50MM_EPAD2P55">
                  <connects>
                    <connect gate="G$1" pin="USB_DATA_POSITIVE_DP" pad="3" />
                    <connect gate="G$1" pin="USB_DATA_NEGATIVE_DN" pad="4" />
                    <connect gate="G$1" pin="USB_VBUS_SENSE_DIVIDER_INPUT" pad="8" />
                    <connect gate="G$1" pin="REGULATOR_INPUT_VREGIN" pad="7" />
                    <connect gate="G$1" pin="DIGITAL_SUPPLY_VDD" pad="6" />
                    <connect gate="G$1" pin="IO_SUPPLY_VIO" pad="5" />
                    <connect gate="G$1" pin="RESET_ACTIVE_LOW_RSTB" pad="9" />
                    <connect gate="G$1" pin="GROUND_PIN2" pad="2" />
                    <connect gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" pad="25" />
                    <connect gate="G$1" pin="NO_CONNECT_PIN10" pad="10" />
                    <connect gate="G$1" pin="NO_CONNECT_PIN16" pad="16" />
                    <connect gate="G$1" pin="USB_SUSPEND_ACTIVE_LOW_OUTPUT" pad="15" />
                    <connect gate="G$1" pin="USB_SUSPEND_OUTPUT" pad="17" />
                    <connect gate="G$1" pin="UART_TRANSMIT_TXD" pad="21" />
                    <connect gate="G$1" pin="UART_RECEIVE_RXD" pad="20" />
                    <connect gate="G$1" pin="UART_REQUEST_TO_SEND_RTS" pad="19" />
                    <connect gate="G$1" pin="UART_DATA_TERMINAL_READY_DTR" pad="23" />
                    <connect gate="G$1" pin="UART_CLEAR_TO_SEND_CTS" pad="18" />
                    <connect gate="G$1" pin="UART_DATA_SET_READY_DSR" pad="22" />
                    <connect gate="G$1" pin="UART_DATA_CARRIER_DETECT_DCD" pad="24" />
                    <connect gate="G$1" pin="UART_RING_INDICATOR_RI_CLK" pad="1" />
                    <connect gate="G$1" pin="GPIO0_TRANSMIT_TOGGLE" pad="14" />
                    <connect gate="G$1" pin="GPIO1_RECEIVE_TOGGLE" pad="13" />
                    <connect gate="G$1" pin="GPIO2_RS485_CONTROL" pad="12" />
                    <connect gate="G$1" pin="GPIO3_WAKEUP" pad="11" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Silicon Labs" constant="no" />
                      <attribute name="MPN" value="CP2102N-A02-GQFN24R" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="336-5888-1-ND / 634-CP2102NA02G24R" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="CP2102N-A02-GQFN24" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/silabs-cp2102n.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="ST_USBLC6_2SC6_USB2_ESD_PROTECTION" prefix="U" uservalue="no">
              <description>STMicroelectronics USBLC6-2SC6 Dual-Line Flow-Through USB 2.0 + VBUS ESD Protection (SOT-23-6L).</description>
              <gates>
                <gate name="G$1" symbol="ST_USBLC6_2SC6_USB2_ESD_PROTECTION_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SOT23_6_0P95MM_PITCH">
                  <connects>
                    <connect gate="G$1" pin="DATA_LINE_1_CONNECTOR_SIDE" pad="1" />
                    <connect gate="G$1" pin="GROUND" pad="2" />
                    <connect gate="G$1" pin="DATA_LINE_2_CONNECTOR_SIDE" pad="3" />
                    <connect gate="G$1" pin="DATA_LINE_1_CONTROLLER_SIDE" pad="6" />
                    <connect gate="G$1" pin="VBUS_CLAMP_RAIL" pad="5" />
                    <connect gate="G$1" pin="DATA_LINE_2_CONTROLLER_SIDE" pad="4" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="STMicroelectronics" constant="no" />
                      <attribute name="MPN" value="USBLC6-2SC6" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="497-5235-1-ND / C7519" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="USBLC6-2SC6Y" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/st-usblc6-2.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_AUDIO_AMPLIFIER_5V" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail AUDIO_AMPLIFIER_5V.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_AUDIO_AMPLIFIER_5V_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_DISPLAY_LOGIC_3V3" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail DISPLAY_LOGIC_3V3.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_DISPLAY_LOGIC_3V3_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail DISPLAY_NEGATIVE_3V6_ELVSS.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail DISPLAY_POSITIVE_3V6_ELVDD.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_GROUND_GND" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail GND.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_GROUND_GND_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_POGO_DOCK_PORT4_5V_VBUS" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail POGO_DOCK_PORT4_5V_VBUS.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_POGO_DOCK_PORT4_5V_VBUS_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_SYSTEM_3V3" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail SYSTEM_3V3.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_SYSTEM_3V3_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_USB_HOST_5V_VBUS" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail USB_HOST_5V_VBUS.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_USB_HOST_5V_VBUS_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_USB_PORT1_5V_VBUS" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail USB_PORT1_5V_VBUS.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_USB_PORT1_5V_VBUS_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="TDK_SPM4020T_3R3M_POWER_INDUCTOR" prefix="L" uservalue="no">
              <description>TDK SPM4020T-3R3M-LR 3.3 µH Shielded Metal-Composite Power Inductor (Isat=5.0 A typ, Itemp=3.5 A typ, 4.4x4.1x2.0 mm; dual-source pads for Bourns SRP4020TA-3R3M 2.2 mm H).</description>
              <gates>
                <gate name="G$1" symbol="SHIELDED_POWER_INDUCTOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="INDUCTOR_SMD_4441_SPM4020T">
                  <connects>
                    <connect gate="G$1" pin="WINDING_1" pad="1" />
                    <connect gate="G$1" pin="WINDING_2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="TDK Corporation" constant="no" />
                      <attribute name="MPN" value="SPM4020T-3R3M-LR" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="445-175234-1-ND / 810-SPM4020T-3R3M-LR" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Bourns SRP4020TA-3R3M" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/tdk-spm4020-lr.pdf (2nd-src: hardware/datasheets/bourns-srp4020ta-3r3m-alt.pdf)" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="TI_LM27762_BIPOLAR_AMOLED_PMIC" prefix="U" uservalue="no">
              <description>Texas Instruments LM27762DSSR Bipolar Charge Pump + LDOs (±3.6 V AMOLED rails, DSS0012B 12-WSON w/ 1.00x2.65 mm EPAD).</description>
              <gates>
                <gate name="G$1" symbol="TI_LM27762_BIPOLAR_AMOLED_PMIC_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="WSON12_DSS0012B_2X3MM_EPAD">
                  <connects>
                    <connect gate="G$1" pin="POWER_INPUT_5V_VIN" pad="3" />
                    <connect gate="G$1" pin="POSITIVE_LDO_ENABLE_EN_POS" pad="12" />
                    <connect gate="G$1" pin="NEGATIVE_LDO_ENABLE_EN_NEG" pad="8" />
                    <connect gate="G$1" pin="FLYING_CAPACITOR_POSITIVE_C1P" pad="10" />
                    <connect gate="G$1" pin="FLYING_CAPACITOR_NEGATIVE_C1N" pad="9" />
                    <connect gate="G$1" pin="GROUND_PIN4" pad="4" />
                    <connect gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" pad="13" />
                    <connect gate="G$1" pin="POSITIVE_REGULATED_OUTPUT_ELVDD" pad="11" />
                    <connect gate="G$1" pin="POSITIVE_FEEDBACK_INPUT_FB_POS" pad="2" />
                    <connect gate="G$1" pin="NEGATIVE_REGULATED_OUTPUT_ELVSS" pad="6" />
                    <connect gate="G$1" pin="NEGATIVE_FEEDBACK_INPUT_FB_NEG" pad="7" />
                    <connect gate="G$1" pin="CHARGE_PUMP_RESERVOIR_CP" pad="5" />
                    <connect gate="G$1" pin="POWER_GOOD_OPEN_DRAIN_PGOOD" pad="1" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Texas Instruments" constant="no" />
                      <attribute name="MPN" value="LM27762DSSR" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="296-45507-1-ND / C181414" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="LM27762DSST" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/ti-lm27762.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER" prefix="U" uservalue="no">
              <description>Texas Instruments SN74LV1T34DBVR Single-Gate 3.3V-&gt;5V Logic Level Shifter (SOT-23-5 DBV). Do NOT sub LVC1G34.</description>
              <gates>
                <gate name="G$1" symbol="TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SOT23_5_0P95MM_PITCH">
                  <connects>
                    <connect gate="G$1" pin="LOGIC_INPUT_3V3_A" pad="2" />
                    <connect gate="G$1" pin="NO_CONNECT_PIN1" pad="1" />
                    <connect gate="G$1" pin="GROUND" pad="3" />
                    <connect gate="G$1" pin="SUPPLY_VOLTAGE_5V_VCC" pad="5" />
                    <connect gate="G$1" pin="LEVEL_SHIFTED_OUTPUT_5V_Y" pad="4" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Texas Instruments" constant="no" />
                      <attribute name="MPN" value="SN74LV1T34DBVR" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="296-37157-1-ND / C100024" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="SN74LV1T34QDBVRQ1" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/ti-sn74lv1t34.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH" prefix="U" uservalue="no">
              <description>Texas Instruments TPS2553DBVR Current-Limited 5V Switch (SOT-23-6 DBV). Verified SLVS841G p.4 pinout: 1=IN, 2=GND, 3=EN, 4=FAULT, 5=ILIM, 6=OUT.</description>
              <gates>
                <gate name="G$1" symbol="TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SOT23_6_0P95MM_PITCH">
                  <connects>
                    <connect gate="G$1" pin="POWER_INPUT_IN" pad="1" />
                    <connect gate="G$1" pin="ENABLE_ACTIVE_HIGH" pad="3" />
                    <connect gate="G$1" pin="GROUND" pad="2" />
                    <connect gate="G$1" pin="POWER_OUTPUT_OUT" pad="6" />
                    <connect gate="G$1" pin="OVERCURRENT_FAULT_N" pad="4" />
                    <connect gate="G$1" pin="CURRENT_LIMIT_SET_ILIM" pad="5" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Texas Instruments" constant="no" />
                      <attribute name="MPN" value="TPS2553DBVR" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="296-24815-1-ND / C141492" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="TPS2553DDBVR (NEVER -1DBVR latch-off)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/ti-tps2553.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR" prefix="U" uservalue="no">
              <description>Texas Instruments TPS562201DDCR 5V-&gt;3.3V 2A Synchronous Buck Regulator (SOT-23-6 DDC).</description>
              <gates>
                <gate name="G$1" symbol="TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SOT23_6_0P95MM_PITCH">
                  <connects>
                    <connect gate="G$1" pin="POWER_INPUT_5V_VIN" pad="3" />
                    <connect gate="G$1" pin="ENABLE_ACTIVE_HIGH_EN" pad="5" />
                    <connect gate="G$1" pin="GROUND" pad="1" />
                    <connect gate="G$1" pin="SWITCH_NODE_OUTPUT_SW" pad="2" />
                    <connect gate="G$1" pin="BOOTSTRAP_GATE_DRIVE_VBST" pad="6" />
                    <connect gate="G$1" pin="OUTPUT_VOLTAGE_FEEDBACK_VFB" pad="4" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Texas Instruments" constant="no" />
                      <attribute name="MPN" value="TPS562201DDCR" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="296-43548-1-ND / C133470" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="TPS562208DDCR" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/ti-tps562201.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="TI_TPS7A2033_LOW_NOISE_3V3_LDO" prefix="U" uservalue="no">
              <description>Texas Instruments TPS7A2033PDBVR 300 mA Ultra-Low-Noise 3.3V LDO (SOT-23-5 TI DBV0005A per SBVS338H p.57).</description>
              <gates>
                <gate name="G$1" symbol="TI_TPS7A2033_LOW_NOISE_3V3_LDO_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SOT23_5_0P95MM_PITCH">
                  <connects>
                    <connect gate="G$1" pin="POWER_INPUT_IN" pad="1" />
                    <connect gate="G$1" pin="ENABLE_ACTIVE_HIGH_EN" pad="3" />
                    <connect gate="G$1" pin="GROUND" pad="2" />
                    <connect gate="G$1" pin="REGULATED_3V3_OUTPUT_OUT" pad="5" />
                    <connect gate="G$1" pin="NO_CONNECT_PIN4" pad="4" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Texas Instruments" constant="no" />
                      <attribute name="MPN" value="TPS7A2033PDBVR" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="296-TPS7A2033PDBVRCT-ND / C2847812" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="TLV75533PDBVR / LP5907MFX-3.3/NOPB" constant="no" />
                      <attribute name="DATASHEET" value="https://www.ti.com/lit/ds/symlink/tps7a20.pdf (SBVS338H Rev. H; 2nd-src: hardware/datasheets/ti-tlv755p-alt.pdf)" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
          </devicesets>
        </library>
      </libraries>
      <attributes />
      <variantdefs />
      <classes>
        <class number="0" name="default" width="0.2" drill="0.3" />
        <class number="1" name="POWER_5V_AND_3V3" width="0.5" drill="0.3">
          <clearance class="1" value="0.2" />
        </class>
        <class number="2" name="USB2_DIFFERENTIAL_90_OHM" width="0.24" drill="0.3">
          <clearance class="2" value="0.15" />
        </class>
        <class number="3" name="DISPLAY_QSPI_50_OHM" width="0.31" drill="0.3">
          <clearance class="3" value="0.2" />
        </class>
        <class number="4" name="AUDIO_CLASS_D_SPEAKER" width="0.5" drill="0.3">
          <clearance class="4" value="0.25" />
        </class>
      </classes>
      <parts>
        <part name="J1" library="OwO-Custom-Parts" deviceset="GCT_USB4105_USB_C_RECEPTACLE" device="" />
        <part name="SUP1" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP2" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R1" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_5K1" device="" />
        <part name="SUP3" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R2" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_5K1" device="" />
        <part name="SUP4" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U10" library="OwO-Custom-Parts" deviceset="ST_USBLC6_2SC6_USB2_ESD_PROTECTION" device="" />
        <part name="SUP5" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP6" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="C1" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP7" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP8" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U4" library="OwO-Custom-Parts" deviceset="TI_TPS562201_SYNCHRONOUS_BUCK_REGULATOR" device="" />
        <part name="SUP9" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP10" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C2" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_4UF7" device="" />
        <part name="SUP11" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP12" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C3" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP13" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP14" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R3" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP15" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="L1" library="OwO-Custom-Parts" deviceset="TDK_SPM4020T_3R3M_POWER_INDUCTOR" device="" />
        <part name="SUP16" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="C4" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="R4" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33K" device="" />
        <part name="SUP17" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="R5" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP18" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C5" library="OwO-Custom-Parts" deviceset="CAPACITOR_0805_22UF" device="" />
        <part name="SUP19" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP20" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C6" library="OwO-Custom-Parts" deviceset="CAPACITOR_0805_22UF" device="" />
        <part name="SUP21" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP22" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C7" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP23" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP24" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U2" library="OwO-Custom-Parts" deviceset="MICROCHIP_USB2514B_FOUR_PORT_USB2_HUB" device="" />
        <part name="SUP25" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP26" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP27" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="Y1" library="OwO-Custom-Parts" deviceset="ABRACON_ABM8_24MHZ_CRYSTAL" device="" />
        <part name="SUP28" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP29" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C8" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_27PF" device="" />
        <part name="SUP30" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C9" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_27PF" device="" />
        <part name="SUP31" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R6" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP32" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="R7" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP33" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R8" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP34" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="C10" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP35" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R9" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_12K" device="" />
        <part name="SUP36" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C11" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP37" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C12" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP38" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R10" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP39" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R11" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP40" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R12" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP41" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R13" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP42" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R14" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP43" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="R15" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP44" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="R16" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP45" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="R17" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP46" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="C13" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_4UF7" device="" />
        <part name="SUP47" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP48" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C14" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP49" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP50" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C15" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP51" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP52" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C16" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP53" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP54" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C17" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP55" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP56" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C18" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP57" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP58" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C19" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP59" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP60" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U5" library="OwO-Custom-Parts" deviceset="TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH" device="" />
        <part name="SUP61" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP62" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP63" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_PORT1_5V_VBUS" device="" />
        <part name="C20" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP64" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP65" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R18" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP66" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R19" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_49K9" device="" />
        <part name="SUP67" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C21" library="OwO-Custom-Parts" deviceset="CAPACITOR_0805_22UF" device="" />
        <part name="SUP68" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_PORT1_5V_VBUS" device="" />
        <part name="SUP69" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C22" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP70" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_PORT1_5V_VBUS" device="" />
        <part name="SUP71" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C23" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP72" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_PORT1_5V_VBUS" device="" />
        <part name="SUP73" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U11" library="OwO-Custom-Parts" deviceset="ST_USBLC6_2SC6_USB2_ESD_PROTECTION" device="" />
        <part name="SUP74" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP75" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_PORT1_5V_VBUS" device="" />
        <part name="J2" library="OwO-Custom-Parts" deviceset="GCT_USB4105_USB_C_RECEPTACLE" device="" />
        <part name="SUP76" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_PORT1_5V_VBUS" device="" />
        <part name="SUP77" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R20" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_56K" device="" />
        <part name="SUP78" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_PORT1_5V_VBUS" device="" />
        <part name="R21" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_56K" device="" />
        <part name="SUP79" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_PORT1_5V_VBUS" device="" />
        <part name="U6" library="OwO-Custom-Parts" deviceset="TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH" device="" />
        <part name="SUP80" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP81" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP82" library="OwO-Custom-Parts" deviceset="SUPPLY_POGO_DOCK_PORT4_5V_VBUS" device="" />
        <part name="C24" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP83" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP84" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R22" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP85" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R23" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_49K9" device="" />
        <part name="SUP86" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C25" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_10UF" device="" />
        <part name="SUP87" library="OwO-Custom-Parts" deviceset="SUPPLY_POGO_DOCK_PORT4_5V_VBUS" device="" />
        <part name="SUP88" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C26" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP89" library="OwO-Custom-Parts" deviceset="SUPPLY_POGO_DOCK_PORT4_5V_VBUS" device="" />
        <part name="SUP90" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C27" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP91" library="OwO-Custom-Parts" deviceset="SUPPLY_POGO_DOCK_PORT4_5V_VBUS" device="" />
        <part name="SUP92" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U12" library="OwO-Custom-Parts" deviceset="ST_USBLC6_2SC6_USB2_ESD_PROTECTION" device="" />
        <part name="SUP93" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP94" library="OwO-Custom-Parts" deviceset="SUPPLY_POGO_DOCK_PORT4_5V_VBUS" device="" />
        <part name="J3" library="OwO-Custom-Parts" deviceset="MILL_MAX_829_5PIN_SPRING_POGO_HEADER" device="" />
        <part name="SUP95" library="OwO-Custom-Parts" deviceset="SUPPLY_POGO_DOCK_PORT4_5V_VBUS" device="" />
        <part name="SUP96" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R24" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP97" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="R25" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="C28" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP98" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="H1" library="OwO-Custom-Parts" deviceset="MOUNTING_HOLE_M2_5_NPTH" device="" />
        <part name="H2" library="OwO-Custom-Parts" deviceset="MOUNTING_HOLE_M2_5_NPTH" device="" />
        <part name="H3" library="OwO-Custom-Parts" deviceset="MOUNTING_HOLE_M2_5_NPTH" device="" />
        <part name="H4" library="OwO-Custom-Parts" deviceset="MOUNTING_HOLE_M2_5_NPTH" device="" />
        <part name="FID1" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" />
        <part name="FID2" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" />
        <part name="FID3" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" />
        <part name="FID4" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" />
        <part name="FID5" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" />
        <part name="FID6" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" />
        <part name="FID7" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" />
        <part name="U1" library="OwO-Custom-Parts" deviceset="ESP32_S3_WROOM_1_N16R8_MCU" device="" />
        <part name="SUP99" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP100" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP101" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C29" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_10UF" device="" />
        <part name="SUP102" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP103" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C30" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP104" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP105" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R26" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP106" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="C31" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP107" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R27" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP108" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="U3" library="OwO-Custom-Parts" deviceset="SILICON_LABS_CP2102N_QFN24_USB_UART_BRIDGE" device="" />
        <part name="SUP109" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP110" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R28" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_1K0" device="" />
        <part name="R29" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_1K0" device="" />
        <part name="R30" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33K" device="" />
        <part name="SUP111" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="R31" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_49K9" device="" />
        <part name="SUP112" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R32" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_1K0" device="" />
        <part name="SUP113" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="C32" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_4UF7" device="" />
        <part name="SUP114" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP115" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C33" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP116" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP117" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="Q1" library="OwO-Custom-Parts" deviceset="ONSEMI_MMBT3904_NPN_TRANSISTOR" device="" />
        <part name="R50" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="Q2" library="OwO-Custom-Parts" deviceset="ONSEMI_MMBT3904_NPN_TRANSISTOR" device="" />
        <part name="R51" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="TP1" library="OwO-Custom-Parts" deviceset="BENCH_RECOVERY_TEST_PAD_DNP" device="" value="TEST_POINT_BENCH_RECOVERY_GND" />
        <part name="SUP118" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="TP2" library="OwO-Custom-Parts" deviceset="BENCH_RECOVERY_TEST_PAD_DNP" device="" value="TEST_POINT_BENCH_RECOVERY_ESP32_ENABLE" />
        <part name="TP3" library="OwO-Custom-Parts" deviceset="BENCH_RECOVERY_TEST_PAD_DNP" device="" value="TEST_POINT_BENCH_RECOVERY_ESP32_BOOT_GPIO0" />
        <part name="U7" library="OwO-Custom-Parts" deviceset="TI_LM27762_BIPOLAR_AMOLED_PMIC" device="" />
        <part name="SUP119" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP120" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP121" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD" device="" />
        <part name="SUP122" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS" device="" />
        <part name="SUP123" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C34" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_2UF2" device="" />
        <part name="SUP124" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP125" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C35" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP126" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP127" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R40" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP128" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C36" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="C37" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_2UF2" device="" />
        <part name="SUP129" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C38" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_10UF" device="" />
        <part name="SUP130" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD" device="" />
        <part name="SUP131" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C40" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_10UF" device="" />
        <part name="SUP132" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS" device="" />
        <part name="SUP133" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R41" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_200K" device="" />
        <part name="SUP134" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD" device="" />
        <part name="R42" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP135" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R43" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_200K" device="" />
        <part name="SUP136" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS" device="" />
        <part name="R44" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP137" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U8" library="OwO-Custom-Parts" deviceset="TI_TPS7A2033_LOW_NOISE_3V3_LDO" device="" />
        <part name="SUP138" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP139" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP140" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_LOGIC_3V3" device="" />
        <part name="C42" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP141" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP142" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R45" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP143" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C43" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_10UF" device="" />
        <part name="SUP144" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_LOGIC_3V3" device="" />
        <part name="SUP145" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="J4" library="OwO-Custom-Parts" deviceset="HIROSE_FH35C_45PIN_DISPLAY_ZIF" device="" />
        <part name="SUP146" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP147" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP148" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP149" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP150" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP151" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP152" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP153" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP154" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP155" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP156" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP157" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP158" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP159" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP160" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP161" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP162" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP163" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP164" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS" device="" />
        <part name="SUP165" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD" device="" />
        <part name="SUP166" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_LOGIC_3V3" device="" />
        <part name="SUP167" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_LOGIC_3V3" device="" />
        <part name="SUP168" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R33" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33R" device="" />
        <part name="R34" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33R" device="" />
        <part name="R35" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33R" device="" />
        <part name="R36" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33R" device="" />
        <part name="R37" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33R" device="" />
        <part name="R38" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33R" device="" />
        <part name="R39" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_33R" device="" />
        <part name="C39" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP169" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_POSITIVE_3V6_ELVDD" device="" />
        <part name="SUP170" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C41" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP171" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_NEGATIVE_3V6_ELVSS" device="" />
        <part name="SUP172" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C44" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP173" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_LOGIC_3V3" device="" />
        <part name="SUP174" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R46" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP175" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_LOGIC_3V3" device="" />
        <part name="R47" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP176" library="OwO-Custom-Parts" deviceset="SUPPLY_DISPLAY_LOGIC_3V3" device="" />
        <part name="U14" library="OwO-Custom-Parts" deviceset="TI_TPS2553_CURRENT_LIMITED_POWER_SWITCH" device="" />
        <part name="SUP177" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP178" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP179" library="OwO-Custom-Parts" deviceset="SUPPLY_AUDIO_AMPLIFIER_5V" device="" />
        <part name="C45" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP180" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP181" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R48" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP182" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R49" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_49K9" device="" />
        <part name="SUP183" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C46" library="OwO-Custom-Parts" deviceset="CAPACITOR_0805_22UF" device="" />
        <part name="SUP184" library="OwO-Custom-Parts" deviceset="SUPPLY_AUDIO_AMPLIFIER_5V" device="" />
        <part name="SUP185" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C47" library="OwO-Custom-Parts" deviceset="CAPACITOR_0805_22UF" device="" />
        <part name="SUP186" library="OwO-Custom-Parts" deviceset="SUPPLY_AUDIO_AMPLIFIER_5V" device="" />
        <part name="SUP187" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C48" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP188" library="OwO-Custom-Parts" deviceset="SUPPLY_AUDIO_AMPLIFIER_5V" device="" />
        <part name="SUP189" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U13" library="OwO-Custom-Parts" deviceset="ANALOG_DEVICES_MAX98357A_CLASS_D_I2S_AMPLIFIER" device="" />
        <part name="SUP190" library="OwO-Custom-Parts" deviceset="SUPPLY_AUDIO_AMPLIFIER_5V" device="" />
        <part name="SUP191" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP192" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R56" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_1K0" device="" />
        <part name="R52" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP193" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R53" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_0R" device="" />
        <part name="SUP194" library="OwO-Custom-Parts" deviceset="SUPPLY_AUDIO_AMPLIFIER_5V" device="" />
        <part name="J5" library="OwO-Custom-Parts" deviceset="JST_SM02B_GHS_TB_SPEAKER_HEADER" device="" />
        <part name="SUP195" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U9" library="OwO-Custom-Parts" deviceset="TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER" device="" />
        <part name="SUP196" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP197" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="R54" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP198" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C49" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP199" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP200" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R55" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_220R" device="" />
        <part name="D1" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" />
        <part name="SUP201" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP202" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C50" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP203" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP204" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D2" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" />
        <part name="SUP205" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP206" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C51" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP207" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP208" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D3" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" />
        <part name="SUP209" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP210" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C52" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP211" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP212" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D4" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" />
        <part name="SUP213" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP214" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C53" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP215" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP216" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D5" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" />
        <part name="SUP217" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP218" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C54" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP219" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP220" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D6" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" />
        <part name="SUP221" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP222" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C55" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP223" library="OwO-Custom-Parts" deviceset="SUPPLY_USB_HOST_5V_VBUS" device="" />
        <part name="SUP224" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
      </parts>
      <sheets>
        <sheet>
          <description>POWER_USB_HUB_AND_DOCK_IO — Host USB-C (&lt;=10uF VBUS), TPS562201 3.3V Buck, USB2514B Hub, Port 1 USB-C, Port 4 5-Pin Pogo (ADR-0012)</description>
          <plain>
            <wire x1="0" y1="0" x2="419.1" y2="0" width="0.254" layer="97" />
            <wire x1="419.1" y1="0" x2="419.1" y2="297.18" width="0.254" layer="97" />
            <wire x1="419.1" y1="297.18" x2="0" y2="297.18" width="0.254" layer="97" />
            <wire x1="0" y1="297.18" x2="0" y2="0" width="0.254" layer="97" />
            <wire x1="289.56" y1="0" x2="289.56" y2="25.4" width="0.2032" layer="97" />
            <wire x1="289.56" y1="25.4" x2="419.1" y2="25.4" width="0.2032" layer="97" />
            <wire x1="289.56" y1="12.7" x2="419.1" y2="12.7" width="0.2032" layer="97" />
            <text x="292.1" y="17.78" size="2.54" layer="97">OwO Terminal S1-Audio (V3) — Sheet 1/4</text>
            <text x="292.1" y="7.62" size="2.032" layer="97">POWER_USB_HUB_AND_DOCK_IO</text>
            <text x="292.1" y="2.54" size="1.524" layer="97">Host USB-C (&lt;=10uF VBUS), TPS562201 3.3V Buck, USB2514B Hub, Port 1 USB-C, Port 4 5-Pin Pogo (ADR-0012)</text>
            <wire x1="5.08" y1="172.72" x2="162.56" y2="172.72" width="0.1524" layer="97" style="shortdash" />
            <wire x1="162.56" y1="172.72" x2="162.56" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="162.56" y1="292.1" x2="5.08" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="5.08" y1="292.1" x2="5.08" y2="172.72" width="0.1524" layer="97" style="shortdash" />
            <text x="7.62" y="288.29" size="2.032" layer="97">1.1 HOST UPSTREAM USB-C (J1) &amp; ESD (U10)</text>
            <wire x1="5.08" y1="35.56" x2="162.56" y2="35.56" width="0.1524" layer="97" style="shortdash" />
            <wire x1="162.56" y1="35.56" x2="162.56" y2="167.64" width="0.1524" layer="97" style="shortdash" />
            <wire x1="162.56" y1="167.64" x2="5.08" y2="167.64" width="0.1524" layer="97" style="shortdash" />
            <wire x1="5.08" y1="167.64" x2="5.08" y2="35.56" width="0.1524" layer="97" style="shortdash" />
            <text x="7.62" y="163.83" size="2.032" layer="97">1.2 5V -&gt; 3.302V SYNCHRONOUS BUCK (U4 TPS562201 + L1 SPM4020T)</text>
            <wire x1="167.64" y1="106.68" x2="314.96" y2="106.68" width="0.1524" layer="97" style="shortdash" />
            <wire x1="314.96" y1="106.68" x2="314.96" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="314.96" y1="292.1" x2="167.64" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="167.64" y1="292.1" x2="167.64" y2="106.68" width="0.1524" layer="97" style="shortdash" />
            <text x="170.18" y="288.29" size="2.032" layer="97">1.3 4-PORT USB 2.0 HUB (U2 USB2514B-AEZC + Y1 24MHz)</text>
            <wire x1="320.04" y1="162.56" x2="414.02" y2="162.56" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="162.56" x2="414.02" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="292.1" x2="320.04" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="320.04" y1="292.1" x2="320.04" y2="162.56" width="0.1524" layer="97" style="shortdash" />
            <text x="322.58" y="288.29" size="2.032" layer="97">1.4 PORT 1 REAR USB-C (U5, U11, J2)</text>
            <wire x1="167.64" y1="30.48" x2="414.02" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="30.48" x2="414.02" y2="101.6" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="101.6" x2="167.64" y2="101.6" width="0.1524" layer="97" style="shortdash" />
            <wire x1="167.64" y1="101.6" x2="167.64" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <text x="170.18" y="97.79" size="2.032" layer="97">1.5 PORT 4 FRONT 5-PIN MAGNETIC POGO DOCK (ADR-0012: U6, U12, J3)</text>
            <wire x1="5.08" y1="5.08" x2="162.56" y2="5.08" width="0.1524" layer="97" style="shortdash" />
            <wire x1="162.56" y1="5.08" x2="162.56" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="162.56" y1="30.48" x2="5.08" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="5.08" y1="30.48" x2="5.08" y2="5.08" width="0.1524" layer="97" style="shortdash" />
            <text x="7.62" y="26.67" size="2.032" layer="97">1.6 MECHANICAL MOUNTING HOLES &amp; 7x OPTICAL FIDUCIALS</text>
          </plain>
          <instances>
            <instance part="J1" gate="G$1" x="43.18" y="254" />
            <instance part="SUP1" gate="G$1" x="10.16" y="261.62" rot="R90" />
            <instance part="SUP2" gate="G$1" x="76.2" y="246.38" rot="R90" />
            <instance part="R1" gate="G$1" x="93.98" y="266.7" rot="R270" />
            <instance part="SUP3" gate="G$1" x="93.98" y="259.08" />
            <instance part="R2" gate="G$1" x="111.76" y="266.7" rot="R270" />
            <instance part="SUP4" gate="G$1" x="111.76" y="259.08" />
            <instance part="U10" gate="G$1" x="55.88" y="200.66" />
            <instance part="SUP5" gate="G$1" x="25.4" y="200.66" rot="R270" />
            <instance part="SUP6" gate="G$1" x="86.36" y="200.66" rot="R270" />
            <instance part="C1" gate="G$1" x="121.92" y="200.66" rot="R270" />
            <instance part="SUP7" gate="G$1" x="121.92" y="208.28" />
            <instance part="SUP8" gate="G$1" x="121.92" y="193.04" />
            <instance part="U4" gate="G$1" x="66.04" y="121.92" />
            <instance part="SUP9" gate="G$1" x="35.56" y="124.46" rot="R90" />
            <instance part="SUP10" gate="G$1" x="35.56" y="119.38" rot="R270" />
            <instance part="C2" gate="G$1" x="17.78" y="134.62" rot="R270" />
            <instance part="SUP11" gate="G$1" x="17.78" y="142.24" />
            <instance part="SUP12" gate="G$1" x="17.78" y="127" />
            <instance part="C3" gate="G$1" x="27.94" y="134.62" rot="R270" />
            <instance part="SUP13" gate="G$1" x="27.94" y="142.24" />
            <instance part="SUP14" gate="G$1" x="27.94" y="127" />
            <instance part="R3" gate="G$1" x="17.78" y="91.44" rot="R270" />
            <instance part="SUP15" gate="G$1" x="17.78" y="99.06" />
            <instance part="L1" gate="G$1" x="121.92" y="137.16" />
            <instance part="SUP16" gate="G$1" x="129.54" y="137.16" rot="R270" />
            <instance part="C4" gate="G$1" x="121.92" y="119.38" />
            <instance part="R4" gate="G$1" x="111.76" y="86.36" rot="R270" />
            <instance part="SUP17" gate="G$1" x="111.76" y="93.98" />
            <instance part="R5" gate="G$1" x="111.76" y="55.88" rot="R270" />
            <instance part="SUP18" gate="G$1" x="111.76" y="48.26" />
            <instance part="C5" gate="G$1" x="132.08" y="68.58" rot="R270" />
            <instance part="SUP19" gate="G$1" x="132.08" y="76.2" />
            <instance part="SUP20" gate="G$1" x="132.08" y="60.96" />
            <instance part="C6" gate="G$1" x="142.24" y="68.58" rot="R270" />
            <instance part="SUP21" gate="G$1" x="142.24" y="76.2" />
            <instance part="SUP22" gate="G$1" x="142.24" y="60.96" />
            <instance part="C7" gate="G$1" x="152.4" y="68.58" rot="R270" />
            <instance part="SUP23" gate="G$1" x="152.4" y="76.2" />
            <instance part="SUP24" gate="G$1" x="152.4" y="60.96" />
            <instance part="U2" gate="G$1" x="241.3" y="226.06" />
            <instance part="SUP25" gate="G$1" x="208.28" y="218.44" rot="R270" />
            <instance part="SUP26" gate="G$1" x="205.74" y="215.9" rot="R90" />
            <instance part="SUP27" gate="G$1" x="274.32" y="210.82" rot="R90" />
            <instance part="Y1" gate="G$1" x="208.28" y="175.26" />
            <instance part="SUP28" gate="G$1" x="182.88" y="175.26" rot="R270" />
            <instance part="SUP29" gate="G$1" x="233.68" y="175.26" rot="R90" />
            <instance part="C8" gate="G$1" x="182.88" y="152.4" rot="R270" />
            <instance part="SUP30" gate="G$1" x="182.88" y="144.78" />
            <instance part="C9" gate="G$1" x="195.58" y="152.4" rot="R270" />
            <instance part="SUP31" gate="G$1" x="195.58" y="144.78" />
            <instance part="R6" gate="G$1" x="177.8" y="127" rot="R270" />
            <instance part="SUP32" gate="G$1" x="177.8" y="134.62" />
            <instance part="R7" gate="G$1" x="190.5" y="127" rot="R270" />
            <instance part="SUP33" gate="G$1" x="190.5" y="119.38" />
            <instance part="R8" gate="G$1" x="203.2" y="127" rot="R270" />
            <instance part="SUP34" gate="G$1" x="203.2" y="134.62" />
            <instance part="C10" gate="G$1" x="213.36" y="127" rot="R270" />
            <instance part="SUP35" gate="G$1" x="213.36" y="119.38" />
            <instance part="R9" gate="G$1" x="223.52" y="127" rot="R270" />
            <instance part="SUP36" gate="G$1" x="223.52" y="119.38" />
            <instance part="C11" gate="G$1" x="233.68" y="127" rot="R270" />
            <instance part="SUP37" gate="G$1" x="233.68" y="119.38" />
            <instance part="C12" gate="G$1" x="243.84" y="127" rot="R270" />
            <instance part="SUP38" gate="G$1" x="243.84" y="119.38" />
            <instance part="R10" gate="G$1" x="254" y="127" rot="R270" />
            <instance part="SUP39" gate="G$1" x="254" y="119.38" />
            <instance part="R11" gate="G$1" x="264.16" y="127" rot="R270" />
            <instance part="SUP40" gate="G$1" x="264.16" y="119.38" />
            <instance part="R12" gate="G$1" x="274.32" y="127" rot="R270" />
            <instance part="SUP41" gate="G$1" x="274.32" y="119.38" />
            <instance part="R13" gate="G$1" x="284.48" y="127" rot="R270" />
            <instance part="SUP42" gate="G$1" x="284.48" y="119.38" />
            <instance part="R14" gate="G$1" x="213.36" y="152.4" rot="R270" />
            <instance part="SUP43" gate="G$1" x="213.36" y="160.02" />
            <instance part="R15" gate="G$1" x="226.06" y="152.4" rot="R270" />
            <instance part="SUP44" gate="G$1" x="226.06" y="160.02" />
            <instance part="R16" gate="G$1" x="238.76" y="152.4" rot="R270" />
            <instance part="SUP45" gate="G$1" x="238.76" y="160.02" />
            <instance part="R17" gate="G$1" x="251.46" y="152.4" rot="R270" />
            <instance part="SUP46" gate="G$1" x="251.46" y="160.02" />
            <instance part="C13" gate="G$1" x="264.16" y="152.4" rot="R270" />
            <instance part="SUP47" gate="G$1" x="264.16" y="160.02" />
            <instance part="SUP48" gate="G$1" x="264.16" y="144.78" />
            <instance part="C14" gate="G$1" x="271.78" y="152.4" rot="R270" />
            <instance part="SUP49" gate="G$1" x="271.78" y="160.02" />
            <instance part="SUP50" gate="G$1" x="271.78" y="144.78" />
            <instance part="C15" gate="G$1" x="279.4" y="152.4" rot="R270" />
            <instance part="SUP51" gate="G$1" x="279.4" y="160.02" />
            <instance part="SUP52" gate="G$1" x="279.4" y="144.78" />
            <instance part="C16" gate="G$1" x="287.02" y="152.4" rot="R270" />
            <instance part="SUP53" gate="G$1" x="287.02" y="160.02" />
            <instance part="SUP54" gate="G$1" x="287.02" y="144.78" />
            <instance part="C17" gate="G$1" x="294.64" y="152.4" rot="R270" />
            <instance part="SUP55" gate="G$1" x="294.64" y="160.02" />
            <instance part="SUP56" gate="G$1" x="294.64" y="144.78" />
            <instance part="C18" gate="G$1" x="302.26" y="152.4" rot="R270" />
            <instance part="SUP57" gate="G$1" x="302.26" y="160.02" />
            <instance part="SUP58" gate="G$1" x="302.26" y="144.78" />
            <instance part="C19" gate="G$1" x="309.88" y="152.4" rot="R270" />
            <instance part="SUP59" gate="G$1" x="309.88" y="160.02" />
            <instance part="SUP60" gate="G$1" x="309.88" y="144.78" />
            <instance part="U5" gate="G$1" x="365.76" y="269.24" />
            <instance part="SUP61" gate="G$1" x="335.28" y="271.78" rot="R90" />
            <instance part="SUP62" gate="G$1" x="335.28" y="266.7" rot="R270" />
            <instance part="SUP63" gate="G$1" x="396.24" y="271.78" rot="R270" />
            <instance part="C20" gate="G$1" x="330.2" y="241.3" rot="R270" />
            <instance part="SUP64" gate="G$1" x="330.2" y="248.92" />
            <instance part="SUP65" gate="G$1" x="330.2" y="233.68" />
            <instance part="R18" gate="G$1" x="342.9" y="241.3" rot="R270" />
            <instance part="SUP66" gate="G$1" x="342.9" y="233.68" />
            <instance part="R19" gate="G$1" x="355.6" y="241.3" rot="R270" />
            <instance part="SUP67" gate="G$1" x="355.6" y="233.68" />
            <instance part="C21" gate="G$1" x="368.3" y="241.3" rot="R270" />
            <instance part="SUP68" gate="G$1" x="368.3" y="248.92" />
            <instance part="SUP69" gate="G$1" x="368.3" y="233.68" />
            <instance part="C22" gate="G$1" x="381" y="241.3" rot="R270" />
            <instance part="SUP70" gate="G$1" x="381" y="248.92" />
            <instance part="SUP71" gate="G$1" x="381" y="233.68" />
            <instance part="C23" gate="G$1" x="393.7" y="241.3" rot="R270" />
            <instance part="SUP72" gate="G$1" x="393.7" y="248.92" />
            <instance part="SUP73" gate="G$1" x="393.7" y="233.68" />
            <instance part="U11" gate="G$1" x="365.76" y="215.9" />
            <instance part="SUP74" gate="G$1" x="335.28" y="215.9" rot="R270" />
            <instance part="SUP75" gate="G$1" x="396.24" y="215.9" rot="R270" />
            <instance part="J2" gate="G$1" x="365.76" y="182.88" />
            <instance part="SUP76" gate="G$1" x="332.74" y="190.5" rot="R90" />
            <instance part="SUP77" gate="G$1" x="398.78" y="175.26" rot="R90" />
            <instance part="R20" gate="G$1" x="403.86" y="241.3" rot="R270" />
            <instance part="SUP78" gate="G$1" x="403.86" y="248.92" />
            <instance part="R21" gate="G$1" x="403.86" y="200.66" rot="R270" />
            <instance part="SUP79" gate="G$1" x="403.86" y="208.28" />
            <instance part="U6" gate="G$1" x="208.28" y="76.2" />
            <instance part="SUP80" gate="G$1" x="177.8" y="78.74" rot="R90" />
            <instance part="SUP81" gate="G$1" x="177.8" y="73.66" rot="R270" />
            <instance part="SUP82" gate="G$1" x="238.76" y="78.74" rot="R270" />
            <instance part="C24" gate="G$1" x="177.8" y="48.26" rot="R270" />
            <instance part="SUP83" gate="G$1" x="177.8" y="55.88" />
            <instance part="SUP84" gate="G$1" x="177.8" y="40.64" />
            <instance part="R22" gate="G$1" x="190.5" y="48.26" rot="R270" />
            <instance part="SUP85" gate="G$1" x="190.5" y="40.64" />
            <instance part="R23" gate="G$1" x="203.2" y="48.26" rot="R270" />
            <instance part="SUP86" gate="G$1" x="203.2" y="40.64" />
            <instance part="C25" gate="G$1" x="215.9" y="48.26" rot="R270" />
            <instance part="SUP87" gate="G$1" x="215.9" y="55.88" />
            <instance part="SUP88" gate="G$1" x="215.9" y="40.64" />
            <instance part="C26" gate="G$1" x="228.6" y="48.26" rot="R270" />
            <instance part="SUP89" gate="G$1" x="228.6" y="55.88" />
            <instance part="SUP90" gate="G$1" x="228.6" y="40.64" />
            <instance part="C27" gate="G$1" x="241.3" y="48.26" rot="R270" />
            <instance part="SUP91" gate="G$1" x="241.3" y="55.88" />
            <instance part="SUP92" gate="G$1" x="241.3" y="40.64" />
            <instance part="U12" gate="G$1" x="297.18" y="76.2" />
            <instance part="SUP93" gate="G$1" x="266.7" y="76.2" rot="R270" />
            <instance part="SUP94" gate="G$1" x="327.66" y="76.2" rot="R270" />
            <instance part="J3" gate="G$1" x="381" y="76.2" />
            <instance part="SUP95" gate="G$1" x="353.06" y="81.28" rot="R90" />
            <instance part="SUP96" gate="G$1" x="353.06" y="73.66" rot="R270" />
            <instance part="R24" gate="G$1" x="266.7" y="48.26" rot="R270" />
            <instance part="SUP97" gate="G$1" x="266.7" y="55.88" />
            <instance part="R25" gate="G$1" x="304.8" y="48.26" />
            <instance part="C28" gate="G$1" x="342.9" y="48.26" rot="R270" />
            <instance part="SUP98" gate="G$1" x="342.9" y="40.64" />
            <instance part="H1" gate="G$1" x="17.78" y="15.24" />
            <instance part="H2" gate="G$1" x="30.48" y="15.24" />
            <instance part="H3" gate="G$1" x="43.18" y="15.24" />
            <instance part="H4" gate="G$1" x="55.88" y="15.24" />
            <instance part="FID1" gate="G$1" x="73.66" y="15.24" />
            <instance part="FID2" gate="G$1" x="86.36" y="15.24" />
            <instance part="FID3" gate="G$1" x="99.06" y="15.24" />
            <instance part="FID4" gate="G$1" x="111.76" y="15.24" />
            <instance part="FID5" gate="G$1" x="124.46" y="15.24" />
            <instance part="FID6" gate="G$1" x="137.16" y="15.24" />
            <instance part="FID7" gate="G$1" x="149.86" y="15.24" />
          </instances>
          <busses />
          <nets>
            <net name="USB_HOST_5V_VBUS" class="1">
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_VBUS_POWER_A4_B9" />
                <pinref part="J1" gate="G$1" pin="USB_VBUS_POWER_B4_A9" />
                <pinref part="SUP1" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="12.7" y1="259.08" x2="12.7" y2="261.62" width="0.1524" layer="91" />
                <wire x1="17.78" y1="261.62" x2="12.7" y2="261.62" width="0.1524" layer="91" />
                <wire x1="17.78" y1="259.08" x2="12.7" y2="259.08" width="0.1524" layer="91" />
                <wire x1="12.7" y1="261.62" x2="10.16" y2="261.62" width="0.1524" layer="91" />
                <junction x="12.7" y="261.62" />
              </segment>
              <segment>
                <pinref part="U10" gate="G$1" pin="VBUS_CLAMP_RAIL" />
                <pinref part="SUP6" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="81.28" y1="200.66" x2="86.36" y2="200.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C1" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP7" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="121.92" y1="205.74" x2="121.92" y2="208.28" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="POWER_INPUT_5V_VIN" />
                <pinref part="SUP9" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="40.64" y1="124.46" x2="35.56" y2="124.46" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C2" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP11" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="17.78" y1="139.7" x2="17.78" y2="142.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C3" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP13" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="27.94" y1="139.7" x2="27.94" y2="142.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R3" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP15" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="17.78" y1="96.52" x2="17.78" y2="99.06" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R6" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP32" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="177.8" y1="132.08" x2="177.8" y2="134.62" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="POWER_INPUT_IN" />
                <pinref part="SUP61" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="340.36" y1="271.78" x2="335.28" y2="271.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C20" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP64" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="330.2" y1="246.38" x2="330.2" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="POWER_INPUT_IN" />
                <pinref part="SUP80" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="182.88" y1="78.74" x2="177.8" y2="78.74" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C24" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP83" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="177.8" y1="53.34" x2="177.8" y2="55.88" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="GND" class="1">
              <segment>
                <pinref part="J1" gate="G$1" pin="GROUND_A1_B12" />
                <pinref part="J1" gate="G$1" pin="GROUND_B1_A12" />
                <pinref part="J1" gate="G$1" pin="CHASSIS_SHIELD_GROUND" />
                <pinref part="SUP2" gate="G$1" pin="GND" />
                <wire x1="73.66" y1="246.38" x2="73.66" y2="251.46" width="0.1524" layer="91" />
                <wire x1="68.58" y1="251.46" x2="73.66" y2="251.46" width="0.1524" layer="91" />
                <wire x1="68.58" y1="248.92" x2="73.66" y2="248.92" width="0.1524" layer="91" />
                <wire x1="68.58" y1="246.38" x2="73.66" y2="246.38" width="0.1524" layer="91" />
                <wire x1="73.66" y1="246.38" x2="76.2" y2="246.38" width="0.1524" layer="91" />
                <junction x="73.66" y="246.38" />
                <junction x="73.66" y="248.92" />
              </segment>
              <segment>
                <pinref part="R1" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP3" gate="G$1" pin="GND" />
                <wire x1="93.98" y1="261.62" x2="93.98" y2="259.08" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R2" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP4" gate="G$1" pin="GND" />
                <wire x1="111.76" y1="261.62" x2="111.76" y2="259.08" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U10" gate="G$1" pin="GROUND" />
                <pinref part="SUP5" gate="G$1" pin="GND" />
                <wire x1="30.48" y1="200.66" x2="25.4" y2="200.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C1" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP8" gate="G$1" pin="GND" />
                <wire x1="121.92" y1="195.58" x2="121.92" y2="193.04" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="GROUND" />
                <pinref part="SUP10" gate="G$1" pin="GND" />
                <wire x1="40.64" y1="119.38" x2="35.56" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C2" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP12" gate="G$1" pin="GND" />
                <wire x1="17.78" y1="129.54" x2="17.78" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C3" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP14" gate="G$1" pin="GND" />
                <wire x1="27.94" y1="129.54" x2="27.94" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R5" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP18" gate="G$1" pin="GND" />
                <wire x1="111.76" y1="50.8" x2="111.76" y2="48.26" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C5" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP20" gate="G$1" pin="GND" />
                <wire x1="132.08" y1="63.5" x2="132.08" y2="60.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C6" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP22" gate="G$1" pin="GND" />
                <wire x1="142.24" y1="63.5" x2="142.24" y2="60.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C7" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP24" gate="G$1" pin="GND" />
                <wire x1="152.4" y1="63.5" x2="152.4" y2="60.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="FACTORY_TEST_TIE_TO_GROUND" />
                <pinref part="SUP25" gate="G$1" pin="GND" />
                <wire x1="213.36" y1="218.44" x2="208.28" y2="218.44" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" />
                <pinref part="SUP27" gate="G$1" pin="GND" />
                <wire x1="269.24" y1="210.82" x2="274.32" y2="210.82" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="Y1" gate="G$1" pin="CASE_SHIELD_GROUND_PIN2" />
                <pinref part="SUP28" gate="G$1" pin="GND" />
                <wire x1="185.42" y1="175.26" x2="182.88" y2="175.26" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="Y1" gate="G$1" pin="CASE_SHIELD_GROUND_PIN4" />
                <pinref part="SUP29" gate="G$1" pin="GND" />
                <wire x1="231.14" y1="175.26" x2="233.68" y2="175.26" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C8" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP30" gate="G$1" pin="GND" />
                <wire x1="182.88" y1="147.32" x2="182.88" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C9" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP31" gate="G$1" pin="GND" />
                <wire x1="195.58" y1="147.32" x2="195.58" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R7" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP33" gate="G$1" pin="GND" />
                <wire x1="190.5" y1="121.92" x2="190.5" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C10" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP35" gate="G$1" pin="GND" />
                <wire x1="213.36" y1="121.92" x2="213.36" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R9" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP36" gate="G$1" pin="GND" />
                <wire x1="223.52" y1="121.92" x2="223.52" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C11" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP37" gate="G$1" pin="GND" />
                <wire x1="233.68" y1="121.92" x2="233.68" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C12" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP38" gate="G$1" pin="GND" />
                <wire x1="243.84" y1="121.92" x2="243.84" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R10" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP39" gate="G$1" pin="GND" />
                <wire x1="254" y1="121.92" x2="254" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R11" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP40" gate="G$1" pin="GND" />
                <wire x1="264.16" y1="121.92" x2="264.16" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R12" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP41" gate="G$1" pin="GND" />
                <wire x1="274.32" y1="121.92" x2="274.32" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R13" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP42" gate="G$1" pin="GND" />
                <wire x1="284.48" y1="121.92" x2="284.48" y2="119.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C13" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP48" gate="G$1" pin="GND" />
                <wire x1="264.16" y1="147.32" x2="264.16" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C14" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP50" gate="G$1" pin="GND" />
                <wire x1="271.78" y1="147.32" x2="271.78" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C15" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP52" gate="G$1" pin="GND" />
                <wire x1="279.4" y1="147.32" x2="279.4" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C16" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP54" gate="G$1" pin="GND" />
                <wire x1="287.02" y1="147.32" x2="287.02" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C17" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP56" gate="G$1" pin="GND" />
                <wire x1="294.64" y1="147.32" x2="294.64" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C18" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP58" gate="G$1" pin="GND" />
                <wire x1="302.26" y1="147.32" x2="302.26" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C19" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP60" gate="G$1" pin="GND" />
                <wire x1="309.88" y1="147.32" x2="309.88" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="GROUND" />
                <pinref part="SUP62" gate="G$1" pin="GND" />
                <wire x1="340.36" y1="266.7" x2="335.28" y2="266.7" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C20" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP65" gate="G$1" pin="GND" />
                <wire x1="330.2" y1="236.22" x2="330.2" y2="233.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R18" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP66" gate="G$1" pin="GND" />
                <wire x1="342.9" y1="236.22" x2="342.9" y2="233.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R19" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP67" gate="G$1" pin="GND" />
                <wire x1="355.6" y1="236.22" x2="355.6" y2="233.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C21" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP69" gate="G$1" pin="GND" />
                <wire x1="368.3" y1="236.22" x2="368.3" y2="233.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C22" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP71" gate="G$1" pin="GND" />
                <wire x1="381" y1="236.22" x2="381" y2="233.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C23" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP73" gate="G$1" pin="GND" />
                <wire x1="393.7" y1="236.22" x2="393.7" y2="233.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U11" gate="G$1" pin="GROUND" />
                <pinref part="SUP74" gate="G$1" pin="GND" />
                <wire x1="340.36" y1="215.9" x2="335.28" y2="215.9" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J2" gate="G$1" pin="GROUND_A1_B12" />
                <pinref part="J2" gate="G$1" pin="GROUND_B1_A12" />
                <pinref part="J2" gate="G$1" pin="CHASSIS_SHIELD_GROUND" />
                <pinref part="SUP77" gate="G$1" pin="GND" />
                <wire x1="396.24" y1="175.26" x2="396.24" y2="180.34" width="0.1524" layer="91" />
                <wire x1="391.16" y1="180.34" x2="396.24" y2="180.34" width="0.1524" layer="91" />
                <wire x1="391.16" y1="177.8" x2="396.24" y2="177.8" width="0.1524" layer="91" />
                <wire x1="391.16" y1="175.26" x2="396.24" y2="175.26" width="0.1524" layer="91" />
                <wire x1="396.24" y1="175.26" x2="398.78" y2="175.26" width="0.1524" layer="91" />
                <junction x="396.24" y="175.26" />
                <junction x="396.24" y="177.8" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="GROUND" />
                <pinref part="SUP81" gate="G$1" pin="GND" />
                <wire x1="182.88" y1="73.66" x2="177.8" y2="73.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C24" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP84" gate="G$1" pin="GND" />
                <wire x1="177.8" y1="43.18" x2="177.8" y2="40.64" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R22" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP85" gate="G$1" pin="GND" />
                <wire x1="190.5" y1="43.18" x2="190.5" y2="40.64" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R23" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP86" gate="G$1" pin="GND" />
                <wire x1="203.2" y1="43.18" x2="203.2" y2="40.64" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C25" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP88" gate="G$1" pin="GND" />
                <wire x1="215.9" y1="43.18" x2="215.9" y2="40.64" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C26" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP90" gate="G$1" pin="GND" />
                <wire x1="228.6" y1="43.18" x2="228.6" y2="40.64" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C27" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP92" gate="G$1" pin="GND" />
                <wire x1="241.3" y1="43.18" x2="241.3" y2="40.64" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U12" gate="G$1" pin="GROUND" />
                <pinref part="SUP93" gate="G$1" pin="GND" />
                <wire x1="271.78" y1="76.2" x2="266.7" y2="76.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J3" gate="G$1" pin="PIN4_GROUND" />
                <pinref part="SUP96" gate="G$1" pin="GND" />
                <wire x1="358.14" y1="73.66" x2="353.06" y2="73.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C28" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP98" gate="G$1" pin="GND" />
                <wire x1="342.9" y1="43.18" x2="342.9" y2="40.64" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="USB_UPSTREAM_HOST_CONNECTOR_D_POSITIVE" class="2">
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_DATA_POSITIVE_DP1_A6" />
                <wire x1="17.78" y1="256.54" x2="10.16" y2="256.54" width="0.1524" layer="91" />
                <label x="11.43" y="257.175" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_DATA_POSITIVE_DP2_B6" />
                <wire x1="17.78" y1="254" x2="10.16" y2="254" width="0.1524" layer="91" />
                <label x="11.43" y="254.635" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U10" gate="G$1" pin="DATA_LINE_1_CONNECTOR_SIDE" />
                <wire x1="30.48" y1="203.2" x2="22.86" y2="203.2" width="0.1524" layer="91" />
                <label x="24.13" y="203.835" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_UPSTREAM_HOST_CONNECTOR_D_NEGATIVE" class="2">
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_DATA_NEGATIVE_DN1_A7" />
                <wire x1="17.78" y1="251.46" x2="10.16" y2="251.46" width="0.1524" layer="91" />
                <label x="11.43" y="252.095" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_DATA_NEGATIVE_DN2_B7" />
                <wire x1="17.78" y1="248.92" x2="10.16" y2="248.92" width="0.1524" layer="91" />
                <label x="11.43" y="249.555" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U10" gate="G$1" pin="DATA_LINE_2_CONNECTOR_SIDE" />
                <wire x1="30.48" y1="198.12" x2="22.86" y2="198.12" width="0.1524" layer="91" />
                <label x="24.13" y="198.755" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_UPSTREAM_HOST_CC1" class="0">
              <segment>
                <pinref part="J1" gate="G$1" pin="CONFIG_CHANNEL_CC1_A5" />
                <wire x1="68.58" y1="261.62" x2="76.2" y2="261.62" width="0.1524" layer="91" />
                <label x="69.85" y="262.255" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R1" gate="G$1" pin="TERMINAL_1" />
                <wire x1="93.98" y1="271.78" x2="93.98" y2="276.86" width="0.1524" layer="91" />
                <label x="94.615" y="273.05" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_UPSTREAM_HOST_CC2" class="0">
              <segment>
                <pinref part="J1" gate="G$1" pin="CONFIG_CHANNEL_CC2_B5" />
                <wire x1="68.58" y1="259.08" x2="76.2" y2="259.08" width="0.1524" layer="91" />
                <label x="69.85" y="259.715" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R2" gate="G$1" pin="TERMINAL_1" />
                <wire x1="111.76" y1="271.78" x2="111.76" y2="276.86" width="0.1524" layer="91" />
                <label x="112.395" y="273.05" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_UPSTREAM_HUB_D_POSITIVE" class="2">
              <segment>
                <pinref part="U10" gate="G$1" pin="DATA_LINE_1_CONTROLLER_SIDE" />
                <wire x1="81.28" y1="203.2" x2="88.9" y2="203.2" width="0.1524" layer="91" />
                <label x="82.55" y="203.835" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="USB_UPSTREAM_D_POSITIVE_USBDP_UP" />
                <wire x1="213.36" y1="248.92" x2="205.74" y2="248.92" width="0.1524" layer="91" />
                <label x="207.01" y="249.555" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_UPSTREAM_HUB_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U10" gate="G$1" pin="DATA_LINE_2_CONTROLLER_SIDE" />
                <wire x1="81.28" y1="198.12" x2="88.9" y2="198.12" width="0.1524" layer="91" />
                <label x="82.55" y="198.755" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="USB_UPSTREAM_D_NEGATIVE_USBDM_UP" />
                <wire x1="213.36" y1="251.46" x2="205.74" y2="251.46" width="0.1524" layer="91" />
                <label x="207.01" y="252.095" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="SYSTEM_BUCK_REGULATOR_ENABLE" class="0">
              <segment>
                <pinref part="U4" gate="G$1" pin="ENABLE_ACTIVE_HIGH_EN" />
                <wire x1="40.64" y1="121.92" x2="33.02" y2="121.92" width="0.1524" layer="91" />
                <label x="34.29" y="122.555" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R3" gate="G$1" pin="TERMINAL_2" />
                <wire x1="17.78" y1="86.36" x2="17.78" y2="81.28" width="0.1524" layer="91" />
                <label x="18.415" y="82.55" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="SYSTEM_BUCK_SWITCH_NODE" class="1">
              <segment>
                <pinref part="U4" gate="G$1" pin="SWITCH_NODE_OUTPUT_SW" />
                <wire x1="91.44" y1="124.46" x2="99.06" y2="124.46" width="0.1524" layer="91" />
                <label x="92.71" y="125.095" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="L1" gate="G$1" pin="WINDING_1" />
                <wire x1="116.84" y1="137.16" x2="111.76" y2="137.16" width="0.1524" layer="91" />
                <label x="113.03" y="137.795" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C4" gate="G$1" pin="TERMINAL_2" />
                <wire x1="127" y1="119.38" x2="132.08" y2="119.38" width="0.1524" layer="91" />
                <label x="128.27" y="120.015" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="SYSTEM_BUCK_BOOTSTRAP_NODE" class="1">
              <segment>
                <pinref part="U4" gate="G$1" pin="BOOTSTRAP_GATE_DRIVE_VBST" />
                <wire x1="91.44" y1="121.92" x2="99.06" y2="121.92" width="0.1524" layer="91" />
                <label x="92.71" y="122.555" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C4" gate="G$1" pin="TERMINAL_1" />
                <wire x1="116.84" y1="119.38" x2="111.76" y2="119.38" width="0.1524" layer="91" />
                <label x="113.03" y="120.015" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="SYSTEM_BUCK_FEEDBACK_NODE" class="0">
              <segment>
                <pinref part="U4" gate="G$1" pin="OUTPUT_VOLTAGE_FEEDBACK_VFB" />
                <wire x1="91.44" y1="119.38" x2="99.06" y2="119.38" width="0.1524" layer="91" />
                <label x="92.71" y="120.015" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R4" gate="G$1" pin="TERMINAL_2" />
                <wire x1="111.76" y1="81.28" x2="111.76" y2="76.2" width="0.1524" layer="91" />
                <label x="112.395" y="77.47" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R5" gate="G$1" pin="TERMINAL_1" />
                <wire x1="111.76" y1="60.96" x2="111.76" y2="66.04" width="0.1524" layer="91" />
                <label x="112.395" y="62.23" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="SYSTEM_3V3" class="1">
              <segment>
                <pinref part="L1" gate="G$1" pin="WINDING_2" />
                <pinref part="SUP16" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="127" y1="137.16" x2="129.54" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R4" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP17" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="111.76" y1="91.44" x2="111.76" y2="93.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C5" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP19" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="132.08" y1="73.66" x2="132.08" y2="76.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C6" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP21" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="142.24" y1="73.66" x2="142.24" y2="76.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C7" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP23" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="152.4" y1="73.66" x2="152.4" y2="76.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="ANALOG_POWER_3V3_VDDA33_P5" />
                <pinref part="U2" gate="G$1" pin="ANALOG_POWER_3V3_VDDA33_P10" />
                <pinref part="U2" gate="G$1" pin="ANALOG_POWER_3V3_VDDA33_P29" />
                <pinref part="U2" gate="G$1" pin="ANALOG_POWER_3V3_VDDA33_P36" />
                <pinref part="U2" gate="G$1" pin="DIGITAL_POWER_3V3_VDD33_P15" />
                <pinref part="U2" gate="G$1" pin="DIGITAL_POWER_3V3_VDD33_P23" />
                <pinref part="SUP26" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="208.28" y1="203.2" x2="208.28" y2="215.9" width="0.1524" layer="91" />
                <wire x1="213.36" y1="215.9" x2="208.28" y2="215.9" width="0.1524" layer="91" />
                <wire x1="213.36" y1="213.36" x2="208.28" y2="213.36" width="0.1524" layer="91" />
                <wire x1="213.36" y1="210.82" x2="208.28" y2="210.82" width="0.1524" layer="91" />
                <wire x1="213.36" y1="208.28" x2="208.28" y2="208.28" width="0.1524" layer="91" />
                <wire x1="213.36" y1="205.74" x2="208.28" y2="205.74" width="0.1524" layer="91" />
                <wire x1="213.36" y1="203.2" x2="208.28" y2="203.2" width="0.1524" layer="91" />
                <wire x1="208.28" y1="215.9" x2="205.74" y2="215.9" width="0.1524" layer="91" />
                <junction x="208.28" y="215.9" />
                <junction x="208.28" y="213.36" />
                <junction x="208.28" y="210.82" />
                <junction x="208.28" y="208.28" />
                <junction x="208.28" y="205.74" />
              </segment>
              <segment>
                <pinref part="R8" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP34" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="203.2" y1="132.08" x2="203.2" y2="134.62" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R14" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP43" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="213.36" y1="157.48" x2="213.36" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R15" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP44" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="226.06" y1="157.48" x2="226.06" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R16" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP45" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="238.76" y1="157.48" x2="238.76" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R17" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP46" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="251.46" y1="157.48" x2="251.46" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C13" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP47" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="264.16" y1="157.48" x2="264.16" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C14" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP49" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="271.78" y1="157.48" x2="271.78" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C15" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP51" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="279.4" y1="157.48" x2="279.4" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C16" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP53" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="287.02" y1="157.48" x2="287.02" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C17" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP55" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="294.64" y1="157.48" x2="294.64" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C18" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP57" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="302.26" y1="157.48" x2="302.26" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C19" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP59" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="309.88" y1="157.48" x2="309.88" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R24" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP97" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="266.7" y1="53.34" x2="266.7" y2="55.88" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="USB_HUB_VBUS_DETECT_NODE" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="USB_UPSTREAM_VBUS_DETECT" />
                <wire x1="213.36" y1="246.38" x2="205.74" y2="246.38" width="0.1524" layer="91" />
                <label x="207.01" y="247.015" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R6" gate="G$1" pin="TERMINAL_2" />
                <wire x1="177.8" y1="121.92" x2="177.8" y2="116.84" width="0.1524" layer="91" />
                <label x="178.435" y="118.11" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R7" gate="G$1" pin="TERMINAL_1" />
                <wire x1="190.5" y1="132.08" x2="190.5" y2="137.16" width="0.1524" layer="91" />
                <label x="191.135" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_CRYSTAL_24MHZ_IN" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="CRYSTAL_24MHZ_INPUT_XTALIN" />
                <wire x1="213.36" y1="243.84" x2="205.74" y2="243.84" width="0.1524" layer="91" />
                <label x="207.01" y="244.475" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="Y1" gate="G$1" pin="CRYSTAL_TERMINAL_1_XTAL1" />
                <wire x1="185.42" y1="177.8" x2="177.8" y2="177.8" width="0.1524" layer="91" />
                <label x="179.07" y="178.435" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C8" gate="G$1" pin="TERMINAL_1" />
                <wire x1="182.88" y1="157.48" x2="182.88" y2="162.56" width="0.1524" layer="91" />
                <label x="183.515" y="158.75" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_CRYSTAL_24MHZ_OUT" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="CRYSTAL_24MHZ_OUTPUT_XTALOUT" />
                <wire x1="213.36" y1="241.3" x2="205.74" y2="241.3" width="0.1524" layer="91" />
                <label x="207.01" y="241.935" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="Y1" gate="G$1" pin="CRYSTAL_TERMINAL_2_XTAL2" />
                <wire x1="231.14" y1="177.8" x2="238.76" y2="177.8" width="0.1524" layer="91" />
                <label x="232.41" y="178.435" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C9" gate="G$1" pin="TERMINAL_1" />
                <wire x1="195.58" y1="157.48" x2="195.58" y2="162.56" width="0.1524" layer="91" />
                <label x="196.215" y="158.75" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_RESET_ACTIVE_LOW_N" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="HUB_RESET_ACTIVE_LOW_RESET_N" />
                <wire x1="213.36" y1="238.76" x2="205.74" y2="238.76" width="0.1524" layer="91" />
                <label x="207.01" y="239.395" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R8" gate="G$1" pin="TERMINAL_2" />
                <wire x1="203.2" y1="121.92" x2="203.2" y2="116.84" width="0.1524" layer="91" />
                <label x="203.835" y="118.11" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C10" gate="G$1" pin="TERMINAL_1" />
                <wire x1="213.36" y1="132.08" x2="213.36" y2="137.16" width="0.1524" layer="91" />
                <label x="213.995" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_RBIAS_NODE" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="TRANSCEIVER_BIAS_RESISTOR_RBIAS" />
                <wire x1="213.36" y1="236.22" x2="205.74" y2="236.22" width="0.1524" layer="91" />
                <label x="207.01" y="236.855" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R9" gate="G$1" pin="TERMINAL_1" />
                <wire x1="223.52" y1="132.08" x2="223.52" y2="137.16" width="0.1524" layer="91" />
                <label x="224.155" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_CORE_REGULATOR_FILTER" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="CORE_REGULATOR_FILTER_CRFILT" />
                <wire x1="213.36" y1="233.68" x2="205.74" y2="233.68" width="0.1524" layer="91" />
                <label x="207.01" y="234.315" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C11" gate="G$1" pin="TERMINAL_1" />
                <wire x1="233.68" y1="132.08" x2="233.68" y2="137.16" width="0.1524" layer="91" />
                <label x="234.315" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_PLL_REGULATOR_FILTER" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="PLL_REGULATOR_FILTER_PLLFILT" />
                <wire x1="213.36" y1="231.14" x2="205.74" y2="231.14" width="0.1524" layer="91" />
                <label x="207.01" y="231.775" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C12" gate="G$1" pin="TERMINAL_1" />
                <wire x1="243.84" y1="132.08" x2="243.84" y2="137.16" width="0.1524" layer="91" />
                <label x="244.475" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_STRAP_NON_REMOVABLE_1" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="STRAP_SDA_NON_REMOVABLE_1" />
                <wire x1="213.36" y1="228.6" x2="205.74" y2="228.6" width="0.1524" layer="91" />
                <label x="207.01" y="229.235" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R10" gate="G$1" pin="TERMINAL_1" />
                <wire x1="254" y1="132.08" x2="254" y2="137.16" width="0.1524" layer="91" />
                <label x="254.635" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_STRAP_CONFIG_SELECT_0" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="STRAP_SCL_CONFIG_SELECT_0" />
                <wire x1="213.36" y1="226.06" x2="205.74" y2="226.06" width="0.1524" layer="91" />
                <label x="207.01" y="226.695" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R11" gate="G$1" pin="TERMINAL_1" />
                <wire x1="264.16" y1="132.08" x2="264.16" y2="137.16" width="0.1524" layer="91" />
                <label x="264.795" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_STRAP_CONFIG_SELECT_1" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="STRAP_HS_IND_CONFIG_SELECT_1" />
                <wire x1="213.36" y1="223.52" x2="205.74" y2="223.52" width="0.1524" layer="91" />
                <label x="207.01" y="224.155" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R12" gate="G$1" pin="TERMINAL_1" />
                <wire x1="274.32" y1="132.08" x2="274.32" y2="137.16" width="0.1524" layer="91" />
                <label x="274.955" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HUB_STRAP_NON_REMOVABLE_0" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="STRAP_SUSP_IND_NON_REMOVABLE_0" />
                <wire x1="213.36" y1="220.98" x2="205.74" y2="220.98" width="0.1524" layer="91" />
                <label x="207.01" y="221.615" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R13" gate="G$1" pin="TERMINAL_1" />
                <wire x1="284.48" y1="132.08" x2="284.48" y2="137.16" width="0.1524" layer="91" />
                <label x="285.115" y="133.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_DOWNSTREAM_PORT1_HUB_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT1_DOWNSTREAM_D_NEGATIVE" />
                <wire x1="269.24" y1="251.46" x2="276.86" y2="251.46" width="0.1524" layer="91" />
                <label x="270.51" y="252.095" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U11" gate="G$1" pin="DATA_LINE_2_CONTROLLER_SIDE" />
                <wire x1="391.16" y1="213.36" x2="398.78" y2="213.36" width="0.1524" layer="91" />
                <label x="392.43" y="213.995" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_DOWNSTREAM_PORT1_HUB_D_POSITIVE" class="2">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT1_DOWNSTREAM_D_POSITIVE" />
                <wire x1="269.24" y1="248.92" x2="276.86" y2="248.92" width="0.1524" layer="91" />
                <label x="270.51" y="249.555" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U11" gate="G$1" pin="DATA_LINE_1_CONTROLLER_SIDE" />
                <wire x1="391.16" y1="218.44" x2="398.78" y2="218.44" width="0.1524" layer="91" />
                <label x="392.43" y="219.075" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_DOWNSTREAM_PORT1_POWER_ENABLE" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT1_POWER_ENABLE_PRTPWR1" />
                <wire x1="269.24" y1="246.38" x2="276.86" y2="246.38" width="0.1524" layer="91" />
                <label x="270.51" y="247.015" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="ENABLE_ACTIVE_HIGH" />
                <wire x1="340.36" y1="269.24" x2="332.74" y2="269.24" width="0.1524" layer="91" />
                <label x="334.01" y="269.875" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R18" gate="G$1" pin="TERMINAL_1" />
                <wire x1="342.9" y1="246.38" x2="342.9" y2="251.46" width="0.1524" layer="91" />
                <label x="343.535" y="247.65" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_DOWNSTREAM_PORT1_OVERCURRENT_N" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT1_OVERCURRENT_SENSE_OCS_N1" />
                <wire x1="269.24" y1="243.84" x2="276.86" y2="243.84" width="0.1524" layer="91" />
                <label x="270.51" y="244.475" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R14" gate="G$1" pin="TERMINAL_2" />
                <wire x1="213.36" y1="147.32" x2="213.36" y2="142.24" width="0.1524" layer="91" />
                <label x="213.995" y="143.51" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="OVERCURRENT_FAULT_N" />
                <wire x1="391.16" y1="269.24" x2="398.78" y2="269.24" width="0.1524" layer="91" />
                <label x="392.43" y="269.875" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_PORT2_ESP32_NATIVE_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT2_DOWNSTREAM_D_NEGATIVE" />
                <wire x1="269.24" y1="241.3" x2="276.86" y2="241.3" width="0.1524" layer="91" />
                <label x="270.51" y="241.935" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT2_ESP32_NATIVE_D_POSITIVE" class="2">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT2_DOWNSTREAM_D_POSITIVE" />
                <wire x1="269.24" y1="238.76" x2="276.86" y2="238.76" width="0.1524" layer="91" />
                <label x="270.51" y="239.395" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT2_ESP32_OVERCURRENT_N" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT2_OVERCURRENT_SENSE_OCS_N2" />
                <wire x1="269.24" y1="233.68" x2="276.86" y2="233.68" width="0.1524" layer="91" />
                <label x="270.51" y="234.315" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R15" gate="G$1" pin="TERMINAL_2" />
                <wire x1="226.06" y1="147.32" x2="226.06" y2="142.24" width="0.1524" layer="91" />
                <label x="226.695" y="143.51" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT3_DOWNSTREAM_D_NEGATIVE" />
                <wire x1="269.24" y1="231.14" x2="276.86" y2="231.14" width="0.1524" layer="91" />
                <label x="270.51" y="231.775" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT3_CP2102N_BRIDGE_D_POSITIVE" class="2">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT3_DOWNSTREAM_D_POSITIVE" />
                <wire x1="269.24" y1="228.6" x2="276.86" y2="228.6" width="0.1524" layer="91" />
                <label x="270.51" y="229.235" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT3_CP2102N_OVERCURRENT_N" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT3_OVERCURRENT_SENSE_OCS_N3" />
                <wire x1="269.24" y1="223.52" x2="276.86" y2="223.52" width="0.1524" layer="91" />
                <label x="270.51" y="224.155" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R16" gate="G$1" pin="TERMINAL_2" />
                <wire x1="238.76" y1="147.32" x2="238.76" y2="142.24" width="0.1524" layer="91" />
                <label x="239.395" y="143.51" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_PORT4_POGO_HUB_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT4_DOWNSTREAM_D_NEGATIVE" />
                <wire x1="269.24" y1="220.98" x2="276.86" y2="220.98" width="0.1524" layer="91" />
                <label x="270.51" y="221.615" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U12" gate="G$1" pin="DATA_LINE_2_CONTROLLER_SIDE" />
                <wire x1="322.58" y1="73.66" x2="330.2" y2="73.66" width="0.1524" layer="91" />
                <label x="323.85" y="74.295" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_PORT4_POGO_HUB_D_POSITIVE" class="2">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT4_DOWNSTREAM_D_POSITIVE" />
                <wire x1="269.24" y1="218.44" x2="276.86" y2="218.44" width="0.1524" layer="91" />
                <label x="270.51" y="219.075" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U12" gate="G$1" pin="DATA_LINE_1_CONTROLLER_SIDE" />
                <wire x1="322.58" y1="78.74" x2="330.2" y2="78.74" width="0.1524" layer="91" />
                <label x="323.85" y="79.375" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_PORT4_OVERCURRENT_N" class="0">
              <segment>
                <pinref part="U2" gate="G$1" pin="PORT4_OVERCURRENT_SENSE_OCS_N4" />
                <wire x1="269.24" y1="213.36" x2="276.86" y2="213.36" width="0.1524" layer="91" />
                <label x="270.51" y="213.995" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="R17" gate="G$1" pin="TERMINAL_2" />
                <wire x1="251.46" y1="147.32" x2="251.46" y2="142.24" width="0.1524" layer="91" />
                <label x="252.095" y="143.51" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="OVERCURRENT_FAULT_N" />
                <wire x1="233.68" y1="76.2" x2="241.3" y2="76.2" width="0.1524" layer="91" />
                <label x="234.95" y="76.835" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT1_5V_VBUS" class="1">
              <segment>
                <pinref part="U5" gate="G$1" pin="POWER_OUTPUT_OUT" />
                <pinref part="SUP63" gate="G$1" pin="USB_PORT1_5V_VBUS" />
                <wire x1="391.16" y1="271.78" x2="396.24" y2="271.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C21" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP68" gate="G$1" pin="USB_PORT1_5V_VBUS" />
                <wire x1="368.3" y1="246.38" x2="368.3" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C22" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP70" gate="G$1" pin="USB_PORT1_5V_VBUS" />
                <wire x1="381" y1="246.38" x2="381" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C23" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP72" gate="G$1" pin="USB_PORT1_5V_VBUS" />
                <wire x1="393.7" y1="246.38" x2="393.7" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U11" gate="G$1" pin="VBUS_CLAMP_RAIL" />
                <pinref part="SUP75" gate="G$1" pin="USB_PORT1_5V_VBUS" />
                <wire x1="391.16" y1="215.9" x2="396.24" y2="215.9" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J2" gate="G$1" pin="USB_VBUS_POWER_A4_B9" />
                <pinref part="J2" gate="G$1" pin="USB_VBUS_POWER_B4_A9" />
                <pinref part="SUP76" gate="G$1" pin="USB_PORT1_5V_VBUS" />
                <wire x1="335.28" y1="187.96" x2="335.28" y2="190.5" width="0.1524" layer="91" />
                <wire x1="340.36" y1="190.5" x2="335.28" y2="190.5" width="0.1524" layer="91" />
                <wire x1="340.36" y1="187.96" x2="335.28" y2="187.96" width="0.1524" layer="91" />
                <wire x1="335.28" y1="190.5" x2="332.74" y2="190.5" width="0.1524" layer="91" />
                <junction x="335.28" y="190.5" />
              </segment>
              <segment>
                <pinref part="R20" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP78" gate="G$1" pin="USB_PORT1_5V_VBUS" />
                <wire x1="403.86" y1="246.38" x2="403.86" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R21" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP79" gate="G$1" pin="USB_PORT1_5V_VBUS" />
                <wire x1="403.86" y1="205.74" x2="403.86" y2="208.28" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="USB_PORT1_SWITCH_ILIM_NODE" class="0">
              <segment>
                <pinref part="U5" gate="G$1" pin="CURRENT_LIMIT_SET_ILIM" />
                <wire x1="391.16" y1="266.7" x2="398.78" y2="266.7" width="0.1524" layer="91" />
                <label x="392.43" y="267.335" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R19" gate="G$1" pin="TERMINAL_1" />
                <wire x1="355.6" y1="246.38" x2="355.6" y2="251.46" width="0.1524" layer="91" />
                <label x="356.235" y="247.65" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_DOWNSTREAM_PORT1_CONNECTOR_D_POSITIVE" class="2">
              <segment>
                <pinref part="U11" gate="G$1" pin="DATA_LINE_1_CONNECTOR_SIDE" />
                <wire x1="340.36" y1="218.44" x2="332.74" y2="218.44" width="0.1524" layer="91" />
                <label x="334.01" y="219.075" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J2" gate="G$1" pin="USB_DATA_POSITIVE_DP1_A6" />
                <wire x1="340.36" y1="185.42" x2="332.74" y2="185.42" width="0.1524" layer="91" />
                <label x="334.01" y="186.055" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J2" gate="G$1" pin="USB_DATA_POSITIVE_DP2_B6" />
                <wire x1="340.36" y1="182.88" x2="332.74" y2="182.88" width="0.1524" layer="91" />
                <label x="334.01" y="183.515" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_DOWNSTREAM_PORT1_CONNECTOR_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U11" gate="G$1" pin="DATA_LINE_2_CONNECTOR_SIDE" />
                <wire x1="340.36" y1="213.36" x2="332.74" y2="213.36" width="0.1524" layer="91" />
                <label x="334.01" y="213.995" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J2" gate="G$1" pin="USB_DATA_NEGATIVE_DN1_A7" />
                <wire x1="340.36" y1="180.34" x2="332.74" y2="180.34" width="0.1524" layer="91" />
                <label x="334.01" y="180.975" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J2" gate="G$1" pin="USB_DATA_NEGATIVE_DN2_B7" />
                <wire x1="340.36" y1="177.8" x2="332.74" y2="177.8" width="0.1524" layer="91" />
                <label x="334.01" y="178.435" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_DOWNSTREAM_PORT1_CC1" class="0">
              <segment>
                <pinref part="J2" gate="G$1" pin="CONFIG_CHANNEL_CC1_A5" />
                <wire x1="391.16" y1="190.5" x2="398.78" y2="190.5" width="0.1524" layer="91" />
                <label x="392.43" y="191.135" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R20" gate="G$1" pin="TERMINAL_2" />
                <wire x1="403.86" y1="236.22" x2="403.86" y2="231.14" width="0.1524" layer="91" />
                <label x="404.495" y="232.41" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_DOWNSTREAM_PORT1_CC2" class="0">
              <segment>
                <pinref part="J2" gate="G$1" pin="CONFIG_CHANNEL_CC2_B5" />
                <wire x1="391.16" y1="187.96" x2="398.78" y2="187.96" width="0.1524" layer="91" />
                <label x="392.43" y="188.595" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R21" gate="G$1" pin="TERMINAL_2" />
                <wire x1="403.86" y1="195.58" x2="403.86" y2="190.5" width="0.1524" layer="91" />
                <label x="404.495" y="191.77" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_POWER_ENABLE" class="0">
              <segment>
                <pinref part="U6" gate="G$1" pin="ENABLE_ACTIVE_HIGH" />
                <wire x1="182.88" y1="76.2" x2="175.26" y2="76.2" width="0.1524" layer="91" />
                <label x="176.53" y="76.835" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="R22" gate="G$1" pin="TERMINAL_1" />
                <wire x1="190.5" y1="53.34" x2="190.5" y2="58.42" width="0.1524" layer="91" />
                <label x="191.135" y="54.61" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_PORT4_5V_VBUS" class="1">
              <segment>
                <pinref part="U6" gate="G$1" pin="POWER_OUTPUT_OUT" />
                <pinref part="SUP82" gate="G$1" pin="POGO_DOCK_PORT4_5V_VBUS" />
                <wire x1="233.68" y1="78.74" x2="238.76" y2="78.74" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C25" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP87" gate="G$1" pin="POGO_DOCK_PORT4_5V_VBUS" />
                <wire x1="215.9" y1="53.34" x2="215.9" y2="55.88" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C26" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP89" gate="G$1" pin="POGO_DOCK_PORT4_5V_VBUS" />
                <wire x1="228.6" y1="53.34" x2="228.6" y2="55.88" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C27" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP91" gate="G$1" pin="POGO_DOCK_PORT4_5V_VBUS" />
                <wire x1="241.3" y1="53.34" x2="241.3" y2="55.88" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U12" gate="G$1" pin="VBUS_CLAMP_RAIL" />
                <pinref part="SUP94" gate="G$1" pin="POGO_DOCK_PORT4_5V_VBUS" />
                <wire x1="322.58" y1="76.2" x2="327.66" y2="76.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J3" gate="G$1" pin="PIN1_POWER_5V_VBUS" />
                <pinref part="SUP95" gate="G$1" pin="POGO_DOCK_PORT4_5V_VBUS" />
                <wire x1="358.14" y1="81.28" x2="353.06" y2="81.28" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="POGO_DOCK_PORT4_SWITCH_ILIM_NODE" class="0">
              <segment>
                <pinref part="U6" gate="G$1" pin="CURRENT_LIMIT_SET_ILIM" />
                <wire x1="233.68" y1="73.66" x2="241.3" y2="73.66" width="0.1524" layer="91" />
                <label x="234.95" y="74.295" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R23" gate="G$1" pin="TERMINAL_1" />
                <wire x1="203.2" y1="53.34" x2="203.2" y2="58.42" width="0.1524" layer="91" />
                <label x="203.835" y="54.61" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_CONNECTOR_D_POSITIVE" class="2">
              <segment>
                <pinref part="U12" gate="G$1" pin="DATA_LINE_1_CONNECTOR_SIDE" />
                <wire x1="271.78" y1="78.74" x2="264.16" y2="78.74" width="0.1524" layer="91" />
                <label x="265.43" y="79.375" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J3" gate="G$1" pin="PIN3_USB_D_PLUS" />
                <wire x1="358.14" y1="76.2" x2="350.52" y2="76.2" width="0.1524" layer="91" />
                <label x="351.79" y="76.835" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_CONNECTOR_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U12" gate="G$1" pin="DATA_LINE_2_CONNECTOR_SIDE" />
                <wire x1="271.78" y1="73.66" x2="264.16" y2="73.66" width="0.1524" layer="91" />
                <label x="265.43" y="74.295" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J3" gate="G$1" pin="PIN2_USB_D_MINUS" />
                <wire x1="358.14" y1="78.74" x2="350.52" y2="78.74" width="0.1524" layer="91" />
                <label x="351.79" y="79.375" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_ID_PIN5_RAW" class="0">
              <segment>
                <pinref part="J3" gate="G$1" pin="PIN5_POGO_DOCK_ID" />
                <wire x1="358.14" y1="71.12" x2="350.52" y2="71.12" width="0.1524" layer="91" />
                <label x="351.79" y="71.755" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R24" gate="G$1" pin="TERMINAL_2" />
                <wire x1="266.7" y1="43.18" x2="266.7" y2="38.1" width="0.1524" layer="91" />
                <label x="267.335" y="39.37" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R25" gate="G$1" pin="TERMINAL_1" />
                <wire x1="299.72" y1="48.26" x2="294.64" y2="48.26" width="0.1524" layer="91" />
                <label x="295.91" y="48.895" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_ID_ADC" class="0">
              <segment>
                <pinref part="R25" gate="G$1" pin="TERMINAL_2" />
                <wire x1="309.88" y1="48.26" x2="314.96" y2="48.26" width="0.1524" layer="91" />
                <label x="311.15" y="48.895" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="C28" gate="G$1" pin="TERMINAL_1" />
                <wire x1="342.9" y1="53.34" x2="342.9" y2="58.42" width="0.1524" layer="91" />
                <label x="343.535" y="54.61" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
          </nets>
        </sheet>
        <sheet>
          <description>ESP32_S3_MCU_AND_USB_UART_BRIDGE — ESP32-S3-WROOM-1-N16R8 (GPIO35-37 NC), CP2102N QFN-24 (33k/49.9k VBUS), 2x MMBT3904 Auto-Reset, Recovery Pads</description>
          <plain>
            <wire x1="0" y1="0" x2="419.1" y2="0" width="0.254" layer="97" />
            <wire x1="419.1" y1="0" x2="419.1" y2="297.18" width="0.254" layer="97" />
            <wire x1="419.1" y1="297.18" x2="0" y2="297.18" width="0.254" layer="97" />
            <wire x1="0" y1="297.18" x2="0" y2="0" width="0.254" layer="97" />
            <wire x1="289.56" y1="0" x2="289.56" y2="25.4" width="0.2032" layer="97" />
            <wire x1="289.56" y1="25.4" x2="419.1" y2="25.4" width="0.2032" layer="97" />
            <wire x1="289.56" y1="12.7" x2="419.1" y2="12.7" width="0.2032" layer="97" />
            <text x="292.1" y="17.78" size="2.54" layer="97">OwO Terminal S1-Audio (V3) — Sheet 2/4</text>
            <text x="292.1" y="7.62" size="2.032" layer="97">ESP32_S3_MCU_AND_USB_UART_BRIDGE</text>
            <text x="292.1" y="2.54" size="1.524" layer="97">ESP32-S3-WROOM-1-N16R8 (GPIO35-37 NC), CP2102N QFN-24 (33k/49.9k VBUS), 2x MMBT3904 Auto-Reset, Recovery Pads</text>
            <wire x1="5.08" y1="40.64" x2="198.12" y2="40.64" width="0.1524" layer="97" style="shortdash" />
            <wire x1="198.12" y1="40.64" x2="198.12" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="198.12" y1="292.1" x2="5.08" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="5.08" y1="292.1" x2="5.08" y2="40.64" width="0.1524" layer="97" style="shortdash" />
            <text x="7.62" y="288.29" size="2.032" layer="97">2.1 MAIN MCU: ESP32-S3-WROOM-1-N16R8 (U1 — GPIO35-37 STRICTLY NC)</text>
            <wire x1="203.2" y1="121.92" x2="414.02" y2="121.92" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="121.92" x2="414.02" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="292.1" x2="203.2" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="203.2" y1="292.1" x2="203.2" y2="121.92" width="0.1524" layer="97" style="shortdash" />
            <text x="205.74" y="288.29" size="2.032" layer="97">2.2 UNBRICKABLE USB-UART0 BRIDGE: CP2102N-A02-GQFN24R (U3)</text>
            <wire x1="203.2" y1="35.56" x2="414.02" y2="35.56" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="35.56" x2="414.02" y2="116.84" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="116.84" x2="203.2" y2="116.84" width="0.1524" layer="97" style="shortdash" />
            <wire x1="203.2" y1="116.84" x2="203.2" y2="35.56" width="0.1524" layer="97" style="shortdash" />
            <text x="205.74" y="113.03" size="2.032" layer="97">2.3 DUAL-MMBT3904 AUTO-RESET (Q1, Q2) &amp; BENCH RECOVERY PADS (TP1-TP3)</text>
            <text x="12.7" y="50.8" size="1.524" layer="97">LOCK: GPIO35-37 strictly NC (Octal PSRAM). GPIO3/45/46 strapping floating. GPIO1=POGO_DOCK_POWER_ENABLE, GPIO2=POGO_DOCK_PORT4_OVERCURRENT_N.</text>
            <text x="208.28" y="127" size="1.524" layer="97">CP2102N unused modem inputs (CTS, DSR, DCD) have internal weak pull-ups (Table 4.1) and carry Fusion ERC unconnectMarks.</text>
          </plain>
          <instances>
            <instance part="U1" gate="G$1" x="101.6" y="195.58" />
            <instance part="SUP99" gate="G$1" x="68.58" y="220.98" rot="R270" />
            <instance part="SUP100" gate="G$1" x="68.58" y="218.44" rot="R90" />
            <instance part="SUP101" gate="G$1" x="137.16" y="172.72" rot="R90" />
            <instance part="C29" gate="G$1" x="25.4" y="86.36" rot="R270" />
            <instance part="SUP102" gate="G$1" x="25.4" y="93.98" />
            <instance part="SUP103" gate="G$1" x="25.4" y="78.74" />
            <instance part="C30" gate="G$1" x="40.64" y="86.36" rot="R270" />
            <instance part="SUP104" gate="G$1" x="40.64" y="93.98" />
            <instance part="SUP105" gate="G$1" x="40.64" y="78.74" />
            <instance part="R26" gate="G$1" x="60.96" y="86.36" rot="R270" />
            <instance part="SUP106" gate="G$1" x="60.96" y="93.98" />
            <instance part="C31" gate="G$1" x="81.28" y="86.36" rot="R270" />
            <instance part="SUP107" gate="G$1" x="81.28" y="78.74" />
            <instance part="R27" gate="G$1" x="101.6" y="86.36" rot="R270" />
            <instance part="SUP108" gate="G$1" x="101.6" y="93.98" />
            <instance part="U3" gate="G$1" x="304.8" y="223.52" />
            <instance part="SUP109" gate="G$1" x="269.24" y="231.14" rot="R90" />
            <instance part="SUP110" gate="G$1" x="269.24" y="218.44" rot="R270" />
            <instance part="R28" gate="G$1" x="243.84" y="165.1" />
            <instance part="R29" gate="G$1" x="243.84" y="144.78" />
            <instance part="R30" gate="G$1" x="289.56" y="152.4" rot="R270" />
            <instance part="SUP111" gate="G$1" x="289.56" y="160.02" />
            <instance part="R31" gate="G$1" x="304.8" y="152.4" rot="R270" />
            <instance part="SUP112" gate="G$1" x="304.8" y="144.78" />
            <instance part="R32" gate="G$1" x="322.58" y="152.4" rot="R270" />
            <instance part="SUP113" gate="G$1" x="322.58" y="160.02" />
            <instance part="C32" gate="G$1" x="342.9" y="152.4" rot="R270" />
            <instance part="SUP114" gate="G$1" x="342.9" y="160.02" />
            <instance part="SUP115" gate="G$1" x="342.9" y="144.78" />
            <instance part="C33" gate="G$1" x="358.14" y="152.4" rot="R270" />
            <instance part="SUP116" gate="G$1" x="358.14" y="160.02" />
            <instance part="SUP117" gate="G$1" x="358.14" y="144.78" />
            <instance part="Q1" gate="G$1" x="279.4" y="88.9" />
            <instance part="R50" gate="G$1" x="233.68" y="91.44" />
            <instance part="Q2" gate="G$1" x="279.4" y="58.42" />
            <instance part="R51" gate="G$1" x="233.68" y="60.96" />
            <instance part="TP1" gate="G$1" x="375.92" y="91.44" />
            <instance part="SUP118" gate="G$1" x="365.76" y="91.44" rot="R270" />
            <instance part="TP2" gate="G$1" x="375.92" y="71.12" />
            <instance part="TP3" gate="G$1" x="375.92" y="50.8" />
          </instances>
          <busses />
          <nets>
            <net name="GND" class="1">
              <segment>
                <pinref part="U1" gate="G$1" pin="GROUND_PIN1" />
                <pinref part="SUP99" gate="G$1" pin="GND" />
                <wire x1="73.66" y1="220.98" x2="68.58" y2="220.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U1" gate="G$1" pin="GROUND_PIN40" />
                <pinref part="U1" gate="G$1" pin="GROUND_THERMAL_PAD_41" />
                <pinref part="SUP101" gate="G$1" pin="GND" />
                <wire x1="134.62" y1="172.72" x2="134.62" y2="175.26" width="0.1524" layer="91" />
                <wire x1="129.54" y1="175.26" x2="134.62" y2="175.26" width="0.1524" layer="91" />
                <wire x1="129.54" y1="172.72" x2="134.62" y2="172.72" width="0.1524" layer="91" />
                <wire x1="134.62" y1="172.72" x2="137.16" y2="172.72" width="0.1524" layer="91" />
                <junction x="134.62" y="172.72" />
              </segment>
              <segment>
                <pinref part="C29" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP103" gate="G$1" pin="GND" />
                <wire x1="25.4" y1="81.28" x2="25.4" y2="78.74" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C30" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP105" gate="G$1" pin="GND" />
                <wire x1="40.64" y1="81.28" x2="40.64" y2="78.74" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C31" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP107" gate="G$1" pin="GND" />
                <wire x1="81.28" y1="81.28" x2="81.28" y2="78.74" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U3" gate="G$1" pin="GROUND_PIN2" />
                <pinref part="U3" gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" />
                <pinref part="SUP110" gate="G$1" pin="GND" />
                <wire x1="271.78" y1="218.44" x2="271.78" y2="220.98" width="0.1524" layer="91" />
                <wire x1="276.86" y1="220.98" x2="271.78" y2="220.98" width="0.1524" layer="91" />
                <wire x1="276.86" y1="218.44" x2="271.78" y2="218.44" width="0.1524" layer="91" />
                <wire x1="271.78" y1="218.44" x2="269.24" y2="218.44" width="0.1524" layer="91" />
                <junction x="271.78" y="218.44" />
              </segment>
              <segment>
                <pinref part="R31" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP112" gate="G$1" pin="GND" />
                <wire x1="304.8" y1="147.32" x2="304.8" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C32" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP115" gate="G$1" pin="GND" />
                <wire x1="342.9" y1="147.32" x2="342.9" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C33" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP117" gate="G$1" pin="GND" />
                <wire x1="358.14" y1="147.32" x2="358.14" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="TP1" gate="G$1" pin="TEST_POINT" />
                <pinref part="SUP118" gate="G$1" pin="GND" />
                <wire x1="370.84" y1="91.44" x2="365.76" y2="91.44" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="SYSTEM_3V3" class="1">
              <segment>
                <pinref part="U1" gate="G$1" pin="POWER_3V3_INPUT" />
                <pinref part="SUP100" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="73.66" y1="218.44" x2="68.58" y2="218.44" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C29" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP102" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="25.4" y1="91.44" x2="25.4" y2="93.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C30" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP104" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="40.64" y1="91.44" x2="40.64" y2="93.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R26" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP106" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="60.96" y1="91.44" x2="60.96" y2="93.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R27" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP108" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="101.6" y1="91.44" x2="101.6" y2="93.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U3" gate="G$1" pin="REGULATOR_INPUT_VREGIN" />
                <pinref part="U3" gate="G$1" pin="DIGITAL_SUPPLY_VDD" />
                <pinref part="U3" gate="G$1" pin="IO_SUPPLY_VIO" />
                <pinref part="SUP109" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="271.78" y1="226.06" x2="271.78" y2="231.14" width="0.1524" layer="91" />
                <wire x1="276.86" y1="231.14" x2="271.78" y2="231.14" width="0.1524" layer="91" />
                <wire x1="276.86" y1="228.6" x2="271.78" y2="228.6" width="0.1524" layer="91" />
                <wire x1="276.86" y1="226.06" x2="271.78" y2="226.06" width="0.1524" layer="91" />
                <wire x1="271.78" y1="231.14" x2="269.24" y2="231.14" width="0.1524" layer="91" />
                <junction x="271.78" y="231.14" />
                <junction x="271.78" y="228.6" />
              </segment>
              <segment>
                <pinref part="R32" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP113" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="322.58" y1="157.48" x2="322.58" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C32" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP114" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="342.9" y1="157.48" x2="342.9" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C33" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP116" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="358.14" y1="157.48" x2="358.14" y2="160.02" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="ESP32_CHIP_ENABLE_EN" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="CHIP_ENABLE_EN" />
                <wire x1="73.66" y1="215.9" x2="66.04" y2="215.9" width="0.1524" layer="91" />
                <label x="67.31" y="216.535" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R26" gate="G$1" pin="TERMINAL_2" />
                <wire x1="60.96" y1="81.28" x2="60.96" y2="76.2" width="0.1524" layer="91" />
                <label x="61.595" y="77.47" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C31" gate="G$1" pin="TERMINAL_1" />
                <wire x1="81.28" y1="91.44" x2="81.28" y2="96.52" width="0.1524" layer="91" />
                <label x="81.915" y="92.71" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="Q1" gate="G$1" pin="COLLECTOR" />
                <wire x1="297.18" y1="91.44" x2="304.8" y2="91.44" width="0.1524" layer="91" />
                <label x="298.45" y="92.075" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="TP2" gate="G$1" pin="TEST_POINT" />
                <wire x1="370.84" y1="71.12" x2="363.22" y2="71.12" width="0.1524" layer="91" />
                <label x="364.49" y="71.755" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_DATA_3V3" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO4_AMBIENT_RGB_DATA" />
                <wire x1="73.66" y1="213.36" x2="66.04" y2="213.36" width="0.1524" layer="91" />
                <label x="67.31" y="213.995" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="POGO_DOCK_ID_ADC" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO5_POGO_DOCK_ID_ADC_SENSE" />
                <wire x1="73.66" y1="210.82" x2="66.04" y2="210.82" width="0.1524" layer="91" />
                <label x="67.31" y="211.455" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="AUDIO_I2S_BIT_CLOCK" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO6_AUDIO_I2S_BCLK" />
                <wire x1="73.66" y1="208.28" x2="66.04" y2="208.28" width="0.1524" layer="91" />
                <label x="67.31" y="208.915" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="AUDIO_I2S_WORD_SELECT_LRCLK" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO7_AUDIO_I2S_LRCLK" />
                <wire x1="73.66" y1="205.74" x2="66.04" y2="205.74" width="0.1524" layer="91" />
                <label x="67.31" y="206.375" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="AUDIO_I2S_SERIAL_DATA_IN" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO15_AUDIO_I2S_DIN" />
                <wire x1="73.66" y1="203.2" x2="66.04" y2="203.2" width="0.1524" layer="91" />
                <label x="67.31" y="203.835" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="AUDIO_AMPLIFIER_SD_MODE" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO16_AUDIO_AMP_SD_MODE" />
                <wire x1="73.66" y1="200.66" x2="66.04" y2="200.66" width="0.1524" layer="91" />
                <label x="67.31" y="201.295" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_VDD_POWER_ENABLE" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO17_DISPLAY_VDD_ENABLE" />
                <wire x1="73.66" y1="198.12" x2="66.04" y2="198.12" width="0.1524" layer="91" />
                <label x="67.31" y="198.755" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_EL_BIPOLAR_ENABLE" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO18_DISPLAY_EL_ENABLE" />
                <wire x1="73.66" y1="195.58" x2="66.04" y2="195.58" width="0.1524" layer="91" />
                <label x="67.31" y="196.215" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_RESET_ACTIVE_LOW_N" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO8_DISPLAY_RESET_N" />
                <wire x1="73.66" y1="193.04" x2="66.04" y2="193.04" width="0.1524" layer="91" />
                <label x="67.31" y="193.675" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT2_ESP32_NATIVE_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO19_NATIVE_USB_D_NEGATIVE" />
                <wire x1="73.66" y1="190.5" x2="66.04" y2="190.5" width="0.1524" layer="91" />
                <label x="67.31" y="191.135" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT2_ESP32_NATIVE_D_POSITIVE" class="2">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO20_NATIVE_USB_D_POSITIVE" />
                <wire x1="73.66" y1="187.96" x2="66.04" y2="187.96" width="0.1524" layer="91" />
                <label x="67.31" y="188.595" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA3" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO9_DISPLAY_QSPI_DATA3" />
                <wire x1="73.66" y1="180.34" x2="66.04" y2="180.34" width="0.1524" layer="91" />
                <label x="67.31" y="180.975" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_CHIP_SELECT_N" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO10_DISPLAY_QSPI_CHIP_SELECT_N" />
                <wire x1="73.66" y1="177.8" x2="66.04" y2="177.8" width="0.1524" layer="91" />
                <label x="67.31" y="178.435" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA0" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO11_DISPLAY_QSPI_DATA0" />
                <wire x1="73.66" y1="175.26" x2="66.04" y2="175.26" width="0.1524" layer="91" />
                <label x="67.31" y="175.895" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_CLOCK" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO12_DISPLAY_QSPI_CLOCK" />
                <wire x1="73.66" y1="172.72" x2="66.04" y2="172.72" width="0.1524" layer="91" />
                <label x="67.31" y="173.355" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA1" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO13_DISPLAY_QSPI_DATA1" />
                <wire x1="73.66" y1="170.18" x2="66.04" y2="170.18" width="0.1524" layer="91" />
                <label x="67.31" y="170.815" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA2" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO14_DISPLAY_QSPI_DATA2" />
                <wire x1="129.54" y1="220.98" x2="137.16" y2="220.98" width="0.1524" layer="91" />
                <label x="130.81" y="221.615" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_TEARING_EFFECT_VSYNC" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO21_DISPLAY_TEARING_EFFECT" />
                <wire x1="129.54" y1="218.44" x2="137.16" y2="218.44" width="0.1524" layer="91" />
                <label x="130.81" y="219.075" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="ESP32_BOOT_MODE_GPIO0" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO0_BOOT_MODE_STRAPPING" />
                <wire x1="129.54" y1="208.28" x2="137.16" y2="208.28" width="0.1524" layer="91" />
                <label x="130.81" y="208.915" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R27" gate="G$1" pin="TERMINAL_2" />
                <wire x1="101.6" y1="81.28" x2="101.6" y2="76.2" width="0.1524" layer="91" />
                <label x="102.235" y="77.47" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="Q2" gate="G$1" pin="COLLECTOR" />
                <wire x1="297.18" y1="60.96" x2="304.8" y2="60.96" width="0.1524" layer="91" />
                <label x="298.45" y="61.595" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="TP3" gate="G$1" pin="TEST_POINT" />
                <wire x1="370.84" y1="50.8" x2="363.22" y2="50.8" width="0.1524" layer="91" />
                <label x="364.49" y="51.435" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AUDIO_POWER_ENABLE" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO38_AUDIO_POWER_ENABLE" />
                <wire x1="129.54" y1="198.12" x2="137.16" y2="198.12" width="0.1524" layer="91" />
                <label x="130.81" y="198.755" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="ESP32_UART0_RX_MCU" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO44_UART0_RECEIVE_RXD0" />
                <wire x1="129.54" y1="185.42" x2="137.16" y2="185.42" width="0.1524" layer="91" />
                <label x="130.81" y="186.055" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R29" gate="G$1" pin="TERMINAL_2" />
                <wire x1="248.92" y1="144.78" x2="254" y2="144.78" width="0.1524" layer="91" />
                <label x="250.19" y="145.415" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="ESP32_UART0_TX_MCU" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO43_UART0_TRANSMIT_TXD0" />
                <wire x1="129.54" y1="182.88" x2="137.16" y2="182.88" width="0.1524" layer="91" />
                <label x="130.81" y="183.515" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R28" gate="G$1" pin="TERMINAL_1" />
                <wire x1="238.76" y1="165.1" x2="233.68" y2="165.1" width="0.1524" layer="91" />
                <label x="234.95" y="165.735" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_POWER_ENABLE" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO1_SPARE" />
                <wire x1="129.54" y1="177.8" x2="137.16" y2="177.8" width="0.1524" layer="91" />
                <label x="130.81" y="178.435" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="POGO_DOCK_PORT4_OVERCURRENT_N" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO2_SPARE" />
                <wire x1="129.54" y1="180.34" x2="137.16" y2="180.34" width="0.1524" layer="91" />
                <label x="130.81" y="180.975" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT3_CP2102N_BRIDGE_D_POSITIVE" class="2">
              <segment>
                <pinref part="U3" gate="G$1" pin="USB_DATA_POSITIVE_DP" />
                <wire x1="276.86" y1="238.76" x2="269.24" y2="238.76" width="0.1524" layer="91" />
                <label x="270.51" y="239.395" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_PORT3_CP2102N_BRIDGE_D_NEGATIVE" class="2">
              <segment>
                <pinref part="U3" gate="G$1" pin="USB_DATA_NEGATIVE_DN" />
                <wire x1="276.86" y1="236.22" x2="269.24" y2="236.22" width="0.1524" layer="91" />
                <label x="270.51" y="236.855" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="CP2102N_VBUS_SENSE_DIVIDER_NODE" class="0">
              <segment>
                <pinref part="U3" gate="G$1" pin="USB_VBUS_SENSE_DIVIDER_INPUT" />
                <wire x1="276.86" y1="233.68" x2="269.24" y2="233.68" width="0.1524" layer="91" />
                <label x="270.51" y="234.315" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R30" gate="G$1" pin="TERMINAL_2" />
                <wire x1="289.56" y1="147.32" x2="289.56" y2="142.24" width="0.1524" layer="91" />
                <label x="290.195" y="143.51" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R31" gate="G$1" pin="TERMINAL_1" />
                <wire x1="304.8" y1="157.48" x2="304.8" y2="162.56" width="0.1524" layer="91" />
                <label x="305.435" y="158.75" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="CP2102N_RESET_ACTIVE_LOW_N" class="0">
              <segment>
                <pinref part="U3" gate="G$1" pin="RESET_ACTIVE_LOW_RSTB" />
                <wire x1="276.86" y1="223.52" x2="269.24" y2="223.52" width="0.1524" layer="91" />
                <label x="270.51" y="224.155" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R32" gate="G$1" pin="TERMINAL_2" />
                <wire x1="322.58" y1="147.32" x2="322.58" y2="142.24" width="0.1524" layer="91" />
                <label x="323.215" y="143.51" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="CP2102N_UART0_TRANSMIT_TXD" class="0">
              <segment>
                <pinref part="U3" gate="G$1" pin="UART_TRANSMIT_TXD" />
                <wire x1="332.74" y1="238.76" x2="340.36" y2="238.76" width="0.1524" layer="91" />
                <label x="334.01" y="239.395" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R29" gate="G$1" pin="TERMINAL_1" />
                <wire x1="238.76" y1="144.78" x2="233.68" y2="144.78" width="0.1524" layer="91" />
                <label x="234.95" y="145.415" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="CP2102N_UART0_RECEIVE_RXD" class="0">
              <segment>
                <pinref part="U3" gate="G$1" pin="UART_RECEIVE_RXD" />
                <wire x1="332.74" y1="236.22" x2="340.36" y2="236.22" width="0.1524" layer="91" />
                <label x="334.01" y="236.855" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R28" gate="G$1" pin="TERMINAL_2" />
                <wire x1="248.92" y1="165.1" x2="254" y2="165.1" width="0.1524" layer="91" />
                <label x="250.19" y="165.735" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="CP2102N_AUTO_RESET_RTS_N" class="0">
              <segment>
                <pinref part="U3" gate="G$1" pin="UART_REQUEST_TO_SEND_RTS" />
                <wire x1="332.74" y1="233.68" x2="340.36" y2="233.68" width="0.1524" layer="91" />
                <label x="334.01" y="234.315" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="Q1" gate="G$1" pin="EMITTER" />
                <wire x1="297.18" y1="88.9" x2="304.8" y2="88.9" width="0.1524" layer="91" />
                <label x="298.45" y="89.535" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R51" gate="G$1" pin="TERMINAL_1" />
                <wire x1="228.6" y1="60.96" x2="223.52" y2="60.96" width="0.1524" layer="91" />
                <label x="224.79" y="61.595" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="CP2102N_AUTO_RESET_DTR_N" class="0">
              <segment>
                <pinref part="U3" gate="G$1" pin="UART_DATA_TERMINAL_READY_DTR" />
                <wire x1="332.74" y1="231.14" x2="340.36" y2="231.14" width="0.1524" layer="91" />
                <label x="334.01" y="231.775" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R50" gate="G$1" pin="TERMINAL_1" />
                <wire x1="228.6" y1="91.44" x2="223.52" y2="91.44" width="0.1524" layer="91" />
                <label x="224.79" y="92.075" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="Q2" gate="G$1" pin="EMITTER" />
                <wire x1="297.18" y1="58.42" x2="304.8" y2="58.42" width="0.1524" layer="91" />
                <label x="298.45" y="59.055" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_HOST_5V_VBUS" class="1">
              <segment>
                <pinref part="R30" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP111" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="289.56" y1="157.48" x2="289.56" y2="160.02" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="CP2102N_AUTO_RESET_Q1_BASE" class="0">
              <segment>
                <pinref part="Q1" gate="G$1" pin="BASE" />
                <wire x1="261.62" y1="91.44" x2="254" y2="91.44" width="0.1524" layer="91" />
                <label x="255.27" y="92.075" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R50" gate="G$1" pin="TERMINAL_2" />
                <wire x1="238.76" y1="91.44" x2="243.84" y2="91.44" width="0.1524" layer="91" />
                <label x="240.03" y="92.075" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="CP2102N_AUTO_RESET_Q2_BASE" class="0">
              <segment>
                <pinref part="Q2" gate="G$1" pin="BASE" />
                <wire x1="261.62" y1="60.96" x2="254" y2="60.96" width="0.1524" layer="91" />
                <label x="255.27" y="61.595" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R51" gate="G$1" pin="TERMINAL_2" />
                <wire x1="238.76" y1="60.96" x2="243.84" y2="60.96" width="0.1524" layer="91" />
                <label x="240.03" y="61.595" size="1.27" layer="95" />
              </segment>
            </net>
          </nets>
        </sheet>
        <sheet>
          <description>AMOLED_DISPLAY_AND_POWER_RAILS — Hirose FH35C 45-Pin QSPI AMOLED (Pin-1 Dry-Fit Gate #22), TI LM27762 (+/-3.6V), TI TPS7A2033 (+3.3V)</description>
          <plain>
            <wire x1="0" y1="0" x2="419.1" y2="0" width="0.254" layer="97" />
            <wire x1="419.1" y1="0" x2="419.1" y2="297.18" width="0.254" layer="97" />
            <wire x1="419.1" y1="297.18" x2="0" y2="297.18" width="0.254" layer="97" />
            <wire x1="0" y1="297.18" x2="0" y2="0" width="0.254" layer="97" />
            <wire x1="289.56" y1="0" x2="289.56" y2="25.4" width="0.2032" layer="97" />
            <wire x1="289.56" y1="25.4" x2="419.1" y2="25.4" width="0.2032" layer="97" />
            <wire x1="289.56" y1="12.7" x2="419.1" y2="12.7" width="0.2032" layer="97" />
            <text x="292.1" y="17.78" size="2.54" layer="97">OwO Terminal S1-Audio (V3) — Sheet 3/4</text>
            <text x="292.1" y="7.62" size="2.032" layer="97">AMOLED_DISPLAY_AND_POWER_RAILS</text>
            <text x="292.1" y="2.54" size="1.524" layer="97">Hirose FH35C 45-Pin QSPI AMOLED (Pin-1 Dry-Fit Gate #22), TI LM27762 (+/-3.6V), TI TPS7A2033 (+3.3V)</text>
            <wire x1="5.08" y1="129.54" x2="198.12" y2="129.54" width="0.1524" layer="97" style="shortdash" />
            <wire x1="198.12" y1="129.54" x2="198.12" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="198.12" y1="292.1" x2="5.08" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="5.08" y1="292.1" x2="5.08" y2="129.54" width="0.1524" layer="97" style="shortdash" />
            <text x="7.62" y="288.29" size="2.032" layer="97">3.1 BIPOLAR AMOLED PMIC: TI LM27762DSSR (U7: +3.60V / -3.66V)</text>
            <wire x1="5.08" y1="30.48" x2="198.12" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="198.12" y1="30.48" x2="198.12" y2="124.46" width="0.1524" layer="97" style="shortdash" />
            <wire x1="198.12" y1="124.46" x2="5.08" y2="124.46" width="0.1524" layer="97" style="shortdash" />
            <wire x1="5.08" y1="124.46" x2="5.08" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <text x="7.62" y="120.65" size="2.032" layer="97">3.2 CLEAN DISPLAY LOGIC 3.3V LDO: TI TPS7A2033PDBVR (U8)</text>
            <wire x1="203.2" y1="30.48" x2="414.02" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="30.48" x2="414.02" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="292.1" x2="203.2" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="203.2" y1="292.1" x2="203.2" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <text x="205.74" y="288.29" size="2.032" layer="97">3.3 2.41-INCH RM690B0 AMOLED ZIF: HIROSE FH35C-45S (J4 — PIN-1 GATE #22)</text>
            <text x="210.82" y="40.64" size="1.524" layer="97">DRY-FIT GATE (#22): Confirm physical Pin-1 orientation of FH35C-45S against bare RM690B0 FPC prior to #7 Gerber freeze.</text>
          </plain>
          <instances>
            <instance part="U7" gate="G$1" x="96.52" y="241.3" />
            <instance part="SUP119" gate="G$1" x="63.5" y="248.92" rot="R90" />
            <instance part="SUP120" gate="G$1" x="60.96" y="233.68" rot="R270" />
            <instance part="SUP121" gate="G$1" x="129.54" y="248.92" rot="R270" />
            <instance part="SUP122" gate="G$1" x="129.54" y="243.84" rot="R270" />
            <instance part="SUP123" gate="G$1" x="129.54" y="236.22" rot="R90" />
            <instance part="C34" gate="G$1" x="20.32" y="165.1" rot="R270" />
            <instance part="SUP124" gate="G$1" x="20.32" y="172.72" />
            <instance part="SUP125" gate="G$1" x="20.32" y="157.48" />
            <instance part="C35" gate="G$1" x="33.02" y="165.1" rot="R270" />
            <instance part="SUP126" gate="G$1" x="33.02" y="172.72" />
            <instance part="SUP127" gate="G$1" x="33.02" y="157.48" />
            <instance part="R40" gate="G$1" x="48.26" y="165.1" rot="R270" />
            <instance part="SUP128" gate="G$1" x="48.26" y="157.48" />
            <instance part="C36" gate="G$1" x="76.2" y="185.42" />
            <instance part="C37" gate="G$1" x="76.2" y="152.4" rot="R270" />
            <instance part="SUP129" gate="G$1" x="76.2" y="144.78" />
            <instance part="C38" gate="G$1" x="96.52" y="152.4" rot="R270" />
            <instance part="SUP130" gate="G$1" x="96.52" y="160.02" />
            <instance part="SUP131" gate="G$1" x="96.52" y="144.78" />
            <instance part="C40" gate="G$1" x="111.76" y="152.4" rot="R270" />
            <instance part="SUP132" gate="G$1" x="111.76" y="160.02" />
            <instance part="SUP133" gate="G$1" x="111.76" y="144.78" />
            <instance part="R41" gate="G$1" x="132.08" y="177.8" rot="R270" />
            <instance part="SUP134" gate="G$1" x="132.08" y="185.42" />
            <instance part="R42" gate="G$1" x="132.08" y="149.86" rot="R270" />
            <instance part="SUP135" gate="G$1" x="132.08" y="142.24" />
            <instance part="R43" gate="G$1" x="162.56" y="177.8" rot="R270" />
            <instance part="SUP136" gate="G$1" x="162.56" y="185.42" />
            <instance part="R44" gate="G$1" x="162.56" y="149.86" rot="R270" />
            <instance part="SUP137" gate="G$1" x="162.56" y="142.24" />
            <instance part="U8" gate="G$1" x="96.52" y="91.44" />
            <instance part="SUP138" gate="G$1" x="66.04" y="93.98" rot="R90" />
            <instance part="SUP139" gate="G$1" x="66.04" y="88.9" rot="R270" />
            <instance part="SUP140" gate="G$1" x="127" y="93.98" rot="R270" />
            <instance part="C42" gate="G$1" x="25.4" y="58.42" rot="R270" />
            <instance part="SUP141" gate="G$1" x="25.4" y="66.04" />
            <instance part="SUP142" gate="G$1" x="25.4" y="50.8" />
            <instance part="R45" gate="G$1" x="48.26" y="58.42" rot="R270" />
            <instance part="SUP143" gate="G$1" x="48.26" y="50.8" />
            <instance part="C43" gate="G$1" x="142.24" y="58.42" rot="R270" />
            <instance part="SUP144" gate="G$1" x="142.24" y="66.04" />
            <instance part="SUP145" gate="G$1" x="142.24" y="50.8" />
            <instance part="J4" gate="G$1" x="330.2" y="208.28" />
            <instance part="SUP146" gate="G$1" x="294.64" y="238.76" rot="R270" />
            <instance part="SUP147" gate="G$1" x="294.64" y="236.22" rot="R270" />
            <instance part="SUP148" gate="G$1" x="294.64" y="228.6" rot="R270" />
            <instance part="SUP149" gate="G$1" x="294.64" y="220.98" rot="R270" />
            <instance part="SUP150" gate="G$1" x="294.64" y="215.9" rot="R270" />
            <instance part="SUP151" gate="G$1" x="294.64" y="210.82" rot="R270" />
            <instance part="SUP152" gate="G$1" x="294.64" y="198.12" rot="R270" />
            <instance part="SUP153" gate="G$1" x="365.76" y="226.06" rot="R90" />
            <instance part="SUP154" gate="G$1" x="365.76" y="218.44" rot="R90" />
            <instance part="SUP155" gate="G$1" x="365.76" y="215.9" rot="R90" />
            <instance part="SUP156" gate="G$1" x="365.76" y="208.28" rot="R90" />
            <instance part="SUP157" gate="G$1" x="365.76" y="205.74" rot="R90" />
            <instance part="SUP158" gate="G$1" x="365.76" y="198.12" rot="R90" />
            <instance part="SUP159" gate="G$1" x="365.76" y="195.58" rot="R90" />
            <instance part="SUP160" gate="G$1" x="365.76" y="190.5" rot="R90" />
            <instance part="SUP161" gate="G$1" x="365.76" y="187.96" rot="R90" />
            <instance part="SUP162" gate="G$1" x="365.76" y="185.42" rot="R90" />
            <instance part="SUP163" gate="G$1" x="365.76" y="182.88" rot="R90" />
            <instance part="SUP164" gate="G$1" x="292.1" y="233.68" rot="R90" />
            <instance part="SUP165" gate="G$1" x="292.1" y="226.06" rot="R90" />
            <instance part="SUP166" gate="G$1" x="294.64" y="218.44" rot="R90" />
            <instance part="SUP167" gate="G$1" x="294.64" y="213.36" rot="R90" />
            <instance part="SUP168" gate="G$1" x="365.76" y="220.98" rot="R90" />
            <instance part="R33" gate="G$1" x="236.22" y="248.92" />
            <instance part="R34" gate="G$1" x="236.22" y="233.68" />
            <instance part="R35" gate="G$1" x="236.22" y="218.44" />
            <instance part="R36" gate="G$1" x="236.22" y="203.2" />
            <instance part="R37" gate="G$1" x="236.22" y="187.96" />
            <instance part="R38" gate="G$1" x="236.22" y="172.72" />
            <instance part="R39" gate="G$1" x="236.22" y="157.48" />
            <instance part="C39" gate="G$1" x="220.98" y="76.2" rot="R270" />
            <instance part="SUP169" gate="G$1" x="220.98" y="83.82" />
            <instance part="SUP170" gate="G$1" x="220.98" y="68.58" />
            <instance part="C41" gate="G$1" x="243.84" y="76.2" rot="R270" />
            <instance part="SUP171" gate="G$1" x="243.84" y="83.82" />
            <instance part="SUP172" gate="G$1" x="243.84" y="68.58" />
            <instance part="C44" gate="G$1" x="266.7" y="76.2" rot="R270" />
            <instance part="SUP173" gate="G$1" x="266.7" y="83.82" />
            <instance part="SUP174" gate="G$1" x="266.7" y="68.58" />
            <instance part="R46" gate="G$1" x="304.8" y="76.2" rot="R270" />
            <instance part="SUP175" gate="G$1" x="304.8" y="83.82" />
            <instance part="R47" gate="G$1" x="335.28" y="76.2" rot="R270" />
            <instance part="SUP176" gate="G$1" x="335.28" y="83.82" />
          </instances>
          <busses />
          <nets>
            <net name="USB_HOST_5V_VBUS" class="1">
              <segment>
                <pinref part="U7" gate="G$1" pin="POWER_INPUT_5V_VIN" />
                <pinref part="SUP119" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="68.58" y1="248.92" x2="63.5" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C34" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP124" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="20.32" y1="170.18" x2="20.32" y2="172.72" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C35" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP126" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="33.02" y1="170.18" x2="33.02" y2="172.72" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U8" gate="G$1" pin="POWER_INPUT_IN" />
                <pinref part="SUP138" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="71.12" y1="93.98" x2="66.04" y2="93.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C42" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP141" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="25.4" y1="63.5" x2="25.4" y2="66.04" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="DISPLAY_EL_BIPOLAR_ENABLE" class="0">
              <segment>
                <pinref part="U7" gate="G$1" pin="POSITIVE_LDO_ENABLE_EN_POS" />
                <wire x1="68.58" y1="246.38" x2="60.96" y2="246.38" width="0.1524" layer="91" />
                <label x="62.23" y="247.015" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="U7" gate="G$1" pin="NEGATIVE_LDO_ENABLE_EN_NEG" />
                <wire x1="68.58" y1="243.84" x2="60.96" y2="243.84" width="0.1524" layer="91" />
                <label x="62.23" y="244.475" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="R40" gate="G$1" pin="TERMINAL_1" />
                <wire x1="48.26" y1="170.18" x2="48.26" y2="175.26" width="0.1524" layer="91" />
                <label x="48.895" y="171.45" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_PMIC_FLYING_CAPACITOR_POSITIVE" class="0">
              <segment>
                <pinref part="U7" gate="G$1" pin="FLYING_CAPACITOR_POSITIVE_C1P" />
                <wire x1="68.58" y1="241.3" x2="60.96" y2="241.3" width="0.1524" layer="91" />
                <label x="62.23" y="241.935" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C36" gate="G$1" pin="TERMINAL_1" />
                <wire x1="71.12" y1="185.42" x2="66.04" y2="185.42" width="0.1524" layer="91" />
                <label x="67.31" y="186.055" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_PMIC_FLYING_CAPACITOR_NEGATIVE" class="0">
              <segment>
                <pinref part="U7" gate="G$1" pin="FLYING_CAPACITOR_NEGATIVE_C1N" />
                <wire x1="68.58" y1="238.76" x2="60.96" y2="238.76" width="0.1524" layer="91" />
                <label x="62.23" y="239.395" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C36" gate="G$1" pin="TERMINAL_2" />
                <wire x1="81.28" y1="185.42" x2="86.36" y2="185.42" width="0.1524" layer="91" />
                <label x="82.55" y="186.055" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="GND" class="1">
              <segment>
                <pinref part="U7" gate="G$1" pin="GROUND_PIN4" />
                <pinref part="U7" gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" />
                <pinref part="SUP120" gate="G$1" pin="GND" />
                <wire x1="63.5" y1="233.68" x2="63.5" y2="236.22" width="0.1524" layer="91" />
                <wire x1="68.58" y1="236.22" x2="63.5" y2="236.22" width="0.1524" layer="91" />
                <wire x1="68.58" y1="233.68" x2="63.5" y2="233.68" width="0.1524" layer="91" />
                <wire x1="63.5" y1="233.68" x2="60.96" y2="233.68" width="0.1524" layer="91" />
                <junction x="63.5" y="233.68" />
              </segment>
              <segment>
                <pinref part="U7" gate="G$1" pin="POWER_GOOD_OPEN_DRAIN_PGOOD" />
                <pinref part="SUP123" gate="G$1" pin="GND" />
                <wire x1="124.46" y1="236.22" x2="129.54" y2="236.22" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C34" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP125" gate="G$1" pin="GND" />
                <wire x1="20.32" y1="160.02" x2="20.32" y2="157.48" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C35" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP127" gate="G$1" pin="GND" />
                <wire x1="33.02" y1="160.02" x2="33.02" y2="157.48" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R40" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP128" gate="G$1" pin="GND" />
                <wire x1="48.26" y1="160.02" x2="48.26" y2="157.48" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C37" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP129" gate="G$1" pin="GND" />
                <wire x1="76.2" y1="147.32" x2="76.2" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C38" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP131" gate="G$1" pin="GND" />
                <wire x1="96.52" y1="147.32" x2="96.52" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C40" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP133" gate="G$1" pin="GND" />
                <wire x1="111.76" y1="147.32" x2="111.76" y2="144.78" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R42" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP135" gate="G$1" pin="GND" />
                <wire x1="132.08" y1="144.78" x2="132.08" y2="142.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R44" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP137" gate="G$1" pin="GND" />
                <wire x1="162.56" y1="144.78" x2="162.56" y2="142.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U8" gate="G$1" pin="GROUND" />
                <pinref part="SUP139" gate="G$1" pin="GND" />
                <wire x1="71.12" y1="88.9" x2="66.04" y2="88.9" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C42" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP142" gate="G$1" pin="GND" />
                <wire x1="25.4" y1="53.34" x2="25.4" y2="50.8" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R45" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP143" gate="G$1" pin="GND" />
                <wire x1="48.26" y1="53.34" x2="48.26" y2="50.8" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C43" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP145" gate="G$1" pin="GND" />
                <wire x1="142.24" y1="53.34" x2="142.24" y2="50.8" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN01_GROUND" />
                <pinref part="SUP146" gate="G$1" pin="GND" />
                <wire x1="299.72" y1="238.76" x2="294.64" y2="238.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN02_GROUND" />
                <pinref part="SUP147" gate="G$1" pin="GND" />
                <wire x1="299.72" y1="236.22" x2="294.64" y2="236.22" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN05_GROUND" />
                <pinref part="SUP148" gate="G$1" pin="GND" />
                <wire x1="299.72" y1="228.6" x2="294.64" y2="228.6" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN08_GROUND" />
                <pinref part="SUP149" gate="G$1" pin="GND" />
                <wire x1="299.72" y1="220.98" x2="294.64" y2="220.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN10_GROUND" />
                <pinref part="SUP150" gate="G$1" pin="GND" />
                <wire x1="299.72" y1="215.9" x2="294.64" y2="215.9" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN12_GROUND" />
                <pinref part="SUP151" gate="G$1" pin="GND" />
                <wire x1="299.72" y1="210.82" x2="294.64" y2="210.82" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN17_GROUND" />
                <pinref part="SUP152" gate="G$1" pin="GND" />
                <wire x1="299.72" y1="198.12" x2="294.64" y2="198.12" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN30_GROUND" />
                <pinref part="SUP153" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="226.06" x2="365.76" y2="226.06" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN33_GROUND" />
                <pinref part="SUP154" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="218.44" x2="365.76" y2="218.44" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN34_GROUND" />
                <pinref part="SUP155" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="215.9" x2="365.76" y2="215.9" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN37_GROUND" />
                <pinref part="SUP156" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="208.28" x2="365.76" y2="208.28" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN38_GROUND" />
                <pinref part="SUP157" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="205.74" x2="365.76" y2="205.74" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN41_GROUND" />
                <pinref part="SUP158" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="198.12" x2="365.76" y2="198.12" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN42_GROUND" />
                <pinref part="SUP159" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="195.58" x2="365.76" y2="195.58" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN44_GROUND" />
                <pinref part="SUP160" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="190.5" x2="365.76" y2="190.5" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN45_GROUND" />
                <pinref part="SUP161" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="187.96" x2="365.76" y2="187.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN46_MECHANICAL_RETENTION_TAB_LEFT" />
                <pinref part="SUP162" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="185.42" x2="365.76" y2="185.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN47_MECHANICAL_RETENTION_TAB_RIGHT" />
                <pinref part="SUP163" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="182.88" x2="365.76" y2="182.88" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN32_INTERFACE_MODE_IM0_LOW" />
                <pinref part="SUP168" gate="G$1" pin="GND" />
                <wire x1="360.68" y1="220.98" x2="365.76" y2="220.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C39" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP170" gate="G$1" pin="GND" />
                <wire x1="220.98" y1="71.12" x2="220.98" y2="68.58" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C41" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP172" gate="G$1" pin="GND" />
                <wire x1="243.84" y1="71.12" x2="243.84" y2="68.58" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C44" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP174" gate="G$1" pin="GND" />
                <wire x1="266.7" y1="71.12" x2="266.7" y2="68.58" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="DISPLAY_POSITIVE_3V6_ELVDD" class="1">
              <segment>
                <pinref part="U7" gate="G$1" pin="POSITIVE_REGULATED_OUTPUT_ELVDD" />
                <pinref part="SUP121" gate="G$1" pin="DISPLAY_POSITIVE_3V6_ELVDD" />
                <wire x1="124.46" y1="248.92" x2="129.54" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C38" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP130" gate="G$1" pin="DISPLAY_POSITIVE_3V6_ELVDD" />
                <wire x1="96.52" y1="157.48" x2="96.52" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R41" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP134" gate="G$1" pin="DISPLAY_POSITIVE_3V6_ELVDD" />
                <wire x1="132.08" y1="182.88" x2="132.08" y2="185.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN06_DISPLAY_POSITIVE_3V6_ELVDD" />
                <pinref part="J4" gate="G$1" pin="PIN07_DISPLAY_POSITIVE_3V6_ELVDD" />
                <pinref part="SUP165" gate="G$1" pin="DISPLAY_POSITIVE_3V6_ELVDD" />
                <wire x1="294.64" y1="223.52" x2="294.64" y2="226.06" width="0.1524" layer="91" />
                <wire x1="299.72" y1="226.06" x2="294.64" y2="226.06" width="0.1524" layer="91" />
                <wire x1="299.72" y1="223.52" x2="294.64" y2="223.52" width="0.1524" layer="91" />
                <wire x1="294.64" y1="226.06" x2="292.1" y2="226.06" width="0.1524" layer="91" />
                <junction x="294.64" y="226.06" />
              </segment>
              <segment>
                <pinref part="C39" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP169" gate="G$1" pin="DISPLAY_POSITIVE_3V6_ELVDD" />
                <wire x1="220.98" y1="81.28" x2="220.98" y2="83.82" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="DISPLAY_PMIC_POSITIVE_FEEDBACK" class="0">
              <segment>
                <pinref part="U7" gate="G$1" pin="POSITIVE_FEEDBACK_INPUT_FB_POS" />
                <wire x1="124.46" y1="246.38" x2="132.08" y2="246.38" width="0.1524" layer="91" />
                <label x="125.73" y="247.015" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R41" gate="G$1" pin="TERMINAL_2" />
                <wire x1="132.08" y1="172.72" x2="132.08" y2="167.64" width="0.1524" layer="91" />
                <label x="132.715" y="168.91" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R42" gate="G$1" pin="TERMINAL_1" />
                <wire x1="132.08" y1="154.94" x2="132.08" y2="160.02" width="0.1524" layer="91" />
                <label x="132.715" y="156.21" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_NEGATIVE_3V6_ELVSS" class="1">
              <segment>
                <pinref part="U7" gate="G$1" pin="NEGATIVE_REGULATED_OUTPUT_ELVSS" />
                <pinref part="SUP122" gate="G$1" pin="DISPLAY_NEGATIVE_3V6_ELVSS" />
                <wire x1="124.46" y1="243.84" x2="129.54" y2="243.84" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C40" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP132" gate="G$1" pin="DISPLAY_NEGATIVE_3V6_ELVSS" />
                <wire x1="111.76" y1="157.48" x2="111.76" y2="160.02" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R43" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP136" gate="G$1" pin="DISPLAY_NEGATIVE_3V6_ELVSS" />
                <wire x1="162.56" y1="182.88" x2="162.56" y2="185.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN03_DISPLAY_NEGATIVE_3V6_ELVSS" />
                <pinref part="J4" gate="G$1" pin="PIN04_DISPLAY_NEGATIVE_3V6_ELVSS" />
                <pinref part="SUP164" gate="G$1" pin="DISPLAY_NEGATIVE_3V6_ELVSS" />
                <wire x1="294.64" y1="231.14" x2="294.64" y2="233.68" width="0.1524" layer="91" />
                <wire x1="299.72" y1="233.68" x2="294.64" y2="233.68" width="0.1524" layer="91" />
                <wire x1="299.72" y1="231.14" x2="294.64" y2="231.14" width="0.1524" layer="91" />
                <wire x1="294.64" y1="233.68" x2="292.1" y2="233.68" width="0.1524" layer="91" />
                <junction x="294.64" y="233.68" />
              </segment>
              <segment>
                <pinref part="C41" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP171" gate="G$1" pin="DISPLAY_NEGATIVE_3V6_ELVSS" />
                <wire x1="243.84" y1="81.28" x2="243.84" y2="83.82" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="DISPLAY_PMIC_NEGATIVE_FEEDBACK" class="0">
              <segment>
                <pinref part="U7" gate="G$1" pin="NEGATIVE_FEEDBACK_INPUT_FB_NEG" />
                <wire x1="124.46" y1="241.3" x2="132.08" y2="241.3" width="0.1524" layer="91" />
                <label x="125.73" y="241.935" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R43" gate="G$1" pin="TERMINAL_2" />
                <wire x1="162.56" y1="172.72" x2="162.56" y2="167.64" width="0.1524" layer="91" />
                <label x="163.195" y="168.91" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R44" gate="G$1" pin="TERMINAL_1" />
                <wire x1="162.56" y1="154.94" x2="162.56" y2="160.02" width="0.1524" layer="91" />
                <label x="163.195" y="156.21" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_PMIC_CHARGE_PUMP_CP" class="0">
              <segment>
                <pinref part="U7" gate="G$1" pin="CHARGE_PUMP_RESERVOIR_CP" />
                <wire x1="124.46" y1="238.76" x2="132.08" y2="238.76" width="0.1524" layer="91" />
                <label x="125.73" y="239.395" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C37" gate="G$1" pin="TERMINAL_1" />
                <wire x1="76.2" y1="157.48" x2="76.2" y2="162.56" width="0.1524" layer="91" />
                <label x="76.835" y="158.75" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_VDD_POWER_ENABLE" class="0">
              <segment>
                <pinref part="U8" gate="G$1" pin="ENABLE_ACTIVE_HIGH_EN" />
                <wire x1="71.12" y1="91.44" x2="63.5" y2="91.44" width="0.1524" layer="91" />
                <label x="64.77" y="92.075" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="R45" gate="G$1" pin="TERMINAL_1" />
                <wire x1="48.26" y1="63.5" x2="48.26" y2="68.58" width="0.1524" layer="91" />
                <label x="48.895" y="64.77" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_LOGIC_3V3" class="1">
              <segment>
                <pinref part="U8" gate="G$1" pin="REGULATED_3V3_OUTPUT_OUT" />
                <pinref part="SUP140" gate="G$1" pin="DISPLAY_LOGIC_3V3" />
                <wire x1="121.92" y1="93.98" x2="127" y2="93.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C43" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP144" gate="G$1" pin="DISPLAY_LOGIC_3V3" />
                <wire x1="142.24" y1="63.5" x2="142.24" y2="66.04" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN09_DISPLAY_ANALOG_3V3_VCI" />
                <pinref part="SUP166" gate="G$1" pin="DISPLAY_LOGIC_3V3" />
                <wire x1="299.72" y1="218.44" x2="294.64" y2="218.44" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN11_DISPLAY_LOGIC_3V3_VDDIO" />
                <pinref part="SUP167" gate="G$1" pin="DISPLAY_LOGIC_3V3" />
                <wire x1="299.72" y1="213.36" x2="294.64" y2="213.36" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C44" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP173" gate="G$1" pin="DISPLAY_LOGIC_3V3" />
                <wire x1="266.7" y1="81.28" x2="266.7" y2="83.82" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R46" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP175" gate="G$1" pin="DISPLAY_LOGIC_3V3" />
                <wire x1="304.8" y1="81.28" x2="304.8" y2="83.82" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R47" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP176" gate="G$1" pin="DISPLAY_LOGIC_3V3" />
                <wire x1="335.28" y1="81.28" x2="335.28" y2="83.82" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="DISPLAY_TEARING_EFFECT_VSYNC" class="0">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN15_DISPLAY_TEARING_EFFECT_TE" />
                <wire x1="299.72" y1="203.2" x2="292.1" y2="203.2" width="0.1524" layer="91" />
                <label x="293.37" y="203.835" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_RESET_FPC_DAMPED_N" class="0">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN16_DISPLAY_RESET_ACTIVE_LOW_RESX" />
                <wire x1="299.72" y1="200.66" x2="292.1" y2="200.66" width="0.1524" layer="91" />
                <label x="293.37" y="201.295" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R39" gate="G$1" pin="TERMINAL_2" />
                <wire x1="241.3" y1="157.48" x2="246.38" y2="157.48" width="0.1524" layer="91" />
                <label x="242.57" y="158.115" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R46" gate="G$1" pin="TERMINAL_2" />
                <wire x1="304.8" y1="71.12" x2="304.8" y2="66.04" width="0.1524" layer="91" />
                <label x="305.435" y="67.31" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA0_FPC" class="3">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN18_DISPLAY_QSPI_DATA0_SDI" />
                <wire x1="299.72" y1="195.58" x2="292.1" y2="195.58" width="0.1524" layer="91" />
                <label x="293.37" y="196.215" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R35" gate="G$1" pin="TERMINAL_2" />
                <wire x1="241.3" y1="218.44" x2="246.38" y2="218.44" width="0.1524" layer="91" />
                <label x="242.57" y="219.075" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA1_FPC" class="3">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN19_DISPLAY_QSPI_DATA1_DCX" />
                <wire x1="299.72" y1="193.04" x2="292.1" y2="193.04" width="0.1524" layer="91" />
                <label x="293.37" y="193.675" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R36" gate="G$1" pin="TERMINAL_2" />
                <wire x1="241.3" y1="203.2" x2="246.38" y2="203.2" width="0.1524" layer="91" />
                <label x="242.57" y="203.835" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_CLOCK_FPC" class="3">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN20_DISPLAY_QSPI_CLOCK_SCL" />
                <wire x1="299.72" y1="190.5" x2="292.1" y2="190.5" width="0.1524" layer="91" />
                <label x="293.37" y="191.135" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R34" gate="G$1" pin="TERMINAL_2" />
                <wire x1="241.3" y1="233.68" x2="246.38" y2="233.68" width="0.1524" layer="91" />
                <label x="242.57" y="234.315" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_CHIP_SELECT_FPC_N" class="3">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN21_DISPLAY_QSPI_CHIP_SELECT_CSX" />
                <wire x1="299.72" y1="187.96" x2="292.1" y2="187.96" width="0.1524" layer="91" />
                <label x="293.37" y="188.595" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R33" gate="G$1" pin="TERMINAL_2" />
                <wire x1="241.3" y1="248.92" x2="246.38" y2="248.92" width="0.1524" layer="91" />
                <label x="242.57" y="249.555" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA2_FPC" class="3">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN22_DISPLAY_QSPI_DATA2_D0" />
                <wire x1="299.72" y1="185.42" x2="292.1" y2="185.42" width="0.1524" layer="91" />
                <label x="293.37" y="186.055" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R37" gate="G$1" pin="TERMINAL_2" />
                <wire x1="241.3" y1="187.96" x2="246.38" y2="187.96" width="0.1524" layer="91" />
                <label x="242.57" y="188.595" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA3_FPC" class="3">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN23_DISPLAY_QSPI_DATA3_D1" />
                <wire x1="299.72" y1="182.88" x2="292.1" y2="182.88" width="0.1524" layer="91" />
                <label x="293.37" y="183.515" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R38" gate="G$1" pin="TERMINAL_2" />
                <wire x1="241.3" y1="172.72" x2="246.38" y2="172.72" width="0.1524" layer="91" />
                <label x="242.57" y="173.355" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_INTERFACE_MODE_IM1" class="0">
              <segment>
                <pinref part="J4" gate="G$1" pin="PIN31_INTERFACE_MODE_IM1_HIGH" />
                <wire x1="360.68" y1="223.52" x2="368.3" y2="223.52" width="0.1524" layer="91" />
                <label x="361.95" y="224.155" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R47" gate="G$1" pin="TERMINAL_2" />
                <wire x1="335.28" y1="71.12" x2="335.28" y2="66.04" width="0.1524" layer="91" />
                <label x="335.915" y="67.31" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_CHIP_SELECT_N" class="3">
              <segment>
                <pinref part="R33" gate="G$1" pin="TERMINAL_1" />
                <wire x1="231.14" y1="248.92" x2="226.06" y2="248.92" width="0.1524" layer="91" />
                <label x="227.33" y="249.555" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_CLOCK" class="3">
              <segment>
                <pinref part="R34" gate="G$1" pin="TERMINAL_1" />
                <wire x1="231.14" y1="233.68" x2="226.06" y2="233.68" width="0.1524" layer="91" />
                <label x="227.33" y="234.315" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA0" class="3">
              <segment>
                <pinref part="R35" gate="G$1" pin="TERMINAL_1" />
                <wire x1="231.14" y1="218.44" x2="226.06" y2="218.44" width="0.1524" layer="91" />
                <label x="227.33" y="219.075" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA1" class="3">
              <segment>
                <pinref part="R36" gate="G$1" pin="TERMINAL_1" />
                <wire x1="231.14" y1="203.2" x2="226.06" y2="203.2" width="0.1524" layer="91" />
                <label x="227.33" y="203.835" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA2" class="3">
              <segment>
                <pinref part="R37" gate="G$1" pin="TERMINAL_1" />
                <wire x1="231.14" y1="187.96" x2="226.06" y2="187.96" width="0.1524" layer="91" />
                <label x="227.33" y="188.595" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_QSPI_DATA3" class="3">
              <segment>
                <pinref part="R38" gate="G$1" pin="TERMINAL_1" />
                <wire x1="231.14" y1="172.72" x2="226.06" y2="172.72" width="0.1524" layer="91" />
                <label x="227.33" y="173.355" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="DISPLAY_RESET_ACTIVE_LOW_N" class="0">
              <segment>
                <pinref part="R39" gate="G$1" pin="TERMINAL_1" />
                <wire x1="231.14" y1="157.48" x2="226.06" y2="157.48" width="0.1524" layer="91" />
                <label x="227.33" y="158.115" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
          </nets>
        </sheet>
        <sheet>
          <description>REAR_AUDIO_AND_AMBIENT_RGB — 3rd TPS2553 Soft-Start -&gt; 2x22uF -&gt; MAX98357A (6dB) -&gt; JST SM02B-GHS-TB; SN74LV1T34 -&gt; 6x SK6812MINI-E</description>
          <plain>
            <wire x1="0" y1="0" x2="419.1" y2="0" width="0.254" layer="97" />
            <wire x1="419.1" y1="0" x2="419.1" y2="297.18" width="0.254" layer="97" />
            <wire x1="419.1" y1="297.18" x2="0" y2="297.18" width="0.254" layer="97" />
            <wire x1="0" y1="297.18" x2="0" y2="0" width="0.254" layer="97" />
            <wire x1="289.56" y1="0" x2="289.56" y2="25.4" width="0.2032" layer="97" />
            <wire x1="289.56" y1="25.4" x2="419.1" y2="25.4" width="0.2032" layer="97" />
            <wire x1="289.56" y1="12.7" x2="419.1" y2="12.7" width="0.2032" layer="97" />
            <text x="292.1" y="17.78" size="2.54" layer="97">OwO Terminal S1-Audio (V3) — Sheet 4/4</text>
            <text x="292.1" y="7.62" size="2.032" layer="97">REAR_AUDIO_AND_AMBIENT_RGB</text>
            <text x="292.1" y="2.54" size="1.524" layer="97">3rd TPS2553 Soft-Start -&gt; 2x22uF -&gt; MAX98357A (6dB) -&gt; JST SM02B-GHS-TB; SN74LV1T34 -&gt; 6x SK6812MINI-E</text>
            <wire x1="5.08" y1="152.4" x2="414.02" y2="152.4" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="152.4" x2="414.02" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="292.1" x2="5.08" y2="292.1" width="0.1524" layer="97" style="shortdash" />
            <wire x1="5.08" y1="292.1" x2="5.08" y2="152.4" width="0.1524" layer="97" style="shortdash" />
            <text x="7.62" y="288.29" size="2.032" layer="97">4.1 REAR-FIRING CLASS-D AUDIO (ADR-0011 V3: 3rd TPS2553 U14 -&gt; MAX98357A U13 -&gt; JST J5)</text>
            <wire x1="5.08" y1="30.48" x2="414.02" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="30.48" x2="414.02" y2="147.32" width="0.1524" layer="97" style="shortdash" />
            <wire x1="414.02" y1="147.32" x2="5.08" y2="147.32" width="0.1524" layer="97" style="shortdash" />
            <wire x1="5.08" y1="147.32" x2="5.08" y2="30.48" width="0.1524" layer="97" style="shortdash" />
            <text x="7.62" y="143.51" size="2.032" layer="97">4.2 COPLANAR Z=4.5-6.7mm AMBIENT RGB (U9 SN74LV1T34 -&gt; 6x SK6812MINI-E D1-D6)</text>
            <text x="266.7" y="187.96" size="1.524" layer="97">Speaker: Same Sky CES-693118-34L200 (4 Ohm, 300 Hz F0, factory-sealed) + 300 Hz 2nd-order FW HPF.</text>
          </plain>
          <instances>
            <instance part="U14" gate="G$1" x="58.42" y="246.38" />
            <instance part="SUP177" gate="G$1" x="27.94" y="248.92" rot="R90" />
            <instance part="SUP178" gate="G$1" x="27.94" y="243.84" rot="R270" />
            <instance part="SUP179" gate="G$1" x="88.9" y="248.92" rot="R270" />
            <instance part="C45" gate="G$1" x="20.32" y="187.96" rot="R270" />
            <instance part="SUP180" gate="G$1" x="20.32" y="195.58" />
            <instance part="SUP181" gate="G$1" x="20.32" y="180.34" />
            <instance part="R48" gate="G$1" x="35.56" y="187.96" rot="R270" />
            <instance part="SUP182" gate="G$1" x="35.56" y="180.34" />
            <instance part="R49" gate="G$1" x="50.8" y="187.96" rot="R270" />
            <instance part="SUP183" gate="G$1" x="50.8" y="180.34" />
            <instance part="C46" gate="G$1" x="76.2" y="187.96" rot="R270" />
            <instance part="SUP184" gate="G$1" x="76.2" y="195.58" />
            <instance part="SUP185" gate="G$1" x="76.2" y="180.34" />
            <instance part="C47" gate="G$1" x="91.44" y="187.96" rot="R270" />
            <instance part="SUP186" gate="G$1" x="91.44" y="195.58" />
            <instance part="SUP187" gate="G$1" x="91.44" y="180.34" />
            <instance part="C48" gate="G$1" x="106.68" y="187.96" rot="R270" />
            <instance part="SUP188" gate="G$1" x="106.68" y="195.58" />
            <instance part="SUP189" gate="G$1" x="106.68" y="180.34" />
            <instance part="U13" gate="G$1" x="213.36" y="236.22" />
            <instance part="SUP190" gate="G$1" x="177.8" y="233.68" rot="R90" />
            <instance part="SUP191" gate="G$1" x="177.8" y="226.06" rot="R270" />
            <instance part="SUP192" gate="G$1" x="248.92" y="238.76" rot="R90" />
            <instance part="R56" gate="G$1" x="142.24" y="215.9" />
            <instance part="R52" gate="G$1" x="142.24" y="187.96" rot="R270" />
            <instance part="SUP193" gate="G$1" x="142.24" y="180.34" />
            <instance part="R53" gate="G$1" x="167.64" y="187.96" rot="R270" />
            <instance part="SUP194" gate="G$1" x="167.64" y="195.58" />
            <instance part="J5" gate="G$1" x="345.44" y="241.3" />
            <instance part="SUP195" gate="G$1" x="375.92" y="241.3" rot="R90" />
            <instance part="U9" gate="G$1" x="58.42" y="109.22" />
            <instance part="SUP196" gate="G$1" x="27.94" y="106.68" rot="R270" />
            <instance part="SUP197" gate="G$1" x="88.9" y="111.76" rot="R270" />
            <instance part="R54" gate="G$1" x="20.32" y="60.96" rot="R270" />
            <instance part="SUP198" gate="G$1" x="20.32" y="53.34" />
            <instance part="C49" gate="G$1" x="40.64" y="60.96" rot="R270" />
            <instance part="SUP199" gate="G$1" x="40.64" y="68.58" />
            <instance part="SUP200" gate="G$1" x="40.64" y="53.34" />
            <instance part="R55" gate="G$1" x="86.36" y="60.96" />
            <instance part="D1" gate="G$1" x="167.64" y="114.3" />
            <instance part="SUP201" gate="G$1" x="142.24" y="116.84" rot="R90" />
            <instance part="SUP202" gate="G$1" x="193.04" y="114.3" rot="R90" />
            <instance part="C50" gate="G$1" x="203.2" y="109.22" rot="R270" />
            <instance part="SUP203" gate="G$1" x="203.2" y="116.84" />
            <instance part="SUP204" gate="G$1" x="203.2" y="101.6" />
            <instance part="D2" gate="G$1" x="254" y="114.3" />
            <instance part="SUP205" gate="G$1" x="228.6" y="116.84" rot="R90" />
            <instance part="SUP206" gate="G$1" x="279.4" y="114.3" rot="R90" />
            <instance part="C51" gate="G$1" x="289.56" y="109.22" rot="R270" />
            <instance part="SUP207" gate="G$1" x="289.56" y="116.84" />
            <instance part="SUP208" gate="G$1" x="289.56" y="101.6" />
            <instance part="D3" gate="G$1" x="340.36" y="114.3" />
            <instance part="SUP209" gate="G$1" x="314.96" y="116.84" rot="R90" />
            <instance part="SUP210" gate="G$1" x="365.76" y="114.3" rot="R90" />
            <instance part="C52" gate="G$1" x="375.92" y="109.22" rot="R270" />
            <instance part="SUP211" gate="G$1" x="375.92" y="116.84" />
            <instance part="SUP212" gate="G$1" x="375.92" y="101.6" />
            <instance part="D4" gate="G$1" x="167.64" y="60.96" />
            <instance part="SUP213" gate="G$1" x="142.24" y="63.5" rot="R90" />
            <instance part="SUP214" gate="G$1" x="193.04" y="60.96" rot="R90" />
            <instance part="C53" gate="G$1" x="203.2" y="55.88" rot="R270" />
            <instance part="SUP215" gate="G$1" x="203.2" y="63.5" />
            <instance part="SUP216" gate="G$1" x="203.2" y="48.26" />
            <instance part="D5" gate="G$1" x="254" y="60.96" />
            <instance part="SUP217" gate="G$1" x="228.6" y="63.5" rot="R90" />
            <instance part="SUP218" gate="G$1" x="279.4" y="60.96" rot="R90" />
            <instance part="C54" gate="G$1" x="289.56" y="55.88" rot="R270" />
            <instance part="SUP219" gate="G$1" x="289.56" y="63.5" />
            <instance part="SUP220" gate="G$1" x="289.56" y="48.26" />
            <instance part="D6" gate="G$1" x="340.36" y="60.96" />
            <instance part="SUP221" gate="G$1" x="314.96" y="63.5" rot="R90" />
            <instance part="SUP222" gate="G$1" x="365.76" y="60.96" rot="R90" />
            <instance part="C55" gate="G$1" x="375.92" y="55.88" rot="R270" />
            <instance part="SUP223" gate="G$1" x="375.92" y="63.5" />
            <instance part="SUP224" gate="G$1" x="375.92" y="48.26" />
          </instances>
          <busses />
          <nets>
            <net name="USB_HOST_5V_VBUS" class="1">
              <segment>
                <pinref part="U14" gate="G$1" pin="POWER_INPUT_IN" />
                <pinref part="SUP177" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="33.02" y1="248.92" x2="27.94" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C45" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP180" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="20.32" y1="193.04" x2="20.32" y2="195.58" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U9" gate="G$1" pin="SUPPLY_VOLTAGE_5V_VCC" />
                <pinref part="SUP197" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="83.82" y1="111.76" x2="88.9" y2="111.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C49" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP199" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="40.64" y1="66.04" x2="40.64" y2="68.58" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D1" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP201" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="144.78" y1="116.84" x2="142.24" y2="116.84" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C50" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP203" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="203.2" y1="114.3" x2="203.2" y2="116.84" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D2" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP205" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="231.14" y1="116.84" x2="228.6" y2="116.84" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C51" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP207" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="289.56" y1="114.3" x2="289.56" y2="116.84" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D3" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP209" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="317.5" y1="116.84" x2="314.96" y2="116.84" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C52" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP211" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="375.92" y1="114.3" x2="375.92" y2="116.84" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D4" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP213" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="144.78" y1="63.5" x2="142.24" y2="63.5" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C53" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP215" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="203.2" y1="60.96" x2="203.2" y2="63.5" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D5" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP217" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="231.14" y1="63.5" x2="228.6" y2="63.5" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C54" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP219" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="289.56" y1="60.96" x2="289.56" y2="63.5" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D6" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP221" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="317.5" y1="63.5" x2="314.96" y2="63.5" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C55" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP223" gate="G$1" pin="USB_HOST_5V_VBUS" />
                <wire x1="375.92" y1="60.96" x2="375.92" y2="63.5" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="AUDIO_POWER_ENABLE" class="0">
              <segment>
                <pinref part="U14" gate="G$1" pin="ENABLE_ACTIVE_HIGH" />
                <wire x1="33.02" y1="246.38" x2="25.4" y2="246.38" width="0.1524" layer="91" />
                <label x="26.67" y="247.015" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="R48" gate="G$1" pin="TERMINAL_1" />
                <wire x1="35.56" y1="193.04" x2="35.56" y2="198.12" width="0.1524" layer="91" />
                <label x="36.195" y="194.31" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="GND" class="1">
              <segment>
                <pinref part="U14" gate="G$1" pin="GROUND" />
                <pinref part="SUP178" gate="G$1" pin="GND" />
                <wire x1="33.02" y1="243.84" x2="27.94" y2="243.84" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C45" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP181" gate="G$1" pin="GND" />
                <wire x1="20.32" y1="182.88" x2="20.32" y2="180.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R48" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP182" gate="G$1" pin="GND" />
                <wire x1="35.56" y1="182.88" x2="35.56" y2="180.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R49" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP183" gate="G$1" pin="GND" />
                <wire x1="50.8" y1="182.88" x2="50.8" y2="180.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C46" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP185" gate="G$1" pin="GND" />
                <wire x1="76.2" y1="182.88" x2="76.2" y2="180.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C47" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP187" gate="G$1" pin="GND" />
                <wire x1="91.44" y1="182.88" x2="91.44" y2="180.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C48" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP189" gate="G$1" pin="GND" />
                <wire x1="106.68" y1="182.88" x2="106.68" y2="180.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U13" gate="G$1" pin="GROUND_PIN3" />
                <pinref part="U13" gate="G$1" pin="GROUND_PIN11" />
                <pinref part="SUP191" gate="G$1" pin="GND" />
                <wire x1="180.34" y1="226.06" x2="180.34" y2="228.6" width="0.1524" layer="91" />
                <wire x1="185.42" y1="228.6" x2="180.34" y2="228.6" width="0.1524" layer="91" />
                <wire x1="185.42" y1="226.06" x2="180.34" y2="226.06" width="0.1524" layer="91" />
                <wire x1="180.34" y1="226.06" x2="177.8" y2="226.06" width="0.1524" layer="91" />
                <junction x="180.34" y="226.06" />
              </segment>
              <segment>
                <pinref part="U13" gate="G$1" pin="GROUND_PIN15" />
                <pinref part="U13" gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" />
                <pinref part="SUP192" gate="G$1" pin="GND" />
                <wire x1="246.38" y1="238.76" x2="246.38" y2="241.3" width="0.1524" layer="91" />
                <wire x1="241.3" y1="241.3" x2="246.38" y2="241.3" width="0.1524" layer="91" />
                <wire x1="241.3" y1="238.76" x2="246.38" y2="238.76" width="0.1524" layer="91" />
                <wire x1="246.38" y1="238.76" x2="248.92" y2="238.76" width="0.1524" layer="91" />
                <junction x="246.38" y="238.76" />
              </segment>
              <segment>
                <pinref part="R52" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP193" gate="G$1" pin="GND" />
                <wire x1="142.24" y1="182.88" x2="142.24" y2="180.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J5" gate="G$1" pin="MOUNTING_TAB_LEFT_M1" />
                <pinref part="J5" gate="G$1" pin="MOUNTING_TAB_RIGHT_M2" />
                <pinref part="SUP195" gate="G$1" pin="GND" />
                <wire x1="373.38" y1="241.3" x2="373.38" y2="243.84" width="0.1524" layer="91" />
                <wire x1="368.3" y1="243.84" x2="373.38" y2="243.84" width="0.1524" layer="91" />
                <wire x1="368.3" y1="241.3" x2="373.38" y2="241.3" width="0.1524" layer="91" />
                <wire x1="373.38" y1="241.3" x2="375.92" y2="241.3" width="0.1524" layer="91" />
                <junction x="373.38" y="241.3" />
              </segment>
              <segment>
                <pinref part="U9" gate="G$1" pin="GROUND" />
                <pinref part="SUP196" gate="G$1" pin="GND" />
                <wire x1="33.02" y1="106.68" x2="27.94" y2="106.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R54" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP198" gate="G$1" pin="GND" />
                <wire x1="20.32" y1="55.88" x2="20.32" y2="53.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C49" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP200" gate="G$1" pin="GND" />
                <wire x1="40.64" y1="55.88" x2="40.64" y2="53.34" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D1" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP202" gate="G$1" pin="GND" />
                <wire x1="190.5" y1="114.3" x2="193.04" y2="114.3" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C50" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP204" gate="G$1" pin="GND" />
                <wire x1="203.2" y1="104.14" x2="203.2" y2="101.6" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D2" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP206" gate="G$1" pin="GND" />
                <wire x1="276.86" y1="114.3" x2="279.4" y2="114.3" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C51" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP208" gate="G$1" pin="GND" />
                <wire x1="289.56" y1="104.14" x2="289.56" y2="101.6" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D3" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP210" gate="G$1" pin="GND" />
                <wire x1="363.22" y1="114.3" x2="365.76" y2="114.3" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C52" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP212" gate="G$1" pin="GND" />
                <wire x1="375.92" y1="104.14" x2="375.92" y2="101.6" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D4" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP214" gate="G$1" pin="GND" />
                <wire x1="190.5" y1="60.96" x2="193.04" y2="60.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C53" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP216" gate="G$1" pin="GND" />
                <wire x1="203.2" y1="50.8" x2="203.2" y2="48.26" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D5" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP218" gate="G$1" pin="GND" />
                <wire x1="276.86" y1="60.96" x2="279.4" y2="60.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C54" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP220" gate="G$1" pin="GND" />
                <wire x1="289.56" y1="50.8" x2="289.56" y2="48.26" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D6" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP222" gate="G$1" pin="GND" />
                <wire x1="363.22" y1="60.96" x2="365.76" y2="60.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C55" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP224" gate="G$1" pin="GND" />
                <wire x1="375.92" y1="50.8" x2="375.92" y2="48.26" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="AUDIO_AMPLIFIER_5V" class="1">
              <segment>
                <pinref part="U14" gate="G$1" pin="POWER_OUTPUT_OUT" />
                <pinref part="SUP179" gate="G$1" pin="AUDIO_AMPLIFIER_5V" />
                <wire x1="83.82" y1="248.92" x2="88.9" y2="248.92" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C46" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP184" gate="G$1" pin="AUDIO_AMPLIFIER_5V" />
                <wire x1="76.2" y1="193.04" x2="76.2" y2="195.58" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C47" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP186" gate="G$1" pin="AUDIO_AMPLIFIER_5V" />
                <wire x1="91.44" y1="193.04" x2="91.44" y2="195.58" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C48" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP188" gate="G$1" pin="AUDIO_AMPLIFIER_5V" />
                <wire x1="106.68" y1="193.04" x2="106.68" y2="195.58" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U13" gate="G$1" pin="POWER_SUPPLY_5V_VDD_P7" />
                <pinref part="U13" gate="G$1" pin="POWER_SUPPLY_5V_VDD_P8" />
                <pinref part="SUP190" gate="G$1" pin="AUDIO_AMPLIFIER_5V" />
                <wire x1="180.34" y1="231.14" x2="180.34" y2="233.68" width="0.1524" layer="91" />
                <wire x1="185.42" y1="233.68" x2="180.34" y2="233.68" width="0.1524" layer="91" />
                <wire x1="185.42" y1="231.14" x2="180.34" y2="231.14" width="0.1524" layer="91" />
                <wire x1="180.34" y1="233.68" x2="177.8" y2="233.68" width="0.1524" layer="91" />
                <junction x="180.34" y="233.68" />
              </segment>
              <segment>
                <pinref part="R53" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP194" gate="G$1" pin="AUDIO_AMPLIFIER_5V" />
                <wire x1="167.64" y1="193.04" x2="167.64" y2="195.58" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="AUDIO_POWER_SWITCH_ILIM_NODE" class="0">
              <segment>
                <pinref part="U14" gate="G$1" pin="CURRENT_LIMIT_SET_ILIM" />
                <wire x1="83.82" y1="243.84" x2="91.44" y2="243.84" width="0.1524" layer="91" />
                <label x="85.09" y="244.475" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R49" gate="G$1" pin="TERMINAL_1" />
                <wire x1="50.8" y1="193.04" x2="50.8" y2="198.12" width="0.1524" layer="91" />
                <label x="51.435" y="194.31" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AUDIO_I2S_SERIAL_DATA_IN" class="0">
              <segment>
                <pinref part="U13" gate="G$1" pin="I2S_SERIAL_DATA_INPUT_DIN" />
                <wire x1="185.42" y1="246.38" x2="177.8" y2="246.38" width="0.1524" layer="91" />
                <label x="179.07" y="247.015" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="AUDIO_I2S_BIT_CLOCK" class="0">
              <segment>
                <pinref part="U13" gate="G$1" pin="I2S_BIT_CLOCK_BCLK" />
                <wire x1="185.42" y1="243.84" x2="177.8" y2="243.84" width="0.1524" layer="91" />
                <label x="179.07" y="244.475" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="AUDIO_I2S_WORD_SELECT_LRCLK" class="0">
              <segment>
                <pinref part="U13" gate="G$1" pin="I2S_LEFT_RIGHT_CLOCK_LRCLK" />
                <wire x1="185.42" y1="241.3" x2="177.8" y2="241.3" width="0.1524" layer="91" />
                <label x="179.07" y="241.935" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="AUDIO_AMPLIFIER_SD_MODE_PIN" class="0">
              <segment>
                <pinref part="U13" gate="G$1" pin="SHUTDOWN_AND_CHANNEL_SD_MODE" />
                <wire x1="185.42" y1="238.76" x2="177.8" y2="238.76" width="0.1524" layer="91" />
                <label x="179.07" y="239.395" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R56" gate="G$1" pin="TERMINAL_2" />
                <wire x1="147.32" y1="215.9" x2="152.4" y2="215.9" width="0.1524" layer="91" />
                <label x="148.59" y="216.535" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R52" gate="G$1" pin="TERMINAL_1" />
                <wire x1="142.24" y1="193.04" x2="142.24" y2="198.12" width="0.1524" layer="91" />
                <label x="142.875" y="194.31" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AUDIO_AMPLIFIER_GAIN_SELECT" class="0">
              <segment>
                <pinref part="U13" gate="G$1" pin="GAIN_AND_TDM_SLOT_SELECT" />
                <wire x1="185.42" y1="236.22" x2="177.8" y2="236.22" width="0.1524" layer="91" />
                <label x="179.07" y="236.855" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R53" gate="G$1" pin="TERMINAL_2" />
                <wire x1="167.64" y1="182.88" x2="167.64" y2="177.8" width="0.1524" layer="91" />
                <label x="168.275" y="179.07" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AUDIO_SPEAKER_OUTPUT_POSITIVE" class="4">
              <segment>
                <pinref part="U13" gate="G$1" pin="SPEAKER_CLASS_D_OUTPUT_POSITIVE" />
                <wire x1="241.3" y1="246.38" x2="248.92" y2="246.38" width="0.1524" layer="91" />
                <label x="242.57" y="247.015" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J5" gate="G$1" pin="SPEAKER_POSITIVE_PIN1" />
                <wire x1="322.58" y1="243.84" x2="314.96" y2="243.84" width="0.1524" layer="91" />
                <label x="316.23" y="244.475" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AUDIO_SPEAKER_OUTPUT_NEGATIVE" class="4">
              <segment>
                <pinref part="U13" gate="G$1" pin="SPEAKER_CLASS_D_OUTPUT_NEGATIVE" />
                <wire x1="241.3" y1="243.84" x2="248.92" y2="243.84" width="0.1524" layer="91" />
                <label x="242.57" y="244.475" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J5" gate="G$1" pin="SPEAKER_NEGATIVE_PIN2" />
                <wire x1="322.58" y1="241.3" x2="314.96" y2="241.3" width="0.1524" layer="91" />
                <label x="316.23" y="241.935" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AUDIO_AMPLIFIER_SD_MODE" class="0">
              <segment>
                <pinref part="R56" gate="G$1" pin="TERMINAL_1" />
                <wire x1="137.16" y1="215.9" x2="132.08" y2="215.9" width="0.1524" layer="91" />
                <label x="133.35" y="216.535" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_DATA_3V3" class="0">
              <segment>
                <pinref part="U9" gate="G$1" pin="LOGIC_INPUT_3V3_A" />
                <wire x1="33.02" y1="111.76" x2="25.4" y2="111.76" width="0.1524" layer="91" />
                <label x="26.67" y="112.395" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="R54" gate="G$1" pin="TERMINAL_1" />
                <wire x1="20.32" y1="66.04" x2="20.32" y2="71.12" width="0.1524" layer="91" />
                <label x="20.955" y="67.31" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_LEVEL_SHIFTER_OUT" class="0">
              <segment>
                <pinref part="U9" gate="G$1" pin="LEVEL_SHIFTED_OUTPUT_5V_Y" />
                <wire x1="83.82" y1="109.22" x2="91.44" y2="109.22" width="0.1524" layer="91" />
                <label x="85.09" y="109.855" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R55" gate="G$1" pin="TERMINAL_1" />
                <wire x1="81.28" y1="60.96" x2="76.2" y2="60.96" width="0.1524" layer="91" />
                <label x="77.47" y="61.595" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_DATA_5V" class="0">
              <segment>
                <pinref part="R55" gate="G$1" pin="TERMINAL_2" />
                <wire x1="91.44" y1="60.96" x2="96.52" y2="60.96" width="0.1524" layer="91" />
                <label x="92.71" y="61.595" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D1" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="144.78" y1="114.3" x2="139.7" y2="114.3" width="0.1524" layer="91" />
                <label x="140.97" y="114.935" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_LED1_TO_LED2" class="0">
              <segment>
                <pinref part="D1" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="190.5" y1="116.84" x2="195.58" y2="116.84" width="0.1524" layer="91" />
                <label x="191.77" y="117.475" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D2" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="231.14" y1="114.3" x2="226.06" y2="114.3" width="0.1524" layer="91" />
                <label x="227.33" y="114.935" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_LED2_TO_LED3" class="0">
              <segment>
                <pinref part="D2" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="276.86" y1="116.84" x2="281.94" y2="116.84" width="0.1524" layer="91" />
                <label x="278.13" y="117.475" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D3" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="317.5" y1="114.3" x2="312.42" y2="114.3" width="0.1524" layer="91" />
                <label x="313.69" y="114.935" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_LED3_TO_LED4" class="0">
              <segment>
                <pinref part="D3" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="363.22" y1="116.84" x2="368.3" y2="116.84" width="0.1524" layer="91" />
                <label x="364.49" y="117.475" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D4" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="144.78" y1="60.96" x2="139.7" y2="60.96" width="0.1524" layer="91" />
                <label x="140.97" y="61.595" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_LED4_TO_LED5" class="0">
              <segment>
                <pinref part="D4" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="190.5" y1="63.5" x2="195.58" y2="63.5" width="0.1524" layer="91" />
                <label x="191.77" y="64.135" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D5" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="231.14" y1="60.96" x2="226.06" y2="60.96" width="0.1524" layer="91" />
                <label x="227.33" y="61.595" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_LED5_TO_LED6" class="0">
              <segment>
                <pinref part="D5" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="276.86" y1="63.5" x2="281.94" y2="63.5" width="0.1524" layer="91" />
                <label x="278.13" y="64.135" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D6" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="317.5" y1="60.96" x2="312.42" y2="60.96" width="0.1524" layer="91" />
                <label x="313.69" y="61.595" size="1.27" layer="95" />
              </segment>
            </net>
          </nets>
        </sheet>
      </sheets>
    </schematic>
  </drawing>
</eagle>

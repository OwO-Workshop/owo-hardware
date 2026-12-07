<?xml version='1.0' encoding='utf-8'?>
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
            <package name="KAILH_CPG151101S11_MX_5PIN_HOTSWAP">
              <description>Kailh CPG151101S11 5-pin Cherry MX hot-swap socket per KHA-PG1511-094EN p.1 / KH-PS1607-10 p.9 &amp; Cherry MX spec p.2. Place unmirrored (R0 on Top): Top-View south-facing 5-pin NPTH holes (Ø4.00 center, 2x Ø1.70 stabilizers, 2x Ø3.00 socket bosses) + Bottom-copper (layer 16) SMD pads 2.55x2.50 @ (-7.36,+2.54) and (+6.09,+5.08) (13.45 mm pitch, 0.775 mm hole clearance). PCBA CPL GATE (#29): Export CPL with Layer=Bottom and nozzle centroid offset (-0.635, +3.81 mm) from MX stem origin. Locked baseline switch: RGB-transparent Cherry MX2A-G1NA (3-pin, supported by 1.5 mm FR-4 plate) or TTC Silent Bluish White V2.</description>
              <hole x="0" y="0" drill="4" />
              <hole x="-5.08" y="0" drill="1.7" />
              <hole x="5.08" y="0" drill="1.7" />
              <hole x="-3.81" y="2.54" drill="3" />
              <hole x="2.54" y="5.08" drill="3" />
              <smd name="1" x="-7.36" y="2.54" dx="2.55" dy="2.5" layer="16" />
              <smd name="2" x="6.09" y="5.08" dx="2.55" dy="2.5" layer="16" />
              <wire x1="-7" y1="-7" x2="7" y2="-7" width="0.12" layer="51" />
              <wire x1="7" y1="-7" x2="7" y2="7" width="0.12" layer="51" />
              <wire x1="7" y1="7" x2="-7" y2="7" width="0.12" layer="51" />
              <wire x1="-7" y1="7" x2="-7" y2="-7" width="0.12" layer="51" />
              <wire x1="-9.1" y1="-9.1" x2="9.1" y2="-9.1" width="0.08" layer="39" />
              <wire x1="9.1" y1="-9.1" x2="9.1" y2="9.1" width="0.08" layer="39" />
              <wire x1="9.1" y1="9.1" x2="-9.1" y2="9.1" width="0.08" layer="39" />
              <wire x1="-9.1" y1="9.1" x2="-9.1" y2="-9.1" width="0.08" layer="39" />
              <wire x1="-6.085" y1="0.25" x2="4.815" y2="0.25" width="0.12" layer="52" />
              <wire x1="4.815" y1="0.25" x2="4.815" y2="7.35" width="0.12" layer="52" />
              <wire x1="4.815" y1="7.35" x2="-6.085" y2="7.35" width="0.12" layer="52" />
              <wire x1="-6.085" y1="7.35" x2="-6.085" y2="0.25" width="0.12" layer="52" />
              <wire x1="-5.85" y1="0.45" x2="4.55" y2="0.45" width="0.15" layer="22" />
              <wire x1="4.55" y1="0.45" x2="4.55" y2="7.15" width="0.15" layer="22" />
              <wire x1="4.55" y1="7.15" x2="-5.85" y2="7.15" width="0.15" layer="22" />
              <wire x1="-5.85" y1="7.15" x2="-5.85" y2="0.45" width="0.15" layer="22" />
              <wire x1="-9" y1="0" x2="7.75" y2="0" width="0.08" layer="40" />
              <wire x1="7.75" y1="0" x2="7.75" y2="7.75" width="0.08" layer="40" />
              <wire x1="7.75" y1="7.75" x2="-9" y2="7.75" width="0.08" layer="40" />
              <wire x1="-9" y1="7.75" x2="-9" y2="0" width="0.08" layer="40" />
              <text x="0" y="9.6" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-9.6" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
              <text x="-0.635" y="7.95" size="0.8" layer="26" align="bottom-center">&gt;NAME</text>
            </package>
            <package name="MILL_MAX_399_5PIN_RA_TARGET_THT">
              <description>Mill-Max 399-10-105-10-008000 5-pin 2.54 mm R/A THT flat gold target strip (ADR-0012: Pin #1940, NOT -009000!, 0.457 mm tail, Ø0.68 mm PTH / Ø1.50 mm pad, asymmetric +Y target face @ Y=+5.588 mm opposite 829's -Y plungers for 1-to-1 R0 mating). Target centerline Z_pogo = 10.17 mm (1.27 mm above Z=8.90 mm PCB top; 11.44 mm insulator top).</description>
              <pad name="1" x="-5.08" y="0" drill="0.68" diameter="1.5" shape="square" />
              <pad name="2" x="-2.54" y="0" drill="0.68" diameter="1.5" shape="round" />
              <pad name="3" x="0" y="0" drill="0.68" diameter="1.5" shape="round" />
              <pad name="4" x="2.54" y="0" drill="0.68" diameter="1.5" shape="round" />
              <pad name="5" x="5.08" y="0" drill="0.68" diameter="1.5" shape="round" />
              <wire x1="-5.4" y1="0" x2="5.4" y2="0" width="0.12" layer="51" />
              <wire x1="5.4" y1="0" x2="5.4" y2="2.794" width="0.12" layer="51" />
              <wire x1="-5.4" y1="2.794" x2="-5.4" y2="0" width="0.12" layer="51" />
              <wire x1="-6.35" y1="2.794" x2="6.35" y2="2.794" width="0.12" layer="51" />
              <wire x1="6.35" y1="2.794" x2="6.35" y2="5.588" width="0.12" layer="51" />
              <wire x1="6.35" y1="5.588" x2="-6.35" y2="5.588" width="0.12" layer="51" />
              <wire x1="-6.35" y1="5.588" x2="-6.35" y2="2.794" width="0.12" layer="51" />
              <text x="0" y="4.2" size="0.8" layer="48" align="center">MATING_TARGET_FACE_+Y</text>
              <wire x1="0" y1="3.1" x2="0" y2="5.2" width="0.15" layer="21" />
              <wire x1="-0.7" y1="4.5" x2="0" y2="5.2" width="0.15" layer="21" />
              <wire x1="0.7" y1="4.5" x2="0" y2="5.2" width="0.15" layer="21" />
              <wire x1="-6.85" y1="-1.1" x2="6.85" y2="-1.1" width="0.08" layer="39" />
              <wire x1="6.85" y1="-1.1" x2="6.85" y2="6.1" width="0.08" layer="39" />
              <wire x1="6.85" y1="6.1" x2="-6.85" y2="6.1" width="0.08" layer="39" />
              <wire x1="-6.85" y1="6.1" x2="-6.85" y2="-1.1" width="0.08" layer="39" />
              <circle x="-5.08" y="-1.45" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="6.55" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-1.85" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="MOUNTING_HOLE_M2_0_NPTH_2P2MM">
              <description>OwO Pad M2.0 clearance NPTH mounting hole (Ø2.20 mm drill, Ø4.80 mm keepout &amp; L1/L4 copper restrict).</description>
              <hole x="0" y="0" drill="2.2" />
              <circle x="0" y="0" radius="2.1" width="0.15" layer="21" />
              <circle x="0" y="0" radius="2.4" width="0.1" layer="39" />
              <circle x="0" y="0" radius="2.4" width="0" layer="41" />
              <circle x="0" y="0" radius="2.4" width="0" layer="42" />
              <text x="0" y="2.7" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
            </package>
            <package name="OPTICAL_FIDUCIAL_ENIG_1P0MM">
              <description>PCBWay optical alignment fiducial (Ø1.00 mm ENIG copper, Ø2.00 mm tStop, Ø3.00 mm keepout &amp; tRestrict).</description>
              <smd name="FID" x="0" y="0" dx="1" dy="1" layer="1" roundness="100" stop="no" cream="no" />
              <circle x="0" y="0" radius="1" width="0" layer="29" />
              <circle x="0" y="0" radius="1.5" width="0.1" layer="39" />
              <circle x="0" y="0" radius="1.5" width="0" layer="41" />
              <text x="0" y="1.75" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
            </package>
            <package name="QFN56_7X7MM_0P40MM_RP2040_GANG_MASK">
              <description>Raspberry Pi RP2040 QFN-56 (7.0x7.0 mm, 0.40 mm pitch) per Datasheet Fig 168 p.585. 3.20x3.20 mm GND EPAD (Pin 57) w/ 2x2 window-pane paste + gang-opened tStop per row for matte-black LPI.</description>
              <smd name="1" x="-3.4375" y="2.6" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="2.51" x2="-3.02" y2="2.69" layer="31" />
              <smd name="15" x="-2.6" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-2.69" y1="-3.855" x2="-2.51" y2="-3.02" layer="31" />
              <smd name="29" x="3.4375" y="-2.6" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="-2.69" x2="3.855" y2="-2.51" layer="31" />
              <smd name="43" x="2.6" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="2.51" y1="3.02" x2="2.69" y2="3.855" layer="31" />
              <smd name="2" x="-3.4375" y="2.2" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="2.11" x2="-3.02" y2="2.29" layer="31" />
              <smd name="16" x="-2.2" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-2.29" y1="-3.855" x2="-2.11" y2="-3.02" layer="31" />
              <smd name="30" x="3.4375" y="-2.2" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="-2.29" x2="3.855" y2="-2.11" layer="31" />
              <smd name="44" x="2.2" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="2.11" y1="3.02" x2="2.29" y2="3.855" layer="31" />
              <smd name="3" x="-3.4375" y="1.8" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="1.71" x2="-3.02" y2="1.89" layer="31" />
              <smd name="17" x="-1.8" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-1.89" y1="-3.855" x2="-1.71" y2="-3.02" layer="31" />
              <smd name="31" x="3.4375" y="-1.8" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="-1.89" x2="3.855" y2="-1.71" layer="31" />
              <smd name="45" x="1.8" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="1.71" y1="3.02" x2="1.89" y2="3.855" layer="31" />
              <smd name="4" x="-3.4375" y="1.4" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="1.31" x2="-3.02" y2="1.49" layer="31" />
              <smd name="18" x="-1.4" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-1.49" y1="-3.855" x2="-1.31" y2="-3.02" layer="31" />
              <smd name="32" x="3.4375" y="-1.4" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="-1.49" x2="3.855" y2="-1.31" layer="31" />
              <smd name="46" x="1.4" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="1.31" y1="3.02" x2="1.49" y2="3.855" layer="31" />
              <smd name="5" x="-3.4375" y="1" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="0.91" x2="-3.02" y2="1.09" layer="31" />
              <smd name="19" x="-1" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-1.09" y1="-3.855" x2="-0.91" y2="-3.02" layer="31" />
              <smd name="33" x="3.4375" y="-1" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="-1.09" x2="3.855" y2="-0.91" layer="31" />
              <smd name="47" x="1" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="0.91" y1="3.02" x2="1.09" y2="3.855" layer="31" />
              <smd name="6" x="-3.4375" y="0.6" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="0.51" x2="-3.02" y2="0.69" layer="31" />
              <smd name="20" x="-0.6" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-0.69" y1="-3.855" x2="-0.51" y2="-3.02" layer="31" />
              <smd name="34" x="3.4375" y="-0.6" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="-0.69" x2="3.855" y2="-0.51" layer="31" />
              <smd name="48" x="0.6" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="0.51" y1="3.02" x2="0.69" y2="3.855" layer="31" />
              <smd name="7" x="-3.4375" y="0.2" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="0.11" x2="-3.02" y2="0.29" layer="31" />
              <smd name="21" x="-0.2" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-0.29" y1="-3.855" x2="-0.11" y2="-3.02" layer="31" />
              <smd name="35" x="3.4375" y="-0.2" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="-0.29" x2="3.855" y2="-0.11" layer="31" />
              <smd name="49" x="0.2" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="0.11" y1="3.02" x2="0.29" y2="3.855" layer="31" />
              <smd name="8" x="-3.4375" y="-0.2" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="-0.29" x2="-3.02" y2="-0.11" layer="31" />
              <smd name="22" x="0.2" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="0.11" y1="-3.855" x2="0.29" y2="-3.02" layer="31" />
              <smd name="36" x="3.4375" y="0.2" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="0.11" x2="3.855" y2="0.29" layer="31" />
              <smd name="50" x="-0.2" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-0.29" y1="3.02" x2="-0.11" y2="3.855" layer="31" />
              <smd name="9" x="-3.4375" y="-0.6" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="-0.69" x2="-3.02" y2="-0.51" layer="31" />
              <smd name="23" x="0.6" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="0.51" y1="-3.855" x2="0.69" y2="-3.02" layer="31" />
              <smd name="37" x="3.4375" y="0.6" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="0.51" x2="3.855" y2="0.69" layer="31" />
              <smd name="51" x="-0.6" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-0.69" y1="3.02" x2="-0.51" y2="3.855" layer="31" />
              <smd name="10" x="-3.4375" y="-1" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="-1.09" x2="-3.02" y2="-0.91" layer="31" />
              <smd name="24" x="1" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="0.91" y1="-3.855" x2="1.09" y2="-3.02" layer="31" />
              <smd name="38" x="3.4375" y="1" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="0.91" x2="3.855" y2="1.09" layer="31" />
              <smd name="52" x="-1" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-1.09" y1="3.02" x2="-0.91" y2="3.855" layer="31" />
              <smd name="11" x="-3.4375" y="-1.4" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="-1.49" x2="-3.02" y2="-1.31" layer="31" />
              <smd name="25" x="1.4" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="1.31" y1="-3.855" x2="1.49" y2="-3.02" layer="31" />
              <smd name="39" x="3.4375" y="1.4" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="1.31" x2="3.855" y2="1.49" layer="31" />
              <smd name="53" x="-1.4" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-1.49" y1="3.02" x2="-1.31" y2="3.855" layer="31" />
              <smd name="12" x="-3.4375" y="-1.8" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="-1.89" x2="-3.02" y2="-1.71" layer="31" />
              <smd name="26" x="1.8" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="1.71" y1="-3.855" x2="1.89" y2="-3.02" layer="31" />
              <smd name="40" x="3.4375" y="1.8" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="1.71" x2="3.855" y2="1.89" layer="31" />
              <smd name="54" x="-1.8" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-1.89" y1="3.02" x2="-1.71" y2="3.855" layer="31" />
              <smd name="13" x="-3.4375" y="-2.2" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="-2.29" x2="-3.02" y2="-2.11" layer="31" />
              <smd name="27" x="2.2" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="2.11" y1="-3.855" x2="2.29" y2="-3.02" layer="31" />
              <smd name="41" x="3.4375" y="2.2" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="2.11" x2="3.855" y2="2.29" layer="31" />
              <smd name="55" x="-2.2" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-2.29" y1="3.02" x2="-2.11" y2="3.855" layer="31" />
              <smd name="14" x="-3.4375" y="-2.6" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-3.855" y1="-2.69" x2="-3.02" y2="-2.51" layer="31" />
              <smd name="28" x="2.6" y="-3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="2.51" y1="-3.855" x2="2.69" y2="-3.02" layer="31" />
              <smd name="42" x="3.4375" y="2.6" dx="0.875" dy="0.2" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="3.02" y1="2.51" x2="3.855" y2="2.69" layer="31" />
              <smd name="56" x="-2.6" y="3.4375" dx="0.2" dy="0.875" layer="1" roundness="25" stop="no" cream="no" />
              <rectangle x1="-2.69" y1="3.02" x2="-2.51" y2="3.855" layer="31" />
              <rectangle x1="-3.925" y1="-2.75" x2="-2.95" y2="2.75" layer="29" />
              <rectangle x1="2.95" y1="-2.75" x2="3.925" y2="2.75" layer="29" />
              <rectangle x1="-2.75" y1="-3.925" x2="2.75" y2="-2.95" layer="29" />
              <rectangle x1="-2.75" y1="2.95" x2="2.75" y2="3.925" layer="29" />
              <smd name="57" x="0" y="0" dx="3.2" dy="3.2" layer="1" cream="no" />
              <rectangle x1="-1.3457" y1="-1.3457" x2="-0.1272" y2="-0.1272" layer="31" />
              <rectangle x1="-1.3457" y1="0.1272" x2="-0.1272" y2="1.3457" layer="31" />
              <rectangle x1="0.1272" y1="-1.3457" x2="1.3457" y2="-0.1272" layer="31" />
              <rectangle x1="0.1272" y1="0.1272" x2="1.3457" y2="1.3457" layer="31" />
              <wire x1="-3.5" y1="-3.5" x2="3.5" y2="-3.5" width="0.12" layer="51" />
              <wire x1="3.5" y1="-3.5" x2="3.5" y2="3.5" width="0.12" layer="51" />
              <wire x1="3.5" y1="3.5" x2="-3.5" y2="3.5" width="0.12" layer="51" />
              <wire x1="-3.5" y1="3.5" x2="-3.5" y2="-3.5" width="0.12" layer="51" />
              <wire x1="-4.175" y1="-4.175" x2="4.175" y2="-4.175" width="0.08" layer="39" />
              <wire x1="4.175" y1="-4.175" x2="4.175" y2="4.175" width="0.08" layer="39" />
              <wire x1="4.175" y1="4.175" x2="-4.175" y2="4.175" width="0.08" layer="39" />
              <wire x1="-4.175" y1="4.175" x2="-4.175" y2="-4.175" width="0.08" layer="39" />
              <circle x="-4.225" y="4.225" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="4.725" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-4.725" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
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
            <package name="SOP8_208MIL_WIDE_1P27MM_PITCH">
              <description>208-mil wide SOP-8 (5.28 mm body, 7.90 mm lead span, 1.27 mm pitch, ±4.65 mm courtyard) for GigaDevice GD25Q16ESIGR and 100% drop-in 2nd-source Winbond W25Q128JVSIQ (NOT 150-mil narrow SOP-8).</description>
              <smd name="1" x="-3.5" y="1.905" dx="1.8" dy="0.65" layer="1" />
              <smd name="8" x="3.5" y="1.905" dx="1.8" dy="0.65" layer="1" />
              <smd name="2" x="-3.5" y="0.635" dx="1.8" dy="0.65" layer="1" />
              <smd name="7" x="3.5" y="0.635" dx="1.8" dy="0.65" layer="1" />
              <smd name="3" x="-3.5" y="-0.635" dx="1.8" dy="0.65" layer="1" />
              <smd name="6" x="3.5" y="-0.635" dx="1.8" dy="0.65" layer="1" />
              <smd name="4" x="-3.5" y="-1.905" dx="1.8" dy="0.65" layer="1" />
              <smd name="5" x="3.5" y="-1.905" dx="1.8" dy="0.65" layer="1" />
              <wire x1="-2.65" y1="-2.65" x2="2.65" y2="-2.65" width="0.12" layer="51" />
              <wire x1="2.65" y1="-2.65" x2="2.65" y2="2.65" width="0.12" layer="51" />
              <wire x1="2.65" y1="2.65" x2="-2.65" y2="2.65" width="0.12" layer="51" />
              <wire x1="-2.65" y1="2.65" x2="-2.65" y2="-2.65" width="0.12" layer="51" />
              <wire x1="-4.65" y1="-3.25" x2="4.65" y2="-3.25" width="0.08" layer="39" />
              <wire x1="4.65" y1="-3.25" x2="4.65" y2="3.25" width="0.08" layer="39" />
              <wire x1="4.65" y1="3.25" x2="-4.65" y2="3.25" width="0.08" layer="39" />
              <wire x1="-4.65" y1="3.25" x2="-4.65" y2="-3.25" width="0.08" layer="39" />
              <circle x="-4.85" y="2.45" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="3.8" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-3.8" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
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
            <package name="SOT583_DRL0008A_NO_EPAD">
              <description>Texas Instruments DRL0008A SOT-583 8-pin (1.6x2.1x0.60 mm, 0.50 mm pitch) per ti-tps2116.pdf p.23. STRICTLY NO EXPOSED THERMAL PAD.</description>
              <smd name="1" x="-0.74" y="0.75" dx="0.67" dy="0.3" layer="1" roundness="20" />
              <smd name="8" x="0.74" y="0.75" dx="0.67" dy="0.3" layer="1" roundness="20" />
              <smd name="2" x="-0.74" y="0.25" dx="0.67" dy="0.3" layer="1" roundness="20" />
              <smd name="7" x="0.74" y="0.25" dx="0.67" dy="0.3" layer="1" roundness="20" />
              <smd name="3" x="-0.74" y="-0.25" dx="0.67" dy="0.3" layer="1" roundness="20" />
              <smd name="6" x="0.74" y="-0.25" dx="0.67" dy="0.3" layer="1" roundness="20" />
              <smd name="4" x="-0.74" y="-0.75" dx="0.67" dy="0.3" layer="1" roundness="20" />
              <smd name="5" x="0.74" y="-0.75" dx="0.67" dy="0.3" layer="1" roundness="20" />
              <wire x1="-0.8" y1="-1.05" x2="0.8" y2="-1.05" width="0.12" layer="51" />
              <wire x1="0.8" y1="-1.05" x2="0.8" y2="1.05" width="0.12" layer="51" />
              <wire x1="0.8" y1="1.05" x2="-0.8" y2="1.05" width="0.12" layer="51" />
              <wire x1="-0.8" y1="1.05" x2="-0.8" y2="-1.05" width="0.12" layer="51" />
              <wire x1="-1.2" y1="-1.45" x2="1.2" y2="-1.45" width="0.08" layer="39" />
              <wire x1="1.2" y1="-1.45" x2="1.2" y2="1.45" width="0.08" layer="39" />
              <wire x1="1.2" y1="1.45" x2="-1.2" y2="1.45" width="0.08" layer="39" />
              <wire x1="-1.2" y1="1.45" x2="-1.2" y2="-1.45" width="0.08" layer="39" />
              <circle x="-1.5" y="1.2" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
            <package name="TEST_PAD_ENIG_1P6MM_DNP">
              <description>Unpopulated Ø1.60 mm ENIG bench recovery/SWD test pad (DNP; place on &gt;=2.54 mm pitch).</description>
              <smd name="1" x="0" y="0" dx="1.6" dy="1.6" layer="1" roundness="100" cream="no" />
              <circle x="0" y="0" radius="1.15" width="0.15" layer="21" />
              <circle x="0" y="0" radius="1.25" width="0.08" layer="39" />
              <text x="0" y="1.5" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
            </package>
            <package name="UQFN10_RSE0010A_GANG_MASK">
              <description>Texas Instruments RSE0010A UQFN-10 (1.5x2.0x0.55 mm) per ti-ts3usb221a.pdf p.25. 4 pads/side (0.50 mm pitch, X=±0.675) + 2 end pads (Pins 5,10 @ Y=±0.90), NO thermal pad, gang-opened tStop, 0.18 mm side paste (AR=0.663).</description>
              <smd name="1" x="-0.675" y="0.75" dx="0.55" dy="0.25" layer="1" roundness="20" stop="no" cream="no" />
              <rectangle x1="-0.92" y1="0.66" x2="-0.43" y2="0.84" layer="31" />
              <smd name="9" x="0.675" y="0.75" dx="0.55" dy="0.25" layer="1" roundness="20" stop="no" cream="no" />
              <rectangle x1="0.43" y1="0.66" x2="0.92" y2="0.84" layer="31" />
              <smd name="2" x="-0.675" y="0.25" dx="0.55" dy="0.2" layer="1" roundness="20" stop="no" cream="no" />
              <rectangle x1="-0.92" y1="0.16" x2="-0.43" y2="0.34" layer="31" />
              <smd name="8" x="0.675" y="0.25" dx="0.55" dy="0.2" layer="1" roundness="20" stop="no" cream="no" />
              <rectangle x1="0.43" y1="0.16" x2="0.92" y2="0.34" layer="31" />
              <smd name="3" x="-0.675" y="-0.25" dx="0.55" dy="0.2" layer="1" roundness="20" stop="no" cream="no" />
              <rectangle x1="-0.92" y1="-0.34" x2="-0.43" y2="-0.16" layer="31" />
              <smd name="7" x="0.675" y="-0.25" dx="0.55" dy="0.2" layer="1" roundness="20" stop="no" cream="no" />
              <rectangle x1="0.43" y1="-0.34" x2="0.92" y2="-0.16" layer="31" />
              <smd name="4" x="-0.675" y="-0.75" dx="0.55" dy="0.25" layer="1" roundness="20" stop="no" cream="no" />
              <rectangle x1="-0.92" y1="-0.84" x2="-0.43" y2="-0.66" layer="31" />
              <smd name="6" x="0.675" y="-0.75" dx="0.55" dy="0.25" layer="1" roundness="20" stop="no" cream="no" />
              <rectangle x1="0.43" y1="-0.84" x2="0.92" y2="-0.66" layer="31" />
              <smd name="5" x="0" y="-0.9" dx="0.3" dy="0.6" layer="1" roundness="20" cream="no" />
              <rectangle x1="-0.12" y1="-1.16" x2="0.12" y2="-0.64" layer="31" />
              <smd name="10" x="0" y="0.9" dx="0.3" dy="0.6" layer="1" roundness="20" cream="no" />
              <rectangle x1="-0.12" y1="0.64" x2="0.12" y2="1.16" layer="31" />
              <rectangle x1="-1" y1="-0.93" x2="-0.35" y2="0.93" layer="29" />
              <rectangle x1="0.35" y1="-0.93" x2="1" y2="0.93" layer="29" />
              <wire x1="-0.75" y1="-1" x2="0.75" y2="-1" width="0.12" layer="51" />
              <wire x1="0.75" y1="-1" x2="0.75" y2="1" width="0.12" layer="51" />
              <wire x1="0.75" y1="1" x2="-0.75" y2="1" width="0.12" layer="51" />
              <wire x1="-0.75" y1="1" x2="-0.75" y2="-1" width="0.12" layer="51" />
              <wire x1="-1.2" y1="-1.45" x2="1.2" y2="-1.45" width="0.08" layer="39" />
              <wire x1="1.2" y1="-1.45" x2="1.2" y2="1.45" width="0.08" layer="39" />
              <wire x1="1.2" y1="1.45" x2="-1.2" y2="1.45" width="0.08" layer="39" />
              <wire x1="-1.2" y1="1.45" x2="-1.2" y2="-1.45" width="0.08" layer="39" />
              <circle x="-1.35" y="1.25" radius="0.15" width="0.15" layer="21" />
              <text x="0" y="2" size="0.8" layer="25" align="bottom-center">&gt;NAME</text>
              <text x="0" y="-2" size="0.8" layer="27" align="top-center">&gt;VALUE</text>
            </package>
          </packages>
          <symbols>
            <symbol name="ABRACON_ABM8_12MHZ_CRYSTAL_SYMBOL">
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
            <symbol name="BENCH_TEST_PAD_SYMBOL">
              <circle x="0" y="0" radius="1.27" width="0.254" layer="94" />
              <pin name="TEST_POINT" x="-5.08" y="0" visible="pin" length="middle" direction="pas" />
              <text x="0" y="1.778" size="1.524" layer="95" align="bottom-center">&gt;NAME</text>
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
            <symbol name="GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH_SYMBOL">
              <wire x1="-20.32" y1="-7.62" x2="20.32" y2="-7.62" width="0.254" layer="94" />
              <wire x1="20.32" y1="-7.62" x2="20.32" y2="7.62" width="0.254" layer="94" />
              <wire x1="20.32" y1="7.62" x2="-20.32" y2="7.62" width="0.254" layer="94" />
              <wire x1="-20.32" y1="7.62" x2="-20.32" y2="-7.62" width="0.254" layer="94" />
              <pin name="CHIP_SELECT_ACTIVE_LOW_CS_N" x="-25.4" y="5.08" length="middle" direction="in" rot="R0" />
              <pin name="SERIAL_CLOCK_SCLK" x="-25.4" y="2.54" length="middle" direction="in" rot="R0" />
              <pin name="POWER_SUPPLY_3V3_VCC" x="-25.4" y="0" length="middle" direction="pwr" rot="R0" />
              <pin name="GROUND" x="-25.4" y="-2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="DATA_IO0_SI" x="25.4" y="5.08" length="middle" direction="io" rot="R180" />
              <pin name="DATA_IO1_SO" x="25.4" y="2.54" length="middle" direction="io" rot="R180" />
              <pin name="DATA_IO2_WRITE_PROTECT_N" x="25.4" y="0" length="middle" direction="io" rot="R180" />
              <pin name="DATA_IO3_HOLD_RESET_N" x="25.4" y="-2.54" length="middle" direction="io" rot="R180" />
              <text x="-20.32" y="8.89" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-20.32" y="-10.16" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="KAILH_CPG151101S11_MX_HOTSWAP_SOCKET_SYMBOL">
              <wire x1="-17.78" y1="-5.08" x2="17.78" y2="-5.08" width="0.254" layer="94" />
              <wire x1="17.78" y1="-5.08" x2="17.78" y2="5.08" width="0.254" layer="94" />
              <wire x1="17.78" y1="5.08" x2="-17.78" y2="5.08" width="0.254" layer="94" />
              <wire x1="-17.78" y1="5.08" x2="-17.78" y2="-5.08" width="0.254" layer="94" />
              <pin name="SWITCH_CONTACT_GPIO_PIN1" x="-22.86" y="2.54" length="middle" direction="pas" rot="R0" />
              <pin name="SWITCH_CONTACT_GROUND_PIN2" x="22.86" y="2.54" length="middle" direction="pas" rot="R180" />
              <text x="-17.78" y="6.35" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-17.78" y="-7.62" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
            <symbol name="MECHANICAL_MOUNTING_HOLE_SYMBOL">
              <circle x="0" y="0" radius="1.905" width="0.254" layer="94" />
              <circle x="0" y="0" radius="0.889" width="0.254" layer="94" />
              <text x="0" y="2.54" size="1.524" layer="95" align="bottom-center">&gt;NAME</text>
            </symbol>
            <symbol name="MILL_MAX_399_5PIN_FLAT_POGO_TARGET_SYMBOL">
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
            <symbol name="RASPBERRY_PI_RP2040_MICROCONTROLLER_SYMBOL">
              <wire x1="-22.86" y1="-40.64" x2="22.86" y2="-40.64" width="0.254" layer="94" />
              <wire x1="22.86" y1="-40.64" x2="22.86" y2="40.64" width="0.254" layer="94" />
              <wire x1="22.86" y1="40.64" x2="-22.86" y2="40.64" width="0.254" layer="94" />
              <wire x1="-22.86" y1="40.64" x2="-22.86" y2="-40.64" width="0.254" layer="94" />
              <pin name="IO_SUPPLY_3V3_IOVDD_P1" x="-27.94" y="38.1" length="middle" direction="pwr" rot="R0" />
              <pin name="IO_SUPPLY_3V3_IOVDD_P10" x="-27.94" y="35.56" length="middle" direction="pwr" rot="R0" />
              <pin name="IO_SUPPLY_3V3_IOVDD_P22" x="-27.94" y="33.02" length="middle" direction="pwr" rot="R0" />
              <pin name="IO_SUPPLY_3V3_IOVDD_P33" x="-27.94" y="30.48" length="middle" direction="pwr" rot="R0" />
              <pin name="IO_SUPPLY_3V3_IOVDD_P42" x="-27.94" y="27.94" length="middle" direction="pwr" rot="R0" />
              <pin name="IO_SUPPLY_3V3_IOVDD_P49" x="-27.94" y="25.4" length="middle" direction="pwr" rot="R0" />
              <pin name="ADC_ANALOG_SUPPLY_3V3_AVDD" x="-27.94" y="22.86" length="middle" direction="pwr" rot="R0" />
              <pin name="USB_PHY_SUPPLY_3V3_USB_VDD" x="-27.94" y="20.32" length="middle" direction="pwr" rot="R0" />
              <pin name="INTERNAL_LDO_INPUT_VREG_VIN" x="-27.94" y="17.78" length="middle" direction="pwr" rot="R0" />
              <pin name="INTERNAL_LDO_1V1_VREG_VOUT" x="-27.94" y="15.24" length="middle" direction="pwr" rot="R0" />
              <pin name="DIGITAL_CORE_1V1_DVDD_P23" x="-27.94" y="12.7" length="middle" direction="pwr" rot="R0" />
              <pin name="DIGITAL_CORE_1V1_DVDD_P50" x="-27.94" y="10.16" length="middle" direction="pwr" rot="R0" />
              <pin name="GROUND_EXPOSED_THERMAL_PAD" x="-27.94" y="7.62" length="middle" direction="pwr" rot="R0" />
              <pin name="CRYSTAL_12MHZ_INPUT_XIN" x="-27.94" y="5.08" length="middle" direction="in" rot="R0" />
              <pin name="CRYSTAL_12MHZ_OUTPUT_XOUT" x="-27.94" y="2.54" length="middle" direction="out" rot="R0" />
              <pin name="GLOBAL_RESET_ACTIVE_LOW_RUN" x="-27.94" y="0" length="middle" direction="in" rot="R0" />
              <pin name="FACTORY_TEST_TIE_TO_GROUND" x="-27.94" y="-2.54" length="middle" direction="in" rot="R0" />
              <pin name="SWD_DEBUG_CLOCK_SWCLK" x="-27.94" y="-5.08" length="middle" direction="in" rot="R0" />
              <pin name="SWD_DEBUG_DATA_SWDIO" x="-27.94" y="-7.62" length="middle" direction="io" rot="R0" />
              <pin name="USB_FULL_SPEED_D_NEGATIVE" x="-27.94" y="-10.16" length="middle" direction="io" rot="R0" />
              <pin name="USB_FULL_SPEED_D_POSITIVE" x="-27.94" y="-12.7" length="middle" direction="io" rot="R0" />
              <pin name="QSPI_FLASH_CHIP_SELECT_SS_N" x="-27.94" y="-15.24" length="middle" direction="io" rot="R0" />
              <pin name="QSPI_FLASH_CLOCK_SCLK" x="-27.94" y="-17.78" length="middle" direction="io" rot="R0" />
              <pin name="QSPI_FLASH_DATA0_SD0" x="-27.94" y="-20.32" length="middle" direction="io" rot="R0" />
              <pin name="QSPI_FLASH_DATA1_SD1" x="-27.94" y="-22.86" length="middle" direction="io" rot="R0" />
              <pin name="QSPI_FLASH_DATA2_SD2" x="-27.94" y="-25.4" length="middle" direction="io" rot="R0" />
              <pin name="QSPI_FLASH_DATA3_SD3" x="-27.94" y="-27.94" length="middle" direction="io" rot="R0" />
              <pin name="GPIO0" x="27.94" y="38.1" length="middle" direction="io" rot="R180" />
              <pin name="GPIO1" x="27.94" y="35.56" length="middle" direction="io" rot="R180" />
              <pin name="GPIO2_KEY1_LEFT" x="27.94" y="33.02" length="middle" direction="io" rot="R180" />
              <pin name="GPIO3_KEY2_MIDDLE" x="27.94" y="30.48" length="middle" direction="io" rot="R180" />
              <pin name="GPIO4_KEY3_RIGHT" x="27.94" y="27.94" length="middle" direction="io" rot="R180" />
              <pin name="GPIO5" x="27.94" y="25.4" length="middle" direction="io" rot="R180" />
              <pin name="GPIO6" x="27.94" y="22.86" length="middle" direction="io" rot="R180" />
              <pin name="GPIO7" x="27.94" y="20.32" length="middle" direction="io" rot="R180" />
              <pin name="GPIO8" x="27.94" y="17.78" length="middle" direction="io" rot="R180" />
              <pin name="GPIO9" x="27.94" y="15.24" length="middle" direction="io" rot="R180" />
              <pin name="GPIO10" x="27.94" y="12.7" length="middle" direction="io" rot="R180" />
              <pin name="GPIO11" x="27.94" y="10.16" length="middle" direction="io" rot="R180" />
              <pin name="GPIO12" x="27.94" y="7.62" length="middle" direction="io" rot="R180" />
              <pin name="GPIO13" x="27.94" y="5.08" length="middle" direction="io" rot="R180" />
              <pin name="GPIO14" x="27.94" y="2.54" length="middle" direction="io" rot="R180" />
              <pin name="GPIO15" x="27.94" y="0" length="middle" direction="io" rot="R180" />
              <pin name="GPIO16_AMBIENT_RGB_DATA" x="27.94" y="-2.54" length="middle" direction="io" rot="R180" />
              <pin name="GPIO17" x="27.94" y="-5.08" length="middle" direction="io" rot="R180" />
              <pin name="GPIO18" x="27.94" y="-7.62" length="middle" direction="io" rot="R180" />
              <pin name="GPIO19" x="27.94" y="-10.16" length="middle" direction="io" rot="R180" />
              <pin name="GPIO20" x="27.94" y="-12.7" length="middle" direction="io" rot="R180" />
              <pin name="GPIO21" x="27.94" y="-15.24" length="middle" direction="io" rot="R180" />
              <pin name="GPIO22" x="27.94" y="-17.78" length="middle" direction="io" rot="R180" />
              <pin name="GPIO23" x="27.94" y="-20.32" length="middle" direction="io" rot="R180" />
              <pin name="GPIO24" x="27.94" y="-22.86" length="middle" direction="io" rot="R180" />
              <pin name="GPIO25" x="27.94" y="-25.4" length="middle" direction="io" rot="R180" />
              <pin name="GPIO26_ADC0" x="27.94" y="-27.94" length="middle" direction="io" rot="R180" />
              <pin name="GPIO27_ADC1" x="27.94" y="-30.48" length="middle" direction="io" rot="R180" />
              <pin name="GPIO28_ADC2" x="27.94" y="-33.02" length="middle" direction="io" rot="R180" />
              <pin name="GPIO29_ADC3_USB_SOURCE_DETECT" x="27.94" y="-35.56" length="middle" direction="io" rot="R180" />
              <text x="-22.86" y="41.91" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-22.86" y="-43.18" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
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
            <symbol name="SUPPLY_GROUND_GND_SYMBOL">
              <wire x1="-1.905" y1="-2.54" x2="1.905" y2="-2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="-3.175" x2="1.27" y2="-3.175" width="0.254" layer="94" />
              <wire x1="-0.635" y1="-3.81" x2="0.635" y2="-3.81" width="0.254" layer="94" />
              <pin name="GND" x="0" y="0" visible="off" length="short" direction="sup" rot="R270" />
              <text x="0" y="-5.08" size="1.524" layer="96" align="top-center">GND</text>
            </symbol>
            <symbol name="SUPPLY_PAD_POGO_5V_VBUS_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="PAD_POGO_5V_VBUS" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">PAD_POGO_5V_VBUS</text>
            </symbol>
            <symbol name="SUPPLY_PAD_USBC_5V_VBUS_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="PAD_USBC_5V_VBUS" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">PAD_USBC_5V_VBUS</text>
            </symbol>
            <symbol name="SUPPLY_RP2040_CORE_1V1_DVDD_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="RP2040_CORE_1V1_DVDD" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">RP2040_CORE_1V1_DVDD</text>
            </symbol>
            <symbol name="SUPPLY_SYSTEM_3V3_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="SYSTEM_3V3" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">SYSTEM_3V3</text>
            </symbol>
            <symbol name="SUPPLY_SYSTEM_5V_SYMBOL">
              <wire x1="-1.27" y1="2.54" x2="1.27" y2="2.54" width="0.254" layer="94" />
              <wire x1="-1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <wire x1="1.27" y1="2.54" x2="0" y2="3.81" width="0.254" layer="94" />
              <pin name="SYSTEM_5V" x="0" y="0" visible="off" length="short" direction="sup" rot="R90" />
              <text x="0" y="4.445" size="1.524" layer="96" align="bottom-center">SYSTEM_5V</text>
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
            <symbol name="TI_TPS2116_PRIORITY_POWER_MULTIPLEXER_SYMBOL">
              <wire x1="-22.86" y1="-7.62" x2="22.86" y2="-7.62" width="0.254" layer="94" />
              <wire x1="22.86" y1="-7.62" x2="22.86" y2="7.62" width="0.254" layer="94" />
              <wire x1="22.86" y1="7.62" x2="-22.86" y2="7.62" width="0.254" layer="94" />
              <wire x1="-22.86" y1="7.62" x2="-22.86" y2="-7.62" width="0.254" layer="94" />
              <pin name="PRIORITY_INPUT_USBC_VIN1" x="-27.94" y="5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="FALLBACK_INPUT_POGO_VIN2" x="-27.94" y="2.54" length="middle" direction="pwr" rot="R0" />
              <pin name="PRIORITY_THRESHOLD_PR1" x="-27.94" y="0" length="middle" direction="in" rot="R0" />
              <pin name="MODE_SELECT_PRIORITY" x="-27.94" y="-2.54" length="middle" direction="in" rot="R0" />
              <pin name="GROUND" x="-27.94" y="-5.08" length="middle" direction="pwr" rot="R0" />
              <pin name="MUXED_POWER_OUTPUT_VOUT_P2" x="27.94" y="5.08" length="middle" direction="pwr" rot="R180" />
              <pin name="MUXED_POWER_OUTPUT_VOUT_P7" x="27.94" y="2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="SOURCE_STATUS_OPEN_DRAIN_ST" x="27.94" y="0" length="middle" direction="oc" rot="R180" />
              <text x="-22.86" y="8.89" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-22.86" y="-10.16" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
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
            <symbol name="TI_TS3USB221A_USB2_DATA_MULTIPLEXER_SYMBOL">
              <wire x1="-22.86" y1="-10.16" x2="22.86" y2="-10.16" width="0.254" layer="94" />
              <wire x1="22.86" y1="-10.16" x2="22.86" y2="10.16" width="0.254" layer="94" />
              <wire x1="22.86" y1="10.16" x2="-22.86" y2="10.16" width="0.254" layer="94" />
              <wire x1="-22.86" y1="10.16" x2="-22.86" y2="-10.16" width="0.254" layer="94" />
              <pin name="PORT1_POGO_USB_D_POSITIVE_1DP" x="-27.94" y="7.62" length="middle" direction="io" rot="R0" />
              <pin name="PORT1_POGO_USB_D_NEGATIVE_1DN" x="-27.94" y="5.08" length="middle" direction="io" rot="R0" />
              <pin name="PORT2_USBC_USB_D_POSITIVE_2DP" x="-27.94" y="2.54" length="middle" direction="io" rot="R0" />
              <pin name="PORT2_USBC_USB_D_NEGATIVE_2DN" x="-27.94" y="0" length="middle" direction="io" rot="R0" />
              <pin name="CHANNEL_SELECT_INPUT_S" x="-27.94" y="-2.54" length="middle" direction="in" rot="R0" />
              <pin name="OUTPUT_ENABLE_ACTIVE_LOW_OE_N" x="-27.94" y="-5.08" length="middle" direction="in" rot="R0" />
              <pin name="COMMON_MCU_USB_D_POSITIVE_DP" x="27.94" y="7.62" length="middle" direction="io" rot="R180" />
              <pin name="COMMON_MCU_USB_D_NEGATIVE_DN" x="27.94" y="5.08" length="middle" direction="io" rot="R180" />
              <pin name="POWER_SUPPLY_3V3_VCC" x="27.94" y="2.54" length="middle" direction="pwr" rot="R180" />
              <pin name="GROUND" x="27.94" y="0" length="middle" direction="pwr" rot="R180" />
              <text x="-22.86" y="11.43" size="1.778" layer="95" align="bottom-left">&gt;NAME</text>
              <text x="-22.86" y="-12.7" size="1.778" layer="96" align="bottom-left">&gt;VALUE</text>
            </symbol>
          </symbols>
          <devicesets>
            <deviceset name="ABRACON_ABM8_12MHZ_CRYSTAL" prefix="Y" uservalue="no">
              <description>Abracon ABM8-272-T3 12.000 MHz Crystal (official RP2040 spec p.211 Table 258: 10 pF CL, &lt;=50 Ω ESR, SMD-3225 4-pad; pair w/ 2x 15 pF C0G load caps + 1.0 kΩ XOUT).</description>
              <gates>
                <gate name="G$1" symbol="ABRACON_ABM8_12MHZ_CRYSTAL_SYMBOL" x="0" y="0" />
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
                      <attribute name="MPN" value="ABM8-272-T3" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="535-ABM8-272-T3-ND / 815-ABM8-272-T3" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Abracon ABM8-12.000MHZ-10-R50-D1X-T / ECS-120-10-33-CKM-TR" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/abracon-abm8.pdf" constant="no" />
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
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-1524-1-ND / 81-GRM188R71E104KA01D" constant="no" />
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
                      <attribute name="SUPPLIER_PN" value="490-10475-1-ND / C90053" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10A106MP8NNNC" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM188" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="CAPACITOR_0603_15PF" prefix="C" uservalue="no">
              <description>15 pF 50V C0G/NP0 ±5% 0603 — Pad: Crystal load caps for RP2040 official Abracon ABM8-272-T3 (12 MHz, CL=10 pF, ESR&lt;=50 Ω; C1=C2=2*10-5=15 pF per RP2040 p.211).</description>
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
                      <attribute name="MPN" value="GRM1885C1H150JA01D" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="490-1407-1-ND / C71651" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10C150JB8NNNC" constant="no" />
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
                      <attribute name="SUPPLIER_PN" value="490-5307-1-ND / C86020" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10B105KA8NNNC" constant="no" />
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
                      <attribute name="SUPPLIER" value="Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="81-GRM188R71C225KE15D" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL10B225KO8NNNC" constant="no" />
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
                      <attribute name="SUPPLIER_PN" value="490-10511-1-ND / C77074" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Samsung CL21A226MPQNNNE" constant="no" />
                      <attribute name="DATASHEET" value="Murata GRM21B" constant="no" />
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
            <deviceset name="GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH" prefix="U" uservalue="no">
              <description>GigaDevice GD25Q16ESIGR 16 Mbit QSPI NOR Flash (208-mil wide SOP-8 matching 2nd-source Winbond W25Q128JVSIQ).</description>
              <gates>
                <gate name="G$1" symbol="GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SOP8_208MIL_WIDE_1P27MM_PITCH">
                  <connects>
                    <connect gate="G$1" pin="CHIP_SELECT_ACTIVE_LOW_CS_N" pad="1" />
                    <connect gate="G$1" pin="SERIAL_CLOCK_SCLK" pad="6" />
                    <connect gate="G$1" pin="POWER_SUPPLY_3V3_VCC" pad="8" />
                    <connect gate="G$1" pin="GROUND" pad="4" />
                    <connect gate="G$1" pin="DATA_IO0_SI" pad="5" />
                    <connect gate="G$1" pin="DATA_IO1_SO" pad="2" />
                    <connect gate="G$1" pin="DATA_IO2_WRITE_PROTECT_N" pad="3" />
                    <connect gate="G$1" pin="DATA_IO3_HOLD_RESET_N" pad="7" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="GigaDevice" constant="no" />
                      <attribute name="MPN" value="GD25Q16ESIGR" constant="no" />
                      <attribute name="SUPPLIER" value="Mouser / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="913-GD25Q16ESIGR / C2922792" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Winbond W25Q128JVSIQ (208-mil SOIC-8)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/gigadevice-gd25q16e.pdf (2nd-src: hardware/datasheets/winbond-w25q128jv.pdf)" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="KAILH_CPG151101S11_MX_HOTSWAP_SOCKET" prefix="SW" uservalue="no">
              <description>Kailh CPG151101S11 5-Pin Cherry MX Hot-Swap Socket (place R0 unmirrored on Top: bottom layer-16 SMD pads @ -7.36/+6.09, Ø3.00 mm boss holes; locked baseline RGB-transparent Cherry MX2A-G1NA or TTC Silent Bluish White V2; export #29 CPL Layer=Bottom w/ (-0.635,+3.81 mm) offset).</description>
              <gates>
                <gate name="G$1" symbol="KAILH_CPG151101S11_MX_HOTSWAP_SOCKET_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="KAILH_CPG151101S11_MX_5PIN_HOTSWAP">
                  <connects>
                    <connect gate="G$1" pin="SWITCH_CONTACT_GPIO_PIN1" pad="1" />
                    <connect gate="G$1" pin="SWITCH_CONTACT_GROUND_PIN2" pad="2" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Kailh (Kaihua Electronics)" constant="no" />
                      <attribute name="MPN" value="CPG151101S11" constant="no" />
                      <attribute name="SUPPLIER" value="LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="C2803348" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Gateron GTMX-HS" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/kailh-cpg151101s11.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="MILL_MAX_399_5PIN_FLAT_POGO_TARGET" prefix="J" uservalue="no">
              <description>Mill-Max 399-10-105-10-008000 5-Pin 2.54 mm R/A Flat Gold Target Strip (ADR-0012: MM #1940, NOT -009000!; Z_pogo=10.17 mm target centerline / 11.44 mm insulator top; Ø0.68 mm PTH; +Y target face opposite 829 -Y plungers).</description>
              <gates>
                <gate name="G$1" symbol="MILL_MAX_399_5PIN_FLAT_POGO_TARGET_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="MILL_MAX_399_5PIN_RA_TARGET_THT">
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
                      <attribute name="MPN" value="399-10-105-10-008000" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / Mouser" constant="no" />
                      <attribute name="SUPPLIER_PN" value="ED8364-05-ND / 575-3991010510008000" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="None (NEVER -009000 male pin header)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/mill-max-399-10-105-10-008000.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="MOUNTING_HOLE_M2_0_NPTH" prefix="H" uservalue="no">
              <description>OwO Pad M2.0 clearance NPTH mounting hole (Ø2.20 mm drill, Ø4.80 mm keepout &amp; L1/L4 copper restrict).</description>
              <gates>
                <gate name="G$1" symbol="MECHANICAL_MOUNTING_HOLE_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="MOUNTING_HOLE_M2_0_NPTH_2P2MM">
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="PCB Feature" constant="no" />
                      <attribute name="MPN" value="NPTH_MOUNTING_HOLE_M2_0" constant="no" />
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
            <deviceset name="RASPBERRY_PI_RP2040_MICROCONTROLLER" prefix="U" uservalue="no">
              <description>Raspberry Pi RP2040 (SC0914(7)) Dual Cortex-M0+ MCU (QFN-56 7x7 mm, 0.40 mm pitch, gang-opened tStop).</description>
              <gates>
                <gate name="G$1" symbol="RASPBERRY_PI_RP2040_MICROCONTROLLER_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="QFN56_7X7MM_0P40MM_RP2040_GANG_MASK">
                  <connects>
                    <connect gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P1" pad="1" />
                    <connect gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P10" pad="10" />
                    <connect gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P22" pad="22" />
                    <connect gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P33" pad="33" />
                    <connect gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P42" pad="42" />
                    <connect gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P49" pad="49" />
                    <connect gate="G$1" pin="ADC_ANALOG_SUPPLY_3V3_AVDD" pad="43" />
                    <connect gate="G$1" pin="USB_PHY_SUPPLY_3V3_USB_VDD" pad="48" />
                    <connect gate="G$1" pin="INTERNAL_LDO_INPUT_VREG_VIN" pad="44" />
                    <connect gate="G$1" pin="INTERNAL_LDO_1V1_VREG_VOUT" pad="45" />
                    <connect gate="G$1" pin="DIGITAL_CORE_1V1_DVDD_P23" pad="23" />
                    <connect gate="G$1" pin="DIGITAL_CORE_1V1_DVDD_P50" pad="50" />
                    <connect gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" pad="57" />
                    <connect gate="G$1" pin="CRYSTAL_12MHZ_INPUT_XIN" pad="20" />
                    <connect gate="G$1" pin="CRYSTAL_12MHZ_OUTPUT_XOUT" pad="21" />
                    <connect gate="G$1" pin="GLOBAL_RESET_ACTIVE_LOW_RUN" pad="26" />
                    <connect gate="G$1" pin="FACTORY_TEST_TIE_TO_GROUND" pad="19" />
                    <connect gate="G$1" pin="SWD_DEBUG_CLOCK_SWCLK" pad="24" />
                    <connect gate="G$1" pin="SWD_DEBUG_DATA_SWDIO" pad="25" />
                    <connect gate="G$1" pin="USB_FULL_SPEED_D_NEGATIVE" pad="46" />
                    <connect gate="G$1" pin="USB_FULL_SPEED_D_POSITIVE" pad="47" />
                    <connect gate="G$1" pin="QSPI_FLASH_CHIP_SELECT_SS_N" pad="56" />
                    <connect gate="G$1" pin="QSPI_FLASH_CLOCK_SCLK" pad="52" />
                    <connect gate="G$1" pin="QSPI_FLASH_DATA0_SD0" pad="53" />
                    <connect gate="G$1" pin="QSPI_FLASH_DATA1_SD1" pad="55" />
                    <connect gate="G$1" pin="QSPI_FLASH_DATA2_SD2" pad="54" />
                    <connect gate="G$1" pin="QSPI_FLASH_DATA3_SD3" pad="51" />
                    <connect gate="G$1" pin="GPIO0" pad="2" />
                    <connect gate="G$1" pin="GPIO1" pad="3" />
                    <connect gate="G$1" pin="GPIO2_KEY1_LEFT" pad="4" />
                    <connect gate="G$1" pin="GPIO3_KEY2_MIDDLE" pad="5" />
                    <connect gate="G$1" pin="GPIO4_KEY3_RIGHT" pad="6" />
                    <connect gate="G$1" pin="GPIO5" pad="7" />
                    <connect gate="G$1" pin="GPIO6" pad="8" />
                    <connect gate="G$1" pin="GPIO7" pad="9" />
                    <connect gate="G$1" pin="GPIO8" pad="11" />
                    <connect gate="G$1" pin="GPIO9" pad="12" />
                    <connect gate="G$1" pin="GPIO10" pad="13" />
                    <connect gate="G$1" pin="GPIO11" pad="14" />
                    <connect gate="G$1" pin="GPIO12" pad="15" />
                    <connect gate="G$1" pin="GPIO13" pad="16" />
                    <connect gate="G$1" pin="GPIO14" pad="17" />
                    <connect gate="G$1" pin="GPIO15" pad="18" />
                    <connect gate="G$1" pin="GPIO16_AMBIENT_RGB_DATA" pad="27" />
                    <connect gate="G$1" pin="GPIO17" pad="28" />
                    <connect gate="G$1" pin="GPIO18" pad="29" />
                    <connect gate="G$1" pin="GPIO19" pad="30" />
                    <connect gate="G$1" pin="GPIO20" pad="31" />
                    <connect gate="G$1" pin="GPIO21" pad="32" />
                    <connect gate="G$1" pin="GPIO22" pad="34" />
                    <connect gate="G$1" pin="GPIO23" pad="35" />
                    <connect gate="G$1" pin="GPIO24" pad="36" />
                    <connect gate="G$1" pin="GPIO25" pad="37" />
                    <connect gate="G$1" pin="GPIO26_ADC0" pad="38" />
                    <connect gate="G$1" pin="GPIO27_ADC1" pad="39" />
                    <connect gate="G$1" pin="GPIO28_ADC2" pad="40" />
                    <connect gate="G$1" pin="GPIO29_ADC3_USB_SOURCE_DETECT" pad="41" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Raspberry Pi" constant="no" />
                      <attribute name="MPN" value="SC0914(7)" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="2648-SC0914(7)CT-ND / C2040" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="SC0914(13)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/raspberry-pi-rp2040.pdf" constant="no" />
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
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="311-100KHRCT-ND / C14675" constant="no" />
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
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="311-10.0KHRCT-ND / C98220" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF1002V" constant="no" />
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
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="311-1.00KHRCT-ND / C22548" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF1001V" constant="no" />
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
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="311-220HRCT-ND / C107696" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF2200V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_27R4" prefix="R" uservalue="no">
              <description>27.4 Ω ±1% 1/10W 0603 — Pad: RP2040 USB_DP/USB_DM series termination (Raspberry Pi HDG mandatory).</description>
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
                      <attribute name="MPN" value="RC0603FR-0727R4L" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey" constant="no" />
                      <attribute name="SUPPLIER_PN" value="311-27.4HRCT-ND" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF27R4V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="RESISTOR_0603_330K" prefix="R" uservalue="no">
              <description>330 kΩ ±1% 1/10W 0603 — Pad: TPS2116 PR1 top divider with 100 kΩ (4.30 V USB-C switchover matching hardware/BOM.md; omit C9 on PR1 in #29 — never place 100 nF on PR1).</description>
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
                      <attribute name="MPN" value="RC0603FR-07330KL" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="311-330KHRCT-ND / C114618" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF3303V" constant="no" />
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
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="311-5.10KHRCT-ND / C105580" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="Panasonic ERJ-3EKF5101V" constant="no" />
                      <attribute name="DATASHEET" value="Yageo RC0603" constant="no" />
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
            <deviceset name="SUPPLY_PAD_POGO_5V_VBUS" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail PAD_POGO_5V_VBUS.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_PAD_POGO_5V_VBUS_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_PAD_USBC_5V_VBUS" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail PAD_USBC_5V_VBUS.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_PAD_USBC_5V_VBUS_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="SUPPLY_RP2040_CORE_1V1_DVDD" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail RP2040_CORE_1V1_DVDD.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_RP2040_CORE_1V1_DVDD_SYMBOL" x="0" y="0" />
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
            <deviceset name="SUPPLY_SYSTEM_5V" prefix="SUPPLY">
              <description>OwO custom supply symbol for global rail SYSTEM_5V.</description>
              <gates>
                <gate name="G$1" symbol="SUPPLY_SYSTEM_5V_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="">
                  <technologies>
                    <technology name="" />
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
                      <attribute name="SUPPLIER_PN" value="296-37176-1-ND / C100024" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="SN74LV1T34QDBVRQ1" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/ti-sn74lv1t34.pdf" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="TI_TPS2116_PRIORITY_POWER_MULTIPLEXER" prefix="U" uservalue="no">
              <description>Texas Instruments TPS2116DRLR 2.5 A Priority Power Mux w/ RCB (SOT-583 8-pin, STRICTLY NO THERMAL PAD).</description>
              <gates>
                <gate name="G$1" symbol="TI_TPS2116_PRIORITY_POWER_MULTIPLEXER_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="SOT583_DRL0008A_NO_EPAD">
                  <connects>
                    <connect gate="G$1" pin="PRIORITY_INPUT_USBC_VIN1" pad="3" />
                    <connect gate="G$1" pin="FALLBACK_INPUT_POGO_VIN2" pad="6" />
                    <connect gate="G$1" pin="PRIORITY_THRESHOLD_PR1" pad="4" />
                    <connect gate="G$1" pin="MODE_SELECT_PRIORITY" pad="5" />
                    <connect gate="G$1" pin="GROUND" pad="1" />
                    <connect gate="G$1" pin="MUXED_POWER_OUTPUT_VOUT_P2" pad="2" />
                    <connect gate="G$1" pin="MUXED_POWER_OUTPUT_VOUT_P7" pad="7" />
                    <connect gate="G$1" pin="SOURCE_STATUS_OPEN_DRAIN_ST" pad="8" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Texas Instruments" constant="no" />
                      <attribute name="MPN" value="TPS2116DRLR" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="296-TPS2116DRLRCT-ND / C3235557" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="TPS2116DRLT" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/ti-tps2116.pdf" constant="no" />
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
                      <attribute name="SUPPLIER_PN" value="296-TPS7A2033PDBVRCT-ND / C2862740" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="TLV75533PDBVR / LP5907MFX-3.3/NOPB" constant="no" />
                      <attribute name="DATASHEET" value="https://www.ti.com/lit/ds/symlink/tps7a20.pdf (SBVS338H Rev. H; 2nd-src: hardware/datasheets/ti-tlv755p-alt.pdf)" constant="no" />
                      <attribute name="VERIFICATION_GATE" value="VERIFIED_AGAINST_PRIMARY_DATASHEET" constant="no" />
                    </technology>
                  </technologies>
                </device>
              </devices>
            </deviceset>
            <deviceset name="TI_TS3USB221A_USB2_DATA_MULTIPLEXER" prefix="U" uservalue="no">
              <description>Texas Instruments TS3USB221ARSER 1.1 GHz USB 2.0 1:2 Data Mux (UQFN-10 RSE0010A, NO thermal pad, gang tStop).</description>
              <gates>
                <gate name="G$1" symbol="TI_TS3USB221A_USB2_DATA_MULTIPLEXER_SYMBOL" x="0" y="0" />
              </gates>
              <devices>
                <device name="" package="UQFN10_RSE0010A_GANG_MASK">
                  <connects>
                    <connect gate="G$1" pin="PORT1_POGO_USB_D_POSITIVE_1DP" pad="1" />
                    <connect gate="G$1" pin="PORT1_POGO_USB_D_NEGATIVE_1DN" pad="2" />
                    <connect gate="G$1" pin="PORT2_USBC_USB_D_POSITIVE_2DP" pad="3" />
                    <connect gate="G$1" pin="PORT2_USBC_USB_D_NEGATIVE_2DN" pad="4" />
                    <connect gate="G$1" pin="CHANNEL_SELECT_INPUT_S" pad="9" />
                    <connect gate="G$1" pin="OUTPUT_ENABLE_ACTIVE_LOW_OE_N" pad="6" />
                    <connect gate="G$1" pin="COMMON_MCU_USB_D_POSITIVE_DP" pad="8" />
                    <connect gate="G$1" pin="COMMON_MCU_USB_D_NEGATIVE_DN" pad="7" />
                    <connect gate="G$1" pin="POWER_SUPPLY_3V3_VCC" pad="10" />
                    <connect gate="G$1" pin="GROUND" pad="5" />
                  </connects>
                  <technologies>
                    <technology name="">
                      <attribute name="MANUFACTURER" value="Texas Instruments" constant="no" />
                      <attribute name="MPN" value="TS3USB221ARSER" constant="no" />
                      <attribute name="SUPPLIER" value="DigiKey / LCSC" constant="no" />
                      <attribute name="SUPPLIER_PN" value="296-24019-1-ND / C128396" constant="no" />
                      <attribute name="ALTERNATE_MPN" value="None in UQFN-10 (NEVER 0-stock DRCR)" constant="no" />
                      <attribute name="DATASHEET" value="hardware/datasheets/ti-ts3usb221a.pdf" constant="no" />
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
        <class number="0" name="default" width="0.15" drill="0.3" />
        <class number="1" name="POWER" width="0.4" drill="0.3" />
        <class number="2" name="USB2_DIFF_90" width="0.24" drill="0.3" />
        <class number="3" name="QSPI_50" width="0.2" drill="0.3" />
      </classes>
      <parts>
        <part name="J1" library="OwO-Custom-Parts" deviceset="GCT_USB4105_USB_C_RECEPTACLE" device="" value="USB4105-GF-A" />
        <part name="SUP1" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_USBC_5V_VBUS" device="" />
        <part name="SUP2" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R1" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_5K1" device="" />
        <part name="SUP3" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R2" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_5K1" device="" />
        <part name="SUP4" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U5" library="OwO-Custom-Parts" deviceset="ST_USBLC6_2SC6_USB2_ESD_PROTECTION" device="" value="USBLC6-2SC6" />
        <part name="SUP5" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP6" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_USBC_5V_VBUS" device="" />
        <part name="J2" library="OwO-Custom-Parts" deviceset="MILL_MAX_399_5PIN_FLAT_POGO_TARGET" device="" value="399-10-105-10-008000" />
        <part name="SUP7" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_POGO_5V_VBUS" device="" />
        <part name="SUP8" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R13" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP9" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U6" library="OwO-Custom-Parts" deviceset="ST_USBLC6_2SC6_USB2_ESD_PROTECTION" device="" value="USBLC6-2SC6" />
        <part name="SUP10" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP11" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_POGO_5V_VBUS" device="" />
        <part name="U3" library="OwO-Custom-Parts" deviceset="TI_TPS2116_PRIORITY_POWER_MULTIPLEXER" device="" value="TPS2116DRLR" />
        <part name="SUP12" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_USBC_5V_VBUS" device="" />
        <part name="SUP13" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_POGO_5V_VBUS" device="" />
        <part name="SUP14" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_USBC_5V_VBUS" device="" />
        <part name="SUP15" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP16" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="R3" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_330K" device="" />
        <part name="SUP17" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_USBC_5V_VBUS" device="" />
        <part name="R4" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_100K" device="" />
        <part name="SUP18" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R5" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP19" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="R6" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_1K0" device="" />
        <part name="C1" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_10UF" device="" />
        <part name="SUP20" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_USBC_5V_VBUS" device="" />
        <part name="SUP21" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C2" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP22" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_USBC_5V_VBUS" device="" />
        <part name="SUP23" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C3" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_10UF" device="" />
        <part name="SUP24" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_POGO_5V_VBUS" device="" />
        <part name="SUP25" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C4" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP26" library="OwO-Custom-Parts" deviceset="SUPPLY_PAD_POGO_5V_VBUS" device="" />
        <part name="SUP27" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C5" library="OwO-Custom-Parts" deviceset="CAPACITOR_0805_22UF" device="" />
        <part name="SUP28" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP29" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C6" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP30" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP31" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U7" library="OwO-Custom-Parts" deviceset="TI_TPS7A2033_LOW_NOISE_3V3_LDO" device="" value="TPS7A2033PDBVR" />
        <part name="SUP32" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP33" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP34" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="C11" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP35" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP36" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C7" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_2UF2" device="" />
        <part name="SUP37" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP38" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C8" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP39" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP40" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U4" library="OwO-Custom-Parts" deviceset="TI_TS3USB221A_USB2_DATA_MULTIPLEXER" device="" value="TS3USB221ARSER" />
        <part name="SUP41" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP42" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP43" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C37" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP44" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP45" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C10" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP46" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP47" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U1" library="OwO-Custom-Parts" deviceset="RASPBERRY_PI_RP2040_MICROCONTROLLER" device="" value="RP2040" />
        <part name="SUP48" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP49" library="OwO-Custom-Parts" deviceset="SUPPLY_RP2040_CORE_1V1_DVDD" device="" />
        <part name="SUP50" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C26" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_10UF" device="" />
        <part name="SUP51" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP52" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C21" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP53" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP54" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C12" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP55" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP56" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C13" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP57" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP58" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C14" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP59" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP60" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C15" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP61" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP62" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C16" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP63" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP64" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C17" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP65" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP66" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C20" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP67" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP68" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C39" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP69" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP70" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C22" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP71" library="OwO-Custom-Parts" deviceset="SUPPLY_RP2040_CORE_1V1_DVDD" device="" />
        <part name="SUP72" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C18" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP73" library="OwO-Custom-Parts" deviceset="SUPPLY_RP2040_CORE_1V1_DVDD" device="" />
        <part name="SUP74" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C19" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP75" library="OwO-Custom-Parts" deviceset="SUPPLY_RP2040_CORE_1V1_DVDD" device="" />
        <part name="SUP76" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R7" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_27R4" device="" />
        <part name="R8" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_27R4" device="" />
        <part name="R12" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP77" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="C25" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP78" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U2" library="OwO-Custom-Parts" deviceset="GIGADEVICE_GD25Q16ESIGR_QSPI_FLASH" device="" value="GD25Q16ESIGR" />
        <part name="SUP79" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP80" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R10" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP81" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="R11" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_1K0" device="" />
        <part name="C36" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP82" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP83" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C27" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP84" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_3V3" device="" />
        <part name="SUP85" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="Y1" library="OwO-Custom-Parts" deviceset="ABRACON_ABM8_12MHZ_CRYSTAL" device="" value="ABM8-272-T3" />
        <part name="SUP86" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP87" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C23" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_15PF" device="" />
        <part name="SUP88" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C24" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_15PF" device="" />
        <part name="SUP89" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R9" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_1K0" device="" />
        <part name="SW1" library="OwO-Custom-Parts" deviceset="KAILH_CPG151101S11_MX_HOTSWAP_SOCKET" device="" value="Kailh CPG151101S11 (Left)" />
        <part name="SUP90" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SW2" library="OwO-Custom-Parts" deviceset="KAILH_CPG151101S11_MX_HOTSWAP_SOCKET" device="" value="Kailh CPG151101S11 (Mid)" />
        <part name="SUP91" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SW3" library="OwO-Custom-Parts" deviceset="KAILH_CPG151101S11_MX_HOTSWAP_SOCKET" device="" value="Kailh CPG151101S11 (Right)" />
        <part name="SUP92" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="U8" library="OwO-Custom-Parts" deviceset="TI_SN74LV1T34_LOGIC_LEVEL_SHIFTER" device="" value="SN74LV1T34DBVR" />
        <part name="SUP93" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="SUP94" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="R14" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_10K" device="" />
        <part name="SUP95" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="R15" library="OwO-Custom-Parts" deviceset="RESISTOR_0603_220R" device="" />
        <part name="C38" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_1UF" device="" />
        <part name="SUP96" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP97" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C28" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP98" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP99" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D1" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" value="SK6812MINI-E" />
        <part name="SUP100" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP101" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C29" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP102" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP103" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D2" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" value="SK6812MINI-E" />
        <part name="SUP104" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP105" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C30" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP106" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP107" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D3" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" value="SK6812MINI-E" />
        <part name="SUP108" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP109" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C31" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP110" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP111" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D4" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" value="SK6812MINI-E" />
        <part name="SUP112" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP113" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C32" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP114" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP115" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D5" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" value="SK6812MINI-E" />
        <part name="SUP116" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP117" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C33" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP118" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP119" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D6" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" value="SK6812MINI-E" />
        <part name="SUP120" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP121" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C34" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP122" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP123" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="D7" library="OwO-Custom-Parts" deviceset="OPSCO_SK6812MINI_E_REVERSE_MOUNT_RGB_LED" device="" value="SK6812MINI-E" />
        <part name="SUP124" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP125" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="C35" library="OwO-Custom-Parts" deviceset="CAPACITOR_0603_100NF" device="" />
        <part name="SUP126" library="OwO-Custom-Parts" deviceset="SUPPLY_SYSTEM_5V" device="" />
        <part name="SUP127" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="TP1" library="OwO-Custom-Parts" deviceset="BENCH_RECOVERY_TEST_PAD_DNP" device="" value="GND" />
        <part name="SUP128" library="OwO-Custom-Parts" deviceset="SUPPLY_GROUND_GND" device="" />
        <part name="TP2" library="OwO-Custom-Parts" deviceset="BENCH_RECOVERY_TEST_PAD_DNP" device="" value="RP2040_BOOTSEL_TAP" />
        <part name="TP3" library="OwO-Custom-Parts" deviceset="BENCH_RECOVERY_TEST_PAD_DNP" device="" value="RP2040_RESET_ACTIVE_LOW_RUN" />
        <part name="TP4" library="OwO-Custom-Parts" deviceset="BENCH_RECOVERY_TEST_PAD_DNP" device="" value="RP2040_SWD_DEBUG_CLOCK" />
        <part name="TP5" library="OwO-Custom-Parts" deviceset="BENCH_RECOVERY_TEST_PAD_DNP" device="" value="RP2040_SWD_DEBUG_DATA" />
        <part name="H1" library="OwO-Custom-Parts" deviceset="MOUNTING_HOLE_M2_0_NPTH" device="" value="M2.0_NPTH" />
        <part name="H2" library="OwO-Custom-Parts" deviceset="MOUNTING_HOLE_M2_0_NPTH" device="" value="M2.0_NPTH" />
        <part name="H3" library="OwO-Custom-Parts" deviceset="MOUNTING_HOLE_M2_0_NPTH" device="" value="M2.0_NPTH" />
        <part name="H4" library="OwO-Custom-Parts" deviceset="MOUNTING_HOLE_M2_0_NPTH" device="" value="M2.0_NPTH" />
        <part name="FID1" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" value="FID_1MM" />
        <part name="FID2" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" value="FID_1MM" />
        <part name="FID3" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" value="FID_1MM" />
        <part name="FID4" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" value="FID_1MM" />
        <part name="FID5" library="OwO-Custom-Parts" deviceset="OPTICAL_FIDUCIAL_MARK_1MM" device="" value="FID_1MM" />
      </parts>
      <sheets>
        <sheet>
          <plain>
            <wire x1="0" y1="0" x2="419.1" y2="0" width="0.254" layer="97" />
            <wire x1="419.1" y1="0" x2="419.1" y2="297.18" width="0.254" layer="97" />
            <wire x1="419.1" y1="297.18" x2="0" y2="297.18" width="0.254" layer="97" />
            <wire x1="0" y1="297.18" x2="0" y2="0" width="0.254" layer="97" />
            <wire x1="284.48" y1="0" x2="284.48" y2="25.4" width="0.2032" layer="97" />
            <wire x1="284.48" y1="25.4" x2="419.1" y2="25.4" width="0.2032" layer="97" />
            <wire x1="284.48" y1="12.7" x2="419.1" y2="12.7" width="0.2032" layer="97" />
            <text x="287.02" y="17.78" size="2.54" layer="97">OwO Pad 2x1 Rev A — Sheet 1/2</text>
            <text x="287.02" y="7.62" size="2.032" layer="97">Dual-Input Power &amp; USB 2.0 Handoff</text>
            <text x="287.02" y="2.54" size="1.524" layer="97">GCT USB4105 (X=-29.0mm) + 5-Pin Mill-Max 399 (ADR-0012) + TPS2116 + TS3USB221A + TPS7A2033</text>
            <wire x1="10.16" y1="152.4" x2="177.8" y2="152.4" width="0.1524" layer="97" style="shortdash" />
            <wire x1="177.8" y1="152.4" x2="177.8" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="177.8" y1="284.48" x2="10.16" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="10.16" y1="284.48" x2="10.16" y2="152.4" width="0.1524" layer="97" style="shortdash" />
            <text x="12.7" y="280.67" size="2.032" layer="97">1A. REAR USB-C STANDALONE INPUT (X_w = -29.0 mm, Z = 10.63 mm)</text>
            <wire x1="10.16" y1="20.32" x2="177.8" y2="20.32" width="0.1524" layer="97" style="shortdash" />
            <wire x1="177.8" y1="20.32" x2="177.8" y2="144.78" width="0.1524" layer="97" style="shortdash" />
            <wire x1="177.8" y1="144.78" x2="10.16" y2="144.78" width="0.1524" layer="97" style="shortdash" />
            <wire x1="10.16" y1="144.78" x2="10.16" y2="20.32" width="0.1524" layer="97" style="shortdash" />
            <text x="12.7" y="140.97" size="2.032" layer="97">1B. REAR 5-PIN MAGNETIC POGO TARGET (ADR-0012, Z_pogo = 10.17 mm)</text>
            <wire x1="185.42" y1="152.4" x2="408.94" y2="152.4" width="0.1524" layer="97" style="shortdash" />
            <wire x1="408.94" y1="152.4" x2="408.94" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="408.94" y1="284.48" x2="185.42" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="185.42" y1="284.48" x2="185.42" y2="152.4" width="0.1524" layer="97" style="shortdash" />
            <text x="187.96" y="280.67" size="2.032" layer="97">1C. PRIORITY POWER MUX (TI TPS2116DRLR) &amp; 3.3V LDO (TI TPS7A2033PDBVR)</text>
            <wire x1="185.42" y1="33.02" x2="408.94" y2="33.02" width="0.1524" layer="97" style="shortdash" />
            <wire x1="408.94" y1="33.02" x2="408.94" y2="144.78" width="0.1524" layer="97" style="shortdash" />
            <wire x1="408.94" y1="144.78" x2="185.42" y2="144.78" width="0.1524" layer="97" style="shortdash" />
            <wire x1="185.42" y1="144.78" x2="185.42" y2="33.02" width="0.1524" layer="97" style="shortdash" />
            <text x="187.96" y="140.97" size="2.032" layer="97">1D. USB 2.0 1:2 DATA MULTIPLEXER (TI TS3USB221ARSER, ZERO BACK-FEED)</text>
            <wire x1="70.485" y1="238.125" x2="71.755" y2="239.395" width="0.1524" layer="94" />
            <wire x1="70.485" y1="239.395" x2="71.755" y2="238.125" width="0.1524" layer="94" />
            <wire x1="70.485" y1="235.585" x2="71.755" y2="236.855" width="0.1524" layer="94" />
            <wire x1="70.485" y1="236.855" x2="71.755" y2="235.585" width="0.1524" layer="94" />
            <text x="15.24" y="27.94" size="1.524" layer="97">ADR-0012: Pin 5 POGO_DOCK_ID -&gt; 10k to GND (Terminal reads 1.65V window; rejects shorts/open)</text>
            <wire x1="377.825" y1="235.585" x2="379.095" y2="236.855" width="0.1524" layer="94" />
            <wire x1="377.825" y1="236.855" x2="379.095" y2="235.585" width="0.1524" layer="94" />
            <text x="193.04" y="43.18" size="1.524" layer="97">PCB Finish Lock: 4L 1.6mm FR-4 (1x7628), Matte Black LPI Solder Mask + ENIG 2U" Gold + White Silkscreen</text>
          </plain>
          <instances>
            <instance part="J1" gate="G$1" x="45.72" y="236.22" />
            <instance part="SUP1" gate="G$1" x="12.7" y="243.84" rot="R90" />
            <instance part="SUP2" gate="G$1" x="78.74" y="228.6" rot="R90" />
            <instance part="R1" gate="G$1" x="101.6" y="254" rot="R270" />
            <instance part="SUP3" gate="G$1" x="101.6" y="246.38" />
            <instance part="R2" gate="G$1" x="121.92" y="254" rot="R270" />
            <instance part="SUP4" gate="G$1" x="121.92" y="246.38" />
            <instance part="U5" gate="G$1" x="134.62" y="200.66" />
            <instance part="SUP5" gate="G$1" x="104.14" y="200.66" rot="R270" />
            <instance part="SUP6" gate="G$1" x="165.1" y="200.66" rot="R270" />
            <instance part="J2" gate="G$1" x="55.88" y="96.52" />
            <instance part="SUP7" gate="G$1" x="27.94" y="101.6" rot="R90" />
            <instance part="SUP8" gate="G$1" x="27.94" y="93.98" rot="R270" />
            <instance part="R13" gate="G$1" x="55.88" y="53.34" rot="R270" />
            <instance part="SUP9" gate="G$1" x="55.88" y="45.72" />
            <instance part="U6" gate="G$1" x="134.62" y="96.52" />
            <instance part="SUP10" gate="G$1" x="104.14" y="96.52" rot="R270" />
            <instance part="SUP11" gate="G$1" x="165.1" y="96.52" rot="R270" />
            <instance part="U3" gate="G$1" x="241.3" y="236.22" />
            <instance part="SUP12" gate="G$1" x="208.28" y="241.3" rot="R90" />
            <instance part="SUP13" gate="G$1" x="208.28" y="238.76" rot="R90" />
            <instance part="SUP14" gate="G$1" x="208.28" y="233.68" rot="R90" />
            <instance part="SUP15" gate="G$1" x="208.28" y="231.14" rot="R270" />
            <instance part="SUP16" gate="G$1" x="276.86" y="241.3" rot="R270" />
            <instance part="R3" gate="G$1" x="200.66" y="193.04" rot="R270" />
            <instance part="SUP17" gate="G$1" x="200.66" y="200.66" />
            <instance part="R4" gate="G$1" x="218.44" y="193.04" rot="R270" />
            <instance part="SUP18" gate="G$1" x="218.44" y="185.42" />
            <instance part="R5" gate="G$1" x="241.3" y="193.04" rot="R270" />
            <instance part="SUP19" gate="G$1" x="241.3" y="200.66" />
            <instance part="R6" gate="G$1" x="276.86" y="193.04" />
            <instance part="C1" gate="G$1" x="200.66" y="261.62" rot="R270" />
            <instance part="SUP20" gate="G$1" x="200.66" y="269.24" />
            <instance part="SUP21" gate="G$1" x="200.66" y="254" />
            <instance part="C2" gate="G$1" x="215.9" y="261.62" rot="R270" />
            <instance part="SUP22" gate="G$1" x="215.9" y="269.24" />
            <instance part="SUP23" gate="G$1" x="215.9" y="254" />
            <instance part="C3" gate="G$1" x="231.14" y="261.62" rot="R270" />
            <instance part="SUP24" gate="G$1" x="231.14" y="269.24" />
            <instance part="SUP25" gate="G$1" x="231.14" y="254" />
            <instance part="C4" gate="G$1" x="246.38" y="261.62" rot="R270" />
            <instance part="SUP26" gate="G$1" x="246.38" y="269.24" />
            <instance part="SUP27" gate="G$1" x="246.38" y="254" />
            <instance part="C5" gate="G$1" x="266.7" y="261.62" rot="R270" />
            <instance part="SUP28" gate="G$1" x="266.7" y="269.24" />
            <instance part="SUP29" gate="G$1" x="266.7" y="254" />
            <instance part="C6" gate="G$1" x="281.94" y="261.62" rot="R270" />
            <instance part="SUP30" gate="G$1" x="281.94" y="269.24" />
            <instance part="SUP31" gate="G$1" x="281.94" y="254" />
            <instance part="U7" gate="G$1" x="353.06" y="236.22" />
            <instance part="SUP32" gate="G$1" x="320.04" y="238.76" rot="R90" />
            <instance part="SUP33" gate="G$1" x="322.58" y="233.68" rot="R270" />
            <instance part="SUP34" gate="G$1" x="383.54" y="238.76" rot="R270" />
            <instance part="C11" gate="G$1" x="322.58" y="193.04" rot="R270" />
            <instance part="SUP35" gate="G$1" x="322.58" y="200.66" />
            <instance part="SUP36" gate="G$1" x="322.58" y="185.42" />
            <instance part="C7" gate="G$1" x="365.76" y="193.04" rot="R270" />
            <instance part="SUP37" gate="G$1" x="365.76" y="200.66" />
            <instance part="SUP38" gate="G$1" x="365.76" y="185.42" />
            <instance part="C8" gate="G$1" x="381" y="193.04" rot="R270" />
            <instance part="SUP39" gate="G$1" x="381" y="200.66" />
            <instance part="SUP40" gate="G$1" x="381" y="185.42" />
            <instance part="U4" gate="G$1" x="256.54" y="96.52" />
            <instance part="SUP41" gate="G$1" x="223.52" y="91.44" rot="R270" />
            <instance part="SUP42" gate="G$1" x="289.56" y="99.06" rot="R270" />
            <instance part="SUP43" gate="G$1" x="289.56" y="96.52" rot="R90" />
            <instance part="C37" gate="G$1" x="335.28" y="96.52" rot="R270" />
            <instance part="SUP44" gate="G$1" x="335.28" y="104.14" />
            <instance part="SUP45" gate="G$1" x="335.28" y="88.9" />
            <instance part="C10" gate="G$1" x="353.06" y="96.52" rot="R270" />
            <instance part="SUP46" gate="G$1" x="353.06" y="104.14" />
            <instance part="SUP47" gate="G$1" x="353.06" y="88.9" />
          </instances>
          <busses />
          <nets>
            <net name="PAD_USBC_5V_VBUS" class="1">
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_VBUS_POWER_A4_B9" />
                <pinref part="J1" gate="G$1" pin="USB_VBUS_POWER_B4_A9" />
                <pinref part="SUP1" gate="G$1" pin="PAD_USBC_5V_VBUS" />
                <wire x1="15.24" y1="241.3" x2="15.24" y2="243.84" width="0.1524" layer="91" />
                <wire x1="20.32" y1="243.84" x2="15.24" y2="243.84" width="0.1524" layer="91" />
                <wire x1="20.32" y1="241.3" x2="15.24" y2="241.3" width="0.1524" layer="91" />
                <wire x1="15.24" y1="243.84" x2="12.7" y2="243.84" width="0.1524" layer="91" />
                <junction x="15.24" y="243.84" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="VBUS_CLAMP_RAIL" />
                <pinref part="SUP6" gate="G$1" pin="PAD_USBC_5V_VBUS" />
                <wire x1="160.02" y1="200.66" x2="165.1" y2="200.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U3" gate="G$1" pin="PRIORITY_INPUT_USBC_VIN1" />
                <pinref part="SUP12" gate="G$1" pin="PAD_USBC_5V_VBUS" />
                <wire x1="213.36" y1="241.3" x2="208.28" y2="241.3" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U3" gate="G$1" pin="MODE_SELECT_PRIORITY" />
                <pinref part="SUP14" gate="G$1" pin="PAD_USBC_5V_VBUS" />
                <wire x1="213.36" y1="233.68" x2="208.28" y2="233.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R3" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP17" gate="G$1" pin="PAD_USBC_5V_VBUS" />
                <wire x1="200.66" y1="198.12" x2="200.66" y2="200.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C1" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP20" gate="G$1" pin="PAD_USBC_5V_VBUS" />
                <wire x1="200.66" y1="266.7" x2="200.66" y2="269.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C2" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP22" gate="G$1" pin="PAD_USBC_5V_VBUS" />
                <wire x1="215.9" y1="266.7" x2="215.9" y2="269.24" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="USB_TYPE_C_DATA_POSITIVE" class="2">
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_DATA_POSITIVE_DP1_A6" />
                <wire x1="20.32" y1="238.76" x2="12.7" y2="238.76" width="0.1524" layer="91" />
                <label x="13.97" y="239.395" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_DATA_POSITIVE_DP2_B6" />
                <wire x1="20.32" y1="236.22" x2="12.7" y2="236.22" width="0.1524" layer="91" />
                <label x="13.97" y="236.855" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="DATA_LINE_1_CONNECTOR_SIDE" />
                <wire x1="109.22" y1="203.2" x2="101.6" y2="203.2" width="0.1524" layer="91" />
                <label x="102.87" y="203.835" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="DATA_LINE_1_CONTROLLER_SIDE" />
                <wire x1="160.02" y1="203.2" x2="167.64" y2="203.2" width="0.1524" layer="91" />
                <label x="161.29" y="203.835" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="PORT2_USBC_USB_D_POSITIVE_2DP" />
                <wire x1="228.6" y1="99.06" x2="220.98" y2="99.06" width="0.1524" layer="91" />
                <label x="222.25" y="99.695" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_TYPE_C_DATA_NEGATIVE" class="2">
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_DATA_NEGATIVE_DN1_A7" />
                <wire x1="20.32" y1="233.68" x2="12.7" y2="233.68" width="0.1524" layer="91" />
                <label x="13.97" y="234.315" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="J1" gate="G$1" pin="USB_DATA_NEGATIVE_DN2_B7" />
                <wire x1="20.32" y1="231.14" x2="12.7" y2="231.14" width="0.1524" layer="91" />
                <label x="13.97" y="231.775" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="DATA_LINE_2_CONNECTOR_SIDE" />
                <wire x1="109.22" y1="198.12" x2="101.6" y2="198.12" width="0.1524" layer="91" />
                <label x="102.87" y="198.755" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="DATA_LINE_2_CONTROLLER_SIDE" />
                <wire x1="160.02" y1="198.12" x2="167.64" y2="198.12" width="0.1524" layer="91" />
                <label x="161.29" y="198.755" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="PORT2_USBC_USB_D_NEGATIVE_2DN" />
                <wire x1="228.6" y1="96.52" x2="220.98" y2="96.52" width="0.1524" layer="91" />
                <label x="222.25" y="97.155" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_TYPE_C_CC1_SINK" class="0">
              <segment>
                <pinref part="J1" gate="G$1" pin="CONFIG_CHANNEL_CC1_A5" />
                <wire x1="71.12" y1="243.84" x2="78.74" y2="243.84" width="0.1524" layer="91" />
                <label x="72.39" y="244.475" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R1" gate="G$1" pin="TERMINAL_1" />
                <wire x1="101.6" y1="259.08" x2="101.6" y2="264.16" width="0.1524" layer="91" />
                <label x="102.235" y="260.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_TYPE_C_CC2_SINK" class="0">
              <segment>
                <pinref part="J1" gate="G$1" pin="CONFIG_CHANNEL_CC2_B5" />
                <wire x1="71.12" y1="241.3" x2="78.74" y2="241.3" width="0.1524" layer="91" />
                <label x="72.39" y="241.935" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R2" gate="G$1" pin="TERMINAL_1" />
                <wire x1="121.92" y1="259.08" x2="121.92" y2="264.16" width="0.1524" layer="91" />
                <label x="122.555" y="260.35" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="GND" class="1">
              <segment>
                <pinref part="J1" gate="G$1" pin="GROUND_A1_B12" />
                <pinref part="J1" gate="G$1" pin="GROUND_B1_A12" />
                <pinref part="J1" gate="G$1" pin="CHASSIS_SHIELD_GROUND" />
                <pinref part="SUP2" gate="G$1" pin="GND" />
                <wire x1="76.2" y1="228.6" x2="76.2" y2="233.68" width="0.1524" layer="91" />
                <wire x1="71.12" y1="233.68" x2="76.2" y2="233.68" width="0.1524" layer="91" />
                <wire x1="71.12" y1="231.14" x2="76.2" y2="231.14" width="0.1524" layer="91" />
                <wire x1="71.12" y1="228.6" x2="76.2" y2="228.6" width="0.1524" layer="91" />
                <wire x1="76.2" y1="228.6" x2="78.74" y2="228.6" width="0.1524" layer="91" />
                <junction x="76.2" y="228.6" />
                <junction x="76.2" y="231.14" />
              </segment>
              <segment>
                <pinref part="R1" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP3" gate="G$1" pin="GND" />
                <wire x1="101.6" y1="248.92" x2="101.6" y2="246.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R2" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP4" gate="G$1" pin="GND" />
                <wire x1="121.92" y1="248.92" x2="121.92" y2="246.38" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U5" gate="G$1" pin="GROUND" />
                <pinref part="SUP5" gate="G$1" pin="GND" />
                <wire x1="109.22" y1="200.66" x2="104.14" y2="200.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="J2" gate="G$1" pin="PIN4_GROUND" />
                <pinref part="SUP8" gate="G$1" pin="GND" />
                <wire x1="33.02" y1="93.98" x2="27.94" y2="93.98" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R13" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP9" gate="G$1" pin="GND" />
                <wire x1="55.88" y1="48.26" x2="55.88" y2="45.72" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="GROUND" />
                <pinref part="SUP10" gate="G$1" pin="GND" />
                <wire x1="109.22" y1="96.52" x2="104.14" y2="96.52" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U3" gate="G$1" pin="GROUND" />
                <pinref part="SUP15" gate="G$1" pin="GND" />
                <wire x1="213.36" y1="231.14" x2="208.28" y2="231.14" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R4" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP18" gate="G$1" pin="GND" />
                <wire x1="218.44" y1="187.96" x2="218.44" y2="185.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C1" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP21" gate="G$1" pin="GND" />
                <wire x1="200.66" y1="256.54" x2="200.66" y2="254" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C2" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP23" gate="G$1" pin="GND" />
                <wire x1="215.9" y1="256.54" x2="215.9" y2="254" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C3" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP25" gate="G$1" pin="GND" />
                <wire x1="231.14" y1="256.54" x2="231.14" y2="254" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C4" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP27" gate="G$1" pin="GND" />
                <wire x1="246.38" y1="256.54" x2="246.38" y2="254" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C5" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP29" gate="G$1" pin="GND" />
                <wire x1="266.7" y1="256.54" x2="266.7" y2="254" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C6" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP31" gate="G$1" pin="GND" />
                <wire x1="281.94" y1="256.54" x2="281.94" y2="254" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U7" gate="G$1" pin="GROUND" />
                <pinref part="SUP33" gate="G$1" pin="GND" />
                <wire x1="327.66" y1="233.68" x2="322.58" y2="233.68" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C11" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP36" gate="G$1" pin="GND" />
                <wire x1="322.58" y1="187.96" x2="322.58" y2="185.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C7" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP38" gate="G$1" pin="GND" />
                <wire x1="365.76" y1="187.96" x2="365.76" y2="185.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C8" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP40" gate="G$1" pin="GND" />
                <wire x1="381" y1="187.96" x2="381" y2="185.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="OUTPUT_ENABLE_ACTIVE_LOW_OE_N" />
                <pinref part="SUP41" gate="G$1" pin="GND" />
                <wire x1="228.6" y1="91.44" x2="223.52" y2="91.44" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="GROUND" />
                <pinref part="SUP43" gate="G$1" pin="GND" />
                <wire x1="284.48" y1="96.52" x2="289.56" y2="96.52" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C37" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP45" gate="G$1" pin="GND" />
                <wire x1="335.28" y1="91.44" x2="335.28" y2="88.9" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C10" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP47" gate="G$1" pin="GND" />
                <wire x1="353.06" y1="91.44" x2="353.06" y2="88.9" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="PAD_POGO_5V_VBUS" class="1">
              <segment>
                <pinref part="J2" gate="G$1" pin="PIN1_POWER_5V_VBUS" />
                <pinref part="SUP7" gate="G$1" pin="PAD_POGO_5V_VBUS" />
                <wire x1="33.02" y1="101.6" x2="27.94" y2="101.6" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="VBUS_CLAMP_RAIL" />
                <pinref part="SUP11" gate="G$1" pin="PAD_POGO_5V_VBUS" />
                <wire x1="160.02" y1="96.52" x2="165.1" y2="96.52" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U3" gate="G$1" pin="FALLBACK_INPUT_POGO_VIN2" />
                <pinref part="SUP13" gate="G$1" pin="PAD_POGO_5V_VBUS" />
                <wire x1="213.36" y1="238.76" x2="208.28" y2="238.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C3" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP24" gate="G$1" pin="PAD_POGO_5V_VBUS" />
                <wire x1="231.14" y1="266.7" x2="231.14" y2="269.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C4" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP26" gate="G$1" pin="PAD_POGO_5V_VBUS" />
                <wire x1="246.38" y1="266.7" x2="246.38" y2="269.24" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="POGO_DOCK_USB_D_NEGATIVE" class="2">
              <segment>
                <pinref part="J2" gate="G$1" pin="PIN2_USB_D_MINUS" />
                <wire x1="33.02" y1="99.06" x2="25.4" y2="99.06" width="0.1524" layer="91" />
                <label x="26.67" y="99.695" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="DATA_LINE_2_CONNECTOR_SIDE" />
                <wire x1="109.22" y1="93.98" x2="101.6" y2="93.98" width="0.1524" layer="91" />
                <label x="102.87" y="94.615" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="DATA_LINE_2_CONTROLLER_SIDE" />
                <wire x1="160.02" y1="93.98" x2="167.64" y2="93.98" width="0.1524" layer="91" />
                <label x="161.29" y="94.615" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="PORT1_POGO_USB_D_NEGATIVE_1DN" />
                <wire x1="228.6" y1="101.6" x2="220.98" y2="101.6" width="0.1524" layer="91" />
                <label x="222.25" y="102.235" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_USB_D_POSITIVE" class="2">
              <segment>
                <pinref part="J2" gate="G$1" pin="PIN3_USB_D_PLUS" />
                <wire x1="33.02" y1="96.52" x2="25.4" y2="96.52" width="0.1524" layer="91" />
                <label x="26.67" y="97.155" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="DATA_LINE_1_CONNECTOR_SIDE" />
                <wire x1="109.22" y1="99.06" x2="101.6" y2="99.06" width="0.1524" layer="91" />
                <label x="102.87" y="99.695" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U6" gate="G$1" pin="DATA_LINE_1_CONTROLLER_SIDE" />
                <wire x1="160.02" y1="99.06" x2="167.64" y2="99.06" width="0.1524" layer="91" />
                <label x="161.29" y="99.695" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="PORT1_POGO_USB_D_POSITIVE_1DP" />
                <wire x1="228.6" y1="104.14" x2="220.98" y2="104.14" width="0.1524" layer="91" />
                <label x="222.25" y="104.775" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POGO_DOCK_ID" class="0">
              <segment>
                <pinref part="J2" gate="G$1" pin="PIN5_POGO_DOCK_ID" />
                <wire x1="33.02" y1="91.44" x2="25.4" y2="91.44" width="0.1524" layer="91" />
                <label x="26.67" y="92.075" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R13" gate="G$1" pin="TERMINAL_1" />
                <wire x1="55.88" y1="58.42" x2="55.88" y2="63.5" width="0.1524" layer="91" />
                <label x="56.515" y="59.69" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="POWER_MUX_PRIORITY_THRESHOLD_PR1" class="0">
              <segment>
                <pinref part="U3" gate="G$1" pin="PRIORITY_THRESHOLD_PR1" />
                <wire x1="213.36" y1="236.22" x2="205.74" y2="236.22" width="0.1524" layer="91" />
                <label x="207.01" y="236.855" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R3" gate="G$1" pin="TERMINAL_2" />
                <wire x1="200.66" y1="187.96" x2="200.66" y2="182.88" width="0.1524" layer="91" />
                <label x="201.295" y="184.15" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R4" gate="G$1" pin="TERMINAL_1" />
                <wire x1="218.44" y1="198.12" x2="218.44" y2="203.2" width="0.1524" layer="91" />
                <label x="219.075" y="199.39" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="SYSTEM_5V" class="1">
              <segment>
                <pinref part="U3" gate="G$1" pin="MUXED_POWER_OUTPUT_VOUT_P2" />
                <pinref part="U3" gate="G$1" pin="MUXED_POWER_OUTPUT_VOUT_P7" />
                <pinref part="SUP16" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="274.32" y1="238.76" x2="274.32" y2="241.3" width="0.1524" layer="91" />
                <wire x1="269.24" y1="241.3" x2="274.32" y2="241.3" width="0.1524" layer="91" />
                <wire x1="269.24" y1="238.76" x2="274.32" y2="238.76" width="0.1524" layer="91" />
                <wire x1="274.32" y1="241.3" x2="276.86" y2="241.3" width="0.1524" layer="91" />
                <junction x="274.32" y="241.3" />
              </segment>
              <segment>
                <pinref part="C5" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP28" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="266.7" y1="266.7" x2="266.7" y2="269.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C6" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP30" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="281.94" y1="266.7" x2="281.94" y2="269.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U7" gate="G$1" pin="POWER_INPUT_IN" />
                <pinref part="U7" gate="G$1" pin="ENABLE_ACTIVE_HIGH_EN" />
                <pinref part="SUP32" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="322.58" y1="236.22" x2="322.58" y2="238.76" width="0.1524" layer="91" />
                <wire x1="327.66" y1="238.76" x2="322.58" y2="238.76" width="0.1524" layer="91" />
                <wire x1="327.66" y1="236.22" x2="322.58" y2="236.22" width="0.1524" layer="91" />
                <wire x1="322.58" y1="238.76" x2="320.04" y2="238.76" width="0.1524" layer="91" />
                <junction x="322.58" y="238.76" />
              </segment>
              <segment>
                <pinref part="C11" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP35" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="322.58" y1="198.12" x2="322.58" y2="200.66" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="USB_SOURCE_DETECT_STATUS" class="0">
              <segment>
                <pinref part="U3" gate="G$1" pin="SOURCE_STATUS_OPEN_DRAIN_ST" />
                <wire x1="269.24" y1="236.22" x2="276.86" y2="236.22" width="0.1524" layer="91" />
                <label x="270.51" y="236.855" size="1.27" layer="95" xref="yes" />
              </segment>
              <segment>
                <pinref part="R5" gate="G$1" pin="TERMINAL_2" />
                <wire x1="241.3" y1="187.96" x2="241.3" y2="182.88" width="0.1524" layer="91" />
                <label x="241.935" y="184.15" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R6" gate="G$1" pin="TERMINAL_1" />
                <wire x1="271.78" y1="193.04" x2="266.7" y2="193.04" width="0.1524" layer="91" />
                <label x="267.97" y="193.675" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="CHANNEL_SELECT_INPUT_S" />
                <wire x1="228.6" y1="93.98" x2="220.98" y2="93.98" width="0.1524" layer="91" />
                <label x="222.25" y="94.615" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="SYSTEM_3V3" class="1">
              <segment>
                <pinref part="R5" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP19" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="241.3" y1="198.12" x2="241.3" y2="200.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U7" gate="G$1" pin="REGULATED_3V3_OUTPUT_OUT" />
                <pinref part="SUP34" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="378.46" y1="238.76" x2="383.54" y2="238.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C7" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP37" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="365.76" y1="198.12" x2="365.76" y2="200.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C8" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP39" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="381" y1="198.12" x2="381" y2="200.66" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U4" gate="G$1" pin="POWER_SUPPLY_3V3_VCC" />
                <pinref part="SUP42" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="284.48" y1="99.06" x2="289.56" y2="99.06" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C37" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP44" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="335.28" y1="101.6" x2="335.28" y2="104.14" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C10" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP46" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="353.06" y1="101.6" x2="353.06" y2="104.14" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="USB_SOURCE_DETECT_MCU_GPIO29" class="0">
              <segment>
                <pinref part="R6" gate="G$1" pin="TERMINAL_2" />
                <wire x1="281.94" y1="193.04" x2="287.02" y2="193.04" width="0.1524" layer="91" />
                <label x="283.21" y="193.675" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_MUX_COMMON_DATA_POSITIVE" class="2">
              <segment>
                <pinref part="U4" gate="G$1" pin="COMMON_MCU_USB_D_POSITIVE_DP" />
                <wire x1="284.48" y1="104.14" x2="292.1" y2="104.14" width="0.1524" layer="91" />
                <label x="285.75" y="104.775" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_MUX_COMMON_DATA_NEGATIVE" class="2">
              <segment>
                <pinref part="U4" gate="G$1" pin="COMMON_MCU_USB_D_NEGATIVE_DN" />
                <wire x1="284.48" y1="101.6" x2="292.1" y2="101.6" width="0.1524" layer="91" />
                <label x="285.75" y="102.235" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
          </nets>
        </sheet>
        <sheet>
          <plain>
            <wire x1="0" y1="0" x2="419.1" y2="0" width="0.254" layer="97" />
            <wire x1="419.1" y1="0" x2="419.1" y2="297.18" width="0.254" layer="97" />
            <wire x1="419.1" y1="297.18" x2="0" y2="297.18" width="0.254" layer="97" />
            <wire x1="0" y1="297.18" x2="0" y2="0" width="0.254" layer="97" />
            <wire x1="284.48" y1="0" x2="284.48" y2="25.4" width="0.2032" layer="97" />
            <wire x1="284.48" y1="25.4" x2="419.1" y2="25.4" width="0.2032" layer="97" />
            <wire x1="284.48" y1="12.7" x2="419.1" y2="12.7" width="0.2032" layer="97" />
            <text x="287.02" y="17.78" size="2.54" layer="97">OwO Pad 2x1 Rev A — Sheet 2/2</text>
            <text x="287.02" y="7.62" size="2.032" layer="97">RP2040 Core, QSPI Flash, 3x Direct-Pin MX &amp; 7x Dual-Side RGB</text>
            <text x="287.02" y="2.54" size="1.524" layer="97">RP2040 + GD25Q16ESIGR + ABM8-272-T3 (15pF) + 3x Kailh + 7x SK6812MINI-E + Bench Recovery</text>
            <wire x1="10.16" y1="104.14" x2="152.4" y2="104.14" width="0.1524" layer="97" style="shortdash" />
            <wire x1="152.4" y1="104.14" x2="152.4" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="152.4" y1="284.48" x2="10.16" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="10.16" y1="284.48" x2="10.16" y2="104.14" width="0.1524" layer="97" style="shortdash" />
            <text x="12.7" y="280.67" size="2.032" layer="97">2A. RASPBERRY PI RP2040 CORE &amp; DECOUPLING (SC0914)</text>
            <wire x1="160.02" y1="198.12" x2="289.56" y2="198.12" width="0.1524" layer="97" style="shortdash" />
            <wire x1="289.56" y1="198.12" x2="289.56" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="289.56" y1="284.48" x2="160.02" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="160.02" y1="284.48" x2="160.02" y2="198.12" width="0.1524" layer="97" style="shortdash" />
            <text x="162.56" y="280.67" size="2.032" layer="97">2B. QSPI NOR FLASH (GD25Q16ESIGR 208-MIL) &amp; 12 MHZ XTAL (ABM8-272-T3)</text>
            <wire x1="297.18" y1="198.12" x2="408.94" y2="198.12" width="0.1524" layer="97" style="shortdash" />
            <wire x1="408.94" y1="198.12" x2="408.94" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="408.94" y1="284.48" x2="297.18" y2="284.48" width="0.1524" layer="97" style="shortdash" />
            <wire x1="297.18" y1="284.48" x2="297.18" y2="198.12" width="0.1524" layer="97" style="shortdash" />
            <text x="299.72" y="280.67" size="2.032" layer="97">2C. 3x DIRECT-PIN MX HOT-SWAP SOCKETS (KAILH, ZERO DIODES)</text>
            <wire x1="160.02" y1="33.02" x2="408.94" y2="33.02" width="0.1524" layer="97" style="shortdash" />
            <wire x1="408.94" y1="33.02" x2="408.94" y2="190.5" width="0.1524" layer="97" style="shortdash" />
            <wire x1="408.94" y1="190.5" x2="160.02" y2="190.5" width="0.1524" layer="97" style="shortdash" />
            <wire x1="160.02" y1="190.5" x2="160.02" y2="33.02" width="0.1524" layer="97" style="shortdash" />
            <text x="162.56" y="186.69" size="2.032" layer="97">2D. 7x DUAL-SIDE SK6812MINI-E RGB CHAIN (&lt;=148.2 mA CAP) &amp; LEVEL SHIFTER</text>
            <wire x1="10.16" y1="20.32" x2="152.4" y2="20.32" width="0.1524" layer="97" style="shortdash" />
            <wire x1="152.4" y1="20.32" x2="152.4" y2="96.52" width="0.1524" layer="97" style="shortdash" />
            <wire x1="152.4" y1="96.52" x2="10.16" y2="96.52" width="0.1524" layer="97" style="shortdash" />
            <wire x1="10.16" y1="96.52" x2="10.16" y2="20.32" width="0.1524" layer="97" style="shortdash" />
            <text x="12.7" y="92.71" size="2.032" layer="97">2E. BENCH RECOVERY TEST PADS (DNP), MOUNTING HOLES &amp; FIDUCIALS</text>
            <wire x1="106.045" y1="245.745" x2="107.315" y2="247.015" width="0.1524" layer="94" />
            <wire x1="106.045" y1="247.015" x2="107.315" y2="245.745" width="0.1524" layer="94" />
            <wire x1="106.045" y1="243.205" x2="107.315" y2="244.475" width="0.1524" layer="94" />
            <wire x1="106.045" y1="244.475" x2="107.315" y2="243.205" width="0.1524" layer="94" />
            <wire x1="106.045" y1="233.045" x2="107.315" y2="234.315" width="0.1524" layer="94" />
            <wire x1="106.045" y1="234.315" x2="107.315" y2="233.045" width="0.1524" layer="94" />
            <wire x1="106.045" y1="230.505" x2="107.315" y2="231.775" width="0.1524" layer="94" />
            <wire x1="106.045" y1="231.775" x2="107.315" y2="230.505" width="0.1524" layer="94" />
            <wire x1="106.045" y1="227.965" x2="107.315" y2="229.235" width="0.1524" layer="94" />
            <wire x1="106.045" y1="229.235" x2="107.315" y2="227.965" width="0.1524" layer="94" />
            <wire x1="106.045" y1="225.425" x2="107.315" y2="226.695" width="0.1524" layer="94" />
            <wire x1="106.045" y1="226.695" x2="107.315" y2="225.425" width="0.1524" layer="94" />
            <wire x1="106.045" y1="222.885" x2="107.315" y2="224.155" width="0.1524" layer="94" />
            <wire x1="106.045" y1="224.155" x2="107.315" y2="222.885" width="0.1524" layer="94" />
            <wire x1="106.045" y1="220.345" x2="107.315" y2="221.615" width="0.1524" layer="94" />
            <wire x1="106.045" y1="221.615" x2="107.315" y2="220.345" width="0.1524" layer="94" />
            <wire x1="106.045" y1="217.805" x2="107.315" y2="219.075" width="0.1524" layer="94" />
            <wire x1="106.045" y1="219.075" x2="107.315" y2="217.805" width="0.1524" layer="94" />
            <wire x1="106.045" y1="215.265" x2="107.315" y2="216.535" width="0.1524" layer="94" />
            <wire x1="106.045" y1="216.535" x2="107.315" y2="215.265" width="0.1524" layer="94" />
            <wire x1="106.045" y1="212.725" x2="107.315" y2="213.995" width="0.1524" layer="94" />
            <wire x1="106.045" y1="213.995" x2="107.315" y2="212.725" width="0.1524" layer="94" />
            <wire x1="106.045" y1="210.185" x2="107.315" y2="211.455" width="0.1524" layer="94" />
            <wire x1="106.045" y1="211.455" x2="107.315" y2="210.185" width="0.1524" layer="94" />
            <wire x1="106.045" y1="207.645" x2="107.315" y2="208.915" width="0.1524" layer="94" />
            <wire x1="106.045" y1="208.915" x2="107.315" y2="207.645" width="0.1524" layer="94" />
            <wire x1="106.045" y1="202.565" x2="107.315" y2="203.835" width="0.1524" layer="94" />
            <wire x1="106.045" y1="203.835" x2="107.315" y2="202.565" width="0.1524" layer="94" />
            <wire x1="106.045" y1="200.025" x2="107.315" y2="201.295" width="0.1524" layer="94" />
            <wire x1="106.045" y1="201.295" x2="107.315" y2="200.025" width="0.1524" layer="94" />
            <wire x1="106.045" y1="197.485" x2="107.315" y2="198.755" width="0.1524" layer="94" />
            <wire x1="106.045" y1="198.755" x2="107.315" y2="197.485" width="0.1524" layer="94" />
            <wire x1="106.045" y1="194.945" x2="107.315" y2="196.215" width="0.1524" layer="94" />
            <wire x1="106.045" y1="196.215" x2="107.315" y2="194.945" width="0.1524" layer="94" />
            <wire x1="106.045" y1="192.405" x2="107.315" y2="193.675" width="0.1524" layer="94" />
            <wire x1="106.045" y1="193.675" x2="107.315" y2="192.405" width="0.1524" layer="94" />
            <wire x1="106.045" y1="189.865" x2="107.315" y2="191.135" width="0.1524" layer="94" />
            <wire x1="106.045" y1="191.135" x2="107.315" y2="189.865" width="0.1524" layer="94" />
            <wire x1="106.045" y1="187.325" x2="107.315" y2="188.595" width="0.1524" layer="94" />
            <wire x1="106.045" y1="188.595" x2="107.315" y2="187.325" width="0.1524" layer="94" />
            <wire x1="106.045" y1="184.785" x2="107.315" y2="186.055" width="0.1524" layer="94" />
            <wire x1="106.045" y1="186.055" x2="107.315" y2="184.785" width="0.1524" layer="94" />
            <wire x1="106.045" y1="182.245" x2="107.315" y2="183.515" width="0.1524" layer="94" />
            <wire x1="106.045" y1="183.515" x2="107.315" y2="182.245" width="0.1524" layer="94" />
            <wire x1="106.045" y1="179.705" x2="107.315" y2="180.975" width="0.1524" layer="94" />
            <wire x1="106.045" y1="180.975" x2="107.315" y2="179.705" width="0.1524" layer="94" />
            <wire x1="106.045" y1="177.165" x2="107.315" y2="178.435" width="0.1524" layer="94" />
            <wire x1="106.045" y1="178.435" x2="107.315" y2="177.165" width="0.1524" layer="94" />
            <wire x1="106.045" y1="174.625" x2="107.315" y2="175.895" width="0.1524" layer="94" />
            <wire x1="106.045" y1="175.895" x2="107.315" y2="174.625" width="0.1524" layer="94" />
            <wire x1="174.625" y1="164.465" x2="175.895" y2="165.735" width="0.1524" layer="94" />
            <wire x1="174.625" y1="165.735" x2="175.895" y2="164.465" width="0.1524" layer="94" />
            <wire x1="314.325" y1="60.325" x2="315.595" y2="61.595" width="0.1524" layer="94" />
            <wire x1="314.325" y1="61.595" x2="315.595" y2="60.325" width="0.1524" layer="94" />
          </plain>
          <instances>
            <instance part="U1" gate="G$1" x="78.74" y="208.28" />
            <instance part="SUP48" gate="G$1" x="43.18" y="246.38" rot="R90" />
            <instance part="SUP49" gate="G$1" x="43.18" y="223.52" rot="R90" />
            <instance part="SUP50" gate="G$1" x="43.18" y="205.74" rot="R270" />
            <instance part="C26" gate="G$1" x="17.78" y="144.78" rot="R270" />
            <instance part="SUP51" gate="G$1" x="17.78" y="152.4" />
            <instance part="SUP52" gate="G$1" x="17.78" y="137.16" />
            <instance part="C21" gate="G$1" x="30.48" y="144.78" rot="R270" />
            <instance part="SUP53" gate="G$1" x="30.48" y="152.4" />
            <instance part="SUP54" gate="G$1" x="30.48" y="137.16" />
            <instance part="C12" gate="G$1" x="43.18" y="144.78" rot="R270" />
            <instance part="SUP55" gate="G$1" x="43.18" y="152.4" />
            <instance part="SUP56" gate="G$1" x="43.18" y="137.16" />
            <instance part="C13" gate="G$1" x="55.88" y="144.78" rot="R270" />
            <instance part="SUP57" gate="G$1" x="55.88" y="152.4" />
            <instance part="SUP58" gate="G$1" x="55.88" y="137.16" />
            <instance part="C14" gate="G$1" x="68.58" y="144.78" rot="R270" />
            <instance part="SUP59" gate="G$1" x="68.58" y="152.4" />
            <instance part="SUP60" gate="G$1" x="68.58" y="137.16" />
            <instance part="C15" gate="G$1" x="81.28" y="144.78" rot="R270" />
            <instance part="SUP61" gate="G$1" x="81.28" y="152.4" />
            <instance part="SUP62" gate="G$1" x="81.28" y="137.16" />
            <instance part="C16" gate="G$1" x="93.98" y="144.78" rot="R270" />
            <instance part="SUP63" gate="G$1" x="93.98" y="152.4" />
            <instance part="SUP64" gate="G$1" x="93.98" y="137.16" />
            <instance part="C17" gate="G$1" x="106.68" y="144.78" rot="R270" />
            <instance part="SUP65" gate="G$1" x="106.68" y="152.4" />
            <instance part="SUP66" gate="G$1" x="106.68" y="137.16" />
            <instance part="C20" gate="G$1" x="119.38" y="144.78" rot="R270" />
            <instance part="SUP67" gate="G$1" x="119.38" y="152.4" />
            <instance part="SUP68" gate="G$1" x="119.38" y="137.16" />
            <instance part="C39" gate="G$1" x="132.08" y="144.78" rot="R270" />
            <instance part="SUP69" gate="G$1" x="132.08" y="152.4" />
            <instance part="SUP70" gate="G$1" x="132.08" y="137.16" />
            <instance part="C22" gate="G$1" x="17.78" y="119.38" rot="R270" />
            <instance part="SUP71" gate="G$1" x="17.78" y="127" />
            <instance part="SUP72" gate="G$1" x="17.78" y="111.76" />
            <instance part="C18" gate="G$1" x="33.02" y="119.38" rot="R270" />
            <instance part="SUP73" gate="G$1" x="33.02" y="127" />
            <instance part="SUP74" gate="G$1" x="33.02" y="111.76" />
            <instance part="C19" gate="G$1" x="48.26" y="119.38" rot="R270" />
            <instance part="SUP75" gate="G$1" x="48.26" y="127" />
            <instance part="SUP76" gate="G$1" x="48.26" y="111.76" />
            <instance part="R7" gate="G$1" x="81.28" y="127" />
            <instance part="R8" gate="G$1" x="81.28" y="114.3" />
            <instance part="R12" gate="G$1" x="119.38" y="119.38" rot="R270" />
            <instance part="SUP77" gate="G$1" x="119.38" y="127" />
            <instance part="C25" gate="G$1" x="137.16" y="119.38" rot="R270" />
            <instance part="SUP78" gate="G$1" x="137.16" y="111.76" />
            <instance part="U2" gate="G$1" x="226.06" y="261.62" />
            <instance part="SUP79" gate="G$1" x="195.58" y="261.62" rot="R90" />
            <instance part="SUP80" gate="G$1" x="195.58" y="259.08" rot="R270" />
            <instance part="R10" gate="G$1" x="175.26" y="233.68" rot="R270" />
            <instance part="SUP81" gate="G$1" x="175.26" y="241.3" />
            <instance part="R11" gate="G$1" x="205.74" y="233.68" />
            <instance part="C36" gate="G$1" x="254" y="233.68" rot="R270" />
            <instance part="SUP82" gate="G$1" x="254" y="241.3" />
            <instance part="SUP83" gate="G$1" x="254" y="226.06" />
            <instance part="C27" gate="G$1" x="271.78" y="233.68" rot="R270" />
            <instance part="SUP84" gate="G$1" x="271.78" y="241.3" />
            <instance part="SUP85" gate="G$1" x="271.78" y="226.06" />
            <instance part="Y1" gate="G$1" x="226.06" y="210.82" />
            <instance part="SUP86" gate="G$1" x="198.12" y="210.82" rot="R270" />
            <instance part="SUP87" gate="G$1" x="254" y="210.82" rot="R90" />
            <instance part="C23" gate="G$1" x="175.26" y="210.82" rot="R270" />
            <instance part="SUP88" gate="G$1" x="175.26" y="203.2" />
            <instance part="C24" gate="G$1" x="276.86" y="210.82" rot="R270" />
            <instance part="SUP89" gate="G$1" x="276.86" y="203.2" />
            <instance part="R9" gate="G$1" x="243.84" y="233.68" />
            <instance part="SW1" gate="G$1" x="353.06" y="264.16" />
            <instance part="SUP90" gate="G$1" x="381" y="266.7" rot="R90" />
            <instance part="SW2" gate="G$1" x="353.06" y="238.76" />
            <instance part="SUP91" gate="G$1" x="381" y="241.3" rot="R90" />
            <instance part="SW3" gate="G$1" x="353.06" y="213.36" />
            <instance part="SUP92" gate="G$1" x="381" y="215.9" rot="R90" />
            <instance part="U8" gate="G$1" x="200.66" y="165.1" />
            <instance part="SUP93" gate="G$1" x="170.18" y="162.56" rot="R270" />
            <instance part="SUP94" gate="G$1" x="231.14" y="167.64" rot="R270" />
            <instance part="R14" gate="G$1" x="172.72" y="134.62" rot="R270" />
            <instance part="SUP95" gate="G$1" x="172.72" y="127" />
            <instance part="R15" gate="G$1" x="264.16" y="165.1" />
            <instance part="C38" gate="G$1" x="200.66" y="134.62" rot="R270" />
            <instance part="SUP96" gate="G$1" x="200.66" y="142.24" />
            <instance part="SUP97" gate="G$1" x="200.66" y="127" />
            <instance part="C28" gate="G$1" x="218.44" y="134.62" rot="R270" />
            <instance part="SUP98" gate="G$1" x="218.44" y="142.24" />
            <instance part="SUP99" gate="G$1" x="218.44" y="127" />
            <instance part="D1" gate="G$1" x="292.1" y="134.62" />
            <instance part="SUP100" gate="G$1" x="264.16" y="137.16" rot="R90" />
            <instance part="SUP101" gate="G$1" x="320.04" y="134.62" rot="R90" />
            <instance part="C29" gate="G$1" x="279.4" y="119.38" rot="R270" />
            <instance part="SUP102" gate="G$1" x="279.4" y="127" />
            <instance part="SUP103" gate="G$1" x="279.4" y="111.76" />
            <instance part="D2" gate="G$1" x="368.3" y="134.62" />
            <instance part="SUP104" gate="G$1" x="340.36" y="137.16" rot="R90" />
            <instance part="SUP105" gate="G$1" x="396.24" y="134.62" rot="R90" />
            <instance part="C30" gate="G$1" x="355.6" y="119.38" rot="R270" />
            <instance part="SUP106" gate="G$1" x="355.6" y="127" />
            <instance part="SUP107" gate="G$1" x="355.6" y="111.76" />
            <instance part="D3" gate="G$1" x="200.66" y="99.06" />
            <instance part="SUP108" gate="G$1" x="172.72" y="101.6" rot="R90" />
            <instance part="SUP109" gate="G$1" x="228.6" y="99.06" rot="R90" />
            <instance part="C31" gate="G$1" x="187.96" y="83.82" rot="R270" />
            <instance part="SUP110" gate="G$1" x="187.96" y="91.44" />
            <instance part="SUP111" gate="G$1" x="187.96" y="76.2" />
            <instance part="D4" gate="G$1" x="292.1" y="99.06" />
            <instance part="SUP112" gate="G$1" x="264.16" y="101.6" rot="R90" />
            <instance part="SUP113" gate="G$1" x="320.04" y="99.06" rot="R90" />
            <instance part="C32" gate="G$1" x="279.4" y="83.82" rot="R270" />
            <instance part="SUP114" gate="G$1" x="279.4" y="91.44" />
            <instance part="SUP115" gate="G$1" x="279.4" y="76.2" />
            <instance part="D5" gate="G$1" x="368.3" y="99.06" />
            <instance part="SUP116" gate="G$1" x="340.36" y="101.6" rot="R90" />
            <instance part="SUP117" gate="G$1" x="396.24" y="99.06" rot="R90" />
            <instance part="C33" gate="G$1" x="355.6" y="83.82" rot="R270" />
            <instance part="SUP118" gate="G$1" x="355.6" y="91.44" />
            <instance part="SUP119" gate="G$1" x="355.6" y="76.2" />
            <instance part="D6" gate="G$1" x="200.66" y="58.42" />
            <instance part="SUP120" gate="G$1" x="172.72" y="60.96" rot="R90" />
            <instance part="SUP121" gate="G$1" x="228.6" y="58.42" rot="R90" />
            <instance part="C34" gate="G$1" x="187.96" y="43.18" rot="R270" />
            <instance part="SUP122" gate="G$1" x="187.96" y="50.8" />
            <instance part="SUP123" gate="G$1" x="187.96" y="35.56" />
            <instance part="D7" gate="G$1" x="292.1" y="58.42" />
            <instance part="SUP124" gate="G$1" x="264.16" y="60.96" rot="R90" />
            <instance part="SUP125" gate="G$1" x="320.04" y="58.42" rot="R90" />
            <instance part="C35" gate="G$1" x="279.4" y="43.18" rot="R270" />
            <instance part="SUP126" gate="G$1" x="279.4" y="50.8" />
            <instance part="SUP127" gate="G$1" x="279.4" y="35.56" />
            <instance part="TP1" gate="G$1" x="27.94" y="78.74" />
            <instance part="SUP128" gate="G$1" x="20.32" y="78.74" rot="R270" />
            <instance part="TP2" gate="G$1" x="27.94" y="68.58" />
            <instance part="TP3" gate="G$1" x="27.94" y="58.42" />
            <instance part="TP4" gate="G$1" x="27.94" y="48.26" />
            <instance part="TP5" gate="G$1" x="27.94" y="38.1" />
            <instance part="H1" gate="G$1" x="91.44" y="73.66" />
            <instance part="H2" gate="G$1" x="104.14" y="73.66" />
            <instance part="H3" gate="G$1" x="116.84" y="73.66" />
            <instance part="H4" gate="G$1" x="129.54" y="73.66" />
            <instance part="FID1" gate="G$1" x="91.44" y="48.26" />
            <instance part="FID2" gate="G$1" x="101.6" y="48.26" />
            <instance part="FID3" gate="G$1" x="111.76" y="48.26" />
            <instance part="FID4" gate="G$1" x="121.92" y="48.26" />
            <instance part="FID5" gate="G$1" x="132.08" y="48.26" />
          </instances>
          <busses />
          <nets>
            <net name="SYSTEM_3V3" class="1">
              <segment>
                <pinref part="U1" gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P1" />
                <pinref part="U1" gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P10" />
                <pinref part="U1" gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P22" />
                <pinref part="U1" gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P33" />
                <pinref part="U1" gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P42" />
                <pinref part="U1" gate="G$1" pin="IO_SUPPLY_3V3_IOVDD_P49" />
                <pinref part="U1" gate="G$1" pin="ADC_ANALOG_SUPPLY_3V3_AVDD" />
                <pinref part="U1" gate="G$1" pin="USB_PHY_SUPPLY_3V3_USB_VDD" />
                <pinref part="U1" gate="G$1" pin="INTERNAL_LDO_INPUT_VREG_VIN" />
                <pinref part="SUP48" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="45.72" y1="226.06" x2="45.72" y2="246.38" width="0.1524" layer="91" />
                <wire x1="50.8" y1="246.38" x2="45.72" y2="246.38" width="0.1524" layer="91" />
                <wire x1="50.8" y1="243.84" x2="45.72" y2="243.84" width="0.1524" layer="91" />
                <wire x1="50.8" y1="241.3" x2="45.72" y2="241.3" width="0.1524" layer="91" />
                <wire x1="50.8" y1="238.76" x2="45.72" y2="238.76" width="0.1524" layer="91" />
                <wire x1="50.8" y1="236.22" x2="45.72" y2="236.22" width="0.1524" layer="91" />
                <wire x1="50.8" y1="233.68" x2="45.72" y2="233.68" width="0.1524" layer="91" />
                <wire x1="50.8" y1="231.14" x2="45.72" y2="231.14" width="0.1524" layer="91" />
                <wire x1="50.8" y1="228.6" x2="45.72" y2="228.6" width="0.1524" layer="91" />
                <wire x1="50.8" y1="226.06" x2="45.72" y2="226.06" width="0.1524" layer="91" />
                <wire x1="45.72" y1="246.38" x2="43.18" y2="246.38" width="0.1524" layer="91" />
                <junction x="45.72" y="246.38" />
                <junction x="45.72" y="243.84" />
                <junction x="45.72" y="241.3" />
                <junction x="45.72" y="238.76" />
                <junction x="45.72" y="236.22" />
                <junction x="45.72" y="233.68" />
                <junction x="45.72" y="231.14" />
                <junction x="45.72" y="228.6" />
              </segment>
              <segment>
                <pinref part="C26" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP51" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="17.78" y1="149.86" x2="17.78" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C21" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP53" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="30.48" y1="149.86" x2="30.48" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C12" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP55" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="43.18" y1="149.86" x2="43.18" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C13" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP57" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="55.88" y1="149.86" x2="55.88" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C14" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP59" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="68.58" y1="149.86" x2="68.58" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C15" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP61" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="81.28" y1="149.86" x2="81.28" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C16" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP63" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="93.98" y1="149.86" x2="93.98" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C17" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP65" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="106.68" y1="149.86" x2="106.68" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C20" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP67" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="119.38" y1="149.86" x2="119.38" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C39" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP69" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="132.08" y1="149.86" x2="132.08" y2="152.4" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R12" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP77" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="119.38" y1="124.46" x2="119.38" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="POWER_SUPPLY_3V3_VCC" />
                <pinref part="SUP79" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="200.66" y1="261.62" x2="195.58" y2="261.62" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R10" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP81" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="175.26" y1="238.76" x2="175.26" y2="241.3" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C36" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP82" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="254" y1="238.76" x2="254" y2="241.3" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C27" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP84" gate="G$1" pin="SYSTEM_3V3" />
                <wire x1="271.78" y1="238.76" x2="271.78" y2="241.3" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="RP2040_CORE_1V1_DVDD" class="1">
              <segment>
                <pinref part="U1" gate="G$1" pin="INTERNAL_LDO_1V1_VREG_VOUT" />
                <pinref part="U1" gate="G$1" pin="DIGITAL_CORE_1V1_DVDD_P23" />
                <pinref part="U1" gate="G$1" pin="DIGITAL_CORE_1V1_DVDD_P50" />
                <pinref part="SUP49" gate="G$1" pin="RP2040_CORE_1V1_DVDD" />
                <wire x1="45.72" y1="218.44" x2="45.72" y2="223.52" width="0.1524" layer="91" />
                <wire x1="50.8" y1="223.52" x2="45.72" y2="223.52" width="0.1524" layer="91" />
                <wire x1="50.8" y1="220.98" x2="45.72" y2="220.98" width="0.1524" layer="91" />
                <wire x1="50.8" y1="218.44" x2="45.72" y2="218.44" width="0.1524" layer="91" />
                <wire x1="45.72" y1="223.52" x2="43.18" y2="223.52" width="0.1524" layer="91" />
                <junction x="45.72" y="223.52" />
                <junction x="45.72" y="220.98" />
              </segment>
              <segment>
                <pinref part="C22" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP71" gate="G$1" pin="RP2040_CORE_1V1_DVDD" />
                <wire x1="17.78" y1="124.46" x2="17.78" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C18" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP73" gate="G$1" pin="RP2040_CORE_1V1_DVDD" />
                <wire x1="33.02" y1="124.46" x2="33.02" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C19" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP75" gate="G$1" pin="RP2040_CORE_1V1_DVDD" />
                <wire x1="48.26" y1="124.46" x2="48.26" y2="127" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="GND" class="1">
              <segment>
                <pinref part="U1" gate="G$1" pin="GROUND_EXPOSED_THERMAL_PAD" />
                <pinref part="U1" gate="G$1" pin="FACTORY_TEST_TIE_TO_GROUND" />
                <pinref part="SUP50" gate="G$1" pin="GND" />
                <wire x1="45.72" y1="205.74" x2="45.72" y2="215.9" width="0.1524" layer="91" />
                <wire x1="50.8" y1="215.9" x2="45.72" y2="215.9" width="0.1524" layer="91" />
                <wire x1="50.8" y1="205.74" x2="45.72" y2="205.74" width="0.1524" layer="91" />
                <wire x1="45.72" y1="205.74" x2="43.18" y2="205.74" width="0.1524" layer="91" />
                <junction x="45.72" y="205.74" />
              </segment>
              <segment>
                <pinref part="C26" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP52" gate="G$1" pin="GND" />
                <wire x1="17.78" y1="139.7" x2="17.78" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C21" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP54" gate="G$1" pin="GND" />
                <wire x1="30.48" y1="139.7" x2="30.48" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C12" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP56" gate="G$1" pin="GND" />
                <wire x1="43.18" y1="139.7" x2="43.18" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C13" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP58" gate="G$1" pin="GND" />
                <wire x1="55.88" y1="139.7" x2="55.88" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C14" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP60" gate="G$1" pin="GND" />
                <wire x1="68.58" y1="139.7" x2="68.58" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C15" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP62" gate="G$1" pin="GND" />
                <wire x1="81.28" y1="139.7" x2="81.28" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C16" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP64" gate="G$1" pin="GND" />
                <wire x1="93.98" y1="139.7" x2="93.98" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C17" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP66" gate="G$1" pin="GND" />
                <wire x1="106.68" y1="139.7" x2="106.68" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C20" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP68" gate="G$1" pin="GND" />
                <wire x1="119.38" y1="139.7" x2="119.38" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C39" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP70" gate="G$1" pin="GND" />
                <wire x1="132.08" y1="139.7" x2="132.08" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C22" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP72" gate="G$1" pin="GND" />
                <wire x1="17.78" y1="114.3" x2="17.78" y2="111.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C18" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP74" gate="G$1" pin="GND" />
                <wire x1="33.02" y1="114.3" x2="33.02" y2="111.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C19" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP76" gate="G$1" pin="GND" />
                <wire x1="48.26" y1="114.3" x2="48.26" y2="111.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C25" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP78" gate="G$1" pin="GND" />
                <wire x1="137.16" y1="114.3" x2="137.16" y2="111.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="GROUND" />
                <pinref part="SUP80" gate="G$1" pin="GND" />
                <wire x1="200.66" y1="259.08" x2="195.58" y2="259.08" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C36" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP83" gate="G$1" pin="GND" />
                <wire x1="254" y1="228.6" x2="254" y2="226.06" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C27" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP85" gate="G$1" pin="GND" />
                <wire x1="271.78" y1="228.6" x2="271.78" y2="226.06" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="Y1" gate="G$1" pin="CASE_SHIELD_GROUND_PIN2" />
                <pinref part="SUP86" gate="G$1" pin="GND" />
                <wire x1="203.2" y1="210.82" x2="198.12" y2="210.82" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="Y1" gate="G$1" pin="CASE_SHIELD_GROUND_PIN4" />
                <pinref part="SUP87" gate="G$1" pin="GND" />
                <wire x1="248.92" y1="210.82" x2="254" y2="210.82" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C23" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP88" gate="G$1" pin="GND" />
                <wire x1="175.26" y1="205.74" x2="175.26" y2="203.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C24" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP89" gate="G$1" pin="GND" />
                <wire x1="276.86" y1="205.74" x2="276.86" y2="203.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="SW1" gate="G$1" pin="SWITCH_CONTACT_GROUND_PIN2" />
                <pinref part="SUP90" gate="G$1" pin="GND" />
                <wire x1="375.92" y1="266.7" x2="381" y2="266.7" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="SW2" gate="G$1" pin="SWITCH_CONTACT_GROUND_PIN2" />
                <pinref part="SUP91" gate="G$1" pin="GND" />
                <wire x1="375.92" y1="241.3" x2="381" y2="241.3" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="SW3" gate="G$1" pin="SWITCH_CONTACT_GROUND_PIN2" />
                <pinref part="SUP92" gate="G$1" pin="GND" />
                <wire x1="375.92" y1="215.9" x2="381" y2="215.9" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="U8" gate="G$1" pin="GROUND" />
                <pinref part="SUP93" gate="G$1" pin="GND" />
                <wire x1="175.26" y1="162.56" x2="170.18" y2="162.56" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="R14" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP95" gate="G$1" pin="GND" />
                <wire x1="172.72" y1="129.54" x2="172.72" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C38" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP97" gate="G$1" pin="GND" />
                <wire x1="200.66" y1="129.54" x2="200.66" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C28" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP99" gate="G$1" pin="GND" />
                <wire x1="218.44" y1="129.54" x2="218.44" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D1" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP101" gate="G$1" pin="GND" />
                <wire x1="314.96" y1="134.62" x2="320.04" y2="134.62" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C29" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP103" gate="G$1" pin="GND" />
                <wire x1="279.4" y1="114.3" x2="279.4" y2="111.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D2" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP105" gate="G$1" pin="GND" />
                <wire x1="391.16" y1="134.62" x2="396.24" y2="134.62" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C30" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP107" gate="G$1" pin="GND" />
                <wire x1="355.6" y1="114.3" x2="355.6" y2="111.76" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D3" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP109" gate="G$1" pin="GND" />
                <wire x1="223.52" y1="99.06" x2="228.6" y2="99.06" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C31" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP111" gate="G$1" pin="GND" />
                <wire x1="187.96" y1="78.74" x2="187.96" y2="76.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D4" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP113" gate="G$1" pin="GND" />
                <wire x1="314.96" y1="99.06" x2="320.04" y2="99.06" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C32" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP115" gate="G$1" pin="GND" />
                <wire x1="279.4" y1="78.74" x2="279.4" y2="76.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D5" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP117" gate="G$1" pin="GND" />
                <wire x1="391.16" y1="99.06" x2="396.24" y2="99.06" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C33" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP119" gate="G$1" pin="GND" />
                <wire x1="355.6" y1="78.74" x2="355.6" y2="76.2" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D6" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP121" gate="G$1" pin="GND" />
                <wire x1="223.52" y1="58.42" x2="228.6" y2="58.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C34" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP123" gate="G$1" pin="GND" />
                <wire x1="187.96" y1="38.1" x2="187.96" y2="35.56" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D7" gate="G$1" pin="GROUND_CHAMFER_PIN3" />
                <pinref part="SUP125" gate="G$1" pin="GND" />
                <wire x1="314.96" y1="58.42" x2="320.04" y2="58.42" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C35" gate="G$1" pin="TERMINAL_2" />
                <pinref part="SUP127" gate="G$1" pin="GND" />
                <wire x1="279.4" y1="38.1" x2="279.4" y2="35.56" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="TP1" gate="G$1" pin="TEST_POINT" />
                <pinref part="SUP128" gate="G$1" pin="GND" />
                <wire x1="22.86" y1="78.74" x2="20.32" y2="78.74" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="CRYSTAL_12MHZ_INPUT_XIN" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="CRYSTAL_12MHZ_INPUT_XIN" />
                <wire x1="50.8" y1="213.36" x2="43.18" y2="213.36" width="0.1524" layer="91" />
                <label x="44.45" y="213.995" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="Y1" gate="G$1" pin="CRYSTAL_TERMINAL_1_XTAL1" />
                <wire x1="203.2" y1="213.36" x2="195.58" y2="213.36" width="0.1524" layer="91" />
                <label x="196.85" y="213.995" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C23" gate="G$1" pin="TERMINAL_1" />
                <wire x1="175.26" y1="215.9" x2="175.26" y2="220.98" width="0.1524" layer="91" />
                <label x="175.895" y="217.17" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="CRYSTAL_12MHZ_OUTPUT_MCU" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="CRYSTAL_12MHZ_OUTPUT_XOUT" />
                <wire x1="50.8" y1="210.82" x2="43.18" y2="210.82" width="0.1524" layer="91" />
                <label x="44.45" y="211.455" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R9" gate="G$1" pin="TERMINAL_1" />
                <wire x1="238.76" y1="233.68" x2="233.68" y2="233.68" width="0.1524" layer="91" />
                <label x="234.95" y="234.315" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="RP2040_RESET_ACTIVE_LOW_RUN" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GLOBAL_RESET_ACTIVE_LOW_RUN" />
                <wire x1="50.8" y1="208.28" x2="43.18" y2="208.28" width="0.1524" layer="91" />
                <label x="44.45" y="208.915" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R12" gate="G$1" pin="TERMINAL_2" />
                <wire x1="119.38" y1="114.3" x2="119.38" y2="109.22" width="0.1524" layer="91" />
                <label x="120.015" y="110.49" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C25" gate="G$1" pin="TERMINAL_1" />
                <wire x1="137.16" y1="124.46" x2="137.16" y2="129.54" width="0.1524" layer="91" />
                <label x="137.795" y="125.73" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="TP3" gate="G$1" pin="TEST_POINT" />
                <wire x1="22.86" y1="58.42" x2="17.78" y2="58.42" width="0.1524" layer="91" />
                <label x="19.05" y="59.055" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="RP2040_SWD_DEBUG_CLOCK" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="SWD_DEBUG_CLOCK_SWCLK" />
                <wire x1="50.8" y1="203.2" x2="43.18" y2="203.2" width="0.1524" layer="91" />
                <label x="44.45" y="203.835" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="TP4" gate="G$1" pin="TEST_POINT" />
                <wire x1="22.86" y1="48.26" x2="17.78" y2="48.26" width="0.1524" layer="91" />
                <label x="19.05" y="48.895" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="RP2040_SWD_DEBUG_DATA" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="SWD_DEBUG_DATA_SWDIO" />
                <wire x1="50.8" y1="200.66" x2="43.18" y2="200.66" width="0.1524" layer="91" />
                <label x="44.45" y="201.295" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="TP5" gate="G$1" pin="TEST_POINT" />
                <wire x1="22.86" y1="38.1" x2="17.78" y2="38.1" width="0.1524" layer="91" />
                <label x="19.05" y="38.735" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="RP2040_USB_DATA_NEGATIVE" class="2">
              <segment>
                <pinref part="U1" gate="G$1" pin="USB_FULL_SPEED_D_NEGATIVE" />
                <wire x1="50.8" y1="198.12" x2="43.18" y2="198.12" width="0.1524" layer="91" />
                <label x="44.45" y="198.755" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R8" gate="G$1" pin="TERMINAL_2" />
                <wire x1="86.36" y1="114.3" x2="91.44" y2="114.3" width="0.1524" layer="91" />
                <label x="87.63" y="114.935" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="RP2040_USB_DATA_POSITIVE" class="2">
              <segment>
                <pinref part="U1" gate="G$1" pin="USB_FULL_SPEED_D_POSITIVE" />
                <wire x1="50.8" y1="195.58" x2="43.18" y2="195.58" width="0.1524" layer="91" />
                <label x="44.45" y="196.215" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R7" gate="G$1" pin="TERMINAL_2" />
                <wire x1="86.36" y1="127" x2="91.44" y2="127" width="0.1524" layer="91" />
                <label x="87.63" y="127.635" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="FLASH_QSPI_CHIP_SELECT_N" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="QSPI_FLASH_CHIP_SELECT_SS_N" />
                <wire x1="50.8" y1="193.04" x2="43.18" y2="193.04" width="0.1524" layer="91" />
                <label x="44.45" y="193.675" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="CHIP_SELECT_ACTIVE_LOW_CS_N" />
                <wire x1="200.66" y1="266.7" x2="193.04" y2="266.7" width="0.1524" layer="91" />
                <label x="194.31" y="267.335" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R10" gate="G$1" pin="TERMINAL_2" />
                <wire x1="175.26" y1="228.6" x2="175.26" y2="223.52" width="0.1524" layer="91" />
                <label x="175.895" y="224.79" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R11" gate="G$1" pin="TERMINAL_1" />
                <wire x1="200.66" y1="233.68" x2="195.58" y2="233.68" width="0.1524" layer="91" />
                <label x="196.85" y="234.315" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="FLASH_QSPI_CLOCK" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="QSPI_FLASH_CLOCK_SCLK" />
                <wire x1="50.8" y1="190.5" x2="43.18" y2="190.5" width="0.1524" layer="91" />
                <label x="44.45" y="191.135" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="SERIAL_CLOCK_SCLK" />
                <wire x1="200.66" y1="264.16" x2="193.04" y2="264.16" width="0.1524" layer="91" />
                <label x="194.31" y="264.795" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="FLASH_QSPI_DATA0" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="QSPI_FLASH_DATA0_SD0" />
                <wire x1="50.8" y1="187.96" x2="43.18" y2="187.96" width="0.1524" layer="91" />
                <label x="44.45" y="188.595" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="DATA_IO0_SI" />
                <wire x1="251.46" y1="266.7" x2="259.08" y2="266.7" width="0.1524" layer="91" />
                <label x="252.73" y="267.335" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="FLASH_QSPI_DATA1" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="QSPI_FLASH_DATA1_SD1" />
                <wire x1="50.8" y1="185.42" x2="43.18" y2="185.42" width="0.1524" layer="91" />
                <label x="44.45" y="186.055" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="DATA_IO1_SO" />
                <wire x1="251.46" y1="264.16" x2="259.08" y2="264.16" width="0.1524" layer="91" />
                <label x="252.73" y="264.795" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="FLASH_QSPI_DATA2" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="QSPI_FLASH_DATA2_SD2" />
                <wire x1="50.8" y1="182.88" x2="43.18" y2="182.88" width="0.1524" layer="91" />
                <label x="44.45" y="183.515" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="DATA_IO2_WRITE_PROTECT_N" />
                <wire x1="251.46" y1="261.62" x2="259.08" y2="261.62" width="0.1524" layer="91" />
                <label x="252.73" y="262.255" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="FLASH_QSPI_DATA3" class="3">
              <segment>
                <pinref part="U1" gate="G$1" pin="QSPI_FLASH_DATA3_SD3" />
                <wire x1="50.8" y1="180.34" x2="43.18" y2="180.34" width="0.1524" layer="91" />
                <label x="44.45" y="180.975" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U2" gate="G$1" pin="DATA_IO3_HOLD_RESET_N" />
                <wire x1="251.46" y1="259.08" x2="259.08" y2="259.08" width="0.1524" layer="91" />
                <label x="252.73" y="259.715" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="KEY_SWITCH_LEFT_GPIO2" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO2_KEY1_LEFT" />
                <wire x1="106.68" y1="241.3" x2="114.3" y2="241.3" width="0.1524" layer="91" />
                <label x="107.95" y="241.935" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="SW1" gate="G$1" pin="SWITCH_CONTACT_GPIO_PIN1" />
                <wire x1="330.2" y1="266.7" x2="322.58" y2="266.7" width="0.1524" layer="91" />
                <label x="323.85" y="267.335" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="KEY_SWITCH_MIDDLE_GPIO3" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO3_KEY2_MIDDLE" />
                <wire x1="106.68" y1="238.76" x2="114.3" y2="238.76" width="0.1524" layer="91" />
                <label x="107.95" y="239.395" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="SW2" gate="G$1" pin="SWITCH_CONTACT_GPIO_PIN1" />
                <wire x1="330.2" y1="241.3" x2="322.58" y2="241.3" width="0.1524" layer="91" />
                <label x="323.85" y="241.935" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="KEY_SWITCH_RIGHT_GPIO4" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO4_KEY3_RIGHT" />
                <wire x1="106.68" y1="236.22" x2="114.3" y2="236.22" width="0.1524" layer="91" />
                <label x="107.95" y="236.855" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="SW3" gate="G$1" pin="SWITCH_CONTACT_GPIO_PIN1" />
                <wire x1="330.2" y1="215.9" x2="322.58" y2="215.9" width="0.1524" layer="91" />
                <label x="323.85" y="216.535" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_DATA_3V3" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO16_AMBIENT_RGB_DATA" />
                <wire x1="106.68" y1="205.74" x2="114.3" y2="205.74" width="0.1524" layer="91" />
                <label x="107.95" y="206.375" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="U8" gate="G$1" pin="LOGIC_INPUT_3V3_A" />
                <wire x1="175.26" y1="167.64" x2="167.64" y2="167.64" width="0.1524" layer="91" />
                <label x="168.91" y="168.275" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R14" gate="G$1" pin="TERMINAL_1" />
                <wire x1="172.72" y1="139.7" x2="172.72" y2="144.78" width="0.1524" layer="91" />
                <label x="173.355" y="140.97" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="USB_SOURCE_DETECT_MCU_GPIO29" class="0">
              <segment>
                <pinref part="U1" gate="G$1" pin="GPIO29_ADC3_USB_SOURCE_DETECT" />
                <wire x1="106.68" y1="172.72" x2="114.3" y2="172.72" width="0.1524" layer="91" />
                <label x="107.95" y="173.355" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_MUX_COMMON_DATA_POSITIVE" class="2">
              <segment>
                <pinref part="R7" gate="G$1" pin="TERMINAL_1" />
                <wire x1="76.2" y1="127" x2="71.12" y2="127" width="0.1524" layer="91" />
                <label x="72.39" y="127.635" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="USB_MUX_COMMON_DATA_NEGATIVE" class="2">
              <segment>
                <pinref part="R8" gate="G$1" pin="TERMINAL_1" />
                <wire x1="76.2" y1="114.3" x2="71.12" y2="114.3" width="0.1524" layer="91" />
                <label x="72.39" y="114.935" size="1.27" layer="95" xref="yes" />
              </segment>
            </net>
            <net name="RP2040_BOOTSEL_TAP" class="0">
              <segment>
                <pinref part="R11" gate="G$1" pin="TERMINAL_2" />
                <wire x1="210.82" y1="233.68" x2="215.9" y2="233.68" width="0.1524" layer="91" />
                <label x="212.09" y="234.315" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="TP2" gate="G$1" pin="TEST_POINT" />
                <wire x1="22.86" y1="68.58" x2="17.78" y2="68.58" width="0.1524" layer="91" />
                <label x="19.05" y="69.215" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="CRYSTAL_12MHZ_OUTPUT_XTAL" class="0">
              <segment>
                <pinref part="Y1" gate="G$1" pin="CRYSTAL_TERMINAL_2_XTAL2" />
                <wire x1="248.92" y1="213.36" x2="256.54" y2="213.36" width="0.1524" layer="91" />
                <label x="250.19" y="213.995" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="C24" gate="G$1" pin="TERMINAL_1" />
                <wire x1="276.86" y1="215.9" x2="276.86" y2="220.98" width="0.1524" layer="91" />
                <label x="277.495" y="217.17" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R9" gate="G$1" pin="TERMINAL_2" />
                <wire x1="248.92" y1="233.68" x2="254" y2="233.68" width="0.1524" layer="91" />
                <label x="250.19" y="234.315" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="SYSTEM_5V" class="1">
              <segment>
                <pinref part="U8" gate="G$1" pin="SUPPLY_VOLTAGE_5V_VCC" />
                <pinref part="SUP94" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="226.06" y1="167.64" x2="231.14" y2="167.64" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C38" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP96" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="200.66" y1="139.7" x2="200.66" y2="142.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C28" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP98" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="218.44" y1="139.7" x2="218.44" y2="142.24" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D1" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP100" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="269.24" y1="137.16" x2="264.16" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C29" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP102" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="279.4" y1="124.46" x2="279.4" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D2" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP104" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="345.44" y1="137.16" x2="340.36" y2="137.16" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C30" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP106" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="355.6" y1="124.46" x2="355.6" y2="127" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D3" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP108" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="177.8" y1="101.6" x2="172.72" y2="101.6" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C31" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP110" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="187.96" y1="88.9" x2="187.96" y2="91.44" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D4" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP112" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="269.24" y1="101.6" x2="264.16" y2="101.6" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C32" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP114" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="279.4" y1="88.9" x2="279.4" y2="91.44" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D5" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP116" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="345.44" y1="101.6" x2="340.36" y2="101.6" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C33" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP118" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="355.6" y1="88.9" x2="355.6" y2="91.44" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D6" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP120" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="177.8" y1="60.96" x2="172.72" y2="60.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C34" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP122" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="187.96" y1="48.26" x2="187.96" y2="50.8" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="D7" gate="G$1" pin="POWER_5V_VDD" />
                <pinref part="SUP124" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="269.24" y1="60.96" x2="264.16" y2="60.96" width="0.1524" layer="91" />
              </segment>
              <segment>
                <pinref part="C35" gate="G$1" pin="TERMINAL_1" />
                <pinref part="SUP126" gate="G$1" pin="SYSTEM_5V" />
                <wire x1="279.4" y1="48.26" x2="279.4" y2="50.8" width="0.1524" layer="91" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_SHIFTER_OUTPUT_5V" class="0">
              <segment>
                <pinref part="U8" gate="G$1" pin="LEVEL_SHIFTED_OUTPUT_5V_Y" />
                <wire x1="226.06" y1="165.1" x2="233.68" y2="165.1" width="0.1524" layer="91" />
                <label x="227.33" y="165.735" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="R15" gate="G$1" pin="TERMINAL_1" />
                <wire x1="259.08" y1="165.1" x2="254" y2="165.1" width="0.1524" layer="91" />
                <label x="255.27" y="165.735" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_DATA_5V" class="0">
              <segment>
                <pinref part="R15" gate="G$1" pin="TERMINAL_2" />
                <wire x1="269.24" y1="165.1" x2="274.32" y2="165.1" width="0.1524" layer="91" />
                <label x="270.51" y="165.735" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D1" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="269.24" y1="134.62" x2="261.62" y2="134.62" width="0.1524" layer="91" />
                <label x="262.89" y="135.255" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_D1_TO_D2" class="0">
              <segment>
                <pinref part="D1" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="314.96" y1="137.16" x2="322.58" y2="137.16" width="0.1524" layer="91" />
                <label x="316.23" y="137.795" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D2" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="345.44" y1="134.62" x2="337.82" y2="134.62" width="0.1524" layer="91" />
                <label x="339.09" y="135.255" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_D2_TO_D3" class="0">
              <segment>
                <pinref part="D2" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="391.16" y1="137.16" x2="398.78" y2="137.16" width="0.1524" layer="91" />
                <label x="392.43" y="137.795" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D3" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="177.8" y1="99.06" x2="170.18" y2="99.06" width="0.1524" layer="91" />
                <label x="171.45" y="99.695" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_D3_TO_D4" class="0">
              <segment>
                <pinref part="D3" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="223.52" y1="101.6" x2="231.14" y2="101.6" width="0.1524" layer="91" />
                <label x="224.79" y="102.235" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D4" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="269.24" y1="99.06" x2="261.62" y2="99.06" width="0.1524" layer="91" />
                <label x="262.89" y="99.695" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_D4_TO_D5" class="0">
              <segment>
                <pinref part="D4" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="314.96" y1="101.6" x2="322.58" y2="101.6" width="0.1524" layer="91" />
                <label x="316.23" y="102.235" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D5" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="345.44" y1="99.06" x2="337.82" y2="99.06" width="0.1524" layer="91" />
                <label x="339.09" y="99.695" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_D5_TO_D6" class="0">
              <segment>
                <pinref part="D5" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="391.16" y1="101.6" x2="398.78" y2="101.6" width="0.1524" layer="91" />
                <label x="392.43" y="102.235" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D6" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="177.8" y1="58.42" x2="170.18" y2="58.42" width="0.1524" layer="91" />
                <label x="171.45" y="59.055" size="1.27" layer="95" />
              </segment>
            </net>
            <net name="AMBIENT_RGB_CHAIN_D6_TO_D7" class="0">
              <segment>
                <pinref part="D6" gate="G$1" pin="DATA_OUTPUT_DOUT" />
                <wire x1="223.52" y1="60.96" x2="231.14" y2="60.96" width="0.1524" layer="91" />
                <label x="224.79" y="61.595" size="1.27" layer="95" />
              </segment>
              <segment>
                <pinref part="D7" gate="G$1" pin="DATA_INPUT_DIN" />
                <wire x1="269.24" y1="58.42" x2="261.62" y2="58.42" width="0.1524" layer="91" />
                <label x="262.89" y="59.055" size="1.27" layer="95" />
              </segment>
            </net>
          </nets>
        </sheet>
      </sheets>
    </schematic>
  </drawing>
</eagle>
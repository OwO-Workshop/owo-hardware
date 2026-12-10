import * as THREE from "three";
import { describe, expect, it } from "vitest";
import {
  createPadUpperShellGeometry,
  createTerminalUpperShellGeometry,
} from "../src/digital-twin.js";
import { PAD_DIMENSIONS_MM, TERMINAL_DIMENSIONS_MM } from "../src/twin-state.js";

const MM_TO_UNITS = 0.1;
const TOLERANCE_UNITS = 0.001;

function boundingBoxOf(geometry: THREE.BufferGeometry): THREE.Box3 {
  geometry.computeBoundingBox();
  if (!geometry.boundingBox) {
    throw new Error("Expected BufferGeometry.computeBoundingBox() to populate boundingBox");
  }
  return geometry.boundingBox.clone();
}

describe("OwO Digital Twin coplanar light-bar shell envelope (#285)", () => {
  it("insets beveled Terminal upper shell to exact ADR-0011 outer bounds and matches Pad shell coplanar datum at Z=6.70mm", () => {
    const terminalGeo = createTerminalUpperShellGeometry();
    const padGeo = createPadUpperShellGeometry();

    try {
      const terminalBox = boundingBoxOf(terminalGeo);
      const padBox = boundingBoxOf(padGeo);

      const expectedBottomY = TERMINAL_DIMENSIONS_MM.diffuserTopZ * MM_TO_UNITS; // 0.67 (6.70 mm)
      const expectedTopY = TERMINAL_DIMENSIONS_MM.height * MM_TO_UNITS; // 5.00 (50.00 mm)
      const expectedHalfWidthX = (TERMINAL_DIMENSIONS_MM.width / 2) * MM_TO_UNITS; // 3.90 (39.00 mm)
      const expectedWidthX = TERMINAL_DIMENSIONS_MM.width * MM_TO_UNITS; // 7.80 (78.00 mm)
      const expectedDepthZ = TERMINAL_DIMENSIONS_MM.depth * MM_TO_UNITS; // 6.70 (67.00 mm)

      // Terminal beveled aluminum shell outer envelope
      expect(Math.abs(terminalBox.min.y - expectedBottomY)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(terminalBox.max.y - expectedTopY)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(terminalBox.min.x - -expectedHalfWidthX)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(terminalBox.max.x - expectedHalfWidthX)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(terminalBox.min.z - -expectedDepthZ)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(terminalBox.max.z - 0)).toBeLessThanOrEqual(TOLERANCE_UNITS);

      // Pad aluminum shell outer envelope & coplanar Z=6.70 mm light-bar datum
      const padExpectedWidthX = PAD_DIMENSIONS_MM.width * MM_TO_UNITS;
      const terminalWidthX = terminalBox.max.x - terminalBox.min.x;
      const padWidthX = padBox.max.x - padBox.min.x;

      expect(Math.abs(padBox.min.y - expectedBottomY)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(terminalBox.min.y - padBox.min.y)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(terminalWidthX - expectedWidthX)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(padWidthX - padExpectedWidthX)).toBeLessThanOrEqual(TOLERANCE_UNITS);
      expect(Math.abs(terminalWidthX - padWidthX)).toBeLessThanOrEqual(TOLERANCE_UNITS);

      // Verify 35.0-deg front ramp bevel stays flush on the exact ADR-0011 slope plane (no outward bulge)
      const frontTopY = TERMINAL_DIMENSIONS_MM.frontDockHeight * MM_TO_UNITS;
      const rampRunZ = TERMINAL_DIMENSIONS_MM.displaySlopeRunY * MM_TO_UNITS;
      const rampDy = expectedTopY - frontTopY;
      const rampLen = Math.hypot(rampRunZ, rampDy);
      const normalY = rampRunZ / rampLen;
      const normalNegZ = -rampDy / rampLen;
      const planeOffset = normalY * frontTopY;
      const positions = terminalGeo.getAttribute("position");
      let maxSignedDist = -Infinity;
      for (let i = 0; i < positions.count; i += 1) {
        const py = positions.getY(i);
        const pNegZ = -positions.getZ(i);
        const signedDist = normalY * py + normalNegZ * pNegZ - planeOffset;
        if (signedDist > maxSignedDist) {
          maxSignedDist = signedDist;
        }
      }
      expect(Math.abs(maxSignedDist)).toBeLessThanOrEqual(TOLERANCE_UNITS);
    } finally {
      terminalGeo.dispose();
      padGeo.dispose();
    }
  });
});

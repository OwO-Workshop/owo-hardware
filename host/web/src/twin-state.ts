/**
 * Exact ADR-0011 locked millimeter geometry & state-to-transform bindings
 * for the 60 FPS Real-Time 3D Digital Twin (OwO Terminal S1-Audio V3 + 2x1 OwO Pad).
 */

export const TERMINAL_DIMENSIONS_MM = {
  width: 78.0,
  depth: 67.0,
  height: 50.0,
  frontDockHeight: 20.0,
  displaySlopeDegrees: 35.0,
  displaySlopeRunY: 42.84,
  topCrownDepthY: 24.16,
  siliconeFootHeight: 1.0,
  brassSkirtBottomZ: 1.0,
  brassSkirtTopZ: 4.5,
  diffuserBottomZ: 4.5,
  diffuserTopZ: 6.7,
  diffuserInsetMm: 0.6,
  flankRibCount: 6,
  amoledActiveWidthMm: 49.0,
  amoledActiveHeightMm: 36.75,
  grilleWidthMm: 48.0,
  grilleHeightMm: 20.0,
  grilleBottomZ: 18.5,
  grilleTopZ: 38.5,
  rearUsbOffsetX: 14.0,
  rearUsbCenterZ: 10.5,
} as const;

export const PAD_DIMENSIONS_MM = {
  width: 78.0,
  depth: 40.0,
  height: 20.0,
  keycapTotalHeight: 28.8,
  siliconeFootHeight: 1.0,
  brassSkirtBottomZ: 1.0,
  brassSkirtTopZ: 4.5,
  diffuserBottomZ: 4.5,
  diffuserTopZ: 6.7,
  diffuserInsetMm: 0.6,
  keyWellWidthMm: 59.0,
  keyWellDepthMm: 19.6,
  keyPitchMm: 19.05,
  keyCenterFromDockMm: 22.5,
  keyTravelMm: 3.6,
  rearUsbOffsetX: -27.5,
  rearUsbCenterZ: 10.0,
} as const;

export const DETACHED_PAD_SEPARATION_MM = 24.0;
export const FOLEY_RIPPLE_DURATION_MS = 750;

export interface CameraPreset {
  readonly id: "hero" | "amoled" | "rear" | "top" | "plinth";
  readonly label: string;
  readonly position: readonly [number, number, number];
  readonly target: readonly [number, number, number];
}

/** Camera presets in Three.js Y-up units (1 unit = 10 mm; X = width, Y = vertical Z_cad, Z = front/back Y_cad). */
export const CAMERA_PRESETS: readonly CameraPreset[] = [
  {
    id: "hero",
    label: "Hero ¾",
    position: [11.5, 8.8, 13.5],
    target: [0, 2.3, 0.5],
  },
  {
    id: "amoled",
    label: "AMOLED",
    position: [0.0, 7.6, 10.5],
    target: [0, 3.2, -0.6],
  },
  {
    id: "rear",
    label: "Rear Grille",
    position: [-8.5, 6.2, -13.0],
    target: [0, 2.6, -2.5],
  },
  {
    id: "top",
    label: "Top Plan",
    position: [0.0, 17.5, 4.2],
    target: [0, 1.5, 0.6],
  },
  {
    id: "plinth",
    label: "Plinth",
    position: [14.5, 1.8, 2.8],
    target: [0, 0.8, 0.2],
  },
];

export interface DigitalTwinTransformInputs {
  readonly padDocked: boolean;
  readonly pressedKeys: readonly [boolean, boolean, boolean];
  readonly foleyPulseElapsedMs: number;
}

export interface DigitalTwinTransforms {
  readonly padSeparationMm: number;
  readonly keyDepressionsMm: readonly [number, number, number];
  readonly foleyRippleProgress: number;
}

/** Pure mapping from hardware state to exact millimeter scene transforms for the 3D Digital Twin. */
export function computeDigitalTwinTransforms(
  inputs: DigitalTwinTransformInputs,
): DigitalTwinTransforms {
  const padSeparationMm = inputs.padDocked ? 0 : DETACHED_PAD_SEPARATION_MM;
  const keyDepressionsMm: [number, number, number] = [
    inputs.pressedKeys[0] ? PAD_DIMENSIONS_MM.keyTravelMm : 0,
    inputs.pressedKeys[1] ? PAD_DIMENSIONS_MM.keyTravelMm : 0,
    inputs.pressedKeys[2] ? PAD_DIMENSIONS_MM.keyTravelMm : 0,
  ];
  const foleyRippleProgress =
    inputs.foleyPulseElapsedMs >= 0 && inputs.foleyPulseElapsedMs < FOLEY_RIPPLE_DURATION_MS
      ? inputs.foleyPulseElapsedMs / FOLEY_RIPPLE_DURATION_MS
      : 0;

  return {
    padSeparationMm,
    keyDepressionsMm,
    foleyRippleProgress,
  };
}

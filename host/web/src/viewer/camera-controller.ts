import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

export type Vec3 = readonly [number, number, number];

export type ManifestCameraPresetId =
  | "hero"
  | "front"
  | "rear"
  | "left"
  | "right"
  | "top"
  | "bottom"
  | "amoled"
  | "plinth"
  | "pogo_dock";

export type SchemaCameraPresetId =
  | "iso_front"
  | "iso_rear"
  | "front"
  | "rear"
  | "left"
  | "right"
  | "top"
  | "bottom"
  | "pcb_top"
  | "pcb_bottom"
  | "pogo_dock"
  | "display_ramp";

export type CameraPresetName = ManifestCameraPresetId | SchemaCameraPresetId;

export interface ManifestCameraPresetEntry {
  readonly label: string;
  readonly positionM: Vec3;
  readonly positionMm: Vec3;
  readonly targetM: Vec3;
  readonly targetMm: Vec3;
  readonly fovDeg: number;
  readonly projection: "perspective" | "orthographic";
}

export interface CameraPresetSpec {
  readonly preset: CameraPresetName;
}

export interface CameraExplicitSpec {
  readonly position: Vec3;
  readonly target: Vec3;
  readonly fov: number;
}

export interface CameraSphericalSpec {
  readonly azimuth_deg: number;
  readonly elevation_deg: number;
  readonly distance_mm: number;
  readonly target: Vec3;
}

export type ViewerCameraState = CameraPresetSpec | CameraExplicitSpec | CameraSphericalSpec;

export interface ResolvedCameraFraming {
  readonly positionMm: Vec3;
  readonly targetMm: Vec3;
  readonly positionM: Vec3;
  readonly targetM: Vec3;
  readonly fovDeg: number;
  readonly projection: "perspective" | "orthographic";
}

export const MANIFEST_CAMERA_PRESET_IDS: readonly ManifestCameraPresetId[] = [
  "hero",
  "front",
  "rear",
  "left",
  "right",
  "top",
  "bottom",
  "amoled",
  "plinth",
  "pogo_dock",
];

const SCHEMA_CAMERA_PRESET_SET: ReadonlySet<string> = new Set<SchemaCameraPresetId>([
  "iso_front",
  "iso_rear",
  "front",
  "rear",
  "left",
  "right",
  "top",
  "bottom",
  "pcb_top",
  "pcb_bottom",
  "pogo_dock",
  "display_ramp",
]);

const DEFAULT_SPHERICAL_FOV_DEG = 34.0;
const MIN_FOV_DEG = 10.0;
const MAX_FOV_DEG = 120.0;
const MAX_ELEVATION_DEG = 89.9;
const MIN_DISTANCE_MM = 10.0;
const MAX_DISTANCE_MM = 2000.0;
const DEG_TO_RAD = Math.PI / 180;
const RAD_TO_DEG = 180 / Math.PI;

/**
 * Default presets matching hardware/viewer-assets/models/models-manifest.json
 * (CAD Z-up mm and glTF Y-up m).
 */
export const DEFAULT_CAMERA_PRESETS: Readonly<
  Record<ManifestCameraPresetId, ManifestCameraPresetEntry>
> = {
  hero: {
    label: "Hero 3/4",
    positionMm: [-182.0, -196.0, 132.0],
    positionM: [-0.182, 0.132, 0.196],
    targetMm: [0.0, 12.0, 22.0],
    targetM: [0.0, 0.022, -0.012],
    fovDeg: 34.0,
    projection: "perspective",
  },
  front: {
    label: "Front",
    positionMm: [0.0, -240.0, 28.0],
    positionM: [0.0, 0.028, 0.24],
    targetMm: [0.0, 12.0, 24.0],
    targetM: [0.0, 0.024, -0.012],
    fovDeg: 34.0,
    projection: "perspective",
  },
  rear: {
    label: "Rear I/O & Grille",
    positionMm: [-176.0, 224.0, 114.0],
    positionM: [-0.176, 0.114, -0.224],
    targetMm: [0.0, 16.0, 22.0],
    targetM: [0.0, 0.022, -0.016],
    fovDeg: 34.0,
    projection: "perspective",
  },
  left: {
    label: "Left Profile",
    positionMm: [-260.0, 13.5, 24.0],
    positionM: [-0.26, 0.024, -0.0135],
    targetMm: [0.0, 13.5, 24.0],
    targetM: [0.0, 0.024, -0.0135],
    fovDeg: 30.0,
    projection: "orthographic",
  },
  right: {
    label: "Right Profile",
    positionMm: [260.0, 13.5, 24.0],
    positionM: [0.26, 0.024, -0.0135],
    targetMm: [0.0, 13.5, 24.0],
    targetM: [0.0, 0.024, -0.0135],
    fovDeg: 30.0,
    projection: "orthographic",
  },
  top: {
    label: "Top Plan",
    positionMm: [0.0, 13.0, 260.0],
    positionM: [0.0, 0.26, -0.013],
    targetMm: [0.0, 13.5, 20.0],
    targetM: [0.0, 0.02, -0.0135],
    fovDeg: 34.0,
    projection: "perspective",
  },
  bottom: {
    label: "Bottom Plinth",
    positionMm: [0.0, 13.0, -220.0],
    positionM: [0.0, -0.22, -0.013],
    targetMm: [0.0, 13.5, 6.0],
    targetM: [0.0, 0.006, -0.0135],
    fovDeg: 34.0,
    projection: "perspective",
  },
  amoled: {
    label: "AMOLED Ramp",
    positionMm: [0.0, -108.0, 118.0],
    positionM: [0.0, 0.118, 0.108],
    targetMm: [0.0, 21.4, 35.0],
    targetM: [0.0, 0.035, -0.0214],
    fovDeg: 32.0,
    projection: "perspective",
  },
  plinth: {
    label: "Coplanar Plinth",
    positionMm: [-155.0, -12.0, 10.0],
    positionM: [-0.155, 0.01, 0.012],
    targetMm: [0.0, 0.0, 5.6],
    targetM: [0.0, 0.0056, 0.0],
    fovDeg: 30.0,
    projection: "perspective",
  },
  pogo_dock: {
    label: "5-Pin Pogo Dock",
    positionMm: [-48.0, -52.0, 54.0],
    positionM: [-0.048, 0.054, 0.052],
    targetMm: [0.0, 1.0, 11.5],
    targetM: [0.0, 0.0115, -0.001],
    fovDeg: 32.0,
    projection: "perspective",
  },
};

const EXTRA_SCHEMA_PRESETS: Readonly<Record<"pcb_top" | "pcb_bottom", ManifestCameraPresetEntry>> =
  {
    pcb_top: {
      label: "PCB Top",
      positionMm: [0.0, 13.0, 170.0],
      positionM: [0.0, 0.17, -0.013],
      targetMm: [0.0, 13.5, 8.9],
      targetM: [0.0, 0.0089, -0.0135],
      fovDeg: 32.0,
      projection: "perspective",
    },
    pcb_bottom: {
      label: "PCB Bottom",
      positionMm: [0.0, 13.0, -160.0],
      positionM: [0.0, -0.16, -0.013],
      targetMm: [0.0, 13.5, 7.3],
      targetM: [0.0, 0.0073, -0.0135],
      fovDeg: 32.0,
      projection: "perspective",
    },
  };

function assertFiniteVec3(vec: Vec3, label: string): Vec3 {
  if (
    !Number.isFinite(vec[0]) ||
    !Number.isFinite(vec[1]) ||
    !Number.isFinite(vec[2])
  ) {
    throw new RangeError(`${label} must contain finite numbers`);
  }
  return vec;
}

function clamp(value: number, min: number, max: number): number {
  if (!Number.isFinite(value)) {
    throw new RangeError(`Expected finite number, got ${String(value)}`);
  }
  return Math.min(max, Math.max(min, value));
}

/** Converts CAD right-handed Z-up millimeters to glTF right-handed Y-up meters. */
export function cadMmToGltfM(mm: Vec3): [number, number, number] {
  assertFiniteVec3(mm, "CAD vector");
  return [mm[0] * 0.001, mm[2] * 0.001, -mm[1] * 0.001];
}

/** Converts glTF right-handed Y-up meters to CAD right-handed Z-up millimeters. */
export function gltfMToCadMm(m: Vec3): [number, number, number] {
  assertFiniteVec3(m, "glTF vector");
  return [m[0] * 1000, -m[2] * 1000, m[1] * 1000];
}

/**
 * Converts spherical orbit coordinates in CAD Z-up mm to Cartesian CAD mm.
 * Azimuth 0 deg looks from -Y (front), +90 deg from +X (right), 180 deg from +Y (rear).
 */
export function sphericalToCartesianMm(spec: CameraSphericalSpec): [number, number, number] {
  const target = assertFiniteVec3(spec.target, "camera target");
  const azimuthRad = clamp(spec.azimuth_deg, -360, 360) * DEG_TO_RAD;
  const elevationRad = clamp(spec.elevation_deg, -MAX_ELEVATION_DEG, MAX_ELEVATION_DEG) * DEG_TO_RAD;
  const distance = clamp(spec.distance_mm, MIN_DISTANCE_MM, MAX_DISTANCE_MM);

  const horizontal = distance * Math.cos(elevationRad);
  const x = target[0] + horizontal * Math.sin(azimuthRad);
  const y = target[1] - horizontal * Math.cos(azimuthRad);
  const z = target[2] + distance * Math.sin(elevationRad);
  return [x, y, z];
}

/** Inverse of sphericalToCartesianMm in CAD Z-up mm. */
export function cartesianMmToSpherical(positionMm: Vec3, targetMm: Vec3): CameraSphericalSpec {
  assertFiniteVec3(positionMm, "camera position");
  assertFiniteVec3(targetMm, "camera target");
  const dx = positionMm[0] - targetMm[0];
  const dy = positionMm[1] - targetMm[1];
  const dz = positionMm[2] - targetMm[2];
  const distance = Math.hypot(dx, dy, dz);
  if (distance < 1e-6) {
    throw new RangeError("Camera position and target must not be identical");
  }
  const elevationDeg = clamp(
    Math.asin(clamp(dz / distance, -1, 1)) * RAD_TO_DEG,
    -MAX_ELEVATION_DEG,
    MAX_ELEVATION_DEG,
  );
  const azimuthDeg = Math.atan2(dx, -dy) * RAD_TO_DEG;
  return {
    azimuth_deg: azimuthDeg,
    elevation_deg: elevationDeg,
    distance_mm: clamp(distance, MIN_DISTANCE_MM, MAX_DISTANCE_MM),
    target: [targetMm[0], targetMm[1], targetMm[2]],
  };
}

function lookupPresetEntry(
  preset: CameraPresetName,
  manifestPresets?: Readonly<Record<string, ManifestCameraPresetEntry>>,
): ManifestCameraPresetEntry {
  const aliasMap: Partial<Record<CameraPresetName, ManifestCameraPresetId>> = {
    iso_front: "hero",
    iso_rear: "rear",
    display_ramp: "amoled",
  };
  const mappedKey = aliasMap[preset] ?? preset;
  const fromManifest = manifestPresets?.[mappedKey] ?? manifestPresets?.[preset];
  if (fromManifest) {
    return fromManifest;
  }
  if (mappedKey in DEFAULT_CAMERA_PRESETS) {
    return DEFAULT_CAMERA_PRESETS[mappedKey as ManifestCameraPresetId];
  }
  if (preset === "pcb_top" || preset === "pcb_bottom") {
    return EXTRA_SCHEMA_PRESETS[preset];
  }
  throw new RangeError(`Unknown camera preset: ${String(preset)}`);
}

export function resolveCameraFraming(
  spec: ViewerCameraState,
  manifestPresets?: Readonly<Record<string, ManifestCameraPresetEntry>>,
): ResolvedCameraFraming {
  if ("preset" in spec) {
    const entry = lookupPresetEntry(spec.preset, manifestPresets);
    return {
      positionMm: [entry.positionMm[0], entry.positionMm[1], entry.positionMm[2]],
      targetMm: [entry.targetMm[0], entry.targetMm[1], entry.targetMm[2]],
      positionM: [entry.positionM[0], entry.positionM[1], entry.positionM[2]],
      targetM: [entry.targetM[0], entry.targetM[1], entry.targetM[2]],
      fovDeg: clamp(entry.fovDeg, MIN_FOV_DEG, MAX_FOV_DEG),
      projection: entry.projection,
    };
  }
  if ("position" in spec) {
    const posMm = assertFiniteVec3(spec.position, "camera position");
    const targetMm = assertFiniteVec3(spec.target, "camera target");
    return {
      positionMm: [posMm[0], posMm[1], posMm[2]],
      targetMm: [targetMm[0], targetMm[1], targetMm[2]],
      positionM: cadMmToGltfM(posMm),
      targetM: cadMmToGltfM(targetMm),
      fovDeg: clamp(spec.fov, MIN_FOV_DEG, MAX_FOV_DEG),
      projection: "perspective",
    };
  }
  const posMm = sphericalToCartesianMm(spec);
  const targetMm = assertFiniteVec3(spec.target, "camera target");
  return {
    positionMm: posMm,
    targetMm: [targetMm[0], targetMm[1], targetMm[2]],
    positionM: cadMmToGltfM(posMm),
    targetM: cadMmToGltfM(targetMm),
    fovDeg: DEFAULT_SPHERICAL_FOV_DEG,
    projection: "perspective",
  };
}

/**
 * Normalizes a camera state into a ViewerStateV1 schema-compliant object.
 * Manifest-only presets without a schema enum entry (e.g. `plinth`) serialize
 * as explicit `{ position, target, fov }`.
 */
export function serializeCameraStateForSchema(
  spec: ViewerCameraState,
  manifestPresets?: Readonly<Record<string, ManifestCameraPresetEntry>>,
): ViewerCameraState {
  if ("preset" in spec) {
    if (spec.preset === "hero") {
      return { preset: "iso_front" };
    }
    if (spec.preset === "amoled") {
      return { preset: "display_ramp" };
    }
    if (SCHEMA_CAMERA_PRESET_SET.has(spec.preset)) {
      return { preset: spec.preset };
    }
    const resolved = resolveCameraFraming(spec, manifestPresets);
    return {
      position: [...resolved.positionMm],
      target: [...resolved.targetMm],
      fov: resolved.fovDeg,
    };
  }
  if ("position" in spec) {
    return {
      position: [...assertFiniteVec3(spec.position, "camera position")],
      target: [...assertFiniteVec3(spec.target, "camera target")],
      fov: clamp(spec.fov, MIN_FOV_DEG, MAX_FOV_DEG),
    };
  }
  return {
    azimuth_deg: clamp(spec.azimuth_deg, -360, 360),
    elevation_deg: clamp(spec.elevation_deg, -MAX_ELEVATION_DEG, MAX_ELEVATION_DEG),
    distance_mm: clamp(spec.distance_mm, MIN_DISTANCE_MM, MAX_DISTANCE_MM),
    target: [...assertFiniteVec3(spec.target, "camera target")],
  };
}

export interface ViewerCameraControllerOptions {
  readonly domElement?: HTMLElement;
  readonly manifestPresets?: Readonly<Record<string, ManifestCameraPresetEntry>>;
  readonly dampingFactor?: number;
}

export class ViewerCameraController {
  private readonly camera: THREE.PerspectiveCamera;
  private readonly controls: OrbitControls | null;
  private manifestPresets: Readonly<Record<string, ManifestCameraPresetEntry>>;
  private currentState: ViewerCameraState = { preset: "hero" };
  private currentTarget = new THREE.Vector3();
  private tweenGoal: {
    readonly position: THREE.Vector3;
    readonly target: THREE.Vector3;
    readonly fovDeg: number;
  } | null = null;

  public constructor(
    camera: THREE.PerspectiveCamera,
    options: ViewerCameraControllerOptions = {},
  ) {
    this.camera = camera;
    this.manifestPresets = options.manifestPresets ?? DEFAULT_CAMERA_PRESETS;

    if (options.domElement) {
      this.controls = new OrbitControls(this.camera, options.domElement);
      this.controls.enableDamping = true;
      this.controls.dampingFactor = options.dampingFactor ?? 0.08;
      this.controls.minDistance = 0.03;
      this.controls.maxDistance = 2.0;
      this.controls.addEventListener("start", () => {
        this.tweenGoal = null;
      });
    } else {
      this.controls = null;
    }

    this.applyCameraState(this.currentState, { instant: true });
  }

  public setManifestPresets(
    presets: Readonly<Record<string, ManifestCameraPresetEntry>>,
  ): void {
    this.manifestPresets = presets;
  }

  public applyCameraState(
    spec: ViewerCameraState,
    options: { readonly instant?: boolean } = {},
  ): ResolvedCameraFraming {
    const framing = resolveCameraFraming(spec, this.manifestPresets);
    this.currentState = spec;

    if (options.instant ?? false) {
      this.tweenGoal = null;
      this.applyFramingImmediate(framing);
      return framing;
    }

    this.tweenGoal = {
      position: new THREE.Vector3(...framing.positionM),
      target: new THREE.Vector3(...framing.targetM),
      fovDeg: framing.fovDeg,
    };
    return framing;
  }

  public setPreset(
    preset: CameraPresetName,
    options?: { readonly instant?: boolean },
  ): ResolvedCameraFraming {
    return this.applyCameraState({ preset }, options);
  }

  public setExplicit(
    spec: CameraExplicitSpec,
    options?: { readonly instant?: boolean },
  ): ResolvedCameraFraming {
    return this.applyCameraState(spec, options);
  }

  public setSpherical(
    spec: CameraSphericalSpec,
    options?: { readonly instant?: boolean },
  ): ResolvedCameraFraming {
    return this.applyCameraState(spec, options);
  }

  public getCameraState(): ViewerCameraState {
    return this.currentState;
  }

  public getCurrentFraming(): ResolvedCameraFraming {
    const posM: Vec3 = [this.camera.position.x, this.camera.position.y, this.camera.position.z];
    const targetM: Vec3 = [this.currentTarget.x, this.currentTarget.y, this.currentTarget.z];
    return {
      positionM: posM,
      targetM,
      positionMm: gltfMToCadMm(posM),
      targetMm: gltfMToCadMm(targetM),
      fovDeg: this.camera.fov,
      projection: "perspective",
    };
  }

  /**
   * Advances smooth camera transitions and OrbitControls damping.
   * Returns true while a transition is still in progress.
   */
  public update(deltaSec = 1 / 60): boolean {
    let active = false;
    if (this.tweenGoal) {
      const alpha = 1 - Math.exp(-Math.max(0.001, deltaSec) * 10);
      this.camera.position.lerp(this.tweenGoal.position, alpha);
      this.currentTarget.lerp(this.tweenGoal.target, alpha);
      this.camera.fov += (this.tweenGoal.fovDeg - this.camera.fov) * alpha;
      this.camera.updateProjectionMatrix();

      const posDone = this.camera.position.distanceTo(this.tweenGoal.position) < 1e-5;
      const targetDone = this.currentTarget.distanceTo(this.tweenGoal.target) < 1e-5;
      const fovDone = Math.abs(this.camera.fov - this.tweenGoal.fovDeg) < 1e-3;
      if (posDone && targetDone && fovDone) {
        this.camera.position.copy(this.tweenGoal.position);
        this.currentTarget.copy(this.tweenGoal.target);
        this.camera.fov = this.tweenGoal.fovDeg;
        this.camera.updateProjectionMatrix();
        this.tweenGoal = null;
      } else {
        active = true;
      }

      if (this.controls) {
        this.controls.target.copy(this.currentTarget);
      } else {
        this.camera.lookAt(this.currentTarget);
      }
    }

    if (this.controls) {
      this.controls.update();
      this.currentTarget.copy(this.controls.target);
    }

    return active;
  }

  public dispose(): void {
    this.tweenGoal = null;
    this.controls?.dispose();
  }

  private applyFramingImmediate(framing: ResolvedCameraFraming): void {
    this.camera.position.set(framing.positionM[0], framing.positionM[1], framing.positionM[2]);
    this.currentTarget.set(framing.targetM[0], framing.targetM[1], framing.targetM[2]);
    this.camera.fov = framing.fovDeg;
    this.camera.updateProjectionMatrix();

    if (this.controls) {
      const prevDamping = this.controls.enableDamping;
      this.controls.enableDamping = false;
      this.controls.target.copy(this.currentTarget);
      this.controls.update();
      this.controls.enableDamping = prevDamping;
    } else {
      this.camera.lookAt(this.currentTarget);
      this.camera.updateMatrixWorld(true);
    }
  }
}

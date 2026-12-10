import * as THREE from "three";
import { GLTFLoader, type GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import {
  BLOWOUT_MODES,
  BlowoutController,
  clampBlowoutFactor,
  type BlowoutMode,
  type BlowoutOffsetsDocument,
  type ViewerBlowoutState,
} from "./blowout-controller.js";
import {
  MANIFEST_CAMERA_PRESET_IDS,
  ViewerCameraController,
  serializeCameraStateForSchema,
  type CameraPresetName,
  type ManifestCameraPresetEntry,
  type ViewerCameraState,
} from "./camera-controller.js";
import {
  PartInspector,
  resolvePartRenderState,
  type ComponentsManifestDocument,
  type PartSelectionEvent,
  type ViewerSelectionState,
} from "./part-inspector.js";

export type ViewerModelId =
  | "docked_cad"
  | "docked_components"
  | "terminal_components"
  | "pad_components";

export type ViewerMode = "3d" | "schematic" | "split";

export interface ViewerModelState {
  readonly asset_id: string;
  readonly variant: "real_cad" | "component_granular";
  readonly revision_tag?: string;
}

export interface ViewerSchematicState {
  readonly board: "terminal" | "pad";
  readonly sheet: string;
  readonly zoom: number;
  readonly pan: { readonly x: number; readonly y: number };
  readonly highlight_designators: readonly string[];
}

export interface ViewerStateV1 {
  readonly schema_version: 1;
  readonly revision: number;
  readonly applied_revision: number;
  readonly mode: ViewerMode;
  readonly model: ViewerModelState;
  readonly camera: ViewerCameraState;
  readonly blowout: ViewerBlowoutState;
  readonly selection: ViewerSelectionState;
  readonly schematic: ViewerSchematicState;
}

export interface ModelsManifestEntry {
  readonly id: ViewerModelId;
  readonly label: string;
  readonly unit: "docked" | "terminal" | "pad";
  readonly granularity: "cad" | "components";
  readonly defaultCameraPreset: string;
  readonly envelopeMm: readonly [number, number, number];
  readonly modes: readonly BlowoutMode[];
  readonly glb: {
    readonly path: string;
    readonly stagedName: string;
    readonly bytes: number;
    readonly nodeCount: number;
    readonly sha256: string;
  };
  readonly componentsManifest: {
    readonly path: string;
    readonly stagedName: string;
    readonly bytes: number;
    readonly componentCount: number;
    readonly sha256: string;
  } | null;
}

export interface ModelsManifestDocument {
  readonly schemaVersion: number;
  readonly defaultModelId: ViewerModelId;
  readonly coordinateSystem: {
    readonly cad: string;
    readonly gltf: string;
    readonly cadToGltf: string;
  };
  readonly blowoutOffsets: {
    readonly path: string;
    readonly stagedName: string;
    readonly bytes: number;
    readonly sha256: string;
  };
  readonly cameraPresets: Readonly<Record<string, ManifestCameraPresetEntry>>;
  readonly models: Readonly<Record<ViewerModelId, ModelsManifestEntry>>;
}

const PART_ID_REGEX = /^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}$/;
const ASSET_ID_REGEX = /^[a-z0-9][a-z0-9._/-]{0,127}$/;
const SHEET_ID_REGEX = /^[a-z0-9][a-z0-9_-]{0,63}$/;
const PATH_TRAVERSAL_REGEX = /(^|\/)\.\.(\/|$)|\/\/|\/$/;
const DESIGNATOR_REGEX = /^[A-Z]{1,6}[0-9]{1,5}[A-Z]?$/;
const ALLOWED_CAMERA_PRESETS: ReadonlySet<string> = new Set<string>([
  ...MANIFEST_CAMERA_PRESET_IDS,
  "iso_front",
  "iso_rear",
  "pcb_top",
  "pcb_bottom",
  "display_ramp",
]);
export interface SceneThemeColors {
  readonly background: string;
  readonly ground: string;
  readonly gridCenter: string;
  readonly gridLines: string;
  readonly selectionEmissive: string;
}

export interface ComputedStyleLike {
  getPropertyValue(property: string): string;
}

const DEFAULT_SCENE_THEME_COLORS: SceneThemeColors = Object.freeze({
  background: "#101113",
  ground: "#17191d",
  gridCenter: "#262930",
  gridLines: "#1f2228",
  selectionEmissive: "#c8a86b",
});

function readCssColor(style: ComputedStyleLike | null | undefined, prop: string, fallback: string): string {
  const raw = style?.getPropertyValue(prop)?.trim();
  return raw && raw.length > 0 ? raw : fallback;
}

export function resolveSceneThemeColors(style?: ComputedStyleLike | null): SceneThemeColors {
  const resolvedStyle =
    style !== undefined
      ? style
      : typeof window !== "undefined" && typeof document !== "undefined" && document.documentElement
        ? window.getComputedStyle(document.documentElement)
        : null;

  const background = readCssColor(resolvedStyle, "--owo-bg-window", DEFAULT_SCENE_THEME_COLORS.background);
  const ground = readCssColor(resolvedStyle, "--owo-bg-panel", DEFAULT_SCENE_THEME_COLORS.ground);
  const gridCenter = readCssColor(resolvedStyle, "--owo-border-subtle", DEFAULT_SCENE_THEME_COLORS.gridCenter);
  const gridLines = readCssColor(
    resolvedStyle,
    "--owo-bg-surface-active",
    DEFAULT_SCENE_THEME_COLORS.gridLines,
  );
  const selectionEmissive = readCssColor(
    resolvedStyle,
    "--owo-accent-primary",
    DEFAULT_SCENE_THEME_COLORS.selectionEmissive,
  );

  return {
    background,
    ground,
    gridCenter,
    gridLines,
    selectionEmissive,
  };
}

const SELECTION_EMISSIVE_INTENSITY = 0.45;
const USER_XRAY_OPACITY = 0.24;

/**
 * Enforces connect-src 'self' by rejecting external origins, protocol-relative URLs,
 * data/javascript URIs, and parent-directory path traversal.
 */
export function assertSameOriginAssetUrl(url: string, baseOrigin?: string): string {
  const trimmed = url.trim();
  if (trimmed.length === 0) {
    throw new Error("Asset URL must not be empty");
  }
  if (/^(data|javascript|blob|file):/i.test(trimmed) || trimmed.startsWith("//")) {
    throw new Error(`Disallowed asset URL scheme: ${trimmed}`);
  }
  if (/(^|\/)\.\.(\/|$)/.test(trimmed)) {
    throw new Error(`Path traversal is not allowed in asset URL: ${trimmed}`);
  }
  if (/^https?:\/\//i.test(trimmed)) {
    const parsed = new URL(trimmed);
    const origin =
      baseOrigin ?? (typeof window !== "undefined" ? window.location.origin : null);
    if (!origin || parsed.origin !== origin) {
      throw new Error(`External asset URL blocked by same-origin policy: ${trimmed}`);
    }
  }
  return trimmed;
}

export function mapViewerModelToState(
  modelId: ViewerModelId,
  revisionTag?: string,
): ViewerModelState {
  const base: ViewerModelState = (() => {
    switch (modelId) {
      case "docked_cad":
        return { asset_id: "docked_pair", variant: "real_cad" };
      case "docked_components":
        return { asset_id: "docked_pair", variant: "component_granular" };
      case "terminal_components":
        return { asset_id: "terminal_v3", variant: "component_granular" };
      case "pad_components":
        return { asset_id: "pad_v1", variant: "component_granular" };
    }
  })();
  return revisionTag ? { ...base, revision_tag: revisionTag } : base;
}

export function resolveModelIdFromState(modelState: ViewerModelState): ViewerModelId {
  const { asset_id: assetId, variant } = modelState;
  if (
    assetId === "docked_cad" ||
    assetId === "docked_components" ||
    assetId === "terminal_components" ||
    assetId === "pad_components"
  ) {
    return assetId;
  }
  if (assetId === "terminal_v3") {
    return "terminal_components";
  }
  if (assetId === "pad_v1") {
    return "pad_components";
  }
  return variant === "real_cad" ? "docked_cad" : "docked_components";
}

export function createDefaultViewerState(
  overrides: Partial<ViewerStateV1> = {},
): ViewerStateV1 {
  return {
    schema_version: 1,
    revision: overrides.revision ?? 0,
    applied_revision: overrides.applied_revision ?? 0,
    mode: overrides.mode ?? "3d",
    model: overrides.model ?? { asset_id: "docked_pair", variant: "real_cad" },
    camera: overrides.camera ?? { preset: "iso_front" },
    blowout: overrides.blowout ?? { mode: "assembled", factor: 0.0, show_cables: false },
    selection: overrides.selection ?? { selected: [], isolated: [], hidden: [], xray: [] },
    schematic: overrides.schematic ?? {
      board: "terminal",
      sheet: "root",
      zoom: 1.0,
      pan: { x: 0, y: 0 },
      highlight_designators: [],
    },
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function assertPartIdArray(value: unknown, field: string): readonly string[] {
  if (!Array.isArray(value) || value.length > 256) {
    throw new Error(`${field} must be an array of at most 256 part IDs`);
  }
  const seen = new Set<string>();
  const result: string[] = [];
  for (const item of value) {
    if (
      typeof item !== "string" ||
      !PART_ID_REGEX.test(item) ||
      PATH_TRAVERSAL_REGEX.test(item)
    ) {
      throw new Error(`Invalid partId in ${field}: ${String(item)}`);
    }
    if (!seen.has(item)) {
      seen.add(item);
      result.push(item);
    }
  }
  return result;
}

function assertVec3Field(value: unknown, field: string): readonly [number, number, number] {
  if (
    !Array.isArray(value) ||
    value.length !== 3 ||
    typeof value[0] !== "number" ||
    typeof value[1] !== "number" ||
    typeof value[2] !== "number" ||
    !Number.isFinite(value[0]) ||
    !Number.isFinite(value[1]) ||
    !Number.isFinite(value[2]) ||
    Math.abs(value[0]) > 5000 ||
    Math.abs(value[1]) > 5000 ||
    Math.abs(value[2]) > 5000
  ) {
    throw new Error(`${field} must be a finite [x, y, z] tuple within [-5000, 5000]`);
  }
  return [value[0], value[1], value[2]];
}

function assertBoundedNumber(value: unknown, min: number, max: number, field: string): number {
  if (typeof value !== "number" || !Number.isFinite(value) || value < min || value > max) {
    throw new Error(`${field} must be a finite number in [${min}, ${max}]`);
  }
  return value;
}

export function validateViewerStateV1(raw: unknown): ViewerStateV1 {
  if (!isRecord(raw)) {
    throw new Error("ViewerStateV1 must be an object");
  }
  if (raw.schema_version !== 1) {
    throw new Error(`Unsupported schema_version: ${String(raw.schema_version)}`);
  }
  const revision = raw.revision;
  const appliedRevision = raw.applied_revision;
  if (
    typeof revision !== "number" ||
    !Number.isInteger(revision) ||
    revision < 0 ||
    typeof appliedRevision !== "number" ||
    !Number.isInteger(appliedRevision) ||
    appliedRevision < 0 ||
    appliedRevision > revision
  ) {
    throw new Error("Invalid revision / applied_revision invariant");
  }

  const mode = raw.mode;
  if (mode !== "3d" && mode !== "schematic" && mode !== "split") {
    throw new Error(`Invalid viewer mode: ${String(mode)}`);
  }

  if (!isRecord(raw.model)) {
    throw new Error("ViewerStateV1.model must be an object");
  }
  const assetId = raw.model.asset_id;
  const variant = raw.model.variant;
  if (
    typeof assetId !== "string" ||
    !ASSET_ID_REGEX.test(assetId) ||
    PATH_TRAVERSAL_REGEX.test(assetId)
  ) {
    throw new Error(`Invalid model.asset_id: ${String(assetId)}`);
  }
  if (variant !== "real_cad" && variant !== "component_granular") {
    throw new Error(`Invalid model.variant: ${String(variant)}`);
  }
  const model: ViewerModelState =
    typeof raw.model.revision_tag === "string"
      ? { asset_id: assetId, variant, revision_tag: raw.model.revision_tag }
      : { asset_id: assetId, variant };

  if (!isRecord(raw.camera)) {
    throw new Error("ViewerStateV1.camera must be an object");
  }
  let camera: ViewerCameraState;
  if (typeof raw.camera.preset === "string") {
    if (!ALLOWED_CAMERA_PRESETS.has(raw.camera.preset)) {
      throw new Error(`Invalid camera.preset: ${raw.camera.preset}`);
    }
    camera = { preset: raw.camera.preset as CameraPresetName };
  } else if ("position" in raw.camera && "target" in raw.camera && typeof raw.camera.fov === "number") {
    camera = {
      position: assertVec3Field(raw.camera.position, "camera.position"),
      target: assertVec3Field(raw.camera.target, "camera.target"),
      fov: assertBoundedNumber(raw.camera.fov, 10.0, 120.0, "camera.fov"),
    };
  } else if (
    typeof raw.camera.azimuth_deg === "number" &&
    typeof raw.camera.elevation_deg === "number" &&
    typeof raw.camera.distance_mm === "number" &&
    "target" in raw.camera
  ) {
    camera = {
      azimuth_deg: assertBoundedNumber(raw.camera.azimuth_deg, -360.0, 360.0, "camera.azimuth_deg"),
      elevation_deg: assertBoundedNumber(
        raw.camera.elevation_deg,
        -89.9,
        89.9,
        "camera.elevation_deg",
      ),
      distance_mm: assertBoundedNumber(raw.camera.distance_mm, 10.0, 2000.0, "camera.distance_mm"),
      target: assertVec3Field(raw.camera.target, "camera.target"),
    };
  } else {
    throw new Error("Invalid ViewerStateV1.camera specification");
  }

  if (!isRecord(raw.blowout)) {
    throw new Error("ViewerStateV1.blowout must be an object");
  }
  const blowoutMode = raw.blowout.mode;
  if (typeof blowoutMode !== "string" || !BLOWOUT_MODES.includes(blowoutMode as BlowoutMode)) {
    throw new Error(`Invalid blowout.mode: ${String(blowoutMode)}`);
  }
  if (typeof raw.blowout.factor !== "number" || typeof raw.blowout.show_cables !== "boolean") {
    throw new Error("Invalid blowout.factor or blowout.show_cables");
  }
  const blowout: ViewerBlowoutState = {
    mode: blowoutMode as BlowoutMode,
    factor: clampBlowoutFactor(raw.blowout.factor),
    show_cables: raw.blowout.show_cables,
  };

  if (!isRecord(raw.selection)) {
    throw new Error("ViewerStateV1.selection must be an object");
  }
  const selection: ViewerSelectionState = {
    selected: assertPartIdArray(raw.selection.selected, "selection.selected"),
    isolated: assertPartIdArray(raw.selection.isolated, "selection.isolated"),
    hidden: assertPartIdArray(raw.selection.hidden, "selection.hidden"),
    xray: assertPartIdArray(raw.selection.xray, "selection.xray"),
  };

  if (!isRecord(raw.schematic) || !isRecord(raw.schematic.pan)) {
    throw new Error("ViewerStateV1.schematic must be an object");
  }
  const board = raw.schematic.board;
  if (board !== "terminal" && board !== "pad") {
    throw new Error(`Invalid schematic.board: ${String(board)}`);
  }
  if (
    typeof raw.schematic.sheet !== "string" ||
    !SHEET_ID_REGEX.test(raw.schematic.sheet) ||
    !Array.isArray(raw.schematic.highlight_designators) ||
    raw.schematic.highlight_designators.length > 128
  ) {
    throw new Error("Invalid ViewerStateV1.schematic fields");
  }
  const schematicZoom = assertBoundedNumber(raw.schematic.zoom, 0.1, 20.0, "schematic.zoom");
  const schematicPanX = assertBoundedNumber(raw.schematic.pan.x, -10000.0, 10000.0, "schematic.pan.x");
  const schematicPanY = assertBoundedNumber(raw.schematic.pan.y, -10000.0, 10000.0, "schematic.pan.y");
  const highlightDesignators = raw.schematic.highlight_designators.map((d) => {
    if (typeof d !== "string" || !DESIGNATOR_REGEX.test(d)) {
      throw new Error(`Invalid schematic designator: ${String(d)}`);
    }
    return d;
  });

  return {
    schema_version: 1,
    revision,
    applied_revision: appliedRevision,
    mode,
    model,
    camera,
    blowout,
    selection,
    schematic: {
      board,
      sheet: raw.schematic.sheet,
      zoom: schematicZoom,
      pan: { x: schematicPanX, y: schematicPanY },
      highlight_designators: highlightDesignators,
    },
  };
}

export function serializeViewerStateV1(
  state: ViewerStateV1,
  manifestPresets?: Readonly<Record<string, ManifestCameraPresetEntry>>,
): string {
  const validated = validateViewerStateV1(state);
  const schemaSafe: ViewerStateV1 = {
    ...validated,
    camera: serializeCameraStateForSchema(validated.camera, manifestPresets),
  };
  return JSON.stringify(schemaSafe);
}

interface MaterialSnapshot {
  readonly transparent: boolean;
  readonly opacity: number;
  readonly depthWrite: boolean;
  readonly emissiveHex: number | null;
  readonly emissiveIntensity: number;
}

export interface HardwareViewerScene3DOptions {
  readonly container: HTMLElement;
  readonly assetBaseUrl?: string;
  readonly fetchFn?: typeof fetch;
  readonly onSelectionChange?: (event: PartSelectionEvent) => void;
}

export class HardwareViewerScene3D {
  private readonly container: HTMLElement;
  private readonly assetBaseUrl: string;
  private readonly fetchFn: typeof fetch;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene: THREE.Scene;
  private readonly camera: THREE.PerspectiveCamera;
  private readonly gltfLoader = new GLTFLoader();
  private readonly resizeObserver: ResizeObserver | null;

  public readonly cameraController: ViewerCameraController;
  public readonly blowoutController: BlowoutController;
  public readonly partInspector: PartInspector;

  private modelsManifest: ModelsManifestDocument | null = null;
  private blowoutOffsets: BlowoutOffsetsDocument | null = null;
  private activeModelId: ViewerModelId | null = null;
  private activeModelRoot: THREE.Object3D | null = null;
  private materialSnapshots = new WeakMap<THREE.Material, MaterialSnapshot>();
  private clonedMeshes = new WeakSet<THREE.Mesh>();
  private viewerState: ViewerStateV1 = createDefaultViewerState();
  private animationFrameId: number | null = null;
  private disposed = false;
  private selectionEmissiveColor: THREE.Color = new THREE.Color(DEFAULT_SCENE_THEME_COLORS.selectionEmissive);
  private groundMaterial: THREE.MeshStandardMaterial | null = null;
  private plinthGrid: THREE.GridHelper | null = null;
  private readonly onThemeChange = (): void => {
    this.syncThemeColors();
  };

  public constructor(options: HardwareViewerScene3DOptions) {
    this.container = options.container;
    this.assetBaseUrl = (options.assetBaseUrl ?? ".").replace(/\/+$/, "");
    this.fetchFn = options.fetchFn ?? globalThis.fetch.bind(globalThis);

    const themeColors = resolveSceneThemeColors();
    this.selectionEmissiveColor = new THREE.Color(themeColors.selectionEmissive);

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(themeColors.background);

    const width = Math.max(320, this.container.clientWidth);
    const height = Math.max(240, this.container.clientHeight);
    this.camera = new THREE.PerspectiveCamera(34, width / height, 0.002, 10);

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      preserveDrawingBuffer: true,
      powerPreference: "high-performance",
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(width, height);
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.container.appendChild(this.renderer.domElement);

    this.cameraController = new ViewerCameraController(this.camera, {
      domElement: this.renderer.domElement,
    });
    this.blowoutController = new BlowoutController(this.viewerState.blowout);
    this.partInspector = new PartInspector({
      onSelectionChange: (event) => {
        this.applyComposedVisualState();
        options.onSelectionChange?.(event);
      },
    });

    this.buildStudioLighting();
    this.buildGroundPlinthReference(themeColors);

    if (typeof document !== "undefined" && document.documentElement) {
      document.documentElement.addEventListener("owo:theme-change", this.onThemeChange);
    }

    if (typeof ResizeObserver !== "undefined") {
      this.resizeObserver = new ResizeObserver(() => this.handleResize());
      this.resizeObserver.observe(this.container);
    } else {
      this.resizeObserver = null;
    }

    this.startRenderLoop();
  }

  public async loadManifests(
    modelsManifestPath = "models/models-manifest.json",
  ): Promise<{
    readonly modelsManifest: ModelsManifestDocument;
    readonly blowoutOffsets: BlowoutOffsetsDocument;
  }> {
    const manifestUrl = assertSameOriginAssetUrl(this.resolveAssetUrl(modelsManifestPath));
    const modelsManifest = await this.fetchJson<ModelsManifestDocument>(manifestUrl);
    const blowoutUrl = assertSameOriginAssetUrl(
      this.resolveAssetUrl(modelsManifest.blowoutOffsets.stagedName),
    );
    const blowoutOffsets = await this.fetchJson<BlowoutOffsetsDocument>(blowoutUrl);

    this.modelsManifest = modelsManifest;
    this.blowoutOffsets = blowoutOffsets;
    this.cameraController.setManifestPresets(modelsManifest.cameraPresets);
    return { modelsManifest, blowoutOffsets };
  }

  public async loadModel(modelId: ViewerModelId): Promise<THREE.Object3D> {
    if (!this.modelsManifest || !this.blowoutOffsets) {
      await this.loadManifests();
    }
    const manifest = this.modelsManifest!;
    const blowoutDoc = this.blowoutOffsets!;
    const entry = manifest.models[modelId];
    if (!entry) {
      throw new RangeError(`Unknown modelId: ${String(modelId)}`);
    }

    const glbUrl = assertSameOriginAssetUrl(this.resolveAssetUrl(entry.glb.stagedName));
    const response = await this.fetchFn(glbUrl, { credentials: "same-origin" });
    if (!response.ok) {
      throw new Error(`Failed to fetch GLB ${glbUrl}: HTTP ${response.status}`);
    }
    const buffer = await response.arrayBuffer();
    const gltf = await new Promise<GLTF>((resolve, reject) => {
      this.gltfLoader.parse(buffer, "", resolve, reject);
    });

    let componentsManifest: ComponentsManifestDocument | null = null;
    if (entry.componentsManifest) {
      const compUrl = assertSameOriginAssetUrl(
        this.resolveAssetUrl(entry.componentsManifest.stagedName),
      );
      componentsManifest = await this.fetchJson<ComponentsManifestDocument>(compUrl);
    }

    if (this.activeModelRoot) {
      this.scene.remove(this.activeModelRoot);
      disposeObjectResources(this.activeModelRoot);
    }

    const root = gltf.scene;
    root.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        obj.castShadow = true;
        obj.receiveShadow = true;
      }
    });

    this.scene.add(root);
    this.activeModelRoot = root;
    this.activeModelId = modelId;

    const blowoutModel = blowoutDoc.models[modelId];
    if (blowoutModel) {
      this.blowoutController.bindSceneRoot(root, blowoutModel);
    }
    this.partInspector.loadManifest(componentsManifest, root);
    this.applyComposedVisualState();
    this.renderDeterministicFrame();

    return root;
  }

  public async applyViewerState(
    nextState: ViewerStateV1,
    options: { readonly instant?: boolean } = {},
  ): Promise<ViewerStateV1> {
    const validated = validateViewerStateV1(nextState);
    const targetModelId = resolveModelIdFromState(validated.model);
    if (this.activeModelId !== targetModelId && this.modelsManifest) {
      await this.loadModel(targetModelId);
    }

    this.cameraController.applyCameraState(validated.camera, {
      instant: options.instant ?? true,
    });
    this.blowoutController.applyState(validated.blowout, false);
    this.partInspector.setSelectionState(validated.selection);
    this.applyComposedVisualState();
    this.renderDeterministicFrame();

    this.viewerState = {
      ...validated,
      applied_revision: validated.revision,
    };
    return this.viewerState;
  }

  public getViewerState(): ViewerStateV1 {
    return {
      ...this.viewerState,
      camera: this.cameraController.getCameraState(),
      blowout: this.blowoutController.getState(),
      selection: this.partInspector.getSelectionState(),
    };
  }

  public handlePointerClick(clientX: number, clientY: number, additive = false): PartSelectionEvent {
    if (!this.activeModelRoot) {
      return this.partInspector.clearSelection();
    }
    const rect = this.renderer.domElement.getBoundingClientRect();
    const ndcX = ((clientX - rect.left) / Math.max(1, rect.width)) * 2 - 1;
    const ndcY = -((clientY - rect.top) / Math.max(1, rect.height)) * 2 + 1;
    const hit = this.partInspector.raycastPointer(ndcX, ndcY, this.camera, this.activeModelRoot);
    const event = hit
      ? this.partInspector.selectPart(hit.id, { additive })
      : this.partInspector.clearSelection();
    this.applyComposedVisualState();
    this.renderDeterministicFrame();
    return event;
  }

  /** Synchronously applies camera/visuals and renders one deterministic frame for captures. */
  public renderDeterministicFrame(): void {
    if (this.disposed) {
      return;
    }
    this.camera.updateMatrixWorld(true);
    this.scene.updateMatrixWorld(true);
    this.renderer.render(this.scene, this.camera);
  }

  public captureDataUrl(mimeType: "image/png" | "image/webp" = "image/png"): string {
    this.renderDeterministicFrame();
    return this.renderer.domElement.toDataURL(mimeType);
  }

  public dispose(): void {
    if (this.disposed) {
      return;
    }
    this.disposed = true;
    if (this.animationFrameId !== null) {
      cancelAnimationFrame(this.animationFrameId);
      this.animationFrameId = null;
    }
    if (typeof document !== "undefined" && document.documentElement) {
      document.documentElement.removeEventListener("owo:theme-change", this.onThemeChange);
    }
    this.resizeObserver?.disconnect();
    this.cameraController.dispose();
    if (this.activeModelRoot) {
      this.scene.remove(this.activeModelRoot);
      disposeObjectResources(this.activeModelRoot);
      this.activeModelRoot = null;
    }
    disposeObjectResources(this.scene);
    this.renderer.dispose();
    if (this.renderer.domElement.parentElement === this.container) {
      this.container.removeChild(this.renderer.domElement);
    }
  }

  private resolveAssetUrl(stagedOrRelativePath: string): string {
    if (stagedOrRelativePath.startsWith("/")) {
      return stagedOrRelativePath;
    }
    return `${this.assetBaseUrl}/${stagedOrRelativePath.replace(/^\.?\//, "")}`;
  }

  private async fetchJson<T>(url: string): Promise<T> {
    const response = await this.fetchFn(url, { credentials: "same-origin" });
    if (!response.ok) {
      throw new Error(`Failed to fetch JSON ${url}: HTTP ${response.status}`);
    }
    return (await response.json()) as T;
  }

  private buildStudioLighting(): void {
    const hemi = new THREE.HemisphereLight(0xdce6f5, 0x1e2128, 0.75);
    this.scene.add(hemi);

    const key = new THREE.DirectionalLight(0xfff7ec, 1.9);
    key.position.set(-0.25, 0.35, 0.3);
    key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024);
    key.shadow.camera.near = 0.05;
    key.shadow.camera.far = 1.5;
    key.shadow.bias = -0.0005;
    this.scene.add(key);

    const fill = new THREE.DirectionalLight(0xa8c4e8, 0.85);
    fill.position.set(0.3, 0.18, 0.22);
    this.scene.add(fill);

    const rim = new THREE.DirectionalLight(0xffd7a8, 0.9);
    rim.position.set(0.1, 0.22, -0.35);
    this.scene.add(rim);
  }

  public syncThemeColors(style?: ComputedStyleLike | null): void {
    if (this.disposed) {
      return;
    }
    const colors = resolveSceneThemeColors(style);
    this.scene.background = new THREE.Color(colors.background);
    this.selectionEmissiveColor.set(colors.selectionEmissive);
    if (this.groundMaterial) {
      this.groundMaterial.color.set(colors.ground);
      this.groundMaterial.needsUpdate = true;
    }
    if (this.plinthGrid) {
      this.scene.remove(this.plinthGrid);
      disposeObjectResources(this.plinthGrid);
      this.plinthGrid = new THREE.GridHelper(
        0.32,
        16,
        new THREE.Color(colors.gridCenter),
        new THREE.Color(colors.gridLines),
      );
      this.plinthGrid.name = "__viewer_plinth_grid__";
      this.plinthGrid.position.y = -0.0001;
      this.scene.add(this.plinthGrid);
    }
    this.applyComposedVisualState();
    this.renderDeterministicFrame();
  }

  private buildGroundPlinthReference(colors: SceneThemeColors): void {
    this.groundMaterial = new THREE.MeshStandardMaterial({
      color: new THREE.Color(colors.ground),
      roughness: 0.92,
      metalness: 0.05,
    });
    const plane = new THREE.Mesh(
      new THREE.PlaneGeometry(0.6, 0.6),
      this.groundMaterial,
    );
    plane.name = "__viewer_ground_plinth__";
    plane.rotation.x = -Math.PI / 2;
    plane.position.y = -0.0002;
    plane.receiveShadow = true;
    this.scene.add(plane);

    this.plinthGrid = new THREE.GridHelper(
      0.32,
      16,
      new THREE.Color(colors.gridCenter),
      new THREE.Color(colors.gridLines),
    );
    this.plinthGrid.name = "__viewer_plinth_grid__";
    this.plinthGrid.position.y = -0.0001;
    this.scene.add(this.plinthGrid);
  }

  private applyComposedVisualState(): void {
    if (!this.activeModelRoot) {
      return;
    }
    const blowoutFrame = this.blowoutController.getLastFrame();
    const selectionState = this.partInspector.getSelectionState();

    this.activeModelRoot.traverse((obj) => {
      if (!obj.name || obj === this.activeModelRoot) {
        return;
      }
      const blowoutPose = blowoutFrame.get(obj.name);
      const hasPart = blowoutPose !== undefined || this.partInspector.getPart(obj.name) !== undefined;
      if (!hasPart) {
        return;
      }

      const resolved = resolvePartRenderState(
        obj.name,
        selectionState,
        blowoutPose?.visible ?? true,
        blowoutPose?.xray ?? false,
      );
      obj.visible = resolved.visible;

      const opacity = blowoutPose?.xray
        ? blowoutPose.xrayOpacity
        : resolved.xray
          ? USER_XRAY_OPACITY
          : 1.0;

      this.applyNodeMaterialOverrides(obj, resolved.xray, opacity, resolved.selected);
    });
  }

  private applyNodeMaterialOverrides(
    root: THREE.Object3D,
    xray: boolean,
    xrayOpacity: number,
    selected: boolean,
  ): void {
    root.traverse((node) => {
      if (!(node instanceof THREE.Mesh)) {
        return;
      }
      if ((xray || selected) && !this.clonedMeshes.has(node)) {
        node.material = Array.isArray(node.material)
          ? node.material.map((m) => m.clone())
          : node.material.clone();
        this.clonedMeshes.add(node);
      }

      const materials = Array.isArray(node.material) ? node.material : [node.material];
      for (const mat of materials) {
        let snapshot = this.materialSnapshots.get(mat);
        if (!snapshot) {
          const std = mat instanceof THREE.MeshStandardMaterial ? mat : null;
          snapshot = {
            transparent: mat.transparent,
            opacity: mat.opacity,
            depthWrite: mat.depthWrite,
            emissiveHex: std ? std.emissive.getHex() : null,
            emissiveIntensity: std ? std.emissiveIntensity : 0,
          };
          this.materialSnapshots.set(mat, snapshot);
        }

        if (xray) {
          mat.transparent = true;
          mat.opacity = xrayOpacity;
          mat.depthWrite = false;
        } else {
          mat.transparent = snapshot.transparent;
          mat.opacity = snapshot.opacity;
          mat.depthWrite = snapshot.depthWrite;
        }

        if (mat instanceof THREE.MeshStandardMaterial) {
          if (selected) {
            mat.emissive.copy(this.selectionEmissiveColor);
            mat.emissiveIntensity = SELECTION_EMISSIVE_INTENSITY;
          } else if (snapshot.emissiveHex !== null) {
            mat.emissive.setHex(snapshot.emissiveHex);
            mat.emissiveIntensity = snapshot.emissiveIntensity;
          }
        }
        mat.needsUpdate = true;
      }
    });
  }

  private handleResize(): void {
    if (this.disposed) {
      return;
    }
    const width = Math.max(320, this.container.clientWidth);
    const height = Math.max(240, this.container.clientHeight);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height);
    this.renderDeterministicFrame();
  }

  private startRenderLoop(): void {
    const tick = () => {
      if (this.disposed) {
        return;
      }
      this.cameraController.update();
      this.renderer.render(this.scene, this.camera);
      this.animationFrameId = requestAnimationFrame(tick);
    };
    this.animationFrameId = requestAnimationFrame(tick);
  }
}

function disposeObjectResources(root: THREE.Object3D): void {
  root.traverse((node) => {
    if (node instanceof THREE.Mesh || node instanceof THREE.LineSegments) {
      node.geometry.dispose();
      const materials = Array.isArray(node.material) ? node.material : [node.material];
      for (const mat of materials) {
        mat.dispose();
      }
    }
  });
}

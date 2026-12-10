import "./viewer-shell.css";
import {
  BLOWOUT_MODES,
  clampBlowoutFactor,
  type BlowoutMode,
  type ViewerBlowoutState,
} from "./blowout-controller.js";
import {
  MANIFEST_CAMERA_PRESET_IDS,
  type CameraPresetName,
  type ViewerCameraState,
} from "./camera-controller.js";
import type { PartRecord, PartSelectionEvent, ViewerSelectionState } from "./part-inspector.js";
import {
  HardwareViewerScene3D,
  mapViewerModelToState,
  resolveModelIdFromState,
  validateViewerStateV1,
  type ModelsManifestDocument,
  type ViewerMode,
  type ViewerModelId,
  type ViewerStateV1,
} from "./scene-3d.js";
import {
  ViewerAgentBridge,
  type ViewerAgentBridgeOptions,
} from "./agent-bridge.js";
import { SchematicControls } from "./schematic-controls.js";
import { owoLog } from "../owo-log.js";
import {
  SchematicViewer,
  type SchematicBoardId,
  type SchematicDesignatorEntry,
  type SchematicExportPngOptions,
  type SchematicSearchResult,
  type SchematicSheetMetadata,
  type SchematicThemeAppearance,
  type SchematicViewportState,
} from "./schematic-viewer.js";

export interface ViewerHashParams {
  readonly mode?: ViewerMode;
  readonly model?: ViewerModelId;
  readonly blowout?: BlowoutMode;
  readonly factor?: number;
  readonly showCables?: boolean;
  readonly preset?: CameraPresetName;
  readonly board?: SchematicBoardId;
  readonly sheet?: string;
  readonly designator?: string;
}

export interface ViewerScene3DLike {
  loadManifests(modelsManifestPath?: string): Promise<{
    readonly modelsManifest: ModelsManifestDocument;
  }>;
  loadModel(modelId: ViewerModelId): Promise<unknown>;
  applyViewerState(
    nextState: ViewerStateV1,
    options?: { readonly instant?: boolean },
  ): Promise<ViewerStateV1>;
  getViewerState(): ViewerStateV1;
  readonly cameraController: {
    applyCameraState(spec: ViewerCameraState, options?: { readonly instant?: boolean }): unknown;
    getCameraState(): ViewerCameraState;
  };
  readonly blowoutController: {
    applyState(state: ViewerBlowoutState, animate?: boolean): unknown;
    getState(): ViewerBlowoutState;
  };
  readonly partInspector: {
    getAllParts(): readonly PartRecord[];
    getPart(partId: string): PartRecord | undefined;
    selectPart(partId: string, options?: { readonly additive?: boolean }): PartSelectionEvent;
    setSelectionState(next: ViewerSelectionState): ViewerSelectionState;
    clearSelection(): PartSelectionEvent;
    getSelectionState(): ViewerSelectionState;
    renderInspectorPanel(container: HTMLElement, partId?: string | null): void;
  };
  handlePointerClick?(clientX: number, clientY: number, additive?: boolean): PartSelectionEvent;
  renderDeterministicFrame(): void;
  captureDataUrl?(mimeType?: "image/png" | "image/webp"): string;
  dispose(): void;
}

export interface ViewerSchematicLike {
  loadManifest(manifestOrUrl?: string): Promise<unknown>;
  getSheets(board: SchematicBoardId): readonly SchematicSheetMetadata[];
  getViewportState(): SchematicViewportState;
  setBoard(board: SchematicBoardId): Promise<SchematicViewportState>;
  setSheet(sheetId: string): Promise<SchematicViewportState>;
  setZoom(zoom: number): SchematicViewportState;
  setPan?(x: number, y: number): SchematicViewportState;
  setSchematic?(
    next: Partial<SchematicViewportState> & Pick<SchematicViewportState, "board" | "sheet">,
  ): Promise<SchematicViewportState>;
  fitToSheet(): SchematicViewportState;
  resetView(): SchematicViewportState;
  highlightDesignators(designators: readonly string[]): SchematicViewportState;
  focusDesignator(designator: string, board?: SchematicBoardId): Promise<SchematicViewportState>;
  searchDesignators(query: string, board?: SchematicBoardId): SchematicSearchResult[];
  setThemeAppearance(appearance: SchematicThemeAppearance): void;
  exportPngDataUrl?(options?: SchematicExportPngOptions): Promise<string>;
  destroy(): void;
}

export interface HardwareViewerShellOptions {
  readonly container: HTMLElement;
  readonly assetBaseUrl?: string;
  readonly initialParams?: ViewerHashParams;
  readonly doc?: Document;
  readonly fetchFn?: typeof fetch;
  readonly onError?: (error: unknown) => void;
  readonly onStateChange?: (state: ViewerStateV1) => void;
  readonly agentBridge?: Omit<ViewerAgentBridgeOptions, "host">;
  readonly createScene3D?: (options: {
    readonly container: HTMLElement;
    readonly assetBaseUrl: string;
    readonly fetchFn?: typeof fetch;
    readonly onSelectionChange: (event: PartSelectionEvent) => void;
  }) => ViewerScene3DLike;
  readonly createSchematicViewer?: (options: {
    readonly container: HTMLElement;
    readonly baseUrl: string;
    readonly doc: Document;
    readonly fetchFn?: typeof fetch;
    readonly onStateChange: (state: SchematicViewportState) => void;
    readonly onDesignatorClick: (entry: SchematicDesignatorEntry, board: SchematicBoardId) => void;
  }) => ViewerSchematicLike;
}

const VALID_MODES: ReadonlySet<string> = new Set<ViewerMode>(["3d", "schematic", "split"]);
const VALID_MODELS: readonly { readonly id: ViewerModelId; readonly label: string }[] = [
  { id: "docked_cad", label: "Docked System (Real CAD)" },
  { id: "docked_components", label: "Docked System (Components)" },
  { id: "terminal_components", label: "OwO Terminal V3 (Components)" },
  { id: "pad_components", label: "OwO Pad 2×1 (Components)" },
];
const VALID_MODEL_SET: ReadonlySet<string> = new Set(VALID_MODELS.map((m) => m.id));
const VALID_BLOWOUT_SET: ReadonlySet<string> = new Set<BlowoutMode>(BLOWOUT_MODES);
const VALID_PRESET_SET: ReadonlySet<string> = new Set<CameraPresetName>([
  ...MANIFEST_CAMERA_PRESET_IDS,
  "iso_front",
  "iso_rear",
  "pcb_top",
  "pcb_bottom",
  "display_ramp",
]);
const SHEET_ID_REGEX = /^[a-z0-9][a-z0-9_-]{0,63}$/;
const DESIGNATOR_REGEX = /^[A-Z]{1,6}[0-9]{1,5}[A-Z]?$/;

/**
 * Parses deep-link hash parameters of the form
 * `#viewer?mode=3d&model=docked_components&blowout=full_blowout&factor=0.75&preset=hero&board=terminal&sheet=...&designator=U1`.
 * Unknown or invalid values are ignored fail-closed.
 */
export function parseViewerHashParams(hash: string): ViewerHashParams {
  const cleaned = hash.replace(/^#/, "").trim();
  const qIndex = cleaned.indexOf("?");
  if (qIndex < 0) {
    return {};
  }
  const routePart = cleaned.slice(0, qIndex).trim().toLowerCase();
  if (routePart.length > 0 && routePart !== "viewer") {
    return {};
  }

  const search = new URLSearchParams(cleaned.slice(qIndex + 1));
  const out: {
    mode?: ViewerMode;
    model?: ViewerModelId;
    blowout?: BlowoutMode;
    factor?: number;
    showCables?: boolean;
    preset?: CameraPresetName;
    board?: SchematicBoardId;
    sheet?: string;
    designator?: string;
  } = {};

  const mode = search.get("mode")?.trim().toLowerCase();
  if (mode && VALID_MODES.has(mode)) {
    out.mode = mode as ViewerMode;
  }

  const model = search.get("model")?.trim().toLowerCase();
  if (model && VALID_MODEL_SET.has(model)) {
    out.model = model as ViewerModelId;
  }

  const blowout = search.get("blowout")?.trim().toLowerCase();
  if (blowout && VALID_BLOWOUT_SET.has(blowout)) {
    out.blowout = blowout as BlowoutMode;
  }

  const factorRaw = search.get("factor")?.trim();
  if (factorRaw !== undefined && factorRaw.length > 0) {
    const parsed = Number(factorRaw);
    if (Number.isFinite(parsed) && parsed >= 0 && parsed <= 1) {
      out.factor = parsed;
    }
  }

  const cablesRaw = search.get("cables")?.trim().toLowerCase();
  if (cablesRaw === "true" || cablesRaw === "1") {
    out.showCables = true;
  } else if (cablesRaw === "false" || cablesRaw === "0") {
    out.showCables = false;
  }

  const preset = search.get("preset")?.trim().toLowerCase();
  if (preset && VALID_PRESET_SET.has(preset)) {
    out.preset = preset as CameraPresetName;
  }

  const board = search.get("board")?.trim().toLowerCase();
  if (board === "terminal" || board === "pad") {
    out.board = board;
  }

  const sheet = search.get("sheet")?.trim();
  if (sheet && SHEET_ID_REGEX.test(sheet)) {
    out.sheet = sheet;
  }

  const designator = search.get("designator")?.trim().toUpperCase();
  if (designator && DESIGNATOR_REGEX.test(designator)) {
    out.designator = designator;
  }

  return out;
}

export function formatViewerHashParams(params: ViewerHashParams): string {
  const search = new URLSearchParams();
  if (params.mode) search.set("mode", params.mode);
  if (params.model) search.set("model", params.model);
  if (params.blowout) search.set("blowout", params.blowout);
  if (params.factor !== undefined && Number.isFinite(params.factor)) {
    search.set("factor", String(clampBlowoutFactor(params.factor)));
  }
  if (params.showCables !== undefined) search.set("cables", String(params.showCables));
  if (params.preset) search.set("preset", params.preset);
  if (params.board) search.set("board", params.board);
  if (params.sheet) search.set("sheet", params.sheet);
  if (params.designator) search.set("designator", params.designator);

  const query = search.toString();
  return query.length > 0 ? `#viewer?${query}` : "#viewer";
}

export function inferBoardForPart(part: PartRecord): SchematicBoardId | undefined {
  const idLower = part.id.toLowerCase();
  const subLower = part.subsystem.toLowerCase();
  if (idLower.startsWith("owo_pad") || subLower.includes("pad")) {
    return "pad";
  }
  if (idLower.startsWith("owo_terminal") || subLower.includes("terminal")) {
    return "terminal";
  }
  return undefined;
}

export function findPartIdsForDesignator(
  parts: readonly PartRecord[],
  designator: string,
  board?: SchematicBoardId,
): string[] {
  const target = designator.trim().toUpperCase();
  if (!target) {
    return [];
  }
  const matches = parts.filter((part) => part.designator?.toUpperCase() === target);
  if (board) {
    const scoped = matches.filter((part) => inferBoardForPart(part) === board);
    if (scoped.length > 0) {
      return scoped.map((part) => part.id);
    }
  }
  return matches.map((part) => part.id);
}

/**
 * Unified Hardware Viewer workspace mounting 3D CAD/Blowout (`HardwareViewerScene3D`)
 * and KiCad multi-sheet schematics (`SchematicViewer` + `SchematicControls`) with
 * `3d`, `schematic`, and `split` modes plus live bi-directional designator cross-probing.
 */
export class HardwareViewerShell {
  private readonly container: HTMLElement;
  private readonly doc: Document;
  private readonly assetBaseUrl: string;
  private readonly onError?: (error: unknown) => void;
  private readonly onStateChange?: (state: ViewerStateV1) => void;

  private readonly rootEl: HTMLElement;
  private readonly toolbarEl: HTMLElement;
  private readonly statusBannerEl: HTMLElement;
  private readonly modeButtons: HTMLButtonElement[] = [];
  private readonly modelSelectEl: HTMLSelectElement;
  private readonly blowoutSelectEl: HTMLSelectElement;
  private readonly factorRangeEl: HTMLInputElement;
  private readonly factorLabelEl: HTMLElement;
  private readonly cablesCheckboxEl: HTMLInputElement;
  private readonly presetSelectEl: HTMLSelectElement;
  private readonly canvasHostEl: HTMLElement;
  private readonly inspectorEl: HTMLElement;
  private readonly schematicControlsHostEl: HTMLElement;
  private readonly schematicViewportHostEl: HTMLElement;

  private readonly scene3D: ViewerScene3DLike;
  private readonly schematicViewer: ViewerSchematicLike;
  private readonly schematicControls: SchematicControls;
  private readonly agentBridge: ViewerAgentBridge;

  private mode: ViewerMode = "3d";
  private activeModelId: ViewerModelId = "docked_cad";
  private isCrossProbing = false;
  private disposed = false;
  private hudSnapshot: {
    readonly toolbar: boolean;
    readonly inspector: boolean;
    readonly schematicControls: boolean;
    readonly statusBanner: boolean;
  } | null = null;
  private readonly readyPromise: Promise<void>;

  public constructor(options: HardwareViewerShellOptions) {
    this.container = options.container;
    this.doc = options.doc ?? options.container.ownerDocument ?? globalThis.document;
    this.assetBaseUrl = (options.assetBaseUrl ?? "./assets/viewer").replace(/\/+$/, "");
    this.onError = options.onError;
    this.onStateChange = options.onStateChange;

    this.rootEl = this.doc.createElement("div");
    this.rootEl.setAttribute("class", "owo-viewer-shell");
    this.rootEl.setAttribute("data-mode", this.mode);

    const toolbarEl = this.doc.createElement("div");
    toolbarEl.setAttribute("class", "owo-viewer-toolbar");
    this.toolbarEl = toolbarEl;

    const modeGroup = this.doc.createElement("div");
    modeGroup.setAttribute("class", "owo-viewer-segmented");
    modeGroup.setAttribute("role", "group");
    modeGroup.setAttribute("aria-label", "Viewer layout mode");

    const modeDefs: readonly { readonly id: ViewerMode; readonly label: string }[] = [
      { id: "3d", label: "3D CAD" },
      { id: "schematic", label: "Schematic" },
      { id: "split", label: "Split" },
    ];
    for (const def of modeDefs) {
      const btn = this.doc.createElement("button") as HTMLButtonElement;
      btn.setAttribute("type", "button");
      btn.setAttribute("class", "owo-viewer-mode-btn");
      btn.setAttribute("data-viewer-mode", def.id);
      btn.setAttribute("aria-pressed", String(def.id === this.mode));
      btn.textContent = def.label;
      btn.addEventListener("click", () => this.setMode(def.id));
      this.modeButtons.push(btn);
      modeGroup.appendChild(btn);
    }

    const controlsGroup = this.doc.createElement("div");
    controlsGroup.setAttribute("class", "owo-viewer-toolbar-group");

    this.modelSelectEl = this.doc.createElement("select") as HTMLSelectElement;
    this.modelSelectEl.setAttribute("class", "owo-viewer-select");
    this.modelSelectEl.setAttribute("aria-label", "3D hardware model");
    for (const model of VALID_MODELS) {
      const opt = this.doc.createElement("option");
      opt.setAttribute("value", model.id);
      opt.textContent = model.label;
      this.modelSelectEl.appendChild(opt);
    }
    this.modelSelectEl.value = this.activeModelId;
    this.modelSelectEl.addEventListener("change", () => {
      const nextId = this.modelSelectEl.value as ViewerModelId;
      if (VALID_MODEL_SET.has(nextId)) {
        void this.loadModel(nextId);
      }
    });

    this.blowoutSelectEl = this.doc.createElement("select") as HTMLSelectElement;
    this.blowoutSelectEl.setAttribute("class", "owo-viewer-select");
    this.blowoutSelectEl.setAttribute("aria-label", "Blowout mode");
    for (const blowoutMode of BLOWOUT_MODES) {
      const opt = this.doc.createElement("option");
      opt.setAttribute("value", blowoutMode);
      opt.textContent = blowoutMode.replace(/_/g, " ");
      this.blowoutSelectEl.appendChild(opt);
    }
    this.blowoutSelectEl.value = "assembled";
    this.blowoutSelectEl.addEventListener("change", () => {
      const selectedMode = this.blowoutSelectEl.value as BlowoutMode;
      if (selectedMode === "assembled") {
        this.factorRangeEl.value = "0";
      } else if (Number(this.factorRangeEl.value) === 0) {
        this.factorRangeEl.value = "100";
      }
      this.applyBlowoutFromControls();
    });

    this.factorRangeEl = this.doc.createElement("input") as HTMLInputElement;
    this.factorRangeEl.setAttribute("type", "range");
    this.factorRangeEl.setAttribute("class", "owo-viewer-range");
    this.factorRangeEl.setAttribute("min", "0");
    this.factorRangeEl.setAttribute("max", "100");
    this.factorRangeEl.setAttribute("step", "1");
    this.factorRangeEl.setAttribute("aria-label", "Blowout factor");
    this.factorRangeEl.value = "0";
    this.factorRangeEl.addEventListener("input", () => this.applyBlowoutFromControls());

    this.factorLabelEl = this.doc.createElement("span");
    this.factorLabelEl.setAttribute("class", "owo-viewer-factor-label");
    this.factorLabelEl.textContent = "0%";

    const cablesWrap = this.doc.createElement("label");
    cablesWrap.setAttribute("class", "owo-viewer-checkbox");
    this.cablesCheckboxEl = this.doc.createElement("input") as HTMLInputElement;
    this.cablesCheckboxEl.setAttribute("type", "checkbox");
    this.cablesCheckboxEl.checked = false;
    this.cablesCheckboxEl.addEventListener("change", () => this.applyBlowoutFromControls());
    const cablesText = this.doc.createElement("span");
    cablesText.textContent = "Cables";
    cablesWrap.appendChild(this.cablesCheckboxEl);
    cablesWrap.appendChild(cablesText);

    this.presetSelectEl = this.doc.createElement("select") as HTMLSelectElement;
    this.presetSelectEl.setAttribute("class", "owo-viewer-select");
    this.presetSelectEl.setAttribute("aria-label", "Camera preset");
    for (const presetId of MANIFEST_CAMERA_PRESET_IDS) {
      const opt = this.doc.createElement("option");
      opt.setAttribute("value", presetId);
      opt.textContent = presetId.replace(/_/g, " ");
      this.presetSelectEl.appendChild(opt);
    }
    this.presetSelectEl.value = "hero";
    this.presetSelectEl.addEventListener("change", () => {
      const preset = this.presetSelectEl.value as CameraPresetName;
      if (VALID_PRESET_SET.has(preset)) {
        this.scene3D.cameraController.applyCameraState({ preset }, { instant: false });
        this.scene3D.renderDeterministicFrame();
        this.emitStateChange();
      }
    });

    const blowoutField = this.wrapField("Blowout", this.blowoutSelectEl);
    blowoutField.appendChild(this.factorRangeEl);
    blowoutField.appendChild(this.factorLabelEl);

    controlsGroup.appendChild(this.wrapField("Model", this.modelSelectEl));
    controlsGroup.appendChild(blowoutField);
    controlsGroup.appendChild(cablesWrap);
    controlsGroup.appendChild(this.wrapField("Camera", this.presetSelectEl));

    toolbarEl.appendChild(modeGroup);
    toolbarEl.appendChild(controlsGroup);

    this.statusBannerEl = this.doc.createElement("div");
    this.statusBannerEl.setAttribute("class", "owo-viewer-status");
    this.statusBannerEl.hidden = true;

    const workspaceEl = this.doc.createElement("div");
    workspaceEl.setAttribute("class", "owo-viewer-workspace");

    const pane3d = this.doc.createElement("section");
    pane3d.setAttribute("class", "owo-viewer-pane owo-viewer-pane--3d");
    pane3d.setAttribute("aria-label", "3D Hardware CAD Viewport");

    const body3d = this.doc.createElement("div");
    body3d.setAttribute("class", "owo-viewer-3d-body");

    this.canvasHostEl = this.doc.createElement("div");
    this.canvasHostEl.setAttribute("class", "owo-viewer-canvas-host");
    this.canvasHostEl.addEventListener("click", (ev: Event) => {
      const mouse = ev as MouseEvent;
      if (typeof this.scene3D.handlePointerClick === "function") {
        this.scene3D.handlePointerClick(mouse.clientX, mouse.clientY, mouse.shiftKey === true);
      }
    });

    this.inspectorEl = this.doc.createElement("aside");
    this.inspectorEl.setAttribute("class", "owo-viewer-inspector");
    this.inspectorEl.setAttribute("aria-label", "Selected part inspector");

    body3d.appendChild(this.canvasHostEl);
    body3d.appendChild(this.inspectorEl);
    pane3d.appendChild(body3d);

    const paneSchematic = this.doc.createElement("section");
    paneSchematic.setAttribute("class", "owo-viewer-pane owo-viewer-pane--schematic");
    paneSchematic.setAttribute("aria-label", "KiCad Schematic Viewer");

    this.schematicControlsHostEl = this.doc.createElement("div");
    this.schematicControlsHostEl.setAttribute("class", "owo-viewer-schematic-controls");
    this.schematicViewportHostEl = this.doc.createElement("div");
    this.schematicViewportHostEl.setAttribute("class", "owo-viewer-schematic-viewport");

    paneSchematic.appendChild(this.schematicControlsHostEl);
    paneSchematic.appendChild(this.schematicViewportHostEl);

    workspaceEl.appendChild(pane3d);
    workspaceEl.appendChild(paneSchematic);

    this.rootEl.appendChild(toolbarEl);
    this.rootEl.appendChild(this.statusBannerEl);
    this.rootEl.appendChild(workspaceEl);
    this.container.replaceChildren(this.rootEl);

    this.scene3D = options.createScene3D
      ? options.createScene3D({
          container: this.canvasHostEl,
          assetBaseUrl: this.assetBaseUrl,
          fetchFn: options.fetchFn,
          onSelectionChange: (event) => this.handle3dSelectionChange(event),
        })
      : new HardwareViewerScene3D({
          container: this.canvasHostEl,
          assetBaseUrl: this.assetBaseUrl,
          fetchFn: options.fetchFn,
          onSelectionChange: (event) => this.handle3dSelectionChange(event),
        });

    this.schematicViewer = options.createSchematicViewer
      ? options.createSchematicViewer({
          container: this.schematicViewportHostEl,
          baseUrl: `${this.assetBaseUrl}/schematics`,
          doc: this.doc,
          fetchFn: options.fetchFn,
          onStateChange: (state) => {
            this.schematicControls?.syncFromState(state);
            this.emitStateChange();
          },
          onDesignatorClick: (entry, board) => this.handleSchematicDesignatorClick(entry, board),
        })
      : new SchematicViewer({
          container: this.schematicViewportHostEl,
          baseUrl: `${this.assetBaseUrl}/schematics`,
          doc: this.doc,
          fetchFn: options.fetchFn,
          onStateChange: (state) => {
            this.schematicControls?.syncFromState(state);
            this.emitStateChange();
          },
          onDesignatorClick: (entry, board) => this.handleSchematicDesignatorClick(entry, board),
        });

    this.schematicControls = new SchematicControls({
      container: this.schematicControlsHostEl,
      viewer: this.schematicViewer as unknown as SchematicViewer,
      doc: this.doc,
      onError: (err) => this.reportError(err),
    });

    this.scene3D.partInspector.renderInspectorPanel(this.inspectorEl, null);
    this.agentBridge = new ViewerAgentBridge({
      host: {
        ready: () => this.ready(),
        getMode: () => this.getMode(),
        getViewerState: () => this.getViewerState(),
        applyFullViewerState: (next) => this.applyFullViewerState(next),
        setHudHidden: (hidden) => this.setHudHidden(hidden),
        capture3dPngDataUrl: () => this.capture3dPngDataUrl(),
        exportSchematicPngDataUrl: (opts) => this.exportSchematicPngDataUrl(opts),
      },
      ...options.agentBridge,
    });
    this.readyPromise = this.initialize(options.initialParams);
  }

  public getAgentBridge(): ViewerAgentBridge {
    return this.agentBridge;
  }

  public setHudHidden(hidden: boolean): void {
    if (hidden) {
      if (!this.hudSnapshot) {
        this.hudSnapshot = {
          toolbar: Boolean(this.toolbarEl.hidden),
          inspector: Boolean(this.inspectorEl.hidden),
          schematicControls: Boolean(this.schematicControlsHostEl.hidden),
          statusBanner: Boolean(this.statusBannerEl.hidden),
        };
      }
      this.toolbarEl.hidden = true;
      this.inspectorEl.hidden = true;
      this.schematicControlsHostEl.hidden = true;
      this.statusBannerEl.hidden = true;
    } else if (this.hudSnapshot) {
      this.toolbarEl.hidden = this.hudSnapshot.toolbar;
      this.inspectorEl.hidden = this.hudSnapshot.inspector;
      this.schematicControlsHostEl.hidden = this.hudSnapshot.schematicControls;
      this.statusBannerEl.hidden = this.hudSnapshot.statusBanner;
      this.hudSnapshot = null;
    }
  }

  public capture3dPngDataUrl(): string {
    this.scene3D.renderDeterministicFrame();
    if (typeof this.scene3D.captureDataUrl !== "function") {
      throw new Error("3D scene does not support PNG capture in this environment");
    }
    return this.scene3D.captureDataUrl("image/png");
  }

  public async exportSchematicPngDataUrl(options?: SchematicExportPngOptions): Promise<string> {
    if (typeof this.schematicViewer.exportPngDataUrl !== "function") {
      throw new Error("Schematic viewer does not support PNG export in this environment");
    }
    return this.schematicViewer.exportPngDataUrl(options);
  }

  public async applyFullViewerState(nextState: ViewerStateV1): Promise<ViewerStateV1> {
    const validated = validateViewerStateV1(nextState);
    if (this.disposed) {
      return this.getViewerState();
    }

    this.mode = validated.mode;
    this.rootEl.setAttribute("data-mode", validated.mode);
    for (const btn of this.modeButtons) {
      btn.setAttribute("aria-pressed", String(btn.getAttribute("data-viewer-mode") === validated.mode));
    }

    const targetModelId = resolveModelIdFromState(validated.model);
    if (targetModelId !== this.activeModelId) {
      await this.loadModel(targetModelId);
    }

    this.syncBlowoutControls(validated.blowout);
    if ("preset" in validated.camera && VALID_PRESET_SET.has(validated.camera.preset)) {
      this.presetSelectEl.value = validated.camera.preset;
    }

    this.isCrossProbing = true;
    try {
      await this.scene3D.applyViewerState(validated, { instant: true });
      this.scene3D.partInspector.renderInspectorPanel(
        this.inspectorEl,
        validated.selection.selected[0] ?? null,
      );

      if (typeof this.schematicViewer.setSchematic === "function") {
        const nextSchem = await this.schematicViewer.setSchematic(validated.schematic);
        this.schematicControls.syncFromState(nextSchem);
      } else {
        await this.schematicViewer.setBoard(validated.schematic.board);
        await this.schematicViewer.setSheet(validated.schematic.sheet);
        this.schematicViewer.setZoom(validated.schematic.zoom);
        this.schematicViewer.setPan?.(validated.schematic.pan.x, validated.schematic.pan.y);
        this.schematicViewer.highlightDesignators(validated.schematic.highlight_designators);
        this.schematicControls.syncFromState(this.schematicViewer.getViewportState());
      }
    } finally {
      this.isCrossProbing = false;
    }

    if (this.mode !== "schematic") {
      this.scene3D.renderDeterministicFrame();
    }
    this.emitStateChange();
    return this.getViewerState();
  }

  public ready(): Promise<void> {
    return this.readyPromise;
  }

  public getMode(): ViewerMode {
    return this.mode;
  }

  public setMode(mode: ViewerMode): void {
    if (!VALID_MODES.has(mode)) {
      return;
    }
    this.mode = mode;
    this.rootEl.setAttribute("data-mode", mode);
    for (const btn of this.modeButtons) {
      btn.setAttribute("aria-pressed", String(btn.getAttribute("data-viewer-mode") === mode));
    }
    if (mode !== "schematic") {
      this.scene3D.renderDeterministicFrame();
    }
    this.emitStateChange();
  }

  public getViewerState(): ViewerStateV1 {
    const base = this.scene3D.getViewerState();
    const schematic = this.schematicViewer.getViewportState();
    return {
      ...base,
      mode: this.mode,
      model: mapViewerModelToState(this.activeModelId),
      schematic,
    };
  }

  public async loadModel(modelId: ViewerModelId): Promise<void> {
    if (!VALID_MODEL_SET.has(modelId) || this.disposed) {
      return;
    }
    try {
      this.clearError();
      await this.scene3D.loadModel(modelId);
      this.activeModelId = modelId;
      this.modelSelectEl.value = modelId;
      this.scene3D.partInspector.renderInspectorPanel(this.inspectorEl);
      owoLog("debug", "hardware.viewer", "viewer.model_loaded", { model_id: modelId });
      this.emitStateChange();
    } catch (error) {
      this.reportError(error);
    }
  }

  public async applyHashParams(params: ViewerHashParams): Promise<void> {
    if (this.disposed) {
      return;
    }
    if (params.mode) {
      this.setMode(params.mode);
    }
    if (params.model && params.model !== this.activeModelId) {
      await this.loadModel(params.model);
    }
    if (
      params.blowout !== undefined ||
      params.factor !== undefined ||
      params.showCables !== undefined
    ) {
      const current = this.scene3D.blowoutController.getState();
      const nextBlowout: ViewerBlowoutState = {
        mode: params.blowout ?? current.mode,
        factor:
          params.factor !== undefined
            ? clampBlowoutFactor(params.factor)
            : params.blowout === "assembled"
              ? 0.0
              : params.blowout && current.factor === 0
                ? 1.0
                : current.factor,
        show_cables: params.showCables ?? current.show_cables,
      };
      this.syncBlowoutControls(nextBlowout);
      await this.applyBlowoutState(nextBlowout);
    }
    if (params.preset) {
      this.presetSelectEl.value = params.preset;
      this.scene3D.cameraController.applyCameraState({ preset: params.preset }, { instant: true });
      this.scene3D.renderDeterministicFrame();
    }
    if (params.designator) {
      try {
        const nextSchem = await this.schematicViewer.focusDesignator(
          params.designator,
          params.board,
        );
        this.schematicControls.syncFromState(nextSchem);
      } catch (error) {
        this.reportError(error);
      }
    } else if (params.board || params.sheet) {
      try {
        if (params.board) {
          const next = await this.schematicViewer.setBoard(params.board);
          this.schematicControls.syncFromState(next);
        }
        if (params.sheet) {
          const next = await this.schematicViewer.setSheet(params.sheet);
          this.schematicControls.syncFromState(next);
        }
      } catch (error) {
        this.reportError(error);
      }
    }
    this.emitStateChange();
  }

  public dispose(): void {
    if (this.disposed) {
      return;
    }
    this.disposed = true;
    this.agentBridge.dispose();
    this.schematicControls.destroy();
    this.schematicViewer.destroy();
    this.scene3D.dispose();
    this.container.replaceChildren();
  }

  private async initialize(initialParams?: ViewerHashParams): Promise<void> {
    try {
      await Promise.all([
        this.scene3D.loadManifests(),
        this.schematicViewer.loadManifest(),
      ]);
      if (this.disposed) {
        return;
      }
      const initialModel = initialParams?.model ?? this.activeModelId;
      await this.loadModel(initialModel);
      this.schematicControls.syncFromState(this.schematicViewer.getViewportState());
      if (initialParams) {
        await this.applyHashParams({ ...initialParams, model: undefined });
      }
    } catch (error) {
      this.reportError(error);
    }
  }

  private wrapField(label: string, control: HTMLElement): HTMLElement {
    const wrapper = this.doc.createElement("label");
    wrapper.setAttribute("class", "owo-viewer-field");
    const span = this.doc.createElement("span");
    span.textContent = label;
    wrapper.appendChild(span);
    wrapper.appendChild(control);
    return wrapper;
  }

  private applyBlowoutFromControls(): void {
    const mode = VALID_BLOWOUT_SET.has(this.blowoutSelectEl.value)
      ? (this.blowoutSelectEl.value as BlowoutMode)
      : "assembled";
    const factor = clampBlowoutFactor(Number(this.factorRangeEl.value) / 100);
    const next: ViewerBlowoutState = {
      mode,
      factor,
      show_cables: this.cablesCheckboxEl.checked,
    };
    this.factorLabelEl.textContent = `${Math.round(factor * 100)}%`;
    void this.applyBlowoutState(next);
  }

  private async applyBlowoutState(next: ViewerBlowoutState): Promise<void> {
    try {
      const current = this.getViewerState();
      await this.scene3D.applyViewerState(
        {
          ...current,
          blowout: next,
        },
        { instant: true },
      );
      this.emitStateChange();
    } catch (error) {
      this.reportError(error);
    }
  }

  private syncBlowoutControls(state: ViewerBlowoutState): void {
    this.blowoutSelectEl.value = state.mode;
    const pct = Math.round(clampBlowoutFactor(state.factor) * 100);
    this.factorRangeEl.value = String(pct);
    this.factorLabelEl.textContent = `${pct}%`;
    this.cablesCheckboxEl.checked = state.show_cables;
  }

  private handle3dSelectionChange(event: PartSelectionEvent): void {
    this.scene3D.partInspector.renderInspectorPanel(
      this.inspectorEl,
      event.primaryPart?.id ?? null,
    );
    if (this.isCrossProbing || event.designators.length === 0) {
      this.emitStateChange();
      return;
    }

    const primaryDesignator = event.designators[0];
    if (!primaryDesignator) {
      return;
    }
    const inferredBoard = event.primaryPart ? inferBoardForPart(event.primaryPart) : undefined;
    void this.schematicViewer
      .focusDesignator(primaryDesignator, inferredBoard)
      .then((nextState) => {
        if (event.designators.length > 1) {
          this.schematicViewer.highlightDesignators(event.designators);
        }
        this.schematicControls.syncFromState(nextState);
        this.emitStateChange();
      })
      .catch(() => {
        // Part may be a mechanical enclosure node absent from KiCad schematics; ignore cleanly.
      });
  }

  private handleSchematicDesignatorClick(
    entry: SchematicDesignatorEntry,
    board: SchematicBoardId,
  ): void {
    if (this.isCrossProbing) {
      return;
    }
    const partIds = findPartIdsForDesignator(
      this.scene3D.partInspector.getAllParts(),
      entry.designator,
      board,
    );
    if (partIds.length === 0) {
      return;
    }
    this.isCrossProbing = true;
    try {
      const current = this.scene3D.partInspector.getSelectionState();
      this.scene3D.partInspector.setSelectionState({
        ...current,
        selected: partIds,
      });
      this.scene3D.partInspector.renderInspectorPanel(this.inspectorEl, partIds[0] ?? null);
      this.scene3D.renderDeterministicFrame();
      this.emitStateChange();
    } finally {
      this.isCrossProbing = false;
    }
  }

  private emitStateChange(): void {
    if (!this.disposed && this.onStateChange) {
      this.onStateChange(this.getViewerState());
    }
  }

  private reportError(error: unknown): void {
    const message = error instanceof Error ? error.message : String(error);
    owoLog("error", "hardware.viewer", "viewer.error", { message });
    this.statusBannerEl.textContent = message;
    this.statusBannerEl.hidden = false;
    this.onError?.(error);
  }

  private clearError(): void {
    this.statusBannerEl.textContent = "";
    this.statusBannerEl.hidden = true;
  }
}

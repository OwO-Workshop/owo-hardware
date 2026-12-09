export type SchematicBoardId = "terminal" | "pad";
export type SchematicThemeAppearance = "dark" | "light";

export interface SchematicPan {
  readonly x: number;
  readonly y: number;
}

export interface SchematicViewportState {
  readonly board: SchematicBoardId;
  readonly sheet: string;
  readonly zoom: number;
  readonly pan: SchematicPan;
  readonly highlight_designators: readonly string[];
}

export interface SchematicViewBox {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
}

export interface SchematicSheetMetadata {
  readonly id: string;
  readonly title: string;
  readonly page: number;
  readonly svg: string;
  readonly source?: string;
  readonly sha256?: string;
  readonly sizeBytes?: number;
  readonly viewBox: SchematicViewBox;
  readonly designators: readonly string[];
}

export interface SchematicDesignatorEntry {
  readonly designator: string;
  readonly value: string;
  readonly mpn: string;
  readonly manufacturer: string;
  readonly footprint: string;
  readonly x: number;
  readonly y: number;
  readonly rotation: number;
  readonly inBom: boolean;
  readonly dnp: boolean;
  readonly sheet: string;
  readonly page: number;
}

export interface SchematicBoardManifest {
  readonly sheets: readonly SchematicSheetMetadata[];
  readonly designators: readonly SchematicDesignatorEntry[];
}

export interface SchematicsManifest {
  readonly schemaVersion: 1;
  readonly generator?: string;
  readonly boards: Record<SchematicBoardId, SchematicBoardManifest>;
}

export interface SchematicSearchResult {
  readonly board: SchematicBoardId;
  readonly entry: SchematicDesignatorEntry;
  readonly matchedField: "designator" | "value" | "mpn" | "manufacturer" | "footprint";
}

export interface SchematicParsedElementLike {
  readonly localName?: string;
  readonly tagName?: string;
  readonly children?: ArrayLike<SchematicParsedElementLike>;
  readonly textContent?: string | null;
  getAttribute?(name: string): string | null;
  getAttributeNames?(): string[];
}

export interface SchematicDomParserLike {
  parseFromString(
    input: string,
    mimeType: "image/svg+xml",
  ): { readonly documentElement: SchematicParsedElementLike | null };
}

export interface SchematicExportPngOptions {
  readonly width?: number;
  readonly height?: number;
  readonly rasterize?: (svgMarkup: string, width: number, height: number) => Promise<string>;
}

export interface SchematicViewerOptions {
  readonly container: HTMLElement;
  readonly baseUrl?: string;
  readonly manifest?: SchematicsManifest;
  readonly fetchFn?: typeof fetch;
  readonly domParser?: SchematicDomParserLike;
  readonly doc?: Document;
  readonly themeAppearance?: SchematicThemeAppearance;
  readonly onStateChange?: (state: SchematicViewportState) => void;
  readonly onDesignatorClick?: (entry: SchematicDesignatorEntry, board: SchematicBoardId) => void;
}

export const SCHEMATIC_MIN_ZOOM = 0.1;
export const SCHEMATIC_MAX_ZOOM = 20.0;
export const SCHEMATIC_MIN_PAN = -10000.0;
export const SCHEMATIC_MAX_PAN = 10000.0;
export const SCHEMATIC_MAX_HIGHLIGHTS = 128;

const SVG_NS = "http://www.w3.org/2000/svg";
const SHEET_ID_PATTERN = /^[a-z0-9][a-z0-9_-]{0,63}$/;
const DESIGNATOR_PATTERN = /^[A-Z]{1,6}[0-9]{1,5}[A-Z]?$/;
const SAFE_RELATIVE_SVG_PATTERN = /^[a-zA-Z0-9][a-zA-Z0-9._/-]*\.svg$/;

const FORBIDDEN_SVG_TAGS = new Set([
  "script",
  "foreignobject",
  "iframe",
  "object",
  "embed",
  "applet",
  "meta",
  "link",
  "base",
]);

const ALLOWED_XMLNS_URIS = new Set([
  "http://www.w3.org/2000/svg",
  "http://www.w3.org/1999/xlink",
  "http://www.w3.org/XML/1998/namespace",
  "http://www.w3.org/2000/xmlns/",
]);

const DANGEROUS_URI_PATTERN = /(?:javascript|vbscript|data)\s*:/i;
const EXTERNAL_URL_PATTERN = /(?:https?:\/\/|(?<![:\w])\/\/)/i;
const RAW_FORBIDDEN_TAG_PATTERN =
  /<\s*(?:[a-z0-9_-]+:)?(?:script|foreignobject|iframe|object|embed|applet)\b/i;
const RAW_EVENT_HANDLER_PATTERN = /\s+on[a-z]+\s*=/i;
const RAW_DOCTYPE_OR_ENTITY_PATTERN = /<!\s*(?:DOCTYPE|ENTITY)\b/i;

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

function assertFiniteNumber(value: number, label: string): void {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new RangeError(`${label} must be a finite number`);
  }
}

function assertSafeRelativeSvgPath(svgPath: string): void {
  if (
    typeof svgPath !== "string" ||
    svgPath.length === 0 ||
    svgPath.includes("..") ||
    svgPath.includes("\0") ||
    svgPath.startsWith("/") ||
    EXTERNAL_URL_PATTERN.test(svgPath) ||
    DANGEROUS_URI_PATTERN.test(svgPath) ||
    !SAFE_RELATIVE_SVG_PATTERN.test(svgPath)
  ) {
    throw new Error(`Unsafe schematic SVG path in manifest: "${String(svgPath)}"`);
  }
}

function assertSafeBaseUrl(baseUrl: string): string {
  const trimmed = baseUrl.trim().replace(/\/+$/, "");
  if (
    trimmed.length === 0 ||
    trimmed.includes("\0") ||
    trimmed.includes("..") ||
    DANGEROUS_URI_PATTERN.test(trimmed) ||
    EXTERNAL_URL_PATTERN.test(trimmed)
  ) {
    throw new Error(`Unsafe schematic baseUrl (must be same-origin relative path): "${baseUrl}"`);
  }
  return trimmed;
}

function getElementLocalName(el: SchematicParsedElementLike): string {
  if (typeof el.localName === "string" && el.localName.length > 0) {
    return el.localName.toLowerCase();
  }
  const raw = typeof el.tagName === "string" ? el.tagName : "";
  const colonIdx = raw.indexOf(":");
  return (colonIdx >= 0 ? raw.slice(colonIdx + 1) : raw).toLowerCase();
}

function validateSvgElementTree(node: SchematicParsedElementLike): void {
  const localName = getElementLocalName(node);
  if (localName === "parsererror") {
    throw new Error("Invalid SVG XML: parser error");
  }
  if (FORBIDDEN_SVG_TAGS.has(localName)) {
    throw new Error(`CSP violation: forbidden <${localName}> element in SVG`);
  }

  const attrNames = typeof node.getAttributeNames === "function" ? node.getAttributeNames() : [];
  for (const attrName of attrNames) {
    const lowerAttr = attrName.toLowerCase();
    const rawValue = typeof node.getAttribute === "function" ? (node.getAttribute(attrName) ?? "") : "";
    const trimmedValue = rawValue.trim();

    if (lowerAttr.startsWith("on")) {
      throw new Error(`CSP violation: forbidden event handler attribute "${attrName}" in SVG`);
    }

    if (lowerAttr === "xmlns" || lowerAttr.startsWith("xmlns:")) {
      if (!ALLOWED_XMLNS_URIS.has(trimmedValue)) {
        throw new Error(`CSP violation: disallowed XML namespace "${trimmedValue}" on "${attrName}"`);
      }
      continue;
    }

    if (DANGEROUS_URI_PATTERN.test(trimmedValue)) {
      throw new Error(`CSP violation: forbidden URI scheme in attribute "${attrName}"`);
    }
    if (EXTERNAL_URL_PATTERN.test(trimmedValue)) {
      throw new Error(`CSP violation: external URL not allowed in attribute "${attrName}"`);
    }
  }

  if (localName === "style") {
    const cssText = node.textContent ?? "";
    if (/@import/i.test(cssText) || DANGEROUS_URI_PATTERN.test(cssText) || EXTERNAL_URL_PATTERN.test(cssText)) {
      throw new Error("CSP violation: unsafe CSS rule inside SVG <style>");
    }
  }

  const children = node.children;
  if (children) {
    for (let i = 0; i < children.length; i += 1) {
      const child = children[i];
      if (child) {
        validateSvgElementTree(child);
      }
    }
  }
}

/**
 * Strictly validates raw KiCad SVG markup against OwO CSP rules and parses it
 * safely via DOMParser (zero unsafe HTML string injection).
 */
export function validateAndParseSvg(
  svgText: string,
  domParser?: SchematicDomParserLike,
): SchematicParsedElementLike {
  if (typeof svgText !== "string" || svgText.trim().length === 0) {
    throw new Error("SVG input must be a non-empty string");
  }
  if (RAW_DOCTYPE_OR_ENTITY_PATTERN.test(svgText)) {
    throw new Error("CSP violation: DOCTYPE/ENTITY declarations are not allowed in SVG markup");
  }
  if (RAW_FORBIDDEN_TAG_PATTERN.test(svgText)) {
    throw new Error("CSP violation: forbidden active tag detected in SVG markup");
  }
  if (RAW_EVENT_HANDLER_PATTERN.test(svgText)) {
    throw new Error("CSP violation: inline event handler attribute detected in SVG markup");
  }
  if (DANGEROUS_URI_PATTERN.test(svgText)) {
    throw new Error("CSP violation: forbidden javascript:/vbscript:/data: URI detected in SVG markup");
  }

  const parser =
    domParser ??
    (typeof globalThis.DOMParser === "function"
      ? (new globalThis.DOMParser() as unknown as SchematicDomParserLike)
      : null);

  if (!parser) {
    throw new Error("DOMParser is not available in this environment");
  }

  const parsedDoc = parser.parseFromString(svgText, "image/svg+xml");
  const root = parsedDoc.documentElement;
  if (!root || getElementLocalName(root) !== "svg") {
    throw new Error("Invalid SVG input: root element must be <svg>");
  }

  validateSvgElementTree(root);
  return root;
}

export function validateSchematicsManifest(raw: unknown): SchematicsManifest {
  if (!raw || typeof raw !== "object") {
    throw new Error("Invalid schematics manifest: expected JSON object");
  }
  const obj = raw as Record<string, unknown>;
  if (obj.schemaVersion !== 1) {
    throw new Error(`Unsupported schematics manifest schemaVersion: ${String(obj.schemaVersion)}`);
  }
  const boards = obj.boards as Record<string, unknown> | undefined;
  if (!boards || typeof boards !== "object") {
    throw new Error("Invalid schematics manifest: missing boards map");
  }

  for (const boardId of ["terminal", "pad"] as const) {
    const board = boards[boardId] as Record<string, unknown> | undefined;
    if (!board || typeof board !== "object" || !Array.isArray(board.sheets) || board.sheets.length === 0) {
      throw new Error(`Invalid schematics manifest: board "${boardId}" must define at least one sheet`);
    }
    if (!Array.isArray(board.designators)) {
      throw new Error(`Invalid schematics manifest: board "${boardId}" must define a designators array`);
    }
    for (const sheet of board.sheets as Record<string, unknown>[]) {
      if (typeof sheet.id !== "string" || !SHEET_ID_PATTERN.test(sheet.id)) {
        throw new Error(`Invalid sheet id in manifest: "${String(sheet.id)}"`);
      }
      assertSafeRelativeSvgPath(sheet.svg as string);
      const vb = sheet.viewBox as Record<string, unknown> | undefined;
      if (
        !vb ||
        typeof vb.width !== "number" ||
        typeof vb.height !== "number" ||
        !Number.isFinite(vb.width) ||
        !Number.isFinite(vb.height) ||
        vb.width <= 0 ||
        vb.height <= 0
      ) {
        throw new Error(`Invalid viewBox for sheet "${sheet.id}"`);
      }
    }
  }

  return raw as SchematicsManifest;
}

function normalizeHighlightDesignators(designators: readonly string[]): string[] {
  const seen = new Set<string>();
  const normalized: string[] = [];
  for (const raw of designators) {
    if (typeof raw !== "string") continue;
    const upper = raw.trim().toUpperCase();
    if (!DESIGNATOR_PATTERN.test(upper) || seen.has(upper)) {
      continue;
    }
    seen.add(upper);
    normalized.push(upper);
    if (normalized.length >= SCHEMATIC_MAX_HIGHLIGHTS) {
      break;
    }
  }
  return normalized;
}

export class SchematicViewer {
  private readonly container: HTMLElement;
  private readonly doc: Document;
  private readonly baseUrl: string;
  private readonly fetchFn: typeof fetch;
  private readonly domParser?: SchematicDomParserLike;
  private readonly onStateChange?: (state: SchematicViewportState) => void;
  private readonly onDesignatorClick?: (entry: SchematicDesignatorEntry, board: SchematicBoardId) => void;

  private readonly viewportEl: HTMLElement;
  private readonly stageEl: HTMLElement;
  private readonly svgHostEl: HTMLElement;
  private readonly overlayEl: SVGSVGElement;

  private manifest: SchematicsManifest | null = null;
  private readonly svgTextCache = new Map<string, string>();
  private currentSvgMarkup = "";
  private activeSheetMeta: SchematicSheetMetadata | null = null;
  private loadGeneration = 0;
  private themeAppearance: SchematicThemeAppearance;

  private state: SchematicViewportState = {
    board: "terminal",
    sheet: "sheet-1-power-usb-hub",
    zoom: 1.0,
    pan: { x: 0, y: 0 },
    highlight_designators: [],
  };

  private readonly activePointers = new Map<number, { x: number; y: number }>();
  private dragPointerId: number | null = null;
  private lastPinchDistance: number | null = null;
  private readonly boundWheel: (event: WheelEvent) => void;
  private readonly boundPointerDown: (event: PointerEvent) => void;
  private readonly boundPointerMove: (event: PointerEvent) => void;
  private readonly boundPointerUp: (event: PointerEvent) => void;

  constructor(options: SchematicViewerOptions) {
    this.container = options.container;
    this.doc = options.doc ?? options.container.ownerDocument ?? globalThis.document;
    this.baseUrl = assertSafeBaseUrl(options.baseUrl ?? "/viewer-assets/schematics");
    this.fetchFn = options.fetchFn ?? globalThis.fetch.bind(globalThis);
    this.domParser = options.domParser;
    this.themeAppearance = options.themeAppearance ?? "dark";
    this.onStateChange = options.onStateChange;
    this.onDesignatorClick = options.onDesignatorClick;

    this.viewportEl = this.doc.createElement("div");
    this.viewportEl.setAttribute("class", "owo-schematic-viewport");
    this.viewportEl.style.position = "relative";
    this.viewportEl.style.overflow = "hidden";
    this.viewportEl.style.width = "100%";
    this.viewportEl.style.height = "100%";
    this.viewportEl.style.touchAction = "none";
    this.viewportEl.style.cursor = "grab";

    this.stageEl = this.doc.createElement("div");
    this.stageEl.setAttribute("class", "owo-schematic-stage");
    this.stageEl.style.position = "relative";
    this.stageEl.style.transformOrigin = "0 0";

    this.svgHostEl = this.doc.createElement("div");
    this.svgHostEl.setAttribute("class", "owo-schematic-svg-host");

    this.overlayEl = this.doc.createElementNS(SVG_NS, "svg") as unknown as SVGSVGElement;
    this.overlayEl.setAttribute("class", "owo-schematic-overlay");
    this.overlayEl.style.position = "absolute";
    this.overlayEl.style.inset = "0";
    this.overlayEl.style.width = "100%";
    this.overlayEl.style.height = "100%";
    this.overlayEl.style.pointerEvents = "none";

    this.stageEl.appendChild(this.svgHostEl);
    this.stageEl.appendChild(this.overlayEl as unknown as Node);
    this.viewportEl.appendChild(this.stageEl);
    this.container.replaceChildren(this.viewportEl);

    this.setThemeAppearance(this.themeAppearance);

    this.boundWheel = (event) => this.handleWheel(event);
    this.boundPointerDown = (event) => this.handlePointerDown(event);
    this.boundPointerMove = (event) => this.handlePointerMove(event);
    this.boundPointerUp = (event) => this.handlePointerUp(event);

    this.viewportEl.addEventListener("wheel", this.boundWheel as EventListener);
    this.viewportEl.addEventListener("pointerdown", this.boundPointerDown as EventListener);
    this.viewportEl.addEventListener("pointermove", this.boundPointerMove as EventListener);
    this.viewportEl.addEventListener("pointerup", this.boundPointerUp as EventListener);
    this.viewportEl.addEventListener("pointercancel", this.boundPointerUp as EventListener);

    if (options.manifest) {
      this.manifest = validateSchematicsManifest(options.manifest);
      const firstSheet = this.manifest.boards.terminal.sheets[0];
      if (firstSheet) {
        this.state = { ...this.state, sheet: firstSheet.id };
        this.activeSheetMeta = firstSheet;
      }
    }
  }

  getManifest(): SchematicsManifest | null {
    return this.manifest;
  }

  getSheets(board: SchematicBoardId = this.state.board): readonly SchematicSheetMetadata[] {
    return this.manifest?.boards[board].sheets ?? [];
  }

  getViewportState(): SchematicViewportState {
    return {
      board: this.state.board,
      sheet: this.state.sheet,
      zoom: this.state.zoom,
      pan: { x: this.state.pan.x, y: this.state.pan.y },
      highlight_designators: [...this.state.highlight_designators],
    };
  }

  setThemeAppearance(appearance: SchematicThemeAppearance): void {
    this.themeAppearance = appearance;
    this.container.setAttribute("data-theme-appearance", appearance);
    this.viewportEl.style.background =
      appearance === "light"
        ? "var(--owo-bg-surface, #f5f4ef)"
        : "var(--surface-recessed, #121417)";
  }

  async loadManifest(manifestOrUrl?: SchematicsManifest | string): Promise<SchematicsManifest> {
    if (manifestOrUrl && typeof manifestOrUrl === "object") {
      this.manifest = validateSchematicsManifest(manifestOrUrl);
    } else {
      const targetUrl =
        typeof manifestOrUrl === "string"
          ? assertSafeBaseUrl(manifestOrUrl)
          : `${this.baseUrl}/schematics-manifest.json`;
      const response = await this.fetchFn(targetUrl);
      if (!response.ok) {
        throw new Error(`Failed to fetch schematics manifest (${response.status} ${response.statusText})`);
      }
      const parsed: unknown = await response.json();
      this.manifest = validateSchematicsManifest(parsed);
    }

    const initialSheet = this.manifest.boards[this.state.board].sheets[0];
    if (!initialSheet) {
      throw new Error(`No sheets found for board "${this.state.board}"`);
    }
    await this.setSheet(initialSheet.id);
    return this.manifest;
  }

  async setBoard(board: SchematicBoardId): Promise<SchematicViewportState> {
    if (board !== "terminal" && board !== "pad") {
      throw new Error(`Unknown schematic board: "${String(board)}"`);
    }
    const manifest = this.requireManifest();
    const firstSheet = manifest.boards[board].sheets[0];
    if (!firstSheet) {
      throw new Error(`Board "${board}" has no schematic sheets`);
    }
    const nextState: SchematicViewportState = {
      ...this.state,
      board,
      sheet: firstSheet.id,
      highlight_designators: [],
    };
    const applied = await this.loadAndRenderSheet(board, firstSheet, nextState);
    if (applied) {
      this.emitStateChange();
    }
    return this.getViewportState();
  }

  async setSheet(sheetId: string): Promise<SchematicViewportState> {
    const manifest = this.requireManifest();
    const boardManifest = manifest.boards[this.state.board];
    const sheetMeta = boardManifest.sheets.find((s) => s.id === sheetId);
    if (!sheetMeta) {
      throw new Error(`Unknown schematic sheet "${sheetId}" for board "${this.state.board}"`);
    }
    const nextState: SchematicViewportState = { ...this.state, sheet: sheetMeta.id };
    const applied = await this.loadAndRenderSheet(this.state.board, sheetMeta, nextState);
    if (applied) {
      this.emitStateChange();
    }
    return this.getViewportState();
  }

  setZoom(zoom: number, anchor?: { readonly x: number; readonly y: number }): SchematicViewportState {
    assertFiniteNumber(zoom, "zoom");
    const nextZoom = clamp(zoom, SCHEMATIC_MIN_ZOOM, SCHEMATIC_MAX_ZOOM);
    let nextPan = this.state.pan;

    if (anchor && Number.isFinite(anchor.x) && Number.isFinite(anchor.y) && nextZoom !== this.state.zoom) {
      const ratio = nextZoom / this.state.zoom;
      nextPan = {
        x: clamp(anchor.x - (anchor.x - this.state.pan.x) * ratio, SCHEMATIC_MIN_PAN, SCHEMATIC_MAX_PAN),
        y: clamp(anchor.y - (anchor.y - this.state.pan.y) * ratio, SCHEMATIC_MIN_PAN, SCHEMATIC_MAX_PAN),
      };
    }

    this.state = { ...this.state, zoom: nextZoom, pan: nextPan };
    this.applyStageTransform();
    this.emitStateChange();
    return this.getViewportState();
  }

  setPan(x: number, y: number): SchematicViewportState {
    assertFiniteNumber(x, "pan.x");
    assertFiniteNumber(y, "pan.y");
    this.state = {
      ...this.state,
      pan: {
        x: clamp(x, SCHEMATIC_MIN_PAN, SCHEMATIC_MAX_PAN),
        y: clamp(y, SCHEMATIC_MIN_PAN, SCHEMATIC_MAX_PAN),
      },
    };
    this.applyStageTransform();
    this.emitStateChange();
    return this.getViewportState();
  }

  highlightDesignators(designators: readonly string[]): SchematicViewportState {
    const normalized = normalizeHighlightDesignators(designators);
    this.state = { ...this.state, highlight_designators: normalized };
    this.renderHighlightOverlay();
    this.emitStateChange();
    return this.getViewportState();
  }

  fitToSheet(): SchematicViewportState {
    const viewBox = this.activeSheetMeta?.viewBox;
    const width = this.viewportEl.clientWidth || this.container.clientWidth || 1000;
    const height = this.viewportEl.clientHeight || this.container.clientHeight || 700;
    let zoom = 1.0;
    if (viewBox && viewBox.width > 0 && viewBox.height > 0) {
      zoom = clamp(Math.min(width / viewBox.width, height / viewBox.height), SCHEMATIC_MIN_ZOOM, SCHEMATIC_MAX_ZOOM);
    }
    this.state = { ...this.state, zoom, pan: { x: 0, y: 0 } };
    this.applyStageTransform();
    this.emitStateChange();
    return this.getViewportState();
  }

  resetView(): SchematicViewportState {
    this.state = { ...this.state, zoom: 1.0, pan: { x: 0, y: 0 } };
    this.applyStageTransform();
    this.emitStateChange();
    return this.getViewportState();
  }

  async setSchematic(
    next: Partial<SchematicViewportState> & Pick<SchematicViewportState, "board" | "sheet">,
  ): Promise<SchematicViewportState> {
    if (next.board !== "terminal" && next.board !== "pad") {
      throw new Error(`Unknown schematic board: "${String(next.board)}"`);
    }
    const manifest = this.requireManifest();
    const sheetMeta = manifest.boards[next.board].sheets.find((s) => s.id === next.sheet);
    if (!sheetMeta) {
      throw new Error(`Unknown schematic sheet "${next.sheet}" for board "${next.board}"`);
    }

    const nextZoom = next.zoom !== undefined ? next.zoom : this.state.zoom;
    assertFiniteNumber(nextZoom, "zoom");
    const nextPanX = next.pan !== undefined ? next.pan.x : this.state.pan.x;
    const nextPanY = next.pan !== undefined ? next.pan.y : this.state.pan.y;
    assertFiniteNumber(nextPanX, "pan.x");
    assertFiniteNumber(nextPanY, "pan.y");

    const nextHighlights =
      next.highlight_designators !== undefined
        ? normalizeHighlightDesignators(next.highlight_designators)
        : [...this.state.highlight_designators];

    const needsReload = this.state.board !== next.board || this.state.sheet !== sheetMeta.id || !this.currentSvgMarkup;

    const nextState: SchematicViewportState = {
      board: next.board,
      sheet: sheetMeta.id,
      zoom: clamp(nextZoom, SCHEMATIC_MIN_ZOOM, SCHEMATIC_MAX_ZOOM),
      pan: {
        x: clamp(nextPanX, SCHEMATIC_MIN_PAN, SCHEMATIC_MAX_PAN),
        y: clamp(nextPanY, SCHEMATIC_MIN_PAN, SCHEMATIC_MAX_PAN),
      },
      highlight_designators: nextHighlights,
    };

    if (needsReload) {
      const applied = await this.loadAndRenderSheet(next.board, sheetMeta, nextState);
      if (!applied) {
        return this.getViewportState();
      }
    } else {
      this.loadGeneration += 1;
      this.state = nextState;
      this.applyStageTransform();
      this.renderHighlightOverlay();
    }

    this.emitStateChange();
    return this.getViewportState();
  }

  searchDesignators(query: string, board?: SchematicBoardId): SchematicSearchResult[] {
    const manifest = this.manifest;
    const trimmed = query.trim().toLowerCase();
    if (!manifest || trimmed.length === 0) {
      return [];
    }

    const boardsToSearch: readonly SchematicBoardId[] = board
      ? [board]
      : this.state.board === "terminal"
        ? ["terminal", "pad"]
        : ["pad", "terminal"];

    const exactMatches: SchematicSearchResult[] = [];
    const partialMatches: SchematicSearchResult[] = [];

    for (const boardId of boardsToSearch) {
      for (const entry of manifest.boards[boardId].designators) {
        const desLower = entry.designator.toLowerCase();
        if (desLower === trimmed) {
          exactMatches.push({ board: boardId, entry, matchedField: "designator" });
          continue;
        }
        if (desLower.includes(trimmed)) {
          partialMatches.push({ board: boardId, entry, matchedField: "designator" });
        } else if (entry.value.toLowerCase().includes(trimmed)) {
          partialMatches.push({ board: boardId, entry, matchedField: "value" });
        } else if (entry.mpn.toLowerCase().includes(trimmed)) {
          partialMatches.push({ board: boardId, entry, matchedField: "mpn" });
        } else if (entry.manufacturer.toLowerCase().includes(trimmed)) {
          partialMatches.push({ board: boardId, entry, matchedField: "manufacturer" });
        } else if (entry.footprint.toLowerCase().includes(trimmed)) {
          partialMatches.push({ board: boardId, entry, matchedField: "footprint" });
        }
      }
    }

    return [...exactMatches, ...partialMatches];
  }

  async focusDesignator(designator: string, board?: SchematicBoardId): Promise<SchematicViewportState> {
    const manifest = this.requireManifest();
    const target = designator.trim().toUpperCase();
    const boardsToCheck: readonly SchematicBoardId[] = board
      ? [board]
      : this.state.board === "terminal"
        ? ["terminal", "pad"]
        : ["pad", "terminal"];

    let foundBoard: SchematicBoardId | null = null;
    let foundEntry: SchematicDesignatorEntry | null = null;
    for (const boardId of boardsToCheck) {
      const match = manifest.boards[boardId].designators.find(
        (d) => d.designator.toUpperCase() === target,
      );
      if (match) {
        foundBoard = boardId;
        foundEntry = match;
        break;
      }
    }

    if (!foundBoard || !foundEntry) {
      throw new Error(`Designator "${designator}" not found in schematics manifest`);
    }

    const sheetMeta = manifest.boards[foundBoard].sheets.find((s) => s.id === foundEntry.sheet);
    const viewBox = sheetMeta?.viewBox ?? { x: 0, y: 0, width: 594.0044, height: 419.989 };
    const focusZoom = clamp(Math.max(this.state.zoom, 3.0), SCHEMATIC_MIN_ZOOM, SCHEMATIC_MAX_ZOOM);
    const panX = clamp(viewBox.width / 2 - foundEntry.x, SCHEMATIC_MIN_PAN, SCHEMATIC_MAX_PAN);
    const panY = clamp(viewBox.height / 2 - foundEntry.y, SCHEMATIC_MIN_PAN, SCHEMATIC_MAX_PAN);

    return this.setSchematic({
      board: foundBoard,
      sheet: foundEntry.sheet,
      zoom: focusZoom,
      pan: { x: panX, y: panY },
      highlight_designators: [foundEntry.designator],
    });
  }

  async exportPngDataUrl(options: SchematicExportPngOptions = {}): Promise<string> {
    if (!this.currentSvgMarkup) {
      throw new Error("Cannot export PNG before a schematic sheet is loaded");
    }
    const viewBox = this.activeSheetMeta?.viewBox ?? { x: 0, y: 0, width: 594, height: 420 };
    const width = Math.max(1, Math.round(options.width ?? viewBox.width * 2));
    const height = Math.max(1, Math.round(options.height ?? viewBox.height * 2));

    if (options.rasterize) {
      return options.rasterize(this.currentSvgMarkup, width, height);
    }

    if (typeof globalThis.Image !== "function" || typeof globalThis.URL?.createObjectURL !== "function") {
      throw new Error("PNG export requires a browser canvas/Image environment or custom rasterize callback");
    }

    const canvas = this.doc.createElement("canvas") as HTMLCanvasElement;
    if (typeof canvas.getContext !== "function") {
      throw new Error("PNG export requires a browser canvas/Image environment or custom rasterize callback");
    }
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      throw new Error("PNG export failed: 2D canvas context unavailable");
    }

    const blob = new Blob([this.currentSvgMarkup], { type: "image/svg+xml;charset=utf-8" });
    const blobUrl = URL.createObjectURL(blob);
    try {
      const img = new Image();
      await new Promise<void>((resolve, reject) => {
        img.onload = () => resolve();
        img.onerror = () => reject(new Error("PNG export failed: unable to decode schematic SVG"));
        img.src = blobUrl;
      });
      ctx.drawImage(img, 0, 0, width, height);
      return canvas.toDataURL("image/png");
    } finally {
      URL.revokeObjectURL(blobUrl);
    }
  }

  destroy(): void {
    this.viewportEl.removeEventListener("wheel", this.boundWheel as EventListener);
    this.viewportEl.removeEventListener("pointerdown", this.boundPointerDown as EventListener);
    this.viewportEl.removeEventListener("pointermove", this.boundPointerMove as EventListener);
    this.viewportEl.removeEventListener("pointerup", this.boundPointerUp as EventListener);
    this.viewportEl.removeEventListener("pointercancel", this.boundPointerUp as EventListener);
    this.activePointers.clear();
    this.dragPointerId = null;
    this.lastPinchDistance = null;
    this.container.replaceChildren();
  }

  private requireManifest(): SchematicsManifest {
    if (!this.manifest) {
      throw new Error("Schematics manifest not loaded; call loadManifest() first");
    }
    return this.manifest;
  }

  private async loadAndRenderSheet(
    board: SchematicBoardId,
    sheetMeta: SchematicSheetMetadata,
    nextState: SchematicViewportState,
  ): Promise<boolean> {
    assertSafeRelativeSvgPath(sheetMeta.svg);
    const generation = ++this.loadGeneration;
    const cacheKey = `${board}/${sheetMeta.id}`;
    let svgText = this.svgTextCache.get(cacheKey);
    if (!svgText) {
      const svgUrl = `${this.baseUrl}/${sheetMeta.svg}`;
      const response = await this.fetchFn(svgUrl);
      if (!response.ok) {
        throw new Error(`Failed to fetch schematic SVG "${sheetMeta.svg}" (${response.status} ${response.statusText})`);
      }
      svgText = await response.text();
    }

    if (generation !== this.loadGeneration) {
      return false;
    }

    const parsedSvg = validateAndParseSvg(svgText, this.domParser);
    this.svgTextCache.set(cacheKey, svgText);
    const importedNode =
      typeof this.doc.importNode === "function"
        ? this.doc.importNode(parsedSvg as unknown as Node, true)
        : (parsedSvg as unknown as Node);

    this.state = nextState;
    this.currentSvgMarkup = svgText;
    this.activeSheetMeta = sheetMeta;
    this.svgHostEl.replaceChildren(importedNode);

    const vb = sheetMeta.viewBox;
    this.overlayEl.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.width} ${vb.height}`);
    this.applyStageTransform();
    this.renderHighlightOverlay();
    return true;
  }

  private applyStageTransform(): void {
    this.stageEl.style.transform = `translate(${this.state.pan.x}px, ${this.state.pan.y}px) scale(${this.state.zoom})`;
  }

  private renderHighlightOverlay(): void {
    const manifest = this.manifest;
    if (!manifest || this.state.highlight_designators.length === 0) {
      this.overlayEl.replaceChildren();
      return;
    }

    const boardManifest = manifest.boards[this.state.board];
    const highlightSet = new Set(this.state.highlight_designators);
    const nodes: Node[] = [];

    for (const entry of boardManifest.designators) {
      if (entry.sheet !== this.state.sheet || !highlightSet.has(entry.designator.toUpperCase())) {
        continue;
      }
      const group = this.doc.createElementNS(SVG_NS, "g");
      group.setAttribute("class", "owo-schematic-highlight");
      group.setAttribute("data-highlight-designator", entry.designator);

      const ring = this.doc.createElementNS(SVG_NS, "circle");
      ring.setAttribute("cx", String(entry.x));
      ring.setAttribute("cy", String(entry.y));
      ring.setAttribute("r", "9");
      ring.setAttribute("fill", "rgba(200, 168, 107, 0.22)");
      ring.setAttribute("stroke", "#c8a86b");
      ring.setAttribute("stroke-width", "1.4");

      const label = this.doc.createElementNS(SVG_NS, "text");
      label.setAttribute("x", String(entry.x + 11));
      label.setAttribute("y", String(entry.y - 8));
      label.setAttribute("fill", "#c8a86b");
      label.setAttribute("font-size", "5");
      label.setAttribute("font-weight", "700");
      label.textContent = entry.designator;

      if (this.onDesignatorClick) {
        const callback = this.onDesignatorClick;
        const board = this.state.board;
        group.style.pointerEvents = "auto";
        group.addEventListener("click", () => callback(entry, board));
      }

      group.appendChild(ring);
      group.appendChild(label);
      nodes.push(group);
    }

    this.overlayEl.replaceChildren(...nodes);
  }

  private handleWheel(event: WheelEvent): void {
    event.preventDefault();
    const delta = Number.isFinite(event.deltaY) ? event.deltaY : 0;
    const factor = Math.exp(-delta * 0.0015);
    const rect = this.viewportEl.getBoundingClientRect();
    const anchor = {
      x: (event.clientX ?? 0) - rect.left,
      y: (event.clientY ?? 0) - rect.top,
    };
    this.setZoom(this.state.zoom * factor, anchor);
  }

  private handlePointerDown(event: PointerEvent): void {
    const pointerId = event.pointerId ?? 0;
    const x = event.clientX ?? 0;
    const y = event.clientY ?? 0;
    this.activePointers.set(pointerId, { x, y });

    if (this.activePointers.size === 1 && (event.button === undefined || event.button === 0)) {
      this.dragPointerId = pointerId;
      this.viewportEl.style.cursor = "grabbing";
    } else if (this.activePointers.size === 2) {
      this.dragPointerId = null;
      this.lastPinchDistance = this.computePinchDistance();
    }
  }

  private handlePointerMove(event: PointerEvent): void {
    const pointerId = event.pointerId ?? 0;
    const prev = this.activePointers.get(pointerId);
    if (!prev) {
      return;
    }
    const nextX = event.clientX ?? prev.x;
    const nextY = event.clientY ?? prev.y;
    this.activePointers.set(pointerId, { x: nextX, y: nextY });

    if (this.activePointers.size === 2) {
      const dist = this.computePinchDistance();
      if (this.lastPinchDistance && this.lastPinchDistance > 0 && dist > 0) {
        this.setZoom(this.state.zoom * (dist / this.lastPinchDistance));
      }
      this.lastPinchDistance = dist;
      return;
    }

    if (this.dragPointerId === pointerId) {
      const dx = (nextX - prev.x) / this.state.zoom;
      const dy = (nextY - prev.y) / this.state.zoom;
      if (dx !== 0 || dy !== 0) {
        this.setPan(this.state.pan.x + dx, this.state.pan.y + dy);
      }
    }
  }

  private handlePointerUp(event: PointerEvent): void {
    const pointerId = event.pointerId ?? 0;
    this.activePointers.delete(pointerId);
    if (this.dragPointerId === pointerId) {
      this.dragPointerId = null;
      this.viewportEl.style.cursor = "grab";
    }
    if (this.activePointers.size < 2) {
      this.lastPinchDistance = null;
    }
  }

  private computePinchDistance(): number {
    const pts = Array.from(this.activePointers.values());
    const a = pts[0];
    const b = pts[1];
    if (!a || !b) return 0;
    return Math.hypot(b.x - a.x, b.y - a.y);
  }

  private emitStateChange(): void {
    this.onStateChange?.(this.getViewportState());
  }
}

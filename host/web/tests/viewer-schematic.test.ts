import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import {
  SCHEMATIC_MAX_HIGHLIGHTS,
  SCHEMATIC_MAX_PAN,
  SCHEMATIC_MAX_ZOOM,
  SCHEMATIC_MIN_PAN,
  SCHEMATIC_MIN_ZOOM,
  SchematicViewer,
  validateAndParseSvg,
  validateSchematicsManifest,
  type SchematicBoardId,
  type SchematicDomParserLike,
  type SchematicViewportState,
  type SchematicsManifest,
} from "../src/viewer/schematic-viewer.js";
import { SchematicControls } from "../src/viewer/schematic-controls.js";

const webRoot = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(webRoot, "..", "..");
const schematicsRoot = path.join(repoRoot, "hardware", "viewer-assets", "schematics");
const realManifest: SchematicsManifest = JSON.parse(
  readFileSync(path.join(schematicsRoot, "schematics-manifest.json"), "utf8"),
) as SchematicsManifest;

interface FakeEvent {
  type: string;
  target?: FakeElement;
  currentTarget?: FakeElement;
  clientX?: number;
  clientY?: number;
  deltaY?: number;
  button?: number;
  pointerId?: number;
  key?: string;
  detail?: unknown;
  preventDefault: () => void;
  stopPropagation: () => void;
}

class FakeElement {
  readonly tagName: string;
  readonly namespaceURI: string;
  readonly attributes = new Map<string, string>();
  readonly dataset: Record<string, string | undefined> = {};
  readonly style: Record<string, string> = {};
  readonly children: FakeElement[] = [];
  readonly listeners = new Map<string, Set<(event: FakeEvent) => void>>();
  parentNode: FakeElement | null = null;
  textContent = "";
  value = "";
  className = "";
  clientWidth = 1000;
  clientHeight = 700;
  readonly ownerDocument: FakeDocument;

  constructor(tagName: string, doc: FakeDocument, namespaceURI = "http://www.w3.org/1999/xhtml") {
    this.tagName = tagName;
    this.ownerDocument = doc;
    this.namespaceURI = namespaceURI;
  }

  get localName(): string {
    const colonIndex = this.tagName.indexOf(":");
    return (colonIndex >= 0 ? this.tagName.slice(colonIndex + 1) : this.tagName).toLowerCase();
  }

  setAttribute(name: string, value: string): void {
    this.attributes.set(name, value);
    if (name === "class") {
      this.className = value;
    }
    if (name.startsWith("data-")) {
      const camel = name
        .slice(5)
        .replace(/-([a-z])/g, (_m, ch: string) => ch.toUpperCase());
      this.dataset[camel] = value;
    }
  }

  getAttribute(name: string): string | null {
    return this.attributes.get(name) ?? null;
  }

  removeAttribute(name: string): void {
    this.attributes.delete(name);
  }

  getAttributeNames(): string[] {
    return Array.from(this.attributes.keys());
  }

  appendChild(child: FakeElement): FakeElement {
    if (child.parentNode) {
      child.parentNode.removeChild(child);
    }
    child.parentNode = this;
    this.children.push(child);
    return child;
  }

  removeChild(child: FakeElement): FakeElement {
    const idx = this.children.indexOf(child);
    if (idx >= 0) {
      this.children.splice(idx, 1);
      child.parentNode = null;
    }
    return child;
  }

  replaceChildren(...nodes: FakeElement[]): void {
    for (const existing of this.children) {
      existing.parentNode = null;
    }
    this.children.length = 0;
    for (const node of nodes) {
      this.appendChild(node);
    }
  }

  addEventListener(type: string, listener: (event: FakeEvent) => void): void {
    let set = this.listeners.get(type);
    if (!set) {
      set = new Set();
      this.listeners.set(type, set);
    }
    set.add(listener);
  }

  removeEventListener(type: string, listener: (event: FakeEvent) => void): void {
    this.listeners.get(type)?.delete(listener);
  }

  dispatchEvent(event: Partial<FakeEvent> & { type: string }): boolean {
    const fullEvent: FakeEvent = {
      type: event.type,
      target: event.target ?? this,
      currentTarget: this,
      clientX: event.clientX,
      clientY: event.clientY,
      deltaY: event.deltaY,
      button: event.button,
      pointerId: event.pointerId,
      key: event.key,
      detail: event.detail,
      preventDefault: event.preventDefault ?? (() => {}),
      stopPropagation: event.stopPropagation ?? (() => {}),
    };
    for (const listener of this.listeners.get(event.type) ?? []) {
      listener(fullEvent);
    }
    return true;
  }

  getBoundingClientRect(): { left: number; top: number; width: number; height: number } {
    return { left: 0, top: 0, width: this.clientWidth, height: this.clientHeight };
  }

  querySelectorAll(selector: string): FakeElement[] {
    const results: FakeElement[] = [];
    const visit = (node: FakeElement): void => {
      for (const child of node.children) {
        if (matchesSimpleSelector(child, selector)) {
          results.push(child);
        }
        visit(child);
      }
    };
    visit(this);
    return results;
  }

  querySelector(selector: string): FakeElement | null {
    return this.querySelectorAll(selector)[0] ?? null;
  }
}

function matchesSimpleSelector(el: FakeElement, selector: string): boolean {
  if (selector.startsWith(".")) {
    const cls = selector.slice(1);
    return el.className.split(/\s+/).includes(cls);
  }
  const attrMatch = /^\[([a-zA-Z0-9_-]+)(?:="([^"]*)")?\]$/.exec(selector);
  if (attrMatch) {
    const attrName = attrMatch[1];
    const expected = attrMatch[2];
    if (!attrName) return false;
    const actual = el.getAttribute(attrName);
    if (actual === null) return false;
    return expected === undefined ? true : actual === expected;
  }
  return el.localName === selector.toLowerCase();
}

class FakeDocument {
  readonly documentElement: FakeElement;

  constructor() {
    this.documentElement = new FakeElement("html", this);
  }

  createElement(tagName: string): FakeElement {
    return new FakeElement(tagName, this, "http://www.w3.org/1999/xhtml");
  }

  createElementNS(namespaceURI: string, tagName: string): FakeElement {
    return new FakeElement(tagName, this, namespaceURI);
  }

  importNode(node: FakeElement, _deep?: boolean): FakeElement {
    return node;
  }
}

/**
 * Minimal strict XML/SVG parser for Node Vitest tests so validateAndParseSvg
 * exercises real DOM tree traversal as well as static validation.
 */
function createFakeSvgDomParser(doc: FakeDocument): SchematicDomParserLike {
  return {
    parseFromString(input: string, _mimeType: "image/svg+xml") {
      const cleaned = input
        .replace(/<\?xml[\s\S]*?\?>/gi, "")
        .replace(/<!--[\s\S]*?-->/g, "")
        .trim();

      const tagRegex = /<(\/?)([A-Za-z_][\w:.-]*)([^>]*?)(\/?)>/g;
      const stack: FakeElement[] = [];
      let root: FakeElement | null = null;
      let match: RegExpExecArray | null;

      while ((match = tagRegex.exec(cleaned)) !== null) {
        const isClosing = match[1] === "/";
        const tagName = match[2] ?? "";
        const rawAttrs = match[3] ?? "";
        const isSelfClosing = match[4] === "/";

        if (isClosing) {
          stack.pop();
          continue;
        }

        const el = doc.createElementNS("http://www.w3.org/2000/svg", tagName);
        const attrRegex = /([A-Za-z_][\w:.-]*)\s*=\s*(?:"([^"]*)"|'([^']*)')/g;
        let attrMatch: RegExpExecArray | null;
        while ((attrMatch = attrRegex.exec(rawAttrs)) !== null) {
          const name = attrMatch[1];
          const value = attrMatch[2] ?? attrMatch[3] ?? "";
          if (name) {
            el.setAttribute(name, value);
          }
        }

        if (!root) {
          root = el;
        } else {
          const parent = stack[stack.length - 1];
          parent?.appendChild(el);
        }

        if (!isSelfClosing) {
          stack.push(el);
        }
      }

      if (!root) {
        const errEl = doc.createElement("parsererror");
        errEl.textContent = "Failed to parse XML";
        return { documentElement: errEl };
      }
      return { documentElement: root };
    },
  };
}

function createDiskFetchFn(): typeof fetch {
  return (async (input: string | URL | Request) => {
    const rawUrl = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
    const relative = rawUrl.replace(/^\/viewer-assets\/schematics\//, "");
    const fullPath = path.join(schematicsRoot, relative);
    const body = readFileSync(fullPath, "utf8");
    return {
      ok: true,
      status: 200,
      statusText: "OK",
      text: async () => body,
      json: async () => JSON.parse(body) as unknown,
    } as Response;
  }) as typeof fetch;
}

describe("KiCad Schematic Viewer (OwO Terminal V3 + OwO Pad 2x1)", () => {
  describe("Manifest loading & validation", () => {
    it("loads real schematics-manifest.json with all 4 Terminal sheets and 2 Pad sheets", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      const manifest = await viewer.loadManifest();
      expect(manifest.schemaVersion).toBe(1);
      expect(manifest.boards.terminal.sheets).toHaveLength(4);
      expect(manifest.boards.pad.sheets).toHaveLength(2);
      expect(manifest.boards.terminal.designators.length).toBe(168);
      expect(manifest.boards.pad.designators.length).toBe(101);

      const state = viewer.getViewportState();
      expect(state.board).toBe("terminal");
      expect(state.sheet).toBe("sheet-1-power-usb-hub");
    });

    it("rejects manifests with path traversal or external SVG URLs", () => {
      const badTraversal = structuredClone(realManifest);
      badTraversal.boards.terminal.sheets[0] = {
        ...badTraversal.boards.terminal.sheets[0]!,
        svg: "../secrets.svg",
      };
      expect(() => validateSchematicsManifest(badTraversal)).toThrow(/unsafe/i);

      const badExternal = structuredClone(realManifest);
      badExternal.boards.pad.sheets[0] = {
        ...badExternal.boards.pad.sheets[0]!,
        svg: "https://evil.example/sheet.svg",
      };
      expect(() => validateSchematicsManifest(badExternal)).toThrow(/unsafe/i);
    });
  });

  describe("Sheet switching across all 6 exported KiCad SVGs", () => {
    it("renders all 4 Terminal sheets and 2 Pad sheets cleanly without errors", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await viewer.loadManifest();

      for (const board of ["terminal", "pad"] as const satisfies readonly SchematicBoardId[]) {
        await viewer.setBoard(board);
        for (const sheet of realManifest.boards[board].sheets) {
          const state = await viewer.setSheet(sheet.id);
          expect(state.board).toBe(board);
          expect(state.sheet).toBe(sheet.id);
          const stage = container.querySelector(".owo-schematic-svg-host");
          expect(stage).not.toBeNull();
          expect(stage?.children.length).toBeGreaterThan(0);
          expect(stage?.children[0]?.localName).toBe("svg");
        }
      }
    });

    it("throws a descriptive error when requesting a non-existent sheet", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        manifest: realManifest,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await expect(viewer.setSheet("sheet-99-nonexistent")).rejects.toThrow(/Unknown schematic sheet/);
    });

    it("ignores stale out-of-order async sheet loads (monotonic loadGeneration guard)", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      let resolveSlow!: (value: Response) => void;
      const slowPromise = new Promise<Response>((resolve) => {
        resolveSlow = resolve;
      });
      const diskFetch = createDiskFetchFn();

      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        manifest: realManifest,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: ((input: string | URL | Request) => {
          const url = typeof input === "string" ? input : input.toString();
          if (url.endsWith("sheet-2-mcu-uart.svg")) {
            return slowPromise;
          }
          return diskFetch(input);
        }) as typeof fetch,
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      const slowLoad = viewer.setSheet("sheet-2-mcu-uart");
      await viewer.setSheet("sheet-3-display-rails");
      resolveSlow(await diskFetch("/viewer-assets/schematics/terminal/sheet-2-mcu-uart.svg"));
      await slowLoad;

      expect(viewer.getViewportState().sheet).toBe("sheet-3-display-rails");
    });
  });

  describe("Pan/zoom bounds clamping & viewport transitions", () => {
    it("clamps zoom to [0.1, 20.0] and pan to [-10000, 10000] and rejects non-finite inputs", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await viewer.loadManifest();

      expect(viewer.setZoom(0.001).zoom).toBe(SCHEMATIC_MIN_ZOOM);
      expect(viewer.setZoom(999).zoom).toBe(SCHEMATIC_MAX_ZOOM);
      expect(() => viewer.setZoom(Number.NaN)).toThrow(RangeError);
      expect(() => viewer.setZoom(Number.POSITIVE_INFINITY)).toThrow(RangeError);

      expect(viewer.setPan(-99999, 99999).pan).toEqual({
        x: SCHEMATIC_MIN_PAN,
        y: SCHEMATIC_MAX_PAN,
      });
      expect(() => viewer.setPan(Number.NaN, 0)).toThrow(RangeError);
      expect(() => viewer.setPan(0, Number.NEGATIVE_INFINITY)).toThrow(RangeError);

      const fitted = viewer.fitToSheet();
      expect(fitted.zoom).toBeGreaterThanOrEqual(SCHEMATIC_MIN_ZOOM);
      expect(fitted.zoom).toBeLessThanOrEqual(SCHEMATIC_MAX_ZOOM);
      expect(fitted.pan).toEqual({ x: 0, y: 0 });

      const reset = viewer.resetView();
      expect(reset.zoom).toBe(1);
      expect(reset.pan).toEqual({ x: 0, y: 0 });
    });

    it("round-trips programmatic setSchematic(...) deterministically through getViewportState()", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await viewer.loadManifest();

      const target: SchematicViewportState = {
        board: "terminal",
        sheet: "sheet-3-display-rails",
        zoom: 2.5,
        pan: { x: -120.5, y: 84.25 },
        highlight_designators: ["U7", "J4", "C34"],
      };

      const applied = await viewer.setSchematic(target);
      expect(applied).toEqual(target);
      expect(viewer.getViewportState()).toEqual(target);

      const padTarget: SchematicViewportState = {
        board: "pad",
        sheet: "sheet-2-mcu-keys-rgb",
        zoom: 1.75,
        pan: { x: 42, y: -18 },
        highlight_designators: ["U1"],
      };
      await viewer.setSchematic(padTarget);
      expect(viewer.getViewportState()).toEqual(padTarget);
    });

    it("handles wheel zoom and click-drag pan pointer interactions", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await viewer.loadManifest();
      viewer.resetView();

      const viewport = container.querySelector(".owo-schematic-viewport");
      expect(viewport).not.toBeNull();

      viewport!.dispatchEvent({ type: "wheel", deltaY: -120, clientX: 500, clientY: 350 });
      expect(viewer.getViewportState().zoom).toBeGreaterThan(1);

      const beforePan = viewer.getViewportState().pan;
      viewport!.dispatchEvent({ type: "pointerdown", pointerId: 1, button: 0, clientX: 200, clientY: 200 });
      viewport!.dispatchEvent({ type: "pointermove", pointerId: 1, clientX: 260, clientY: 240 });
      viewport!.dispatchEvent({ type: "pointerup", pointerId: 1, clientX: 260, clientY: 240 });

      const afterPan = viewer.getViewportState().pan;
      expect(afterPan.x).not.toBe(beforePan.x);
      expect(afterPan.y).not.toBe(beforePan.y);

      viewer.destroy();
    });
  });

  describe("Designator search, highlight resolution & auto-focus", () => {
    it("searches by designator, value, and MPN, and auto-switches sheet on focusDesignator", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await viewer.loadManifest();
      expect(viewer.getViewportState().sheet).toBe("sheet-1-power-usb-hub");

      // Search by value on sheet 1 (C21 = 150uF)
      const capMatches = viewer.searchDesignators("150uF", "terminal");
      expect(capMatches.some((m) => m.entry.designator === "C21")).toBe(true);

      // Search by MPN across boards
      const mpnMatches = viewer.searchDesignators("T520B157M010ATE070", "terminal");
      expect(mpnMatches[0]?.entry.designator).toBe("C21");

      // Focus a designator on Sheet 4 (U9) — should auto-switch sheet and highlight U9
      const focused = await viewer.focusDesignator("u9", "terminal");
      expect(focused.board).toBe("terminal");
      expect(focused.sheet).toBe("sheet-4-audio-rgb");
      expect(focused.highlight_designators).toEqual(["U9"]);
      expect(focused.zoom).toBeGreaterThanOrEqual(2);

      // Highlight overlay should contain a marker for U9
      const markers = container.querySelectorAll('[data-highlight-designator="U9"]');
      expect(markers).toHaveLength(1);
    });

    it("normalizes, deduplicates, validates, and caps highlight_designators at 128", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await viewer.loadManifest();

      const many = Array.from({ length: 150 }, (_, idx) => `R${idx + 1}`);
      const state = viewer.highlightDesignators(["u2", "U2", "invalid!!", ...many]);
      expect(state.highlight_designators).toHaveLength(SCHEMATIC_MAX_HIGHLIGHTS);
      expect(state.highlight_designators[0]).toBe("U2");
      expect(state.highlight_designators.includes("invalid!!")).toBe(false);
    });
  });

  describe("Strict CSP safety (SVG sanitization & zero innerHTML)", () => {
    it("rejects <script>, <foreignObject>, on*= handlers, javascript: URIs, and external http(s) URLs", () => {
      const doc = new FakeDocument();
      const parser = createFakeSvgDomParser(doc);

      const vectors: readonly { name: string; svg: string }[] = [
        {
          name: "inline <script>",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><script>alert(1)</script></svg>',
        },
        {
          name: "uppercase <SCRIPT>",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><SCRIPT>alert(1)</SCRIPT></svg>',
        },
        {
          name: "<foreignObject>",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><foreignObject><div>x</div></foreignObject></svg>',
        },
        {
          name: "onload event handler",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)" viewBox="0 0 10 10"></svg>',
        },
        {
          name: "onclick event handler",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect onclick="evil()" width="5" height="5"/></svg>',
        },
        {
          name: "javascript: href",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><a href="javascript:alert(1)"><rect width="5" height="5"/></a></svg>',
        },
        {
          name: "external https:// image href",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><image href="https://evil.example/x.png"/></svg>',
        },
        {
          name: "external http:// xlink:href",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 10 10"><use xlink:href="http://evil.example/s.svg#a"/></svg>',
        },
        {
          name: "CSS url(https://...) in style",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect style="fill:url(https://evil.example/p.svg)" width="5" height="5"/></svg>',
        },
        {
          name: "protocol-relative // URL",
          svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><image href="//evil.example/a.png"/></svg>',
        },
        {
          name: "DOCTYPE / ENTITY declaration",
          svg: '<!DOCTYPE svg [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><svg xmlns="http://www.w3.org/2000/svg">&xxe;</svg>',
        },
      ];

      for (const vector of vectors) {
        expect(() => validateAndParseSvg(vector.svg, parser), vector.name).toThrow();
      }
    });

    it("accepts clean KiCad SVG with standard SVG xmlns declaration", () => {
      const doc = new FakeDocument();
      const parser = createFakeSvgDomParser(doc);
      const validSvg =
        '<?xml version="1.0" encoding="utf-8"?><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 594 420"><rect x="0" y="0" width="594" height="420"/></svg>';
      const root = validateAndParseSvg(validSvg, parser);
      expect(root.localName).toBe("svg");
    });

    it("uses zero innerHTML or outerHTML in schematic viewer source files", () => {
      const viewerSrc = readFileSync(
        path.join(webRoot, "src", "viewer", "schematic-viewer.ts"),
        "utf8",
      );
      const controlsSrc = readFileSync(
        path.join(webRoot, "src", "viewer", "schematic-controls.ts"),
        "utf8",
      );
      expect(viewerSrc).not.toMatch(/\.innerHTML\b|\.outerHTML\b|insertAdjacentHTML/);
      expect(controlsSrc).not.toMatch(/\.innerHTML\b|\.outerHTML\b|insertAdjacentHTML/);
    });
  });

  describe("SchematicControls & OwO theme polarity", () => {
    it("switches boards, switches sheets, searches designators, and syncs theme polarity", async () => {
      const doc = new FakeDocument();
      const viewerContainer = doc.createElement("div");
      const controlsContainer = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: viewerContainer as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await viewer.loadManifest();

      const controls = new SchematicControls({
        container: controlsContainer as unknown as HTMLElement,
        viewer,
        doc: doc as unknown as Document,
      });

      // Initially 4 terminal sheet tabs
      expect(controlsContainer.querySelectorAll(".owo-schematic-sheet-tab")).toHaveLength(4);

      // Click Pad board button
      const padButton = controlsContainer.querySelector('[data-board="pad"]');
      expect(padButton).not.toBeNull();
      padButton!.dispatchEvent({ type: "click" });
      await vi.waitFor(() => {
        expect(viewer.getViewportState().board).toBe("pad");
      });
      expect(controlsContainer.querySelectorAll(".owo-schematic-sheet-tab")).toHaveLength(2);

      // Search for a Pad designator on sheet 2 (C26) and press Enter
      const searchInput = controlsContainer.querySelector(".owo-schematic-search-input");
      expect(searchInput).not.toBeNull();
      searchInput!.value = "C26";
      searchInput!.dispatchEvent({ type: "input" });
      searchInput!.dispatchEvent({ type: "keydown", key: "Enter" });
      await vi.waitFor(() => {
        expect(viewer.getViewportState().sheet).toBe("sheet-2-mcu-keys-rgb");
      });
      expect(viewer.getViewportState().highlight_designators).toContain("C26");

      // Theme polarity sync via owo:theme-change event
      doc.documentElement.dispatchEvent({
        type: "owo:theme-change",
        detail: { preset: "slate_light", appearance: "light" },
      });
      expect(viewerContainer.getAttribute("data-theme-appearance")).toBe("light");

      doc.documentElement.dispatchEvent({
        type: "owo:theme-change",
        detail: { preset: "owo_brass", appearance: "dark" },
      });
      expect(viewerContainer.getAttribute("data-theme-appearance")).toBe("dark");

      controls.destroy();
      viewer.destroy();
    });
  });

  describe("exportPngDataUrl", () => {
    it("exports a PNG data URL when a rasterizer is provided and errors cleanly when unavailable", async () => {
      const doc = new FakeDocument();
      const container = doc.createElement("div");
      const viewer = new SchematicViewer({
        container: container as unknown as HTMLElement,
        baseUrl: "/viewer-assets/schematics",
        fetchFn: createDiskFetchFn(),
        domParser: createFakeSvgDomParser(doc),
        doc: doc as unknown as Document,
      });

      await viewer.loadManifest();

      await expect(viewer.exportPngDataUrl()).rejects.toThrow(/PNG export requires/);

      const rasterized = await viewer.exportPngDataUrl({
        rasterize: async (svgMarkup, width, height) => {
          expect(svgMarkup).toContain("<svg");
          expect(width).toBeGreaterThan(0);
          expect(height).toBeGreaterThan(0);
          return "data:image/png;base64,iVBORw0KGgo=";
        },
      });
      expect(rasterized.startsWith("data:image/png;base64,")).toBe(true);
    });
  });
});

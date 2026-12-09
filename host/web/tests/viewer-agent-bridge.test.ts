import { createHash } from "node:crypto";
import { mkdtempSync, readdirSync, readFileSync, rmSync, statSync, symlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  ViewerAgentBridge,
  VIEWER_STATE_BROADCAST_CHANNEL,
  VIEWER_GET_STATE_ENDPOINT,
  VIEWER_ACK_STATE_ENDPOINT,
  extractViewerStateFromPayload,
  type OwOViewerAgentApi,
} from "../src/viewer/agent-bridge.js";
import {
  captureViewerScreenshot,
  parsePngDataUrl,
  type ViewerScreenshotTarget,
} from "../src/viewer/screenshot.js";
import {
  HardwareViewerShell,
  parseViewerHashParams,
  type ViewerScene3DLike,
  type ViewerSchematicLike,
} from "../src/viewer/viewer-shell.js";
import {
  createDefaultViewerState,
  validateViewerStateV1,
  type ViewerStateV1,
} from "../src/viewer/scene-3d.js";
import type { ViewerBlowoutState } from "../src/viewer/blowout-controller.js";
import type { ViewerCameraState } from "../src/viewer/camera-controller.js";
import type { PartRecord, PartSelectionEvent, ViewerSelectionState } from "../src/viewer/part-inspector.js";
import type {
  SchematicBoardId,
  SchematicSheetMetadata,
  SchematicViewportState,
} from "../src/viewer/schematic-viewer.js";
import {
  buildStateFromCliFlags,
  parseCaptureCliArgs,
  runViewerCapture,
  validateCaptureOutputPath,
  writeSecurePngFile,
} from "../scripts/viewer-capture.mjs";

// Minimal valid 1x1 transparent PNG (67 bytes) for deterministic screenshot unit tests.
const SAMPLE_PNG_BASE64 =
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=";
const SAMPLE_PNG_DATA_URL = `data:image/png;base64,${SAMPLE_PNG_BASE64}`;
const SAMPLE_PNG_BYTES = Buffer.from(SAMPLE_PNG_BASE64, "base64");

class FakeElement {
  public readonly tagName: string;
  public className = "";
  public textContent = "";
  public value = "";
  public type = "";
  public hidden = false;
  public disabled = false;
  public checked = false;
  public readonly dataset: Record<string, string> = {};
  public readonly attrs = new Map<string, string>();
  public readonly children: FakeElement[] = [];
  public parentElement: FakeElement | null = null;
  public readonly listeners = new Map<string, Array<(event: unknown) => void>>();
  public readonly ownerDocument: FakeDocument;

  public constructor(tagName: string, doc: FakeDocument) {
    this.tagName = tagName.toUpperCase();
    this.ownerDocument = doc;
  }

  public setAttribute(name: string, value: string): void {
    this.attrs.set(name, value);
    if (name === "class") this.className = value;
    if (name === "type") this.type = value;
    if (name.startsWith("data-")) {
      const camel = name.slice(5).replace(/-([a-z])/g, (_, ch: string) => ch.toUpperCase());
      this.dataset[camel] = value;
    }
  }

  public getAttribute(name: string): string | null {
    if (name === "class") return this.className || this.attrs.get("class") || null;
    return this.attrs.get(name) ?? null;
  }

  public appendChild(child: FakeElement): FakeElement {
    child.parentElement = this;
    this.children.push(child);
    return child;
  }

  public removeChild(child: FakeElement): FakeElement {
    const idx = this.children.indexOf(child);
    if (idx >= 0) {
      this.children.splice(idx, 1);
      child.parentElement = null;
    }
    return child;
  }

  public replaceChildren(...nodes: FakeElement[]): void {
    for (const c of this.children) c.parentElement = null;
    this.children.length = 0;
    for (const n of nodes) this.appendChild(n);
  }

  public addEventListener(type: string, listener: (event: unknown) => void): void {
    const list = this.listeners.get(type) ?? [];
    list.push(listener);
    this.listeners.set(type, list);
  }

  public removeEventListener(type: string, listener: (event: unknown) => void): void {
    const list = this.listeners.get(type);
    if (!list) return;
    const idx = list.indexOf(listener);
    if (idx >= 0) list.splice(idx, 1);
  }

  public querySelectorAll(selector: string): FakeElement[] {
    const out: FakeElement[] = [];
    const cls = selector.startsWith(".") ? selector.slice(1) : null;
    const walk = (node: FakeElement): void => {
      for (const child of node.children) {
        if (cls && child.className.split(/\s+/).includes(cls)) {
          out.push(child);
        }
        walk(child);
      }
    };
    walk(this);
    return out;
  }
}

class FakeDocument {
  public readonly documentElement = new FakeElement("html", this);
  public visibilityState = "visible";
  private readonly listeners = new Map<string, Array<(event: unknown) => void>>();

  public createElement(tag: string): FakeElement {
    return new FakeElement(tag, this);
  }

  public addEventListener(type: string, listener: (event: unknown) => void): void {
    const list = this.listeners.get(type) ?? [];
    list.push(listener);
    this.listeners.set(type, list);
  }

  public removeEventListener(type: string, listener: (event: unknown) => void): void {
    const list = this.listeners.get(type);
    if (!list) return;
    const idx = list.indexOf(listener);
    if (idx >= 0) list.splice(idx, 1);
  }
}

class FakeBroadcastChannel {
  public readonly name: string;
  public closed = false;
  private readonly listeners = new Set<(event: { readonly data: unknown }) => void>();

  public constructor(name: string) {
    this.name = name;
  }

  public addEventListener(
    _type: "message",
    listener: (event: { readonly data: unknown }) => void,
  ): void {
    this.listeners.add(listener);
  }

  public removeEventListener(
    _type: "message",
    listener: (event: { readonly data: unknown }) => void,
  ): void {
    this.listeners.delete(listener);
  }

  public emit(data: unknown): void {
    if (this.closed) return;
    for (const listener of this.listeners) {
      listener({ data });
    }
  }

  public close(): void {
    this.closed = true;
    this.listeners.clear();
  }
}

function createFakeShellHarness(options: {
  readonly initialHash?: string;
  readonly registerGlobal?: boolean;
  readonly enableBrokerSync?: boolean;
  readonly caller?: (endpoint: string, body?: unknown, opts?: { readonly method?: string }) => Promise<unknown>;
  readonly channel?: FakeBroadcastChannel;
} = {}) {
  const doc = new FakeDocument();
  const container = doc.createElement("div");

  const parts: readonly PartRecord[] = [
    {
      id: "OwO_Terminal_U1_ESP32",
      name: "ESP32-S3",
      designator: "U1",
      mpn: "ESP32-S3-WROOM-1-N16R8",
      valueOrSpec: null,
      subsystem: "OwO Terminal V3",
      category: "ic",
      collection: null,
      mountSide: "top",
      bboxSizeMm: [18, 25.5, 3.1],
    },
    {
      id: "OwO_Pad_U1_RP2040",
      name: "RP2040",
      designator: "U1",
      mpn: "RP2040",
      valueOrSpec: null,
      subsystem: "OwO Pad",
      category: "ic",
      collection: null,
      mountSide: "top",
      bboxSizeMm: [7, 7, 0.9],
    },
  ];

  let selectionState: ViewerSelectionState = { selected: [], isolated: [], hidden: [], xray: [] };
  let blowoutState: ViewerBlowoutState = { mode: "assembled", factor: 0, show_cables: false };
  let cameraState: ViewerCameraState = { preset: "iso_front" };
  let lastSceneState: ViewerStateV1 = createDefaultViewerState();

  let schemState: SchematicViewportState = {
    board: "terminal",
    sheet: "sheet-1-power-usb-hub",
    zoom: 1,
    pan: { x: 0, y: 0 },
    highlight_designators: [],
  };

  const sheetsByBoard: Record<SchematicBoardId, SchematicSheetMetadata[]> = {
    terminal: [
      {
        id: "sheet-1-power-usb-hub",
        title: "Power & USB Hub",
        page: 1,
        svg: "terminal/sheet-1-power-usb-hub.svg",
        viewBox: { x: 0, y: 0, width: 594, height: 420 },
        designators: ["U1", "J1"],
      },
      {
        id: "sheet-2-mcu-display",
        title: "MCU & Display",
        page: 2,
        svg: "terminal/sheet-2-mcu-display.svg",
        viewBox: { x: 0, y: 0, width: 594, height: 420 },
        designators: ["U2"],
      },
    ],
    pad: [
      {
        id: "sheet-1-power-usb-pogo",
        title: "Power & USB Pogo",
        page: 1,
        svg: "pad/sheet-1-power-usb-pogo.svg",
        viewBox: { x: 0, y: 0, width: 594, height: 420 },
        designators: ["U1"],
      },
    ],
  };

  const loadModelSpy = vi.fn(async () => undefined);
  const renderFrameSpy = vi.fn();
  const capture3dSpy = vi.fn(() => SAMPLE_PNG_DATA_URL);
  const exportSchematicSpy = vi.fn(async () => SAMPLE_PNG_DATA_URL);

  const scene3D: ViewerScene3DLike = {
    loadManifests: vi.fn(async () => ({
      modelsManifest: {
        schemaVersion: 1,
        defaultModelId: "docked_cad",
        coordinateSystem: { cad: "", gltf: "", cadToGltf: "" },
        blowoutOffsets: { path: "", stagedName: "", bytes: 0, sha256: "" },
        cameraPresets: {},
        models: {} as never,
      },
    })),
    loadModel: loadModelSpy,
    applyViewerState: vi.fn(async (next: ViewerStateV1) => {
      cameraState = next.camera;
      blowoutState = next.blowout;
      selectionState = next.selection;
      lastSceneState = { ...next, applied_revision: next.revision };
      return lastSceneState;
    }),
    getViewerState: () => ({
      ...lastSceneState,
      camera: cameraState,
      blowout: blowoutState,
      selection: selectionState,
    }),
    cameraController: {
      applyCameraState: vi.fn((spec: ViewerCameraState) => {
        cameraState = spec;
      }),
      getCameraState: () => cameraState,
    },
    blowoutController: {
      applyState: vi.fn((next: ViewerBlowoutState) => {
        blowoutState = next;
      }),
      getState: () => blowoutState,
    },
    partInspector: {
      getAllParts: () => parts,
      getPart: (id: string) => parts.find((p) => p.id === id),
      selectPart: (id: string): PartSelectionEvent => {
        selectionState = { ...selectionState, selected: [id] };
        const part = parts.find((p) => p.id === id) ?? null;
        return {
          selectedIds: [id],
          primaryPart: part,
          designators: part?.designator ? [part.designator] : [],
        };
      },
      setSelectionState: (next: ViewerSelectionState) => {
        selectionState = next;
        return next;
      },
      clearSelection: () => {
        selectionState = { ...selectionState, selected: [] };
        return { selectedIds: [], primaryPart: null, designators: [] };
      },
      getSelectionState: () => selectionState,
      renderInspectorPanel: vi.fn(),
    },
    renderDeterministicFrame: renderFrameSpy,
    captureDataUrl: capture3dSpy,
    dispose: vi.fn(),
  };

  const schematicViewer: ViewerSchematicLike = {
    loadManifest: vi.fn(async () => undefined),
    getSheets: (board: SchematicBoardId) => sheetsByBoard[board],
    getViewportState: () => ({
      ...schemState,
      pan: { ...schemState.pan },
      highlight_designators: [...schemState.highlight_designators],
    }),
    setBoard: vi.fn(async (board: SchematicBoardId) => {
      schemState = { ...schemState, board, sheet: sheetsByBoard[board][0]!.id };
      return schemState;
    }),
    setSheet: vi.fn(async (sheet: string) => {
      schemState = { ...schemState, sheet };
      return schemState;
    }),
    setZoom: vi.fn((zoom: number) => {
      schemState = { ...schemState, zoom };
      return schemState;
    }),
    setPan: vi.fn((x: number, y: number) => {
      schemState = { ...schemState, pan: { x, y } };
      return schemState;
    }),
    setSchematic: vi.fn(async (next) => {
      schemState = {
        board: next.board,
        sheet: next.sheet,
        zoom: next.zoom ?? schemState.zoom,
        pan: next.pan ? { x: next.pan.x, y: next.pan.y } : schemState.pan,
        highlight_designators: next.highlight_designators
          ? [...next.highlight_designators]
          : schemState.highlight_designators,
      };
      return schemState;
    }),
    fitToSheet: vi.fn(() => schemState),
    resetView: vi.fn(() => schemState),
    highlightDesignators: vi.fn((des: readonly string[]) => {
      schemState = { ...schemState, highlight_designators: [...des] };
      return schemState;
    }),
    focusDesignator: vi.fn(async (des: string, board?: SchematicBoardId) => {
      const targetBoard = board ?? schemState.board;
      schemState = {
        ...schemState,
        board: targetBoard,
        sheet: sheetsByBoard[targetBoard][0]!.id,
        highlight_designators: [des],
      };
      return schemState;
    }),
    searchDesignators: vi.fn(() => []),
    setThemeAppearance: vi.fn(),
    exportPngDataUrl: exportSchematicSpy,
    destroy: vi.fn(),
  };

  const shell = new HardwareViewerShell({
    container: container as unknown as HTMLElement,
    doc: doc as unknown as Document,
    initialParams: options.initialHash ? parseViewerHashParams(options.initialHash) : undefined,
    createScene3D: () => scene3D,
    createSchematicViewer: () => schematicViewer,
    agentBridge: {
      registerGlobal: options.registerGlobal ?? false,
      enableBrokerSync: options.enableBrokerSync ?? false,
      caller: options.caller,
      createChannel: options.channel ? () => options.channel! : () => null,
      pollIntervalMs: 0,
    },
  });

  return {
    shell,
    scene3D,
    schematicViewer,
    loadModelSpy,
    renderFrameSpy,
    capture3dSpy,
    exportSchematicSpy,
    doc,
    container,
  };
}

describe("ViewerStateV1 schema validation & payload extraction", () => {
  it("validates canonical ViewerStateV1 and rejects invalid schema_version, revision, or traversal fields", () => {
    const valid = createDefaultViewerState({
      revision: 3,
      applied_revision: 2,
      mode: "split",
      model: { asset_id: "docked_pair", variant: "component_granular", revision_tag: "rev-a" },
      camera: { azimuth_deg: 45, elevation_deg: 25, distance_mm: 240, target: [0, 10, 20] },
      blowout: { mode: "full_blowout", factor: 0.75, show_cables: true },
      selection: { selected: ["OwO_Terminal_U1_ESP32"], isolated: [], hidden: [], xray: [] },
      schematic: {
        board: "terminal",
        sheet: "sheet-1-power-usb-hub",
        zoom: 2.5,
        pan: { x: 10, y: -20 },
        highlight_designators: ["U1", "J1"],
      },
    });
    expect(validateViewerStateV1(valid)).toEqual(valid);

    expect(() => validateViewerStateV1({ ...valid, schema_version: 2 })).toThrow(/schema_version/i);
    expect(() =>
      validateViewerStateV1({ ...valid, revision: 2, applied_revision: 3 }),
    ).toThrow(/revision/i);
    expect(() =>
      validateViewerStateV1({
        ...valid,
        model: { asset_id: "../etc/passwd", variant: "real_cad" },
      }),
    ).toThrow(/asset_id/i);
    expect(() =>
      validateViewerStateV1({
        ...valid,
        selection: { ...valid.selection, selected: ["bad/../part"] },
      }),
    ).toThrow(/partId/i);
  });

  it("extracts ViewerStateV1 from OwO state.delta, state.watch snapshots, and direct broker envelopes", () => {
    const state = createDefaultViewerState({ revision: 5, applied_revision: 4, mode: "schematic" });

    // Direct state
    expect(extractViewerStateFromPayload(state)?.revision).toBe(5);

    // Broker /api/svc/hardware/viewer_get_state response envelope
    expect(extractViewerStateFromPayload({ ok: true, result: { viewer_state: state } })?.revision).toBe(5);

    // owod state.delta envelope
    expect(
      extractViewerStateFromPayload({
        method: "state.delta",
        params: {
          service_id: "hardware",
          key: "viewer_state",
          removed: false,
          payload: state,
          updated_at_unix_ms: 1700000000000,
        },
      })?.revision,
    ).toBe(5);

    // Unrelated service_id or removed entry is ignored
    expect(
      extractViewerStateFromPayload({
        method: "state.delta",
        params: {
          service_id: "other",
          key: "viewer_state",
          removed: false,
          payload: state,
          updated_at_unix_ms: 1700000000000,
        },
      }),
    ).toBeNull();
    expect(
      extractViewerStateFromPayload({
        method: "state.delta",
        params: {
          service_id: "hardware",
          key: "viewer_state",
          removed: true,
          payload: state,
          updated_at_unix_ms: 1700000000000,
        },
      }),
    ).toBeNull();

    // state.watch snapshot
    expect(
      extractViewerStateFromPayload({
        method: "state.watch",
        result: {
          snapshot: [
            {
              service_id: "hardware",
              key: "viewer_state",
              payload: state,
              updated_at_unix_ms: 1700000000000,
            },
          ],
        },
      })?.mode,
    ).toBe("schematic");
  });
});

describe("ViewerAgentBridge — OwO Mux sync, monotonic revisions, offline degradation & window.__OWO_VIEWER__", () => {
  afterEach(() => {
    delete (globalThis as { __OWO_VIEWER__?: unknown }).__OWO_VIEWER__;
    if (typeof window !== "undefined") {
      delete (window as unknown as { __OWO_VIEWER__?: unknown }).__OWO_VIEWER__;
    }
  });

  it("registers typed window.__OWO_VIEWER__ API and round-trips view, camera, blowout, selection, schematic, reset, and screenshot", async () => {
    const h = createFakeShellHarness({ registerGlobal: true });
    await h.shell.ready();

    const api = (globalThis as unknown as { __OWO_VIEWER__?: OwOViewerAgentApi }).__OWO_VIEWER__;
    expect(api).toBeDefined();
    if (!api) return;

    const afterView = await api.setView("split", "docked_components");
    expect(afterView.mode).toBe("split");
    expect(afterView.model).toEqual({ asset_id: "docked_pair", variant: "component_granular" });
    expect(h.loadModelSpy).toHaveBeenCalledWith("docked_components");

    const afterPreset = await api.setCamera({ preset: "pogo_dock" });
    expect(afterPreset.camera).toEqual({ preset: "pogo_dock" });

    const afterExplicit = await api.setCamera({
      position: [120, -140, 80],
      target: [0, 12, 22],
      fov: 36,
    });
    expect(afterExplicit.camera).toEqual({
      position: [120, -140, 80],
      target: [0, 12, 22],
      fov: 36,
    });

    const afterSpherical = await api.setCamera({
      azimuth_deg: 35,
      elevation_deg: 20,
      distance_mm: 210,
      target: [0, 10, 20],
    });
    expect(afterSpherical.camera).toEqual({
      azimuth_deg: 35,
      elevation_deg: 20,
      distance_mm: 210,
      target: [0, 10, 20],
    });

    const afterBlowout = await api.setBlowout({
      mode: "full_blowout",
      factor: 0.85,
      show_cables: true,
    });
    expect(afterBlowout.blowout).toEqual({
      mode: "full_blowout",
      factor: 0.85,
      show_cables: true,
    });

    const afterSelection = await api.selectParts({
      selected: ["OwO_Terminal_U1_ESP32"],
      xray: ["OwO_Pad_U1_RP2040"],
    });
    expect(afterSelection.selection.selected).toEqual(["OwO_Terminal_U1_ESP32"]);
    expect(afterSelection.selection.xray).toEqual(["OwO_Pad_U1_RP2040"]);

    const afterSchematic = await api.setSchematic({
      board: "terminal",
      sheet: "sheet-2-mcu-display",
      zoom: 2.25,
      pan: { x: 40, y: -15 },
      highlight_designators: ["U2"],
    });
    expect(afterSchematic.schematic).toEqual({
      board: "terminal",
      sheet: "sheet-2-mcu-display",
      zoom: 2.25,
      pan: { x: 40, y: -15 },
      highlight_designators: ["U2"],
    });

    // waitForIdle resolves to current validated state
    const idleState = await api.waitForIdle();
    expect(idleState.applied_revision).toBe(idleState.revision);

    // capturePngDataUrl works in 3d and schematic modes
    await api.setView("3d");
    const png3d = await api.capturePngDataUrl();
    expect(png3d.startsWith("data:image/png;base64,")).toBe(true);
    expect(parsePngDataUrl(png3d).byteLength).toBe(SAMPLE_PNG_BYTES.byteLength);

    await api.setView("schematic");
    const pngSchem = await api.capturePngDataUrl({ width: 800, height: 600 });
    expect(pngSchem.startsWith("data:image/png;base64,")).toBe(true);

    // reset restores defaults
    const afterReset = await api.reset();
    expect(afterReset.mode).toBe("3d");
    expect(afterReset.blowout).toEqual({ mode: "assembled", factor: 0, show_cables: false });
    expect(afterReset.selection).toEqual({ selected: [], isolated: [], hidden: [], xray: [] });

    h.shell.dispose();
    expect((globalThis as { __OWO_VIEWER__?: unknown }).__OWO_VIEWER__).toBeUndefined();
  });

  it("syncs via OwOUI.call + BroadcastChannel('owo-state'), enforces monotonic revisions, and acknowledges applied_revision", async () => {
    const channel = new FakeBroadcastChannel(VIEWER_STATE_BROADCAST_CHANNEL);
    const ackCalls: Array<{ endpoint: string; body: unknown }> = [];
    const rev2 = createDefaultViewerState({
      revision: 2,
      applied_revision: 0,
      mode: "split",
      model: { asset_id: "docked_pair", variant: "component_granular" },
      blowout: { mode: "cutaway", factor: 0.6, show_cables: true },
    });

    const caller = vi.fn(async (endpoint: string, body?: unknown) => {
      if (endpoint === VIEWER_GET_STATE_ENDPOINT) {
        return { ok: true, result: { viewer_state: rev2 } };
      }
      if (endpoint === VIEWER_ACK_STATE_ENDPOINT) {
        ackCalls.push({ endpoint, body });
        return { ok: true };
      }
      throw new Error(`Unexpected endpoint: ${endpoint}`);
    });

    const h = createFakeShellHarness({
      enableBrokerSync: true,
      caller,
      channel,
    });
    await h.shell.ready();
    const bridge = h.shell.getAgentBridge();
    await bridge.syncNow();

    expect(bridge.getState().revision).toBe(2);
    expect(bridge.getState().applied_revision).toBe(2);
    expect(bridge.getState().mode).toBe("split");
    expect(bridge.getState().blowout.mode).toBe("cutaway");
    expect(ackCalls.some((c) => (c.body as { applied_revision?: number })?.applied_revision === 2)).toBe(true);

    // Stale revision 1 over BroadcastChannel MUST be ignored (monotonic invariant)
    const staleRev1 = createDefaultViewerState({
      revision: 1,
      applied_revision: 0,
      mode: "3d",
      blowout: { mode: "assembled", factor: 0, show_cables: false },
    });
    channel.emit({
      method: "state.delta",
      params: {
        service_id: "hardware",
        key: "viewer_state",
        removed: false,
        payload: staleRev1,
        updated_at_unix_ms: 1700000000001,
      },
    });
    await bridge.waitForIdle();
    expect(bridge.getState().revision).toBe(2);
    expect(bridge.getState().mode).toBe("split");

    // Newer revision 4 over BroadcastChannel MUST be applied and acknowledged
    const newerRev4 = createDefaultViewerState({
      revision: 4,
      applied_revision: 2,
      mode: "schematic",
      schematic: {
        board: "pad",
        sheet: "sheet-1-power-usb-pogo",
        zoom: 1.5,
        pan: { x: 5, y: 10 },
        highlight_designators: ["U1"],
      },
    });
    channel.emit({
      method: "state.delta",
      params: {
        service_id: "hardware",
        key: "viewer_state",
        removed: false,
        payload: newerRev4,
        updated_at_unix_ms: 1700000000002,
      },
    });
    await bridge.waitForIdle();
    expect(bridge.getState().revision).toBe(4);
    expect(bridge.getState().applied_revision).toBe(4);
    expect(bridge.getState().mode).toBe("schematic");
    expect(bridge.getState().schematic.board).toBe("pad");
    expect(ackCalls.some((c) => (c.body as { applied_revision?: number })?.applied_revision === 4)).toBe(true);

    h.shell.dispose();
    expect(channel.closed).toBe(true);
  });

  it("degrades gracefully to local-only mode when owo-hw-broker is absent or rejects", async () => {
    const failingCaller = vi.fn(async () => {
      throw new Error("owo-hw-broker offline");
    });
    const h = createFakeShellHarness({
      enableBrokerSync: true,
      caller: failingCaller,
    });
    await h.shell.ready();
    const bridge = h.shell.getAgentBridge();

    // syncNow should not throw when broker is unavailable
    await expect(bridge.syncNow()).resolves.toBeNull();
    expect(bridge.isBrokerConnected()).toBe(false);

    // Local API calls still work deterministically
    const state = await bridge.setView("schematic");
    expect(state.mode).toBe("schematic");
    expect(state.revision).toBeGreaterThanOrEqual(1);
    expect(state.applied_revision).toBe(state.revision);

    h.shell.dispose();
  });

  it("serializes concurrent local mutations without clobbering state or reusing revisions", async () => {
    const h = createFakeShellHarness({ registerGlobal: true });
    await h.shell.ready();
    const api = (globalThis as unknown as { __OWO_VIEWER__?: OwOViewerAgentApi }).__OWO_VIEWER__;
    expect(api).toBeDefined();
    if (!api) return;

    const [r1, r2, r3] = await Promise.all([
      api.setView("split", "docked_components"),
      api.setBlowout({ mode: "full_blowout", factor: 0.75, show_cables: true }),
      api.setCamera({ preset: "pogo_dock" }),
    ]);

    expect(r1.revision).toBe(1);
    expect(r2.revision).toBe(2);
    expect(r3.revision).toBe(3);
    expect(r3.mode).toBe("split");
    expect(r3.blowout).toEqual({ mode: "full_blowout", factor: 0.75, show_cables: true });
    expect(r3.camera).toEqual({ preset: "pogo_dock" });

    h.shell.dispose();
  });

  it("hydrates deep-link hash params into ViewerAgentBridge state cleanly", async () => {
    const h = createFakeShellHarness({
      initialHash:
        "#viewer?mode=split&model=docked_components&blowout=full_blowout&factor=0.5&preset=pogo_dock&board=pad&sheet=sheet-1-power-usb-pogo",
    });
    await h.shell.ready();
    const state = h.shell.getAgentBridge().getState();
    expect(state.mode).toBe("split");
    expect(state.model).toEqual({ asset_id: "docked_pair", variant: "component_granular" });
    expect(state.blowout.mode).toBe("full_blowout");
    expect(state.blowout.factor).toBe(0.5);
    expect(state.camera).toEqual({ preset: "pogo_dock" });
    expect(state.schematic.board).toBe("pad");
    h.shell.dispose();
  });
});

describe("screenshot.ts — 3D, Schematic, and Split composite PNG capture + HUD toggle", () => {
  it("hides HUD during capture and restores it afterward, and composites split mode side-by-side", async () => {
    const hudStates: boolean[] = [];
    const target: ViewerScreenshotTarget = {
      getMode: () => "split",
      setHudHidden: (hidden: boolean) => {
        hudStates.push(hidden);
      },
      capture3dPngDataUrl: () => SAMPLE_PNG_DATA_URL,
      exportSchematicPngDataUrl: async () => SAMPLE_PNG_DATA_URL,
    };

    const compositeSpy = vi.fn(async (left: string, right: string, width: number, height: number) => {
      expect(left).toBe(SAMPLE_PNG_DATA_URL);
      expect(right).toBe(SAMPLE_PNG_DATA_URL);
      expect(width).toBe(1280);
      expect(height).toBe(720);
      return SAMPLE_PNG_DATA_URL;
    });

    const result = await captureViewerScreenshot(target, {
      width: 1280,
      height: 720,
      hideHud: true,
      compositeSplitImages: compositeSpy,
    });
    expect(result.mode).toBe("split");
    expect(result.width).toBe(1280);
    expect(result.height).toBe(720);
    expect(result.dataUrl).toBe(SAMPLE_PNG_DATA_URL);
    expect(compositeSpy).toHaveBeenCalledTimes(1);
    expect(hudStates).toEqual([true, false]);
  });

  it("rejects non-PNG or malformed data URLs in parsePngDataUrl", () => {
    expect(() => parsePngDataUrl("data:image/jpeg;base64,AAAA")).toThrow(/PNG/i);
    expect(() => parsePngDataUrl("data:image/png;base64,bm90LWEtcG5n")).toThrow(/magic/i);
  });
});

describe("viewer-capture.mjs — offline CLI flags, path-traversal guard, 0700/0600 perms & dry-run smoke", () => {
  let tempRoot: string | null = null;

  afterEach(() => {
    if (tempRoot) {
      rmSync(tempRoot, { recursive: true, force: true });
      tempRoot = null;
    }
  });

  it("parses CLI flags into a valid ViewerStateV1 payload", () => {
    const parsed = parseCaptureCliArgs([
      "--mode",
      "split",
      "--model",
      "docked_components",
      "--azimuth",
      "45",
      "--elevation",
      "25",
      "--distance",
      "220",
      "--blowout",
      "full_blowout",
      "--factor",
      "0.75",
      "--board",
      "terminal",
      "--sheet",
      "sheet-1-power-usb-hub",
      "--highlight",
      "U1,J1",
      "--width",
      "1024",
      "--height",
      "576",
      "--dry-run",
    ]);

    const state = buildStateFromCliFlags(parsed);
    expect(validateViewerStateV1(state)).toEqual(state);
    expect(state.mode).toBe("split");
    expect(state.model).toEqual({ asset_id: "docked_pair", variant: "component_granular" });
    expect(state.camera).toEqual({
      azimuth_deg: 45,
      elevation_deg: 25,
      distance_mm: 220,
      target: [0, 12, 22],
    });
    expect(state.blowout).toEqual({ mode: "full_blowout", factor: 0.75, show_cables: false });
    expect(state.schematic.highlight_designators).toEqual(["U1", "J1"]);
    expect(parsed.dryRun).toBe(true);
  });

  it("rejects path traversal, NUL bytes, non-PNG extensions, and out-of-root output paths", () => {
    tempRoot = mkdtempSync(join(tmpdir(), "owo-capture-test-"));
    expect(() => validateCaptureOutputPath("../escape.png", [tempRoot!])).toThrow(/traversal|outside/i);
    expect(() => validateCaptureOutputPath(join(tempRoot, "bad\0.png"), [tempRoot])).toThrow(/NUL|invalid/i);
    expect(() => validateCaptureOutputPath(join(tempRoot, "not-png.jpg"), [tempRoot])).toThrow(/\.png/i);
    expect(() => validateCaptureOutputPath("/etc/passwd.png", [tempRoot])).toThrow(/outside/i);

    const safe = validateCaptureOutputPath(join(tempRoot, "sub", "shot.png"), [tempRoot]);
    expect(safe).toBe(resolve(tempRoot, "sub", "shot.png"));

    // Dangling symlink inside allowed root must be rejected
    const danglingLink = join(tempRoot, "dangling.png");
    symlinkSync(join(tempRoot, "nonexistent-target.png"), danglingLink);
    expect(() => validateCaptureOutputPath(danglingLink, [tempRoot!])).toThrow(/symlink/i);

    // Spherical bounds & plinth normalization & highlight deduplication
    expect(() =>
      buildStateFromCliFlags(parseCaptureCliArgs(["--elevation", "95"])),
    ).toThrow(/elevation/i);
    expect(() =>
      buildStateFromCliFlags(parseCaptureCliArgs(["--distance", "5"])),
    ).toThrow(/distance/i);
    const plinthState = buildStateFromCliFlags(
      parseCaptureCliArgs(["--preset", "plinth", "--highlight", "U1,J1,U1"]),
    );
    expect(validateViewerStateV1(plinthState)).toEqual(plinthState);
    expect("position" in plinthState.camera).toBe(true);
    expect(plinthState.schematic.highlight_designators).toEqual(["U1", "J1"]);
  });

  it("writes 0600 PNG inside 0700 directory and returns { path, width, height, revision, sha256 }", async () => {
    tempRoot = mkdtempSync(join(tmpdir(), "owo-capture-write-"));
    const outDir = join(tempRoot, "viewer-screenshots");
    const outPath = join(outDir, "test-shot.png");

    const written = writeSecurePngFile(outPath, SAMPLE_PNG_BYTES, [tempRoot]);
    expect(written.path).toBe(outPath);
    expect(written.sha256).toBe(createHash("sha256").update(SAMPLE_PNG_BYTES).digest("hex"));

    const dirMode = statSync(outDir).mode & 0o777;
    const fileMode = statSync(outPath).mode & 0o777;
    expect(dirMode).toBe(0o700);
    expect(fileMode).toBe(0o600);

    // Smoke test runViewerCapture with mocked capture transport
    const smokeOut = join(outDir, "smoke.png");
    const result = await runViewerCapture(
      ["--mode", "3d", "--preset", "pogo_dock", "--out", smokeOut, "--width", "640", "--height", "480"],
      {
        allowedOutputRoots: [tempRoot],
        captureFn: async () => ({
          pngBytes: SAMPLE_PNG_BYTES,
          width: 640,
          height: 480,
          revision: 1,
        }),
      },
    );
    expect(result).toEqual({
      path: smokeOut,
      width: 640,
      height: 480,
      revision: 1,
      sha256: createHash("sha256").update(SAMPLE_PNG_BYTES).digest("hex"),
    });
    expect(statSync(smokeOut).mode & 0o777).toBe(0o600);
  });
});

describe("Security ratchets — zero WebSockets, zero innerHTML, zero localStorage in viewer modules", () => {
  it("contains zero WebSocket, innerHTML, or localStorage references across host/web/src/viewer/", () => {
    const viewerDir = resolve(import.meta.dirname, "../src/viewer");
    const files = readdirSync(viewerDir, { encoding: "utf8" }).filter((f) => f.endsWith(".ts"));
    for (const file of files) {
      const content = readFileSync(join(viewerDir, file), "utf8");
      expect(content, `${file} must not use WebSocket`).not.toMatch(/\bWebSocket\b/);
      expect(content, `${file} must not use innerHTML`).not.toMatch(/\binnerHTML\b/);
      expect(content, `${file} must not use localStorage`).not.toMatch(/\blocalStorage\b/);
    }
  });
});

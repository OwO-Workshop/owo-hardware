import { describe, expect, it, vi } from "vitest";
import {
  HardwareViewerShell,
  findPartIdsForDesignator,
  formatViewerHashParams,
  inferBoardForPart,
  parseViewerHashParams,
  type ViewerScene3DLike,
  type ViewerSchematicLike,
} from "../src/viewer/viewer-shell.js";
import type { PartRecord, PartSelectionEvent, ViewerSelectionState } from "../src/viewer/part-inspector.js";
import type { ViewerBlowoutState } from "../src/viewer/blowout-controller.js";
import type { ViewerCameraState } from "../src/viewer/camera-controller.js";
import type { ViewerStateV1 } from "../src/viewer/scene-3d.js";
import type {
  SchematicBoardId,
  SchematicDesignatorEntry,
  SchematicSheetMetadata,
  SchematicViewportState,
} from "../src/viewer/schematic-viewer.js";

class FakeDomElement {
  public readonly tagName: string;
  public className = "";
  public textContent = "";
  public value = "";
  public type = "";
  public hidden = false;
  public disabled = false;
  public checked = false;
  public min = "";
  public max = "";
  public step = "";
  public placeholder = "";
  public readonly dataset: Record<string, string> = {};
  public readonly attrs = new Map<string, string>();
  public readonly children: FakeDomElement[] = [];
  public parentElement: FakeDomElement | null = null;
  public readonly listeners = new Map<string, Array<(event: unknown) => void>>();
  public readonly ownerDocument: FakeDomDocument;

  public constructor(tagName: string, doc: FakeDomDocument) {
    this.tagName = tagName.toUpperCase();
    this.ownerDocument = doc;
  }

  public setAttribute(name: string, value: string): void {
    this.attrs.set(name, value);
    if (name === "class") this.className = value;
    if (name === "type") this.type = value;
    if (name === "placeholder") this.placeholder = value;
    if (name.startsWith("data-")) {
      const camel = name
        .slice(5)
        .replace(/-([a-z])/g, (_, ch: string) => ch.toUpperCase());
      this.dataset[camel] = value;
    }
  }

  public getAttribute(name: string): string | null {
    if (name === "class") return this.className || this.attrs.get("class") || null;
    return this.attrs.get(name) ?? null;
  }

  public appendChild(child: FakeDomElement): FakeDomElement {
    child.parentElement = this;
    this.children.push(child);
    return child;
  }

  public removeChild(child: FakeDomElement): FakeDomElement {
    const idx = this.children.indexOf(child);
    if (idx >= 0) {
      this.children.splice(idx, 1);
      child.parentElement = null;
    }
    return child;
  }

  public get firstChild(): FakeDomElement | null {
    return this.children[0] ?? null;
  }

  public replaceChildren(...nodes: FakeDomElement[]): void {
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

  public dispatch(type: string, event: unknown = {}): void {
    for (const listener of this.listeners.get(type) ?? []) {
      listener(event);
    }
  }

  public querySelectorAll(selector: string): FakeDomElement[] {
    const out: FakeDomElement[] = [];
    const cls = selector.startsWith(".") ? selector.slice(1) : null;
    const walk = (node: FakeDomElement): void => {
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

class FakeDomDocument {
  public readonly documentElement = new FakeDomElement("html", this);
  public createElement(tag: string): FakeDomElement {
    return new FakeDomElement(tag, this);
  }
}

function makePart(overrides: Partial<PartRecord> & { readonly id: string }): PartRecord {
  return {
    id: overrides.id,
    name: overrides.name ?? overrides.id,
    designator: overrides.designator ?? null,
    mpn: overrides.mpn ?? null,
    valueOrSpec: overrides.valueOrSpec ?? null,
    subsystem: overrides.subsystem ?? "OwO Terminal V3",
    category: overrides.category ?? "ic",
    collection: overrides.collection ?? null,
    mountSide: overrides.mountSide ?? "top",
    bboxSizeMm: overrides.bboxSizeMm ?? [10, 10, 2],
  };
}

describe("Viewer deep-link hash parsing and formatting", () => {
  it("parses valid #viewer?mode=...&model=...&blowout=...&factor=...&preset=...&board=...&sheet=...&designator=...", () => {
    const parsed = parseViewerHashParams(
      "#viewer?mode=split&model=docked_components&blowout=full_blowout&factor=0.75&preset=pogo_dock&board=terminal&sheet=sheet-1-power-usb-hub&designator=U1&cables=true",
    );
    expect(parsed).toEqual({
      mode: "split",
      model: "docked_components",
      blowout: "full_blowout",
      factor: 0.75,
      preset: "pogo_dock",
      board: "terminal",
      sheet: "sheet-1-power-usb-hub",
      designator: "U1",
      showCables: true,
    });

    const formatted = formatViewerHashParams(parsed);
    expect(formatted.startsWith("#viewer?")).toBe(true);
    expect(parseViewerHashParams(formatted)).toEqual(parsed);
  });

  it("rejects invalid, out-of-range, and traversal hash params fail-closed", () => {
    const parsed = parseViewerHashParams(
      "#viewer?mode=evil&model=../etc/passwd&blowout=explode&factor=99&preset=javascript:alert(1)&board=other&sheet=../secret&designator=<script>",
    );
    expect(parsed).toEqual({});
  });

  it("returns empty params for bare #viewer or unrelated hashes", () => {
    expect(parseViewerHashParams("#viewer")).toEqual({});
    expect(parseViewerHashParams("#terminal")).toEqual({});
    expect(parseViewerHashParams("")).toEqual({});
  });
});

describe("3D <-> Schematic designator cross-probing helpers", () => {
  const parts: readonly PartRecord[] = [
    makePart({ id: "OwO_Terminal_U1_ESP32", designator: "U1", subsystem: "OwO Terminal V3" }),
    makePart({ id: "OwO_Pad_U1_RP2040", designator: "U1", subsystem: "OwO Pad" }),
    makePart({ id: "OwO_Terminal_J1_USBC", designator: "J1", subsystem: "OwO Terminal V3" }),
  ];

  it("infers terminal vs pad board from part id/subsystem", () => {
    expect(inferBoardForPart(parts[0]!)).toBe("terminal");
    expect(inferBoardForPart(parts[1]!)).toBe("pad");
  });

  it("disambiguates shared designators (U1) by board when provided", () => {
    expect(findPartIdsForDesignator(parts, "U1", "terminal")).toEqual(["OwO_Terminal_U1_ESP32"]);
    expect(findPartIdsForDesignator(parts, "U1", "pad")).toEqual(["OwO_Pad_U1_RP2040"]);
    expect(findPartIdsForDesignator(parts, "u1")).toEqual([
      "OwO_Terminal_U1_ESP32",
      "OwO_Pad_U1_RP2040",
    ]);
    expect(findPartIdsForDesignator(parts, "R999", "terminal")).toEqual([]);
  });
});

describe("HardwareViewerShell unified workspace & live cross-probing", () => {
  function createHarness() {
    const doc = new FakeDomDocument();
    const container = doc.createElement("div");

    const parts: readonly PartRecord[] = [
      makePart({ id: "OwO_Terminal_U1_ESP32", designator: "U1", mpn: "ESP32-S3-WROOM-1-N16R8", subsystem: "OwO Terminal V3" }),
      makePart({ id: "OwO_Pad_U1_RP2040", designator: "U1", mpn: "RP2040", subsystem: "OwO Pad" }),
    ];

    let selectionState: ViewerSelectionState = { selected: [], isolated: [], hidden: [], xray: [] };
    let blowoutState: ViewerBlowoutState = { mode: "assembled", factor: 0, show_cables: false };
    let cameraState: ViewerCameraState = { preset: "hero" };
    let on3dSelection: ((event: PartSelectionEvent) => void) | undefined;
    let onSchemClick: ((entry: SchematicDesignatorEntry, board: SchematicBoardId) => void) | undefined;

    const loadModelSpy = vi.fn(async () => undefined);
    const applyCameraSpy = vi.fn((next: ViewerCameraState) => {
      cameraState = next;
    });
    const applyBlowoutSpy = vi.fn((next: ViewerBlowoutState) => {
      blowoutState = next;
    });
    const selectPartSpy = vi.fn((partId: string) => {
      selectionState = { ...selectionState, selected: [partId] };
      const part = parts.find((p) => p.id === partId) ?? null;
      const ev: PartSelectionEvent = {
        selectedIds: [partId],
        primaryPart: part,
        designators: part?.designator ? [part.designator] : [],
      };
      on3dSelection?.(ev);
      return ev;
    });

    const applyViewerStateSpy = vi.fn(async (st: ViewerStateV1) => {
      blowoutState = st.blowout;
      cameraState = st.camera;
      return { ...st, applied_revision: st.revision };
    });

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
      applyViewerState: applyViewerStateSpy,
      getViewerState: () => ({
        schema_version: 1,
        revision: 0,
        applied_revision: 0,
        mode: "3d",
        model: { asset_id: "docked_pair", variant: "component_granular" },
        camera: cameraState,
        blowout: blowoutState,
        selection: selectionState,
        schematic: {
          board: "terminal",
          sheet: "sheet-1-power-usb-hub",
          zoom: 1,
          pan: { x: 0, y: 0 },
          highlight_designators: [],
        },
      }),
      cameraController: {
        applyCameraState: applyCameraSpy,
        getCameraState: () => cameraState,
      },
      blowoutController: {
        applyState: applyBlowoutSpy,
        getState: () => blowoutState,
      },
      partInspector: {
        getAllParts: () => parts,
        getPart: (id: string) => parts.find((p) => p.id === id),
        selectPart: selectPartSpy,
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
      renderDeterministicFrame: vi.fn(),
      dispose: vi.fn(),
    };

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

    const focusDesignatorSpy = vi.fn(async (des: string, board?: SchematicBoardId) => {
      const targetBoard = board ?? schemState.board;
      schemState = {
        ...schemState,
        board: targetBoard,
        sheet: sheetsByBoard[targetBoard][0]!.id,
        highlight_designators: [des],
      };
      return schemState;
    });

    const schematicViewer: ViewerSchematicLike = {
      loadManifest: vi.fn(async () => undefined),
      getSheets: (board: SchematicBoardId) => sheetsByBoard[board],
      getViewportState: () => schemState,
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
      fitToSheet: vi.fn(() => schemState),
      resetView: vi.fn(() => schemState),
      highlightDesignators: vi.fn((des: readonly string[]) => {
        schemState = { ...schemState, highlight_designators: [...des] };
        return schemState;
      }),
      focusDesignator: focusDesignatorSpy,
      searchDesignators: vi.fn(() => []),
      setThemeAppearance: vi.fn(),
      destroy: vi.fn(),
    };

    const shell = new HardwareViewerShell({
      container: container as unknown as HTMLElement,
      doc: doc as unknown as Document,
      createScene3D: (opts) => {
        on3dSelection = opts.onSelectionChange;
        return scene3D;
      },
      createSchematicViewer: (opts) => {
        onSchemClick = opts.onDesignatorClick;
        return schematicViewer;
      },
    });

    return {
      shell,
      container,
      scene3D,
      schematicViewer,
      focusDesignatorSpy,
      selectPartSpy,
      loadModelSpy,
      applyCameraSpy,
      applyBlowoutSpy,
      applyViewerStateSpy,
      trigger3dSelection: (partId: string) => selectPartSpy(partId),
      triggerSchemClick: (designator: string, board: SchematicBoardId) =>
        onSchemClick?.(
          {
            designator,
            value: "RP2040",
            mpn: "RP2040",
            manufacturer: "Raspberry Pi",
            footprint: "QFN-56",
            x: 100,
            y: 100,
            rotation: 0,
            inBom: true,
            dnp: false,
            sheet: sheetsByBoard[board][0]!.id,
            page: 1,
          },
          board,
        ),
    };
  }

  it("switches between 3d, schematic, and split modes and reflects state cleanly", async () => {
    const h = createHarness();
    await h.shell.ready();

    expect(h.shell.getMode()).toBe("3d");
    h.shell.setMode("split");
    expect(h.shell.getMode()).toBe("split");
    expect(h.shell.getViewerState().mode).toBe("split");

    h.shell.setMode("schematic");
    expect(h.shell.getMode()).toBe("schematic");
    expect(h.shell.getViewerState().mode).toBe("schematic");

    h.shell.dispose();
  });

  it("cross-probes bi-directionally between 3D PartInspector and SchematicViewer without re-entrancy loops", async () => {
    const h = createHarness();
    await h.shell.ready();
    h.shell.setMode("split");

    // 3D -> Schematic
    h.trigger3dSelection("OwO_Terminal_U1_ESP32");
    await Promise.resolve();
    expect(h.focusDesignatorSpy).toHaveBeenCalledTimes(1);
    expect(h.focusDesignatorSpy).toHaveBeenCalledWith("U1", "terminal");

    // Schematic -> 3D (Pad U1 selects OwO_Pad_U1_RP2040 and does NOT bounce back to focusDesignator)
    h.focusDesignatorSpy.mockClear();
    h.selectPartSpy.mockClear();
    h.triggerSchemClick("U1", "pad");
    await Promise.resolve();
    expect(h.scene3D.partInspector.getSelectionState().selected).toEqual(["OwO_Pad_U1_RP2040"]);
    expect(h.focusDesignatorSpy).not.toHaveBeenCalled();

    h.shell.dispose();
  });

  it("applies deep-link hash params to model, blowout, camera preset, and schematic sheet", async () => {
    const h = createHarness();
    await h.shell.ready();

    await h.shell.applyHashParams({
      mode: "split",
      model: "docked_components",
      blowout: "full_blowout",
      factor: 0.85,
      preset: "pogo_dock",
      board: "pad",
      sheet: "sheet-1-power-usb-pogo",
      designator: "U1",
      showCables: true,
    });

    expect(h.shell.getMode()).toBe("split");
    expect(h.loadModelSpy).toHaveBeenCalledWith("docked_components");
    expect(h.applyViewerStateSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        blowout: { mode: "full_blowout", factor: 0.85, show_cables: true },
      }),
      { instant: true },
    );
    expect(h.applyCameraSpy).toHaveBeenCalledWith({ preset: "pogo_dock" }, { instant: true });
    expect(h.focusDesignatorSpy).toHaveBeenCalledWith("U1", "pad");

    // Switching back to assembled without explicit factor resets factor to 0.0
    await h.shell.applyHashParams({ blowout: "assembled" });
    expect(h.applyViewerStateSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({
        blowout: { mode: "assembled", factor: 0.0, show_cables: true },
      }),
      { instant: true },
    );

    h.shell.dispose();
  });
});

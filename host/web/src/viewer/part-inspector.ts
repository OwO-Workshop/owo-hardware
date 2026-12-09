import * as THREE from "three";

export interface ComponentManifestBbox {
  readonly min_mm: readonly [number, number, number];
  readonly max_mm: readonly [number, number, number];
  readonly size_mm: readonly [number, number, number];
}

export interface RawComponentManifestEntry {
  readonly object_name: string;
  readonly designator?: string | null;
  readonly verbose_name?: string | null;
  readonly name?: string | null;
  readonly bom_mpn?: string | null;
  readonly mpn?: string | null;
  readonly value_or_spec?: string | null;
  readonly subsystem?: string | null;
  readonly category?: string | null;
  readonly collection?: string | null;
  readonly mount_side?: string | null;
  readonly bbox?: ComponentManifestBbox | null;
}

export interface ComponentsManifestDocument {
  readonly schema?: string;
  readonly assembly?: string;
  readonly components: readonly RawComponentManifestEntry[];
}

export interface PartRecord {
  readonly id: string;
  readonly name: string;
  readonly designator: string | null;
  readonly mpn: string | null;
  readonly valueOrSpec: string | null;
  readonly subsystem: string;
  readonly category: string;
  readonly collection: string | null;
  readonly mountSide: string | null;
  readonly bboxSizeMm: readonly [number, number, number] | null;
}

export interface PartTreeGroup {
  readonly subsystem: string;
  readonly parts: readonly PartRecord[];
}

export interface ViewerSelectionState {
  readonly selected: readonly string[];
  readonly isolated: readonly string[];
  readonly hidden: readonly string[];
  readonly xray: readonly string[];
}

export interface PartSelectionEvent {
  readonly selectedIds: readonly string[];
  readonly primaryPart: PartRecord | null;
  readonly designators: readonly string[];
}

export interface ResolvedPartRenderState {
  readonly visible: boolean;
  readonly xray: boolean;
  readonly selected: boolean;
}

export interface PartInspectorOptions {
  readonly onSelectionChange?: (event: PartSelectionEvent) => void;
}

const DESIGNATOR_REGEX = /^[A-Z]{1,6}[0-9]{1,5}[A-Z]?$/;

function cleanOptionalString(value: string | null | undefined): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const trimmed = value.trim();
  return trimmed.length > 0 ? trimmed : null;
}

export function normalizeComponentEntry(entry: RawComponentManifestEntry): PartRecord {
  const id = entry.object_name.trim();
  const name =
    cleanOptionalString(entry.verbose_name) ??
    cleanOptionalString(entry.name) ??
    id.replace(/_/g, " ");
  const mpn = cleanOptionalString(entry.bom_mpn) ?? cleanOptionalString(entry.mpn);
  const bboxSize = entry.bbox?.size_mm
    ? ([entry.bbox.size_mm[0], entry.bbox.size_mm[1], entry.bbox.size_mm[2]] as const)
    : null;

  return {
    id,
    name,
    designator: cleanOptionalString(entry.designator),
    mpn,
    valueOrSpec: cleanOptionalString(entry.value_or_spec),
    subsystem: cleanOptionalString(entry.subsystem) ?? "Uncategorized",
    category: cleanOptionalString(entry.category) ?? "component",
    collection: cleanOptionalString(entry.collection),
    mountSide: cleanOptionalString(entry.mount_side),
    bboxSizeMm: bboxSize,
  };
}

function computeObjectBboxSizeMm(obj: THREE.Object3D): readonly [number, number, number] | null {
  const box = new THREE.Box3().setFromObject(obj);
  if (box.isEmpty()) {
    return null;
  }
  const size = new THREE.Vector3();
  box.getSize(size);
  // glTF meters -> CAD mm (X=x, Y=z depth, Z=y height)
  return [
    Math.round(size.x * 1000 * 100) / 100,
    Math.round(size.z * 1000 * 100) / 100,
    Math.round(size.y * 1000 * 100) / 100,
  ];
}

function dedupe(items: readonly string[]): string[] {
  return [...new Set(items)];
}

function toggleInList(list: readonly string[], item: string): string[] {
  return list.includes(item) ? list.filter((x) => x !== item) : [...list, item];
}

export function resolvePartRenderState(
  partId: string,
  selection: ViewerSelectionState,
  blowoutVisible: boolean,
  blowoutXray: boolean,
): ResolvedPartRenderState {
  const isHidden = selection.hidden.includes(partId);
  const isExcludedByIsolation =
    selection.isolated.length > 0 && !selection.isolated.includes(partId);
  const visible = !isHidden && !isExcludedByIsolation && blowoutVisible;
  const xray = blowoutXray || selection.xray.includes(partId);
  const selected = selection.selected.includes(partId);
  return { visible, xray, selected };
}

export class PartInspector {
  private readonly onSelectionChange?: (event: PartSelectionEvent) => void;
  private readonly raycaster = new THREE.Raycaster();
  private readonly pointerNdc = new THREE.Vector2();
  private partsById = new Map<string, PartRecord>();
  private state: ViewerSelectionState = {
    selected: [],
    isolated: [],
    hidden: [],
    xray: [],
  };

  public constructor(options: PartInspectorOptions = {}) {
    this.onSelectionChange = options.onSelectionChange;
  }

  public loadManifest(
    manifest: ComponentsManifestDocument | null,
    sceneRoot?: THREE.Object3D,
  ): readonly PartRecord[] {
    this.partsById = new Map();

    if (manifest) {
      for (const entry of manifest.components) {
        if (!entry.object_name) {
          continue;
        }
        const record = normalizeComponentEntry(entry);
        if (record.bboxSizeMm === null && sceneRoot) {
          const obj = sceneRoot.getObjectByName(record.id);
          if (obj) {
            this.partsById.set(record.id, {
              ...record,
              bboxSizeMm: computeObjectBboxSizeMm(obj),
            });
            continue;
          }
        }
        this.partsById.set(record.id, record);
      }
    }

    if (sceneRoot) {
      this.indexSceneNodes(sceneRoot, false);
    }

    return this.getAllParts();
  }

  public indexSceneNodes(sceneRoot: THREE.Object3D, clearExisting = true): readonly PartRecord[] {
    if (clearExisting) {
      this.partsById = new Map();
    }
    sceneRoot.traverse((obj) => {
      if (!obj.name || obj === sceneRoot || this.partsById.has(obj.name)) {
        return;
      }
      if (!(obj instanceof THREE.Mesh) && obj.children.length === 0) {
        return;
      }
      const subsystem = obj.name.startsWith("OwO_Pad")
        ? "OwO Pad"
        : obj.name.startsWith("OwO_Terminal")
          ? "OwO Terminal V3"
          : obj.name.startsWith("USBC_Cable")
            ? "Cables"
            : "Assembly";
      this.partsById.set(obj.name, {
        id: obj.name,
        name: obj.name.replace(/_/g, " "),
        designator: null,
        mpn: null,
        valueOrSpec: null,
        subsystem,
        category: "assembly_part",
        collection: null,
        mountSide: null,
        bboxSizeMm: computeObjectBboxSizeMm(obj),
      });
    });
    return this.getAllParts();
  }

  public getPart(partId: string): PartRecord | undefined {
    return this.partsById.get(partId);
  }

  public getAllParts(): readonly PartRecord[] {
    return [...this.partsById.values()].sort((a, b) => a.id.localeCompare(b.id));
  }

  public getPartTree(): readonly PartTreeGroup[] {
    const groups = new Map<string, PartRecord[]>();
    for (const part of this.getAllParts()) {
      const existing = groups.get(part.subsystem);
      if (existing) {
        existing.push(part);
      } else {
        groups.set(part.subsystem, [part]);
      }
    }
    return [...groups.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([subsystem, parts]) => ({ subsystem, parts }));
  }

  public searchParts(query: string): readonly PartRecord[] {
    const needle = query.trim().toLowerCase();
    if (needle.length === 0) {
      return this.getAllParts();
    }
    return this.getAllParts().filter((part) => {
      const fields = [
        part.id,
        part.name,
        part.designator,
        part.mpn,
        part.valueOrSpec,
        part.subsystem,
        part.category,
        part.collection,
      ];
      return fields.some((field) => field !== null && field.toLowerCase().includes(needle));
    });
  }

  public selectPart(
    partId: string,
    options: { readonly additive?: boolean } = {},
  ): PartSelectionEvent {
    const nextSelected = options.additive
      ? toggleInList(this.state.selected, partId)
      : [partId];
    this.state = { ...this.state, selected: dedupe(nextSelected) };
    return this.emitSelection();
  }

  public clearSelection(): PartSelectionEvent {
    this.state = { ...this.state, selected: [] };
    return this.emitSelection();
  }

  public toggleHidden(partId: string): ViewerSelectionState {
    this.state = { ...this.state, hidden: toggleInList(this.state.hidden, partId) };
    return this.state;
  }

  public toggleIsolated(partId: string): ViewerSelectionState {
    this.state = { ...this.state, isolated: toggleInList(this.state.isolated, partId) };
    return this.state;
  }

  public toggleXray(partId: string): ViewerSelectionState {
    this.state = { ...this.state, xray: toggleInList(this.state.xray, partId) };
    return this.state;
  }

  public resetVisibility(): ViewerSelectionState {
    this.state = {
      selected: this.state.selected,
      isolated: [],
      hidden: [],
      xray: [],
    };
    return this.state;
  }

  public setSelectionState(next: ViewerSelectionState): ViewerSelectionState {
    const prevSelectedKey = this.state.selected.join("\0");
    this.state = {
      selected: dedupe(next.selected),
      isolated: dedupe(next.isolated),
      hidden: dedupe(next.hidden),
      xray: dedupe(next.xray),
    };
    if (this.state.selected.join("\0") !== prevSelectedKey) {
      this.emitSelection();
    }
    return this.state;
  }

  public getSelectionState(): ViewerSelectionState {
    return this.state;
  }

  public raycastPointer(
    ndcX: number,
    ndcY: number,
    camera: THREE.Camera,
    sceneRoot: THREE.Object3D,
  ): PartRecord | null {
    this.pointerNdc.set(ndcX, ndcY);
    this.raycaster.setFromCamera(this.pointerNdc, camera);
    const hits = this.raycaster.intersectObject(sceneRoot, true);

    for (const hit of hits) {
      if (!isObjectChainVisible(hit.object, sceneRoot)) {
        continue;
      }
      const matched = this.findNearestRegisteredPart(hit.object, sceneRoot);
      if (matched) {
        return matched;
      }
    }
    return null;
  }

  public renderInspectorPanel(container: HTMLElement, partId?: string | null): void {
    const doc = container.ownerDocument;
    while (container.firstChild) {
      container.removeChild(container.firstChild);
    }

    const targetId = partId ?? this.state.selected[0] ?? null;
    const part = targetId ? this.partsById.get(targetId) ?? null : null;

    if (!part) {
      const empty = doc.createElement("p");
      empty.className = "viewer-inspector-empty";
      empty.textContent = "Select a component in the 3D scene or part tree to inspect BOM details.";
      container.appendChild(empty);
      return;
    }

    const heading = doc.createElement("h3");
    heading.className = "viewer-inspector-title";
    heading.textContent = part.name;
    container.appendChild(heading);

    const list = doc.createElement("dl");
    list.className = "viewer-inspector-fields";
    const rows: readonly [string, string][] = [
      ["Node ID", part.id],
      ["Designator", part.designator ?? "—"],
      ["BOM MPN", part.mpn ?? "—"],
      ["Subsystem", part.subsystem],
      ["Category", part.category],
      ["Spec", part.valueOrSpec ?? "—"],
      [
        "Dimensions (mm)",
        part.bboxSizeMm
          ? `${part.bboxSizeMm[0].toFixed(2)} × ${part.bboxSizeMm[1].toFixed(2)} × ${part.bboxSizeMm[2].toFixed(2)}`
          : "—",
      ],
    ];

    for (const [label, value] of rows) {
      const dt = doc.createElement("dt");
      dt.textContent = label;
      const dd = doc.createElement("dd");
      dd.textContent = value;
      list.appendChild(dt);
      list.appendChild(dd);
    }

    container.appendChild(list);
  }

  private findNearestRegisteredPart(
    obj: THREE.Object3D,
    stopAt: THREE.Object3D,
  ): PartRecord | null {
    let cursor: THREE.Object3D | null = obj;
    while (cursor) {
      if (cursor.name) {
        const record = this.partsById.get(cursor.name);
        if (record) {
          return record;
        }
      }
      if (cursor === stopAt) {
        break;
      }
      cursor = cursor.parent;
    }
    return null;
  }

  private emitSelection(): PartSelectionEvent {
    const primaryId = this.state.selected[0];
    const primaryPart = primaryId ? this.partsById.get(primaryId) ?? null : null;
    const designators = dedupe(
      this.state.selected
        .map((id) => this.partsById.get(id)?.designator ?? null)
        .filter((d): d is string => d !== null && DESIGNATOR_REGEX.test(d)),
    );
    const event: PartSelectionEvent = {
      selectedIds: [...this.state.selected],
      primaryPart,
      designators,
    };
    this.onSelectionChange?.(event);
    return event;
  }
}

function isObjectChainVisible(obj: THREE.Object3D, stopAt: THREE.Object3D): boolean {
  let cursor: THREE.Object3D | null = obj;
  while (cursor) {
    if (!cursor.visible) {
      return false;
    }
    if (cursor === stopAt) {
      break;
    }
    cursor = cursor.parent;
  }
  return true;
}

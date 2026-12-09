import * as THREE from "three";

export type BlowoutMode = "assembled" | "cutaway" | "full_blowout" | "pcb_ic_blowout";

export const BLOWOUT_MODES: readonly BlowoutMode[] = [
  "assembled",
  "cutaway",
  "full_blowout",
  "pcb_ic_blowout",
];

export interface ViewerBlowoutState {
  readonly mode: BlowoutMode;
  readonly factor: number;
  readonly show_cables: boolean;
}

export interface BlowoutNodeOffset {
  readonly cadOffsetMm: readonly [number, number, number];
  readonly gltfOffsetM: readonly [number, number, number];
  readonly visible: boolean;
}

export interface BlowoutModeEntry {
  readonly nodes: Readonly<Record<string, BlowoutNodeOffset>>;
  readonly xrayNodes?: readonly string[];
}

export interface BlowoutModelEntry {
  readonly glbPath: string;
  readonly nodeCount: number;
  readonly sourceScript?: string;
  readonly xrayNodes?: readonly string[];
  readonly toggleableNodes?: {
    readonly cables?: readonly string[];
  };
  readonly modes: Readonly<Record<BlowoutMode, BlowoutModeEntry>>;
}

export interface BlowoutOffsetsDocument {
  readonly schemaVersion: number;
  readonly coordinateSystem: {
    readonly cad: string;
    readonly gltf: string;
    readonly cadToGltf: string;
  };
  readonly modes: readonly BlowoutMode[];
  readonly models: Readonly<Record<string, BlowoutModelEntry>>;
}

export interface ComputedNodeBlowoutPose {
  readonly positionM: readonly [number, number, number];
  readonly visible: boolean;
  readonly xray: boolean;
  readonly xrayOpacity: number;
}

const DEFAULT_CUTAWAY_XRAY_OPACITY = 0.22;
const CABLE_NODE_PREFIX = "USBC_Cable_";

export function clampBlowoutFactor(factor: number): number {
  if (!Number.isFinite(factor)) {
    throw new RangeError(`Blowout factor must be finite, received ${String(factor)}`);
  }
  return Math.min(1.0, Math.max(0.0, factor));
}

export function isCableNodeName(name: string, modelEntry?: BlowoutModelEntry): boolean {
  if (name.startsWith(CABLE_NODE_PREFIX)) {
    return true;
  }
  const cables = modelEntry?.toggleableNodes?.cables;
  return cables ? cables.includes(name) : false;
}

export function computeNodeBlowoutPose(
  restPositionM: readonly [number, number, number],
  offset: BlowoutNodeOffset | undefined,
  factor: number,
  options: {
    readonly isCable: boolean;
    readonly showCables: boolean;
    readonly isCutawayXray: boolean;
    readonly cutawayOpacity: number;
  },
): ComputedNodeBlowoutPose {
  const t = clampBlowoutFactor(factor);
  const dx = offset ? offset.gltfOffsetM[0] * t : 0;
  const dy = offset ? offset.gltfOffsetM[1] * t : 0;
  const dz = offset ? offset.gltfOffsetM[2] * t : 0;

  const baseVisible = offset ? offset.visible : true;
  const visible = options.isCable ? options.showCables : baseVisible;

  return {
    positionM: [restPositionM[0] + dx, restPositionM[1] + dy, restPositionM[2] + dz],
    visible,
    xray: options.isCutawayXray,
    xrayOpacity: options.isCutawayXray ? options.cutawayOpacity : 1.0,
  };
}

export function computeBlowoutFrame(
  modelEntry: BlowoutModelEntry,
  state: ViewerBlowoutState,
  restPositionsM: ReadonlyMap<string, readonly [number, number, number]>,
): ReadonlyMap<string, ComputedNodeBlowoutPose> {
  const modeEntry = modelEntry.modes[state.mode];
  if (!modeEntry) {
    throw new RangeError(`Unsupported blowout mode: ${String(state.mode)}`);
  }

  const clampedFactor = clampBlowoutFactor(state.factor);
  const isCutaway = state.mode === "cutaway";
  const cutawayXraySet = new Set<string>(
    isCutaway ? (modeEntry.xrayNodes ?? modelEntry.xrayNodes ?? []) : [],
  );
  // In cutaway mode, switching mode immediately makes shells translucent even at factor 0,
  // while intermediate factors in (0, 1] smoothly deepen translucency toward 0.22.
  const effectiveCutawayFactor = clampedFactor === 0 ? 1.0 : clampedFactor;
  const cutawayOpacity = 1.0 - (1.0 - DEFAULT_CUTAWAY_XRAY_OPACITY) * effectiveCutawayFactor;

  const result = new Map<string, ComputedNodeBlowoutPose>();
  const allNames = new Set<string>([
    ...restPositionsM.keys(),
    ...Object.keys(modeEntry.nodes),
  ]);

  for (const name of allNames) {
    const rest = restPositionsM.get(name) ?? ([0, 0, 0] as const);
    const offset = modeEntry.nodes[name];
    const pose = computeNodeBlowoutPose(rest, offset, clampedFactor, {
      isCable: isCableNodeName(name, modelEntry),
      showCables: state.show_cables,
      isCutawayXray: cutawayXraySet.has(name),
      cutawayOpacity,
    });
    result.set(name, pose);
  }

  return result;
}

export class BlowoutController {
  private state: ViewerBlowoutState;
  private modelEntry: BlowoutModelEntry | null = null;
  private boundNodes = new Map<string, THREE.Object3D>();
  private restPositionsM = new Map<string, readonly [number, number, number]>();
  private lastFrame: ReadonlyMap<string, ComputedNodeBlowoutPose> = new Map();

  public constructor(initialState: Partial<ViewerBlowoutState> = {}) {
    this.state = {
      mode: initialState.mode ?? "assembled",
      factor: clampBlowoutFactor(initialState.factor ?? 0.0),
      show_cables: initialState.show_cables ?? false,
    };
  }

  public bindSceneRoot(root: THREE.Object3D, modelEntry: BlowoutModelEntry): void {
    this.modelEntry = modelEntry;
    this.boundNodes = new Map();
    this.restPositionsM = new Map();

    const knownNames = new Set<string>();
    for (const modeEntry of Object.values(modelEntry.modes)) {
      for (const nodeName of Object.keys(modeEntry.nodes)) {
        knownNames.add(nodeName);
      }
    }
    root.traverse((obj) => {
      if (!obj.name) {
        return;
      }
      if (knownNames.has(obj.name) || isCableNodeName(obj.name, modelEntry)) {
        if (!this.boundNodes.has(obj.name)) {
          this.boundNodes.set(obj.name, obj);
          this.restPositionsM.set(obj.name, [obj.position.x, obj.position.y, obj.position.z]);
        }
      }
    });

    this.applyState(this.state);
  }

  public applyState(
    nextState: ViewerBlowoutState,
    applyVisuals = true,
  ): ReadonlyMap<string, ComputedNodeBlowoutPose> {
    this.state = {
      mode: nextState.mode,
      factor: clampBlowoutFactor(nextState.factor),
      show_cables: Boolean(nextState.show_cables),
    };

    if (!this.modelEntry) {
      this.lastFrame = new Map();
      return this.lastFrame;
    }

    const frame = computeBlowoutFrame(this.modelEntry, this.state, this.restPositionsM);
    this.lastFrame = frame;

    for (const [name, pose] of frame) {
      const node = this.boundNodes.get(name);
      if (!node) {
        continue;
      }
      node.position.set(pose.positionM[0], pose.positionM[1], pose.positionM[2]);
      if (applyVisuals) {
        node.visible = pose.visible;
      }
    }

    return frame;
  }

  public setMode(mode: BlowoutMode): ReadonlyMap<string, ComputedNodeBlowoutPose> {
    return this.applyState({ ...this.state, mode });
  }

  public setFactor(factor: number): ReadonlyMap<string, ComputedNodeBlowoutPose> {
    return this.applyState({ ...this.state, factor: clampBlowoutFactor(factor) });
  }

  public setShowCables(showCables: boolean): ReadonlyMap<string, ComputedNodeBlowoutPose> {
    return this.applyState({ ...this.state, show_cables: showCables });
  }

  public getState(): ViewerBlowoutState {
    return this.state;
  }

  public getLastFrame(): ReadonlyMap<string, ComputedNodeBlowoutPose> {
    return this.lastFrame;
  }

  public getRestPositionM(nodeName: string): readonly [number, number, number] | undefined {
    return this.restPositionsM.get(nodeName);
  }

  public reset(): void {
    this.applyState({ mode: "assembled", factor: 0.0, show_cables: false });
  }
}

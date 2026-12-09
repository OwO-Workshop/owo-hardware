import type { OwOControlCaller } from "../hardware-approval.js";
import { getGlobalOwOUICaller } from "../pad-hid-transport.js";
import {
  asRecord,
  defaultCreateChannel,
  isTrustedMessageEvent,
  type ThemeBroadcastChannelLike,
  type ThemeSyncDocumentLike,
  type ThemeSyncWindowLike,
} from "../hardware-ui/theme-sync.js";
import type { ViewerBlowoutState } from "./blowout-controller.js";
import { serializeCameraStateForSchema, type ViewerCameraState } from "./camera-controller.js";
import type { ViewerSelectionState } from "./part-inspector.js";
import {
  createDefaultViewerState,
  mapViewerModelToState,
  validateViewerStateV1,
  type ViewerMode,
  type ViewerModelId,
  type ViewerModelState,
  type ViewerSchematicState,
  type ViewerStateV1,
} from "./scene-3d.js";
import {
  captureViewerScreenshot,
  type ViewerScreenshotOptions,
  type ViewerScreenshotTarget,
} from "./screenshot.js";

export const VIEWER_STATE_BROADCAST_CHANNEL = "owo-state";
export const VIEWER_GET_STATE_ENDPOINT = "/api/svc/hardware/viewer_get_state";
export const VIEWER_ACK_STATE_ENDPOINT = "/api/svc/hardware/viewer_ack_state";
const DEFAULT_POLL_INTERVAL_MS = 1_500;
const VIEWER_STATE_TABLE_KEY = "viewer_state";

export interface OwOViewerAgentApi {
  getState(): ViewerStateV1;
  setView(mode: ViewerMode, model?: ViewerModelId | ViewerModelState): Promise<ViewerStateV1>;
  setCamera(camera: ViewerCameraState): Promise<ViewerStateV1>;
  setBlowout(blowout: Partial<ViewerBlowoutState>): Promise<ViewerStateV1>;
  selectParts(selection: Partial<ViewerSelectionState>): Promise<ViewerStateV1>;
  setSchematic(schematic: Partial<ViewerSchematicState>): Promise<ViewerStateV1>;
  applyState(state: ViewerStateV1): Promise<ViewerStateV1>;
  reset(): Promise<ViewerStateV1>;
  waitForIdle(): Promise<ViewerStateV1>;
  capturePngDataUrl(options?: ViewerScreenshotOptions): Promise<string>;
}

export interface ViewerBridgeHost extends ViewerScreenshotTarget {
  ready(): Promise<void>;
  getViewerState(): ViewerStateV1;
  applyFullViewerState(state: ViewerStateV1): Promise<ViewerStateV1>;
}

export interface ViewerAgentBridgeOptions {
  readonly host: ViewerBridgeHost;
  readonly registerGlobal?: boolean;
  readonly enableBrokerSync?: boolean;
  readonly caller?: OwOControlCaller;
  readonly createChannel?: (name: string) => ThemeBroadcastChannelLike | null;
  readonly win?: ThemeSyncWindowLike;
  readonly doc?: ThemeSyncDocumentLike;
  readonly pollIntervalMs?: number;
}

function tryValidateState(raw: unknown): ViewerStateV1 | null {
  try {
    return validateViewerStateV1(raw);
  } catch {
    return null;
  }
}

/**
 * Extracts a validated `ViewerStateV1` from:
 * - Direct `ViewerStateV1` object
 * - Broker `/api/svc/hardware/viewer_get_state` response (`{ ok, result: { viewer_state } }` or `{ result }`)
 * - `owod` `state.delta` (`service_id === "hardware"`, `key === "viewer_state"`, `removed === false`)
 * - `owod` `state.watch` snapshot containing a `hardware` / `viewer_state` entry
 */
export function extractViewerStateFromPayload(raw: unknown): ViewerStateV1 | null {
  const rec = asRecord(raw);
  if (!rec) {
    return null;
  }

  // 1. Direct ViewerStateV1
  if (rec.schema_version === 1) {
    return tryValidateState(rec);
  }

  // 2. owod state.delta envelope
  if (rec.method === "state.delta") {
    const params = asRecord(rec.params);
    if (
      params &&
      params.service_id === "hardware" &&
      params.key === VIEWER_STATE_TABLE_KEY &&
      params.removed === false
    ) {
      return tryValidateState(params.payload);
    }
    return null;
  }

  // 3. owod state.watch snapshot
  if (rec.method === "state.watch" || Array.isArray(rec.snapshot)) {
    const body = rec.method === "state.watch" ? asRecord(rec.result ?? rec.params) : rec;
    if (body && Array.isArray(body.snapshot)) {
      for (const entry of body.snapshot) {
        const entryRec = asRecord(entry);
        if (
          entryRec &&
          entryRec.service_id === "hardware" &&
          entryRec.key === VIEWER_STATE_TABLE_KEY
        ) {
          const parsed = tryValidateState(entryRec.payload);
          if (parsed) {
            return parsed;
          }
        }
      }
    }
    return null;
  }

  // 4. OwOUI.call / broker envelope ({ result: { viewer_state } } or { viewer_state })
  const directNested = asRecord(rec.viewer_state);
  if (directNested) {
    return tryValidateState(directNested);
  }
  const result = asRecord(rec.result);
  if (result) {
    if (result.schema_version === 1) {
      return tryValidateState(result);
    }
    const nested = asRecord(result.viewer_state);
    if (nested) {
      return tryValidateState(nested);
    }
  }
  return null;
}

function waitAnimationFrameSettle(): Promise<void> {
  if (typeof globalThis.requestAnimationFrame === "function") {
    return new Promise<void>((resolve) => {
      globalThis.requestAnimationFrame(() => {
        globalThis.requestAnimationFrame(() => resolve());
      });
    });
  }
  return Promise.resolve();
}

/**
 * Declarative `ViewerStateV1` controller & live `owod` / `owo-hw-broker` bridge for
 * `owo ui hardware/viewer` and standalone browser sessions (strict CSP, offline-safe).
 */
export class ViewerAgentBridge implements OwOViewerAgentApi {
  private readonly host: ViewerBridgeHost;
  private readonly registerGlobal: boolean;
  private readonly enableBrokerSync: boolean;
  private readonly injectedCaller?: OwOControlCaller;
  private readonly win?: ThemeSyncWindowLike;
  private readonly doc?: ThemeSyncDocumentLike;
  private readonly channel: ThemeBroadcastChannelLike | null;
  private readonly pollTimer: ReturnType<typeof setInterval> | null;
  private readonly onBroadcastMessage: (event: { readonly data: unknown }) => void;
  private readonly onWindowMessage: (rawEvent: unknown) => void;
  private readonly onFocus: () => void;
  private readonly onVisibilityChange: () => void;

  private revision = 0;
  private appliedRevision = 0;
  private brokerConnected = false;
  private pendingChain: Promise<void> = Promise.resolve();
  private disposed = false;

  public constructor(options: ViewerAgentBridgeOptions) {
    this.host = options.host;
    this.registerGlobal = options.registerGlobal ?? true;
    this.enableBrokerSync = options.enableBrokerSync ?? true;
    this.injectedCaller = options.caller;
    this.win =
      options.win ??
      (typeof window !== "undefined" ? (window as unknown as ThemeSyncWindowLike) : undefined);
    this.doc =
      options.doc ??
      (typeof document !== "undefined" ? (document as unknown as ThemeSyncDocumentLike) : undefined);

    this.onBroadcastMessage = (event) => {
      this.handleIncomingPayload(event?.data);
    };
    this.onWindowMessage = (rawEvent) => {
      const event = asRecord(rawEvent);
      if (!event || !isTrustedMessageEvent(event, this.win)) {
        return;
      }
      this.handleIncomingPayload(event.data);
    };
    this.onFocus = () => {
      void this.syncNow();
    };
    this.onVisibilityChange = () => {
      if (this.doc?.visibilityState === "visible") {
        void this.syncNow();
      }
    };

    if (this.enableBrokerSync) {
      this.channel = (options.createChannel ?? defaultCreateChannel)(
        VIEWER_STATE_BROADCAST_CHANNEL,
      );
      this.channel?.addEventListener("message", this.onBroadcastMessage);
      this.win?.addEventListener("message", this.onWindowMessage);
      this.win?.addEventListener("focus", this.onFocus);
      this.doc?.addEventListener("visibilitychange", this.onVisibilityChange);

      const pollIntervalMs = options.pollIntervalMs ?? DEFAULT_POLL_INTERVAL_MS;
      this.pollTimer =
        Number.isFinite(pollIntervalMs) && pollIntervalMs > 0
          ? setInterval(() => {
              if (!this.disposed && this.doc?.visibilityState !== "hidden") {
                void this.syncNow();
              }
            }, pollIntervalMs)
          : null;
    } else {
      this.channel = null;
      this.pollTimer = null;
    }

    if (this.registerGlobal) {
      this.installGlobalApi();
    }
  }

  public isBrokerConnected(): boolean {
    return this.brokerConnected;
  }

  public getState(): ViewerStateV1 {
    const raw = this.host.getViewerState();
    const schemaCamera = serializeCameraStateForSchema(raw.camera);
    return validateViewerStateV1({
      ...raw,
      schema_version: 1,
      revision: this.revision,
      applied_revision: this.appliedRevision,
      camera: schemaCamera,
    });
  }

  public async setView(
    mode: ViewerMode,
    model?: ViewerModelId | ViewerModelState,
  ): Promise<ViewerStateV1> {
    return this.applyLocalMutation((current) => ({
      ...current,
      mode,
      model:
        model === undefined
          ? current.model
          : typeof model === "string"
            ? mapViewerModelToState(model)
            : model,
    }));
  }

  public async setCamera(camera: ViewerCameraState): Promise<ViewerStateV1> {
    return this.applyLocalMutation((current) => ({
      ...current,
      camera,
    }));
  }

  public async setBlowout(blowout: Partial<ViewerBlowoutState>): Promise<ViewerStateV1> {
    return this.applyLocalMutation((current) => ({
      ...current,
      blowout: {
        ...current.blowout,
        ...blowout,
      },
    }));
  }

  public async selectParts(selection: Partial<ViewerSelectionState>): Promise<ViewerStateV1> {
    return this.applyLocalMutation((current) => ({
      ...current,
      selection: {
        ...current.selection,
        ...selection,
      },
    }));
  }

  public async setSchematic(schematic: Partial<ViewerSchematicState>): Promise<ViewerStateV1> {
    return this.applyLocalMutation((current) => ({
      ...current,
      schematic: {
        ...current.schematic,
        ...schematic,
        pan: schematic.pan ? { x: schematic.pan.x, y: schematic.pan.y } : current.schematic.pan,
      },
    }));
  }

  public async applyState(state: ViewerStateV1): Promise<ViewerStateV1> {
    const validated = validateViewerStateV1(state);
    return this.enqueue(async () => {
      if (this.disposed) {
        return this.getState();
      }
      if (validated.revision < this.appliedRevision) {
        return this.getState();
      }
      return this.commitStateLocked(validated);
    });
  }

  public async reset(): Promise<ViewerStateV1> {
    return this.applyLocalMutation((current) =>
      createDefaultViewerState({
        revision: current.revision,
        applied_revision: current.applied_revision,
        schematic: {
          ...current.schematic,
          zoom: 1.0,
          pan: { x: 0, y: 0 },
          highlight_designators: [],
        },
      }),
    );
  }

  public async waitForIdle(): Promise<ViewerStateV1> {
    await this.host.ready();
    await this.pendingChain;
    await waitAnimationFrameSettle();
    return this.getState();
  }

  public async capturePngDataUrl(options?: ViewerScreenshotOptions): Promise<string> {
    await this.waitForIdle();
    const capture = await captureViewerScreenshot(this.host, options);
    return capture.dataUrl;
  }

  public async syncNow(): Promise<ViewerStateV1 | null> {
    if (this.disposed || !this.enableBrokerSync) {
      return null;
    }
    const caller = this.resolveCaller();
    if (!caller) {
      this.brokerConnected = false;
      return null;
    }
    try {
      const raw = await caller(VIEWER_GET_STATE_ENDPOINT, {}, { method: "POST" });
      this.brokerConnected = true;
      const incoming = extractViewerStateFromPayload(raw);
      if (!incoming) {
        return null;
      }
      return await this.applyRemoteState(incoming);
    } catch {
      this.brokerConnected = false;
      return null;
    }
  }

  public dispose(): void {
    if (this.disposed) {
      return;
    }
    this.disposed = true;
    if (this.pollTimer !== null) {
      clearInterval(this.pollTimer);
    }
    if (this.channel) {
      this.channel.removeEventListener("message", this.onBroadcastMessage);
      this.channel.close();
    }
    this.win?.removeEventListener("message", this.onWindowMessage);
    this.win?.removeEventListener("focus", this.onFocus);
    this.doc?.removeEventListener("visibilitychange", this.onVisibilityChange);
    if (this.registerGlobal) {
      this.uninstallGlobalApi();
    }
  }

  private resolveCaller(): OwOControlCaller | null {
    return this.injectedCaller ?? getGlobalOwOUICaller();
  }

  private async commitStateLocked(validated: ViewerStateV1): Promise<ViewerStateV1> {
    await this.host.ready();
    if (this.disposed) {
      return this.getState();
    }
    const applied = await this.host.applyFullViewerState(validated);
    this.revision = Math.max(this.revision, validated.revision);
    this.appliedRevision = Math.max(this.appliedRevision, validated.revision);
    await waitAnimationFrameSettle();
    return validateViewerStateV1({
      ...applied,
      revision: this.revision,
      applied_revision: this.appliedRevision,
      camera: serializeCameraStateForSchema(applied.camera),
    });
  }

  private applyLocalMutation(
    updater: (current: ViewerStateV1) => ViewerStateV1,
  ): Promise<ViewerStateV1> {
    return this.enqueue(async () => {
      if (this.disposed) {
        return this.getState();
      }
      await this.host.ready();
      if (this.disposed) {
        return this.getState();
      }
      const current = this.getState();
      const nextRevision = this.revision + 1;
      const candidate = validateViewerStateV1({
        ...updater(current),
        schema_version: 1,
        revision: nextRevision,
        applied_revision: this.appliedRevision,
      });
      return this.commitStateLocked(candidate);
    });
  }

  private handleIncomingPayload(data: unknown): void {
    if (this.disposed) {
      return;
    }
    const incoming = extractViewerStateFromPayload(data);
    if (!incoming) {
      return;
    }
    this.brokerConnected = true;
    void this.applyRemoteState(incoming).catch(() => {
      // Remote push errors are non-fatal; next poll/sync will retry cleanly.
    });
  }

  private async applyRemoteState(incoming: ViewerStateV1): Promise<ViewerStateV1 | null> {
    const validated = validateViewerStateV1(incoming);
    const applied = await this.enqueue(async (): Promise<ViewerStateV1 | null> => {
      if (this.disposed) {
        return null;
      }
      if (validated.revision < this.appliedRevision) {
        return null;
      }
      if (
        validated.revision === this.appliedRevision &&
        validated.applied_revision >= validated.revision
      ) {
        return null;
      }
      return this.commitStateLocked(validated);
    });
    if (!applied) {
      return null;
    }
    await this.acknowledgeRevision(applied.applied_revision);
    return applied;
  }

  private async acknowledgeRevision(appliedRevision: number): Promise<void> {
    if (this.disposed || !this.enableBrokerSync) {
      return;
    }
    const caller = this.resolveCaller();
    if (!caller) {
      return;
    }
    try {
      await caller(
        VIEWER_ACK_STATE_ENDPOINT,
        { applied_revision: appliedRevision },
        { method: "POST" },
      );
    } catch {
      // Broker acknowledgement is best-effort; offline/older brokers degrade cleanly.
    }
  }

  private enqueue<T>(work: () => Promise<T>): Promise<T> {
    const run = this.pendingChain.then(work, work);
    this.pendingChain = run.then(
      () => undefined,
      () => undefined,
    );
    return run;
  }

  private installGlobalApi(): void {
    const api: OwOViewerAgentApi = {
      getState: () => this.getState(),
      setView: (mode, model) => this.setView(mode, model),
      setCamera: (camera) => this.setCamera(camera),
      setBlowout: (blowout) => this.setBlowout(blowout),
      selectParts: (selection) => this.selectParts(selection),
      setSchematic: (schematic) => this.setSchematic(schematic),
      applyState: (state) => this.applyState(state),
      reset: () => this.reset(),
      waitForIdle: () => this.waitForIdle(),
      capturePngDataUrl: (opts) => this.capturePngDataUrl(opts),
    };
    (globalThis as unknown as { __OWO_VIEWER__?: OwOViewerAgentApi }).__OWO_VIEWER__ = api;
    if (typeof window !== "undefined") {
      (window as unknown as { __OWO_VIEWER__?: OwOViewerAgentApi }).__OWO_VIEWER__ = api;
    }
  }

  private uninstallGlobalApi(): void {
    delete (globalThis as unknown as { __OWO_VIEWER__?: OwOViewerAgentApi }).__OWO_VIEWER__;
    if (typeof window !== "undefined") {
      delete (window as unknown as { __OWO_VIEWER__?: OwOViewerAgentApi }).__OWO_VIEWER__;
    }
  }
}

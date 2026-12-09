import {
  aggregateEcosystemState,
  applyStateWatchDelta,
  isAvatarState,
  stateEntriesToEcosystemSnapshots,
  validateHardwareStateTableSnapshot,
  type EcosystemAggregateOutput,
  type HardwareStateTableSnapshot,
  type OwoStateTableEntry,
  type OwoStateWatchDelta,
} from "@owo-workshop/protocol";
import type { HardwareControlClient } from "./control-client.js";
import type {
  ThemeBroadcastChannelLike,
  ThemeSyncDocumentLike,
  ThemeSyncWindowLike,
} from "./theme-sync.js";

export const OWO_STATE_BROADCAST_CHANNEL = "owo-state";
const DEFAULT_POLL_INTERVAL_MS = 5_000;
const DEFAULT_MAX_AGE_MS = 300_000;

export interface HardwareLiveStateView {
  readonly owodConnected: boolean;
  readonly entries: readonly OwoStateTableEntry[];
  readonly presence: HardwareStateTableSnapshot | null;
  readonly aggregate: EcosystemAggregateOutput;
}

export interface HardwareStateWatchOptions {
  readonly controlClient: Pick<HardwareControlClient, "getShellNav">;
  readonly onUpdate: (view: HardwareLiveStateView) => void;
  readonly createChannel?: (name: string) => ThemeBroadcastChannelLike | null;
  readonly win?: ThemeSyncWindowLike;
  readonly doc?: ThemeSyncDocumentLike;
  readonly now?: () => number;
  readonly maxAgeMs?: number;
  readonly pollIntervalMs?: number;
}

export interface HardwareStateWatchHandle {
  hydrate(): Promise<HardwareLiveStateView | null>;
  getView(): HardwareLiveStateView;
  dispose(): void;
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function isTrustedMessageEvent(
  event: Record<string, unknown>,
  win: ThemeSyncWindowLike | undefined,
): boolean {
  const expectedOrigin = win?.location?.origin;
  const eventOrigin = event.origin;
  if (typeof expectedOrigin !== "string" || expectedOrigin.length === 0 || typeof eventOrigin !== "string") {
    return false;
  }
  if (expectedOrigin === "null") {
    if (eventOrigin !== "null") {
      return false;
    }
    const source = event.source;
    return source === undefined || source === win || source === win?.parent;
  }
  return eventOrigin === expectedOrigin;
}

function defaultCreateChannel(name: string): ThemeBroadcastChannelLike | null {
  if (typeof BroadcastChannel === "undefined") {
    return null;
  }
  try {
    return new BroadcastChannel(name);
  } catch {
    return null;
  }
}

function parseStateEntry(raw: unknown, fallbackServiceId?: string): OwoStateTableEntry | null {
  const rec = asRecord(raw);
  if (!rec) {
    return null;
  }
  const serviceId =
    typeof rec.service_id === "string" && rec.service_id.trim().length > 0
      ? rec.service_id.trim()
      : fallbackServiceId;
  const key = typeof rec.key === "string" && rec.key.trim().length > 0 ? rec.key.trim() : null;
  const updatedAt =
    typeof rec.updated_at_unix_ms === "number" && Number.isFinite(rec.updated_at_unix_ms)
      ? rec.updated_at_unix_ms
      : null;
  const payload = asRecord(rec.payload);
  if (!serviceId || !key || updatedAt === null || !payload) {
    return null;
  }
  const summaryState = isAvatarState(rec.summary_state) ? rec.summary_state : undefined;
  return {
    service_id: serviceId,
    key,
    ...(summaryState !== undefined ? { summary_state: summaryState } : {}),
    payload,
    updated_at_unix_ms: updatedAt,
  };
}

function parseStateDelta(raw: unknown): OwoStateWatchDelta | null {
  const rec = asRecord(raw);
  if (!rec) {
    return null;
  }
  const body = rec.method === "state.delta" ? asRecord(rec.params) : rec;
  if (!body) {
    return null;
  }
  if (
    typeof body.service_id !== "string" ||
    body.service_id.trim().length === 0 ||
    typeof body.key !== "string" ||
    body.key.trim().length === 0 ||
    typeof body.removed !== "boolean" ||
    typeof body.updated_at_unix_ms !== "number" ||
    !Number.isFinite(body.updated_at_unix_ms)
  ) {
    return null;
  }
  const summaryState = isAvatarState(body.summary_state) ? body.summary_state : undefined;
  const payload = asRecord(body.payload) ?? undefined;
  return {
    service_id: body.service_id.trim(),
    key: body.key.trim(),
    removed: body.removed,
    ...(summaryState !== undefined ? { summary_state: summaryState } : {}),
    ...(payload !== undefined ? { payload } : {}),
    updated_at_unix_ms: body.updated_at_unix_ms,
  };
}

function parseStateWatchSnapshot(raw: unknown): OwoStateTableEntry[] | null {
  const rec = asRecord(raw);
  if (!rec) {
    return null;
  }
  const body = rec.method === "state.watch" ? asRecord(rec.result ?? rec.params) : rec;
  if (!body || !Array.isArray(body.snapshot)) {
    return null;
  }
  const entries: OwoStateTableEntry[] = [];
  for (const item of body.snapshot) {
    const parsed = parseStateEntry(item);
    if (parsed) {
      entries.push(parsed);
    }
  }
  return entries;
}

export function extractStateEntriesFromShellNav(nav: Record<string, unknown>): {
  readonly owodConnected: boolean;
  readonly entries: OwoStateTableEntry[];
} {
  const owodConnected = nav.owod_connected === true;
  const entries: OwoStateTableEntry[] = [];
  if (!Array.isArray(nav.products)) {
    return { owodConnected, entries };
  }
  for (const rawProduct of nav.products) {
    const prod = asRecord(rawProduct);
    if (!prod || typeof prod.service_id !== "string" || prod.service_id.trim().length === 0) {
      continue;
    }
    const serviceId = prod.service_id.trim();
    if (Array.isArray(prod.state_entries)) {
      for (const rawEntry of prod.state_entries) {
        const parsed = parseStateEntry(rawEntry, serviceId);
        if (parsed) {
          entries.push(parsed);
        }
      }
    }
  }
  return { owodConnected, entries };
}

export function extractHardwarePresenceFromEntries(
  entries: readonly OwoStateTableEntry[],
): HardwareStateTableSnapshot | null {
  const hardwareEntries = entries
    .filter((entry) => entry.service_id === "hardware")
    .sort((a, b) => b.updated_at_unix_ms - a.updated_at_unix_ms);

  for (const entry of hardwareEntries) {
    const validated = validateHardwareStateTableSnapshot({
      ...entry.payload,
      ...(entry.payload.updated_at_unix_ms === undefined
        ? { updated_at_unix_ms: entry.updated_at_unix_ms }
        : {}),
    });
    if (validated.ok) {
      return validated.value;
    }
  }
  return null;
}

/**
 * Live `owod` `state.watch` / `StateTable` consumer for `owo ui hardware`.
 * Hydrates from `GET /api/shell/nav` via `OwOUI.call`, applies live `state.delta` and
 * `state.watch` messages over same-origin `postMessage` and `BroadcastChannel("owo-state")`,
 * and degrades cleanly when offline (zero raw `fetch`, zero browser storage, zero hardcoded product names).
 */
export function startHardwareStateWatch(options: HardwareStateWatchOptions): HardwareStateWatchHandle {
  const win =
    options.win ??
    (typeof window !== "undefined" ? (window as unknown as ThemeSyncWindowLike) : undefined);
  const doc =
    options.doc ??
    (typeof document !== "undefined" ? (document as unknown as ThemeSyncDocumentLike) : undefined);
  const nowFn = options.now ?? (() => Date.now());
  const maxAgeMs = options.maxAgeMs ?? DEFAULT_MAX_AGE_MS;
  const pollIntervalMs = options.pollIntervalMs ?? DEFAULT_POLL_INTERVAL_MS;

  let disposed = false;
  let generation = 0;
  let owodConnected = false;
  let entries: readonly OwoStateTableEntry[] = [];

  const buildView = (): HardwareLiveStateView => {
    const presence = extractHardwarePresenceFromEntries(entries);
    const ecosystemSnapshots = stateEntriesToEcosystemSnapshots(entries, {
      excludeServiceIds: ["hardware"],
    });
    const aggregate = aggregateEcosystemState(ecosystemSnapshots, {
      nowMs: nowFn(),
      maxAgeMs,
    });
    return {
      owodConnected,
      entries,
      presence,
      aggregate,
    };
  };

  let currentView = buildView();

  const emit = (): HardwareLiveStateView => {
    currentView = buildView();
    if (!disposed) {
      options.onUpdate(currentView);
    }
    return currentView;
  };

  const hydrate = async (): Promise<HardwareLiveStateView | null> => {
    if (disposed) {
      return null;
    }
    const reqGen = ++generation;
    try {
      const nav = await options.controlClient.getShellNav();
      if (disposed || reqGen !== generation) {
        return null;
      }
      const extracted = extractStateEntriesFromShellNav(nav);
      owodConnected = extracted.owodConnected;
      entries = extracted.entries;
      return emit();
    } catch {
      if (disposed || reqGen !== generation) {
        return null;
      }
      owodConnected = false;
      entries = [];
      return emit();
    }
  };

  const handlePayload = (data: unknown): void => {
    if (disposed) {
      return;
    }
    const snapshot = parseStateWatchSnapshot(data);
    if (snapshot !== null) {
      generation += 1;
      owodConnected = true;
      entries = snapshot;
      emit();
      return;
    }
    const delta = parseStateDelta(data);
    if (delta !== null) {
      generation += 1;
      owodConnected = true;
      entries = applyStateWatchDelta(entries, delta);
      emit();
    }
  };

  const channel = (options.createChannel ?? defaultCreateChannel)(OWO_STATE_BROADCAST_CHANNEL);
  const onBroadcastMessage = (event: { readonly data: unknown }): void => {
    handlePayload(event?.data);
  };
  channel?.addEventListener("message", onBroadcastMessage);

  const onWindowMessage = (rawEvent: unknown): void => {
    const event = asRecord(rawEvent);
    if (!event || !isTrustedMessageEvent(event, win)) {
      return;
    }
    handlePayload(event.data);
  };

  const onFocus = (): void => {
    void hydrate();
  };

  const onVisibilityChange = (): void => {
    if (doc?.visibilityState === "visible") {
      void hydrate();
    }
  };

  win?.addEventListener("message", onWindowMessage);
  win?.addEventListener("focus", onFocus);
  doc?.addEventListener("visibilitychange", onVisibilityChange);

  const pollTimer =
    pollIntervalMs > 0
      ? setInterval(() => {
          if (!disposed && doc?.visibilityState !== "hidden") {
            void hydrate();
          }
        }, pollIntervalMs)
      : null;

  return {
    hydrate,
    getView(): HardwareLiveStateView {
      return currentView;
    },
    dispose(): void {
      disposed = true;
      if (pollTimer !== null) {
        clearInterval(pollTimer);
      }
      if (channel) {
        channel.removeEventListener("message", onBroadcastMessage);
        channel.close();
      }
      win?.removeEventListener("message", onWindowMessage);
      win?.removeEventListener("focus", onFocus);
      doc?.removeEventListener("visibilitychange", onVisibilityChange);
    },
  };
}

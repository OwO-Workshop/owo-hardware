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
import { extractFailClosedError, negotiateOwoCtlSemver } from "../hardware-approval.js";
import { owoLog } from "../owo-log.js";
import {
  asRecord,
  defaultCreateChannel,
  isTrustedMessageEvent,
  type ThemeBroadcastChannelLike,
  type ThemeSyncDocumentLike,
  type ThemeSyncWindowLike,
} from "./theme-sync.js";

export const OWO_STATE_BROADCAST_CHANNEL = "owo-state";
const DEFAULT_POLL_INTERVAL_MS = 5_000;
const DEFAULT_MAX_AGE_MS = 300_000;
const MAX_STATE_SNAPSHOT_ENTRIES = 256;
const SERVICE_ID_PATTERN = /^[a-z0-9][a-z0-9_-]{0,31}$/;
const STATE_KEY_PATTERN = /^[a-z0-9][a-z0-9_.-]{0,63}$/;

export interface HardwareLiveStateView {
  readonly owodConnected: boolean;
  readonly protocolVersion: string | null;
  readonly protocolError: string | null;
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
  dispose(): void;
}

function isValidUnixMs(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function parseStateEntry(raw: unknown, fallbackServiceId?: string): OwoStateTableEntry | null {
  const rec = asRecord(raw);
  if (!rec) {
    return null;
  }
  const serviceId =
    typeof rec.service_id === "string" ? rec.service_id.trim() : fallbackServiceId;
  const key = typeof rec.key === "string" ? rec.key.trim() : null;
  const payload = asRecord(rec.payload);
  if (
    !serviceId ||
    !SERVICE_ID_PATTERN.test(serviceId) ||
    !key ||
    !STATE_KEY_PATTERN.test(key) ||
    !isValidUnixMs(rec.updated_at_unix_ms) ||
    !payload
  ) {
    return null;
  }
  const summaryState = isAvatarState(rec.summary_state) ? rec.summary_state : undefined;
  return {
    service_id: serviceId,
    key,
    ...(summaryState !== undefined ? { summary_state: summaryState } : {}),
    payload,
    updated_at_unix_ms: rec.updated_at_unix_ms,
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
  const serviceId = typeof body.service_id === "string" ? body.service_id.trim() : "";
  const key = typeof body.key === "string" ? body.key.trim() : "";
  if (
    !SERVICE_ID_PATTERN.test(serviceId) ||
    !STATE_KEY_PATTERN.test(key) ||
    typeof body.removed !== "boolean" ||
    !isValidUnixMs(body.updated_at_unix_ms)
  ) {
    return null;
  }
  const summaryState = isAvatarState(body.summary_state) ? body.summary_state : undefined;
  const payload = asRecord(body.payload) ?? undefined;
  return {
    service_id: serviceId,
    key,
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
  let body: Record<string, unknown> | null = rec;
  if (rec.method === "state.watch") {
    body = asRecord(rec.result ?? rec.params);
  } else if (rec.type === "res" && rec.ok === true) {
    body = asRecord(rec.result);
  }
  if (!body || !Array.isArray(body.snapshot)) {
    return null;
  }
  const entries: OwoStateTableEntry[] = [];
  for (const item of body.snapshot.slice(0, MAX_STATE_SNAPSHOT_ENTRIES)) {
    const parsed = parseStateEntry(item);
    if (parsed) {
      entries.push(parsed);
    }
  }
  return entries;
}

function extractStateEntriesFromShellNav(nav: Record<string, unknown>): {
  readonly owodConnected: boolean;
  readonly protocolVersion: string | null;
  readonly protocolError: string | null;
  readonly entries: OwoStateTableEntry[];
} {
  const navFailClosed = extractFailClosedError(nav);
  if (navFailClosed?.code === "UNSUPPORTED_VERSION") {
    return {
      owodConnected: false,
      protocolVersion: null,
      protocolError: navFailClosed.message,
      entries: [],
    };
  }

  const owodConnected = nav.owod_connected === true;
  const rawProtocol = nav.protocol_semver ?? nav.owo_ctl_version;
  let protocolVersion: string | null = null;
  let protocolError: string | null = null;
  if (owodConnected || (rawProtocol !== undefined && rawProtocol !== null)) {
    const negotiated = negotiateOwoCtlSemver(rawProtocol);
    if (negotiated.ok) {
      protocolVersion = negotiated.negotiated;
    } else {
      protocolError = negotiated.error;
    }
  }

  if (protocolError !== null) {
    return { owodConnected, protocolVersion: null, protocolError, entries: [] };
  }

  const entries: OwoStateTableEntry[] = [];
  if (!Array.isArray(nav.products)) {
    return { owodConnected, protocolVersion, protocolError, entries };
  }
  for (const rawProduct of nav.products) {
    const prod = asRecord(rawProduct);
    if (!prod || typeof prod.service_id !== "string") {
      continue;
    }
    const serviceId = prod.service_id.trim();
    if (!SERVICE_ID_PATTERN.test(serviceId) || !Array.isArray(prod.state_entries)) {
      continue;
    }
    for (const rawEntry of prod.state_entries) {
      if (entries.length >= MAX_STATE_SNAPSHOT_ENTRIES) {
        return { owodConnected, protocolVersion, protocolError, entries };
      }
      const parsed = parseStateEntry(rawEntry, serviceId);
      if (parsed) {
        entries.push(parsed);
      }
    }
  }
  return { owodConnected, protocolVersion, protocolError, entries };
}

function extractHardwarePresenceFromEntries(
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
  let navGeneration = 0;
  let entriesGeneration = 0;
  let owodConnected = false;
  let protocolVersion: string | null = null;
  let protocolError: string | null = null;
  let entries: readonly OwoStateTableEntry[] = [];

  const emit = (): HardwareLiveStateView => {
    const view: HardwareLiveStateView = {
      owodConnected,
      protocolVersion,
      protocolError,
      presence: extractHardwarePresenceFromEntries(entries),
      aggregate: aggregateEcosystemState(
        stateEntriesToEcosystemSnapshots(entries, { excludeServiceIds: ["hardware"] }),
        { nowMs: nowFn(), maxAgeMs },
      ),
    };
    if (!disposed) {
      options.onUpdate(view);
    }
    return view;
  };

  const hydrate = async (): Promise<HardwareLiveStateView | null> => {
    if (disposed) {
      return null;
    }
    const reqNavGen = ++navGeneration;
    const reqEntriesGen = ++entriesGeneration;
    let nextConnected = false;
    let nextProtocolVersion: string | null = null;
    let nextProtocolError: string | null = null;
    let nextEntries: readonly OwoStateTableEntry[] = [];
    try {
      const nav = await options.controlClient.getShellNav();
      if (disposed || reqNavGen !== navGeneration) {
        return null;
      }
      const extracted = extractStateEntriesFromShellNav(nav);
      nextConnected = extracted.owodConnected;
      nextProtocolVersion = extracted.protocolVersion;
      nextProtocolError = extracted.protocolError;
      nextEntries = extracted.entries;
    } catch (err: unknown) {
      if (disposed || reqNavGen !== navGeneration) {
        return null;
      }
      const errRec = asRecord(err);
      const httpStatus = typeof errRec?.status === "number" ? errRec.status : undefined;
      const failClosed = extractFailClosedError(errRec?.payload ?? err, httpStatus);
      if (failClosed?.code === "UNSUPPORTED_VERSION") {
        nextProtocolError = failClosed.message;
      }
      owoLog("warn", "hardware.ui.state_watch", "state_watch.refresh_failed", {
        http_status: httpStatus ?? null,
        code: failClosed?.code ?? null,
      });
    }
    protocolVersion = nextProtocolVersion;
    protocolError = nextProtocolError;
    if (nextProtocolError !== null) {
      owodConnected = nextConnected;
      entries = [];
    } else if (reqEntriesGen === entriesGeneration) {
      owodConnected = nextConnected;
      entries = nextEntries;
    }
    return emit();
  };

  const handlePayload = (data: unknown): void => {
    if (disposed || protocolError !== null) {
      return;
    }
    const snapshot = parseStateWatchSnapshot(data);
    if (snapshot !== null) {
      entriesGeneration += 1;
      owodConnected = true;
      entries = snapshot;
      emit();
      return;
    }
    const delta = parseStateDelta(data);
    if (delta !== null) {
      entriesGeneration += 1;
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
    Number.isFinite(pollIntervalMs) && pollIntervalMs > 0
      ? setInterval(() => {
          if (!disposed && doc?.visibilityState !== "hidden") {
            void hydrate();
          }
        }, pollIntervalMs)
      : null;

  return {
    hydrate,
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

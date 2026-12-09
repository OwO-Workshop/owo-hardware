import {
  OWO_AVATAR_ACCENT_HEX,
  OWO_AVATAR_SUBTITLE_MAX_BYTES,
  OWO_CARD_LINE_MAX_BYTES,
  OWO_CARD_MAX_LINES,
  OWO_CARD_MONO_MAX_BYTES,
  OWO_CARD_TITLE_MAX_BYTES,
  OWO_ERROR_CODE,
  type OwoAvatarState,
  type OwoBuiltinFoleyClipId,
  type OwoRgbMode,
} from "./constants.js";
import { ok, protocolError, type Result } from "./errors.js";
import { assertValidHardwarePath, hasControlCharacters } from "./hardware-config.js";
import { isAvatarState, isBuiltinFoleyClip, utf8ByteLength } from "./messages.js";

/** Canonical severity/activity precedence (matches owod/owo-ui summary_state_priority). */
export const ECOSYSTEM_STATE_PRECEDENCE: readonly OwoAvatarState[] = [
  "alert",
  "working",
  "thinking",
  "happy",
  "idle",
  "sleeping",
] as const;

export interface EcosystemRgbOutput {
  readonly mode: OwoRgbMode;
  readonly color: string;
  readonly brightness: number;
  readonly speed: number;
}

export interface EcosystemStatusCard {
  readonly title: string;
  readonly lines?: readonly string[];
  readonly progress?: number;
  readonly accent?: string;
  readonly mono_snippet?: string;
}

export interface EcosystemProductStatusSnapshot {
  readonly source_id: string;
  readonly state: OwoAvatarState;
  readonly summary?: string;
  readonly subtitle?: string;
  readonly foley?: OwoBuiltinFoleyClipId;
  readonly card?: EcosystemStatusCard;
  readonly updated_at: number;
  readonly connected?: boolean;
}

export interface EcosystemAggregateOptions {
  readonly nowMs?: number;
  readonly maxAgeMs?: number;
  readonly defaultState?: "idle" | "sleeping";
  readonly idleTimeoutMs?: number;
  readonly lastActivityMs?: number;
}

export interface EcosystemAggregateOutput {
  readonly avatar: OwoAvatarState;
  readonly subtitle: string;
  readonly rgb: EcosystemRgbOutput;
  readonly foley: OwoBuiltinFoleyClipId | null;
  readonly statusCard: EcosystemStatusCard | null;
  readonly activeSourceId: string | null;
  readonly activeCount: number;
  readonly evictedCount: number;
}

/** Canonical owo-ctl/v1 StateTable entry (protocols/owo-ctl/v1/schemas/state.schema.json). */
export interface OwoStateTableEntry {
  readonly service_id: string;
  readonly key: string;
  readonly summary_state?: OwoAvatarState;
  readonly payload: Readonly<Record<string, unknown>>;
  readonly updated_at_unix_ms: number;
}

/** Canonical owo-ctl/v1 state.delta notification payload. */
export interface OwoStateWatchDelta {
  readonly service_id: string;
  readonly key: string;
  readonly removed: boolean;
  readonly summary_state?: OwoAvatarState;
  readonly payload?: Readonly<Record<string, unknown>>;
  readonly updated_at_unix_ms: number;
}

export const HARDWARE_HEALTH_STATES = ["healthy", "degraded", "disconnected", "error"] as const;
export type HardwareHealthState = (typeof HARDWARE_HEALTH_STATES)[number];

export const HARDWARE_PAD_TRANSPORTS = ["vial_hid", "webhid", "broker", "docked", "none"] as const;
export type HardwarePadTransport = (typeof HARDWARE_PAD_TRANSPORTS)[number];

export interface TerminalPresenceSnapshot {
  readonly connected: boolean;
  readonly port: string | null;
  readonly firmware_version: string | null;
  readonly active_avatar: OwoAvatarState | null;
  readonly pad_docked: boolean;
  readonly serial_health: HardwareHealthState;
}

export interface PadPresenceSnapshot {
  readonly connected: boolean;
  readonly transport: HardwarePadTransport;
  readonly vial_protocol_version: number | null;
  readonly hid_health: HardwareHealthState;
}

/** Typed `hardware` StateTable presence payload covering OwO Terminal (USB CDC) and OwO Pad (Vial HID). */
export interface HardwareStateTableSnapshot {
  readonly terminal: TerminalPresenceSnapshot;
  readonly pad: PadPresenceSnapshot;
  readonly updated_at_unix_ms?: number;
}

const DEFAULT_RGB_BY_STATE: Readonly<Record<OwoAvatarState, EcosystemRgbOutput>> = Object.freeze({
  alert: Object.freeze({
    mode: "pulse",
    color: OWO_AVATAR_ACCENT_HEX.alert,
    brightness: 90,
    speed: 85,
  }),
  working: Object.freeze({
    mode: "breathe",
    color: OWO_AVATAR_ACCENT_HEX.working,
    brightness: 75,
    speed: 60,
  }),
  thinking: Object.freeze({
    mode: "breathe",
    color: OWO_AVATAR_ACCENT_HEX.thinking,
    brightness: 65,
    speed: 45,
  }),
  happy: Object.freeze({
    mode: "follow_avatar",
    color: OWO_AVATAR_ACCENT_HEX.happy,
    brightness: 70,
    speed: 50,
  }),
  idle: Object.freeze({
    mode: "follow_avatar",
    color: OWO_AVATAR_ACCENT_HEX.idle,
    brightness: 55,
    speed: 35,
  }),
  sleeping: Object.freeze({
    mode: "breathe",
    color: OWO_AVATAR_ACCENT_HEX.sleeping,
    brightness: 20,
    speed: 15,
  }),
});

const DEFAULT_FOLEY_BY_STATE: Readonly<Record<OwoAvatarState, OwoBuiltinFoleyClipId | null>> =
  Object.freeze({
    alert: "tone_alert",
    working: null,
    thinking: "pulse_think",
    happy: "ding_happy",
    idle: null,
    sleeping: "whoosh_sleep",
  });

const HEX_COLOR_PATTERN = /^#[0-9a-fA-F]{6}$/;
const HEALTH_STATE_SET = new Set<string>(HARDWARE_HEALTH_STATES);
const PAD_TRANSPORT_SET = new Set<string>(HARDWARE_PAD_TRANSPORTS);
const SNAPSHOT_ROOT_KEYS = new Set(["terminal", "pad", "updated_at_unix_ms"]);
const TERMINAL_PRESENCE_KEYS = new Set([
  "connected",
  "port",
  "firmware_version",
  "active_avatar",
  "pad_docked",
  "serial_health",
]);
const PAD_PRESENCE_KEYS = new Set([
  "connected",
  "transport",
  "vial_protocol_version",
  "hid_health",
]);

function isPlainObject(value: unknown): value is Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return false;
  }
  const proto = Object.getPrototypeOf(value);
  return proto === Object.prototype || proto === null;
}

function truncateUtf8(raw: string, maxBytes: number): string {
  const trimmed = raw.trim();
  if (utf8ByteLength(trimmed) <= maxBytes) {
    return trimmed;
  }
  let out = "";
  let used = 0;
  for (const ch of trimmed) {
    const size = utf8ByteLength(ch);
    if (used + size > maxBytes) {
      break;
    }
    out += ch;
    used += size;
  }
  return out.trimEnd();
}

function sanitizeStatusCard(
  raw: EcosystemStatusCard | undefined,
  fallbackAccent: string,
): EcosystemStatusCard | null {
  if (!raw || typeof raw.title !== "string") {
    return null;
  }
  const title = truncateUtf8(raw.title, OWO_CARD_TITLE_MAX_BYTES);
  if (title.length === 0) {
    return null;
  }
  const lines = Array.isArray(raw.lines)
    ? raw.lines
        .filter((line): line is string => typeof line === "string")
        .map((line) => truncateUtf8(line, OWO_CARD_LINE_MAX_BYTES))
        .filter((line) => line.length > 0)
        .slice(0, OWO_CARD_MAX_LINES)
    : undefined;
  const progress =
    typeof raw.progress === "number" && Number.isFinite(raw.progress)
      ? Math.max(-1, Math.min(100, Math.trunc(raw.progress)))
      : undefined;
  const accent =
    typeof raw.accent === "string" && HEX_COLOR_PATTERN.test(raw.accent.trim())
      ? raw.accent.trim()
      : fallbackAccent;
  const monoSnippet =
    typeof raw.mono_snippet === "string"
      ? truncateUtf8(raw.mono_snippet, OWO_CARD_MONO_MAX_BYTES)
      : undefined;

  return {
    title,
    ...(lines && lines.length > 0 ? { lines } : {}),
    ...(progress !== undefined ? { progress } : {}),
    accent,
    ...(monoSnippet && monoSnippet.length > 0 ? { mono_snippet: monoSnippet } : {}),
  };
}

function normalizeSnapshotCollection(
  input:
    | readonly EcosystemProductStatusSnapshot[]
    | Readonly<Record<string, EcosystemProductStatusSnapshot>>
    | ReadonlyMap<string, EcosystemProductStatusSnapshot>,
): readonly EcosystemProductStatusSnapshot[] {
  if (Array.isArray(input)) {
    return input;
  }
  if (input instanceof Map) {
    return Array.from(input.values());
  }
  return Object.values(input);
}

function isSnapshotActive(
  entry: EcosystemProductStatusSnapshot,
  options: EcosystemAggregateOptions,
): boolean {
  if (!entry || typeof entry.source_id !== "string" || entry.source_id.trim().length === 0) {
    return false;
  }
  if (!isAvatarState(entry.state)) {
    return false;
  }
  if (entry.connected === false) {
    return false;
  }
  if (typeof entry.updated_at !== "number" || !Number.isFinite(entry.updated_at)) {
    return false;
  }
  if (
    options.nowMs !== undefined &&
    options.maxAgeMs !== undefined &&
    Number.isFinite(options.nowMs) &&
    Number.isFinite(options.maxAgeMs) &&
    options.maxAgeMs >= 0 &&
    options.nowMs - entry.updated_at > options.maxAgeMs
  ) {
    return false;
  }
  return true;
}

function compareSnapshotsByPrecedence(
  a: EcosystemProductStatusSnapshot,
  b: EcosystemProductStatusSnapshot,
): number {
  const prioDiff =
    ECOSYSTEM_STATE_PRECEDENCE.indexOf(a.state) - ECOSYSTEM_STATE_PRECEDENCE.indexOf(b.state);
  if (prioDiff !== 0) {
    return prioDiff;
  }
  const timeDiff = b.updated_at - a.updated_at;
  if (timeDiff !== 0) {
    return timeDiff;
  }
  return a.source_id < b.source_id ? -1 : a.source_id > b.source_id ? 1 : 0;
}

/**
 * Pure, product-agnostic 6-state ecosystem reducer folding arbitrary StateTable product
 * snapshots into a single deterministic OwO Terminal display/RGB/foley/status-card output.
 */
export function aggregateEcosystemState(
  input:
    | readonly EcosystemProductStatusSnapshot[]
    | Readonly<Record<string, EcosystemProductStatusSnapshot>>
    | ReadonlyMap<string, EcosystemProductStatusSnapshot>,
  options: EcosystemAggregateOptions = {},
): EcosystemAggregateOutput {
  const all = normalizeSnapshotCollection(input);
  const active = all.filter((entry) => isSnapshotActive(entry, options));
  const evictedCount = all.length - active.length;

  if (active.length === 0) {
    const timedOutToSleep =
      options.nowMs !== undefined &&
      options.idleTimeoutMs !== undefined &&
      options.lastActivityMs !== undefined &&
      Number.isFinite(options.nowMs) &&
      Number.isFinite(options.idleTimeoutMs) &&
      Number.isFinite(options.lastActivityMs) &&
      options.idleTimeoutMs >= 0 &&
      options.nowMs - options.lastActivityMs >= options.idleTimeoutMs;
    const avatar: OwoAvatarState = timedOutToSleep
      ? "sleeping"
      : (options.defaultState ?? "idle");
    const defaultRgb = DEFAULT_RGB_BY_STATE[avatar];
    return {
      avatar,
      subtitle: "",
      rgb: { ...defaultRgb },
      foley: DEFAULT_FOLEY_BY_STATE[avatar],
      statusCard: null,
      activeSourceId: null,
      activeCount: 0,
      evictedCount,
    };
  }

  const winner = [...active].sort(compareSnapshotsByPrecedence)[0]!;
  const avatar = winner.state;
  const defaultRgb = DEFAULT_RGB_BY_STATE[avatar];
  const rawSubtitle =
    typeof winner.subtitle === "string" && winner.subtitle.trim().length > 0
      ? winner.subtitle
      : typeof winner.summary === "string"
        ? winner.summary
        : "";
  const foley: OwoBuiltinFoleyClipId | null =
    typeof winner.foley === "string" && isBuiltinFoleyClip(winner.foley)
      ? winner.foley
      : DEFAULT_FOLEY_BY_STATE[avatar];

  return {
    avatar,
    subtitle: truncateUtf8(rawSubtitle, OWO_AVATAR_SUBTITLE_MAX_BYTES),
    rgb: { ...defaultRgb },
    foley,
    statusCard: sanitizeStatusCard(winner.card, defaultRgb.color),
    activeSourceId: winner.source_id,
    activeCount: active.length,
    evictedCount,
  };
}

/**
 * Pure immutable update applying a canonical `state.delta` upsert or tombstone removal
 * to an existing `StateTable` entry list.
 */
export function applyStateWatchDelta(
  entries: readonly OwoStateTableEntry[],
  delta: OwoStateWatchDelta,
): OwoStateTableEntry[] {
  const existing = entries.find(
    (entry) => entry.service_id === delta.service_id && entry.key === delta.key,
  );
  if (existing && delta.updated_at_unix_ms < existing.updated_at_unix_ms) {
    return [...entries];
  }
  const filtered = entries.filter(
    (entry) => !(entry.service_id === delta.service_id && entry.key === delta.key),
  );
  if (delta.removed) {
    return filtered;
  }
  const nextEntry: OwoStateTableEntry = {
    service_id: delta.service_id,
    key: delta.key,
    ...(delta.summary_state !== undefined ? { summary_state: delta.summary_state } : {}),
    payload: isPlainObject(delta.payload) ? delta.payload : {},
    updated_at_unix_ms: delta.updated_at_unix_ms,
  };
  return [...filtered, nextEntry];
}

function parseCardFromPayload(raw: unknown): EcosystemStatusCard | undefined {
  if (!isPlainObject(raw) || typeof raw.title !== "string") {
    return undefined;
  }
  return {
    title: raw.title,
    ...(Array.isArray(raw.lines)
      ? { lines: raw.lines.filter((line): line is string => typeof line === "string") }
      : {}),
    ...(typeof raw.progress === "number" ? { progress: raw.progress } : {}),
    ...(typeof raw.accent === "string" ? { accent: raw.accent } : {}),
    ...(typeof raw.mono_snippet === "string" ? { mono_snippet: raw.mono_snippet } : {}),
  };
}

/**
 * Converts generic `owod` `StateTable` entries into `EcosystemProductStatusSnapshot` records
 * with zero product-name hardcoding.
 */
export function stateEntriesToEcosystemSnapshots(
  entries: readonly OwoStateTableEntry[],
  options: { readonly excludeServiceIds?: readonly string[] } = {},
): EcosystemProductStatusSnapshot[] {
  const excluded = new Set(options.excludeServiceIds ?? []);
  const snapshots: EcosystemProductStatusSnapshot[] = [];

  for (const entry of entries) {
    if (excluded.has(entry.service_id)) {
      continue;
    }
    const payload = isPlainObject(entry.payload) ? entry.payload : {};
    const candidateState =
      entry.summary_state ??
      (typeof payload.state === "string" ? payload.state : undefined);
    if (!isAvatarState(candidateState)) {
      continue;
    }
    const subtitle = typeof payload.subtitle === "string" ? payload.subtitle : undefined;
    const summary =
      typeof payload.summary === "string"
        ? payload.summary
        : typeof payload.message === "string"
          ? payload.message
          : undefined;
    const foley =
      typeof payload.foley === "string" && isBuiltinFoleyClip(payload.foley)
        ? (payload.foley as OwoBuiltinFoleyClipId)
        : undefined;
    const card = parseCardFromPayload(payload.card ?? payload.status_card);
    const connected = typeof payload.connected === "boolean" ? payload.connected : true;

    snapshots.push({
      source_id: entry.service_id,
      state: candidateState,
      ...(subtitle !== undefined ? { subtitle } : {}),
      ...(summary !== undefined ? { summary } : {}),
      ...(foley !== undefined ? { foley } : {}),
      ...(card !== undefined ? { card } : {}),
      updated_at: entry.updated_at_unix_ms,
      connected,
    });
  }

  return snapshots;
}

function hasOnlyAllowedKeys(
  record: Record<string, unknown>,
  allowed: ReadonlySet<string>,
): string | null {
  for (const key of Object.keys(record)) {
    if (!allowed.has(key)) {
      return key;
    }
  }
  return null;
}

function validateNullableString(
  field: string,
  value: unknown,
  maxLength: number,
  asHardwarePath: boolean,
): Result<string | null> {
  if (value === null || value === undefined) {
    return ok(null);
  }
  if (typeof value !== "string") {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, `${field} must be a string or null`);
  }
  if (asHardwarePath) {
    try {
      return ok(assertValidHardwarePath(field, value, maxLength));
    } catch (error) {
      return protocolError(
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        error instanceof Error ? error.message : `invalid ${field}`,
      );
    }
  }
  if (value.trim().length === 0 || value.length > maxLength || hasControlCharacters(value)) {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      `${field} must be a non-empty string (<= ${maxLength} chars) without control characters`,
    );
  }
  return ok(value);
}

/**
 * Strictly validates a `hardware` `StateTable` presence payload fail-closed.
 */
export function validateHardwareStateTableSnapshot(
  raw: unknown,
): Result<HardwareStateTableSnapshot> {
  if (!isPlainObject(raw)) {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      "HardwareStateTableSnapshot must be a plain object",
    );
  }
  const unknownRoot = hasOnlyAllowedKeys(raw, SNAPSHOT_ROOT_KEYS);
  if (unknownRoot !== null) {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      `Unknown HardwareStateTableSnapshot property "${unknownRoot}"`,
    );
  }
  if (!isPlainObject(raw.terminal)) {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, "terminal presence object is required");
  }
  if (!isPlainObject(raw.pad)) {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, "pad presence object is required");
  }

  const unknownTerminal = hasOnlyAllowedKeys(raw.terminal, TERMINAL_PRESENCE_KEYS);
  if (unknownTerminal !== null) {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      `Unknown terminal presence property "${unknownTerminal}"`,
    );
  }
  const unknownPad = hasOnlyAllowedKeys(raw.pad, PAD_PRESENCE_KEYS);
  if (unknownPad !== null) {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      `Unknown pad presence property "${unknownPad}"`,
    );
  }

  const term = raw.terminal;
  if (typeof term.connected !== "boolean" || typeof term.pad_docked !== "boolean") {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      "terminal.connected and terminal.pad_docked must be booleans",
    );
  }
  if (typeof term.serial_health !== "string" || !HEALTH_STATE_SET.has(term.serial_health)) {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      `terminal.serial_health must be one of: ${HARDWARE_HEALTH_STATES.join(", ")}`,
    );
  }
  const portRes = validateNullableString("terminal.port", term.port, 256, true);
  if (!portRes.ok) return portRes;
  const fwRes = validateNullableString("terminal.firmware_version", term.firmware_version, 64, false);
  if (!fwRes.ok) return fwRes;

  let activeAvatar: OwoAvatarState | null = null;
  if (term.active_avatar !== null && term.active_avatar !== undefined) {
    if (!isAvatarState(term.active_avatar)) {
      return protocolError(
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        "terminal.active_avatar must be a valid OwoAvatarState or null",
      );
    }
    activeAvatar = term.active_avatar;
  }

  const pad = raw.pad;
  if (typeof pad.connected !== "boolean") {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, "pad.connected must be a boolean");
  }
  if (typeof pad.transport !== "string" || !PAD_TRANSPORT_SET.has(pad.transport)) {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      `pad.transport must be one of: ${HARDWARE_PAD_TRANSPORTS.join(", ")}`,
    );
  }
  if (typeof pad.hid_health !== "string" || !HEALTH_STATE_SET.has(pad.hid_health)) {
    return protocolError(
      OWO_ERROR_CODE.ERR_INVALID_ARG,
      `pad.hid_health must be one of: ${HARDWARE_HEALTH_STATES.join(", ")}`,
    );
  }
  let vialProtocolVersion: number | null = null;
  if (pad.vial_protocol_version !== null && pad.vial_protocol_version !== undefined) {
    if (
      typeof pad.vial_protocol_version !== "number" ||
      !Number.isSafeInteger(pad.vial_protocol_version) ||
      pad.vial_protocol_version < 0
    ) {
      return protocolError(
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        "pad.vial_protocol_version must be a non-negative integer or null",
      );
    }
    vialProtocolVersion = pad.vial_protocol_version;
  }

  let updatedAtUnixMs: number | undefined;
  if (raw.updated_at_unix_ms !== undefined) {
    if (
      typeof raw.updated_at_unix_ms !== "number" ||
      !Number.isSafeInteger(raw.updated_at_unix_ms) ||
      raw.updated_at_unix_ms < 0
    ) {
      return protocolError(
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        "updated_at_unix_ms must be a non-negative safe integer",
      );
    }
    updatedAtUnixMs = raw.updated_at_unix_ms;
  }

  return ok({
    terminal: {
      connected: term.connected,
      port: portRes.value,
      firmware_version: fwRes.value,
      active_avatar: activeAvatar,
      pad_docked: term.pad_docked,
      serial_health: term.serial_health as HardwareHealthState,
    },
    pad: {
      connected: pad.connected,
      transport: pad.transport as HardwarePadTransport,
      vial_protocol_version: vialProtocolVersion,
      hid_health: pad.hid_health as HardwareHealthState,
    },
    ...(updatedAtUnixMs !== undefined ? { updated_at_unix_ms: updatedAtUnixMs } : {}),
  });
}

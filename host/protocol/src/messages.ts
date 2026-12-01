import {
  OWO_ASSET_ID_MAX_LENGTH,
  OWO_AVATAR_STATES,
  OWO_BUILTIN_FOLEY_CLIPS,
  OWO_ERROR_CODE,
  OWO_FRAME_TYPE,
  OWO_RGB_MODES,
  type OwoAvatarState,
  type OwoErrorCode,
  type OwoRgbMode,
} from "./constants.js";
import { packWireFrame, type DecodedWireFrame } from "./cobs-crc.js";
import { ok, protocolError, type Result } from "./errors.js";

const utf8Encoder = new TextEncoder();
const utf8Decoder = new TextDecoder("utf-8", { fatal: true });

const ASSET_ID_PATTERN = /^[a-zA-Z0-9_-]+$/;

export interface WireResponseEnvelope {
  readonly ok: boolean;
  readonly cmd: string;
  readonly code: OwoErrorCode;
  readonly err?: string;
  readonly message?: string;
  readonly [key: string]: unknown;
}

export interface DeviceHelloResponse extends WireResponseEnvelope {
  readonly ok: true;
  readonly protocol_version: number;
  readonly fw_version: string;
  readonly hw_rev: string;
  readonly board: string;
  readonly capabilities: readonly string[];
}

export interface DeviceInfoResponse extends WireResponseEnvelope {
  readonly ok: true;
  readonly protocol_version: number;
  readonly fw_version: string;
  readonly hw_rev: string;
  readonly board: string;
  readonly display_width: number;
  readonly display_height: number;
  readonly active_avatar: OwoAvatarState;
  readonly card_active: boolean;
  readonly amoled_brightness: number;
  readonly audio_volume: number;
  readonly audio_muted: boolean;
  readonly audio_rail_ready: boolean;
  readonly audio_hpf_hz: number;
  readonly audio_gain_db: number;
  readonly rgb_mode: OwoRgbMode;
  readonly rgb_color: string;
  readonly rgb_brightness: number;
  readonly rgb_speed: number;
  readonly rgb_cap_ma: number;
  readonly rgb_est_ma: number;
  readonly pad_docked: boolean;
  readonly wifi_configured: boolean;
  readonly user_asset_count: number;
  readonly free_storage_kb: number;
  readonly uptime_ms: number;
}

export interface DeviceConfigSnapshot extends WireResponseEnvelope {
  readonly ok: true;
  readonly amoled_brightness: number;
  readonly audio_volume: number;
  readonly audio_muted: boolean;
  readonly rgb_mode: OwoRgbMode;
  readonly rgb_color: string;
  readonly rgb_brightness: number;
  readonly rgb_speed: number;
  readonly rgb_cap_ma: number;
  readonly default_avatar: OwoAvatarState;
  readonly wifi_enabled: boolean;
  readonly wifi_configured: boolean;
}

export interface TelemetryStateEvent {
  readonly event: "telemetry.state";
  readonly uptime_ms: number;
  readonly pad_docked: boolean;
  readonly active_avatar: OwoAvatarState;
  readonly card_active: boolean;
  readonly amoled_brightness: number;
  readonly audio_active: boolean;
  readonly audio_volume: number;
  readonly audio_muted: boolean;
  readonly rgb_mode: OwoRgbMode;
  readonly rgb_color: string;
  readonly rgb_est_ma: number;
  readonly leds: readonly [number, number, number][];
  readonly body: null;
}

export interface StoredAssetSummary {
  readonly asset_id: string;
  readonly kind: "avatar" | "foley_wav";
  readonly size: number;
}

export function isAvatarState(value: unknown): value is OwoAvatarState {
  return typeof value === "string" && (OWO_AVATAR_STATES as readonly string[]).includes(value);
}

export function isRgbMode(value: unknown): value is OwoRgbMode {
  return typeof value === "string" && (OWO_RGB_MODES as readonly string[]).includes(value);
}

export function isBuiltinFoleyClip(clipId: string): boolean {
  return (OWO_BUILTIN_FOLEY_CLIPS as readonly string[]).includes(clipId);
}

export function isValidAssetId(assetId: string): boolean {
  return (
    assetId.length > 0 &&
    assetId.length <= OWO_ASSET_ID_MAX_LENGTH &&
    ASSET_ID_PATTERN.test(assetId)
  );
}

export function utf8ByteLength(text: string): number {
  return utf8Encoder.encode(text).length;
}

export function encodeJsonCommandFrame(
  sequenceId: number,
  commandObject: Record<string, unknown>,
): Result<Uint8Array> {
  if (typeof commandObject.cmd !== "string" || commandObject.cmd.length === 0) {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, "command object must contain non-empty cmd string");
  }
  const jsonString = JSON.stringify(commandObject);
  const payload = utf8Encoder.encode(jsonString);
  return packWireFrame(OWO_FRAME_TYPE.COMMAND, sequenceId, payload);
}

export function decodeJsonPayloadObject(payload: Uint8Array): Result<Record<string, unknown>> {
  let decodedText: string;
  try {
    decodedText = utf8Decoder.decode(payload);
  } catch {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "frame payload is not valid UTF-8");
  }

  let parsed: unknown;
  try {
    parsed = JSON.parse(decodedText);
  } catch {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "frame payload is not valid JSON");
  }

  if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "frame JSON payload must be an object");
  }
  return ok(parsed as Record<string, unknown>);
}

export function decodeWireResponseFrame(frame: DecodedWireFrame): Result<WireResponseEnvelope> {
  if (frame.frameType !== OWO_FRAME_TYPE.RESPONSE) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, `expected RESPONSE frame (0x03), got 0x${frame.frameType.toString(16)}`);
  }
  const objectResult = decodeJsonPayloadObject(frame.payload);
  if (!objectResult.ok) {
    return objectResult;
  }
  const raw = objectResult.value;
  if (typeof raw.ok !== "boolean" || typeof raw.cmd !== "string" || typeof raw.code !== "number") {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "response JSON missing required ok/cmd/code fields");
  }
  return ok(raw as WireResponseEnvelope);
}

export function decodeTelemetryEventFrame(frame: DecodedWireFrame): Result<TelemetryStateEvent> {
  if (frame.frameType !== OWO_FRAME_TYPE.EVENT) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, `expected EVENT frame (0x04), got 0x${frame.frameType.toString(16)}`);
  }
  const objectResult = decodeJsonPayloadObject(frame.payload);
  if (!objectResult.ok) {
    return objectResult;
  }
  const raw = objectResult.value;
  if (raw.event !== "telemetry.state") {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, `unexpected event name ${String(raw.event)}`);
  }
  if (!Array.isArray(raw.leds) || raw.leds.length !== 6) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "telemetry.state missing 6-element leds array");
  }
  for (const tuple of raw.leds) {
    if (
      !Array.isArray(tuple) ||
      tuple.length !== 3 ||
      typeof tuple[0] !== "number" ||
      typeof tuple[1] !== "number" ||
      typeof tuple[2] !== "number"
    ) {
      return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "telemetry.state leds entry must be [r, g, b]");
    }
  }
  if (!isAvatarState(raw.active_avatar) || !isRgbMode(raw.rgb_mode)) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "telemetry.state has invalid active_avatar or rgb_mode");
  }
  if (typeof raw.pad_docked !== "boolean" || typeof raw.card_active !== "boolean") {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "telemetry.state missing required boolean flags");
  }
  return ok(raw as unknown as TelemetryStateEvent);
}

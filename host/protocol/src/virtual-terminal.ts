import { parseAndValidateFoleyWavHeader } from "./audio-wav.js";
import { decodeBase64Strict } from "./base64.js";
import {
  OWO_ASSET_MAX_LIST,
  OWO_AUDIO_HPF_CUTOFF_HZ,
  OWO_AUDIO_HW_GAIN_DB,
  OWO_AUDIO_MAX_WAV_BYTES,
  OWO_AUDIO_VOLUME_DEFAULT,
  OWO_AUDIO_VOLUME_MAX,
  OWO_AVATAR_SUBTITLE_MAX_BYTES,
  OWO_BOARD_NAME_V3,
  OWO_BOOTLOADER_CONFIRM_TOKEN,
  OWO_CAPABILITIES_V3,
  OWO_CARD_LINE_MAX_BYTES,
  OWO_CARD_MAX_LINES,
  OWO_CARD_MONO_MAX_BYTES,
  OWO_CARD_TITLE_MAX_BYTES,
  OWO_DISPLAY_BRIGHTNESS_DEFAULT,
  OWO_DISPLAY_BRIGHTNESS_MAX,
  OWO_DISPLAY_HEIGHT,
  OWO_DISPLAY_WIDTH,
  OWO_ERROR_CODE,
  OWO_ERROR_NAMES,
  OWO_FACTORY_WIPE_CONFIRM_TOKEN,
  OWO_FIRMWARE_VERSION_DEFAULT,
  OWO_FRAME_TYPE,
  OWO_HW_REV_V3,
  OWO_PIXEL_FLAG_FLUSH_ON_VSYNC,
  OWO_RGB_BRIGHTNESS_DEFAULT,
  OWO_RGB_DEFAULT_CAP_MA,
  OWO_RGB_HARD_MAX_CAP_MA,
  OWO_RGB_MIN_CAP_MA,
  OWO_RGB_SPEED_DEFAULT,
  OWO_TELEMETRY_DEFAULT_RATE_HZ,
  OWO_TELEMETRY_MAX_RATE_HZ,
  OWO_TELEMETRY_MIN_RATE_HZ,
  OWO_TIMER_MAX_DURATION_MS,
  OWO_WIFI_PASSWORD_MAX_BYTES,
  OWO_WIFI_SSID_MAX_BYTES,
  type OwoAvatarState,
  type OwoErrorCode,
  type OwoRgbMode,
} from "./constants.js";
import { packWireFrame, WireFrameStreamDecoder, type DecodedWireFrame } from "./cobs-crc.js";
import {
  decodeJsonPayloadObject,
  isAvatarState,
  isBuiltinFoleyClip,
  isRgbMode,
  isValidAssetId,
  utf8ByteLength,
  type StoredAssetSummary,
  type TelemetryStateEvent,
} from "./messages.js";
import { parseBinaryPixelHeader } from "./pixel-frame.js";
import {
  avatarAccentRgbColor,
  formatHexColor,
  parseHexColor,
  renderAmbientRgbFrame,
  type RgbColor,
  type RgbCurrentCapResult,
} from "./rgb-budget.js";

const utf8Encoder = new TextEncoder();

export interface VirtualStatusCardState {
  readonly title: string;
  readonly lines: readonly string[];
  readonly progress: number;
  readonly accent: string;
  readonly monoSnippet: string;
}

export interface VirtualFoleyEvent {
  readonly clipId: string;
  readonly effectiveVolume: number;
  readonly timestampMs: number;
}

export interface VirtualTerminalSnapshot {
  readonly activeAvatar: OwoAvatarState;
  readonly subtitle: string;
  readonly defaultAvatar: OwoAvatarState;
  readonly cardActive: boolean;
  readonly statusCard: VirtualStatusCardState | null;
  readonly amoledBrightness: number;
  readonly audioVolume: number;
  readonly audioMuted: boolean;
  readonly audioRailReady: boolean;
  readonly audioActive: boolean;
  readonly rgbMode: OwoRgbMode;
  readonly rgbColor: string;
  readonly rgbBrightness: number;
  readonly rgbSpeed: number;
  readonly rgbCapMa: number;
  readonly rgbEstMa: number;
  readonly rgbClamped: boolean;
  readonly leds: readonly RgbColor[];
  readonly padDocked: boolean;
  readonly wifiEnabled: boolean;
  readonly wifiConfigured: boolean;
  readonly assets: readonly StoredAssetSummary[];
  readonly lastFoleyEvent: VirtualFoleyEvent | null;
  readonly telemetryEnabled: boolean;
  readonly telemetryRateHz: number;
  readonly rebootCount: number;
}

export interface VirtualOwoTerminalOptions {
  readonly nowMs?: () => number;
  readonly padDocked?: boolean;
  readonly audioRailReady?: boolean;
}

interface StoredAssetRecord {
  readonly assetId: string;
  readonly kind: "avatar" | "foley_wav";
  readonly data: Uint8Array;
}

interface PendingAssetUpload {
  readonly assetId: string;
  readonly kind: "avatar" | "foley_wav";
  readonly totalSize: number;
  readonly buffer: Uint8Array;
  writtenBytes: number;
}

/**
 * Pure deterministic in-memory simulator of OwO Terminal S1-Audio (V3) firmware.
 * Consumes real COBS+CRC16 wire frames and returns exact docs/PROTOCOL.md v1 wire responses.
 */
export class VirtualOwoTerminal {
  private readonly nowMsProvider: () => number;
  private readonly streamDecoder = new WireFrameStreamDecoder();
  private readonly assets = new Map<string, StoredAssetRecord>();
  private readonly pendingUploads = new Map<string, PendingAssetUpload>();

  private activeAvatar: OwoAvatarState = "idle";
  private subtitle = "";
  private defaultAvatar: OwoAvatarState = "idle";
  private statusCard: VirtualStatusCardState | null = null;
  private amoledBrightness = OWO_DISPLAY_BRIGHTNESS_DEFAULT;
  private audioVolume = OWO_AUDIO_VOLUME_DEFAULT;
  private audioMuted = false;
  private audioRailReady: boolean;
  private audioActiveUntilMs = 0;
  private rgbMode: OwoRgbMode = "follow_avatar";
  private rgbColor: RgbColor = avatarAccentRgbColor("idle");
  private rgbBrightness = OWO_RGB_BRIGHTNESS_DEFAULT;
  private rgbSpeed = OWO_RGB_SPEED_DEFAULT;
  private rgbCapMa = OWO_RGB_DEFAULT_CAP_MA;
  private lastRgbFrame: RgbCurrentCapResult;
  private padDocked: boolean;
  private wifiEnabled = false;
  private wifiConfigured = false;
  private telemetryEnabled = false;
  private telemetryRateHz = 0;
  private telemetryHasEmitted = false;
  private lastTelemetryEmitMs = 0;
  private lastFoleyEvent: VirtualFoleyEvent | null = null;
  private rebootCount = 0;

  public constructor(options: VirtualOwoTerminalOptions = {}) {
    this.nowMsProvider = options.nowMs ?? (() => Date.now());
    this.padDocked = options.padDocked ?? true;
    this.audioRailReady = options.audioRailReady ?? true;
    this.lastRgbFrame = this.computeRgbFrame(this.nowMsProvider());
  }

  public setPadDocked(docked: boolean): void {
    this.padDocked = docked;
  }

  public setAudioRailReady(ready: boolean): void {
    this.audioRailReady = ready;
  }

  public onDisconnect(): void {
    this.streamDecoder.reset();
    this.pendingUploads.clear();
    this.telemetryEnabled = false;
    this.telemetryRateHz = 0;
    this.telemetryHasEmitted = false;
    this.lastTelemetryEmitMs = 0;
  }

  public getSnapshot(nowMs: number = this.nowMsProvider()): VirtualTerminalSnapshot {
    this.lastRgbFrame = this.computeRgbFrame(nowMs);
    return {
      activeAvatar: this.activeAvatar,
      subtitle: this.subtitle,
      defaultAvatar: this.defaultAvatar,
      cardActive: this.statusCard !== null,
      statusCard: this.statusCard,
      amoledBrightness: this.amoledBrightness,
      audioVolume: this.audioVolume,
      audioMuted: this.audioMuted,
      audioRailReady: this.audioRailReady,
      audioActive: nowMs < this.audioActiveUntilMs,
      rgbMode: this.rgbMode,
      rgbColor: formatHexColor(this.rgbColor),
      rgbBrightness: this.rgbBrightness,
      rgbSpeed: this.rgbSpeed,
      rgbCapMa: this.rgbCapMa,
      rgbEstMa: this.lastRgbFrame.estimatedMa,
      rgbClamped: this.lastRgbFrame.wasClamped,
      leds: this.lastRgbFrame.leds,
      padDocked: this.padDocked,
      wifiEnabled: this.wifiEnabled,
      wifiConfigured: this.wifiConfigured,
      assets: Array.from(this.assets.values()).map((asset) => ({
        asset_id: asset.assetId,
        kind: asset.kind,
        size: asset.data.length,
      })),
      lastFoleyEvent: this.lastFoleyEvent,
      telemetryEnabled: this.telemetryEnabled,
      telemetryRateHz: this.telemetryRateHz,
      rebootCount: this.rebootCount,
    };
  }

  public feedWireBytes(bytes: Uint8Array): Uint8Array[] {
    const decodedFrames = this.streamDecoder.feed(bytes);
    const wireResponses: Uint8Array[] = [];

    for (const frameResult of decodedFrames) {
      if (!frameResult.ok) {
        wireResponses.push(
          this.packErrorResponse(0, "frame", frameResult.error.code, frameResult.error.message),
        );
        continue;
      }
      wireResponses.push(this.dispatchDecodedFrame(frameResult.value));
    }

    return wireResponses;
  }

  public maybeEmitTelemetry(nowMs: number = this.nowMsProvider()): Uint8Array | null {
    if (!this.telemetryEnabled || this.telemetryRateHz <= 0) {
      return null;
    }
    const periodMs = Math.floor(1000 / this.telemetryRateHz);
    if (this.telemetryHasEmitted && nowMs - this.lastTelemetryEmitMs < periodMs) {
      return null;
    }

    const rgbFrame = this.computeRgbFrame(nowMs);
    this.lastRgbFrame = rgbFrame;
    const eventPayload: TelemetryStateEvent = {
      event: "telemetry.state",
      uptime_ms: Math.max(0, Math.floor(nowMs)),
      pad_docked: this.padDocked,
      active_avatar: this.activeAvatar,
      card_active: this.statusCard !== null,
      amoled_brightness: this.amoledBrightness,
      audio_active: nowMs < this.audioActiveUntilMs,
      audio_volume: this.audioVolume,
      audio_muted: this.audioMuted,
      rgb_mode: this.rgbMode,
      rgb_color: formatHexColor(this.rgbColor),
      rgb_est_ma: rgbFrame.estimatedMa,
      leds: rgbFrame.leds.map((led): [number, number, number] => [led.r, led.g, led.b]),
      body: null,
    };

    const packed = packWireFrame(
      OWO_FRAME_TYPE.EVENT,
      0,
      utf8Encoder.encode(JSON.stringify(eventPayload)),
    );
    if (!packed.ok) {
      return null;
    }
    this.telemetryHasEmitted = true;
    this.lastTelemetryEmitMs = nowMs;
    return packed.value;
  }

  private computeRgbFrame(nowMs: number): RgbCurrentCapResult {
    return renderAmbientRgbFrame(
      {
        mode: this.rgbMode,
        color: this.rgbColor,
        brightnessPercent: this.rgbBrightness,
        speedPercent: this.rgbSpeed,
        capMa: this.rgbCapMa,
      },
      this.activeAvatar,
      nowMs,
    );
  }

  private packJsonResponse(seq: number, body: Record<string, unknown>): Uint8Array {
    const packed = packWireFrame(
      OWO_FRAME_TYPE.RESPONSE,
      seq,
      utf8Encoder.encode(JSON.stringify(body)),
    );
    if (!packed.ok) {
      const fallback = packWireFrame(
        OWO_FRAME_TYPE.RESPONSE,
        seq,
        utf8Encoder.encode(
          JSON.stringify({
            ok: false,
            cmd: "frame",
            code: OWO_ERROR_CODE.ERR_OVERFLOW,
            err: OWO_ERROR_NAMES[OWO_ERROR_CODE.ERR_OVERFLOW],
            message: "response packing overflow",
          }),
        ),
      );
      return fallback.ok ? fallback.value : new Uint8Array([0x00]);
    }
    return packed.value;
  }

  private packErrorResponse(
    seq: number,
    cmd: string,
    code: OwoErrorCode,
    message: string,
  ): Uint8Array {
    return this.packJsonResponse(seq, {
      ok: false,
      cmd,
      code,
      err: OWO_ERROR_NAMES[code],
      message,
    });
  }

  private dispatchDecodedFrame(frame: DecodedWireFrame): Uint8Array {
    if (frame.frameType === OWO_FRAME_TYPE.BINARY_PIXEL) {
      const header = parseBinaryPixelHeader(frame.payload);
      if (!header.ok) {
        return this.packErrorResponse(frame.sequenceId, "frame.push", header.error.code, header.error.message);
      }
      return this.packJsonResponse(frame.sequenceId, {
        ok: true,
        cmd: "frame.push",
        code: OWO_ERROR_CODE.OK,
        x: header.value.x,
        y: header.value.y,
        w: header.value.width,
        h: header.value.height,
        flushed: (header.value.flags & OWO_PIXEL_FLAG_FLUSH_ON_VSYNC) !== 0,
      });
    }

    if (frame.frameType !== OWO_FRAME_TYPE.COMMAND) {
      return this.packErrorResponse(
        frame.sequenceId,
        "frame",
        OWO_ERROR_CODE.ERR_FRAMING,
        "unexpected host frame_type",
      );
    }

    const parsed = decodeJsonPayloadObject(frame.payload);
    if (!parsed.ok) {
      return this.packErrorResponse(frame.sequenceId, "frame", parsed.error.code, parsed.error.message);
    }

    const body = parsed.value;
    const cmd = body.cmd;
    if (typeof cmd !== "string" || cmd.length === 0) {
      return this.packErrorResponse(frame.sequenceId, "frame", OWO_ERROR_CODE.ERR_INVALID_ARG, "missing cmd");
    }

    switch (cmd) {
      case "hello":
      case "device.ping":
        return this.packJsonResponse(frame.sequenceId, {
          ok: true,
          cmd,
          code: OWO_ERROR_CODE.OK,
          protocol_version: 1,
          fw_version: OWO_FIRMWARE_VERSION_DEFAULT,
          hw_rev: OWO_HW_REV_V3,
          board: OWO_BOARD_NAME_V3,
          capabilities: [...OWO_CAPABILITIES_V3],
        });

      case "device.info":
      case "info":
        return this.handleDeviceInfo(frame.sequenceId, cmd);

      case "avatar.set":
        return this.handleAvatarSet(frame.sequenceId, body);

      case "anim.play":
        return this.handleAnimPlay(frame.sequenceId, body);

      case "foley.play":
        return this.handleFoleyPlay(frame.sequenceId, body);

      case "foley.stop":
        this.audioActiveUntilMs = 0;
        return this.packJsonResponse(frame.sequenceId, {
          ok: true,
          cmd: "foley.stop",
          code: OWO_ERROR_CODE.OK,
        });

      case "foley.mute":
        if (typeof body.muted !== "boolean") {
          return this.packErrorResponse(
            frame.sequenceId,
            "foley.mute",
            OWO_ERROR_CODE.ERR_INVALID_ARG,
            "missing muted boolean",
          );
        }
        this.audioMuted = body.muted;
        if (this.audioMuted) {
          this.audioActiveUntilMs = 0;
        }
        return this.packJsonResponse(frame.sequenceId, {
          ok: true,
          cmd: "foley.mute",
          code: OWO_ERROR_CODE.OK,
          audio_muted: this.audioMuted,
        });

      case "card.show":
        return this.handleCardShow(frame.sequenceId, body);

      case "card.clear":
        this.statusCard = null;
        return this.packJsonResponse(frame.sequenceId, {
          ok: true,
          cmd: "card.clear",
          code: OWO_ERROR_CODE.OK,
          card_active: false,
          active_avatar: this.activeAvatar,
        });

      case "rgb.set":
        return this.handleRgbSet(frame.sequenceId, body);

      case "asset.upload":
        return this.handleAssetUpload(frame.sequenceId, body);

      case "asset.list":
        return this.packJsonResponse(frame.sequenceId, {
          ok: true,
          cmd: "asset.list",
          code: OWO_ERROR_CODE.OK,
          assets: Array.from(this.assets.values()).map((asset) => ({
            asset_id: asset.assetId,
            kind: asset.kind,
            size: asset.data.length,
          })),
        });

      case "asset.delete":
        return this.handleAssetDelete(frame.sequenceId, body);

      case "config.get":
        return this.packConfigResponse(frame.sequenceId, "config.get");

      case "config.set":
        return this.handleConfigSet(frame.sequenceId, body);

      case "telemetry.subscribe":
        return this.handleTelemetrySubscribe(frame.sequenceId, body);

      case "system.factory_wipe":
        return this.handleFactoryWipe(frame.sequenceId, body);

      case "system.bootloader":
        return this.handleBootloader(frame.sequenceId, body);

      default:
        return this.packErrorResponse(
          frame.sequenceId,
          cmd,
          OWO_ERROR_CODE.ERR_UNKNOWN_COMMAND,
          "unknown command",
        );
    }
  }

  private handleDeviceInfo(seq: number, cmd: string): Uint8Array {
    const nowMs = this.nowMsProvider();
    this.lastRgbFrame = this.computeRgbFrame(nowMs);
    const usedBytes = Array.from(this.assets.values()).reduce((sum, item) => sum + item.data.length, 0);
    const freeStorageKb = Math.max(0, Math.floor((9800 * 1024 - usedBytes) / 1024));

    return this.packJsonResponse(seq, {
      ok: true,
      cmd,
      code: OWO_ERROR_CODE.OK,
      protocol_version: 1,
      fw_version: OWO_FIRMWARE_VERSION_DEFAULT,
      hw_rev: OWO_HW_REV_V3,
      board: OWO_BOARD_NAME_V3,
      display_width: OWO_DISPLAY_WIDTH,
      display_height: OWO_DISPLAY_HEIGHT,
      active_avatar: this.activeAvatar,
      card_active: this.statusCard !== null,
      amoled_brightness: this.amoledBrightness,
      audio_volume: this.audioVolume,
      audio_muted: this.audioMuted,
      audio_rail_ready: this.audioRailReady,
      audio_hpf_hz: OWO_AUDIO_HPF_CUTOFF_HZ,
      audio_gain_db: OWO_AUDIO_HW_GAIN_DB,
      rgb_mode: this.rgbMode,
      rgb_color: formatHexColor(this.rgbColor),
      rgb_brightness: this.rgbBrightness,
      rgb_speed: this.rgbSpeed,
      rgb_cap_ma: this.rgbCapMa,
      rgb_est_ma: this.lastRgbFrame.estimatedMa,
      pad_docked: this.padDocked,
      wifi_configured: this.wifiConfigured,
      user_asset_count: this.assets.size,
      free_storage_kb: freeStorageKb,
      uptime_ms: Math.max(0, Math.floor(nowMs)),
    });
  }

  private triggerFoleyClip(
    clipId: string,
    effectiveVolume: number,
  ): { readonly ok: true; readonly played: boolean } | { readonly ok: false; readonly code: OwoErrorCode; readonly message: string } {
    if (!isValidAssetId(clipId)) {
      return { ok: false, code: OWO_ERROR_CODE.ERR_INVALID_ARG, message: "invalid clip_id" };
    }
    const uploaded = this.assets.get(clipId);
    const exists = isBuiltinFoleyClip(clipId) || uploaded?.kind === "foley_wav";
    if (!exists) {
      return { ok: false, code: OWO_ERROR_CODE.ERR_NOT_FOUND, message: `clip "${clipId}" not found` };
    }
    if (this.audioMuted || effectiveVolume === 0) {
      return { ok: true, played: false };
    }
    if (!this.audioRailReady) {
      return {
        ok: false,
        code: OWO_ERROR_CODE.ERR_AUDIO_NOT_READY,
        message: "audio TPS2553 soft-start rail not ready",
      };
    }
    const nowMs = this.nowMsProvider();
    this.audioActiveUntilMs = nowMs + 650;
    this.lastFoleyEvent = {
      clipId,
      effectiveVolume,
      timestampMs: nowMs,
    };
    return { ok: true, played: true };
  }

  private handleAvatarSet(seq: number, body: Record<string, unknown>): Uint8Array {
    if (!isAvatarState(body.state)) {
      return this.packErrorResponse(seq, "avatar.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid avatar state");
    }
    const subtitle = body.subtitle === undefined ? "" : body.subtitle;
    if (typeof subtitle !== "string" || utf8ByteLength(subtitle) > OWO_AVATAR_SUBTITLE_MAX_BYTES) {
      return this.packErrorResponse(seq, "avatar.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid subtitle");
    }
    if (
      body.duration_ms !== undefined &&
      (typeof body.duration_ms !== "number" ||
        !Number.isInteger(body.duration_ms) ||
        body.duration_ms < 0 ||
        body.duration_ms > OWO_TIMER_MAX_DURATION_MS)
    ) {
      return this.packErrorResponse(seq, "avatar.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid duration_ms");
    }

    let foleyPlayed = false;
    if (body.foley !== undefined && body.foley !== "") {
      if (typeof body.foley !== "string") {
        return this.packErrorResponse(seq, "avatar.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid foley clip id");
      }
      const foleyResult = this.triggerFoleyClip(body.foley, this.audioVolume);
      if (!foleyResult.ok) {
        return this.packErrorResponse(seq, "avatar.set", foleyResult.code, foleyResult.message);
      }
      foleyPlayed = foleyResult.played;
    }

    this.activeAvatar = body.state;
    this.subtitle = subtitle;
    this.lastRgbFrame = this.computeRgbFrame(this.nowMsProvider());

    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "avatar.set",
      code: OWO_ERROR_CODE.OK,
      active_avatar: this.activeAvatar,
      foley_played: foleyPlayed,
    });
  }

  private handleAnimPlay(seq: number, body: Record<string, unknown>): Uint8Array {
    if (typeof body.asset_id !== "string" || !isValidAssetId(body.asset_id)) {
      return this.packErrorResponse(seq, "anim.play", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid asset_id");
    }
    const existing = this.assets.get(body.asset_id);
    if (!existing || existing.kind !== "avatar") {
      return this.packErrorResponse(seq, "anim.play", OWO_ERROR_CODE.ERR_NOT_FOUND, "animation asset not found");
    }
    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "anim.play",
      code: OWO_ERROR_CODE.OK,
      asset_id: body.asset_id,
    });
  }

  private handleFoleyPlay(seq: number, body: Record<string, unknown>): Uint8Array {
    if (typeof body.clip_id !== "string" || body.clip_id.length === 0) {
      return this.packErrorResponse(seq, "foley.play", OWO_ERROR_CODE.ERR_INVALID_ARG, "missing clip_id");
    }
    const effectiveVolume = body.volume === undefined ? this.audioVolume : body.volume;
    if (
      typeof effectiveVolume !== "number" ||
      !Number.isInteger(effectiveVolume) ||
      effectiveVolume < 0 ||
      effectiveVolume > OWO_AUDIO_VOLUME_MAX
    ) {
      return this.packErrorResponse(seq, "foley.play", OWO_ERROR_CODE.ERR_INVALID_ARG, "volume must be 0..100");
    }

    const result = this.triggerFoleyClip(body.clip_id, effectiveVolume);
    if (!result.ok) {
      return this.packErrorResponse(seq, "foley.play", result.code, result.message);
    }

    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "foley.play",
      code: OWO_ERROR_CODE.OK,
      clip_id: body.clip_id,
      played: result.played,
      muted: this.audioMuted,
      effective_volume: effectiveVolume,
    });
  }

  private handleCardShow(seq: number, body: Record<string, unknown>): Uint8Array {
    if (
      typeof body.title !== "string" ||
      body.title.length === 0 ||
      utf8ByteLength(body.title) > OWO_CARD_TITLE_MAX_BYTES
    ) {
      return this.packErrorResponse(seq, "card.show", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid title");
    }

    const linesRaw = body.lines === undefined ? [] : body.lines;
    if (!Array.isArray(linesRaw) || linesRaw.length > OWO_CARD_MAX_LINES) {
      return this.packErrorResponse(seq, "card.show", OWO_ERROR_CODE.ERR_INVALID_ARG, "lines must be <= 6 strings");
    }
    const lines: string[] = [];
    for (const line of linesRaw) {
      if (typeof line !== "string" || utf8ByteLength(line) > OWO_CARD_LINE_MAX_BYTES) {
        return this.packErrorResponse(seq, "card.show", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid card line");
      }
      lines.push(line);
    }

    const progress = body.progress === undefined ? -1 : body.progress;
    if (typeof progress !== "number" || !Number.isInteger(progress) || progress < -1 || progress > 100) {
      return this.packErrorResponse(seq, "card.show", OWO_ERROR_CODE.ERR_INVALID_ARG, "progress must be -1..100");
    }

    let accent = "#7C5CFF";
    if (body.accent !== undefined) {
      if (typeof body.accent !== "string") {
        return this.packErrorResponse(seq, "card.show", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid accent color");
      }
      const parsedAccent = parseHexColor(body.accent);
      if (!parsedAccent.ok) {
        return this.packErrorResponse(seq, "card.show", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid accent hex color");
      }
      accent = formatHexColor(parsedAccent.value);
    }

    const monoSnippet = body.mono_snippet === undefined ? "" : body.mono_snippet;
    if (typeof monoSnippet !== "string" || utf8ByteLength(monoSnippet) > OWO_CARD_MONO_MAX_BYTES) {
      return this.packErrorResponse(seq, "card.show", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid mono_snippet");
    }

    this.statusCard = {
      title: body.title,
      lines,
      progress,
      accent,
      monoSnippet,
    };

    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "card.show",
      code: OWO_ERROR_CODE.OK,
      card_active: true,
    });
  }

  private handleRgbSet(seq: number, body: Record<string, unknown>): Uint8Array {
    if (!isRgbMode(body.mode)) {
      return this.packErrorResponse(seq, "rgb.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid rgb mode");
    }

    let nextColor = this.rgbColor;
    if (body.color !== undefined) {
      if (typeof body.color !== "string") {
        return this.packErrorResponse(seq, "rgb.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid rgb color");
      }
      const parsedColor = parseHexColor(body.color);
      if (!parsedColor.ok) {
        return this.packErrorResponse(seq, "rgb.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid rgb hex color");
      }
      nextColor = parsedColor.value;
    }

    const nextBrightness = body.brightness === undefined ? this.rgbBrightness : body.brightness;
    if (
      typeof nextBrightness !== "number" ||
      !Number.isInteger(nextBrightness) ||
      nextBrightness < 0 ||
      nextBrightness > 100
    ) {
      return this.packErrorResponse(seq, "rgb.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "brightness must be 0..100");
    }

    const nextSpeed = body.speed === undefined ? this.rgbSpeed : body.speed;
    if (typeof nextSpeed !== "number" || !Number.isInteger(nextSpeed) || nextSpeed < 0 || nextSpeed > 100) {
      return this.packErrorResponse(seq, "rgb.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "speed must be 0..100");
    }

    this.rgbMode = body.mode;
    this.rgbColor = nextColor;
    this.rgbBrightness = nextBrightness;
    this.rgbSpeed = nextSpeed;
    this.lastRgbFrame = this.computeRgbFrame(this.nowMsProvider());

    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "rgb.set",
      code: OWO_ERROR_CODE.OK,
      rgb_mode: this.rgbMode,
      rgb_color: formatHexColor(this.rgbColor),
      rgb_brightness: this.rgbBrightness,
      rgb_speed: this.rgbSpeed,
      rgb_cap_ma: this.rgbCapMa,
      rgb_est_ma: this.lastRgbFrame.estimatedMa,
      clamped: this.lastRgbFrame.wasClamped,
    });
  }

  private handleAssetUpload(seq: number, body: Record<string, unknown>): Uint8Array {
    if (typeof body.asset_id !== "string" || !isValidAssetId(body.asset_id)) {
      return this.packErrorResponse(seq, "asset.upload", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid asset_id");
    }
    if (isBuiltinFoleyClip(body.asset_id)) {
      return this.packErrorResponse(
        seq,
        "asset.upload",
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        "cannot overwrite builtin clip",
      );
    }
    if (body.kind !== "avatar" && body.kind !== "foley_wav") {
      return this.packErrorResponse(
        seq,
        "asset.upload",
        OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT,
        "unsupported asset kind",
      );
    }
    if (
      typeof body.offset !== "number" ||
      !Number.isInteger(body.offset) ||
      body.offset < 0 ||
      body.offset > OWO_AUDIO_MAX_WAV_BYTES
    ) {
      return this.packErrorResponse(seq, "asset.upload", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid offset");
    }
    if (typeof body.total_size !== "number" || !Number.isInteger(body.total_size) || body.total_size <= 0) {
      return this.packErrorResponse(
        seq,
        "asset.upload",
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        "total_size must be positive",
      );
    }
    if (body.total_size > OWO_AUDIO_MAX_WAV_BYTES) {
      return this.packErrorResponse(
        seq,
        "asset.upload",
        OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE,
        "asset exceeds 256 KiB limit",
      );
    }
    if (typeof body.data_b64 !== "string") {
      return this.packErrorResponse(seq, "asset.upload", OWO_ERROR_CODE.ERR_INVALID_ARG, "missing data_b64");
    }
    const isFinal = body.final === true;
    if (body.final !== undefined && typeof body.final !== "boolean") {
      return this.packErrorResponse(seq, "asset.upload", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid final flag");
    }

    const decodedChunk = decodeBase64Strict(body.data_b64);
    if (decodedChunk === null) {
      return this.packErrorResponse(seq, "asset.upload", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid base64 data");
    }
    if (body.offset + decodedChunk.length > body.total_size) {
      return this.packErrorResponse(seq, "asset.upload", OWO_ERROR_CODE.ERR_OVERFLOW, "chunk exceeds total_size");
    }
    if (isFinal && body.offset + decodedChunk.length !== body.total_size) {
      return this.packErrorResponse(
        seq,
        "asset.upload",
        OWO_ERROR_CODE.ERR_FRAMING,
        "final chunk does not match total_size",
      );
    }
    if (body.kind === "foley_wav" && body.offset === 0) {
      const wavResult = parseAndValidateFoleyWavHeader(decodedChunk, body.total_size);
      if (!wavResult.ok) {
        return this.packErrorResponse(seq, "asset.upload", wavResult.error.code, wavResult.error.message);
      }
    }
    if (!this.assets.has(body.asset_id) && this.assets.size >= OWO_ASSET_MAX_LIST) {
      return this.packErrorResponse(seq, "asset.upload", OWO_ERROR_CODE.ERR_OVERFLOW, "asset quota reached");
    }

    let pending = this.pendingUploads.get(body.asset_id);
    if (body.offset === 0) {
      pending = {
        assetId: body.asset_id,
        kind: body.kind,
        totalSize: body.total_size,
        buffer: new Uint8Array(body.total_size),
        writtenBytes: 0,
      };
      this.pendingUploads.set(body.asset_id, pending);
    } else if (
      !pending ||
      pending.totalSize !== body.total_size ||
      pending.kind !== body.kind ||
      body.offset !== pending.writtenBytes
    ) {
      return this.packErrorResponse(
        seq,
        "asset.upload",
        OWO_ERROR_CODE.ERR_FRAMING,
        "upload chunk offset must be contiguous from offset 0",
      );
    }
    pending.buffer.set(decodedChunk, body.offset);
    pending.writtenBytes = body.offset + decodedChunk.length;

    if (isFinal) {
      this.assets.set(body.asset_id, {
        assetId: body.asset_id,
        kind: body.kind,
        data: pending.buffer,
      });
      this.pendingUploads.delete(body.asset_id);
    }

    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "asset.upload",
      code: OWO_ERROR_CODE.OK,
      asset_id: body.asset_id,
      bytes_written: decodedChunk.length,
      complete: isFinal,
    });
  }

  private handleAssetDelete(seq: number, body: Record<string, unknown>): Uint8Array {
    if (typeof body.asset_id !== "string" || !isValidAssetId(body.asset_id)) {
      return this.packErrorResponse(seq, "asset.delete", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid asset_id");
    }
    if (!this.assets.delete(body.asset_id)) {
      return this.packErrorResponse(seq, "asset.delete", OWO_ERROR_CODE.ERR_NOT_FOUND, "asset not found");
    }
    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "asset.delete",
      code: OWO_ERROR_CODE.OK,
      asset_id: body.asset_id,
    });
  }

  private packConfigResponse(seq: number, cmd: string): Uint8Array {
    return this.packJsonResponse(seq, {
      ok: true,
      cmd,
      code: OWO_ERROR_CODE.OK,
      amoled_brightness: this.amoledBrightness,
      audio_volume: this.audioVolume,
      audio_muted: this.audioMuted,
      rgb_mode: this.rgbMode,
      rgb_color: formatHexColor(this.rgbColor),
      rgb_brightness: this.rgbBrightness,
      rgb_speed: this.rgbSpeed,
      rgb_cap_ma: this.rgbCapMa,
      default_avatar: this.defaultAvatar,
      wifi_enabled: this.wifiEnabled,
      wifi_configured: this.wifiConfigured,
    });
  }

  private handleConfigSet(seq: number, body: Record<string, unknown>): Uint8Array {
    let nextAmoled = this.amoledBrightness;
    let nextVolume = this.audioVolume;
    let nextMuted = this.audioMuted;
    let nextRgbMode = this.rgbMode;
    let nextRgbColor = this.rgbColor;
    let nextRgbBrightness = this.rgbBrightness;
    let nextRgbSpeed = this.rgbSpeed;
    let nextRgbCapMa = this.rgbCapMa;
    let nextDefaultAvatar = this.defaultAvatar;
    let nextWifiEnabled = this.wifiEnabled;
    let nextWifiConfigured = this.wifiConfigured;

    if (body.amoled_brightness !== undefined) {
      if (
        typeof body.amoled_brightness !== "number" ||
        !Number.isInteger(body.amoled_brightness) ||
        body.amoled_brightness < 0 ||
        body.amoled_brightness > OWO_DISPLAY_BRIGHTNESS_MAX
      ) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "amoled_brightness must be 0..255");
      }
      nextAmoled = body.amoled_brightness;
    }

    if (body.audio_volume !== undefined) {
      if (
        typeof body.audio_volume !== "number" ||
        !Number.isInteger(body.audio_volume) ||
        body.audio_volume < 0 ||
        body.audio_volume > OWO_AUDIO_VOLUME_MAX
      ) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "audio_volume must be 0..100");
      }
      nextVolume = body.audio_volume;
    }

    if (body.audio_muted !== undefined) {
      if (typeof body.audio_muted !== "boolean") {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid audio_muted");
      }
      nextMuted = body.audio_muted;
    }

    if (body.rgb_brightness !== undefined) {
      if (
        typeof body.rgb_brightness !== "number" ||
        !Number.isInteger(body.rgb_brightness) ||
        body.rgb_brightness < 0 ||
        body.rgb_brightness > 100
      ) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "rgb_brightness must be 0..100");
      }
      nextRgbBrightness = body.rgb_brightness;
    }

    if (body.rgb_speed !== undefined) {
      if (
        typeof body.rgb_speed !== "number" ||
        !Number.isInteger(body.rgb_speed) ||
        body.rgb_speed < 0 ||
        body.rgb_speed > 100
      ) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "rgb_speed must be 0..100");
      }
      nextRgbSpeed = body.rgb_speed;
    }

    if (body.rgb_cap_ma !== undefined) {
      if (
        typeof body.rgb_cap_ma !== "number" ||
        !Number.isInteger(body.rgb_cap_ma) ||
        body.rgb_cap_ma < OWO_RGB_MIN_CAP_MA ||
        body.rgb_cap_ma > OWO_RGB_HARD_MAX_CAP_MA
      ) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "rgb_cap_ma must be 50..200");
      }
      nextRgbCapMa = body.rgb_cap_ma;
    }

    if (body.rgb_mode !== undefined) {
      if (!isRgbMode(body.rgb_mode)) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid rgb_mode");
      }
      nextRgbMode = body.rgb_mode;
    }

    if (body.rgb_color !== undefined) {
      if (typeof body.rgb_color !== "string") {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid rgb_color");
      }
      const parsedColor = parseHexColor(body.rgb_color);
      if (!parsedColor.ok) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid rgb_color");
      }
      nextRgbColor = parsedColor.value;
    }

    if (body.default_avatar !== undefined) {
      if (!isAvatarState(body.default_avatar)) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid default_avatar");
      }
      nextDefaultAvatar = body.default_avatar;
    }

    if (body.wifi_enabled !== undefined) {
      if (typeof body.wifi_enabled !== "boolean") {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid wifi_enabled");
      }
      nextWifiEnabled = body.wifi_enabled;
    }

    const hasSsid = body.wifi_ssid !== undefined;
    const hasPassword = body.wifi_password !== undefined;
    if (hasPassword && !hasSsid) {
      return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "wifi_password requires wifi_ssid");
    }
    if (hasSsid) {
      if (typeof body.wifi_ssid !== "string" || utf8ByteLength(body.wifi_ssid) > OWO_WIFI_SSID_MAX_BYTES) {
        return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid wifi_ssid");
      }
      if (hasPassword) {
        if (
          typeof body.wifi_password !== "string" ||
          utf8ByteLength(body.wifi_password) > OWO_WIFI_PASSWORD_MAX_BYTES
        ) {
          return this.packErrorResponse(seq, "config.set", OWO_ERROR_CODE.ERR_INVALID_ARG, "invalid wifi_password");
        }
      }
      if (body.wifi_ssid.length === 0) {
        nextWifiConfigured = false;
        nextWifiEnabled = false;
      } else {
        nextWifiConfigured = true;
      }
    }

    this.amoledBrightness = nextAmoled;
    this.audioVolume = nextVolume;
    this.audioMuted = nextMuted;
    if (this.audioMuted) {
      this.audioActiveUntilMs = 0;
    }
    this.rgbMode = nextRgbMode;
    this.rgbColor = nextRgbColor;
    this.rgbBrightness = nextRgbBrightness;
    this.rgbSpeed = nextRgbSpeed;
    this.rgbCapMa = nextRgbCapMa;
    this.defaultAvatar = nextDefaultAvatar;
    this.wifiEnabled = nextWifiEnabled;
    this.wifiConfigured = nextWifiConfigured;
    this.lastRgbFrame = this.computeRgbFrame(this.nowMsProvider());

    return this.packConfigResponse(seq, "config.set");
  }

  private handleTelemetrySubscribe(seq: number, body: Record<string, unknown>): Uint8Array {
    if (typeof body.enabled !== "boolean") {
      return this.packErrorResponse(
        seq,
        "telemetry.subscribe",
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        "missing enabled boolean",
      );
    }
    const rate = body.rate_hz === undefined ? OWO_TELEMETRY_DEFAULT_RATE_HZ : body.rate_hz;
    const minRate = body.enabled ? OWO_TELEMETRY_MIN_RATE_HZ : 0;
    if (
      typeof rate !== "number" ||
      !Number.isInteger(rate) ||
      rate < minRate ||
      rate > OWO_TELEMETRY_MAX_RATE_HZ
    ) {
      return this.packErrorResponse(
        seq,
        "telemetry.subscribe",
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        "rate_hz must be 1..30",
      );
    }
    this.telemetryEnabled = body.enabled;
    this.telemetryRateHz = body.enabled ? rate : 0;
    this.telemetryHasEmitted = false;
    this.lastTelemetryEmitMs = 0;
    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "telemetry.subscribe",
      code: OWO_ERROR_CODE.OK,
      enabled: this.telemetryEnabled,
      rate_hz: this.telemetryRateHz,
    });
  }

  private handleFactoryWipe(seq: number, body: Record<string, unknown>): Uint8Array {
    if (body.confirm !== OWO_FACTORY_WIPE_CONFIRM_TOKEN) {
      return this.packErrorResponse(
        seq,
        "system.factory_wipe",
        OWO_ERROR_CODE.ERR_CONFIRMATION_REQUIRED,
        "confirm must equal FACTORY_WIPE",
      );
    }

    this.audioActiveUntilMs = 0;
    this.assets.clear();
    this.pendingUploads.clear();
    this.activeAvatar = "idle";
    this.subtitle = "";
    this.defaultAvatar = "idle";
    this.statusCard = null;
    this.amoledBrightness = OWO_DISPLAY_BRIGHTNESS_DEFAULT;
    this.audioVolume = OWO_AUDIO_VOLUME_DEFAULT;
    this.audioMuted = false;
    this.rgbMode = "follow_avatar";
    this.rgbColor = avatarAccentRgbColor("idle");
    this.rgbBrightness = OWO_RGB_BRIGHTNESS_DEFAULT;
    this.rgbSpeed = OWO_RGB_SPEED_DEFAULT;
    this.rgbCapMa = OWO_RGB_DEFAULT_CAP_MA;
    this.wifiEnabled = false;
    this.wifiConfigured = false;
    this.telemetryEnabled = false;
    this.telemetryRateHz = 0;
    this.telemetryHasEmitted = false;
    this.lastFoleyEvent = null;
    this.rebootCount += 1;
    this.lastRgbFrame = this.computeRgbFrame(this.nowMsProvider());

    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "system.factory_wipe",
      code: OWO_ERROR_CODE.OK,
      rebooting: true,
    });
  }

  private handleBootloader(seq: number, body: Record<string, unknown>): Uint8Array {
    if (body.confirm !== OWO_BOOTLOADER_CONFIRM_TOKEN) {
      return this.packErrorResponse(
        seq,
        "system.bootloader",
        OWO_ERROR_CODE.ERR_CONFIRMATION_REQUIRED,
        "confirm must equal ESPFLASH",
      );
    }

    if (body.mode !== undefined && body.mode !== "espflash") {
      return this.packErrorResponse(
        seq,
        "system.bootloader",
        OWO_ERROR_CODE.ERR_INVALID_ARG,
        "mode must equal espflash",
      );
    }

    if (body.firmware_sha256 !== undefined) {
      if (
        typeof body.firmware_sha256 !== "string" ||
        !/^[0-9a-fA-F]{64}$/.test(body.firmware_sha256)
      ) {
        return this.packErrorResponse(
          seq,
          "system.bootloader",
          OWO_ERROR_CODE.ERR_INVALID_ARG,
          "firmware_sha256 must be 64 hex chars",
        );
      }
    }

    this.audioActiveUntilMs = 0;
    this.telemetryEnabled = false;
    this.telemetryRateHz = 0;
    this.telemetryHasEmitted = false;
    this.rebootCount += 1;

    return this.packJsonResponse(seq, {
      ok: true,
      cmd: "system.bootloader",
      code: OWO_ERROR_CODE.OK,
      mode: "espflash",
      bootloader: true,
    });
  }
}

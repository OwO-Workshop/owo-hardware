import {
  OWO_ASSET_UPLOAD_MAX_CHUNK_RAW_BYTES,
  OWO_AUDIO_VOLUME_DEFAULT,
  OWO_AVATAR_ACCENT_HEX,
  OWO_DISPLAY_BRIGHTNESS_DEFAULT,
  OWO_ERROR_CODE,
  OWO_FACTORY_WIPE_CONFIRM_TOKEN,
  OWO_FRAME_TYPE,
  OWO_PROTOCOL_FRAME_DELIMITER,
  OWO_RGB_BRIGHTNESS_DEFAULT,
  OWO_RGB_DEFAULT_CAP_MA,
  OWO_RGB_SPEED_DEFAULT,
  OWO_TELEMETRY_DEFAULT_RATE_HZ,
  OwoProtocolError,
  VirtualOwoTerminal,
  WireFrameStreamDecoder,
  decodeTelemetryEventFrame,
  decodeWireResponseFrame,
  encodeBase64,
  encodeJsonCommandFrame,
  err,
  isValidAssetId,
  ok,
  parseAndValidateFoleyWavHeader,
  renderAmbientRgbFrame,
  type DeviceInfoResponse,
  type OwoAvatarState,
  type OwoRgbMode,
  type Result,
  type RgbColor,
  type StoredAssetSummary,
  type TelemetryStateEvent,
  type WireResponseEnvelope,
} from "@owo-terminal/protocol";
import {
  VirtualWebSerialLink,
  openBrowserWebSerialLink,
  type WebSerialByteLink,
} from "./serial-adapter.js";

export type TerminalConnectionMode = "disconnected" | "virtual" | "webserial";

export interface TerminalStatusCardDraft {
  readonly title: string;
  readonly lines: readonly string[];
  readonly progress: number;
  readonly accent: string;
  readonly monoSnippet: string;
}

export interface TerminalUiState {
  readonly connectionMode: TerminalConnectionMode;
  readonly connectionLabel: string;
  readonly deviceInfo: DeviceInfoResponse | null;
  readonly activeAvatar: OwoAvatarState;
  readonly subtitle: string;
  readonly defaultAvatar: OwoAvatarState;
  readonly cardActive: boolean;
  readonly statusCard: TerminalStatusCardDraft | null;
  readonly amoledBrightness: number;
  readonly audioVolume: number;
  readonly audioMuted: boolean;
  readonly audioRailReady: boolean;
  readonly audioActive: boolean;
  readonly lastFoleyClipId: string | null;
  readonly lastFoleyTimestampMs: number;
  readonly rgbMode: OwoRgbMode;
  readonly rgbColor: string;
  readonly rgbBrightness: number;
  readonly rgbSpeed: number;
  readonly rgbCapMa: number;
  readonly rgbEstMa: number;
  readonly rgbClamped: boolean;
  readonly leds: readonly RgbColor[];
  readonly hasTelemetryLeds: boolean;
  readonly padDocked: boolean;
  readonly wifiEnabled: boolean;
  readonly wifiConfigured: boolean;
  readonly assets: readonly StoredAssetSummary[];
  readonly lastWireStatus: string;
}

export interface OwoTerminalControllerOptions {
  readonly nowMs?: () => number;
  readonly responseTimeoutMs?: number;
  readonly openWebSerial?: () => Promise<WebSerialByteLink>;
}

interface PendingCommand {
  readonly resolve: (value: Result<WireResponseEnvelope, OwoProtocolError>) => void;
  readonly timer: ReturnType<typeof setTimeout>;
}

function createInitialState(): TerminalUiState {
  const initialRgb = renderAmbientRgbFrame(
    {
      mode: "follow_avatar",
      color: { r: 0x7c, g: 0x5c, b: 0xff },
      brightnessPercent: OWO_RGB_BRIGHTNESS_DEFAULT,
      speedPercent: OWO_RGB_SPEED_DEFAULT,
      capMa: OWO_RGB_DEFAULT_CAP_MA,
    },
    "idle",
    0,
  );
  return {
    connectionMode: "disconnected",
    connectionLabel: "Disconnected",
    deviceInfo: null,
    activeAvatar: "idle",
    subtitle: "",
    defaultAvatar: "idle",
    cardActive: false,
    statusCard: null,
    amoledBrightness: OWO_DISPLAY_BRIGHTNESS_DEFAULT,
    audioVolume: OWO_AUDIO_VOLUME_DEFAULT,
    audioMuted: false,
    audioRailReady: true,
    audioActive: false,
    lastFoleyClipId: null,
    lastFoleyTimestampMs: 0,
    rgbMode: "follow_avatar",
    rgbColor: OWO_AVATAR_ACCENT_HEX.idle,
    rgbBrightness: OWO_RGB_BRIGHTNESS_DEFAULT,
    rgbSpeed: OWO_RGB_SPEED_DEFAULT,
    rgbCapMa: OWO_RGB_DEFAULT_CAP_MA,
    rgbEstMa: initialRgb.estimatedMa,
    rgbClamped: initialRgb.wasClamped,
    leds: initialRgb.leds,
    hasTelemetryLeds: false,
    padDocked: true,
    wifiEnabled: false,
    wifiConfigured: false,
    assets: [],
    lastWireStatus: "Ready",
  };
}

/**
 * OwO Terminal WebSerial + Offline Virtual Device state controller.
 * Always speaks canonical COBS+CRC16 Wire Protocol v1 frames across the byte link seam.
 */
export class OwoTerminalController {
  private readonly nowMs: () => number;
  private readonly responseTimeoutMs: number;
  private readonly openWebSerialFn: () => Promise<WebSerialByteLink>;
  private readonly listeners = new Set<(state: TerminalUiState) => void>();
  private readonly streamDecoder = new WireFrameStreamDecoder();
  private readonly pendingBySeq = new Map<number, PendingCommand>();

  private state: TerminalUiState = createInitialState();
  private link: WebSerialByteLink | null = null;
  private virtualDevice: VirtualOwoTerminal | null = null;
  private unsubscribeData: (() => void) | null = null;
  private unsubscribeDisconnect: (() => void) | null = null;
  private nextSequenceId = 1;

  public constructor(options: OwoTerminalControllerOptions = {}) {
    this.nowMs = options.nowMs ?? (() => Date.now());
    this.responseTimeoutMs = options.responseTimeoutMs ?? 2000;
    this.openWebSerialFn = options.openWebSerial ?? openBrowserWebSerialLink;
  }

  public getState(): TerminalUiState {
    return this.state;
  }

  public subscribe(listener: (state: TerminalUiState) => void): () => void {
    this.listeners.add(listener);
    listener(this.state);
    return () => {
      this.listeners.delete(listener);
    };
  }

  public async connectVirtual(): Promise<Result<DeviceInfoResponse, OwoProtocolError>> {
    await this.disconnect();
    const virtualDevice = new VirtualOwoTerminal({ nowMs: this.nowMs, padDocked: this.state.padDocked });
    const virtualLink = new VirtualWebSerialLink(virtualDevice);
    this.virtualDevice = virtualDevice;
    return this.attachAndBootstrap(virtualLink, "virtual");
  }

  public async connectWebSerial(): Promise<Result<DeviceInfoResponse, OwoProtocolError>> {
    // Checks before effects (PROG-064): acquire browser port BEFORE tearing down active Offline Preview.
    let nextLink: WebSerialByteLink;
    try {
      nextLink = await this.openWebSerialFn();
    } catch (connectError) {
      const message = connectError instanceof Error ? connectError.message : String(connectError);
      return err(new OwoProtocolError(OWO_ERROR_CODE.ERR_FRAMING, message));
    }

    await this.disconnect();
    this.virtualDevice = null;
    return this.attachAndBootstrap(nextLink, "webserial");
  }

  public async disconnect(): Promise<void> {
    this.failAllPending(new OwoProtocolError(OWO_ERROR_CODE.ERR_FRAMING, "connection closed"));
    if (this.unsubscribeData) {
      this.unsubscribeData();
      this.unsubscribeData = null;
    }
    if (this.unsubscribeDisconnect) {
      this.unsubscribeDisconnect();
      this.unsubscribeDisconnect = null;
    }
    const existing = this.link;
    this.link = null;
    this.virtualDevice = null;
    this.streamDecoder.reset();
    if (existing) {
      await existing.close();
    }
    this.updateState({
      connectionMode: "disconnected",
      connectionLabel: "Disconnected",
      hasTelemetryLeds: false,
      lastWireStatus: "Disconnected",
    });
  }

  public setVirtualPadDocked(docked: boolean): void {
    if (this.virtualDevice) {
      this.virtualDevice.setPadDocked(docked);
    }
    this.updateState({ padDocked: docked });
  }

  public async refreshDeviceState(): Promise<Result<DeviceInfoResponse, OwoProtocolError>> {
    const infoResult = await this.sendCommand({ cmd: "device.info" });
    if (!infoResult.ok) {
      return infoResult;
    }
    const info = infoResult.value as DeviceInfoResponse;
    const configResult = await this.sendCommand({ cmd: "config.get" });
    const assetListResult = await this.sendCommand({ cmd: "asset.list" });

    const assets =
      assetListResult.ok && Array.isArray(assetListResult.value.assets)
        ? (assetListResult.value.assets as StoredAssetSummary[])
        : this.state.assets;

    this.updateState({
      deviceInfo: info,
      activeAvatar: info.active_avatar,
      cardActive: info.card_active,
      amoledBrightness: info.amoled_brightness,
      audioVolume: info.audio_volume,
      audioMuted: info.audio_muted,
      audioRailReady: info.audio_rail_ready,
      rgbMode: info.rgb_mode,
      rgbColor: info.rgb_color,
      rgbBrightness: info.rgb_brightness,
      rgbSpeed: info.rgb_speed,
      rgbCapMa: info.rgb_cap_ma,
      rgbEstMa: info.rgb_est_ma,
      padDocked: info.pad_docked,
      wifiConfigured: info.wifi_configured,
      wifiEnabled:
        configResult.ok && typeof configResult.value.wifi_enabled === "boolean"
          ? configResult.value.wifi_enabled
          : this.state.wifiEnabled,
      defaultAvatar:
        configResult.ok && typeof configResult.value.default_avatar === "string"
          ? (configResult.value.default_avatar as OwoAvatarState)
          : this.state.defaultAvatar,
      assets,
      lastWireStatus: `Synced ${info.hw_rev} (fw ${info.fw_version})`,
    });

    return ok(info);
  }

  public async setAvatarState(
    avatarState: OwoAvatarState,
    subtitle: string = "",
    foley?: string,
  ): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const response = await this.sendCommand({
      cmd: "avatar.set",
      state: avatarState,
      subtitle,
      ...(foley ? { foley } : {}),
    });
    if (!response.ok) return response;

    this.updateState({
      activeAvatar: avatarState,
      subtitle,
      ...(foley && response.value.foley_played === true
        ? { lastFoleyClipId: foley, lastFoleyTimestampMs: this.nowMs(), audioActive: true }
        : {}),
      lastWireStatus: `Avatar → ${avatarState}`,
    });
    return response;
  }

  public async showStatusCard(
    card: TerminalStatusCardDraft,
  ): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const response = await this.sendCommand({
      cmd: "card.show",
      title: card.title,
      lines: [...card.lines],
      progress: card.progress,
      accent: card.accent,
      ...(card.monoSnippet.length > 0 ? { mono_snippet: card.monoSnippet } : {}),
    });
    if (!response.ok) return response;

    this.updateState({
      cardActive: true,
      statusCard: card,
      lastWireStatus: `Status Card → ${card.title}`,
    });
    return response;
  }

  public async clearStatusCard(): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const response = await this.sendCommand({ cmd: "card.clear" });
    if (!response.ok) return response;

    this.updateState({
      cardActive: false,
      statusCard: null,
      lastWireStatus: "Status Card cleared",
    });
    return response;
  }

  public async playFoley(
    clipId: string,
    volume?: number,
  ): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const response = await this.sendCommand({
      cmd: "foley.play",
      clip_id: clipId,
      ...(volume !== undefined ? { volume } : {}),
    });
    if (!response.ok) return response;

    const played = response.value.played === true;
    this.updateState({
      lastFoleyClipId: clipId,
      ...(played ? { lastFoleyTimestampMs: this.nowMs(), audioActive: true } : {}),
      lastWireStatus: played ? `Foley played: ${clipId}` : `Foley muted: ${clipId}`,
    });
    return response;
  }

  public async stopFoley(): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const response = await this.sendCommand({ cmd: "foley.stop" });
    if (!response.ok) return response;
    this.updateState({ audioActive: false, lastWireStatus: "Foley stopped" });
    return response;
  }

  public async setAudioMuted(muted: boolean): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const response = await this.sendCommand({ cmd: "foley.mute", muted });
    if (!response.ok) return response;
    this.updateState({
      audioMuted: muted,
      audioActive: muted ? false : this.state.audioActive,
      lastWireStatus: muted ? "Audio muted" : "Audio unmuted",
    });
    return response;
  }

  public async setAmbientRgb(params: {
    readonly mode: OwoRgbMode;
    readonly color?: string;
    readonly brightness?: number;
    readonly speed?: number;
  }): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const response = await this.sendCommand({
      cmd: "rgb.set",
      mode: params.mode,
      ...(params.color !== undefined ? { color: params.color } : {}),
      ...(params.brightness !== undefined ? { brightness: params.brightness } : {}),
      ...(params.speed !== undefined ? { speed: params.speed } : {}),
    });
    if (!response.ok) return response;

    this.updateState({
      rgbMode: (response.value.rgb_mode as OwoRgbMode) ?? params.mode,
      rgbColor: typeof response.value.rgb_color === "string" ? response.value.rgb_color : this.state.rgbColor,
      rgbBrightness:
        typeof response.value.rgb_brightness === "number"
          ? response.value.rgb_brightness
          : this.state.rgbBrightness,
      rgbSpeed:
        typeof response.value.rgb_speed === "number" ? response.value.rgb_speed : this.state.rgbSpeed,
      rgbCapMa:
        typeof response.value.rgb_cap_ma === "number" ? response.value.rgb_cap_ma : this.state.rgbCapMa,
      rgbEstMa:
        typeof response.value.rgb_est_ma === "number" ? response.value.rgb_est_ma : this.state.rgbEstMa,
      rgbClamped: response.value.clamped === true,
      lastWireStatus: `Light bar → ${params.mode} (${String(response.value.rgb_est_ma)} mA)`,
    });
    return response;
  }

  public async updateConfig(patch: {
    readonly amoledBrightness?: number;
    readonly audioVolume?: number;
    readonly audioMuted?: boolean;
    readonly rgbCapMa?: number;
    readonly defaultAvatar?: OwoAvatarState;
    readonly wifiEnabled?: boolean;
    readonly wifiSsid?: string;
    readonly wifiPassword?: string;
  }): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const command: Record<string, unknown> = { cmd: "config.set" };
    if (patch.amoledBrightness !== undefined) command.amoled_brightness = patch.amoledBrightness;
    if (patch.audioVolume !== undefined) command.audio_volume = patch.audioVolume;
    if (patch.audioMuted !== undefined) command.audio_muted = patch.audioMuted;
    if (patch.rgbCapMa !== undefined) command.rgb_cap_ma = patch.rgbCapMa;
    if (patch.defaultAvatar !== undefined) command.default_avatar = patch.defaultAvatar;
    if (patch.wifiEnabled !== undefined) command.wifi_enabled = patch.wifiEnabled;
    if (patch.wifiSsid !== undefined) command.wifi_ssid = patch.wifiSsid;
    if (patch.wifiPassword !== undefined) command.wifi_password = patch.wifiPassword;

    const response = await this.sendCommand(command);
    if (!response.ok) return response;

    this.updateState({
      amoledBrightness:
        typeof response.value.amoled_brightness === "number"
          ? response.value.amoled_brightness
          : this.state.amoledBrightness,
      audioVolume:
        typeof response.value.audio_volume === "number"
          ? response.value.audio_volume
          : this.state.audioVolume,
      audioMuted:
        typeof response.value.audio_muted === "boolean"
          ? response.value.audio_muted
          : this.state.audioMuted,
      rgbCapMa:
        typeof response.value.rgb_cap_ma === "number"
          ? response.value.rgb_cap_ma
          : this.state.rgbCapMa,
      defaultAvatar:
        typeof response.value.default_avatar === "string"
          ? (response.value.default_avatar as OwoAvatarState)
          : this.state.defaultAvatar,
      wifiEnabled:
        typeof response.value.wifi_enabled === "boolean"
          ? response.value.wifi_enabled
          : this.state.wifiEnabled,
      wifiConfigured:
        typeof response.value.wifi_configured === "boolean"
          ? response.value.wifi_configured
          : this.state.wifiConfigured,
      lastWireStatus: "Settings saved to NVS",
    });
    return response;
  }

  public async uploadFoleyWav(
    assetId: string,
    wavBytes: Uint8Array,
    onProgress?: (percent: number) => void,
  ): Promise<Result<StoredAssetSummary, OwoProtocolError>> {
    if (!isValidAssetId(assetId)) {
      return err(
        new OwoProtocolError(
          OWO_ERROR_CODE.ERR_INVALID_ARG,
          "asset_id must be 1..48 chars matching [a-zA-Z0-9_-]",
        ),
      );
    }
    const wavCheck = parseAndValidateFoleyWavHeader(wavBytes, wavBytes.length);
    if (!wavCheck.ok) {
      return wavCheck;
    }

    for (let offset = 0; offset < wavBytes.length; offset += OWO_ASSET_UPLOAD_MAX_CHUNK_RAW_BYTES) {
      const end = Math.min(wavBytes.length, offset + OWO_ASSET_UPLOAD_MAX_CHUNK_RAW_BYTES);
      const chunk = wavBytes.subarray(offset, end);
      const isFinal = end >= wavBytes.length;

      const chunkResult = await this.sendCommand({
        cmd: "asset.upload",
        asset_id: assetId,
        kind: "foley_wav",
        offset,
        total_size: wavBytes.length,
        data_b64: encodeBase64(chunk),
        final: isFinal,
      });
      if (!chunkResult.ok) {
        return chunkResult;
      }
      if (onProgress) {
        onProgress(Math.round((end / wavBytes.length) * 100));
      }
    }

    const listResult = await this.sendCommand({ cmd: "asset.list" });
    if (listResult.ok && Array.isArray(listResult.value.assets)) {
      this.updateState({
        assets: listResult.value.assets as StoredAssetSummary[],
        lastWireStatus: `Uploaded Foley clip "${assetId}" (${wavBytes.length} B)`,
      });
    }

    return ok({ asset_id: assetId, kind: "foley_wav", size: wavBytes.length });
  }

  public async deleteAsset(assetId: string): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const response = await this.sendCommand({ cmd: "asset.delete", asset_id: assetId });
    if (!response.ok) return response;

    this.updateState({
      assets: this.state.assets.filter((item) => item.asset_id !== assetId),
      lastWireStatus: `Deleted asset "${assetId}"`,
    });
    return response;
  }

  public async factoryWipe(
    confirmationToken: string,
  ): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    if (confirmationToken !== OWO_FACTORY_WIPE_CONFIRM_TOKEN) {
      return err(
        new OwoProtocolError(
          OWO_ERROR_CODE.ERR_CONFIRMATION_REQUIRED,
          `Type ${OWO_FACTORY_WIPE_CONFIRM_TOKEN} exactly to authorize Factory Wipe`,
        ),
      );
    }

    const response = await this.sendCommand({
      cmd: "system.factory_wipe",
      confirm: confirmationToken,
    });
    if (!response.ok) return response;

    this.updateState({
      activeAvatar: "idle",
      subtitle: "",
      defaultAvatar: "idle",
      cardActive: false,
      statusCard: null,
      amoledBrightness: OWO_DISPLAY_BRIGHTNESS_DEFAULT,
      audioVolume: OWO_AUDIO_VOLUME_DEFAULT,
      audioMuted: false,
      audioActive: false,
      rgbMode: "follow_avatar",
      rgbColor: OWO_AVATAR_ACCENT_HEX.idle,
      rgbBrightness: OWO_RGB_BRIGHTNESS_DEFAULT,
      rgbSpeed: OWO_RGB_SPEED_DEFAULT,
      rgbCapMa: OWO_RGB_DEFAULT_CAP_MA,
      wifiEnabled: false,
      wifiConfigured: false,
      assets: [],
      lastWireStatus: "Factory Wipe complete — device rebooted to gift-ready defaults",
    });

    if (this.state.connectionMode === "virtual") {
      const subResult = await this.sendCommand({
        cmd: "telemetry.subscribe",
        enabled: true,
        rate_hz: OWO_TELEMETRY_DEFAULT_RATE_HZ,
      });
      if (!subResult.ok) {
        this.updateState({ lastWireStatus: `Wipe complete (telemetry subscribe: ${subResult.error.message})` });
      }
    }
    return response;
  }

  private async attachAndBootstrap(
    link: WebSerialByteLink,
    mode: "virtual" | "webserial",
  ): Promise<Result<DeviceInfoResponse, OwoProtocolError>> {
    this.link = link;
    this.streamDecoder.reset();

    this.unsubscribeData = link.onData((chunk) => {
      const frames = this.streamDecoder.feed(chunk);
      for (const frameResult of frames) {
        if (!frameResult.ok) continue;
        const frame = frameResult.value;
        if (frame.frameType === OWO_FRAME_TYPE.RESPONSE) {
          const decoded = decodeWireResponseFrame(frame);
          if (!decoded.ok) continue;
          const pending = this.pendingBySeq.get(frame.sequenceId);
          if (!pending) continue;
          clearTimeout(pending.timer);
          this.pendingBySeq.delete(frame.sequenceId);
          if (!decoded.value.ok) {
            pending.resolve(
              err(
                new OwoProtocolError(
                  decoded.value.code,
                  decoded.value.message ?? decoded.value.err ?? "device returned NACK",
                ),
              ),
            );
          } else {
            pending.resolve(ok(decoded.value));
          }
        } else if (frame.frameType === OWO_FRAME_TYPE.EVENT) {
          const eventResult = decodeTelemetryEventFrame(frame);
          if (eventResult.ok) {
            this.applyTelemetryEvent(eventResult.value);
          }
        }
      }
    });

    this.unsubscribeDisconnect = link.onDisconnect(() => {
      if (this.link === link) {
        this.link = null;
        this.failAllPending(new OwoProtocolError(OWO_ERROR_CODE.ERR_FRAMING, "USB serial disconnected"));
        this.updateState({
          connectionMode: "disconnected",
          connectionLabel: "Disconnected",
          hasTelemetryLeds: false,
          lastWireStatus: "USB disconnected — reconnect or switch to Offline Preview",
        });
      }
    });

    try {
      await link.write(new Uint8Array([OWO_PROTOCOL_FRAME_DELIMITER]));
    } catch (flushError) {
      const message = flushError instanceof Error ? flushError.message : String(flushError);
      await this.disconnect();
      return err(new OwoProtocolError(OWO_ERROR_CODE.ERR_FRAMING, `flush write failed: ${message}`));
    }

    const helloResult = await this.sendCommand({ cmd: "hello" });
    if (!helloResult.ok) {
      await this.disconnect();
      return helloResult;
    }

    this.updateState({
      connectionMode: mode,
      connectionLabel: link.label,
    });

    const infoResult = await this.refreshDeviceState();
    if (!infoResult.ok) {
      await this.disconnect();
      return infoResult;
    }

    const subResult = await this.sendCommand({
      cmd: "telemetry.subscribe",
      enabled: true,
      rate_hz: OWO_TELEMETRY_DEFAULT_RATE_HZ,
    });
    if (!subResult.ok) {
      this.updateState({ lastWireStatus: `Connected (telemetry unavailable: ${subResult.error.message})` });
    }

    return infoResult;
  }

  private applyTelemetryEvent(event: TelemetryStateEvent): void {
    const leds: RgbColor[] = event.leds.map(([r, g, b]) => ({ r, g, b }));
    const audioStarted = event.audio_active && !this.state.audioActive;
    this.updateState({
      padDocked: event.pad_docked,
      activeAvatar: event.active_avatar,
      cardActive: event.card_active,
      amoledBrightness: event.amoled_brightness,
      audioActive: event.audio_active,
      ...(audioStarted ? { lastFoleyTimestampMs: this.nowMs() } : {}),
      audioVolume: event.audio_volume,
      audioMuted: event.audio_muted,
      rgbMode: event.rgb_mode,
      rgbColor: event.rgb_color,
      rgbEstMa: event.rgb_est_ma,
      leds,
      hasTelemetryLeds: true,
    });
  }

  private async sendCommand(
    commandObject: Record<string, unknown>,
  ): Promise<Result<WireResponseEnvelope, OwoProtocolError>> {
    const activeLink = this.link;
    if (!activeLink) {
      return err(new OwoProtocolError(OWO_ERROR_CODE.ERR_FRAMING, "No active Terminal connection"));
    }

    const seq = this.nextSequenceId;
    this.nextSequenceId = this.nextSequenceId >= 0xffff ? 1 : this.nextSequenceId + 1;

    const encoded = encodeJsonCommandFrame(seq, commandObject);
    if (!encoded.ok) {
      return encoded;
    }

    const responsePromise = new Promise<Result<WireResponseEnvelope, OwoProtocolError>>((resolve) => {
      const timer = setTimeout(() => {
        this.pendingBySeq.delete(seq);
        resolve(
          err(
            new OwoProtocolError(
              OWO_ERROR_CODE.ERR_FRAMING,
              `command "${String(commandObject.cmd)}" timed out after ${this.responseTimeoutMs} ms`,
            ),
          ),
        );
      }, this.responseTimeoutMs);

      this.pendingBySeq.set(seq, { resolve, timer });
    });

    try {
      await activeLink.write(encoded.value);
    } catch (writeError) {
      const pending = this.pendingBySeq.get(seq);
      if (pending) {
        clearTimeout(pending.timer);
        this.pendingBySeq.delete(seq);
      }
      const message = writeError instanceof Error ? writeError.message : String(writeError);
      return err(new OwoProtocolError(OWO_ERROR_CODE.ERR_FRAMING, `write failed: ${message}`));
    }

    return responsePromise;
  }

  private failAllPending(error: OwoProtocolError): void {
    for (const [seq, pending] of this.pendingBySeq.entries()) {
      clearTimeout(pending.timer);
      this.pendingBySeq.delete(seq);
      pending.resolve(err(error));
    }
  }

  private updateState(patch: Partial<TerminalUiState>): void {
    this.state = { ...this.state, ...patch };
    for (const listener of this.listeners) {
      listener(this.state);
    }
  }
}

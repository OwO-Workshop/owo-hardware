import {
  OWO_FACTORY_WIPE_CONFIRM_TOKEN,
  type OwoAvatarState,
  type OwoBuiltinFoleyClipId,
  type OwoRgbMode,
} from "@owo-workshop/protocol";
import {
  invokeHardwareTool,
  unwrapControlRecord,
  type HardwareApprovalHandler,
  type OwOControlCaller,
} from "../hardware-approval.js";
import { getGlobalOwOUICaller } from "../pad-hid-transport.js";

const ESPFLASH_CONFIRM_TOKEN = "ESPFLASH";

export type HardwareUiRoute = "terminal" | "pad" | "firmware" | "viewer";

export function resolveHardwareUiRoute(pathname: string, hash: string): HardwareUiRoute {
  const cleanHash = (hash.replace(/^#/, "").split("?")[0] ?? "").trim().toLowerCase();
  if (
    cleanHash === "pad" ||
    cleanHash === "terminal" ||
    cleanHash === "firmware" ||
    cleanHash === "viewer"
  ) {
    return cleanHash;
  }
  const segments = pathname
    .toLowerCase()
    .split("/")
    .map((segment) => segment.trim())
    .filter((segment) => segment.length > 0);
  const last = segments[segments.length - 1];
  if (last === "pad" || last === "firmware" || last === "viewer") {
    return last;
  }
  return "terminal";
}

export interface TerminalBrokerStatus {
  readonly connected: boolean;
  readonly port: string | null;
  readonly firmwareVersion: string | null;
  readonly activeAvatar: string | null;
  readonly padDocked: boolean;
}

export interface StatusCardParams {
  readonly title: string;
  readonly lines?: readonly string[];
  readonly progress?: number;
  readonly accent?: string;
  readonly monoSnippet?: string;
}

export interface FirmwareFlashParams {
  readonly firmwareSha256?: string;
  readonly port?: string;
}

export interface HardwareControlClientOptions {
  readonly onApproval?: HardwareApprovalHandler;
}

export interface HardwareControlClient {
  getTheme(): Promise<Record<string, unknown>>;
  getConfig(): Promise<Record<string, unknown>>;
  getShellNav(): Promise<Record<string, unknown>>;
  getTerminalStatus(): Promise<TerminalBrokerStatus>;
  setAvatarState(
    state: OwoAvatarState,
    subtitle?: string,
    options?: { readonly durationMs?: number; readonly foley?: string },
  ): Promise<Record<string, unknown>>;
  setAmbientRgb(params: {
    readonly mode: OwoRgbMode;
    readonly color?: string;
    readonly brightness?: number;
    readonly speed?: number;
  }): Promise<Record<string, unknown>>;
  playFoley(clipId: OwoBuiltinFoleyClipId, volume?: number): Promise<Record<string, unknown>>;
  showStatusCard(params: StatusCardParams): Promise<Record<string, unknown>>;
  clearCard(): Promise<Record<string, unknown>>;
  requestFirmwareFlash(params?: FirmwareFlashParams): Promise<Record<string, unknown>>;
  requestFactoryWipe(): Promise<Record<string, unknown>>;
}

function normalizeTerminalStatus(raw: unknown): TerminalBrokerStatus {
  const rec = unwrapControlRecord(raw);
  return {
    connected: rec.connected === true,
    port: typeof rec.port === "string" && rec.port.trim().length > 0 ? rec.port : null,
    firmwareVersion:
      typeof rec.firmware_version === "string" && rec.firmware_version.trim().length > 0
        ? rec.firmware_version
        : null,
    activeAvatar:
      typeof rec.active_avatar === "string" && rec.active_avatar.trim().length > 0
        ? rec.active_avatar
        : null,
    padDocked: rec.pad_docked === true,
  };
}

/**
 * Thin API client for `owo-control`'s `/api/config` and canonical `/api/svc/hardware/*`
 * endpoints (`owo-hw-broker`), delegating transport + token auth to `OwOUI.call` (zero raw `fetch`).
 */
export function createHardwareControlClient(
  injectedCaller?: OwOControlCaller,
  options?: HardwareControlClientOptions,
): HardwareControlClient {
  const resolveCaller = (): OwOControlCaller => {
    const caller = injectedCaller ?? getGlobalOwOUICaller();
    if (!caller) {
      throw new Error("OwO Control transport (OwOUI.call) is unavailable in this environment.");
    }
    return caller;
  };

  const invokeHardware = async (
    action: string,
    payload: Record<string, unknown>,
  ): Promise<Record<string, unknown>> =>
    invokeHardwareTool({
      caller: resolveCaller(),
      action,
      payload,
      onApproval: options?.onApproval,
    });

  return {
    async getTheme(): Promise<Record<string, unknown>> {
      return unwrapControlRecord(await resolveCaller()("/api/theme", undefined, { method: "GET" }));
    },
    async getConfig(): Promise<Record<string, unknown>> {
      return unwrapControlRecord(await resolveCaller()("/api/config", undefined, { method: "GET" }));
    },
    async getShellNav(): Promise<Record<string, unknown>> {
      return unwrapControlRecord(await resolveCaller()("/api/shell/nav", undefined, { method: "GET" }));
    },
    async getTerminalStatus(): Promise<TerminalBrokerStatus> {
      return normalizeTerminalStatus(await invokeHardware("get_terminal_status", {}));
    },
    async setAvatarState(
      state: OwoAvatarState,
      subtitle?: string,
      opts?: { readonly durationMs?: number; readonly foley?: string },
    ): Promise<Record<string, unknown>> {
      const payload: Record<string, unknown> = { state };
      const trimmedSubtitle = subtitle?.trim();
      if (trimmedSubtitle && trimmedSubtitle.length > 0) {
        payload.subtitle = trimmedSubtitle;
      }
      if (opts?.durationMs !== undefined) {
        payload.duration_ms = opts.durationMs;
      }
      if (opts?.foley && opts.foley.trim().length > 0) {
        payload.foley = opts.foley.trim();
      }
      return invokeHardware("set_avatar_state", payload);
    },
    async setAmbientRgb(params): Promise<Record<string, unknown>> {
      const payload: Record<string, unknown> = { mode: params.mode };
      if (params.color !== undefined) {
        payload.color = params.color;
      }
      if (params.brightness !== undefined) {
        payload.brightness = params.brightness;
      }
      if (params.speed !== undefined) {
        payload.speed = params.speed;
      }
      return invokeHardware("set_ambient_rgb", payload);
    },
    async playFoley(clipId: OwoBuiltinFoleyClipId, volume?: number): Promise<Record<string, unknown>> {
      const payload: Record<string, unknown> = { clip_id: clipId };
      if (volume !== undefined) {
        payload.volume = volume;
      }
      return invokeHardware("play_foley", payload);
    },
    async showStatusCard(params: StatusCardParams): Promise<Record<string, unknown>> {
      const title = params.title.trim();
      if (!title) {
        throw new Error("Status Card title cannot be empty.");
      }
      const payload: Record<string, unknown> = { title };
      if (params.lines && params.lines.length > 0) {
        payload.lines = params.lines.slice(0, 6);
      }
      if (params.progress !== undefined) {
        payload.progress = params.progress;
      }
      const accent = params.accent?.trim();
      if (accent && accent.length > 0) {
        if (!/^#[0-9a-fA-F]{6}$/.test(accent)) {
          throw new Error("Status Card accent must be a 6-digit hex color (e.g. #56D364).");
        }
        payload.accent = accent;
      }
      if (params.monoSnippet && params.monoSnippet.trim().length > 0) {
        payload.mono_snippet = params.monoSnippet.trim();
      }
      return invokeHardware("show_status_card", payload);
    },
    async clearCard(): Promise<Record<string, unknown>> {
      return invokeHardware("clear_card", {});
    },
    async requestFirmwareFlash(params?: FirmwareFlashParams): Promise<Record<string, unknown>> {
      const payload: Record<string, unknown> = { confirm: ESPFLASH_CONFIRM_TOKEN };
      const sha256 = params?.firmwareSha256?.trim();
      if (sha256 && sha256.length > 0) {
        if (!/^[0-9a-fA-F]{64}$/.test(sha256)) {
          throw new Error("firmware_sha256 must be a 64-character hexadecimal SHA-256 digest.");
        }
        payload.firmware_sha256 = sha256;
      }
      const port = params?.port?.trim();
      if (port && port.length > 0) {
        payload.port = port;
      }
      return invokeHardware("espflash", payload);
    },
    async requestFactoryWipe(): Promise<Record<string, unknown>> {
      return invokeHardware("system_factory_wipe", { confirm: OWO_FACTORY_WIPE_CONFIRM_TOKEN });
    },
  };
}

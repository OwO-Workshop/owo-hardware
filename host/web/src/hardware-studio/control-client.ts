import {
  OWO_FACTORY_WIPE_CONFIRM_TOKEN,
  type OwoAvatarState,
  type OwoBuiltinFoleyClipId,
  type OwoRgbMode,
} from "@owo-workshop/protocol";
import {
  getGlobalOwOUICaller,
  unwrapControlRecord,
  type OwOControlCaller,
} from "../pad-hid-transport.js";

export type HardwareUiRoute = "terminal" | "pad";

export function resolveHardwareUiRoute(pathname: string, hash: string): HardwareUiRoute {
  const cleanHash = hash.replace(/^#/, "").trim().toLowerCase();
  if (cleanHash === "pad" || cleanHash === "terminal") {
    return cleanHash;
  }
  const segments = pathname
    .toLowerCase()
    .split("/")
    .map((segment) => segment.trim())
    .filter((segment) => segment.length > 0);
  if (segments[segments.length - 1] === "pad") {
    return "pad";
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

export interface HardwareControlClient {
  getConfig(): Promise<Record<string, unknown>>;
  getTerminalStatus(): Promise<TerminalBrokerStatus>;
  setAvatarState(state: OwoAvatarState, subtitle?: string): Promise<Record<string, unknown>>;
  setAmbientRgb(params: {
    readonly mode: OwoRgbMode;
    readonly color: string;
    readonly brightness: number;
    readonly capMa: number;
  }): Promise<Record<string, unknown>>;
  playFoley(clip: OwoBuiltinFoleyClipId): Promise<Record<string, unknown>>;
  requestFirmwareFlash(imagePath: string): Promise<Record<string, unknown>>;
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
 * Thin API client for `owo-control`'s `/api/config` and `/api/svc/hw-broker/*`
 * endpoints, delegating transport + token auth to `OwOUI.call` (zero raw `fetch`).
 */
export function createHardwareControlClient(injectedCaller?: OwOControlCaller): HardwareControlClient {
  const invoke = async (
    endpoint: string,
    body?: unknown,
    options?: { readonly method?: string },
  ): Promise<unknown> => {
    const caller = injectedCaller ?? getGlobalOwOUICaller();
    if (!caller) {
      throw new Error("OwO Control transport (OwOUI.call) is unavailable in this environment.");
    }
    return caller(endpoint, body, options);
  };

  return {
    async getConfig(): Promise<Record<string, unknown>> {
      return unwrapControlRecord(await invoke("/api/config", undefined, { method: "GET" }));
    },
    async getTerminalStatus(): Promise<TerminalBrokerStatus> {
      return normalizeTerminalStatus(await invoke("/api/svc/hw-broker/terminal.status", {}, { method: "POST" }));
    },
    async setAvatarState(state: OwoAvatarState, subtitle?: string): Promise<Record<string, unknown>> {
      return unwrapControlRecord(
        await invoke(
          "/api/svc/hw-broker/terminal.set_avatar_state",
          { state, subtitle: subtitle?.trim() ?? "" },
          { method: "POST" },
        ),
      );
    },
    async setAmbientRgb(params): Promise<Record<string, unknown>> {
      return unwrapControlRecord(
        await invoke(
          "/api/svc/hw-broker/terminal.set_ambient_rgb",
          {
            mode: params.mode,
            color: params.color,
            brightness: params.brightness,
            cap_ma: params.capMa,
          },
          { method: "POST" },
        ),
      );
    },
    async playFoley(clip: OwoBuiltinFoleyClipId): Promise<Record<string, unknown>> {
      return unwrapControlRecord(
        await invoke("/api/svc/hw-broker/terminal.play_foley", { clip }, { method: "POST" }),
      );
    },
    async requestFirmwareFlash(imagePath: string): Promise<Record<string, unknown>> {
      return unwrapControlRecord(
        await invoke(
          "/api/svc/hw-broker/terminal.flash_firmware",
          { image_path: imagePath.trim() },
          { method: "POST" },
        ),
      );
    },
    async requestFactoryWipe(): Promise<Record<string, unknown>> {
      return unwrapControlRecord(
        await invoke(
          "/api/svc/hw-broker/terminal.factory_wipe",
          { confirm: OWO_FACTORY_WIPE_CONFIRM_TOKEN },
          { method: "POST" },
        ),
      );
    },
  };
}

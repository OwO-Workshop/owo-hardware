import { getGlobalOwOUICaller, type OwOControlCaller } from "../pad-hid-transport.js";

export interface HelperAutomationTargetStatus {
  readonly bundle_id: string;
  readonly name?: string;
  readonly granted: boolean;
  readonly status?: string;
}

export interface HelperStatusResponse {
  readonly accessibility_trusted: boolean;
  readonly automation: readonly HelperAutomationTargetStatus[];
  readonly hotkeys_loaded: number;
  readonly hotkey_errors: readonly string[];
  readonly running?: boolean;
}

export interface HardwareControlClient {
  getConfig(): Promise<Record<string, unknown>>;
  setConfig(file: string, key: string, value: string): Promise<Record<string, unknown>>;
  getHelperStatus(): Promise<HelperStatusResponse>;
  requestAccessibility(): Promise<Record<string, unknown>>;
  askAutomation(bundleId: string): Promise<Record<string, unknown>>;
  openSettingsPane(pane: "accessibility" | "automation"): Promise<Record<string, unknown>>;
  reloadHelperConfig(): Promise<Record<string, unknown>>;
}

function asRecord(raw: unknown): Record<string, unknown> {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return {};
  }
  const obj = raw as Record<string, unknown>;
  if (obj.result && typeof obj.result === "object" && !Array.isArray(obj.result)) {
    return obj.result as Record<string, unknown>;
  }
  return obj;
}

function normalizeHelperStatus(raw: unknown): HelperStatusResponse {
  const rec = asRecord(raw);
  const rawAutomation = Array.isArray(rec.automation) ? rec.automation : [];
  const automation: HelperAutomationTargetStatus[] = rawAutomation
    .filter((item): item is Record<string, unknown> => Boolean(item && typeof item === "object"))
    .map((item) => ({
      bundle_id: typeof item.bundle_id === "string" ? item.bundle_id : "unknown",
      name: typeof item.name === "string" ? item.name : undefined,
      granted: item.granted === true,
      status: typeof item.status === "string" ? item.status : undefined,
    }));

  const rawErrors = Array.isArray(rec.hotkey_errors)
    ? rec.hotkey_errors.filter((e): e is string => typeof e === "string")
    : [];

  return {
    accessibility_trusted: rec.accessibility_trusted === true || rec.trusted === true,
    automation,
    hotkeys_loaded: typeof rec.hotkeys_loaded === "number" ? rec.hotkeys_loaded : 0,
    hotkey_errors: rawErrors,
    running: typeof rec.running === "boolean" ? rec.running : true,
  };
}

/**
 * Thin API client for `owo-control`'s `/api/config` and `/api/svc/helper/*`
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
      return asRecord(await invoke("/api/config", undefined, { method: "GET" }));
    },
    async setConfig(file: string, key: string, value: string): Promise<Record<string, unknown>> {
      return asRecord(await invoke("/api/config/set", { file, key, value }, { method: "POST" }));
    },
    async getHelperStatus(): Promise<HelperStatusResponse> {
      return normalizeHelperStatus(await invoke("/api/svc/helper/status", {}, { method: "POST" }));
    },
    async requestAccessibility(): Promise<Record<string, unknown>> {
      return asRecord(await invoke("/api/svc/helper/permissions.request_accessibility", {}, { method: "POST" }));
    },
    async askAutomation(bundleId: string): Promise<Record<string, unknown>> {
      return asRecord(
        await invoke("/api/svc/helper/permissions.ask_automation", { bundle_id: bundleId }, { method: "POST" }),
      );
    },
    async openSettingsPane(pane: "accessibility" | "automation"): Promise<Record<string, unknown>> {
      return asRecord(
        await invoke("/api/svc/helper/settings.open_pane", { pane }, { method: "POST" }),
      );
    },
    async reloadHelperConfig(): Promise<Record<string, unknown>> {
      return asRecord(await invoke("/api/svc/helper/config.reload", {}, { method: "POST" }));
    },
  };
}

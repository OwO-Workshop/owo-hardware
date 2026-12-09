import type { HardwareControlClient } from "./control-client.js";

export const OWO_THEME_BROADCAST_CHANNEL = "owo-theme";

export interface ThemeBroadcastChannelLike {
  addEventListener(type: "message", listener: (event: { readonly data: unknown }) => void): void;
  removeEventListener(type: "message", listener: (event: { readonly data: unknown }) => void): void;
  close(): void;
}

export interface ThemeSyncWindowLike {
  readonly location?: { readonly origin?: string };
  addEventListener(type: string, listener: (event: unknown) => void): void;
  removeEventListener(type: string, listener: (event: unknown) => void): void;
}

export interface ThemeSyncDocumentLike {
  readonly visibilityState?: string;
  readonly documentElement?: {
    readonly dataset?: { owoTheme?: string };
    addEventListener(type: string, listener: (event: unknown) => void): void;
    removeEventListener(type: string, listener: (event: unknown) => void): void;
  };
  addEventListener(type: string, listener: (event: unknown) => void): void;
  removeEventListener(type: string, listener: (event: unknown) => void): void;
}

export interface HardwareThemeSyncOptions {
  readonly controlClient: Pick<HardwareControlClient, "getTheme" | "getConfig">;
  readonly applyTheme: (preset: string) => string | undefined;
  readonly createChannel?: (name: string) => ThemeBroadcastChannelLike | null;
  readonly win?: ThemeSyncWindowLike;
  readonly doc?: ThemeSyncDocumentLike;
}

export interface HardwareThemeSyncHandle {
  hydrate(): Promise<string | null>;
  dispose(): void;
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function nonEmptyString(value: unknown): string | null {
  return typeof value === "string" && value.trim().length > 0 ? value.trim() : null;
}

export function extractThemePresetFromPayload(payload: unknown): string | null {
  if (typeof payload === "string") {
    return nonEmptyString(payload);
  }
  const rec = asRecord(payload);
  if (!rec) {
    return null;
  }

  const direct = nonEmptyString(rec.active_preset) ?? nonEmptyString(rec.preset);
  if (direct) {
    return direct;
  }

  const detail = asRecord(rec.detail);
  if (detail) {
    const fromDetail = nonEmptyString(detail.preset) ?? nonEmptyString(detail.active_preset);
    if (fromDetail) {
      return fromDetail;
    }
  }

  const params = asRecord(rec.params);
  if (params) {
    const fromParams = nonEmptyString(params.preset) ?? nonEmptyString(params.active_preset);
    if (fromParams) {
      return fromParams;
    }
    const paramsTheme = asRecord(params.theme);
    if (paramsTheme) {
      const fromParamsTheme = nonEmptyString(paramsTheme.preset);
      if (fromParamsTheme) {
        return fromParamsTheme;
      }
    }
  }

  const effective = asRecord(rec.effective) ?? rec;
  const theme = asRecord(effective.theme);
  return theme ? nonEmptyString(theme.preset) : null;
}

function isConfigChangedPayload(payload: unknown): boolean {
  const rec = asRecord(payload);
  if (!rec) {
    return false;
  }
  return rec.method === "config.changed" || rec.op === "config.changed" || rec.type === "config.changed";
}

function isTrustedMessageOrigin(eventOrigin: unknown, expectedOrigin: string | undefined): boolean {
  if (typeof eventOrigin !== "string") {
    return false;
  }
  // owo-ui:// WKWebView custom schemes report "null" or "" origin.
  if (!expectedOrigin || expectedOrigin === "null") {
    return eventOrigin === "" || eventOrigin === "null";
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

export function startHardwareThemeSync(options: HardwareThemeSyncOptions): HardwareThemeSyncHandle {
  const win =
    options.win ??
    (typeof window !== "undefined" ? (window as unknown as ThemeSyncWindowLike) : undefined);
  const doc =
    options.doc ??
    (typeof document !== "undefined" ? (document as unknown as ThemeSyncDocumentLike) : undefined);

  let applying = false;

  const applyIfChanged = (rawPreset: string | null): string | null => {
    if (!rawPreset || applying) {
      return null;
    }
    const current = doc?.documentElement?.dataset?.owoTheme;
    if (current === rawPreset) {
      return current;
    }
    applying = true;
    try {
      return options.applyTheme(rawPreset) ?? rawPreset;
    } finally {
      applying = false;
    }
  };

  const hydrate = async (): Promise<string | null> => {
    try {
      const themeData = await options.controlClient.getTheme();
      const preset = extractThemePresetFromPayload(themeData);
      if (preset) {
        return applyIfChanged(preset);
      }
    } catch {
      // Fall back to /api/config when /api/theme is unavailable.
    }

    try {
      const configData = await options.controlClient.getConfig();
      return applyIfChanged(extractThemePresetFromPayload(configData));
    } catch {
      // Offline preview keeps server-rendered/default theme.
      return null;
    }
  };

  const channel = (options.createChannel ?? defaultCreateChannel)(OWO_THEME_BROADCAST_CHANNEL);
  const onBroadcastMessage = (event: { readonly data: unknown }): void => {
    const preset = extractThemePresetFromPayload(event?.data);
    if (preset) {
      applyIfChanged(preset);
    } else if (isConfigChangedPayload(event?.data)) {
      void hydrate();
    }
  };
  channel?.addEventListener("message", onBroadcastMessage);

  const onWindowMessage = (rawEvent: unknown): void => {
    const event = asRecord(rawEvent);
    if (!event || !isTrustedMessageOrigin(event.origin, win?.location?.origin)) {
      return;
    }
    const preset = extractThemePresetFromPayload(event.data);
    if (preset) {
      applyIfChanged(preset);
    } else if (isConfigChangedPayload(event.data)) {
      void hydrate();
    }
  };

  const onDomThemeChange = (rawEvent: unknown): void => {
    const preset = extractThemePresetFromPayload(rawEvent);
    if (preset) {
      applyIfChanged(preset);
    }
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
  win?.addEventListener("owo:theme-change", onDomThemeChange);
  win?.addEventListener("focus", onFocus);
  doc?.documentElement?.addEventListener("owo:theme-change", onDomThemeChange);
  doc?.addEventListener("visibilitychange", onVisibilityChange);

  return {
    hydrate,
    dispose(): void {
      if (channel) {
        channel.removeEventListener("message", onBroadcastMessage);
        channel.close();
      }
      win?.removeEventListener("message", onWindowMessage);
      win?.removeEventListener("owo:theme-change", onDomThemeChange);
      win?.removeEventListener("focus", onFocus);
      doc?.documentElement?.removeEventListener("owo:theme-change", onDomThemeChange);
      doc?.removeEventListener("visibilitychange", onVisibilityChange);
    },
  };
}

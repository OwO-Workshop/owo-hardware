import type { HardwareControlClient } from "./control-client.js";

export const OWO_THEME_BROADCAST_CHANNEL = "owo-theme";

const CANONICAL_THEME_PRESETS = new Set([
  "owo_brass",
  "midnight",
  "nord",
  "gruvbox",
  "catppuccin",
  "tokyo_night",
  "monochrome_dark",
  "slate_light",
  "monochrome_light",
]);

const THEME_PRESET_ALIASES: Readonly<Record<string, string>> = {
  "owo-brass": "owo_brass",
  owobrass: "owo_brass",
  default: "owo_brass",
  "gruvbox-dark": "gruvbox",
  gruvbox_dark: "gruvbox",
  "catppuccin-mocha": "catppuccin",
  catppuccin_mocha: "catppuccin",
  "tokyo-night": "tokyo_night",
  "monochrome-dark": "monochrome_dark",
  "mono-dark": "monochrome_dark",
  mono_dark: "monochrome_dark",
  "slate-light": "slate_light",
  light: "slate_light",
  "monochrome-light": "monochrome_light",
  "mono-light": "monochrome_light",
  mono_light: "monochrome_light",
};

export interface ThemeBroadcastChannelLike {
  addEventListener(type: "message", listener: (event: { readonly data: unknown }) => void): void;
  removeEventListener(type: "message", listener: (event: { readonly data: unknown }) => void): void;
  close(): void;
}

export interface ThemeSyncWindowLike {
  readonly location?: { readonly origin?: string };
  readonly parent?: unknown;
  addEventListener(type: string, listener: (event: unknown) => void): void;
  removeEventListener(type: string, listener: (event: unknown) => void): void;
}

export interface ThemeSyncDocumentLike {
  readonly visibilityState?: string;
  readonly documentElement?: {
    readonly dataset?: { owoTheme?: string };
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

export function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function normalizeKnownPreset(value: unknown): string | null {
  if (typeof value !== "string") {
    return null;
  }
  const key = value.trim().toLowerCase().replace(/\s+/g, "_");
  if (key.length === 0 || key.length > 64) {
    return null;
  }
  if (CANONICAL_THEME_PRESETS.has(key)) {
    return key;
  }
  const dashed = key.replace(/_/g, "-");
  if (Object.prototype.hasOwnProperty.call(THEME_PRESET_ALIASES, key)) {
    return THEME_PRESET_ALIASES[key] ?? null;
  }
  if (Object.prototype.hasOwnProperty.call(THEME_PRESET_ALIASES, dashed)) {
    return THEME_PRESET_ALIASES[dashed] ?? null;
  }
  return null;
}

export function extractThemePresetFromPayload(payload: unknown): string | null {
  const rec = asRecord(payload);
  if (!rec) {
    return null;
  }

  const direct = normalizeKnownPreset(rec.active_preset) ?? normalizeKnownPreset(rec.preset);
  if (direct) {
    return direct;
  }

  const detail = asRecord(rec.detail);
  if (detail) {
    const fromDetail = normalizeKnownPreset(detail.preset) ?? normalizeKnownPreset(detail.active_preset);
    if (fromDetail) {
      return fromDetail;
    }
  }

  const params = asRecord(rec.params);
  if (params) {
    const fromParams = normalizeKnownPreset(params.preset) ?? normalizeKnownPreset(params.active_preset);
    if (fromParams) {
      return fromParams;
    }
    const paramsTheme = asRecord(params.theme);
    if (paramsTheme) {
      const fromParamsTheme = normalizeKnownPreset(paramsTheme.preset);
      if (fromParamsTheme) {
        return fromParamsTheme;
      }
    }
  }

  const effective = asRecord(rec.effective) ?? asRecord(rec.config) ?? rec;
  const theme = asRecord(effective.theme);
  return theme ? normalizeKnownPreset(theme.preset) : null;
}

function isConfigChangedPayload(payload: unknown): boolean {
  const rec = asRecord(payload);
  return rec !== null && rec.method === "config.changed";
}

export function isTrustedMessageEvent(event: Record<string, unknown>, win: ThemeSyncWindowLike | undefined): boolean {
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

export function defaultCreateChannel(name: string): ThemeBroadcastChannelLike | null {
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

  let disposed = false;
  let applying = false;
  let generation = 0;

  const applyIfChanged = (rawPreset: string | null, expectedGen?: number): string | null => {
    if (disposed || !rawPreset || applying) {
      return null;
    }
    if (expectedGen !== undefined && expectedGen !== generation) {
      return null;
    }
    const current = doc?.documentElement?.dataset?.owoTheme;
    if (current === rawPreset) {
      return current;
    }
    applying = true;
    try {
      return options.applyTheme(rawPreset) ?? null;
    } finally {
      applying = false;
    }
  };

  const hydrate = async (): Promise<string | null> => {
    if (disposed) {
      return null;
    }
    const reqGen = ++generation;
    try {
      const themeData = await options.controlClient.getTheme();
      const preset = extractThemePresetFromPayload(themeData);
      if (preset) {
        return applyIfChanged(preset, reqGen);
      }
    } catch {
      // Fall back to /api/config when /api/theme is unavailable.
    }

    if (disposed || reqGen !== generation) {
      return null;
    }

    try {
      const configData = await options.controlClient.getConfig();
      return applyIfChanged(extractThemePresetFromPayload(configData), reqGen);
    } catch {
      // Offline preview keeps server-rendered/default theme.
      return null;
    }
  };

  const handlePayload = (data: unknown): void => {
    const preset = extractThemePresetFromPayload(data);
    if (preset) {
      generation += 1;
      applyIfChanged(preset);
    } else if (isConfigChangedPayload(data)) {
      void hydrate();
    }
  };

  const channel = (options.createChannel ?? defaultCreateChannel)(OWO_THEME_BROADCAST_CHANNEL);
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

  const onDomThemeChange = (rawEvent: unknown): void => {
    const preset = extractThemePresetFromPayload(rawEvent);
    if (preset) {
      generation += 1;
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
  doc?.addEventListener("visibilitychange", onVisibilityChange);

  return {
    hydrate,
    dispose(): void {
      disposed = true;
      if (channel) {
        channel.removeEventListener("message", onBroadcastMessage);
        channel.close();
      }
      win?.removeEventListener("message", onWindowMessage);
      win?.removeEventListener("owo:theme-change", onDomThemeChange);
      win?.removeEventListener("focus", onFocus);
      doc?.removeEventListener("visibilitychange", onVisibilityChange);
    },
  };
}

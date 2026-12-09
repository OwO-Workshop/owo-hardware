import themesSpec from "../../../.owo-spec/themes/themes.json";

const CANONICAL_PRESET_IDS = [
  "owo_brass",
  "midnight",
  "nord",
  "gruvbox",
  "catppuccin",
  "tokyo_night",
  "monochrome_dark",
  "slate_light",
  "monochrome_light",
] as const;

export type OwoThemePresetId = (typeof CANONICAL_PRESET_IDS)[number];
type OwoThemeAppearance = "dark" | "light";

interface OwoThemePreset {
  readonly id: OwoThemePresetId;
  readonly label: string;
  readonly appearance: OwoThemeAppearance;
}

export interface ThemeSelectElementLike {
  value: string;
  replaceChildren(...nodes: unknown[]): void;
  addEventListener(type: string, listener: () => void): void;
  removeEventListener(type: string, listener: () => void): void;
}

export interface ThemeDocumentLike {
  readonly documentElement: {
    readonly dataset: Record<string, string | undefined>;
    dispatchEvent?: (event: Event) => boolean;
  };
  getElementById(id: string): unknown;
  createElement(tagName: "option"): { value: string; textContent: string | null };
  querySelector(selector: string): { setAttribute(name: string, value: string): void } | null;
}

export type ThemeStorageLike = Pick<Storage, "getItem" | "setItem">;

interface ThemeSwitcherOptions {
  readonly doc?: ThemeDocumentLike;
  readonly search?: string;
  readonly storage?: ThemeStorageLike | null;
}

// Strictly scoped to the non-Mac static web demo fallback (host/web/src/main.ts).
export const OWO_THEME_STORAGE_KEY = "owo-hardware-demo-theme";
const LEGACY_OWO_THEME_STORAGE_KEY = "owo-studio-theme";

const MAX_THEME_INPUT_LENGTH = 64;
const CANONICAL_ID_SET = new Set<string>(CANONICAL_PRESET_IDS);

function assertCanonicalPresetId(id: string): OwoThemePresetId {
  if (!CANONICAL_ID_SET.has(id)) {
    throw new Error(`Unknown preset id in .owo-spec/themes/themes.json: ${id}`);
  }
  return id as OwoThemePresetId;
}

export const DEFAULT_OWO_THEME: OwoThemePresetId = assertCanonicalPresetId(themesSpec.defaultPreset);

export const OWO_THEME_PRESETS: readonly OwoThemePreset[] = Object.freeze(
  themesSpec.presets.map((preset) =>
    Object.freeze({
      id: assertCanonicalPresetId(preset.id),
      label: preset.label,
      appearance: preset.appearance === "light" ? "light" : "dark",
    }),
  ),
);

const PRESET_LOOKUP = new Map<string, OwoThemePresetId>();
const PRESET_BY_ID = new Map<OwoThemePresetId, OwoThemePreset>();

for (const preset of themesSpec.presets) {
  const id = assertCanonicalPresetId(preset.id);
  const entry = OWO_THEME_PRESETS.find((item) => item.id === id);
  if (entry) {
    PRESET_BY_ID.set(id, entry);
  }
  PRESET_LOOKUP.set(id.toLowerCase(), id);
  PRESET_LOOKUP.set(preset.label.toLowerCase().replace(/\s+/g, "_"), id);
  for (const alias of preset.aliases) {
    const lowerAlias = alias.toLowerCase();
    PRESET_LOOKUP.set(lowerAlias, id);
    PRESET_LOOKUP.set(lowerAlias.replace(/-/g, "_"), id);
  }
}

export function parseThemePreset(raw: string | null | undefined): OwoThemePresetId | null {
  if (typeof raw !== "string" || raw.length === 0 || raw.length > MAX_THEME_INPUT_LENGTH) {
    return null;
  }
  if (/[\r\n\0]/.test(raw)) {
    return null;
  }
  const normalized = raw.trim().toLowerCase();
  if (normalized.length === 0) {
    return null;
  }
  return PRESET_LOOKUP.get(normalized) ?? PRESET_LOOKUP.get(normalized.replace(/\s+/g, "_")) ?? null;
}

export function parseThemeFromSearch(search: string): OwoThemePresetId | null {
  return search ? parseThemePreset(new URLSearchParams(search).get("theme")) : null;
}

export function resolveInitialTheme(
  search: string,
  storedTheme?: string | null,
): OwoThemePresetId {
  return parseThemeFromSearch(search) ?? parseThemePreset(storedTheme) ?? DEFAULT_OWO_THEME;
}

export function applyOwoTheme(
  rawPreset: string | null | undefined,
  doc: ThemeDocumentLike | undefined = typeof document !== "undefined" ? document : undefined,
): OwoThemePresetId {
  const presetId = parseThemePreset(rawPreset) ?? DEFAULT_OWO_THEME;
  const appearance: OwoThemeAppearance = PRESET_BY_ID.get(presetId)?.appearance ?? "dark";
  if (doc) {
    doc.documentElement.dataset.owoTheme = presetId;
    doc.querySelector('meta[name="color-scheme"]')?.setAttribute("content", appearance);
    if (typeof CustomEvent === "function" && typeof doc.documentElement.dispatchEvent === "function") {
      doc.documentElement.dispatchEvent(
        new CustomEvent("owo:theme-change", { detail: { preset: presetId, appearance } }),
      );
    }
  }
  return presetId;
}

export function initializeThemeSwitcher(options: ThemeSwitcherOptions = {}): () => void {
  const doc: ThemeDocumentLike | undefined =
    options.doc ?? (typeof document !== "undefined" ? document : undefined);
  const search = options.search ?? (typeof window !== "undefined" ? window.location.search : "");

  let storage: ThemeStorageLike | null = null;
  if (options.storage !== undefined) {
    storage = options.storage;
  } else if (typeof window !== "undefined") {
    try {
      storage = window.localStorage;
    } catch (err) {
      console.warn("OwO Hardware: localStorage unavailable, theme selection will not persist:", err);
    }
  }

  let storedTheme: string | null = null;
  if (storage) {
    try {
      storedTheme = storage.getItem(OWO_THEME_STORAGE_KEY) ?? storage.getItem(LEGACY_OWO_THEME_STORAGE_KEY);
    } catch (err) {
      console.warn("OwO Hardware: failed to read saved theme preset:", err);
    }
  }

  const initialPreset = resolveInitialTheme(search, storedTheme);
  applyOwoTheme(initialPreset, doc);

  const selectEl = doc?.getElementById("theme-select") as ThemeSelectElementLike | null | undefined;
  if (!doc || !selectEl) {
    return () => undefined;
  }

  selectEl.replaceChildren(
    ...OWO_THEME_PRESETS.map((preset) => {
      const option = doc.createElement("option");
      option.value = preset.id;
      option.textContent = preset.label;
      return option;
    }),
  );
  selectEl.value = initialPreset;

  const onChange = (): void => {
    const applied = applyOwoTheme(selectEl.value, doc);
    selectEl.value = applied;
    if (storage) {
      try {
        storage.setItem(OWO_THEME_STORAGE_KEY, applied);
      } catch (err) {
        console.warn("OwO Hardware: failed to persist theme preset:", err);
      }
    }
  };

  selectEl.addEventListener("change", onChange);
  return () => {
    selectEl.removeEventListener("change", onChange);
  };
}

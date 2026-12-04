import themesSpec from "../../../.owo-spec/themes/themes.json";

export type OwoThemeAppearance = "dark" | "light";

export interface OwoThemePreset {
  readonly id: OwoThemePresetId;
  readonly label: string;
  readonly appearance: OwoThemeAppearance;
  readonly aliases: readonly string[];
}

export type OwoThemePresetId = (typeof themesSpec.presets)[number]["id"];

export const DEFAULT_OWO_THEME: OwoThemePresetId = themesSpec.defaultPreset as OwoThemePresetId;

export const OWO_THEME_STORAGE_KEY = "owo-studio-theme";

const MAX_THEME_INPUT_LENGTH = 64;

export const OWO_THEME_PRESETS: readonly OwoThemePreset[] = Object.freeze(
  themesSpec.presets.map((preset) =>
    Object.freeze({
      id: preset.id as OwoThemePresetId,
      label: preset.label,
      appearance: (preset.appearance === "light" ? "light" : "dark") as OwoThemeAppearance,
      aliases: Object.freeze([...preset.aliases]),
    }),
  ),
);

const PRESET_LOOKUP = new Map<string, OwoThemePresetId>();
const PRESET_BY_ID = new Map<OwoThemePresetId, OwoThemePreset>();

for (const preset of OWO_THEME_PRESETS) {
  PRESET_BY_ID.set(preset.id, preset);
  PRESET_LOOKUP.set(preset.id.toLowerCase(), preset.id);
  PRESET_LOOKUP.set(preset.label.toLowerCase().replace(/\s+/g, "_"), preset.id);
  for (const alias of preset.aliases) {
    const lowerAlias = alias.toLowerCase();
    PRESET_LOOKUP.set(lowerAlias, preset.id);
    PRESET_LOOKUP.set(lowerAlias.replace(/-/g, "_"), preset.id);
  }
}

export interface ThemeSelectElementLike {
  value: string;
  replaceChildren(...nodes: unknown[]): void;
  addEventListener(type: string, listener: () => void): void;
  removeEventListener(type: string, listener: () => void): void;
}

export interface ThemeOptionElementLike {
  value: string;
  textContent: string | null;
}

export interface ThemeMetaElementLike {
  setAttribute(name: string, value: string): void;
}

export interface ThemeDocumentLike {
  readonly documentElement: {
    readonly dataset: Record<string, string | undefined>;
  };
  getElementById(id: string): unknown;
  createElement(tagName: "option"): ThemeOptionElementLike;
  querySelector(selector: string): ThemeMetaElementLike | null;
}

export interface ThemeStorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

export interface ThemeSwitcherOptions {
  readonly doc?: ThemeDocumentLike;
  readonly search?: string;
  readonly storage?: ThemeStorageLike | null;
  readonly selectId?: string;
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
  if (typeof search !== "string" || search.length === 0) {
    return null;
  }
  const params = new URLSearchParams(search);
  return parseThemePreset(params.get("theme"));
}

export function resolveInitialTheme(
  search: string,
  storedTheme?: string | null,
): OwoThemePresetId {
  const fromQuery = parseThemeFromSearch(search);
  if (fromQuery !== null) {
    return fromQuery;
  }
  const fromStorage = parseThemePreset(storedTheme);
  if (fromStorage !== null) {
    return fromStorage;
  }
  return DEFAULT_OWO_THEME;
}

export function applyOwoTheme(
  rawPreset: string | null | undefined,
  doc: ThemeDocumentLike | undefined = typeof document !== "undefined" ? document : undefined,
): OwoThemePresetId {
  const presetId = parseThemePreset(rawPreset) ?? DEFAULT_OWO_THEME;
  const preset = PRESET_BY_ID.get(presetId);
  if (doc) {
    doc.documentElement.dataset.owoTheme = presetId;
    const schemeMeta = doc.querySelector('meta[name="color-scheme"]');
    if (schemeMeta && preset) {
      schemeMeta.setAttribute("content", preset.appearance);
    }
  }
  return presetId;
}

function readStoredTheme(storage: ThemeStorageLike | null | undefined): string | null {
  if (!storage) {
    return null;
  }
  try {
    return storage.getItem(OWO_THEME_STORAGE_KEY);
  } catch {
    return null;
  }
}

function writeStoredTheme(
  storage: ThemeStorageLike | null | undefined,
  presetId: OwoThemePresetId,
): void {
  if (!storage) {
    return;
  }
  try {
    storage.setItem(OWO_THEME_STORAGE_KEY, presetId);
  } catch {
    // Ignore storage write failures in sandboxed WebViews or private browsing modes.
  }
}

function resolveDefaultStorage(): ThemeStorageLike | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function initializeThemeSwitcher(options: ThemeSwitcherOptions = {}): () => void {
  const doc: ThemeDocumentLike | undefined =
    options.doc ?? (typeof document !== "undefined" ? document : undefined);
  const search = options.search ?? (typeof window !== "undefined" ? window.location.search : "");
  const storage = options.storage !== undefined ? options.storage : resolveDefaultStorage();
  const selectId = options.selectId ?? "theme-select";

  const initialPreset = resolveInitialTheme(search, readStoredTheme(storage));
  applyOwoTheme(initialPreset, doc);

  if (!doc) {
    return () => undefined;
  }

  const selectEl = doc.getElementById(selectId) as ThemeSelectElementLike | null;
  if (!selectEl) {
    return () => undefined;
  }

  const optionNodes = OWO_THEME_PRESETS.map((preset) => {
    const option = doc.createElement("option");
    option.value = preset.id;
    option.textContent = preset.label;
    return option;
  });
  selectEl.replaceChildren(...optionNodes);
  selectEl.value = initialPreset;

  const onChange = (): void => {
    const applied = applyOwoTheme(selectEl.value, doc);
    selectEl.value = applied;
    writeStoredTheme(storage, applied);
  };

  selectEl.addEventListener("change", onChange);
  return () => {
    selectEl.removeEventListener("change", onChange);
  };
}

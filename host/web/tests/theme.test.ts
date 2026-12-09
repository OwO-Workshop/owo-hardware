import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import {
  DEFAULT_OWO_THEME,
  OWO_THEME_PRESETS,
  OWO_THEME_STORAGE_KEY,
  applyOwoTheme,
  initializeThemeSwitcher,
  parseThemeFromSearch,
  parseThemePreset,
  resolveInitialTheme,
  type ThemeDocumentLike,
  type ThemeSelectElementLike,
  type ThemeStorageLike,
} from "../src/theme.js";

interface SpecThemesFile {
  readonly defaultPreset: string;
  readonly presets: readonly {
    readonly id: string;
    readonly label: string;
    readonly appearance: "dark" | "light";
    readonly aliases: readonly string[];
  }[];
}

const webRoot = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(webRoot, "..", "..");
const specThemesJson: SpecThemesFile = JSON.parse(
  readFileSync(path.join(repoRoot, ".owo-spec", "themes", "themes.json"), "utf8"),
) as SpecThemesFile;

interface FakeSelectOption {
  value: string;
  textContent: string;
}

function createFakeThemeDom(initialSelectValue: string = "") {
  const options: FakeSelectOption[] = [];
  const listeners = new Map<string, Set<() => void>>();
  let colorSchemeContent = "dark";

  const selectEl: ThemeSelectElementLike & {
    readonly options: FakeSelectOption[];
    dispatch(type: string): void;
    listenerCount(type: string): number;
  } = {
    value: initialSelectValue,
    options,
    replaceChildren(...nodes: unknown[]) {
      options.length = 0;
      for (const node of nodes) {
        options.push(node as FakeSelectOption);
      }
    },
    addEventListener(type: string, listener: () => void) {
      let set = listeners.get(type);
      if (!set) {
        set = new Set();
        listeners.set(type, set);
      }
      set.add(listener);
    },
    removeEventListener(type: string, listener: () => void) {
      listeners.get(type)?.delete(listener);
    },
    dispatch(type: string) {
      for (const listener of listeners.get(type) ?? []) {
        listener();
      }
    },
    listenerCount(type: string) {
      return listeners.get(type)?.size ?? 0;
    },
  };

  const colorSchemeMeta = {
    setAttribute(name: string, value: string) {
      if (name === "content") {
        colorSchemeContent = value;
      }
    },
  };

  const dataset: Record<string, string | undefined> = {};
  const dispatchedEvents: CustomEvent<{ preset: string; appearance: string }>[] = [];
  const doc: ThemeDocumentLike = {
    documentElement: {
      dataset,
      dispatchEvent(event: Event) {
        dispatchedEvents.push(event as CustomEvent<{ preset: string; appearance: string }>);
        return true;
      },
    },
    getElementById(id: string) {
      return id === "theme-select" ? selectEl : null;
    },
    createElement(_tag: "option") {
      return { value: "", textContent: "" };
    },
    querySelector(selector: string) {
      return selector === 'meta[name="color-scheme"]' ? colorSchemeMeta : null;
    },
  };

  return {
    doc,
    selectEl,
    dataset,
    dispatchedEvents,
    getColorScheme: () => colorSchemeContent,
  };
}

describe("OwO Hardware shared theme presets (.owo-spec/themes/)", () => {
  it("exposes all 9 canonical presets matching .owo-spec/themes/themes.json with owo_brass default", () => {
    expect(DEFAULT_OWO_THEME).toBe(specThemesJson.defaultPreset);
    expect(DEFAULT_OWO_THEME).toBe("owo_brass");
    expect(OWO_THEME_PRESETS).toHaveLength(9);
    expect(OWO_THEME_PRESETS.map((preset) => preset.id)).toEqual(
      specThemesJson.presets.map((preset) => preset.id),
    );
    expect(OWO_THEME_PRESETS.map((preset) => preset.label)).toEqual(
      specThemesJson.presets.map((preset) => preset.label),
    );
    expect(OWO_THEME_PRESETS.map((preset) => preset.appearance)).toEqual(
      specThemesJson.presets.map((preset) => preset.appearance),
    );

    for (const preset of specThemesJson.presets) {
      expect(parseThemePreset(preset.id)).toBe(preset.id);
      expect(parseThemePreset(`  ${preset.id.toUpperCase()}  `)).toBe(preset.id);
      for (const alias of preset.aliases) {
        expect(parseThemePreset(alias)).toBe(preset.id);
      }
    }
    expect(parseThemePreset("Tokyo Night")).toBe("tokyo_night");
    expect(parseThemePreset("Monochrome Light")).toBe("monochrome_light");
  });

  it("rejects invalid, untrusted, XSS, and prototype-pollution theme values cleanly", () => {
    const invalidInputs: readonly (string | null | undefined)[] = [
      null,
      undefined,
      "",
      "   ",
      "solarized",
      "dracula",
      "__proto__",
      "constructor",
      "toString",
      "valueOf",
      "hasOwnProperty",
      '" onclick="alert(1)',
      "<script>alert(1)</script>",
      "owo_brass\r\n",
      "../themes/owo_brass",
      "javascript:alert(1)",
    ];

    for (const bad of invalidInputs) {
      expect(parseThemePreset(bad)).toBeNull();
    }
  });

  it("parses and validates ?theme=<preset> URL parameters and resolves precedence fail-closed", () => {
    expect(parseThemeFromSearch("?theme=nord")).toBe("nord");
    expect(parseThemeFromSearch("?foo=1&theme=tokyo-night&bar=2")).toBe("tokyo_night");
    expect(parseThemeFromSearch("?theme=light")).toBe("slate_light");
    expect(parseThemeFromSearch("?theme=bogus")).toBeNull();
    expect(parseThemeFromSearch("?theme=__proto__")).toBeNull();
    expect(parseThemeFromSearch('?theme="><script>alert(1)</script>')).toBeNull();
    expect(parseThemeFromSearch("")).toBeNull();

    // Valid URL ?theme= overrides stored preference (so `owo ui hardware` can pass owo.toml [theme].preset)
    expect(resolveInitialTheme("?theme=gruvbox", "nord")).toBe("gruvbox");
    // Invalid URL ?theme= is rejected cleanly and falls back to valid stored preset or default
    expect(resolveInitialTheme("?theme=not_a_theme", "catppuccin")).toBe("catppuccin");
    expect(resolveInitialTheme("?theme=<script>", null)).toBe("owo_brass");
    expect(resolveInitialTheme("", "constructor")).toBe("owo_brass");
    expect(resolveInitialTheme("", "monochrome_dark")).toBe("monochrome_dark");
  });

  it("applies validated data-owo-theme, color-scheme, and owo:theme-change event without leaking untrusted strings", () => {
    const { doc, dataset, dispatchedEvents, getColorScheme } = createFakeThemeDom();

    expect(applyOwoTheme("slate_light", doc)).toBe("slate_light");
    expect(dataset.owoTheme).toBe("slate_light");
    expect(getColorScheme()).toBe("light");
    expect(dispatchedEvents.at(-1)?.type).toBe("owo:theme-change");
    expect(dispatchedEvents.at(-1)?.detail).toEqual({ preset: "slate_light", appearance: "light" });

    expect(applyOwoTheme("tokyo-night", doc)).toBe("tokyo_night");
    expect(dataset.owoTheme).toBe("tokyo_night");
    expect(getColorScheme()).toBe("dark");
    expect(dispatchedEvents.at(-1)?.detail).toEqual({ preset: "tokyo_night", appearance: "dark" });

    expect(applyOwoTheme('" onclick="evil()', doc)).toBe("owo_brass");
    expect(dataset.owoTheme).toBe("owo_brass");
    expect(getColorScheme()).toBe("dark");
    expect(dispatchedEvents.at(-1)?.detail).toEqual({ preset: "owo_brass", appearance: "dark" });
  });

  it("mounts compact theme switcher, honors ?theme=, persists valid changes, rejects tampered values, and survives storage errors", () => {
    const { doc, selectEl, dataset, getColorScheme } = createFakeThemeDom();
    const store = new Map<string, string>([[OWO_THEME_STORAGE_KEY, "nord"]]);
    const storage: ThemeStorageLike = {
      getItem: (key) => store.get(key) ?? null,
      setItem: (key, value) => {
        store.set(key, value);
      },
    };

    const dispose = initializeThemeSwitcher({
      doc,
      search: "?theme=monochrome-light",
      storage,
    });

    expect(selectEl.options).toHaveLength(9);
    expect(selectEl.options.map((opt) => opt.value)).toEqual(
      specThemesJson.presets.map((preset) => preset.id),
    );
    expect(selectEl.value).toBe("monochrome_light");
    expect(dataset.owoTheme).toBe("monochrome_light");
    expect(getColorScheme()).toBe("light");
    expect(selectEl.listenerCount("change")).toBe(1);

    // User switches theme in dropdown
    selectEl.value = "catppuccin";
    selectEl.dispatch("change");
    expect(dataset.owoTheme).toBe("catppuccin");
    expect(getColorScheme()).toBe("dark");
    expect(store.get(OWO_THEME_STORAGE_KEY)).toBe("catppuccin");

    // Tampered / untrusted select value fails closed to default preset
    selectEl.value = "__proto__";
    selectEl.dispatch("change");
    expect(dataset.owoTheme).toBe("owo_brass");
    expect(selectEl.value).toBe("owo_brass");
    expect(store.get(OWO_THEME_STORAGE_KEY)).toBe("owo_brass");

    dispose();
    expect(selectEl.listenerCount("change")).toBe(0);

    // Storage throwing (e.g. sandboxed WKWebView / private mode) logs a warning and recovers cleanly
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => undefined);
    const throwingDom = createFakeThemeDom();
    const throwingStorage: ThemeStorageLike = {
      getItem: vi.fn(() => {
        throw new Error("SecurityError: storage blocked");
      }),
      setItem: vi.fn(() => {
        throw new Error("SecurityError: storage blocked");
      }),
    };
    const disposeThrowing = initializeThemeSwitcher({
      doc: throwingDom.doc,
      search: "?theme=midnight",
      storage: throwingStorage,
    });
    expect(throwingDom.dataset.owoTheme).toBe("midnight");
    throwingDom.selectEl.value = "gruvbox";
    throwingDom.selectEl.dispatch("change");
    expect(throwingDom.dataset.owoTheme).toBe("gruvbox");
    expect(warnSpy).toHaveBeenCalledTimes(2);
    disposeThrowing();
    warnSpy.mockRestore();
  });

  it("migrates OWO_THEME_STORAGE_KEY away from retired owo-studio-theme with one-way read fallback", () => {
    expect(OWO_THEME_STORAGE_KEY).not.toBe("owo-studio-theme");
    expect(OWO_THEME_STORAGE_KEY).toBe("owo-hardware-demo-theme");

    const { doc, selectEl, dataset } = createFakeThemeDom();
    const store = new Map<string, string>([["owo-studio-theme", "tokyo_night"]]);
    const storage: ThemeStorageLike = {
      getItem: (key) => store.get(key) ?? null,
      setItem: (key, value) => {
        store.set(key, value);
      },
    };

    const dispose = initializeThemeSwitcher({ doc, search: "", storage });
    expect(dataset.owoTheme).toBe("tokyo_night");
    expect(selectEl.value).toBe("tokyo_night");

    selectEl.value = "gruvbox";
    selectEl.dispatch("change");
    expect(store.get(OWO_THEME_STORAGE_KEY)).toBe("gruvbox");
    expect(store.get("owo-studio-theme")).toBe("tokyo_night");
    dispose();
  });

  it("wires .owo-spec/themes/themes.css directly into Studio and covers all 9 presets + CSS custom properties", () => {
    const mainTs = readFileSync(path.join(webRoot, "src", "main.ts"), "utf8");
    const stylesCss = readFileSync(path.join(webRoot, "src", "styles.css"), "utf8");
    const indexHtml = readFileSync(path.join(webRoot, "index.html"), "utf8");
    const specThemesCss = readFileSync(
      path.join(repoRoot, ".owo-spec", "themes", "themes.css"),
      "utf8",
    );

    expect(mainTs).toMatch(/import\s+["']\.\.\/\.\.\/\.\.\/\.owo-spec\/themes\/themes\.css["'];/);
    for (const preset of specThemesJson.presets) {
      expect(specThemesCss).toContain(`[data-owo-theme="${preset.id}"]`);
    }

    for (const token of [
      "--owo-bg-window",
      "--owo-bg-panel",
      "--owo-bg-surface",
      "--owo-bg-surface-active",
      "--owo-accent-primary",
      "--owo-accent-primary-hover",
      "--owo-accent-ink",
      "--owo-border-accent",
      "--owo-text-primary",
      "--owo-text-muted",
      "--owo-border-subtle",
      "--owo-status-error",
      "--owo-status-running",
      "--owo-state-idle",
    ]) {
      expect(stylesCss, `styles.css must consume ${token}`).toContain(token);
    }

    // High-contrast --accent-focus / --ink-primary must back focus rings, power meter, and active pills across all 9 themes
    expect(stylesCss).toMatch(/\.power-meter-fill\s*\{[^}]*background:\s*var\(--accent-focus\)/);
    expect(stylesCss).toMatch(/:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--accent-focus\)/);
    expect(stylesCss).toMatch(/\.segmented-btn\.is-active\s*\{[^}]*color:\s*var\(--ink-primary\)/);
    expect(stylesCss).toMatch(/\.hardware-tag\s*\{[^}]*color:\s*var\(--accent-focus\)/);
    expect(stylesCss).toMatch(/\.status-pill--virtual\s*\{[^}]*color:\s*var\(--accent-focus\)/);

    expect(indexHtml).toMatch(/<html[^>]+data-owo-theme="owo_brass"/);
    expect(indexHtml).toMatch(/<meta\s+name="color-scheme"\s+content="dark"\s*\/>/);
    expect(indexHtml).toContain('id="theme-select"');
  });
});

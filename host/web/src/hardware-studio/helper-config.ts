/**
 * Pure configuration, validation, and serialization helpers for OwO Helper
 * (`~/.config/owo/actions.json` and `~/.config/owo/hotkeys.json`) and
 * Hardware Studio route resolution.
 *
 * Mirrors `host/helper-macos/src/core.swift` and `menubar.swift` so Configure Keys
 * in `owo ui hardware` has 100% schema and behavior parity for Wooting UwU,
 * OwO Pad, and Custom keypads.
 */

export type KeypadProfile = "owoPad" | "wootingUwu" | "custom";

export interface KeypadProfileInfo {
  readonly id: KeypadProfile;
  readonly title: string;
  readonly shortTitle: string;
}

export const KEYPAD_PROFILES: readonly KeypadProfileInfo[] = [
  { id: "owoPad", title: "OwO Pad (3-key)", shortTitle: "OwO Pad" },
  { id: "wootingUwu", title: "Wooting UwU (6-key)", shortTitle: "Wooting UwU" },
  { id: "custom", title: "Custom Keypad", shortTitle: "Custom" },
] as const;

export function parseKeypadProfile(raw: string | null | undefined): KeypadProfile {
  if (raw === "owoPad" || raw === "wootingUwu" || raw === "custom") {
    return raw;
  }
  return "owoPad";
}

/** Selectable hotkey names in UI picker order (matching `core.swift`). */
export const SELECTABLE_HOTKEY_NAMES: readonly string[] = [
  "F13",
  "F14",
  "F15",
  "F16",
  "F17",
  "F18",
  "F19",
  "F20",
  "F1",
  "F2",
  "F3",
  "F4",
  "F5",
  "F6",
  "F7",
  "F8",
  "F9",
  "F10",
  "F11",
  "F12",
] as const;

const SUPPORTED_HOTKEY_SET = new Set<string>(SELECTABLE_HOTKEY_NAMES);

export interface HotkeyConfig {
  readonly hop: string;
  readonly macros: readonly [string, string, string];
}

export const DEFAULT_HOTKEY_CONFIG: HotkeyConfig = {
  hop: "F13",
  macros: ["F16", "F17", "F18"],
};

function sanitizeDiagnosticToken(text: string, maxChars: number = 24): string {
  const cleaned = text.replace(/[\u0000-\u001f\u007f]/g, " ").trim();
  if (cleaned.length <= maxChars) {
    return cleaned;
  }
  return `${cleaned.slice(0, maxChars)}…`;
}

export type ValidationResult<T> =
  | { readonly ok: true; readonly value: T }
  | { readonly ok: false; readonly message: string };

export function validateHotkeyConfig(config: {
  readonly hop: string;
  readonly macros: readonly string[];
}): ValidationResult<HotkeyConfig> {
  const hop = config.hop.trim().toUpperCase();
  if (hop.length === 0) {
    return { ok: false, message: 'hotkeys.json is missing a string "hop" key' };
  }
  if (!SUPPORTED_HOTKEY_SET.has(hop)) {
    return {
      ok: false,
      message: `unsupported hotkey "${sanitizeDiagnosticToken(hop)}" (use F1-F20)`,
    };
  }
  if (config.macros.length !== 3) {
    return { ok: false, message: 'hotkeys.json "macros" must be an array of 3 key names' };
  }

  const normalizedMacros: string[] = [];
  for (const raw of config.macros) {
    const key = raw.trim().toUpperCase();
    if (!SUPPORTED_HOTKEY_SET.has(key)) {
      return {
        ok: false,
        message: `unsupported hotkey "${sanitizeDiagnosticToken(key)}" (use F1-F20)`,
      };
    }
    normalizedMacros.push(key);
  }

  const seen = new Set<string>();
  const duplicates: string[] = [];
  for (const key of [hop, ...normalizedMacros]) {
    if (seen.has(key) && !duplicates.includes(key)) {
      duplicates.push(key);
    }
    seen.add(key);
  }
  if (duplicates.length > 0) {
    return { ok: false, message: `duplicate hotkey binding: ${duplicates.join(", ")}` };
  }

  return {
    ok: true,
    value: {
      hop,
      macros: [normalizedMacros[0]!, normalizedMacros[1]!, normalizedMacros[2]!],
    },
  };
}

export function parseHotkeyConfig(raw: string | Record<string, unknown> | null | undefined): ValidationResult<HotkeyConfig> {
  if (raw === null || raw === undefined) {
    return { ok: true, value: DEFAULT_HOTKEY_CONFIG };
  }
  let parsed: unknown = raw;
  if (typeof raw === "string") {
    const trimmed = raw.trim();
    if (trimmed.length === 0) {
      return { ok: true, value: DEFAULT_HOTKEY_CONFIG };
    }
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      return {
        ok: false,
        message: 'hotkeys.json must be a JSON object like {"hop": "F13", "macros": ["F16", "F17", "F18"]}',
      };
    }
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return {
      ok: false,
      message: 'hotkeys.json must be a JSON object like {"hop": "F13", "macros": ["F16", "F17", "F18"]}',
    };
  }
  const obj = parsed as Record<string, unknown>;
  if (typeof obj.hop !== "string") {
    return { ok: false, message: 'hotkeys.json is missing a string "hop" key' };
  }
  if (!Array.isArray(obj.macros) || obj.macros.length !== 3 || !obj.macros.every((m) => typeof m === "string")) {
    return { ok: false, message: 'hotkeys.json "macros" must be an array of 3 key names' };
  }
  return validateHotkeyConfig({ hop: obj.hop, macros: obj.macros as string[] });
}

export function formatHotkeysJson(config: HotkeyConfig): string {
  const macroItems = config.macros.map((item) => JSON.stringify(item)).join(", ");
  return `{\n  "hop": ${JSON.stringify(config.hop)},\n  "macros": [${macroItems}]\n}\n`;
}

export type BuiltInActionId = "mux.focus_next_attention";

export interface BuiltInActionInfo {
  readonly id: BuiltInActionId;
  readonly title: string;
}

export const BUILT_IN_ACTIONS: readonly BuiltInActionInfo[] = [
  { id: "mux.focus_next_attention", title: "Focus Next Attention (OwO Mux)" },
] as const;

const BUILT_IN_ACTION_SET = new Set<string>(BUILT_IN_ACTIONS.map((a) => a.id));

export type HelperActionKind = "type" | "run" | "script" | "action" | "odd";

export interface HelperActionEntry {
  readonly kind: HelperActionKind;
  readonly text: string;
}

function parseSingleActionEntry(raw: unknown): HelperActionEntry {
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    const entries = Object.entries(raw as Record<string, unknown>);
    if (entries.length === 1) {
      const [key, value] = entries[0]!;
      if (typeof value === "string") {
        if (key === "type" || key === "run" || key === "script") {
          return { kind: key, text: value };
        }
        if (key === "action" && BUILT_IN_ACTION_SET.has(value)) {
          return { kind: "action", text: value };
        }
      }
    }
  }
  return { kind: "odd", text: JSON.stringify(raw) ?? "null" };
}

export type ActionsParseResult =
  | { readonly ok: true; readonly entries: readonly HelperActionEntry[] }
  | { readonly ok: false; readonly message: string };

export function parseActionsEntries(
  raw: string | readonly unknown[] | null | undefined,
): ActionsParseResult {
  const blank: HelperActionEntry = { kind: "type", text: "" };
  if (raw === null || raw === undefined) {
    return { ok: true, entries: [blank, blank, blank] };
  }
  let list: unknown = raw;
  if (typeof raw === "string") {
    const trimmed = raw.trim();
    if (trimmed.length === 0) {
      return { ok: true, entries: [blank, blank, blank] };
    }
    try {
      list = JSON.parse(trimmed);
    } catch {
      return { ok: false, message: "actions.json isn't valid JSON" };
    }
  }
  if (!Array.isArray(list)) {
    return { ok: false, message: "actions.json isn't a JSON list" };
  }
  const parsed = list.map(parseSingleActionEntry);
  while (parsed.length < 3) {
    parsed.push(blank);
  }
  return { ok: true, entries: parsed };
}

export function validateActionEntry(entry: HelperActionEntry): { readonly ok: true } | { readonly ok: false; readonly message: string } {
  if (entry.kind === "odd") {
    return { ok: true };
  }
  if (entry.kind === "type") {
    if (/[\r\n]/.test(entry.text)) {
      return { ok: false, message: "Type text cannot contain Return/newline characters." };
    }
    return { ok: true };
  }
  if (entry.kind === "action") {
    if (!BUILT_IN_ACTION_SET.has(entry.text)) {
      return { ok: false, message: `Unknown built-in action "${sanitizeDiagnosticToken(entry.text)}".` };
    }
    return { ok: true };
  }
  if (entry.kind === "script") {
    if (/[\u0000-\u001f\u007f]/.test(entry.text)) {
      return { ok: false, message: "Script path cannot contain control characters." };
    }
    if (entry.text.split("/").includes("..")) {
      return { ok: false, message: "Path traversal ('..') is not allowed in script path." };
    }
    return { ok: true };
  }
  if (/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(entry.text)) {
    return { ok: false, message: "Command cannot contain control characters." };
  }
  return { ok: true };
}

export function actionRequiresApproval(entry: HelperActionEntry): boolean {
  return entry.kind === "run" || entry.kind === "script";
}

export function formatActionsJson(entries: readonly HelperActionEntry[]): string {
  const lines = entries.map((entry) => {
    if (entry.kind === "odd") {
      return entry.text;
    }
    return `{${JSON.stringify(entry.kind)}: ${JSON.stringify(entry.text)}}`;
  });
  return `[\n  ${lines.join(",\n  ")}\n]\n`;
}

export type HardwareStudioRoute = "keys" | "pad" | "setup";

export function resolveHardwareStudioRoute(pathname: string, hash: string): HardwareStudioRoute {
  const cleanHash = hash.replace(/^#/, "").trim().toLowerCase();
  if (cleanHash === "setup" || cleanHash === "pad" || cleanHash === "keys") {
    return cleanHash;
  }
  const segments = pathname
    .toLowerCase()
    .split("/")
    .map((segment) => segment.trim())
    .filter((segment) => segment.length > 0);
  const last = segments[segments.length - 1];
  if (last === "setup") {
    return "setup";
  }
  if (last === "pad") {
    return "pad";
  }
  return "keys";
}

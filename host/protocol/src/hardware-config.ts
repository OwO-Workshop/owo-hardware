export const HARDWARE_CONFIG_SCHEMA_VERSION = 1 as const;
export const HARDWARE_CONFIG_MAX_BYTES = 65_536;

export const HARDWARE_CONFIG_AVATAR_STATES = [
  "idle",
  "thinking",
  "working",
  "happy",
  "alert",
  "sleeping",
] as const;

export type HardwareConfigAvatarState = (typeof HARDWARE_CONFIG_AVATAR_STATES)[number];

export interface TerminalHardwareConfig {
  readonly enabled: boolean;
  readonly serial_port?: string;
  readonly usb_vid: string;
  readonly response_timeout_ms: number;
  readonly rgb_current_cap_ma: number;
  readonly foley_enabled: boolean;
  readonly foley_volume: number;
  readonly broker_socket_path: string;
  readonly default_state: HardwareConfigAvatarState;
}

export interface PadHardwareConfig {
  readonly enabled: boolean;
  readonly usb_vid: string;
  readonly vial_usage_page: string;
  readonly vial_usage: string;
  readonly rgb_brightness_cap: number;
  readonly sync_rgb_with_terminal: boolean;
  readonly default_layer: number;
}

export interface HardwareConfig {
  readonly schema_version: typeof HARDWARE_CONFIG_SCHEMA_VERSION;
  readonly terminal: TerminalHardwareConfig;
  readonly pad: PadHardwareConfig;
}

export const HARDWARE_CONFIG_DEFAULTS: HardwareConfig = {
  schema_version: HARDWARE_CONFIG_SCHEMA_VERSION,
  terminal: {
    enabled: true,
    usb_vid: "0x303A",
    response_timeout_ms: 1500,
    rgb_current_cap_ma: 180,
    foley_enabled: true,
    foley_volume: 0.6,
    broker_socket_path: "~/Library/Application Support/owo/hardware/broker.sock",
    default_state: "idle",
  },
  pad: {
    enabled: true,
    usb_vid: "0x1209",
    vial_usage_page: "0xFF60",
    vial_usage: "0x61",
    rgb_brightness_cap: 85,
    sync_rgb_with_terminal: true,
    default_layer: 0,
  },
};

export type HardwareConfigErrorCode =
  | "SYNTAX_ERROR"
  | "SCHEMA_ERROR"
  | "PERMISSION_ERROR"
  | "SYMLINK_ERROR"
  | "SIZE_LIMIT_ERROR"
  | "IO_ERROR"
  | "ENV_ERROR";

export class HardwareConfigError extends Error {
  public readonly code: HardwareConfigErrorCode;

  public constructor(code: HardwareConfigErrorCode, message: string) {
    super(`${code}: ${message}`);
    this.name = "HardwareConfigError";
    this.code = code;
  }
}

const FORBIDDEN_KEYS = new Set(["__proto__", "constructor", "prototype"]);
const TOP_LEVEL_KEYS = new Set(["schema_version", "terminal", "pad"]);
const TERMINAL_KEYS = new Set([
  "enabled",
  "serial_port",
  "usb_vid",
  "response_timeout_ms",
  "rgb_current_cap_ma",
  "foley_enabled",
  "foley_volume",
  "broker_socket_path",
  "default_state",
]);
const PAD_KEYS = new Set([
  "enabled",
  "usb_vid",
  "vial_usage_page",
  "vial_usage",
  "rgb_brightness_cap",
  "sync_rgb_with_terminal",
  "default_layer",
]);

const AVATAR_STATE_SET = new Set<string>(HARDWARE_CONFIG_AVATAR_STATES);
const HEX_16_PATTERN = /^0x[0-9A-Fa-f]{4}$/;
const HEX_8_TO_16_PATTERN = /^0x[0-9A-Fa-f]{2,4}$/;
const CONTROL_CHAR_PATTERN = /[\u0000-\u001F\u007F]/;
const IDENTIFIER_PATTERN = /^[A-Za-z0-9_-]+$/;
const INT_PATTERN = /^[+-]?(?:0|[1-9](?:_?[0-9])*)$/;
const FLOAT_PATTERN =
  /^[+-]?(?:0|[1-9](?:_?[0-9])*)(?:\.[0-9](?:_?[0-9])*|(?:\.[0-9](?:_?[0-9])*)?[eE][+-]?[0-9](?:_?[0-9])*)$/;

const textEncoder = new TextEncoder();

function hasOwn(record: Record<string, unknown>, key: string): boolean {
  return Object.prototype.hasOwnProperty.call(record, key);
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return false;
  }
  const proto = Object.getPrototypeOf(value);
  return proto === Object.prototype || proto === null;
}

function parseBasicString(raw: string, lineNumber: number): string {
  let result = "";
  let index = 1;
  while (index < raw.length) {
    const ch = raw[index]!;
    if (ch === '"') {
      const trailing = raw.slice(index + 1).trim();
      if (trailing.length > 0 && !trailing.startsWith("#")) {
        throw new HardwareConfigError(
          "SYNTAX_ERROR",
          `Line ${lineNumber}: unexpected trailing characters after string`,
        );
      }
      return result;
    }
    if (ch === "\\") {
      index += 1;
      const esc = raw[index];
      if (esc === undefined) {
        throw new HardwareConfigError("SYNTAX_ERROR", `Line ${lineNumber}: unterminated escape`);
      }
      switch (esc) {
        case '"':
          result += '"';
          break;
        case "\\":
          result += "\\";
          break;
        case "b":
          result += "\b";
          break;
        case "f":
          result += "\f";
          break;
        case "n":
          result += "\n";
          break;
        case "r":
          result += "\r";
          break;
        case "t":
          result += "\t";
          break;
        case "u": {
          const hex = raw.slice(index + 1, index + 5);
          if (!/^[0-9A-Fa-f]{4}$/.test(hex)) {
            throw new HardwareConfigError(
              "SYNTAX_ERROR",
              `Line ${lineNumber}: invalid \\u escape`,
            );
          }
          result += String.fromCodePoint(Number.parseInt(hex, 16));
          index += 4;
          break;
        }
        case "U": {
          const hex = raw.slice(index + 1, index + 9);
          if (!/^[0-9A-Fa-f]{8}$/.test(hex)) {
            throw new HardwareConfigError(
              "SYNTAX_ERROR",
              `Line ${lineNumber}: invalid \\U escape`,
            );
          }
          const codePoint = Number.parseInt(hex, 16);
          if (codePoint > 0x10ffff) {
            throw new HardwareConfigError(
              "SYNTAX_ERROR",
              `Line ${lineNumber}: out-of-range \\U code point`,
            );
          }
          result += String.fromCodePoint(codePoint);
          index += 8;
          break;
        }
        default:
          throw new HardwareConfigError(
            "SYNTAX_ERROR",
            `Line ${lineNumber}: unsupported escape sequence "\\${esc}"`,
          );
      }
      index += 1;
      continue;
    }
    const code = ch.charCodeAt(0);
    if ((code < 0x20 && code !== 0x09) || code === 0x7f) {
      throw new HardwareConfigError(
        "SYNTAX_ERROR",
        `Line ${lineNumber}: unescaped control character in string`,
      );
    }
    result += ch;
    index += 1;
  }
  throw new HardwareConfigError("SYNTAX_ERROR", `Line ${lineNumber}: unterminated basic string`);
}

function parseLiteralString(raw: string, lineNumber: number): string {
  const endIndex = raw.indexOf("'", 1);
  if (endIndex === -1) {
    throw new HardwareConfigError("SYNTAX_ERROR", `Line ${lineNumber}: unterminated literal string`);
  }
  const value = raw.slice(1, endIndex);
  for (let i = 0; i < value.length; i += 1) {
    const code = value.charCodeAt(i);
    if ((code < 0x20 && code !== 0x09) || code === 0x7f) {
      throw new HardwareConfigError(
        "SYNTAX_ERROR",
        `Line ${lineNumber}: control character in literal string`,
      );
    }
  }
  const trailing = raw.slice(endIndex + 1).trim();
  if (trailing.length > 0 && !trailing.startsWith("#")) {
    throw new HardwareConfigError(
      "SYNTAX_ERROR",
      `Line ${lineNumber}: unexpected trailing characters after literal string`,
    );
  }
  return value;
}

function parseTomlValue(rawValue: string, lineNumber: number): string | number | boolean {
  const trimmed = rawValue.trim();
  if (trimmed.length === 0) {
    throw new HardwareConfigError("SYNTAX_ERROR", `Line ${lineNumber}: missing value`);
  }
  if (trimmed.startsWith('"')) {
    return parseBasicString(trimmed, lineNumber);
  }
  if (trimmed.startsWith("'")) {
    return parseLiteralString(trimmed, lineNumber);
  }

  const commentIndex = trimmed.indexOf("#");
  const scalar = (commentIndex >= 0 ? trimmed.slice(0, commentIndex) : trimmed).trim();
  if (scalar === "true") return true;
  if (scalar === "false") return false;
  if (INT_PATTERN.test(scalar)) {
    const parsed = Number(scalar.replaceAll("_", ""));
    if (!Number.isSafeInteger(parsed)) {
      throw new HardwareConfigError("SYNTAX_ERROR", `Line ${lineNumber}: integer out of safe range`);
    }
    return parsed;
  }
  if (FLOAT_PATTERN.test(scalar)) {
    const parsed = Number(scalar.replaceAll("_", ""));
    if (!Number.isFinite(parsed)) {
      throw new HardwareConfigError("SYNTAX_ERROR", `Line ${lineNumber}: non-finite float`);
    }
    return parsed;
  }
  throw new HardwareConfigError(
    "SYNTAX_ERROR",
    `Line ${lineNumber}: unsupported TOML value "${scalar}"`,
  );
}

/**
 * Parses the flat + single-level table TOML subset used by ~/.config/owo/hardware.toml.
 * Rejects duplicate keys/tables, oversized payloads, and unsupported TOML constructs fail-closed.
 */
export function parseHardwareToml(source: string): Record<string, unknown> {
  const byteLength = textEncoder.encode(source).byteLength;
  if (byteLength > HARDWARE_CONFIG_MAX_BYTES) {
    throw new HardwareConfigError(
      "SIZE_LIMIT_ERROR",
      `hardware.toml exceeds ${HARDWARE_CONFIG_MAX_BYTES} byte limit (${byteLength} bytes)`,
    );
  }

  const normalized = source.startsWith("\uFEFF") ? source.slice(1) : source;
  const lines = normalized.split(/\r?\n/);

  const root: Record<string, unknown> = {};
  let currentTable: Record<string, unknown> = root;
  const seenTables = new Set<string>();

  for (let i = 0; i < lines.length; i += 1) {
    const lineNumber = i + 1;
    const trimmed = lines[i]!.trim();
    if (trimmed.length === 0 || trimmed.startsWith("#")) {
      continue;
    }

    if (trimmed.startsWith("[")) {
      const tableMatch = /^\[([A-Za-z0-9_-]+)\]\s*(?:#.*)?$/.exec(trimmed);
      if (!tableMatch) {
        throw new HardwareConfigError(
          "SYNTAX_ERROR",
          `Line ${lineNumber}: invalid or unsupported table header "${trimmed}"`,
        );
      }
      const tableName = tableMatch[1]!;
      if (FORBIDDEN_KEYS.has(tableName)) {
        throw new HardwareConfigError(
          "SYNTAX_ERROR",
          `Line ${lineNumber}: forbidden table name "${tableName}"`,
        );
      }
      if (seenTables.has(tableName) || hasOwn(root, tableName)) {
        throw new HardwareConfigError(
          "SYNTAX_ERROR",
          `Line ${lineNumber}: duplicate table "[${tableName}]"`,
        );
      }
      seenTables.add(tableName);
      const table: Record<string, unknown> = {};
      root[tableName] = table;
      currentTable = table;
      continue;
    }

    const equalsIndex = trimmed.indexOf("=");
    if (equalsIndex === -1) {
      throw new HardwareConfigError(
        "SYNTAX_ERROR",
        `Line ${lineNumber}: expected "key = value" assignment`,
      );
    }

    const key = trimmed.slice(0, equalsIndex).trim();
    if (!IDENTIFIER_PATTERN.test(key) || FORBIDDEN_KEYS.has(key)) {
      throw new HardwareConfigError("SYNTAX_ERROR", `Line ${lineNumber}: invalid key "${key}"`);
    }
    if (hasOwn(currentTable, key)) {
      throw new HardwareConfigError("SYNTAX_ERROR", `Line ${lineNumber}: duplicate key "${key}"`);
    }

    const rawValue = trimmed.slice(equalsIndex + 1);
    currentTable[key] = parseTomlValue(rawValue, lineNumber);
  }

  return root;
}

function assertAllowedKeys(
  record: Record<string, unknown>,
  allowed: ReadonlySet<string>,
  scope: string,
): void {
  for (const key of Object.keys(record)) {
    if (!allowed.has(key)) {
      throw new HardwareConfigError(
        "SCHEMA_ERROR",
        `Unknown property "${scope ? `${scope}.${key}` : key}" (additionalProperties is false)`,
      );
    }
  }
}

function readBoolean(
  record: Record<string, unknown>,
  key: string,
  fallback: boolean,
  scope: string,
): boolean {
  if (!hasOwn(record, key) || record[key] === undefined) return fallback;
  const value = record[key];
  if (typeof value !== "boolean") {
    throw new HardwareConfigError("SCHEMA_ERROR", `${scope}.${key} must be a boolean`);
  }
  return value;
}

function readIntegerInRange(
  record: Record<string, unknown>,
  key: string,
  min: number,
  max: number,
  fallback: number,
  scope: string,
): number {
  if (!hasOwn(record, key) || record[key] === undefined) return fallback;
  const value = record[key];
  if (typeof value !== "number" || !Number.isInteger(value) || value < min || value > max) {
    throw new HardwareConfigError(
      "SCHEMA_ERROR",
      `${scope}.${key} must be an integer in ${min}..${max}`,
    );
  }
  return value;
}

function readNumberInRange(
  record: Record<string, unknown>,
  key: string,
  min: number,
  max: number,
  fallback: number,
  scope: string,
): number {
  if (!hasOwn(record, key) || record[key] === undefined) return fallback;
  const value = record[key];
  if (typeof value !== "number" || !Number.isFinite(value) || value < min || value > max) {
    throw new HardwareConfigError(
      "SCHEMA_ERROR",
      `${scope}.${key} must be a finite number in ${min}..${max}`,
    );
  }
  return value;
}

function readStringMatching(
  record: Record<string, unknown>,
  key: string,
  pattern: RegExp,
  fallback: string,
  scope: string,
): string {
  if (!hasOwn(record, key) || record[key] === undefined) return fallback;
  const value = record[key];
  if (typeof value !== "string" || !pattern.test(value)) {
    throw new HardwareConfigError(
      "SCHEMA_ERROR",
      `${scope}.${key} must match ${pattern.source}`,
    );
  }
  return value;
}

function validatePathString(value: unknown, maxLength: number, fieldPath: string): string {
  if (typeof value !== "string" || value.length < 1 || value.length > maxLength) {
    throw new HardwareConfigError(
      "SCHEMA_ERROR",
      `${fieldPath} must be a string with length 1..${maxLength}`,
    );
  }
  if (CONTROL_CHAR_PATTERN.test(value)) {
    throw new HardwareConfigError(
      "SCHEMA_ERROR",
      `${fieldPath} must not contain control characters`,
    );
  }
  return value;
}

/**
 * Validates a parsed hardware.toml object strictly against schemas/v1/hardware.schema.json
 * and populates all schema defaults.
 */
export function validateHardwareConfig(raw: unknown): HardwareConfig {
  if (!isPlainRecord(raw)) {
    throw new HardwareConfigError("SCHEMA_ERROR", "Root hardware configuration must be an object");
  }
  assertAllowedKeys(raw, TOP_LEVEL_KEYS, "");

  if (!hasOwn(raw, "schema_version") || raw.schema_version !== HARDWARE_CONFIG_SCHEMA_VERSION) {
    throw new HardwareConfigError(
      "SCHEMA_ERROR",
      `schema_version is required and must equal ${HARDWARE_CONFIG_SCHEMA_VERSION}`,
    );
  }

  let terminalRaw: Record<string, unknown> = {};
  if (hasOwn(raw, "terminal") && raw.terminal !== undefined) {
    if (!isPlainRecord(raw.terminal)) {
      throw new HardwareConfigError("SCHEMA_ERROR", "terminal must be an object");
    }
    assertAllowedKeys(raw.terminal, TERMINAL_KEYS, "terminal");
    terminalRaw = raw.terminal;
  }

  let padRaw: Record<string, unknown> = {};
  if (hasOwn(raw, "pad") && raw.pad !== undefined) {
    if (!isPlainRecord(raw.pad)) {
      throw new HardwareConfigError("SCHEMA_ERROR", "pad must be an object");
    }
    assertAllowedKeys(raw.pad, PAD_KEYS, "pad");
    padRaw = raw.pad;
  }

  const serialPort =
    hasOwn(terminalRaw, "serial_port") && terminalRaw.serial_port !== undefined
      ? validatePathString(terminalRaw.serial_port, 256, "terminal.serial_port")
      : undefined;

  const brokerSocketPath =
    hasOwn(terminalRaw, "broker_socket_path") && terminalRaw.broker_socket_path !== undefined
      ? validatePathString(terminalRaw.broker_socket_path, 512, "terminal.broker_socket_path")
      : HARDWARE_CONFIG_DEFAULTS.terminal.broker_socket_path;

  let defaultState: HardwareConfigAvatarState = HARDWARE_CONFIG_DEFAULTS.terminal.default_state;
  if (hasOwn(terminalRaw, "default_state") && terminalRaw.default_state !== undefined) {
    const candidate = terminalRaw.default_state;
    if (typeof candidate !== "string" || !AVATAR_STATE_SET.has(candidate)) {
      throw new HardwareConfigError(
        "SCHEMA_ERROR",
        `terminal.default_state must be one of: ${HARDWARE_CONFIG_AVATAR_STATES.join(", ")}`,
      );
    }
    defaultState = candidate as HardwareConfigAvatarState;
  }

  const terminal: TerminalHardwareConfig = {
    enabled: readBoolean(terminalRaw, "enabled", HARDWARE_CONFIG_DEFAULTS.terminal.enabled, "terminal"),
    ...(serialPort !== undefined ? { serial_port: serialPort } : {}),
    usb_vid: readStringMatching(
      terminalRaw,
      "usb_vid",
      HEX_16_PATTERN,
      HARDWARE_CONFIG_DEFAULTS.terminal.usb_vid,
      "terminal",
    ),
    response_timeout_ms: readIntegerInRange(
      terminalRaw,
      "response_timeout_ms",
      100,
      10000,
      HARDWARE_CONFIG_DEFAULTS.terminal.response_timeout_ms,
      "terminal",
    ),
    rgb_current_cap_ma: readIntegerInRange(
      terminalRaw,
      "rgb_current_cap_ma",
      20,
      200,
      HARDWARE_CONFIG_DEFAULTS.terminal.rgb_current_cap_ma,
      "terminal",
    ),
    foley_enabled: readBoolean(
      terminalRaw,
      "foley_enabled",
      HARDWARE_CONFIG_DEFAULTS.terminal.foley_enabled,
      "terminal",
    ),
    foley_volume: readNumberInRange(
      terminalRaw,
      "foley_volume",
      0.0,
      1.0,
      HARDWARE_CONFIG_DEFAULTS.terminal.foley_volume,
      "terminal",
    ),
    broker_socket_path: brokerSocketPath,
    default_state: defaultState,
  };

  const pad: PadHardwareConfig = {
    enabled: readBoolean(padRaw, "enabled", HARDWARE_CONFIG_DEFAULTS.pad.enabled, "pad"),
    usb_vid: readStringMatching(
      padRaw,
      "usb_vid",
      HEX_16_PATTERN,
      HARDWARE_CONFIG_DEFAULTS.pad.usb_vid,
      "pad",
    ),
    vial_usage_page: readStringMatching(
      padRaw,
      "vial_usage_page",
      HEX_16_PATTERN,
      HARDWARE_CONFIG_DEFAULTS.pad.vial_usage_page,
      "pad",
    ),
    vial_usage: readStringMatching(
      padRaw,
      "vial_usage",
      HEX_8_TO_16_PATTERN,
      HARDWARE_CONFIG_DEFAULTS.pad.vial_usage,
      "pad",
    ),
    rgb_brightness_cap: readIntegerInRange(
      padRaw,
      "rgb_brightness_cap",
      0,
      85,
      HARDWARE_CONFIG_DEFAULTS.pad.rgb_brightness_cap,
      "pad",
    ),
    sync_rgb_with_terminal: readBoolean(
      padRaw,
      "sync_rgb_with_terminal",
      HARDWARE_CONFIG_DEFAULTS.pad.sync_rgb_with_terminal,
      "pad",
    ),
    default_layer: readIntegerInRange(
      padRaw,
      "default_layer",
      0,
      3,
      HARDWARE_CONFIG_DEFAULTS.pad.default_layer,
      "pad",
    ),
  };

  return {
    schema_version: HARDWARE_CONFIG_SCHEMA_VERSION,
    terminal,
    pad,
  };
}

export function parseAndValidateHardwareToml(source: string): HardwareConfig {
  return validateHardwareConfig(parseHardwareToml(source));
}

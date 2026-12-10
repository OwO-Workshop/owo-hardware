import { getGlobalOwOUICaller } from "./pad-hid-transport.js";

export type OwoLogLevel = "trace" | "debug" | "info" | "warn" | "error";

const REDACTED = "[REDACTED]";
const SENSITIVE_KEY_RE =
  /token|secret|password|passwd|credential|authorization|api_?key|access_code|clipboard|transcript|raw_text|characters|private_key|cookie|raw_payload|user_payload/i;
const SENSITIVE_VAL_RE =
  /-----BEGIN |ghp_|gho_|sk-ant-|sk-proj-|xox[boprs]-|xoxa-|Bearer /;

let debugEnabled = false;

export function setOwoLogDebugEnabled(enabled: boolean): void {
  debugEnabled = enabled;
}

function redactValue(value: unknown, depth: number): unknown {
  if (typeof value === "string") {
    return SENSITIVE_VAL_RE.test(value) ? REDACTED : value;
  }
  if (value === null || typeof value !== "object") {
    return value;
  }
  if (depth >= 4) {
    return REDACTED;
  }
  if (Array.isArray(value)) {
    return value.map((item) => redactValue(item, depth + 1));
  }
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(value)) {
    out[k] = SENSITIVE_KEY_RE.test(k) ? REDACTED : redactValue(v, depth + 1);
  }
  return out;
}

export function redactOwoLogFields(fields: Record<string, unknown>): Record<string, unknown> {
  return redactValue(fields, 0) as Record<string, unknown>;
}

function writeConsole(
  level: OwoLogLevel,
  target: string,
  event: string,
  fields: Record<string, unknown>,
): void {
  const fn =
    level === "error"
      ? console.error
      : level === "warn"
        ? console.warn
        : level === "info"
          ? console.info
          : console.debug;
  fn(`[owo:${target}] ${event}`, fields);
}

export function owoLog(
  level: OwoLogLevel,
  target: string,
  event: string,
  fields: Record<string, unknown> = {},
): void {
  const isDebugActive =
    debugEnabled || (globalThis as { __OWO_DEBUG_LOG__?: boolean }).__OWO_DEBUG_LOG__ === true;
  if (level !== "warn" && level !== "error" && !isDebugActive) {
    return;
  }
  const redacted = redactOwoLogFields(fields);
  const caller = getGlobalOwOUICaller();
  if (!caller) {
    writeConsole(level, target, event, redacted);
    return;
  }
  try {
    void Promise.resolve(
      caller(
        "/api/logs/ingest",
        { service: "hardware", level, target, event, fields: redacted },
        { method: "POST" },
      ),
    ).catch(() => writeConsole(level, target, event, redacted));
  } catch {
    writeConsole(level, target, event, redacted);
  }
}

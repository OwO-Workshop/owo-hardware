import type { Writable } from "node:stream";

export type LogLevel = "info" | "warn" | "error";

const SECRET_KEY_PATTERN = /(key|token|password|authorization|secret)/i;

function redactValue(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map((item) => redactValue(item));
  }
  if (value !== null && typeof value === "object") {
    const entries = Object.entries(value as Record<string, unknown>).map(([field, fieldValue]) => [
      field,
      SECRET_KEY_PATTERN.test(field) ? "[redacted]" : redactValue(fieldValue),
    ]);
    return Object.fromEntries(entries);
  }
  return value;
}

/** Structured JSON-line logger strictly targeting stderr so stdout stays pure JSON-RPC (PROG-076, PROG-081). */
export class StructuredStderrLogger {
  private readonly target: Writable;

  public constructor(target: Writable = process.stderr) {
    this.target = target;
  }

  public log(level: LogLevel, event: string, fields: Record<string, unknown> = {}): void {
    const record = {
      timestamp: new Date().toISOString(),
      level,
      service: "owo-terminal-mcp",
      event,
      ...(redactValue(fields) as Record<string, unknown>),
    };
    this.target.write(`${JSON.stringify(record)}\n`);
  }
}

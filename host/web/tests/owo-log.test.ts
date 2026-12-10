import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  owoLog,
  redactOwoLogFields,
  setOwoLogDebugEnabled,
  type OwoLogLevel,
} from "../src/owo-log.js";

const REPO_ROOT = resolve(import.meta.dirname, "../../..");

const ESP_LOG_LEVEL_MAP: Readonly<Record<string, OwoLogLevel>> = {
  E: "error",
  W: "warn",
  I: "info",
  D: "debug",
  V: "trace",
};

function collectCFiles(dir: string): string[] {
  const results: string[] = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === "build" || entry.name === "managed_components" || entry.name === "tests") {
      continue;
    }
    const full = join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectCFiles(full));
    } else if (entry.isFile() && entry.name.endsWith(".c")) {
      results.push(full);
    }
  }
  return results;
}

describe("owoLog WebView structured logging (policies/logging.md)", () => {
  const originalOwOUI = (globalThis as { OwOUI?: unknown }).OwOUI;

  afterEach(() => {
    setOwoLogDebugEnabled(false);
    if (originalOwOUI === undefined) {
      delete (globalThis as { OwOUI?: unknown }).OwOUI;
    } else {
      (globalThis as { OwOUI?: unknown }).OwOUI = originalOwOUI;
    }
    vi.restoreAllMocks();
  });

  it("forwards warn and error records to POST /api/logs/ingest via OwOUI.call with service=hardware", async () => {
    const calls: Array<{ endpoint: string; body: unknown; options?: { method?: string } }> = [];
    (globalThis as { OwOUI?: unknown }).OwOUI = {
      call: vi.fn(async (endpoint: string, body?: unknown, options?: { method?: string }) => {
        calls.push({ endpoint, body, options });
        return { ok: true, accepted: true, written: true, service: "hardware", level: "warn" };
      }),
    };

    owoLog("warn", "hardware.ui", "broker.status_failed", { reason: "disconnected" });
    owoLog("error", "hardware.viewer", "viewer.model_failed", { model: "terminal" });
    await Promise.resolve();

    expect(calls).toHaveLength(2);
    expect(calls[0]).toEqual({
      endpoint: "/api/logs/ingest",
      body: {
        service: "hardware",
        level: "warn",
        target: "hardware.ui",
        event: "broker.status_failed",
        fields: { reason: "disconnected" },
      },
      options: { method: "POST" },
    });
    expect(calls[1]).toEqual({
      endpoint: "/api/logs/ingest",
      body: {
        service: "hardware",
        level: "error",
        target: "hardware.viewer",
        event: "viewer.model_failed",
        fields: { model: "terminal" },
      },
      options: { method: "POST" },
    });
  });

  it("suppresses debug/info/trace by default and forwards debug when explicitly enabled", async () => {
    const callSpy = vi.fn(async () => ({ ok: true }));
    (globalThis as { OwOUI?: unknown }).OwOUI = { call: callSpy };

    owoLog("debug", "hardware.ui", "ui.route_changed", { route: "pad" });
    owoLog("info", "hardware.ui", "ui.boot", { route: "terminal" });
    owoLog("trace", "hardware.ui", "ui.tick", { seq: 1 });
    expect(callSpy).not.toHaveBeenCalled();

    setOwoLogDebugEnabled(true);
    owoLog("debug", "hardware.ui", "ui.route_changed", { route: "viewer" });
    expect(callSpy).toHaveBeenCalledTimes(1);
    expect(callSpy).toHaveBeenCalledWith(
      "/api/logs/ingest",
      {
        service: "hardware",
        level: "debug",
        target: "hardware.ui",
        event: "ui.route_changed",
        fields: { route: "viewer" },
      },
      { method: "POST" },
    );
  });

  it("falls back cleanly to console when running standalone without OwOUI", () => {
    delete (globalThis as { OwOUI?: unknown }).OwOUI;
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    const errorSpy = vi.spyOn(console, "error").mockImplementation(() => {});

    owoLog("warn", "hardware.ui", "broker.offline", { mode: "standalone" });
    owoLog("error", "hardware.viewer", "viewer.load_failed", { code: "ENOENT" });

    expect(warnSpy).toHaveBeenCalledWith("[owo:hardware.ui] broker.offline", { mode: "standalone" });
    expect(errorSpy).toHaveBeenCalledWith("[owo:hardware.viewer] viewer.load_failed", { code: "ENOENT" });
  });

  it("falls back to console without throwing when /api/logs/ingest rejects", async () => {
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    (globalThis as { OwOUI?: unknown }).OwOUI = {
      call: vi.fn(async () => {
        throw new Error("bridge offline");
      }),
    };

    owoLog("warn", "hardware.ui", "ui.approval_denied", { action: "espflash" });
    await new Promise((r) => setTimeout(r, 0));

    expect(warnSpy).toHaveBeenCalledWith("[owo:hardware.ui] ui.approval_denied", { action: "espflash" });
  });

  it("enforces ADR-0002 redaction on sensitive keys, headers, and secret value prefixes", () => {
    const redacted = redactOwoLogFields({
      port: "/dev/cu.usbmodem2101",
      "X-OwO-Token": "tok_live_12345",
      authorization: "Bearer super-secret-jwt",
      api_key: "sk-proj-abc123",
      wifi_password: "hunter2",
      raw_payload: "typed user text",
      note: "ghp_1234567890abcdef",
      nested: {
        access_code: "12345678",
        safe_count: 3,
      },
    });

    expect(redacted).toEqual({
      port: "/dev/cu.usbmodem2101",
      "X-OwO-Token": "[REDACTED]",
      authorization: "[REDACTED]",
      api_key: "[REDACTED]",
      wifi_password: "[REDACTED]",
      raw_payload: "[REDACTED]",
      note: "[REDACTED]",
      nested: {
        access_code: "[REDACTED]",
        safe_count: 3,
      },
    });

    const circular: Record<string, unknown> = { ok: true };
    circular.self = circular;
    const redactedCircular = redactOwoLogFields(circular);
    expect(() => JSON.stringify(redactedCircular)).not.toThrow();
    expect(JSON.stringify(redactedCircular)).toContain("[REDACTED]");
  });
});

describe("ESP-IDF ESP_LOG* -> owo-hw-broker hardware.jsonl bridge contract", () => {
  it("verifies every firmware ESP_LOG* call uses a clean parseable TAG and canonical level with zero ADR-0002 secret leaks", () => {
    const firmwareDir = join(REPO_ROOT, "firmware");
    const cFiles = collectCFiles(firmwareDir);
    expect(cFiles.length).toBeGreaterThan(0);

    const discoveredTags = new Set<string>();
    const discoveredLevels = new Set<OwoLogLevel>();
    const forbiddenFormatRe = /wifi_password|x-owo-token|api_key|access_code|authorization/i;

    for (const file of cFiles) {
      const src = readFileSync(file, "utf8");
      const espLogMatches = [...src.matchAll(/\bESP_LOG([EWIDV])\s*\(\s*([^,]+),\s*"([^"]*)"/g)];
      if (espLogMatches.length === 0) {
        continue;
      }

      const tagDecl = src.match(/static\s+const\s+char\s+\*TAG\s*=\s*"([^"]+)"\s*;/);
      expect(tagDecl, `${file} uses ESP_LOG* and must define static const char *TAG`).not.toBeNull();
      const tag = tagDecl![1]!;
      expect(tag, `${file} TAG "${tag}" must be lowercase snake_case <= 32 chars`).toMatch(
        /^[a-z][a-z0-9_]{1,31}$/,
      );
      discoveredTags.add(tag);

      for (const match of espLogMatches) {
        const levelChar = match[1]!;
        const tagExpr = match[2]!.trim();
        const fmt = match[3]!;
        const canonicalLevel = ESP_LOG_LEVEL_MAP[levelChar];
        expect(canonicalLevel, `Unknown ESP_LOG level '${levelChar}' in ${file}`).toBeDefined();
        expect(tagExpr, `ESP_LOG* in ${file} must pass TAG constant`).toBe("TAG");
        expect(fmt, `ESP_LOG* format in ${file} must not leak ADR-0002 secrets`).not.toMatch(
          forbiddenFormatRe,
        );
        discoveredLevels.add(canonicalLevel!);
      }
    }

    expect(discoveredTags).toEqual(
      new Set([
        "owo_main",
        "rm690b0_qspi",
        "storage_esp",
        "usb_cdc",
        "sk6812_rmt",
        "pogo_dock_drv",
        "max98357_i2s",
      ]),
    );
    expect(discoveredLevels.has("error")).toBe(true);
    expect(discoveredLevels.has("warn")).toBe(true);
    expect(discoveredLevels.has("info")).toBe(true);
  });
});

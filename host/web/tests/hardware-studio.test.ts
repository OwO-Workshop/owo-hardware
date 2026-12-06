import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import {
  BrokerTransport,
  OWO_PAD_MACRO_PRESETS,
  OwOPadController,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER,
  VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE,
  VIA_CMD_EEPROM_RESET,
  WebHidTransport,
  buildPadMacroPresetBuffer,
  buildPadMacroPresetPackets,
  createDefaultPadHidTransport,
  decodeViaMacroBuffer,
  findPadMacroPreset,
  type BrowserHidDeviceLike,
  type OwOControlCaller,
} from "../src/core.js";
import {
  BUILT_IN_ACTIONS,
  DEFAULT_HOTKEY_CONFIG,
  SELECTABLE_HOTKEY_NAMES,
  actionRequiresApproval,
  formatActionsJson,
  formatHotkeysJson,
  parseActionsEntries,
  parseHotkeyConfig,
  parseKeypadProfile,
  resolveHardwareStudioRoute,
  validateActionEntry,
  validateHotkeyConfig,
} from "../src/hardware-studio/helper-config.js";
import { createHardwareControlClient } from "../src/hardware-studio/control-client.js";

function createMockHidDevice(options: { readonly macroBuffer?: Uint8Array } = {}): {
  device: BrowserHidDeviceLike;
  sentReports: Uint8Array[];
} {
  const sentReports: Uint8Array[] = [];
  const listeners = new Set<(event: { data: DataView }) => void>();
  const macroBuffer = options.macroBuffer ?? new Uint8Array(32);

  const emitInputReport = (bytes: Uint8Array): void => {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    for (const listener of listeners) {
      listener({ data: view });
    }
  };

  const device: BrowserHidDeviceLike = {
    productName: "OwO Pad (Mock WebHID)",
    opened: false,
    async open() {
      (device as { opened: boolean }).opened = true;
    },
    async close() {
      (device as { opened: boolean }).opened = false;
    },
    async sendReport(_reportId, data) {
      const bytes =
        data instanceof Uint8Array
          ? new Uint8Array(data)
          : new Uint8Array(ArrayBuffer.isView(data) ? data.buffer : data);
      sentReports.push(bytes);

      if (bytes[0] === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE) {
        const reply = new Uint8Array(32);
        reply[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE;
        reply[1] = (macroBuffer.length >>> 8) & 0xff;
        reply[2] = macroBuffer.length & 0xff;
        queueMicrotask(() => emitInputReport(reply));
      } else if (bytes[0] === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER) {
        const offset = ((bytes[1] ?? 0) << 8) | (bytes[2] ?? 0);
        const len = bytes[3] ?? 0;
        const reply = new Uint8Array(32);
        reply[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER;
        reply[1] = bytes[1] ?? 0;
        reply[2] = bytes[2] ?? 0;
        reply[3] = len;
        reply.set(macroBuffer.subarray(offset, offset + len), 4);
        queueMicrotask(() => emitInputReport(reply));
      }
    },
    addEventListener(_type, listener) {
      listeners.add(listener);
    },
    removeEventListener(_type, listener) {
      listeners.delete(listener);
    },
  };

  return { device, sentReports };
}

describe("Pad HID transport abstraction (WebHidTransport | BrokerTransport)", () => {
  it("selects BrokerTransport automatically when navigator.hid is unavailable (WKWebView)", () => {
    const originalNavigator = globalThis.navigator;
    vi.stubGlobal("navigator", {});
    try {
      const transport = createDefaultPadHidTransport({
        call: async () => ({ connected: true }),
      });
      expect(transport.mode).toBe("broker");
      expect(transport).toBeInstanceOf(BrokerTransport);
    } finally {
      vi.stubGlobal("navigator", originalNavigator);
    }
  });

  it("selects WebHidTransport automatically when navigator.hid is present (Chromium)", () => {
    const originalNavigator = globalThis.navigator;
    vi.stubGlobal("navigator", {
      hid: {
        requestDevice: vi.fn(async () => []),
      },
    });
    try {
      const transport = createDefaultPadHidTransport();
      expect(transport.mode).toBe("webhid");
      expect(transport).toBeInstanceOf(WebHidTransport);
    } finally {
      vi.stubGlobal("navigator", originalNavigator);
    }
  });

  it("connects, writes keycodes, and writes macro buffers over mocked WebHidTransport", async () => {
    const { device, sentReports } = createMockHidDevice();
    const originalNavigator = globalThis.navigator;
    vi.stubGlobal("navigator", {
      hid: {
        requestDevice: vi.fn(async () => [device]),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      },
    });
    try {
      const pad = new OwOPadController({ matrixPollIntervalMs: 0 });
      const connected = await pad.connect();
      expect(connected.ok).toBe(true);
      expect(pad.getState().connectedMode).toBe("webhid");
      expect(pad.getState().deviceName).toBe("OwO Pad (Mock WebHID)");

      const applied = await pad.applyMacroPreset(0, 2, 0, "yes_return");
      expect(applied.ok).toBe(true);

      const macroSetPackets = sentReports.filter((r) => r[0] === VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER);
      const keycodePackets = sentReports.filter((r) => r[0] === VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE);
      expect(macroSetPackets.length).toBeGreaterThanOrEqual(1);
      expect(keycodePackets.length).toBe(1);
      // MACRO_0 = 0x7700
      expect(keycodePackets[0]?.[4]).toBe(0x77);
      expect(keycodePackets[0]?.[5]).toBe(0x00);

      await pad.disconnect();
      expect(pad.getState().connectedMode).toBe("virtual");
    } finally {
      vi.stubGlobal("navigator", originalNavigator);
    }
  });

  it("updates deviceName and re-hydrates macros when switching WebHID from Device A to Device B", async () => {
    const devA = createMockHidDevice({ macroBuffer: new Uint8Array(32) });
    (devA.device as { productName?: string }).productName = "OwO Pad A";
    const devB = createMockHidDevice({ macroBuffer: new Uint8Array(32) });
    (devB.device as { productName?: string }).productName = "OwO Pad B";

    const requestDevice = vi
      .fn()
      .mockResolvedValueOnce([devA.device])
      .mockResolvedValueOnce([devB.device]);

    const originalNavigator = globalThis.navigator;
    vi.stubGlobal("navigator", {
      hid: {
        requestDevice,
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      },
    });
    try {
      const pad = new OwOPadController({ matrixPollIntervalMs: 0 });
      expect((await pad.connectWebHid()).ok).toBe(true);
      expect(pad.getState().deviceName).toBe("OwO Pad A");
      expect((await pad.applyMacroPreset(0, 0, 0, "yes")).ok).toBe(true);

      // Switch to Device B while Device A is still open.
      expect((await pad.connectWebHid()).ok).toBe(true);
      expect(pad.getState().deviceName).toBe("OwO Pad B");
      expect(devA.device.opened).toBe(false);
      expect(devB.device.opened).toBe(true);

      // Next macro write on Device B must hydrate from Device B (0x0D) first.
      expect((await pad.applyMacroPreset(0, 0, 1, "no")).ok).toBe(true);
      expect(
        devB.sentReports.some((r) => r[0] === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE),
      ).toBe(true);

      await pad.disconnect();
    } finally {
      vi.stubGlobal("navigator", originalNavigator);
    }
  });

  it("connects, reads/writes VIA reports, and surfaces approval-gated writes over mocked BrokerTransport", async () => {
    const calls: { endpoint: string; body: unknown }[] = [];
    const eepromBuffer = new Uint8Array(64);

    const mockCall: OwOControlCaller = async (endpoint, body) => {
      calls.push({ endpoint, body });
      if (endpoint === "/api/svc/hw-broker/vial.status") {
        return { connected: true, device_name: "OwO Pad (IOKit Broker)" };
      }
      if (endpoint === "/api/svc/hw-broker/vial.raw_hid") {
        const req = body as { report: number[] };
        const cmd = req.report[0];
        if (cmd === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE) {
          const reply = new Array<number>(32).fill(0);
          reply[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE;
          reply[1] = 0;
          reply[2] = eepromBuffer.length;
          return { response: reply };
        }
        if (cmd === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER) {
          const offset = ((req.report[1] ?? 0) << 8) | (req.report[2] ?? 0);
          const len = req.report[3] ?? 0;
          const reply = new Array<number>(32).fill(0);
          reply[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER;
          reply[1] = req.report[1] ?? 0;
          reply[2] = req.report[2] ?? 0;
          reply[3] = len;
          for (let i = 0; i < len; i += 1) {
            reply[4 + i] = eepromBuffer[offset + i] ?? 0;
          }
          return { response: reply };
        }
        if (cmd === VIA_CMD_EEPROM_RESET) {
          return {
            approval_required: true,
            approval_id: "apr-reset-1",
            message: "EEPROM reset requires human approval",
          };
        }
        return { response: req.report };
      }
      throw new Error(`Unexpected endpoint ${endpoint}`);
    };

    const transport = new BrokerTransport({ call: mockCall });
    const pad = new OwOPadController({ matrixPollIntervalMs: 0, transport });

    const connected = await pad.connect();
    expect(connected.ok).toBe(true);
    expect(pad.getState().connectedMode).toBe("broker");
    expect(pad.getState().deviceName).toBe("OwO Pad (IOKit Broker)");

    const applied = await pad.applyMacroPreset(0, 1, 2, "no_return");
    expect(applied.ok).toBe(true);
    expect(pad.getState().macros[2]).toBe("no\n");
    expect(calls.some((c) => c.endpoint === "/api/svc/hw-broker/vial.raw_hid")).toBe(true);

    const reset = await pad.resetDefaults();
    expect(reset.ok).toBe(false);
    if (!reset.ok) {
      expect(reset.message).toContain("approval");
    }

    await pad.disconnect();
    expect(pad.getState().connectedMode).toBe("virtual");
  });
});

describe("Four Vial macro-slot presets (yes / yes+Return / no / no+Return)", () => {
  it("exposes all four presets and encodes exact VIA ASCII + null-terminated bytes", () => {
    expect(OWO_PAD_MACRO_PRESETS.map((p) => p.id)).toEqual([
      "yes",
      "yes_return",
      "no",
      "no_return",
    ]);
    expect(findPadMacroPreset("unknown")).toBeNull();

    const expectedCases: readonly {
      readonly id: "yes" | "yes_return" | "no" | "no_return";
      readonly prefixBytes: readonly number[];
      readonly decodedText: string;
    }[] = [
      { id: "yes", prefixBytes: [0x79, 0x65, 0x73, 0x00], decodedText: "yes" },
      { id: "yes_return", prefixBytes: [0x79, 0x65, 0x73, 0x0a, 0x00], decodedText: "yes\n" },
      { id: "no", prefixBytes: [0x6e, 0x6f, 0x00], decodedText: "no" },
      { id: "no_return", prefixBytes: [0x6e, 0x6f, 0x0a, 0x00], decodedText: "no\n" },
    ];

    for (const testCase of expectedCases) {
      const encoded = buildPadMacroPresetBuffer(testCase.id, 0);
      expect(encoded.ok).toBe(true);
      if (!encoded.ok) continue;

      // Slot 0 starts at byte 0; remaining 15 empty slots are 15 zero terminators.
      expect(Array.from(encoded.bytes.subarray(0, testCase.prefixBytes.length))).toEqual(
        testCase.prefixBytes,
      );
      expect(encoded.bytes.length).toBe(testCase.prefixBytes.length + 15);
      expect(decodeViaMacroBuffer(encoded.bytes)[0]).toBe(testCase.decodedText);

      const packets = buildPadMacroPresetPackets(testCase.id, 0);
      expect(packets.ok).toBe(true);
      if (!packets.ok) continue;
      expect(packets.packets.length).toBe(1);
      const pkt = packets.packets[0]!;
      expect(pkt.length).toBe(32);
      expect(pkt[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER);
      expect(pkt[1]).toBe(0x00);
      expect(pkt[2]).toBe(0x00);
      expect(pkt[3]).toBe(encoded.bytes.length);
      expect(Array.from(pkt.subarray(4, 4 + testCase.prefixBytes.length))).toEqual(
        testCase.prefixBytes,
      );
    }
  });
});

describe("Helper Configure Keys & Setup config/RPC logic (menubar.swift parity)", () => {
  it("parses keypad profiles, validates hotkeys.json, and rejects duplicate/unknown bindings", () => {
    expect(parseKeypadProfile("wootingUwu")).toBe("wootingUwu");
    expect(parseKeypadProfile("owoPad")).toBe("owoPad");
    expect(parseKeypadProfile("custom")).toBe("custom");
    expect(parseKeypadProfile("unknown")).toBe("owoPad");
    expect(SELECTABLE_HOTKEY_NAMES[0]).toBe("F13");
    expect(SELECTABLE_HOTKEY_NAMES.length).toBe(20);

    expect(parseHotkeyConfig(null)).toEqual({ ok: true, value: DEFAULT_HOTKEY_CONFIG });
    expect(validateHotkeyConfig({ hop: "f13", macros: ["f16", "f17", "f18"] })).toEqual({
      ok: true,
      value: { hop: "F13", macros: ["F16", "F17", "F18"] },
    });

    const dup = validateHotkeyConfig({ hop: "F13", macros: ["F13", "F17", "F18"] });
    expect(dup.ok).toBe(false);
    if (!dup.ok) expect(dup.message).toContain("duplicate");

    const bad = validateHotkeyConfig({ hop: "F99", macros: ["F16", "F17", "F18"] });
    expect(bad.ok).toBe(false);
    if (!bad.ok) expect(bad.message).toContain("unsupported hotkey");

    expect(formatHotkeysJson({ hop: "F14", macros: ["F16", "F17", "F18"] })).toBe(
      '{\n  "hop": "F14",\n  "macros": ["F16", "F17", "F18"]\n}\n',
    );
  });

  it("parses, validates, formats actions.json entries and flags run/script for approval", () => {
    expect(BUILT_IN_ACTIONS[0]?.id).toBe("mux.focus_next_attention");

    const parsed = parseActionsEntries(
      JSON.stringify([
        { type: "yes" },
        { script: "examples/new-agent-session.sh" },
        { action: "mux.focus_next_attention" },
      ]),
    );
    expect(parsed.ok).toBe(true);
    if (!parsed.ok) return;
    expect(parsed.entries).toEqual([
      { kind: "type", text: "yes" },
      { kind: "script", text: "examples/new-agent-session.sh" },
      { kind: "action", text: "mux.focus_next_attention" },
    ]);
    expect(actionRequiresApproval(parsed.entries[0]!)).toBe(false);
    expect(actionRequiresApproval(parsed.entries[1]!)).toBe(true);
    expect(actionRequiresApproval(parsed.entries[2]!)).toBe(false);
    expect(actionRequiresApproval({ kind: "run", text: "open -a Terminal" })).toBe(true);

    expect(validateActionEntry({ kind: "script", text: "../evil.sh" }).ok).toBe(false);
    expect(validateActionEntry({ kind: "type", text: "hello\nworld" }).ok).toBe(false);
    expect(validateActionEntry({ kind: "type", text: "hello world" }).ok).toBe(true);

    const formatted = formatActionsJson(parsed.entries);
    expect(formatted).toContain('{"type": "yes"}');
    expect(formatted).toContain('{"script": "examples/new-agent-session.sh"}');
    expect(formatted).toContain('{"action": "mux.focus_next_attention"}');

    // Unknown entry shapes preserved verbatim as "odd"
    const withOdd = parseActionsEntries(JSON.stringify([{ unknown: 123 }]));
    expect(withOdd.ok).toBe(true);
    if (withOdd.ok) {
      expect(withOdd.entries[0]?.kind).toBe("odd");
      expect(withOdd.entries.length).toBe(3);
    }
  });

  it("resolves deep-link routes for keys, pad, and setup from pathname or hash", () => {
    expect(resolveHardwareStudioRoute("/hardware", "")).toBe("keys");
    expect(resolveHardwareStudioRoute("/hardware/setup", "")).toBe("setup");
    expect(resolveHardwareStudioRoute("/setup", "")).toBe("setup");
    expect(resolveHardwareStudioRoute("/hardware/pad", "")).toBe("pad");
    expect(resolveHardwareStudioRoute("/hardware", "#setup")).toBe("setup");
    expect(resolveHardwareStudioRoute("/hardware", "#pad")).toBe("pad");
    expect(resolveHardwareStudioRoute("/hardware", "#keys")).toBe("keys");
  });

  it("invokes /api/config and /api/svc/helper/* endpoints cleanly via injected OwOUI caller", async () => {
    const recorded: { endpoint: string; body: unknown; method?: string }[] = [];
    const client = createHardwareControlClient(async (endpoint, body, options) => {
      recorded.push({ endpoint, body, method: options?.method });
      return { ok: true };
    });

    await client.getConfig();
    await client.setConfig("hotkeys", "hotkeys", '{"hop":"F13","macros":["F16","F17","F18"]}');
    await client.getHelperStatus();
    await client.requestAccessibility();
    await client.askAutomation("com.googlecode.iterm2");
    await client.openSettingsPane("accessibility");
    await client.reloadHelperConfig();

    expect(recorded.map((r) => r.endpoint)).toEqual([
      "/api/config",
      "/api/config/set",
      "/api/svc/helper/status",
      "/api/svc/helper/permissions.request_accessibility",
      "/api/svc/helper/permissions.ask_automation",
      "/api/svc/helper/settings.open_pane",
      "/api/svc/helper/config.reload",
    ]);
  });
});

describe("Hardware Studio reproducible CSP-safe bundle build", () => {
  const webRoot = path.resolve(import.meta.dirname, "..");
  const distDir = path.join(webRoot, "dist-hardware-studio");

  it("builds a reproducible, strict-CSP Hardware Studio bundle with valid SHA-256 manifest", () => {
    execFileSync(process.execPath, [path.join(webRoot, "scripts", "build-hardware-studio.mjs")], {
      cwd: webRoot,
      stdio: "pipe",
    });

    const indexPath = path.join(distDir, "index.html");
    const manifestPath = path.join(distDir, "bundle-manifest.json");
    expect(existsSync(indexPath)).toBe(true);
    expect(existsSync(manifestPath)).toBe(true);

    const html = readFileSync(indexPath, "utf8");
    // Strict CSP: zero inline scripts, zero inline styles, zero style="..." attributes
    expect(html).not.toMatch(/<script(?![^>]*\bsrc=)[^>]*>/i);
    expect(html).not.toMatch(/<style\b/i);
    expect(html).not.toMatch(/\sstyle=/i);
    expect(html).toContain("connect-src 'self'");
    expect(html).toContain("script-src 'self'");
    expect(html).toContain("style-src 'self'");
    expect(html).toContain('meta name="owo-token"');
    expect(html).toContain('href="./assets/product-icons/svg/owo-studio.svg"');
    expect(html).toContain('src="./assets/product-icons/svg/owo-studio.svg"');

    const manifest = JSON.parse(readFileSync(manifestPath, "utf8")) as {
      schemaVersion: number;
      surface: string;
      version: string;
      entry: string;
      routes: string[];
      files: Record<string, { sha256: string; bytes: number }>;
    };
    expect(manifest.schemaVersion).toBe(1);
    expect(manifest.surface).toBe("hardware");
    expect(manifest.entry).toBe("index.html");
    expect(manifest.routes).toContain("setup");
    expect(Object.keys(manifest.files).length).toBeGreaterThanOrEqual(5);
    expect(manifest.files["assets/product-icons/svg/owo-studio.svg"]).toBeDefined();

    for (const [relPath, meta] of Object.entries(manifest.files)) {
      const fullPath = path.join(distDir, relPath);
      expect(existsSync(fullPath), `Manifest file missing: ${relPath}`).toBe(true);
      const data = readFileSync(fullPath);
      const digest = createHash("sha256").update(data).digest("hex");
      expect(digest).toBe(meta.sha256);
      expect(data.length).toBe(meta.bytes);
    }

    // Reproducibility: a second build produces a byte-for-byte identical manifest.
    const firstManifestText = readFileSync(manifestPath, "utf8");
    execFileSync(process.execPath, [path.join(webRoot, "scripts", "build-hardware-studio.mjs")], {
      cwd: webRoot,
      stdio: "pipe",
    });
    const secondManifestText = readFileSync(manifestPath, "utf8");
    expect(secondManifestText).toBe(firstManifestText);
  });
});

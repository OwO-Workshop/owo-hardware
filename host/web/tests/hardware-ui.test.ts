import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import {
  BrokerTransport,
  HardwareControlError,
  OWO_PAD_MACRO_PRESETS,
  OwOPadController,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER,
  VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE,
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
  createHardwareControlClient,
  resolveHardwareUiRoute,
} from "../src/hardware-ui/control-client.js";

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
        call: async () => ({ ok: true, protocol_version: 9 }),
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

      expect((await pad.connectWebHid()).ok).toBe(true);
      expect(pad.getState().deviceName).toBe("OwO Pad B");
      expect(devA.device.opened).toBe(false);
      expect(devB.device.opened).toBe(true);

      expect((await pad.applyMacroPreset(0, 0, 1, "no")).ok).toBe(true);
      expect(
        devB.sentReports.some((r) => r[0] === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE),
      ).toBe(true);

      await pad.disconnect();
    } finally {
      vi.stubGlobal("navigator", originalNavigator);
    }
  });

  it("speaks canonical /api/svc/hardware/vial_* endpoints and Pillar 5 approval_token retry over BrokerTransport", async () => {
    const calls: { endpoint: string; body: unknown }[] = [];
    const eepromBuffer = new Array<number>(64).fill(0);

    const mockCall: OwOControlCaller = async (endpoint, body) => {
      calls.push({ endpoint, body });
      const rec = (body ?? {}) as Record<string, unknown>;
      if (endpoint === "/api/svc/hardware/vial_get_protocol_version") {
        return {
          ok: true,
          protocol_version: 9,
          device: { product_name: "OwO Pad (IOKit Broker)" },
        };
      }
      if (endpoint === "/api/svc/hardware/vial_get_layer_count") {
        return { ok: true, layer_count: 4 };
      }
      if (endpoint === "/api/svc/hardware/vial_get_keymap") {
        return { ok: true, layer: rec.layer, row: rec.row, col: rec.col, keycode: 0x0004 };
      }
      if (endpoint === "/api/svc/hardware/vial_get_macro_buffer") {
        return {
          ok: true,
          buffer_size: eepromBuffer.length,
          offset: rec.offset ?? 0,
          data: eepromBuffer,
        };
      }
      if (endpoint === "/api/svc/hardware/vial_set_macro_buffer") {
        if (!rec.approval_token) {
          return {
            ok: false,
            error: {
              code: "APPROVAL_REQUIRED",
              message: "Vial macro write requires approval",
              approval_id: "apr_0123456789abcdef",
              data: { ui_surface: "approve", expires_at_secs: 600, high_risk: false },
            },
          };
        }
        return { ok: true, offset: rec.offset ?? 0, bytes_written: (rec.data as number[]).length };
      }
      if (endpoint === "/api/svc/hardware/vial_set_keymap") {
        if (!rec.approval_token) {
          return {
            ok: false,
            approval_required: true,
            approval_id: "apr_fedcba9876543210",
            message: "Vial keymap write requires approval",
          };
        }
        return { ok: true, layer: rec.layer, row: rec.row, col: rec.col, keycode: rec.keycode };
      }
      if (endpoint === "/api/svc/hardware/vial_reset_eeprom") {
        expect(rec.confirm).toBe("RESET_EEPROM");
        if (!rec.approval_token) {
          return {
            ok: false,
            error: {
              code: "APPROVAL_REQUIRED",
              message: "EEPROM reset requires human approval",
              approval_id: "apr_aabbccddeeff0011",
              data: { ui_surface: "approve", expires_at_secs: 600, high_risk: false },
            },
          };
        }
        return { ok: true, eeprom_reset: true };
      }
      throw new Error(`Unexpected endpoint ${endpoint}`);
    };

    const approvalPrompts: string[] = [];
    const transport = new BrokerTransport({
      call: mockCall,
      onApproval: async (prompt) => {
        approvalPrompts.push(prompt.title);
        return true;
      },
    });
    const pad = new OwOPadController({ matrixPollIntervalMs: 0, transport });

    const connected = await pad.connect();
    expect(connected.ok).toBe(true);
    expect(pad.getState().connectedMode).toBe("broker");
    expect(pad.getState().deviceName).toBe("OwO Pad (IOKit Broker)");

    const keymap = await transport.getKeymap({ layer: 0, row: 0, col: 0 });
    expect(keymap.keycode).toBe(0x0004);

    const applied = await pad.applyMacroPreset(0, 1, 2, "no_return");
    expect(applied.ok).toBe(true);
    expect(pad.getState().macros[2]).toBe("no\n");

    const reset = await pad.resetDefaults();
    expect(reset.ok).toBe(true);

    // Every call went to /api/svc/hardware/vial_* (zero /api/svc/hw-broker/*)
    expect(calls.every((c) => c.endpoint.startsWith("/api/svc/hardware/vial_"))).toBe(true);
    expect(calls.some((c) => c.endpoint === "/api/svc/hardware/vial_get_protocol_version")).toBe(true);
    expect(calls.some((c) => c.endpoint === "/api/svc/hardware/vial_get_layer_count")).toBe(true);
    expect(calls.some((c) => c.endpoint === "/api/svc/hardware/vial_get_keymap")).toBe(true);
    expect(calls.some((c) => c.endpoint === "/api/svc/hardware/vial_get_macro_buffer")).toBe(true);
    expect(
      calls.some(
        (c) =>
          c.endpoint === "/api/svc/hardware/vial_set_macro_buffer" &&
          (c.body as Record<string, unknown>).approval_token === "apr_0123456789abcdef",
      ),
    ).toBe(true);
    expect(
      calls.some(
        (c) =>
          c.endpoint === "/api/svc/hardware/vial_set_keymap" &&
          (c.body as Record<string, unknown>).approval_token === "apr_fedcba9876543210",
      ),
    ).toBe(true);
    expect(
      calls.some(
        (c) =>
          c.endpoint === "/api/svc/hardware/vial_reset_eeprom" &&
          (c.body as Record<string, unknown>).confirm === "RESET_EEPROM" &&
          (c.body as Record<string, unknown>).approval_token === "apr_aabbccddeeff0011",
      ),
    ).toBe(true);
    expect(approvalPrompts.length).toBe(3);

    await pad.disconnect();
    expect(pad.getState().connectedMode).toBe("virtual");
  });

  it("fails closed without retrying when Vial EEPROM reset receives POLICY_DENIED or user denies approval", async () => {
    const policyCalls: string[] = [];
    const policyTransport = new BrokerTransport({
      call: async (endpoint) => {
        policyCalls.push(endpoint);
        if (endpoint === "/api/svc/hardware/vial_get_protocol_version") {
          return { ok: true, protocol_version: 9 };
        }
        if (endpoint === "/api/svc/hardware/vial_get_layer_count") {
          return { ok: true, layer_count: 4 };
        }
        return {
          ok: false,
          error: {
            code: "POLICY_DENIED",
            message: "hardware service disabled by mcp-policy.toml",
          },
        };
      },
      onApproval: async () => true,
    });
    const pad = new OwOPadController({ matrixPollIntervalMs: 0, transport: policyTransport });
    expect((await pad.connect()).ok).toBe(true);
    const resetRes = await pad.resetDefaults();
    expect(resetRes.ok).toBe(false);
    if (!resetRes.ok) {
      expect(resetRes.message).toMatch(/POLICY_DENIED/i);
      expect(resetRes.message).toMatch(/mcp-policy\.toml/i);
    }
    expect(policyCalls.filter((e) => e === "/api/svc/hardware/vial_reset_eeprom").length).toBe(1);

    const denyCalls: string[] = [];
    const denyTransport = new BrokerTransport({
      call: async (endpoint) => {
        denyCalls.push(endpoint);
        if (endpoint === "/api/svc/hardware/vial_get_protocol_version") {
          return { ok: true, protocol_version: 9 };
        }
        if (endpoint === "/api/svc/hardware/vial_get_layer_count") {
          return { ok: true, layer_count: 4 };
        }
        return {
          ok: false,
          error: {
            code: "APPROVAL_REQUIRED",
            message: "Approval required",
            approval_id: "apr_1111222233334444",
            data: { ui_surface: "approve", high_risk: false },
          },
        };
      },
      onApproval: async () => false,
    });
    const denyPad = new OwOPadController({ matrixPollIntervalMs: 0, transport: denyTransport });
    expect((await denyPad.connect()).ok).toBe(true);
    const deniedRes = await denyPad.resetDefaults();
    expect(deniedRes.ok).toBe(false);
    if (!deniedRes.ok) {
      expect(deniedRes.message).toMatch(/denied/i);
    }
    expect(denyCalls.filter((e) => e === "/api/svc/hardware/vial_reset_eeprom").length).toBe(1);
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

describe("owo ui hardware route resolution & canonical /api/svc/hardware/* RPC client", () => {
  it("resolves deep-link routes strictly for terminal and pad (no retired helper/setup routes)", () => {
    expect(resolveHardwareUiRoute("/hardware", "")).toBe("terminal");
    expect(resolveHardwareUiRoute("/hardware/terminal", "")).toBe("terminal");
    expect(resolveHardwareUiRoute("/hardware/pad", "")).toBe("pad");
    expect(resolveHardwareUiRoute("/hardware", "#pad")).toBe("pad");
    expect(resolveHardwareUiRoute("/hardware", "#terminal")).toBe("terminal");
    expect(resolveHardwareUiRoute("/hardware/setup", "")).toBe("terminal");
    expect(resolveHardwareUiRoute("/hardware", "#keys")).toBe("terminal");
  });

  it("invokes canonical /api/svc/hardware/* endpoints with exact owo-hw-broker safe_hardware_tools() schemas", async () => {
    const recorded: { endpoint: string; body: unknown; method?: string }[] = [];
    const sha256 = "a".repeat(64);
    const client = createHardwareControlClient(async (endpoint, body, options) => {
      recorded.push({ endpoint, body, method: options?.method });
      if (endpoint === "/api/svc/hardware/get_terminal_status") {
        return {
          connected: true,
          port: "/dev/cu.usbmodem101",
          firmware_version: "0.1.0",
          active_avatar: "idle",
          pad_docked: true,
        };
      }
      return { ok: true };
    });

    await client.getConfig();
    const status = await client.getTerminalStatus();
    expect(status).toEqual({
      connected: true,
      port: "/dev/cu.usbmodem101",
      firmwareVersion: "0.1.0",
      activeAvatar: "idle",
      padDocked: true,
    });
    await client.setAvatarState("working", "Building");
    await client.setAmbientRgb({ mode: "solid", color: "#7C5CFF", brightness: 70, speed: 45 });
    await client.playFoley("click_confirm", 80);
    await client.showStatusCard({
      title: "Build #42",
      lines: ["All checks green"],
      progress: 85,
      accent: "#22C55E",
      monoSnippet: "npm run ci",
    });
    await client.clearCard();
    await client.requestFirmwareFlash({ firmwareSha256: sha256, port: "/dev/cu.usbmodem101" });
    await client.requestFactoryWipe();

    expect(recorded.map((r) => r.endpoint)).toEqual([
      "/api/config",
      "/api/svc/hardware/get_terminal_status",
      "/api/svc/hardware/set_avatar_state",
      "/api/svc/hardware/set_ambient_rgb",
      "/api/svc/hardware/play_foley",
      "/api/svc/hardware/show_status_card",
      "/api/svc/hardware/clear_card",
      "/api/svc/hardware/espflash",
      "/api/svc/hardware/system_factory_wipe",
    ]);

    expect(recorded[2]?.body).toEqual({ state: "working", subtitle: "Building" });
    expect(recorded[3]?.body).toEqual({ mode: "solid", color: "#7C5CFF", brightness: 70, speed: 45 });
    expect(recorded[4]?.body).toEqual({ clip_id: "click_confirm", volume: 80 });
    expect(recorded[5]?.body).toEqual({
      title: "Build #42",
      lines: ["All checks green"],
      progress: 85,
      accent: "#22C55E",
      mono_snippet: "npm run ci",
    });
    expect(recorded[6]?.body).toEqual({});
    expect(recorded[7]?.body).toEqual({
      confirm: "ESPFLASH",
      firmware_sha256: sha256,
      port: "/dev/cu.usbmodem101",
    });
    expect(recorded[8]?.body).toEqual({ confirm: "FACTORY_WIPE" });
  });

  it("handles Pillar 5 APPROVAL_REQUIRED -> single-use approval_token retry for espflash and system_factory_wipe", async () => {
    const calls: { endpoint: string; body: Record<string, unknown> }[] = [];
    const seenPrompts: { title: string; danger?: boolean }[] = [];

    const client = createHardwareControlClient(
      async (endpoint, body) => {
        const payload = (body ?? {}) as Record<string, unknown>;
        calls.push({ endpoint, body: payload });
        if (endpoint === "/api/svc/hardware/espflash" && !payload.approval_token) {
          return {
            ok: false,
            error: {
              code: "APPROVAL_REQUIRED",
              message: "espflash requires high-risk Micro-Approval Card",
              approval_id: "apr_0011223344556677",
              data: { ui_surface: "approve", expires_at_secs: 600, high_risk: true },
            },
          };
        }
        if (endpoint === "/api/svc/hardware/system_factory_wipe" && !payload.approval_token) {
          return {
            ok: false,
            status: "prompt_user_required",
            approval_required: true,
            approval: {
              id: "apr_8899aabbccddeeff",
              high_risk: true,
              danger: true,
              expires_at_secs: 600,
            },
          };
        }
        return { ok: true, executed: true };
      },
      {
        onApproval: async (prompt) => {
          seenPrompts.push({ title: prompt.title, danger: prompt.danger });
          return true;
        },
      },
    );

    const flashSha = "b".repeat(64);
    const flashRes = await client.requestFirmwareFlash({ firmwareSha256: flashSha });
    expect(flashRes.executed).toBe(true);

    const wipeRes = await client.requestFactoryWipe();
    expect(wipeRes.executed).toBe(true);

    expect(seenPrompts.length).toBe(2);
    expect(seenPrompts[0]?.danger).toBe(true);
    expect(seenPrompts[1]?.danger).toBe(true);
    expect(calls[0]?.body).toEqual({ confirm: "ESPFLASH", firmware_sha256: flashSha });
    expect(calls[1]?.body).toEqual({
      confirm: "ESPFLASH",
      firmware_sha256: flashSha,
      approval_token: "apr_0011223344556677",
    });
    expect(calls[2]?.body).toEqual({ confirm: "FACTORY_WIPE" });
    expect(calls[3]?.body).toEqual({
      confirm: "FACTORY_WIPE",
      approval_token: "apr_8899aabbccddeeff",
    });
  });

  it("fails closed with plain-English recovery guidance on POLICY_DENIED, SECRET_REJECTED, and UNAUTHORIZED without retrying", async () => {
    const cases: readonly {
      readonly code: "POLICY_DENIED" | "SECRET_REJECTED" | "UNAUTHORIZED";
      readonly match: RegExp;
    }[] = [
      { code: "POLICY_DENIED", match: /mcp-policy\.toml/i },
      { code: "SECRET_REJECTED", match: /RULE-036/i },
      { code: "UNAUTHORIZED", match: /owo ui hardware/i },
    ];

    for (const testCase of cases) {
      let callCount = 0;
      const client = createHardwareControlClient(async () => {
        callCount += 1;
        return {
          ok: false,
          error: {
            code: testCase.code,
            message: `Denied: ${testCase.code}`,
          },
        };
      });

      let caught: unknown = null;
      try {
        await client.requestFactoryWipe();
      } catch (err) {
        caught = err;
      }
      expect(callCount).toBe(1);
      expect(caught).toBeInstanceOf(HardwareControlError);
      const hwErr = caught as HardwareControlError;
      expect(hwErr.code).toBe(testCase.code);
      expect(hwErr.message).toMatch(testCase.match);
    }
  });
});

describe("owo ui hardware reproducible CSP-safe bundle build", () => {
  const webRoot = path.resolve(import.meta.dirname, "..");
  const distDir = path.join(webRoot, "dist-owo-ui-hardware");

  it("builds a reproducible, strict-CSP owo ui hardware bundle with zero /api/svc/hw-broker/ or hardware-studio remnants", () => {
    execFileSync(process.execPath, [path.join(webRoot, "scripts", "build-hardware-ui.mjs")], {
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
    expect(html).toContain('href="./assets/product-icons/svg/owo-terminal.svg"');
    expect(html).toContain('src="./assets/product-icons/svg/owo-terminal.svg"');

    // Regression: retired OwO Studio / OwO Helper / hw-broker / hardware-studio scope must not appear in the bundle
    expect(html).not.toMatch(/OwO Studio|OwO Helper|\/api\/svc\/helper\/|\/api\/svc\/hw-broker\/|hardware-studio|actions\.json|hotkeys\.json/i);

    const jsBundlePath = path.join(distDir, "assets", "hardware-ui.js");
    expect(existsSync(jsBundlePath)).toBe(true);
    const jsBundle = readFileSync(jsBundlePath, "utf8");
    expect(jsBundle).not.toContain("/api/svc/hw-broker/");
    expect(jsBundle).not.toContain("hardware-studio");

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
    expect(manifest.routes).toEqual(["", "terminal", "pad"]);
    expect(Object.keys(manifest.files).length).toBeGreaterThanOrEqual(5);
    expect(manifest.files["assets/hardware-ui.js"]).toBeDefined();
    expect(manifest.files["assets/product-icons/svg/owo-terminal.svg"]).toBeDefined();
    expect(manifest.files["assets/product-icons/svg/owo-studio.svg"]).toBeUndefined();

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
    execFileSync(process.execPath, [path.join(webRoot, "scripts", "build-hardware-ui.mjs")], {
      cwd: webRoot,
      stdio: "pipe",
    });
    const secondManifestText = readFileSync(manifestPath, "utf8");
    expect(secondManifestText).toBe(firstManifestText);
  });
});

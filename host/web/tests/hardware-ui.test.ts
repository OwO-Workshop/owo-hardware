import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import {
  BrokerTransport,
  HardwareControlError,
  OWO_CTL_MIN_PROTOCOL_SEMVER,
  OWO_CTL_PROTOCOL_SEMVER,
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
  invokeHardwareTool,
  negotiateOwoCtlSemver,
  type BrowserHidDeviceLike,
  type OwOControlCaller,
} from "../src/core.js";
import {
  createHardwareControlClient,
  resolveHardwareUiRoute,
} from "../src/hardware-ui/control-client.js";
import {
  extractThemePresetFromPayload,
  startHardwareThemeSync,
  type ThemeBroadcastChannelLike,
} from "../src/hardware-ui/theme-sync.js";
import {
  startHardwareStateWatch,
  type HardwareLiveStateView,
} from "../src/hardware-ui/state-watch.js";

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

  it("unblocks VIA VialRGB (0x07/0x08) and switch matrix (0x02/0x03) over BrokerTransport for Pad RGB sync and live matrix polling", async () => {
    const calls: Array<{ endpoint: string; body: Record<string, unknown> }> = [];
    const mockCall: OwOControlCaller = async (endpoint, body) => {
      const payload = (body ?? {}) as Record<string, unknown>;
      calls.push({ endpoint, body: payload });
      if (endpoint === "/api/svc/hardware/vial_get_protocol_version") {
        return { ok: true, protocol_version: 9, device: { product_name: "OwO Pad (Broker)" } };
      }
      if (endpoint === "/api/svc/hardware/vial_get_layer_count") {
        return { ok: true, layer_count: 4 };
      }
      if (endpoint === "/api/svc/hardware/vial_get_macro_buffer") {
        return { ok: true, buffer_size: 16, offset: 0, data: new Array(16).fill(0) };
      }
      if (endpoint === "/api/svc/hardware/vial_set_lighting_value") {
        return { ok: true, subcmd: payload.subcmd };
      }
      if (endpoint === "/api/svc/hardware/vial_get_lighting_value") {
        return { ok: true, effect_id: 2, speed: 128, hue: 175, sat: 255, val: 60 };
      }
      if (endpoint === "/api/svc/hardware/vial_get_switch_matrix") {
        return { ok: true, mask: 0x05 };
      }
      if (endpoint === "/api/svc/hardware/vial_get_keyboard_value") {
        return { ok: true, data: [0x12, 0x34] };
      }
      throw new Error(`Unexpected endpoint ${endpoint}`);
    };

    const transport = new BrokerTransport({ call: mockCall });
    const pad = new OwOPadController({ matrixPollIntervalMs: 15, transport });
    const connected = await pad.connect();
    expect(connected.ok).toBe(true);

    // Automatic live matrix polling over BrokerTransport (0x02 / 0x03) updates pressedKeys without manual poll
    await vi.waitFor(() => {
      expect(pad.getState().pressedKeys).toEqual([true, false, true]);
    }, { timeout: 500 });
    expect(calls.some((c) => c.endpoint === "/api/svc/hardware/vial_get_switch_matrix")).toBe(true);

    // 0x07 VIA_CMD_LIGHTING_SET_VALUE via syncRgbFromTerminal
    const syncRes = await pad.syncRgbFromTerminal({
      mode: "solid",
      color: "#7C5CFF",
      brightness: 100,
      speed: 50,
    });
    expect(syncRes.ok).toBe(true);
    const lightingSetCall = calls.find((c) => c.endpoint === "/api/svc/hardware/vial_set_lighting_value");
    expect(lightingSetCall).toBeDefined();
    expect(lightingSetCall?.body.subcmd).toBe(0x41);
    expect(Number(lightingSetCall?.body.val)).toBeLessThanOrEqual(85);

    // 0x08 VIA_CMD_LIGHTING_GET_VALUE round-trip
    const getLightingReq = new Uint8Array(new ArrayBuffer(32));
    getLightingReq[0] = 0x08;
    getLightingReq[1] = 0x41;
    const getLightingResp = await transport.transactReport(
      getLightingReq,
      (view) => view.getUint8(0) === 0x08 && view.getUint8(1) === 0x41,
      500,
    );
    expect(getLightingResp.getUint8(2)).toBe(2);
    expect(getLightingResp.getUint8(4)).toBe(128);
    expect(getLightingResp.getUint8(7)).toBe(60);

    // 0x02 generic value_id routes to vial_get_keyboard_value
    const kbValReq = new Uint8Array(new ArrayBuffer(32));
    kbValReq[0] = 0x02;
    kbValReq[1] = 0x01;
    const kbValResp = await transport.transactReport(
      kbValReq,
      (view) => view.getUint8(0) === 0x02 && view.getUint8(1) === 0x01,
      500,
    );
    expect(kbValResp.getUint8(2)).toBe(0x12);
    expect(kbValResp.getUint8(3)).toBe(0x34);

    await pad.disconnect();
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
  it("resolves deep-link routes strictly for terminal, pad, firmware, and viewer (including query hashes)", () => {
    expect(resolveHardwareUiRoute("/hardware", "")).toBe("terminal");
    expect(resolveHardwareUiRoute("/hardware/terminal", "")).toBe("terminal");
    expect(resolveHardwareUiRoute("/hardware/pad", "")).toBe("pad");
    expect(resolveHardwareUiRoute("/hardware/firmware", "")).toBe("firmware");
    expect(resolveHardwareUiRoute("/hardware/viewer", "")).toBe("viewer");
    expect(resolveHardwareUiRoute("/hardware", "#pad")).toBe("pad");
    expect(resolveHardwareUiRoute("/hardware", "#terminal")).toBe("terminal");
    expect(resolveHardwareUiRoute("/hardware", "#firmware")).toBe("firmware");
    expect(resolveHardwareUiRoute("/hardware", "#viewer")).toBe("viewer");
    expect(
      resolveHardwareUiRoute("/hardware", "#viewer?mode=3d&blowout=full_blowout&preset=hero"),
    ).toBe("viewer");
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
      protocolVersion: string;
      minProtocolVersion: string;
      entry: string;
      routes: string[];
      files: Record<string, { sha256: string; bytes: number }>;
    };
    expect(manifest.schemaVersion).toBe(1);
    expect(manifest.surface).toBe("hardware");
    expect(manifest.protocolVersion).toBe("2.0.0");
    expect(manifest.minProtocolVersion).toBe("2.0.0");
    expect(manifest.entry).toBe("index.html");
    expect(manifest.routes).toEqual(["", "terminal", "pad", "firmware", "viewer"]);
    expect(Object.keys(manifest.files).length).toBeGreaterThanOrEqual(20);
    expect(Object.keys(manifest.files).length).toBeLessThanOrEqual(256);
    expect(manifest.files["assets/hardware-ui.js"]).toBeDefined();
    expect(manifest.files["assets/product-icons/svg/owo-terminal.svg"]).toBeDefined();
    expect(manifest.files["assets/product-icons/svg/owo-studio.svg"]).toBeUndefined();
    expect(manifest.files["share/owo/components/hardware.json"]).toBeDefined();
    expect(manifest.files["share/owo/components/schemas/v1/hardware.schema.json"]).toBeDefined();
    expect(manifest.files["assets/viewer/models/models-manifest.json"]).toBeDefined();
    expect(manifest.files["assets/viewer/models/blowout-offsets.json"]).toBeDefined();
    expect(manifest.files["assets/viewer/models/OwO-Docked-System-Assembly.glb"]).toBeDefined();
    expect(manifest.files["assets/viewer/schematics/schematics-manifest.json"]).toBeDefined();
    expect(
      manifest.files["assets/viewer/schematics/terminal/sheet-1-power-usb-hub.svg"],
    ).toBeDefined();
    expect(
      manifest.files["assets/viewer/schematics/pad/sheet-1-power-usb-pogo.svg"],
    ).toBeDefined();

    // Zero localStorage access in the owo ui hardware bundle JS assets.
    expect(jsBundle).not.toMatch(/\blocalStorage\b/);
    for (const relPath of Object.keys(manifest.files)) {
      if (relPath.startsWith("assets/") && relPath.endsWith(".js")) {
        const chunkText = readFileSync(path.join(distDir, relPath), "utf8");
        expect(chunkText, `${relPath} must not access localStorage`).not.toMatch(/\blocalStorage\b/);
      }
    }

    let totalBundleBytes = 0;
    for (const [relPath, meta] of Object.entries(manifest.files)) {
      const fullPath = path.join(distDir, relPath);
      expect(existsSync(fullPath), `Manifest file missing: ${relPath}`).toBe(true);
      const data = readFileSync(fullPath);
      const digest = createHash("sha256").update(data).digest("hex");
      expect(digest).toBe(meta.sha256);
      expect(data.length).toBe(meta.bytes);
      expect(meta.bytes, `${relPath} exceeds 4 MiB cap`).toBeLessThanOrEqual(4 * 1024 * 1024);
      totalBundleBytes += meta.bytes;
    }
    expect(totalBundleBytes).toBeLessThanOrEqual(16 * 1024 * 1024);

    // Reproducibility: a second build produces a byte-for-byte identical manifest.
    const firstManifestText = readFileSync(manifestPath, "utf8");
    execFileSync(process.execPath, [path.join(webRoot, "scripts", "build-hardware-ui.mjs")], {
      cwd: webRoot,
      stdio: "pipe",
    });
    const secondManifestText = readFileSync(manifestPath, "utf8");
    expect(secondManifestText).toBe(firstManifestText);
  });

  it("fails closed when bundle budgets exceed ui_hardware_bundle.rs limits (>256 files, >4 MiB/file, >16 MiB total)", async () => {
    const {
      assertHardwareBundleBudgets,
      HARDWARE_BUNDLE_MAX_FILES,
      HARDWARE_BUNDLE_MAX_FILE_BYTES,
      HARDWARE_BUNDLE_MAX_TOTAL_BYTES,
    } = await import("../scripts/stage-viewer-assets.mjs");

    const tooMany: Record<string, { sha256: string; bytes: number }> = {};
    for (let i = 0; i <= HARDWARE_BUNDLE_MAX_FILES; i += 1) {
      tooMany[`f${i}.txt`] = { sha256: "0".repeat(64), bytes: 1 };
    }
    expect(() => assertHardwareBundleBudgets(tooMany)).toThrow(/exceeds.*limit/i);

    expect(() =>
      assertHardwareBundleBudgets({
        "huge.glb": { sha256: "0".repeat(64), bytes: HARDWARE_BUNDLE_MAX_FILE_BYTES + 1 },
      }),
    ).toThrow(/per-file limit/i);

    const tooBigTotal: Record<string, { sha256: string; bytes: number }> = {};
    for (let i = 0; i < 5; i += 1) {
      tooBigTotal[`part${i}.glb`] = {
        sha256: "0".repeat(64),
        bytes: Math.ceil(HARDWARE_BUNDLE_MAX_TOTAL_BYTES / 4),
      };
    }
    expect(() => assertHardwareBundleBudgets(tooBigTotal)).toThrow(/total limit/i);
  });
});

interface JsonSchemaObject {
  readonly required?: readonly string[];
  readonly additionalProperties?: boolean;
  readonly properties?: Readonly<Record<string, JsonSchemaProperty>>;
  readonly $defs?: Readonly<Record<string, JsonSchemaObject & JsonSchemaProperty>>;
}

interface JsonSchemaProperty {
  readonly $ref?: string;
  readonly const?: unknown;
  readonly type?: string;
  readonly enum?: readonly unknown[];
  readonly pattern?: string;
  readonly minLength?: number;
  readonly maxLength?: number;
  readonly not?: { readonly pattern?: string };
}

function validateAgainstComponentSchema(
  value: Record<string, unknown>,
  schemaNode: JsonSchemaObject,
  defs: Readonly<Record<string, JsonSchemaObject & JsonSchemaProperty>>,
  jsonPath: string = "$",
): void {
  const allowedProps = schemaNode.properties ?? {};
  for (const reqKey of schemaNode.required ?? []) {
    expect(value, `${jsonPath} missing required key "${reqKey}"`).toHaveProperty(reqKey);
  }
  if (schemaNode.additionalProperties === false) {
    for (const key of Object.keys(value)) {
      expect(
        Object.prototype.hasOwnProperty.call(allowedProps, key),
        `${jsonPath}.${key} is not allowed by component-manifest.schema.json`,
      ).toBe(true);
    }
  }
  for (const [key, propVal] of Object.entries(value)) {
    let spec = allowedProps[key];
    if (!spec) continue;
    if (spec.$ref?.startsWith("#/$defs/")) {
      const defName = spec.$ref.slice("#/$defs/".length);
      spec = defs[defName];
    }
    expect(spec, `unresolved schema spec for ${jsonPath}.${key}`).toBeDefined();
    if (!spec) continue;

    if (spec.const !== undefined) {
      expect(propVal, `${jsonPath}.${key} const mismatch`).toBe(spec.const);
    }
    if (spec.enum) {
      expect(spec.enum, `${jsonPath}.${key} enum mismatch`).toContain(propVal);
    }
    if (spec.type === "string") {
      expect(typeof propVal, `${jsonPath}.${key} must be string`).toBe("string");
      const str = propVal as string;
      if (spec.minLength !== undefined) expect(str.length).toBeGreaterThanOrEqual(spec.minLength);
      if (spec.maxLength !== undefined) expect(str.length).toBeLessThanOrEqual(spec.maxLength);
      if (spec.pattern) expect(str).toMatch(new RegExp(spec.pattern));
      if (spec.not?.pattern) expect(str).not.toMatch(new RegExp(spec.not.pattern));
    } else if (spec.type === "boolean") {
      expect(typeof propVal, `${jsonPath}.${key} must be boolean`).toBe("boolean");
    } else if (spec.type === "object") {
      expect(
        typeof propVal === "object" && propVal !== null && !Array.isArray(propVal),
        `${jsonPath}.${key} must be object`,
      ).toBe(true);
      validateAgainstComponentSchema(
        propVal as Record<string, unknown>,
        spec as JsonSchemaObject,
        defs,
        `${jsonPath}.${key}`,
      );
    }
  }
}

describe("share/owo/components/hardware.json drop-in component manifest", () => {
  const webRoot = path.resolve(import.meta.dirname, "..");
  const repoRoot = path.resolve(webRoot, "..", "..");
  const manifestPath = path.join(repoRoot, "share", "owo", "components", "hardware.json");
  const schemaPath = path.join(repoRoot, ".owo-spec", "schemas", "v1", "component-manifest.schema.json");
  const uninstallPath = path.join(repoRoot, "scripts", "uninstall.sh");

  it("conforms strictly to .owo-spec/schemas/v1/component-manifest.schema.json and declares zero standalone Mac CLI/MCP entry points", () => {
    expect(existsSync(manifestPath)).toBe(true);
    expect(existsSync(schemaPath)).toBe(true);

    const schema = JSON.parse(readFileSync(schemaPath, "utf8")) as JsonSchemaObject;
    const manifest = JSON.parse(readFileSync(manifestPath, "utf8")) as Record<string, unknown>;

    validateAgainstComponentSchema(manifest, schema, schema.$defs ?? {});

    expect(manifest.schema_version).toBe(1);
    expect(manifest.protocol_version).toBe("2.0.0");
    expect(manifest.min_protocol_version).toBe("2.0.0");
    expect(manifest.service_id).toBe("hardware");
    expect(manifest.direct_socket).toBe("~/Library/Application Support/owo/hardware/broker.sock");
    expect(manifest.config_file).toBe("hardware.toml");
    expect(manifest.config_schema_path).toBe("schemas/v1/hardware.schema.json");
    expect(manifest.default_policy_tier).toBe("allow");
    expect(existsSync(path.join(repoRoot, ".owo-spec", String(manifest.config_schema_path)))).toBe(true);

    // Off-$PATH libexec broker only (zero standalone $PATH CLI or standalone MCP binary on Mac)
    // and portable prefix-relative paths (works across both ~/.local and Homebrew installs).
    expect(String(manifest.binary_path)).toBe("libexec/owo-hw-broker");
    expect(String(manifest.binary_path)).not.toMatch(/^\/|\/opt\/homebrew|\/usr\/local|\/bin\/|owo-terminal-mcp/);

    const uiSurface = manifest.ui_surface as Record<string, unknown>;
    expect(uiSurface.surface).toBe("hardware");
    expect(String(uiSurface.bundle_dir)).toBe("share/owo/ui/hardware");
    expect(String(uiSurface.bundle_dir)).not.toMatch(/^\/|\/opt\/homebrew|\/usr\/local|\.\./);

    // Purge metadata matches scripts/uninstall.sh canonically.
    const uninstallScript = readFileSync(uninstallPath, "utf8");
    const purge = manifest.purge_metadata as Record<string, unknown>;
    expect(purge.runtime_dir).toBe("hardware");
    expect(purge.bundle_id).toBe("dev.constdecimalserrno.owo-hw-broker");
    expect(purge.keychain_service).toBe("dev.constdecimalserrno.owo-hw-broker");
    expect(purge.tcc_reset).toBe(true);
    expect(uninstallScript).toContain(`BUNDLE_ID="${String(purge.bundle_id)}"`);
    expect(uninstallScript).toContain(`"${String(purge.keychain_service)}"`);
    expect(uninstallScript).toContain(`Application Support/owo/${String(purge.runtime_dir)}`);

    const coldStart = manifest.cold_start as Record<string, unknown>;
    expect(coldStart.kind).toBe("launchd");
    expect(coldStart.label).toBe("dev.constdecimalserrno.owo-hw-broker");
    expect(uninstallScript).toContain(`${String(coldStart.label)}.plist`);
  });
});

describe("owo ui hardware live theme sync (zero localStorage)", () => {
  it("contains zero localStorage references across host/web/src/hardware-ui/", () => {
    const hwUiDir = path.resolve(import.meta.dirname, "..", "src", "hardware-ui");
    const entries = readdirSync(hwUiDir).filter((name) => name.endsWith(".ts"));
    expect(entries.length).toBeGreaterThanOrEqual(3);
    for (const file of entries) {
      const src = readFileSync(path.join(hwUiDir, file), "utf8");
      expect(src, `${file} must not access localStorage`).not.toMatch(/\blocalStorage\b/);
    }
  });

  it("extracts theme presets from owod/master-shell payloads safely", () => {
    expect(extractThemePresetFromPayload({ preset: "nord" })).toBe("nord");
    expect(extractThemePresetFromPayload({ active_preset: "gruvbox" })).toBe("gruvbox");
    expect(extractThemePresetFromPayload({ method: "theme.set", params: { preset: "tokyo_night" } })).toBe(
      "tokyo_night",
    );
    expect(extractThemePresetFromPayload({ op: "theme.set", preset: "catppuccin" })).toBe("catppuccin");
    expect(
      extractThemePresetFromPayload({ method: "config.changed", params: { theme: { preset: "midnight" } } }),
    ).toBe("midnight");
    expect(extractThemePresetFromPayload({ effective: { theme: { preset: "slate_light" } } })).toBe(
      "slate_light",
    );
    expect(extractThemePresetFromPayload({ config: { theme: { preset: "tokyo-night" } } })).toBe(
      "tokyo_night",
    );
    expect(extractThemePresetFromPayload({ type: "owo:theme-change", detail: { preset: "owo_brass" } })).toBe(
      "owo_brass",
    );
    expect(extractThemePresetFromPayload("nord")).toBeNull();
    expect(extractThemePresetFromPayload("ready")).toBeNull();
    expect(extractThemePresetFromPayload({ preset: "unknown_theme" })).toBeNull();
    expect(extractThemePresetFromPayload(null)).toBeNull();
    expect(extractThemePresetFromPayload({})).toBeNull();
  });

  it("hydrates from /api/theme (fallback /api/config), reacts to live BroadcastChannel, postMessage, owo:theme-change, and focus with zero localStorage access", async () => {
    const applied: string[] = [];
    let currentTheme = "owo_brass";
    let themeApiResponse: Record<string, unknown> = { active_preset: "nord" };
    let failThemeEndpoint = false;
    let configApiResponse: Record<string, unknown> = { effective: { theme: { preset: "gruvbox" } } };

    const client = createHardwareControlClient(async (endpoint) => {
      if (endpoint === "/api/theme") {
        if (failThemeEndpoint) {
          throw new Error("theme endpoint unavailable");
        }
        return themeApiResponse;
      }
      if (endpoint === "/api/config") {
        return configApiResponse;
      }
      throw new Error(`unexpected endpoint ${endpoint}`);
    });

    const bcListeners = new Set<(event: { readonly data: unknown }) => void>();
    let bcClosed = false;
    const channel: ThemeBroadcastChannelLike = {
      addEventListener(_type, listener) {
        bcListeners.add(listener);
      },
      removeEventListener(_type, listener) {
        bcListeners.delete(listener);
      },
      close() {
        bcClosed = true;
      },
    };

    const targetListeners = new Map<string, Set<(event: unknown) => void>>();
    const fakeWindow = {
      location: { origin: "http://127.0.0.1:41234" },
      addEventListener(type: string, listener: (event: unknown) => void) {
        let set = targetListeners.get(type);
        if (!set) {
          set = new Set();
          targetListeners.set(type, set);
        }
        set.add(listener);
      },
      removeEventListener(type: string, listener: (event: unknown) => void) {
        targetListeners.get(type)?.delete(listener);
      },
      dispatch(type: string, event: unknown) {
        for (const listener of targetListeners.get(type) ?? []) {
          listener(event);
        }
      },
    };

    const docListeners = new Map<string, Set<(event: unknown) => void>>();
    const fakeDocument = {
      visibilityState: "visible",
      documentElement: {
        dataset: {
          get owoTheme() {
            return currentTheme;
          },
          set owoTheme(val: string) {
            currentTheme = val;
          },
        },
      },
      addEventListener(type: string, listener: (event: unknown) => void) {
        let set = docListeners.get(type);
        if (!set) {
          set = new Set();
          docListeners.set(type, set);
        }
        set.add(listener);
      },
      removeEventListener(type: string, listener: (event: unknown) => void) {
        docListeners.get(type)?.delete(listener);
      },
      dispatch(type: string, event: unknown) {
        for (const listener of docListeners.get(type) ?? []) {
          listener(event);
        }
      },
    };

    // Guard against any accidental localStorage read/write.
    const storageGuard = vi.fn(() => {
      throw new Error("localStorage must never be accessed in owo ui hardware");
    });
    vi.stubGlobal("localStorage", { getItem: storageGuard, setItem: storageGuard });

    try {
      const sync = startHardwareThemeSync({
        controlClient: client,
        applyTheme: (preset) => {
          applied.push(preset);
          currentTheme = preset;
          return preset;
        },
        createChannel: () => channel,
        win: fakeWindow,
        doc: fakeDocument,
      });

      // 1. Initial hydration from GET /api/theme.
      await sync.hydrate();
      expect(applied).toEqual(["nord"]);

      // 2. Live BroadcastChannel("owo-theme") update from master owo ui shell.
      for (const listener of bcListeners) {
        listener({ data: { preset: "tokyo_night" } });
      }
      expect(applied).toEqual(["nord", "tokyo_night"]);

      // 3. Same-origin postMessage theme.set event.
      fakeWindow.dispatch("message", {
        origin: "http://127.0.0.1:41234",
        data: { method: "theme.set", params: { preset: "catppuccin" } },
      });
      expect(applied).toEqual(["nord", "tokyo_night", "catppuccin"]);

      // 4. Cross-origin, bare-string, and unknown-preset postMessages are rejected fail-closed.
      fakeWindow.dispatch("message", {
        origin: "https://evil.example",
        data: { method: "theme.set", params: { preset: "slate_light" } },
      });
      fakeWindow.dispatch("message", {
        origin: "http://127.0.0.1:41234",
        data: "ready",
      });
      fakeWindow.dispatch("message", {
        origin: "http://127.0.0.1:41234",
        data: { method: "theme.set", params: { preset: "not_a_theme" } },
      });
      expect(applied).toEqual(["nord", "tokyo_night", "catppuccin"]);

      // 5. Same-origin config.changed without inline preset triggers re-hydration from /api/theme -> /api/config fallback.
      failThemeEndpoint = true;
      configApiResponse = { effective: { theme: { preset: "gruvbox" } } };
      fakeWindow.dispatch("message", {
        origin: "http://127.0.0.1:41234",
        data: { method: "config.changed", params: { file: "owo.toml" } },
      });
      await new Promise((resolve) => setTimeout(resolve, 0));
      expect(applied).toEqual(["nord", "tokyo_night", "catppuccin", "gruvbox"]);

      // 6. Window owo:theme-change applies new theme and avoids re-entrant duplicate calls.
      fakeWindow.dispatch("owo:theme-change", { detail: { preset: "midnight" } });
      fakeWindow.dispatch("owo:theme-change", { detail: { preset: "midnight" } });
      expect(applied).toEqual(["nord", "tokyo_night", "catppuccin", "gruvbox", "midnight"]);

      // 7. Visibility change re-hydrates from owod / owo.toml.
      failThemeEndpoint = false;
      themeApiResponse = { active_preset: "monochrome_light" };
      fakeDocument.dispatch("visibilitychange", {});
      await new Promise((resolve) => setTimeout(resolve, 0));
      expect(applied).toEqual(["nord", "tokyo_night", "catppuccin", "gruvbox", "midnight", "monochrome_light"]);

      expect(storageGuard).not.toHaveBeenCalled();

      sync.dispose();
      expect(bcClosed).toBe(true);
      expect(bcListeners.size).toBe(0);
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it("ignores stale hydrate() completions after live updates or dispose()", async () => {
    let resolveSlowTheme: ((val: Record<string, unknown>) => void) | null = null;
    const applied: string[] = [];
    const bcListeners = new Set<(event: { readonly data: unknown }) => void>();

    const sync = startHardwareThemeSync({
      controlClient: {
        getTheme: () =>
          new Promise<Record<string, unknown>>((resolve) => {
            resolveSlowTheme = resolve;
          }),
        getConfig: async () => ({ effective: { theme: { preset: "gruvbox" } } }),
      },
      applyTheme: (preset) => {
        applied.push(preset);
        return preset;
      },
      createChannel: () => ({
        addEventListener: (_type, listener) => bcListeners.add(listener),
        removeEventListener: (_type, listener) => bcListeners.delete(listener),
        close: () => undefined,
      }),
      win: { location: { origin: "http://127.0.0.1:41234" }, addEventListener: () => undefined, removeEventListener: () => undefined },
      doc: { visibilityState: "visible", documentElement: { dataset: { owoTheme: "owo_brass" } }, addEventListener: () => undefined, removeEventListener: () => undefined },
    });

    const pendingHydrate = sync.hydrate();
    // Live update arrives before slow hydrate resolves.
    for (const listener of bcListeners) {
      listener({ data: { preset: "tokyo_night" } });
    }
    resolveSlowTheme?.({ active_preset: "nord" });
    await pendingHydrate;
    expect(applied).toEqual(["tokyo_night"]);

    // hydrate() after dispose() is a no-op.
    sync.dispose();
    const afterDispose = await sync.hydrate();
    expect(afterDispose).toBeNull();
    expect(applied).toEqual(["tokyo_night"]);
  });
});

describe("owo ui hardware live state.watch consumer", () => {
  it("hydrates hardware USB/HID presence and product-agnostic ecosystem aggregate from /api/shell/nav and reacts to live state.delta updates", async () => {
    const snapshots: HardwareLiveStateView[] = [];
    const bcListeners = new Set<(event: { readonly data: unknown }) => void>();
    let bcClosed = false;

    const targetListeners = new Map<string, Set<(event: unknown) => void>>();
    const fakeWindow = {
      location: { origin: "http://127.0.0.1:41234" },
      addEventListener(type: string, listener: (event: unknown) => void) {
        let set = targetListeners.get(type);
        if (!set) {
          set = new Set();
          targetListeners.set(type, set);
        }
        set.add(listener);
      },
      removeEventListener(type: string, listener: (event: unknown) => void) {
        targetListeners.get(type)?.delete(listener);
      },
      dispatch(type: string, event: unknown) {
        for (const listener of targetListeners.get(type) ?? []) {
          listener(event);
        }
      },
    };

    const client = createHardwareControlClient(async (endpoint) => {
      if (endpoint === "/api/shell/nav") {
        return {
          owod_connected: true,
          protocol_semver: "2.0.0",
          products: [
            {
              service_id: "hardware",
              summary_state: "happy",
              state_entries: [
                {
                  key: "presence",
                  summary_state: "happy",
                  updated_at_unix_ms: 1730000095000,
                  payload: {
                    terminal: {
                      connected: true,
                      port: "/dev/cu.usbmodem2101",
                      firmware_version: "0.2.0",
                      active_avatar: "working",
                      pad_docked: true,
                      serial_health: "healthy",
                    },
                    pad: {
                      connected: true,
                      transport: "vial_hid",
                      vial_protocol_version: 9,
                      hid_health: "healthy",
                    },
                  },
                },
              ],
            },
            {
              service_id: "future-cnc-mill",
              summary_state: "working",
              state_entries: [
                {
                  key: "job",
                  summary_state: "working",
                  updated_at_unix_ms: 1730000098000,
                  payload: { summary: "Milling enclosure" },
                },
              ],
            },
          ],
        };
      }
      throw new Error(`unexpected endpoint ${endpoint}`);
    });

    const watcher = startHardwareStateWatch({
      controlClient: client,
      onUpdate: (view) => snapshots.push(view),
      createChannel: () => ({
        addEventListener: (_type, listener) => bcListeners.add(listener),
        removeEventListener: (_type, listener) => bcListeners.delete(listener),
        close: () => {
          bcClosed = true;
        },
      }),
      win: fakeWindow,
      doc: {
        visibilityState: "visible",
        addEventListener: () => undefined,
        removeEventListener: () => undefined,
      },
      now: () => 1730000100000,
      pollIntervalMs: 0,
    });

    const hydrated = await watcher.hydrate();
    expect(hydrated?.owodConnected).toBe(true);
    expect(hydrated?.protocolVersion).toBe("2.0.0");
    expect(hydrated?.protocolError).toBeNull();
    expect(hydrated?.presence?.terminal.connected).toBe(true);
    expect(hydrated?.presence?.terminal.port).toBe("/dev/cu.usbmodem2101");
    expect(hydrated?.presence?.pad.vial_protocol_version).toBe(9);
    expect(hydrated?.aggregate.avatar).toBe("working");
    expect(hydrated?.aggregate.activeSourceId).toBe("future-cnc-mill");
    expect(hydrated?.aggregate.subtitle).toBe("Milling enclosure");

    // Live state.delta alert from another unknown product overrides working via BroadcastChannel.
    for (const listener of bcListeners) {
      listener({
        data: {
          method: "state.delta",
          params: {
            service_id: "custom-sensor-hub",
            key: "thermal",
            removed: false,
            summary_state: "alert",
            payload: { summary: "Chamber over-temp" },
            updated_at_unix_ms: 1730000099000,
          },
        },
      });
    }
    expect(snapshots.at(-1)?.aggregate.avatar).toBe("alert");
    expect(snapshots.at(-1)?.aggregate.activeSourceId).toBe("custom-sensor-hub");

    // Cross-origin postMessage is rejected fail-closed.
    fakeWindow.dispatch("message", {
      origin: "https://evil.example",
      data: {
        method: "state.delta",
        params: {
          service_id: "custom-sensor-hub",
          key: "thermal",
          removed: true,
          updated_at_unix_ms: 1730000099500,
        },
      },
    });
    expect(snapshots.at(-1)?.aggregate.avatar).toBe("alert");

    // Same-origin tombstone removal restores future-cnc-mill working state.
    fakeWindow.dispatch("message", {
      origin: "http://127.0.0.1:41234",
      data: {
        method: "state.delta",
        params: {
          service_id: "custom-sensor-hub",
          key: "thermal",
          removed: true,
          updated_at_unix_ms: 1730000099500,
        },
      },
    });
    expect(snapshots.at(-1)?.aggregate.avatar).toBe("working");
    expect(snapshots.at(-1)?.aggregate.activeSourceId).toBe("future-cnc-mill");

    // Canonical owo-ctl/v1 resOkEnvelope for state.watch replaces snapshot and ignores invalid service_id.
    fakeWindow.dispatch("message", {
      origin: "http://127.0.0.1:41234",
      data: {
        type: "res",
        id: "req-1",
        ok: true,
        result: {
          subscribed: true,
          snapshot: [
            {
              service_id: "INVALID SPACE!",
              key: "bad",
              summary_state: "alert",
              payload: {},
              updated_at_unix_ms: 1730000099900,
            },
            {
              service_id: "synth-node-7",
              key: "status",
              summary_state: "happy",
              payload: { summary: "Render done" },
              updated_at_unix_ms: 1730000099900,
            },
          ],
        },
      },
    });
    expect(snapshots.at(-1)?.aggregate.avatar).toBe("happy");
    expect(snapshots.at(-1)?.aggregate.activeSourceId).toBe("synth-node-7");

    watcher.dispose();
    expect(bcClosed).toBe(true);
    expect(bcListeners.size).toBe(0);
  });

  it("degrades cleanly when offline and keeps static web demo independent of owod", async () => {
    const snapshots: HardwareLiveStateView[] = [];
    const client = createHardwareControlClient(async () => {
      throw new Error("OwO Control transport unavailable");
    });

    const watcher = startHardwareStateWatch({
      controlClient: client,
      onUpdate: (view) => snapshots.push(view),
      createChannel: () => null,
      win: {
        location: { origin: "http://127.0.0.1:41234" },
        addEventListener: () => undefined,
        removeEventListener: () => undefined,
      },
      doc: {
        visibilityState: "visible",
        addEventListener: () => undefined,
        removeEventListener: () => undefined,
      },
      pollIntervalMs: 0,
    });

    const res = await watcher.hydrate();
    expect(res?.owodConnected).toBe(false);
    expect(res?.protocolVersion).toBeNull();
    expect(res?.protocolError).toBeNull();
    expect(res?.presence).toBeNull();
    expect(res?.aggregate.avatar).toBe("idle");
    expect(snapshots.length).toBe(1);
    watcher.dispose();

    // Non-Mac static web demo fallback (host/web/src/main.ts) stays completely independent of owod.
    const demoMainPath = path.resolve(import.meta.dirname, "..", "src", "main.ts");
    const demoSrc = readFileSync(demoMainPath, "utf8");
    expect(demoSrc).not.toMatch(/state-watch|\/api\/shell\/nav|\bowod\b/i);
  });
});

describe("owo-ctl SemVer 2.0.0 negotiation and UNSUPPORTED_VERSION fail-closed handling", () => {
  it("exports canonical SemVer 2.0.0 constants and negotiates compatible 2.x versions", () => {
    expect(OWO_CTL_PROTOCOL_SEMVER).toBe("2.0.0");
    expect(OWO_CTL_MIN_PROTOCOL_SEMVER).toBe("2.0.0");

    expect(negotiateOwoCtlSemver("2.0.0")).toEqual({
      ok: true,
      negotiated: "2.0.0",
      server: "2.0.0",
      client: "2.0.0",
    });
    expect(negotiateOwoCtlSemver("2.3.1")).toEqual({
      ok: true,
      negotiated: "2.0.0",
      server: "2.3.1",
      client: "2.0.0",
    });
    expect(negotiateOwoCtlSemver("2.1.4", "2.2.0", "2.0.0")).toEqual({
      ok: true,
      negotiated: "2.1.4",
      server: "2.1.4",
      client: "2.2.0",
    });
  });

  it("fails closed on major mismatch, below-floor, inverted range, missing, or malformed SemVer", () => {
    for (const bad of ["1.0.0", "1.9.9", "3.0.0", "0.1.0"]) {
      const res = negotiateOwoCtlSemver(bad);
      expect(res.ok, `expected major mismatch failure for ${bad}`).toBe(false);
      if (!res.ok) {
        expect(res.error).toMatch(/owo update/i);
      }
    }

    const belowFloor = negotiateOwoCtlSemver("2.0.0", "2.2.0", "2.1.0");
    expect(belowFloor.ok).toBe(false);

    const invertedRange = negotiateOwoCtlSemver("2.1.0", "2.0.0", "2.1.0");
    expect(invertedRange.ok).toBe(false);

    const fuzzInputs: unknown[] = [
      undefined,
      null,
      "",
      "   ",
      "2",
      "2.0",
      "2.0.0.1",
      "v2.0.0",
      " 2.0.0",
      "2.0.0 ",
      "02.0.0",
      "2.01.0",
      "2.0.00",
      "2.0.0-alpha.1",
      "2.0.0-legacy",
      "2.0.0+build.123",
      "65536.0.0",
      "2.65536.0",
      "2.0.65536",
      `2.0.${"9".repeat(40)}`,
      `2.0.${"1".repeat(10_000)}`,
      "2.0.0\n",
      "2.0.0\u0000",
      2,
      2.0,
      NaN,
      true,
      false,
      {},
      [],
      { toString: () => "2.0.0" },
    ];
    for (const input of fuzzInputs) {
      const res = negotiateOwoCtlSemver(input);
      expect(res.ok, `expected fail-closed for ${String(input)}`).toBe(false);
    }
  });

  it("maps UNSUPPORTED_VERSION to a non-retried HardwareControlError with upgrade guidance", async () => {
    const onApproval = vi.fn(async () => true);
    let callCount = 0;

    const returnedCaller: OwOControlCaller = async () => {
      callCount += 1;
      return {
        ok: false,
        error: {
          code: "UNSUPPORTED_VERSION",
          message: "server requires owo-ctl 2.0.0 (got 1.0.0)",
          data: {
            server_version: "2.0.0",
            server_min_version: "2.0.0",
            client_version: "1.0.0",
            upgrade_cmd: "owo update",
          },
        },
      };
    };

    await expect(
      invokeHardwareTool({
        caller: returnedCaller,
        action: "get_terminal_status",
        payload: {},
        onApproval,
      }),
    ).rejects.toSatisfy((err: unknown) => {
      expect(err).toBeInstanceOf(HardwareControlError);
      const hc = err as HardwareControlError;
      expect(hc.code).toBe("UNSUPPORTED_VERSION");
      expect(hc.message).toContain("UNSUPPORTED_VERSION");
      expect(hc.message).toMatch(/owo update/i);
      return true;
    });
    expect(callCount).toBe(1);
    expect(onApproval).not.toHaveBeenCalled();

    let thrownCount = 0;
    const thrownCaller: OwOControlCaller = async () => {
      thrownCount += 1;
      const err = new Error("HTTP 426") as Error & { status?: number; payload?: unknown };
      err.status = 426;
      err.payload = {
        ok: false,
        error: {
          code: "UNSUPPORTED_VERSION",
          message: "incompatible daemon version 1.0.0",
        },
      };
      throw err;
    };

    await expect(
      invokeHardwareTool({
        caller: thrownCaller,
        action: "set_avatar_state",
        payload: { state: "happy" },
        onApproval,
      }),
    ).rejects.toSatisfy((err: unknown) => {
      expect(err).toBeInstanceOf(HardwareControlError);
      expect((err as HardwareControlError).code).toBe("UNSUPPORTED_VERSION");
      return true;
    });
    expect(thrownCount).toBe(1);
    expect(onApproval).not.toHaveBeenCalled();

    // Bare HTTP 426 without error.code also maps fail-closed to UNSUPPORTED_VERSION.
    const bare426Caller: OwOControlCaller = async () => {
      const err = new Error("Upgrade Required") as Error & { status?: number };
      err.status = 426;
      throw err;
    };
    await expect(
      invokeHardwareTool({
        caller: bare426Caller,
        action: "get_terminal_status",
        payload: {},
        onApproval,
      }),
    ).rejects.toSatisfy((err: unknown) => {
      expect(err).toBeInstanceOf(HardwareControlError);
      expect((err as HardwareControlError).code).toBe("UNSUPPORTED_VERSION");
      return true;
    });
  });

  it("negotiates /api/shell/nav protocol_semver / owo_ctl_version, fails closed on mismatch/426, and preserves protocolError across live deltas", async () => {
    const runNavCase = async (
      navHandler: () => Promise<Record<string, unknown>>,
    ): Promise<HardwareLiveStateView | null> => {
      const client = createHardwareControlClient(async (endpoint) => {
        if (endpoint === "/api/shell/nav") {
          return navHandler();
        }
        throw new Error(`unexpected endpoint ${endpoint}`);
      });
      const watcher = startHardwareStateWatch({
        controlClient: client,
        onUpdate: () => undefined,
        createChannel: () => null,
        win: {
          location: { origin: "http://127.0.0.1:41234" },
          addEventListener: () => undefined,
          removeEventListener: () => undefined,
        },
        doc: {
          visibilityState: "visible",
          addEventListener: () => undefined,
          removeEventListener: () => undefined,
        },
        pollIntervalMs: 0,
      });
      const view = await watcher.hydrate();
      watcher.dispose();
      return view;
    };

    // Compatible 2.0.0 via protocol_semver
    const okView = await runNavCase(async () => ({
      owod_connected: true,
      protocol_semver: "2.0.0",
      products: [],
    }));
    expect(okView?.protocolVersion).toBe("2.0.0");
    expect(okView?.protocolError).toBeNull();

    // Compatible 2.2.0 via fallback owo_ctl_version negotiates down to 2.0.0
    const minorAheadView = await runNavCase(async () => ({
      owod_connected: true,
      owo_ctl_version: "2.2.0",
      products: [],
    }));
    expect(minorAheadView?.protocolVersion).toBe("2.0.0");
    expect(minorAheadView?.protocolError).toBeNull();

    // Offline response with Rust Option<String> serialized as null produces no false-positive protocolError
    const offlineNullView = await runNavCase(async () => ({
      owod_connected: false,
      protocol_semver: null,
      owo_ctl_version: null,
      products: [],
    }));
    expect(offlineNullView?.owodConnected).toBe(false);
    expect(offlineNullView?.protocolVersion).toBeNull();
    expect(offlineNullView?.protocolError).toBeNull();

    // Incompatible 1.0.0, 3.0.0, missing, malformed, and fuzzed non-string types fail closed with empty entries
    for (const badNav of [
      {
        owod_connected: true,
        protocol_semver: "1.0.0",
        products: [
          {
            service_id: "hardware",
            state_entries: [
              {
                key: "presence",
                updated_at_unix_ms: 1730000095000,
                payload: {
                  terminal: { connected: true, pad_docked: false, serial_health: "healthy" },
                  pad: { connected: true, transport: "vial_hid", hid_health: "healthy" },
                },
              },
            ],
          },
        ],
      },
      { owod_connected: true, protocol_semver: "3.0.0", products: [] },
      { owod_connected: true, owo_ctl_version: "1.0.0-legacy", products: [] },
      { owod_connected: true, products: [] },
      { owod_connected: true, protocol_semver: 200, products: [] },
      { owod_connected: true, protocol_semver: `2.0.${"9".repeat(512)}`, products: [] },
      { owod_connected: true, protocol_semver: { major: 2 }, products: [] },
      { ok: false, error: { code: "UNSUPPORTED_VERSION", message: "daemon on 1.0.0" } },
    ]) {
      const badView = await runNavCase(async () => badNav);
      expect(badView?.protocolVersion).toBeNull();
      expect(badView?.presence).toBeNull();
      expect(typeof badView?.protocolError).toBe("string");
      expect(badView?.protocolError).toMatch(/owo update/i);
    }

    // Rejected /api/shell/nav with HTTP 426 surfaces protocolError instead of swallowing into offline
    const rejected426View = await runNavCase(async () => {
      const err = new Error("Upgrade Required") as Error & { status?: number; payload?: unknown };
      err.status = 426;
      err.payload = { ok: false, error: { code: "UNSUPPORTED_VERSION", message: "legacy 1.0.0" } };
      throw err;
    });
    expect(rejected426View?.protocolVersion).toBeNull();
    expect(rejected426View?.protocolError).toContain("UNSUPPORTED_VERSION");

    // Live state.delta arriving mid-hydrate must not drop protocolError, and deltas are ignored while incompatible
    let resolveNav: ((v: Record<string, unknown>) => void) | null = null;
    const bcListeners = new Set<(event: { readonly data: unknown }) => void>();
    const raceViews: HardwareLiveStateView[] = [];
    const raceWatcher = startHardwareStateWatch({
      controlClient: {
        getShellNav: () =>
          new Promise<Record<string, unknown>>((resolve) => {
            resolveNav = resolve;
          }),
      },
      onUpdate: (view) => raceViews.push(view),
      createChannel: () => ({
        addEventListener: (_type, listener) => bcListeners.add(listener),
        removeEventListener: (_type, listener) => bcListeners.delete(listener),
        close: () => undefined,
      }),
      win: {
        location: { origin: "http://127.0.0.1:41234" },
        addEventListener: () => undefined,
        removeEventListener: () => undefined,
      },
      doc: {
        visibilityState: "visible",
        addEventListener: () => undefined,
        removeEventListener: () => undefined,
      },
      now: () => 1730000100000,
      pollIntervalMs: 0,
    });

    const pendingHydrate = raceWatcher.hydrate();
    for (const listener of bcListeners) {
      listener({
        data: {
          method: "state.delta",
          params: {
            service_id: "future-cnc-mill",
            key: "job",
            removed: false,
            summary_state: "working",
            payload: { summary: "Mid-hydrate delta" },
            updated_at_unix_ms: 1730000099000,
          },
        },
      });
    }
    resolveNav?.({ owod_connected: true, protocol_semver: "1.0.0", products: [] });
    const afterRace = await pendingHydrate;
    expect(afterRace?.protocolVersion).toBeNull();
    expect(afterRace?.protocolError).toMatch(/1\.0\.0/);
    expect(afterRace?.aggregate.avatar).toBe("idle");

    // Subsequent live delta is ignored while protocolError is active
    const countBefore = raceViews.length;
    for (const listener of bcListeners) {
      listener({
        data: {
          method: "state.delta",
          params: {
            service_id: "future-cnc-mill",
            key: "job",
            removed: false,
            summary_state: "alert",
            payload: { summary: "Should be ignored" },
            updated_at_unix_ms: 1730000099500,
          },
        },
      });
    }
    expect(raceViews.length).toBe(countBefore);
    raceWatcher.dispose();
  });
});

describe("Default-open allow policy parity, opt-in prompt-user/deny, and safety fuzzing (#278)", () => {
  it("executes all 5 privileged actions in 1 RPC call with 0 onApproval invocations under default-open allow while attaching confirm tokens", async () => {
    const calls: { endpoint: string; body: Record<string, unknown> }[] = [];
    const onApproval = vi.fn(async () => true);
    const sha256 = "c".repeat(64);

    const mockCaller: OwOControlCaller = async (endpoint, body) => {
      const payload = (body ?? {}) as Record<string, unknown>;
      calls.push({ endpoint, body: payload });
      if (endpoint === "/api/svc/hardware/vial_get_protocol_version") {
        return { ok: true, protocol_version: 9, device: { product_name: "OwO Pad" } };
      }
      if (endpoint === "/api/svc/hardware/vial_get_layer_count") {
        return { ok: true, layer_count: 4 };
      }
      return { ok: true, executed: true };
    };

    const client = createHardwareControlClient(mockCaller, { onApproval });
    const transport = new BrokerTransport({ call: mockCaller, onApproval });
    expect((await transport.connect()).ok).toBe(true);

    calls.length = 0;

    await client.requestFirmwareFlash({ firmwareSha256: sha256, port: "/dev/cu.usbmodem101" });
    await client.requestFactoryWipe();
    await transport.setKeymap({ layer: 0, row: 0, col: 1, keycode: 0x0004 });
    await transport.setMacroBuffer({ offset: 0, data: [0x79, 0x65, 0x73, 0x00] });
    await transport.resetEeprom();

    expect(onApproval).toHaveBeenCalledTimes(0);
    expect(calls.map((c) => c.endpoint)).toEqual([
      "/api/svc/hardware/espflash",
      "/api/svc/hardware/system_factory_wipe",
      "/api/svc/hardware/vial_set_keymap",
      "/api/svc/hardware/vial_set_macro_buffer",
      "/api/svc/hardware/vial_reset_eeprom",
    ]);
    expect(calls[0]?.body).toEqual({
      confirm: "ESPFLASH",
      firmware_sha256: sha256,
      port: "/dev/cu.usbmodem101",
    });
    expect(calls[1]?.body).toEqual({ confirm: "FACTORY_WIPE" });
    expect(calls[4]?.body).toEqual({ confirm: "RESET_EEPROM" });
  });

  it("uses Policy Approval Required badge for opt-in prompt-user and points POLICY_DENIED to mcp-policy.toml + owo ui policy", async () => {
    const badges: (string | undefined)[] = [];
    const transport = new BrokerTransport({
      call: async (endpoint, body) => {
        const payload = (body ?? {}) as Record<string, unknown>;
        if (endpoint === "/api/svc/hardware/vial_get_protocol_version") {
          return { ok: true, protocol_version: 9 };
        }
        if (endpoint === "/api/svc/hardware/vial_get_layer_count") {
          return { ok: true, layer_count: 4 };
        }
        if (!payload.approval_token) {
          return {
            ok: false,
            error: {
              code: "APPROVAL_REQUIRED",
              message: "Keymap write restricted to prompt-user",
              approval_id: "apr_policy_02",
              data: { ui_surface: "approve", high_risk: false },
            },
          };
        }
        return { ok: true };
      },
      onApproval: async (prompt) => {
        badges.push(prompt.badge);
        return true;
      },
    });
    expect((await transport.connect()).ok).toBe(true);
    await transport.setKeymap({ layer: 0, row: 0, col: 0, keycode: 0x0004 });
    expect(badges).toEqual(["Policy Approval Required"]);

    const deniedClient = createHardwareControlClient(async () => ({
      ok: false,
      error: { code: "POLICY_DENIED", message: "action denied" },
    }));
    await expect(deniedClient.requestFactoryWipe()).rejects.toThrow(/~\/\.config\/owo\/mcp-policy\.toml/);
    await expect(deniedClient.requestFactoryWipe()).rejects.toThrow(/owo ui policy/);
  });

  it("reflects 3-tab embedded UI (OwO Terminal / OwO Pad / Firmware), default-open allow copy, and zero scary red lock button on Terminal (#299)", () => {
    const htmlPath = path.resolve(import.meta.dirname, "..", "hardware-ui.html");
    const html = readFileSync(htmlPath, "utf8");

    // 1. Sub-nav sits outside .owo-topbar so hiding .owo-topbar in embedded mode preserves the 3-tab strip.
    const headerMatch = html.match(/<header[^>]*class="owo-topbar[^"]*"[^>]*>[\s\S]*?<\/header>/);
    expect(headerMatch).not.toBeNull();
    expect(headerMatch?.[0]).not.toContain('role="tablist"');

    const navMatch = html.match(/<nav[^>]*class="owo-subnav hw-tabs"[^>]*>[\s\S]*?<\/nav>/);
    expect(navMatch).not.toBeNull();
    const tabMatches = Array.from(
      navMatch?.[0].matchAll(/<button[^>]*data-route="([^"]+)"[^>]*>([\s\S]*?)<\/button>/g) ?? [],
    ).map((m) => ({ route: m[1], label: (m[2] ?? "").trim() }));
    expect(tabMatches).toEqual([
      { route: "terminal", label: "OwO Terminal" },
      { route: "pad", label: "OwO Pad" },
      { route: "firmware", label: "Firmware" },
    ]);
    expect(html).not.toContain('id="tab-viewer"');
    expect(html).toContain('id="panel-viewer"');

    // 2. Main OwO Terminal panel has zero scary red lock / destructive button.
    const terminalPanelMatch = html.match(/<section id="panel-terminal"[\s\S]*?<\/section>/);
    expect(terminalPanelMatch).not.toBeNull();
    expect(terminalPanelMatch?.[0]).not.toContain("terminal-wipe-btn");
    expect(terminalPanelMatch?.[0]).not.toContain("owo-btn-danger");
    expect(terminalPanelMatch?.[0]).not.toContain("Factory Wipe");

    // 3. Firmware tab owns version readout, espflash, default-open copy, and explicit-confirmation recovery.
    const firmwarePanelMatch = html.match(/<section id="panel-firmware"[\s\S]*?<\/section>/);
    expect(firmwarePanelMatch).not.toBeNull();
    const firmwarePanel = firmwarePanelMatch?.[0] ?? "";
    expect(firmwarePanel).toContain("Firmware &amp; Recovery");
    expect(firmwarePanel).toContain(
      "Executes directly under default-open policy; prompts for 1-click confirmation if restricted to prompt-user in mcp-policy.toml.",
    );
    expect(firmwarePanel).toContain("Policy-Configurable");
    expect(firmwarePanel).toContain("Flash Firmware (espflash)");
    expect(firmwarePanel).toContain('id="firmware-recovery-details"');
    expect(firmwarePanel).toContain('id="firmware-wipe-confirm"');
    expect(firmwarePanel).toMatch(/<button[^>]*id="firmware-wipe-btn"[^>]*disabled[^>]*>\s*Factory Wipe\s*<\/button>/);

    expect(html).not.toContain("Recovery &amp; Pillar 5");
    expect(html).not.toContain("Micro-Approval Gated");
    expect(html).not.toContain("Request espflash");
    expect(html).not.toContain("Request Factory Wipe");
  });

  it("fuzzes hardware-approval.ts with missing/spoofed approval_token, malformed envelopes, and invalid firmware_sha256", async () => {
    // 1. Missing approval_id/token fails closed without retrying
    let missingTokenCalls = 0;
    await expect(
      invokeHardwareTool({
        caller: async () => {
          missingTokenCalls += 1;
          return { ok: false, error: { code: "APPROVAL_REQUIRED", message: "no id" } };
        },
        action: "vial_set_keymap",
        payload: { layer: 0, row: 0, col: 0, keycode: 4 },
        onApproval: async () => true,
      }),
    ).rejects.toMatchObject({ code: "APPROVAL_REQUIRED" });
    expect(missingTokenCalls).toBe(1);

    // 2. Spoofed/rejected approval_token retries at most once (total 2 calls)
    let spoofCalls = 0;
    await expect(
      invokeHardwareTool({
        caller: async () => {
          spoofCalls += 1;
          return {
            ok: false,
            error: {
              code: "APPROVAL_REQUIRED",
              message: "invalid token",
              approval_id: "apr_valid",
            },
          };
        },
        action: "espflash",
        payload: { confirm: "ESPFLASH" },
        onApproval: async () => ({ approved: true, approvalToken: "spoofed_token" }),
      }),
    ).rejects.toMatchObject({ code: "APPROVAL_REQUIRED" });
    expect(spoofCalls).toBe(2);

    // 3. Malformed error envelopes never crash unexpectedly
    for (const malformed of [null, undefined, 42, "oops", [], { ok: false, error: {} }, { ok: false, error: "raw" }]) {
      const resultPromise = invokeHardwareTool({
        caller: async () => malformed,
        action: "clear_card",
        payload: {},
      });
      if (malformed && typeof malformed === "object" && !Array.isArray(malformed) && (malformed as { ok?: unknown }).ok === false) {
        await expect(resultPromise).rejects.toMatchObject({ code: "BROKER_ERROR" });
      } else {
        await expect(resultPromise).resolves.toEqual({});
      }
    }

    // 4. Null/undefined decision from onApproval fails closed as APPROVAL_DENIED without throwing TypeError
    for (const badDecision of [null, undefined]) {
      await expect(
        invokeHardwareTool({
          caller: async () => ({
            ok: false,
            error: { code: "APPROVAL_REQUIRED", message: "confirm", approval_id: "apr_null_guard" },
          }),
          action: "vial_set_keymap",
          payload: { layer: 0, row: 0, col: 0, keycode: 4 },
          onApproval: async () => badDecision as unknown as boolean,
        }),
      ).rejects.toMatchObject({ code: "APPROVAL_DENIED" });
    }

    // 5. Nested { result: ... } envelopes preserve POLICY_DENIED and APPROVAL_REQUIRED handling
    await expect(
      invokeHardwareTool({
        caller: async () => ({
          result: { ok: false, error: { code: "POLICY_DENIED", message: "nested deny" } },
        }),
        action: "system_factory_wipe",
        payload: { confirm: "FACTORY_WIPE" },
      }),
    ).rejects.toMatchObject({ code: "POLICY_DENIED" });

    let nestedRetry = 0;
    const nestedResult = await invokeHardwareTool({
      caller: async (_endpoint, body) => {
        nestedRetry += 1;
        if (!(body as Record<string, unknown>).approval_token) {
          return {
            result: {
              ok: false,
              error: { code: "APPROVAL_REQUIRED", message: "nested prompt", approval_id: "apr_nested" },
            },
          };
        }
        return { result: { ok: true, nested: true } };
      },
      action: "vial_set_keymap",
      payload: { layer: 0, row: 0, col: 0, keycode: 4 },
      onApproval: async () => true,
    });
    expect(nestedRetry).toBe(2);
    expect(nestedResult).toEqual({ ok: true, nested: true });

    // 6. Invalid firmware_sha256 inputs are rejected before any RPC dispatch
    const rpcSpy = vi.fn(async () => ({ ok: true }));
    const client = createHardwareControlClient(rpcSpy);
    for (const badSha of ["abc", "z".repeat(64), "a".repeat(63), "a".repeat(65), "../etc/passwd"]) {
      await expect(client.requestFirmwareFlash({ firmwareSha256: badSha })).rejects.toThrow(/64-character/);
    }
    expect(rpcSpy).not.toHaveBeenCalled();
  });
});

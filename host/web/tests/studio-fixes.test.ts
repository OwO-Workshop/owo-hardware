import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AmoledFrameScheduler,
  OWO_PAD_MACRO_SLOT_COUNT,
  OwOPadController,
  PAD_DIMENSIONS_MM,
  TERMINAL_DIMENSIONS_MM,
  VIALRGB_CMD_MODE,
  VIALRGB_EFFECT_BREATHING,
  VIALRGB_EFFECT_OFF,
  VIALRGB_EFFECT_SOLID_COLOR,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER,
  VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE,
  VIA_CMD_EEPROM_RESET,
  VIA_CMD_GET_KEYBOARD_VALUE,
  VIA_CMD_LIGHTING_SET_VALUE,
  VIA_KB_VALUE_SWITCH_MATRIX_STATE,
  VIA_MACRO_CHUNK_MAX_BYTES,
  buildViaMacroSetBufferPackets,
  buildViaPollMatrixStatePacket,
  buildVialRgbModePacket,
  buildVialSetKeycodePacket,
  encodeViaMacroBuffer,
  resolveQmkKeycode,
  type BrowserHidDeviceLike,
} from "../src/core.js";
import { createLeadingTrailingThrottle } from "../src/ui/throttle.js";
import { sanitizeWavAssetId } from "../src/ui/foley-panel.js";
import { RGB_SLIDER_THROTTLE_INTERVAL_MS, mountRgbPanel } from "../src/ui/rgb-panel.js";
import { mountPadPanel } from "../src/ui/pad-panel.js";
import { buildDiagnosticsSummary, mountSystemPanel } from "../src/ui/system-panel.js";
import { OwoTerminalController } from "../src/terminal-controller.js";

function createFakeHidDevice() {
  const sentReports: Uint8Array[] = [];
  const listeners = new Set<(event: { data: DataView }) => void>();
  const device: BrowserHidDeviceLike = {
    productName: "OwO Pad Test",
    opened: true,
    open: vi.fn(async () => undefined),
    close: vi.fn(async () => undefined),
    sendReport: vi.fn(async (_reportId: number, data: BufferSource) => {
      const view =
        data instanceof ArrayBuffer
          ? new Uint8Array(data)
          : new Uint8Array(data.buffer, data.byteOffset, data.byteLength);
      sentReports.push(view.slice());
    }),
    addEventListener: (_type, listener) => {
      listeners.add(listener);
    },
    removeEventListener: (_type, listener) => {
      listeners.delete(listener);
    },
  };
  const emitReport = (bytes: Uint8Array): void => {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    for (const listener of listeners) {
      listener({ data: view });
    }
  };
  return { device, sentReports, emitReport };
}

function mockNavigatorHid(device: BrowserHidDeviceLike): () => void {
  const originalNavigator = globalThis.navigator;
  Object.defineProperty(globalThis, "navigator", {
    configurable: true,
    value: {
      hid: {
        requestDevice: vi.fn(async () => [device]),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
      },
    },
  });
  return () => {
    Object.defineProperty(globalThis, "navigator", {
      configurable: true,
      value: originalNavigator,
    });
  };
}

describe("Finding #6 — OwO Pad QMK/Vial keycode validation & VIA macro-buffer writes", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("rejects unknown keycodes instead of silently writing 0x0000 (KC_NO)", async () => {
    expect(resolveQmkKeycode("KC_NOT_A_REAL_KEY").ok).toBe(false);
    expect(resolveQmkKeycode("").ok).toBe(false);
    expect(resolveQmkKeycode("0x10000").ok).toBe(false);
    expect(resolveQmkKeycode("0xZZZZ").ok).toBe(false);
    expect(resolveQmkKeycode("LCTL(RALT(KC_A))").ok).toBe(false);

    expect(() => buildVialSetKeycodePacket(0, 0, "KC_BOGUS")).toThrow(/Unknown QMK\/Vial keycode/i);

    const pad = new OwOPadController({ matrixPollIntervalMs: 0 });
    const before = pad.getState().layers[0]?.[0];
    const res = await pad.updateKeyBinding(0, 0, {
      label: "Oops",
      keycode: "KC_DOES_NOT_EXIST",
      macroText: "",
    });
    expect(res.ok).toBe(false);
    // State must stay completely unchanged on validation failure (PROG-064)
    expect(pad.getState().layers[0]?.[0]).toEqual(before);
  });

  it("supports standard QMK basic, modifier, layer, macro, and 16-bit hex keycodes", () => {
    expect(resolveQmkKeycode("KC_NO")).toEqual({ ok: true, code: 0x0000, normalized: "KC_NO" });
    expect(resolveQmkKeycode("KC_A")).toEqual({ ok: true, code: 0x0004, normalized: "KC_A" });
    expect(resolveQmkKeycode("KC_SPC")).toEqual({ ok: true, code: 0x002c, normalized: "KC_SPC" });
    expect(resolveQmkKeycode("LCTL(KC_C)")).toEqual({ ok: true, code: 0x0106, normalized: "LCTL(KC_C)" });
    expect(resolveQmkKeycode("LCTL(LSFT(KC_V))")).toEqual({
      ok: true,
      code: 0x0319,
      normalized: "LCTL(LSFT(KC_V))",
    });
    expect(resolveQmkKeycode("MO(1)")).toEqual({ ok: true, code: 0x5221, normalized: "MO(1)" });
    expect(resolveQmkKeycode("LT(2, KC_ESC)")).toEqual({
      ok: true,
      code: 0x4229,
      normalized: "LT(2, KC_ESC)",
    });
    expect(resolveQmkKeycode("MACRO_3")).toEqual({ ok: true, code: 0x7703, normalized: "MACRO_3" });
    expect(resolveQmkKeycode("0x7c00")).toEqual({ ok: true, code: 0x7c00, normalized: "0x7C00" });

    const packet = buildVialSetKeycodePacket(0, 1, "LCTL(KC_C)");
    expect(packet[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE);
    expect(packet[4]).toBe(0x01);
    expect(packet[5]).toBe(0x06);
  });

  it("encodes VIA macro buffers into <= 28-byte 0x0F packets and transmits them on WebHID save", async () => {
    expect(VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER).toBe(0x0f);
    expect(VIA_CMD_EEPROM_RESET).toBe(0x0a);

    const longMacro = "npm run typecheck && npm test && npm run build";
    const encoded = encodeViaMacroBuffer(["echo hi", longMacro]);
    expect(encoded.ok).toBe(true);
    if (!encoded.ok) return;
    expect(encoded.bytes[encoded.bytes.length - 1]).toBe(0x00);

    const packets = buildViaMacroSetBufferPackets(encoded.bytes);
    expect(packets.length).toBeGreaterThanOrEqual(2);
    expect(packets[0]?.[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER);
    expect(packets[0]?.[1]).toBe(0x00);
    expect(packets[0]?.[2]).toBe(0x00);
    expect(packets[0]?.[3]).toBe(VIA_MACRO_CHUNK_MAX_BYTES);

    // Reject NUL/non-ASCII macro text cleanly
    expect(encodeViaMacroBuffer(["ok", "bad\u0000text"]).ok).toBe(false);
    expect(encodeViaMacroBuffer(["emoji 🚀"]).ok).toBe(false);

    const { device, sentReports } = createFakeHidDevice();
    const restoreNav = mockNavigatorHid(device);
    try {
      const pad = new OwOPadController({ matrixPollIntervalMs: 0 });
      const connected = await pad.connectWebHid();
      expect(connected.ok).toBe(true);
      sentReports.length = 0;

      const saveRes = await pad.updateKeyBinding(0, 2, {
        label: "Run CI",
        keycode: "MACRO_1",
        macroText: longMacro,
      });
      expect(saveRes.ok).toBe(true);
      expect(pad.getState().macros.length).toBe(OWO_PAD_MACRO_SLOT_COUNT);
      expect(pad.getState().macros[1]).toBe(longMacro);

      // First packet sets keycode 0x7701; remaining packets write VIA macro buffer (0x0F)
      expect(sentReports[0]?.[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE);
      expect(sentReports[0]?.[4]).toBe(0x77);
      expect(sentReports[0]?.[5]).toBe(0x01);

      const macroPackets = sentReports.slice(1);
      expect(macroPackets.length).toBeGreaterThanOrEqual(2);
      const reassembled: number[] = [];
      for (const pkt of macroPackets) {
        expect(pkt[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER);
        const offset = ((pkt[1] ?? 0) << 8) | (pkt[2] ?? 0);
        const size = pkt[3] ?? 0;
        expect(offset).toBe(reassembled.length);
        expect(size).toBeGreaterThan(0);
        expect(size).toBeLessThanOrEqual(VIA_MACRO_CHUNK_MAX_BYTES);
        for (let i = 0; i < size; i += 1) {
          reassembled.push(pkt[4 + i] ?? 0);
        }
      }
      // Slot 0 is empty -> leading 0x00, slot 1 is longMacro + 0x00
      const decodedSlot1 = new TextDecoder().decode(new Uint8Array(reassembled.slice(1, 1 + longMacro.length)));
      expect(decodedSlot1).toBe(longMacro);
      expect(reassembled[1 + longMacro.length]).toBe(0x00);

      // EEPROM reset uses canonical VIA 0x0A (never 0x0B bootloader jump)
      sentReports.length = 0;
      const resetRes = await pad.resetDefaults();
      expect(resetRes.ok).toBe(true);
      expect(sentReports[0]?.[0]).toBe(VIA_CMD_EEPROM_RESET);
      await pad.disconnectWebHid();
    } finally {
      restoreNav();
    }
  });
});

describe("Finding #7 — Canonical VialRGB effect IDs & VIA switch matrix polling", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("maps OwO RGB modes to real vial-qmk vialrgb_effects.inc IDs (0=OFF, 2=SOLID, 6=BREATHING)", () => {
    expect(VIALRGB_EFFECT_OFF).toBe(0);
    expect(VIALRGB_EFFECT_SOLID_COLOR).toBe(2);
    expect(VIALRGB_EFFECT_BREATHING).toBe(6);

    const offPkt = buildVialRgbModePacket({ mode: "off", colorHex: "#7C5CFF", brightnessPercent: 80 });
    expect(offPkt[0]).toBe(VIA_CMD_LIGHTING_SET_VALUE);
    expect(offPkt[1]).toBe(VIALRGB_CMD_MODE);
    expect(offPkt[2]).toBe(VIALRGB_EFFECT_OFF);
    expect(offPkt[7]).toBe(0);

    for (const solidMode of ["solid", "follow_avatar", "pad_sync", "uwu_match"] as const) {
      const pkt = buildVialRgbModePacket({ mode: solidMode, colorHex: "#7C5CFF", brightnessPercent: 80 });
      expect(pkt[2]).toBe(VIALRGB_EFFECT_SOLID_COLOR);
      expect(pkt[3]).toBe(0);
    }

    for (const animMode of ["breathe", "pulse"] as const) {
      const pkt = buildVialRgbModePacket({ mode: animMode, colorHex: "#7C5CFF", brightnessPercent: 80 });
      expect(pkt[2]).toBe(VIALRGB_EFFECT_BREATHING);
      expect(pkt[3]).toBe(0);
    }
  });

  it("polls VIA [0x02, 0x03] and reads switch matrix mask at byte 2 (ignoring legacy 2-byte reports)", async () => {
    vi.useFakeTimers();
    const pollPacket = buildViaPollMatrixStatePacket();
    expect(pollPacket.length).toBe(32);
    expect(pollPacket[0]).toBe(VIA_CMD_GET_KEYBOARD_VALUE);
    expect(pollPacket[1]).toBe(VIA_KB_VALUE_SWITCH_MATRIX_STATE);

    const { device, sentReports, emitReport } = createFakeHidDevice();
    const restoreNav = mockNavigatorHid(device);
    try {
      const pad = new OwOPadController({ matrixPollIntervalMs: 50 });
      const connected = await pad.connectWebHid();
      expect(connected.ok).toBe(true);

      // Advance timer -> sends [0x02, 0x03] poll packet
      await vi.advanceTimersByTimeAsync(55);
      expect(
        sentReports.some(
          (pkt) => pkt[0] === VIA_CMD_GET_KEYBOARD_VALUE && pkt[1] === VIA_KB_VALUE_SWITCH_MATRIX_STATE,
        ),
      ).toBe(true);

      // Legacy malformed [0x02, 0b111] without subcommand 0x03 must be ignored
      emitReport(new Uint8Array([0x02, 0b111]));
      expect(pad.getState().pressedKeys).toEqual([false, false, false]);

      // Canonical VIA response [0x02, 0x03, 0b110] updates keys 1 and 2
      const stateUpdates = vi.fn();
      const unsub = pad.subscribe(stateUpdates);
      stateUpdates.mockClear();

      emitReport(new Uint8Array([0x02, 0x03, 0b110]));
      expect(pad.getState().pressedKeys).toEqual([false, true, true]);
      expect(stateUpdates).toHaveBeenCalledTimes(1);

      // Identical repeat poll response must not spam subscriber notifications
      emitReport(new Uint8Array([0x02, 0x03, 0b110]));
      expect(stateUpdates).toHaveBeenCalledTimes(1);

      unsub();
      await pad.disconnectWebHid();

      // Polling must stop after disconnect
      const countAfterDisconnect = sentReports.length;
      await vi.advanceTimersByTimeAsync(200);
      expect(sentReports.length).toBe(countAfterDisconnect);
    } finally {
      restoreNav();
    }
  });
});

describe("Finding #14 — ADR-0012 5-pin resistive POGO_DOCK_ID geometry & diagnostics", () => {
  it("locks 5-pin pogo geometry at Z_pogo = 10.17 mm (2.54 mm pitch) on Terminal & Pad", () => {
    expect(TERMINAL_DIMENSIONS_MM.pogoPinCount).toBe(5);
    expect(TERMINAL_DIMENSIONS_MM.pogoCenterZ).toBe(10.17);
    expect(TERMINAL_DIMENSIONS_MM.pogoPitchMm).toBe(2.54);

    expect(PAD_DIMENSIONS_MM.pogoPinCount).toBe(5);
    expect(PAD_DIMENSIONS_MM.pogoCenterZ).toBe(10.17);
    expect(PAD_DIMENSIONS_MM.pogoPitchMm).toBe(2.54);
  });

  it("reports Docked (5-pin ID) instead of superseded Hall sensor in diagnostics", () => {
    const dockedDiag = buildDiagnosticsSummary({
      connectionMode: "virtual",
      connectionLabel: "Virtual",
      deviceInfo: null,
      activeAvatar: "idle",
      subtitle: "",
      defaultAvatar: "idle",
      cardActive: false,
      statusCard: null,
      amoledBrightness: 200,
      audioVolume: 70,
      audioMuted: false,
      audioRailReady: true,
      audioActive: false,
      lastFoleyClipId: null,
      lastFoleyTimestampMs: 0,
      rgbMode: "follow_avatar",
      rgbColor: "#7C5CFF",
      rgbBrightness: 65,
      rgbSpeed: 50,
      rgbCapMa: 180,
      rgbEstMa: 84,
      rgbClamped: false,
      leds: [],
      hasTelemetryLeds: false,
      padDocked: true,
      wifiEnabled: false,
      wifiConfigured: false,
      assets: [],
      lastWireStatus: "Ready",
    });
    expect(dockedDiag.dock).toBe("Docked (5-pin ID)");
    expect(dockedDiag.dock).not.toMatch(/hall/i);
  });
});

describe("Finding #15 — Modular UI helpers: RGB slider throttling & WAV filename sanitization", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("coalesces rapid RGB color input drags with leading + trailing throttle (~20 Hz)", () => {
    vi.useFakeTimers();
    let now = 1000;
    let latestValue = "#000000";
    const sentValues: string[] = [];
    const throttled = createLeadingTrailingThrottle(
      () => {
        sentValues.push(latestValue);
      },
      50,
      () => now,
    );

    // 10 rapid drag events over 18 ms -> only 1 leading call immediately
    for (let i = 0; i < 10; i += 1) {
      latestValue = `#00000${i}`;
      throttled.trigger();
      now += 2;
    }
    expect(sentValues).toEqual(["#000000"]);

    // Advance past 50 ms cooldown -> trailing call delivers final color #000009
    now += 50;
    vi.advanceTimersByTime(50);
    expect(sentValues).toEqual(["#000000", "#000009"]);

    throttled.cancel();
  });

  it("sanitizes non-ASCII / emoji WAV filenames to a meaningful fallback asset ID", () => {
    expect(sanitizeWavAssetId("", "🔔.wav")).toBe("custom_clip");
    expect(sanitizeWavAssetId("", "___!!!___.wav")).toBe("custom_clip");
    expect(sanitizeWavAssetId("", "My Cool Chime!.wav")).toBe("My_Cool_Chime");
    expect(sanitizeWavAssetId("explicit_id", "🔔.wav")).toBe("explicit_id");
  });
});

describe("Finding #17 — AMOLED canvas dirty-flag & animation frame pacing", () => {
  it("skips redraws/GPU uploads on static Status Cards and redraws immediately on content changes", () => {
    const scheduler = new AmoledFrameScheduler(42);
    const staticCardState = {
      cardActive: true,
      statusCard: {
        title: "Build #42",
        lines: ["All green"],
        progress: 75,
        accent: "#22C55E",
        monoSnippet: "npm run ci",
      },
      activeAvatar: "idle" as const,
      subtitle: "",
      amoledBrightness: 200,
      audioMuted: false,
      audioVolume: 70,
    };

    // First frame draws; subsequent static frames at 60 FPS skip redraw completely
    expect(scheduler.shouldRender(staticCardState, 1000)).toBe(true);
    expect(scheduler.shouldRender(staticCardState, 1016)).toBe(false);
    expect(scheduler.shouldRender(staticCardState, 1033)).toBe(false);
    expect(scheduler.shouldRender(staticCardState, 5000)).toBe(false);

    // Changing progress triggers immediate redraw
    const updatedCard = {
      ...staticCardState,
      statusCard: { ...staticCardState.statusCard, progress: 100 },
    };
    expect(scheduler.shouldRender(updatedCard, 5016)).toBe(true);
    expect(scheduler.shouldRender(updatedCard, 5033)).toBe(false);

    // Switching to animated avatar redraws immediately, then paces at ~24 FPS (42 ms)
    const avatarState = { ...staticCardState, cardActive: false, statusCard: null };
    expect(scheduler.shouldRender(avatarState, 5050)).toBe(true);
    expect(scheduler.shouldRender(avatarState, 5066)).toBe(false);
    expect(scheduler.shouldRender(avatarState, 5082)).toBe(false);
    expect(scheduler.shouldRender(avatarState, 5092)).toBe(true);
  });
});

interface FakeElement {
  id?: string;
  tagName: string;
  type?: string;
  value: string;
  textContent: string;
  innerHTML: string;
  className: string;
  hidden: boolean;
  disabled: boolean;
  href: string;
  scrollTop: number;
  scrollHeight: number;
  style: Record<string, string>;
  children: FakeElement[];
  classList: { toggle(name: string, force?: boolean): void; active: Set<string> };
  listeners: Map<string, Array<(event: { target: FakeElement }) => void>>;
  addEventListener(type: string, listener: (event: { target: FakeElement }) => void): void;
  dispatch(type: string): void;
  appendChild(child: FakeElement): FakeElement;
  append(...children: FakeElement[]): void;
  focus(): void;
  remove(): void;
}

function createFakeElement(tagName: string, initialValue: string = ""): FakeElement {
  const active = new Set<string>();
  const listeners = new Map<string, Array<(event: { target: FakeElement }) => void>>();
  const el: FakeElement = {
    tagName,
    value: initialValue,
    textContent: "",
    innerHTML: "",
    className: "",
    hidden: false,
    disabled: false,
    href: "",
    scrollTop: 0,
    scrollHeight: 0,
    style: {},
    children: [],
    classList: {
      active,
      toggle(name: string, force?: boolean): void {
        if (force === undefined) {
          if (active.has(name)) active.delete(name);
          else active.add(name);
        } else if (force) {
          active.add(name);
        } else {
          active.delete(name);
        }
      },
    },
    listeners,
    addEventListener(type, listener) {
      const list = listeners.get(type) ?? [];
      list.push(listener);
      listeners.set(type, list);
    },
    dispatch(type) {
      for (const listener of listeners.get(type) ?? []) {
        listener({ target: el });
      }
    },
    appendChild(child) {
      el.children.push(child);
      return child;
    },
    append(...children) {
      el.children.push(...children);
    },
    focus() {},
    remove() {},
  };
  return el;
}

function installFakeDocument(elementsById: Record<string, FakeElement>): () => void {
  const originalDocument = (globalThis as { document?: unknown }).document;
  Object.defineProperty(globalThis, "document", {
    configurable: true,
    value: {
      activeElement: null,
      getElementById: (id: string) => elementsById[id] ?? null,
      createElement: (tag: string) => createFakeElement(tag),
    },
  });
  return () => {
    if (originalDocument === undefined) {
      delete (globalThis as { document?: unknown }).document;
    } else {
      Object.defineProperty(globalThis, "document", {
        configurable: true,
        value: originalDocument,
      });
    }
  };
}

describe("Modularized UI panel controllers (Finding #14 & #15)", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("mountRgbPanel throttles rapid #rgb-color input drags instead of flooding setAmbientRgb", () => {
    vi.useFakeTimers();
    const elements: Record<string, FakeElement> = {
      "toast-region": createFakeElement("div"),
      "rgb-mode-grid": createFakeElement("div"),
      "rgb-color": createFakeElement("input", "#7C5CFF"),
      "rgb-hex-input": createFakeElement("input", "#7C5CFF"),
      "rgb-brightness": createFakeElement("input", "65"),
      "rgb-brightness-val": createFakeElement("span"),
      "rgb-speed": createFakeElement("input", "50"),
      "rgb-speed-val": createFakeElement("span"),
      "rgb-cap-ma": createFakeElement("input", "180"),
      "rgb-cap-ma-val": createFakeElement("span"),
      "rgb-power-readout": createFakeElement("span"),
      "rgb-power-fill": createFakeElement("div"),
      "rgb-clamp-note": createFakeElement("p"),
      "sync-pad-rgb-btn": createFakeElement("button"),
    };
    const restoreDoc = installFakeDocument(elements);
    try {
      const terminalController = new OwoTerminalController();
      const setRgbSpy = vi.spyOn(terminalController, "setAmbientRgb").mockResolvedValue({
        ok: true,
        value: { ok: true, seq: 1 },
      });

      const panel = mountRgbPanel({ terminalController, onSyncPadRgb: vi.fn() });
      const colorInput = elements["rgb-color"]!;

      for (let i = 0; i < 8; i += 1) {
        colorInput.value = `#11223${i}`;
        colorInput.dispatch("input");
        vi.advanceTimersByTime(4);
      }

      // 8 drags in 32 ms must coalesce to just 1 leading call
      expect(setRgbSpy).toHaveBeenCalledTimes(1);
      expect(setRgbSpy).toHaveBeenLastCalledWith(expect.objectContaining({ color: "#112230" }));

      // Trailing edge flushes the final dragged color (#112237)
      vi.advanceTimersByTime(RGB_SLIDER_THROTTLE_INTERVAL_MS);
      expect(setRgbSpy).toHaveBeenCalledTimes(2);
      expect(setRgbSpy).toHaveBeenLastCalledWith(expect.objectContaining({ color: "#112237" }));

      panel.dispose();
    } finally {
      restoreDoc();
    }
  });

  it("mountSystemPanel renders ADR-0012 Docked (5-pin ID) into #diagnostics-list", () => {
    const elements: Record<string, FakeElement> = {
      "toast-region": createFakeElement("div"),
      "diagnostics-list": createFakeElement("dl"),
      "refresh-info-btn": createFakeElement("button"),
      "wifi-status-text": createFakeElement("span"),
      "wifi-ssid": createFakeElement("input"),
      "wifi-password": createFakeElement("input"),
      "save-wifi-btn": createFakeElement("button"),
      "clear-wifi-btn": createFakeElement("button"),
      "flash-firmware-btn": createFakeElement("button"),
      "release-summary": createFakeElement("p"),
      "release-download-link": createFakeElement("a"),
      "flash-log": createFakeElement("pre"),
      "flash-progress-text": createFakeElement("span"),
      "check-release-btn": createFakeElement("button"),
      "firmware-bin-input": createFakeElement("input"),
      "wipe-modal": createFakeElement("div"),
      "wipe-confirm-input": createFakeElement("input"),
      "execute-wipe-btn": createFakeElement("button"),
      "wipe-modal-feedback": createFakeElement("p"),
      "open-wipe-modal-btn": createFakeElement("button"),
      "cancel-wipe-btn": createFakeElement("button"),
    };
    const restoreDoc = installFakeDocument(elements);
    try {
      const terminalController = new OwoTerminalController();
      const panel = mountSystemPanel({ terminalController });
      panel.render(terminalController.getState());

      const diagItems = elements["diagnostics-list"]!.children;
      const dockRow = diagItems.find((item) => item.children[0]?.textContent === "OwO Pad dock");
      expect(dockRow?.children[1]?.textContent).toBe("Docked (5-pin ID)");
    } finally {
      restoreDoc();
    }
  });

  it("mountPadPanel rejects invalid keycode with error toast and updates macro slot cleanly", async () => {
    const elements: Record<string, FakeElement> = {
      "toast-region": createFakeElement("div"),
      "pad-layer-tabs": createFakeElement("div"),
      "pad-keys-visual": createFakeElement("div"),
      "pad-keycode-list": createFakeElement("datalist"),
      "connect-pad-btn": createFakeElement("button"),
      "disconnect-pad-btn": createFakeElement("button"),
      "save-pad-key-btn": createFakeElement("button"),
      "pad-sync-now-btn": createFakeElement("button"),
      "pad-reset-defaults-btn": createFakeElement("button"),
      "pad-connection-label": createFakeElement("span"),
      "pad-event-note": createFakeElement("p"),
      "pad-key-label": createFakeElement("input", "BadKey"),
      "pad-key-code": createFakeElement("input", "KC_INVALID"),
      "pad-key-macro": createFakeElement("input", ""),
      "pad-rgb-readout": createFakeElement("span"),
    };
    const restoreDoc = installFakeDocument(elements);
    try {
      const padController = new OwOPadController({ matrixPollIntervalMs: 0 });
      const panel = mountPadPanel({ padController, onSyncPadRgb: vi.fn() });
      panel.render(padController.getState());

      elements["pad-key-code"]!.value = "KC_INVALID";
      elements["save-pad-key-btn"]!.dispatch("click");
      await Promise.resolve();
      await Promise.resolve();

      // Must show error toast and leave key 0 as KC_F13
      const toasts = elements["toast-region"]!.children;
      expect(toasts.some((t) => t.className.includes("toast--error"))).toBe(true);
      expect(padController.getState().keys[0]?.keycode).toBe("KC_F13");

      // Valid MACRO_0 save updates macro slot 0
      elements["pad-key-label"]!.value = "CI";
      elements["pad-key-code"]!.value = "MACRO_0";
      elements["pad-key-macro"]!.value = "npm run ci";
      elements["save-pad-key-btn"]!.dispatch("click");
      await Promise.resolve();
      await Promise.resolve();

      expect(padController.getState().keys[0]?.keycode).toBe("MACRO_0");
      expect(padController.getState().macros[0]).toBe("npm run ci");
    } finally {
      restoreDoc();
    }
  });
});

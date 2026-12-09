import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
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
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE,
  VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER,
  VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE,
  VIA_CMD_EEPROM_RESET,
  VIA_CMD_GET_KEYBOARD_VALUE,
  VIA_CMD_LIGHTING_SET_VALUE,
  VIA_KB_VALUE_SWITCH_MATRIX_STATE,
  VIA_MACRO_BUFFER_MAX_BYTES,
  VIA_MACRO_CHUNK_MAX_BYTES,
  buildViaMacroSetBufferPackets,
  buildViaPollMatrixStatePacket,
  buildVialRgbModePacket,
  buildVialSetKeycodePacket,
  decodeViaMacroBuffer,
  encodeViaMacroBuffer,
  resolveQmkKeycode,
  type BrowserHidDeviceLike,
} from "../src/core.js";
import { BrowserFoleyPreviewer } from "../src/foley-audio-preview.js";
import type { WebSerialByteLink } from "../src/serial-adapter.js";
import { OwoTerminalController } from "../src/terminal-controller.js";
import { mountDisplayPanel } from "../src/ui/display-panel.js";
import { initializeTabs } from "../src/ui/dom.js";
import { mountFoleyPanel, sanitizeWavAssetId } from "../src/ui/foley-panel.js";
import { mountPadPanel } from "../src/ui/pad-panel.js";
import { RGB_SLIDER_THROTTLE_INTERVAL_MS, mountRgbPanel } from "../src/ui/rgb-panel.js";
import { buildDiagnosticsSummary, mountSystemPanel } from "../src/ui/system-panel.js";
import { createLeadingTrailingThrottle } from "../src/ui/throttle.js";

function createFakeHidDevice(options: { readonly initialMacroEeprom?: Uint8Array } = {}) {
  const sentReports: Uint8Array[] = [];
  const listeners = new Set<(event: { data: DataView }) => void>();
  const macroEeprom = options.initialMacroEeprom
    ? options.initialMacroEeprom.slice()
    : new Uint8Array(128);

  const emitReport = (bytes: Uint8Array): void => {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    for (const listener of listeners) {
      listener({ data: view });
    }
  };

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
      const copy = view.slice();
      sentReports.push(copy);

      // Simulate vial-qmk quantum/via.c responses for 0x0D (macro buffer size) and 0x0E (macro buffer read)
      const cmd = copy[0];
      if (cmd === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE) {
        const reply = new Uint8Array(32);
        reply[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE;
        reply[1] = (macroEeprom.length >>> 8) & 0xff;
        reply[2] = macroEeprom.length & 0xff;
        queueMicrotask(() => emitReport(reply));
      } else if (cmd === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER) {
        const offset = ((copy[1] ?? 0) << 8) | (copy[2] ?? 0);
        const size = copy[3] ?? 0;
        const reply = new Uint8Array(32);
        reply[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER;
        reply[1] = (offset >>> 8) & 0xff;
        reply[2] = offset & 0xff;
        reply[3] = size;
        reply.set(macroEeprom.subarray(offset, offset + size), 4);
        queueMicrotask(() => emitReport(reply));
      } else if (cmd === VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER) {
        const offset = ((copy[1] ?? 0) << 8) | (copy[2] ?? 0);
        const size = copy[3] ?? 0;
        macroEeprom.set(copy.subarray(4, 4 + size), offset);
      }
    }),
    addEventListener: (_type, listener) => {
      listeners.add(listener);
    },
    removeEventListener: (_type, listener) => {
      listeners.delete(listener);
    },
  };
  return { device, sentReports, emitReport, macroEeprom };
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

  it("rejects unknown, out-of-range, and malformed keycodes with exact errors and unchanged state", async () => {
    const unknown = resolveQmkKeycode("KC_NOT_A_REAL_KEY");
    expect(unknown.ok).toBe(false);
    if (!unknown.ok) expect(unknown.message).toMatch(/Unknown QMK\/Vial keycode/i);

    const empty = resolveQmkKeycode("");
    expect(empty.ok).toBe(false);
    if (!empty.ok) expect(empty.message).toMatch(/cannot be empty/i);

    // Boundary pair: 0xFFFF passes, 0x10000 fails
    expect(resolveQmkKeycode("0xFFFF")).toEqual({ ok: true, code: 0xffff, normalized: "0xFFFF" });
    const hexTooLarge = resolveQmkKeycode("0x10000");
    expect(hexTooLarge.ok).toBe(false);
    if (!hexTooLarge.ok) expect(hexTooLarge.message).toMatch(/Invalid hex keycode/i);

    const hexBad = resolveQmkKeycode("0xZZZZ");
    expect(hexBad.ok).toBe(false);
    if (!hexBad.ok) expect(hexBad.message).toMatch(/Invalid hex keycode/i);

    // Boundary pair: MO(3) passes, MO(4) fails
    expect(resolveQmkKeycode("MO(3)")).toEqual({ ok: true, code: 0x5223, normalized: "MO(3)" });
    const badLayer = resolveQmkKeycode("MO(4)");
    expect(badLayer.ok).toBe(false);
    if (!badLayer.ok) expect(badLayer.message).toMatch(/out of range/i);

    // Boundary pair: MACRO_15 passes, MACRO_16 fails
    expect(resolveQmkKeycode("MACRO_15")).toEqual({ ok: true, code: 0x770f, normalized: "MACRO_15" });
    const badMacro = resolveQmkKeycode("MACRO_16");
    expect(badMacro.ok).toBe(false);
    if (!badMacro.ok) expect(badMacro.message).toMatch(/Unknown QMK\/Vial keycode/i);

    // Mixed left+right modifiers rejected
    const mixedMods = resolveQmkKeycode("LCTL(RALT(KC_A))");
    expect(mixedMods.ok).toBe(false);
    if (!mixedMods.ok) expect(mixedMods.message).toMatch(/Cannot combine left and right modifiers/i);

    expect(() => buildVialSetKeycodePacket(0, 0, "KC_BOGUS")).toThrow(/Unknown QMK\/Vial keycode/i);

    const pad = new OwOPadController({ matrixPollIntervalMs: 0 });
    const before = pad.getState().layers[0]?.[0];
    const res = await pad.updateKeyBinding(0, 0, {
      label: "Oops",
      keycode: "KC_DOES_NOT_EXIST",
      macroText: "",
    });
    expect(res.ok).toBe(false);
    if (!res.ok) expect(res.message).toMatch(/Unknown QMK\/Vial keycode/i);
    expect(pad.getState().layers[0]?.[0]).toEqual(before);

    // Out-of-bounds keyIndex must be rejected cleanly before state mutation (PROG-064)
    const badKeyIndex = await pad.updateKeyBinding(0, 99 as 0, {
      label: "OOB",
      keycode: "KC_A",
      macroText: "",
    });
    expect(badKeyIndex.ok).toBe(false);
    if (!badKeyIndex.ok) expect(badKeyIndex.message).toMatch(/Invalid OwO Pad key index/i);
    expect(pad.getState().layers[0]?.length).toBe(3);
  });

  it("supports standard QMK basic, modifier, layer, macro, uppercase 0X hex, and wrapped hex keycodes", () => {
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
    expect(resolveQmkKeycode("0X7C00")).toEqual({ ok: true, code: 0x7c00, normalized: "0x7C00" });
    expect(resolveQmkKeycode("LCTL(0x0004)")).toEqual({
      ok: true,
      code: 0x0104,
      normalized: "LCTL(0x0004)",
    });
    expect(resolveQmkKeycode("LT(1, 0x0029)")).toEqual({
      ok: true,
      code: 0x4129,
      normalized: "LT(1, 0x0029)",
    });

    const packet = buildVialSetKeycodePacket(0, 1, "LCTL(KC_C)");
    expect(packet[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE);
    expect(packet[4]).toBe(0x01);
    expect(packet[5]).toBe(0x06);
  });

  it("hydrates existing hardware macros via 0x0D/0x0E, preserves sibling slots, writes 0x0F before 0x05, and bounds EEPROM size", async () => {
    expect(VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER).toBe(0x0f);
    expect(VIA_CMD_EEPROM_RESET).toBe(0x0a);

    // ASCII boundary pairs: 0x20/0x7E allowed, 0x1F/0x7F rejected; 16 slots allowed, 17 rejected
    expect(encodeViaMacroBuffer([" ~"]).ok).toBe(true);
    const lowCtrl = encodeViaMacroBuffer(["bad\x1fchar"]);
    expect(lowCtrl.ok).toBe(false);
    if (!lowCtrl.ok) expect(lowCtrl.message).toMatch(/unsupported character/i);
    const delChar = encodeViaMacroBuffer(["bad\x7fchar"]);
    expect(delChar.ok).toBe(false);
    if (!delChar.ok) expect(delChar.message).toMatch(/unsupported character/i);
    const tooManySlots = encodeViaMacroBuffer(Array.from({ length: 17 }, () => ""));
    expect(tooManySlots.ok).toBe(false);
    if (!tooManySlots.ok) expect(tooManySlots.message).toMatch(/at most 16 macro slots/i);
    expect(() => buildViaMacroSetBufferPackets(new Uint8Array(VIA_MACRO_BUFFER_MAX_BYTES + 1))).toThrow(
      /16-bit offset ceiling/i,
    );

    // Pre-populate simulated keyboard EEPROM with an existing MACRO_0 ("git status")
    const seeded = encodeViaMacroBuffer(["git status"]);
    expect(seeded.ok).toBe(true);
    if (!seeded.ok) return;
    const eeprom = new Uint8Array(96);
    eeprom.set(seeded.bytes, 0);

    const { device, sentReports, macroEeprom } = createFakeHidDevice({ initialMacroEeprom: eeprom });
    const restoreNav = mockNavigatorHid(device);
    try {
      const pad = new OwOPadController({ matrixPollIntervalMs: 0 });
      expect((await pad.connectWebHid()).ok).toBe(true);
      sentReports.length = 0;

      const longMacro = "npm run typecheck && npm test && npm run build";
      const saveRes = await pad.updateKeyBinding(0, 2, {
        label: "Run CI",
        keycode: "MACRO_1",
        macroText: longMacro,
      });
      expect(saveRes.ok).toBe(true);
      expect(pad.getState().macros.length).toBe(OWO_PAD_MACRO_SLOT_COUNT);
      // Pre-existing MACRO_0 MUST survive untouched on both state and keyboard EEPROM
      expect(pad.getState().macros[0]).toBe("git status");
      expect(pad.getState().macros[1]).toBe(longMacro);
      const decodedEeprom = decodeViaMacroBuffer(macroEeprom);
      expect(decodedEeprom[0]).toBe("git status");
      expect(decodedEeprom[1]).toBe(longMacro);

      // Verify packet ordering: 0x0D size -> 0x0E reads -> 0x0F macro writes -> 0x05 keycode bind LAST
      expect(sentReports[0]?.[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE);
      expect(sentReports.some((p) => p[0] === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER)).toBe(true);
      const firstSetIdx = sentReports.findIndex((p) => p[0] === VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER);
      const keycodeIdx = sentReports.findIndex((p) => p[0] === VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE);
      expect(firstSetIdx).toBeGreaterThan(0);
      expect(keycodeIdx).toBeGreaterThan(firstSetIdx);
      expect(sentReports[keycodeIdx]?.[4]).toBe(0x77);
      expect(sentReports[keycodeIdx]?.[5]).toBe(0x01);

      // Verify chunks are <= 28 bytes
      const setPackets = sentReports.filter((p) => p[0] === VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER);
      expect(setPackets.length).toBeGreaterThanOrEqual(2);
      for (const pkt of setPackets) {
        expect(pkt[3]).toBeGreaterThan(0);
        expect(pkt[3]).toBeLessThanOrEqual(VIA_MACRO_CHUNK_MAX_BYTES);
      }

      // Oversized macro exceeding 96-byte device EEPROM must be rejected before any 0x0F write
      sentReports.length = 0;
      const oversizeRes = await pad.updateKeyBinding(0, 2, {
        label: "Too Big",
        keycode: "MACRO_2",
        macroText: "x".repeat(90),
      });
      expect(oversizeRes.ok).toBe(false);
      if (!oversizeRes.ok) expect(oversizeRes.message).toMatch(/exceeds device EEPROM limit/i);
      expect(sentReports.length).toBe(0);

      // EEPROM reset uses canonical VIA 0x0A (never 0x0B bootloader jump)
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

  it("maps OwO RGB modes to real vial-qmk vialrgb_effects.inc IDs (0=OFF, 2=SOLID, 6=BREATHING) and rejects NaN", () => {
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

    expect(() =>
      buildVialRgbModePacket({ mode: "solid", colorHex: "#7C5CFF", brightnessPercent: Number.NaN }),
    ).toThrow(/Invalid VialRGB brightnessPercent/i);
  });

  it("polls VIA [0x02, 0x03], reads switch matrix mask at byte 2, and stops polling cleanly on disconnect", async () => {
    vi.useFakeTimers();
    const pollPacket = buildViaPollMatrixStatePacket();
    expect(pollPacket.length).toBe(32);
    expect(pollPacket[0]).toBe(VIA_CMD_GET_KEYBOARD_VALUE);
    expect(pollPacket[1]).toBe(VIA_KB_VALUE_SWITCH_MATRIX_STATE);

    const { device, sentReports, emitReport } = createFakeHidDevice();
    const restoreNav = mockNavigatorHid(device);
    try {
      const pad = new OwOPadController({ matrixPollIntervalMs: 50 });
      expect((await pad.connectWebHid()).ok).toBe(true);

      // Re-selecting the same open device keeps it open (never closes itself)
      expect((await pad.connectWebHid()).ok).toBe(true);
      expect(device.close).not.toHaveBeenCalled();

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
    const controller = new OwoTerminalController();
    const dockedDiag = buildDiagnosticsSummary(controller.getState());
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

    for (let i = 0; i < 10; i += 1) {
      latestValue = `#00000${i}`;
      throttled.trigger();
      now += 2;
    }
    expect(sentValues).toEqual(["#000000"]);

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
  it("skips redraws/GPU uploads on static Status Cards, invalidates on reset, and paces animated avatars", () => {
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

    expect(scheduler.shouldRender(staticCardState, 1000)).toBe(true);
    expect(scheduler.shouldRender(staticCardState, 1016)).toBe(false);
    expect(scheduler.shouldRender(staticCardState, 5000)).toBe(false);

    // Async font ready reset forces one fresh redraw of the static card
    scheduler.reset();
    expect(scheduler.shouldRender(staticCardState, 5016)).toBe(true);
    expect(scheduler.shouldRender(staticCardState, 5032)).toBe(false);

    const updatedCard = {
      ...staticCardState,
      statusCard: { ...staticCardState.statusCard, progress: 100 },
    };
    expect(scheduler.shouldRender(updatedCard, 5048)).toBe(true);
    expect(scheduler.shouldRender(updatedCard, 5064)).toBe(false);

    const avatarState = { ...staticCardState, cardActive: false, statusCard: null };
    expect(scheduler.shouldRender(avatarState, 5080)).toBe(true);
    expect(scheduler.shouldRender(avatarState, 5096)).toBe(false);
    expect(scheduler.shouldRender(avatarState, 5122)).toBe(true);
  });
});

interface FakeElement {
  id?: string;
  tagName: string;
  type: string;
  value: string;
  textContent: string;
  className: string;
  hidden: boolean;
  disabled: boolean;
  href: string;
  scrollTop: number;
  scrollHeight: number;
  files?: readonly { name: string; arrayBuffer(): Promise<ArrayBuffer> }[];
  style: Record<string, string>;
  children: FakeElement[];
  classList: { toggle(name: string, force?: boolean): void; active: Set<string> };
  listeners: Map<string, Array<(event: { target: FakeElement }) => void>>;
  addEventListener(type: string, listener: (event: { target: FakeElement }) => void): void;
  dispatch(type: string): void;
  appendChild(child: FakeElement): FakeElement;
  append(...children: FakeElement[]): void;
  replaceChildren(...children: FakeElement[]): void;
  focus(): void;
  remove(): void;
}

function createFakeElement(tagName: string, initialValue: string = "", type: string = ""): FakeElement {
  const active = new Set<string>();
  const listeners = new Map<string, Array<(event: { target: FakeElement }) => void>>();
  const el: FakeElement = {
    tagName,
    type,
    value: initialValue,
    textContent: "",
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
    addEventListener(eventType, listener) {
      const list = listeners.get(eventType) ?? [];
      list.push(listener);
      listeners.set(eventType, list);
    },
    dispatch(eventType) {
      for (const listener of listeners.get(eventType) ?? []) {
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
    replaceChildren(...children) {
      el.children = [...children];
    },
    focus() {},
    remove() {},
  };
  return el;
}

function getElement(elementsById: Record<string, FakeElement>, id: string): FakeElement {
  const element = elementsById[id];
  if (!element) {
    throw new Error(`Test fixture missing element #${id}`);
  }
  return element;
}

function installFakeDocument(elementsById: Record<string, FakeElement>) {
  const originalDocument = (globalThis as { document?: unknown }).document;
  const fakeDoc = {
    activeElement: null as FakeElement | null,
    getElementById: (id: string) => elementsById[id] ?? null,
    createElement: (tag: string) => createFakeElement(tag),
  };
  Object.defineProperty(globalThis, "document", {
    configurable: true,
    value: fakeDoc,
  });
  return {
    fakeDoc,
    restore(): void {
      if (originalDocument === undefined) {
        delete (globalThis as { document?: unknown }).document;
      } else {
        Object.defineProperty(globalThis, "document", {
          configurable: true,
          value: originalDocument,
        });
      }
    },
  };
}

describe("Modularized UI panel controllers (Finding #14 & #15)", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("mountRgbPanel throttles drags, cancels trailing write on mode click, and avoids mid-drag telemetry snap-back", () => {
    vi.useFakeTimers();
    const elements: Record<string, FakeElement> = {
      "toast-region": createFakeElement("div"),
      "rgb-mode-grid": createFakeElement("div"),
      "rgb-color": createFakeElement("input", "#7C5CFF", "color"),
      "rgb-hex-input": createFakeElement("input", "#7C5CFF", "text"),
      "rgb-brightness": createFakeElement("input", "65", "range"),
      "rgb-brightness-val": createFakeElement("span"),
      "rgb-speed": createFakeElement("input", "50", "range"),
      "rgb-speed-val": createFakeElement("span"),
      "rgb-cap-ma": createFakeElement("input", "180", "range"),
      "rgb-cap-ma-val": createFakeElement("span"),
      "rgb-power-readout": createFakeElement("span"),
      "rgb-power-fill": createFakeElement("div"),
      "rgb-clamp-note": createFakeElement("p"),
      "sync-pad-rgb-btn": createFakeElement("button"),
    };
    const { fakeDoc, restore } = installFakeDocument(elements);
    try {
      const terminalController = new OwoTerminalController();
      const setRgbSpy = vi.spyOn(terminalController, "setAmbientRgb").mockResolvedValue({
        ok: true,
        value: { ok: true, seq: 1 },
      });

      const panel = mountRgbPanel({ terminalController, onSyncPadRgb: vi.fn() });
      const colorInput = getElement(elements, "rgb-color");
      const hexInput = getElement(elements, "rgb-hex-input");
      fakeDoc.activeElement = colorInput;

      for (let i = 0; i < 8; i += 1) {
        colorInput.value = `#11223${i}`;
        colorInput.dispatch("input");
        vi.advanceTimersByTime(4);
      }

      // 25 Hz telemetry tick mid-drag must NOT snap #rgb-hex-input back to old color
      panel.render(terminalController.getState());
      expect(hexInput.value).toBe("#112237");

      expect(setRgbSpy).toHaveBeenCalledTimes(1);
      expect(setRgbSpy).toHaveBeenLastCalledWith(expect.objectContaining({ color: "#112230" }));

      // Trailing edge flushes final dragged color
      vi.advanceTimersByTime(RGB_SLIDER_THROTTLE_INTERVAL_MS);
      expect(setRgbSpy).toHaveBeenCalledTimes(2);
      expect(setRgbSpy).toHaveBeenLastCalledWith(expect.objectContaining({ color: "#112237" }));

      // Clicking a mode button cancels any pending trailing drag timer
      colorInput.value = "#AABBCC";
      colorInput.dispatch("input");
      colorInput.value = "#DDEEFF";
      colorInput.dispatch("input");
      setRgbSpy.mockClear();
      const firstModeButton = getElement(elements, "rgb-mode-grid").children[0];
      expect(firstModeButton).toBeDefined();
      firstModeButton?.dispatch("click");
      vi.advanceTimersByTime(RGB_SLIDER_THROTTLE_INTERVAL_MS * 2);
      expect(setRgbSpy).toHaveBeenCalledTimes(1);

      panel.dispose();
    } finally {
      restore();
    }
  });

  it("mountDisplayPanel renders active avatar and submits status cards", async () => {
    const elements: Record<string, FakeElement> = {
      "toast-region": createFakeElement("div"),
      "avatar-grid": createFakeElement("div"),
      "avatar-subtitle": createFakeElement("input", "Ship it"),
      "avatar-foley": createFakeElement("select", ""),
      "amoled-brightness": createFakeElement("input", "200", "range"),
      "amoled-brightness-val": createFakeElement("span"),
      "card-progress": createFakeElement("input", "80", "range"),
      "card-progress-val": createFakeElement("span"),
      "card-title": createFakeElement("input", "Release"),
      "card-lines": createFakeElement("textarea", "Line A\nLine B"),
      "card-accent": createFakeElement("input", "#22C55E", "color"),
      "card-mono": createFakeElement("input", "npm run ci"),
      "show-card-btn": createFakeElement("button"),
      "clear-card-btn": createFakeElement("button"),
    };
    const { restore } = installFakeDocument(elements);
    try {
      const terminalController = new OwoTerminalController();
      await terminalController.connectVirtual();
      const panel = mountDisplayPanel({
        terminalController,
        foleyPreviewer: new BrowserFoleyPreviewer(),
      });
      panel.render(terminalController.getState());
      expect(getElement(elements, "amoled-brightness-val").textContent).toBe("200 / 255");

      getElement(elements, "show-card-btn").dispatch("click");
      await new Promise((resolve) => setTimeout(resolve, 10));
      expect(terminalController.getState().cardActive).toBe(true);
      expect(terminalController.getState().statusCard?.title).toBe("Release");
      await terminalController.disconnect();
    } finally {
      restore();
    }
  });

  it("mountFoleyPanel renders volume/mute controls and handles file read rejection cleanly", async () => {
    const elements: Record<string, FakeElement> = {
      "toast-region": createFakeElement("div"),
      "stock-foley-list": createFakeElement("div"),
      "audio-volume": createFakeElement("input", "70", "range"),
      "audio-volume-val": createFakeElement("span"),
      "audio-mute-btn": createFakeElement("button"),
      "audio-stop-btn": createFakeElement("button"),
      "wav-file-input": createFakeElement("input"),
      "wav-asset-id": createFakeElement("input", ""),
      "upload-wav-btn": createFakeElement("button"),
      "generate-sample-wav-btn": createFakeElement("button"),
      "wav-upload-status": createFakeElement("p"),
      "uploaded-assets-list": createFakeElement("div"),
    };
    const { restore } = installFakeDocument(elements);
    try {
      const terminalController = new OwoTerminalController();
      const panel = mountFoleyPanel({
        terminalController,
        foleyPreviewer: new BrowserFoleyPreviewer(),
      });
      panel.render(terminalController.getState());
      expect(getElement(elements, "audio-volume-val").textContent).toBe("70%");

      getElement(elements, "wav-file-input").files = [
        {
          name: "broken.wav",
          arrayBuffer: async () => {
            throw new Error("disk unreadable");
          },
        },
      ];
      getElement(elements, "upload-wav-btn").dispatch("click");
      await Promise.resolve();
      await Promise.resolve();
      expect(getElement(elements, "wav-upload-status").textContent).toMatch(/disk unreadable/i);
    } finally {
      restore();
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
      "flash-log": createFakeElement("pre"),
      "flash-progress-text": createFakeElement("span"),
      "firmware-bin-input": createFakeElement("input"),
      "wipe-modal": createFakeElement("div"),
      "wipe-confirm-input": createFakeElement("input"),
      "execute-wipe-btn": createFakeElement("button"),
      "wipe-modal-feedback": createFakeElement("p"),
      "open-wipe-modal-btn": createFakeElement("button"),
      "cancel-wipe-btn": createFakeElement("button"),
    };
    const { restore } = installFakeDocument(elements);
    try {
      const terminalController = new OwoTerminalController();
      const panel = mountSystemPanel({ terminalController });
      panel.render(terminalController.getState());

      const diagItems = getElement(elements, "diagnostics-list").children;
      const dockRow = diagItems.find((item) => item.children[0]?.textContent === "OwO Pad dock");
      expect(dockRow?.children[1]?.textContent).toBe("Docked (5-pin ID)");
    } finally {
      restore();
    }
  });

  it("mountSystemPanel validates local .bin before allocation, clears stale state on error, and guards async races", async () => {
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
      "flash-log": createFakeElement("pre"),
      "flash-progress-text": createFakeElement("span"),
      "firmware-bin-input": createFakeElement("input"),
      "wipe-modal": createFakeElement("div"),
      "wipe-confirm-input": createFakeElement("input"),
      "execute-wipe-btn": createFakeElement("button"),
      "wipe-modal-feedback": createFakeElement("p"),
      "open-wipe-modal-btn": createFakeElement("button"),
      "cancel-wipe-btn": createFakeElement("button"),
    };
    getElement(elements, "flash-firmware-btn").disabled = true;
    const { restore } = installFakeDocument(elements);
    try {
      const terminalController = new OwoTerminalController();
      mountSystemPanel({ terminalController });

      const binInput = getElement(elements, "firmware-bin-input");
      const flashBtn = getElement(elements, "flash-firmware-btn");
      const summary = getElement(elements, "release-summary");

      // 1. Valid .bin enables Flash and resets input.value so the same path can be re-selected later.
      const validArrayBuffer = vi.fn(async () => new Uint8Array([0xe9, 0x01, 0x02, 0x03]).buffer);
      binInput.value = "C:\\fakepath\\owo.bin";
      binInput.files = [{ name: "owo.bin", size: 4, arrayBuffer: validArrayBuffer }];
      binInput.dispatch("change");
      expect(binInput.value).toBe("");
      await Promise.resolve();
      await Promise.resolve();
      expect(flashBtn.disabled).toBe(false);
      expect(summary.textContent).toBe("Loaded local binary owo.bin (4 bytes).");

      // 2. Oversized or non-.bin selection rejects BEFORE calling arrayBuffer() and disables Flash.
      const oversizedReadSpy = vi.fn(async () => new ArrayBuffer(0));
      binInput.files = [{ name: "huge.bin", size: 17 * 1024 * 1024, arrayBuffer: oversizedReadSpy }];
      binInput.dispatch("change");
      expect(oversizedReadSpy).not.toHaveBeenCalled();
      expect(flashBtn.disabled).toBe(true);
      expect(summary.textContent).toMatch(/16 MiB/i);

      // 3. Stale async resolution from an earlier file cannot overwrite a newer rejected selection.
      let resolveSlowRead: ((buf: ArrayBuffer) => void) | null = null;
      const slowFileRead = new Promise<ArrayBuffer>((resolve) => {
        resolveSlowRead = resolve;
      });
      binInput.files = [{ name: "slow.bin", size: 4, arrayBuffer: () => slowFileRead }];
      binInput.dispatch("change");
      expect(flashBtn.disabled).toBe(true);

      binInput.files = [{ name: "not-firmware.txt", size: 10, arrayBuffer: vi.fn() }];
      binInput.dispatch("change");
      expect(flashBtn.disabled).toBe(true);
      expect(summary.textContent).toMatch(/\.bin/i);

      resolveSlowRead?.(new Uint8Array([0xe9, 0x01, 0x02, 0x03]).buffer);
      await Promise.resolve();
      await Promise.resolve();
      expect(flashBtn.disabled).toBe(true);
      expect(summary.textContent).toMatch(/\.bin/i);

      // 4. File read rejection disables Flash and surfaces the error message.
      binInput.files = [
        {
          name: "unreadable.bin",
          size: 4,
          arrayBuffer: async () => {
            throw new Error("disk unreadable");
          },
        },
      ];
      binInput.dispatch("change");
      await Promise.resolve();
      await Promise.resolve();
      expect(flashBtn.disabled).toBe(true);
      expect(summary.textContent).toMatch(/disk unreadable/i);
    } finally {
      restore();
    }
  });

  it("mountPadPanel rejects invalid keycode, force-syncs inputs on selectKey while focused, and updates macro slot", async () => {
    const elements: Record<string, FakeElement> = {
      "toast-region": createFakeElement("div"),
      "pad-layer-tabs": createFakeElement("div"),
      "pad-keys-visual": createFakeElement("div"),
      "pad-keycode-list": createFakeElement("datalist"),
      "connect-pad-btn": createFakeElement("button"),
      "disconnect-pad-btn": createFakeElement("button"),
      "save-pad-key-btn": createFakeElement("button"),
      "apply-talk-hop-confirm-preset-btn": createFakeElement("button"),
      "pad-sync-now-btn": createFakeElement("button"),
      "pad-reset-defaults-btn": createFakeElement("button"),
      "pad-connection-label": createFakeElement("span"),
      "pad-event-note": createFakeElement("p"),
      "pad-key-label": createFakeElement("input", "BadKey"),
      "pad-key-code": createFakeElement("input", "KC_INVALID"),
      "pad-key-macro": createFakeElement("input", ""),
      "pad-rgb-readout": createFakeElement("span"),
    };
    const { fakeDoc, restore } = installFakeDocument(elements);
    try {
      const padController = new OwOPadController({ matrixPollIntervalMs: 0 });
      const panel = mountPadPanel({ padController, onSyncPadRgb: vi.fn() });
      panel.render(padController.getState());

      // Even while #pad-key-code holds focus, switching selected key via selectKey() must sync all inputs
      const codeInput = getElement(elements, "pad-key-code");
      fakeDoc.activeElement = codeInput;
      panel.selectKey(1);
      expect(codeInput.value).toBe("LT(1, KC_F13)");
      expect(getElement(elements, "pad-key-label").value).toBe("Hop");

      // Switch back to key 0 and test invalid keycode rejection
      panel.selectKey(0);
      codeInput.value = "KC_INVALID";
      getElement(elements, "save-pad-key-btn").dispatch("click");
      await new Promise((resolve) => setTimeout(resolve, 0));

      const toasts = getElement(elements, "toast-region").children;
      expect(toasts.some((t) => t.className.includes("toast--error"))).toBe(true);
      expect(padController.getState().keys[0]?.keycode).toBe("KC_RCTL");

      // Valid MACRO_0 save updates macro slot 0
      getElement(elements, "pad-key-label").value = "CI";
      codeInput.value = "MACRO_0";
      getElement(elements, "pad-key-macro").value = "npm run ci";
      getElement(elements, "save-pad-key-btn").dispatch("click");
      await new Promise((resolve) => setTimeout(resolve, 0));

      expect(padController.getState().keys[0]?.keycode).toBe("MACRO_0");
      expect(padController.getState().macros[0]).toBe("npm run ci");
      expect(toasts.some((t) => t.textContent === "Saved CI (MACRO_0)")).toBe(true);

      // 1-click Talk / Hop / Confirm preset restores Layer 0..3 and shows confirmation toast
      getElement(elements, "apply-talk-hop-confirm-preset-btn").dispatch("click");
      await new Promise((resolve) => setTimeout(resolve, 0));
      expect(padController.getState().keys[0]?.keycode).toBe("KC_RCTL");
      expect(padController.getState().keys[1]?.keycode).toBe("LT(1, KC_F13)");
      expect(padController.getState().keys[2]?.keycode).toBe("LT(2, KC_ENT)");
      expect(toasts.some((t) => /Talk \/ Hop \/ Confirm/i.test(t.textContent))).toBe(true);
    } finally {
      restore();
    }
  });

  it("initializeTabs honors #pad deep-link, updates hash on tab click, falls back on empty hash, ignores unknown hash, and cleans up", () => {
    const attrs = new Map<string, Record<string, string>>();
    const makeTabBtn = (tab: string) => {
      const btn = createFakeElement("button") as FakeElement & {
        setAttribute: (name: string, value: string) => void;
      };
      btn.dataset = { tab };
      attrs.set(tab, {});
      btn.setAttribute = (name: string, value: string) => {
        const bag = attrs.get(tab);
        if (bag) bag[name] = value;
      };
      return btn;
    };
    const displayBtn = makeTabBtn("display");
    const padBtn = makeTabBtn("pad");
    const displayPanel = createFakeElement("section");
    displayPanel.id = "panel-display";
    displayPanel.hidden = false;
    const padPanel = createFakeElement("section");
    padPanel.id = "panel-pad";
    padPanel.hidden = true;

    const hashListeners = new Set<() => void>();
    const fakeLocation = { hash: "#pad" };
    const replaceState = vi.fn((_state: unknown, _title: string, url: string) => {
      fakeLocation.hash = url;
    });

    const originalDoc = globalThis.document;
    const originalWin = globalThis.window;
    Object.defineProperty(globalThis, "document", {
      configurable: true,
      value: {
        querySelectorAll: (selector: string) => {
          if (selector === ".tab-btn") return [displayBtn, padBtn];
          if (selector === ".panel") return [displayPanel, padPanel];
          return [];
        },
      },
    });
    Object.defineProperty(globalThis, "window", {
      configurable: true,
      value: {
        location: fakeLocation,
        history: { replaceState },
        addEventListener: (_type: string, listener: () => void) => hashListeners.add(listener),
        removeEventListener: (_type: string, listener: () => void) => hashListeners.delete(listener),
      },
    });

    try {
      const dispose = initializeTabs();
      // Initial #pad hash activates OwO Pad tab immediately.
      expect(padPanel.hidden).toBe(false);
      expect(displayPanel.hidden).toBe(true);

      // Clicking Display updates URL hash via replaceState.
      displayBtn.dispatch("click");
      expect(displayPanel.hidden).toBe(false);
      expect(padPanel.hidden).toBe(true);
      expect(replaceState).toHaveBeenCalledWith(null, "", "#display");

      // hashchange to #pad activates Pad; unknown hash is ignored; empty hash returns to default tab.
      fakeLocation.hash = "#pad";
      hashListeners.forEach((fn) => fn());
      expect(padPanel.hidden).toBe(false);

      fakeLocation.hash = "#does-not-exist";
      hashListeners.forEach((fn) => fn());
      expect(padPanel.hidden).toBe(false);

      fakeLocation.hash = "";
      hashListeners.forEach((fn) => fn());
      expect(displayPanel.hidden).toBe(false);
      expect(padPanel.hidden).toBe(true);

      // Disposer removes hashchange listener cleanly.
      dispose();
      expect(hashListeners.size).toBe(0);
    } finally {
      Object.defineProperty(globalThis, "document", { configurable: true, value: originalDoc });
      Object.defineProperty(globalThis, "window", { configurable: true, value: originalWin });
    }
  });
});

describe("Finding #13p2 — OwoTerminalController delegates COBS framing/timeouts to shared CobsWireClient", () => {
  it("maps CobsWireClient timeout and unexpected link disconnect cleanly to OwoProtocolError & disconnected state", async () => {
    const disconnectListeners = new Set<() => void>();
    const silentLink: WebSerialByteLink = {
      label: "Silent USB Test Link",
      isVirtual: false,
      onData: () => () => undefined,
      onDisconnect: (listener) => {
        disconnectListeners.add(listener);
        return () => disconnectListeners.delete(listener);
      },
      write: async () => undefined,
      close: async () => undefined,
    };

    const timeoutController = new OwoTerminalController({
      responseTimeoutMs: 25,
      openWebSerial: async () => silentLink,
    });
    const timedOut = await timeoutController.connectWebSerial();
    expect(timedOut.ok).toBe(false);
    if (!timedOut.ok) {
      expect(timedOut.error.message).toMatch(/timed out after 25 ms/i);
    }
    expect(timeoutController.getState().connectionMode).toBe("disconnected");

    const disconnectController = new OwoTerminalController({
      responseTimeoutMs: 500,
      openWebSerial: async () => silentLink,
    });
    const pendingConnect = disconnectController.connectWebSerial();
    await new Promise((resolve) => setTimeout(resolve, 10));
    for (const listener of disconnectListeners) {
      listener();
    }
    const disconnectedRes = await pendingConnect;
    expect(disconnectedRes.ok).toBe(false);
    if (!disconnectedRes.ok) {
      expect(disconnectedRes.error.message).toMatch(/disconnected/i);
    }
    expect(disconnectController.getState().connectionMode).toBe("disconnected");
  });

  it("never uses innerHTML in host/web/src (policies/security.md)", () => {
    const srcDir = resolve(import.meta.dirname, "../src");
    const offenders = readdirSync(srcDir, { recursive: true, encoding: "utf8" })
      .filter((rel) => rel.endsWith(".ts") || rel.endsWith(".tsx"))
      .filter((rel) => readFileSync(join(srcDir, rel), "utf8").includes("innerHTML"));
    expect(offenders).toEqual([]);
  });
});

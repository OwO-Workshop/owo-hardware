import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import {
  OWO_AVATAR_ACCENT_HEX,
  OWO_ERROR_CODE,
  OWO_PAD_RGB_HARD_MAX_CAP_MA,
  synthesizeMonoPcm16Wav,
} from "@owo-workshop/protocol";
import {
  CAMERA_PRESETS,
  OWO_HELPER_ACTION_PRESETS,
  OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID,
  OWO_PAD_VIALRGB_SAFE_MAX_BRIGHTNESS,
  OwOPadController,
  OwoTerminalController,
  PAD_COMMON_KEYCODES,
  PAD_DIMENSIONS_MM,
  TALK_HOP_CONFIRM_PRESET_LAYERS,
  TERMINAL_DIMENSIONS_MM,
  VIALRGB_CMD_MODE,
  VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE,
  VIA_CMD_LIGHTING_SET_VALUE,
  buildVialRgbModePacket,
  buildVialSetKeycodePacket,
  computeDigitalTwinTransforms,
  findHelperActionPreset,
  resolveQmkKeycode,
  type BrowserHidDeviceLike,
} from "../src/core.js";
import {
  ESP32_S3_MAX_FIRMWARE_BYTES,
  LOCAL_FIRMWARE_ERROR_CODE,
  validateFlashAddressBounds,
  validateLocalFirmwareBinary,
  validateLocalFirmwareMetadata,
} from "../src/flasher.js";

describe("OwoTerminalController (WebSerial & Virtual Wire Protocol engine)", () => {
  it("runs real Wire Protocol v1 commands over virtual serial, updates state, and enforces RGB current cap", async () => {
    let clockMs = 2000;
    const controller = new OwoTerminalController({ nowMs: () => clockMs });
    await controller.connectVirtual();

    expect(controller.getState().connectionMode).toBe("virtual");
    expect(controller.getState().deviceInfo?.hw_rev).toBe("S1-Audio V3");

    const avatarRes = await controller.setAvatarState("happy", "Tests green", "ding_happy");
    expect(avatarRes.ok).toBe(true);
    expect(controller.getState().activeAvatar).toBe("happy");
    expect(controller.getState().subtitle).toBe("Tests green");
    expect(controller.getState().lastFoleyClipId).toBe("ding_happy");

    const rgbRes = await controller.setAmbientRgb({
      mode: "solid",
      color: "#FFFFFF",
      brightness: 100,
      speed: 50,
    });
    expect(rgbRes.ok).toBe(true);
    expect(controller.getState().rgbClamped).toBe(true);
    expect(controller.getState().rgbEstMa).toBeLessThanOrEqual(180);

    const cardRes = await controller.showStatusCard({
      title: "Deploy Ready",
      lines: ["Static bundle ok", "0 warnings"],
      progress: 100,
      accent: "#22C55E",
      monoSnippet: "npm run ci",
    });
    expect(cardRes.ok).toBe(true);
    expect(controller.getState().cardActive).toBe(true);

    const clearRes = await controller.clearStatusCard();
    expect(clearRes.ok).toBe(true);
    expect(controller.getState().cardActive).toBe(false);

    clockMs += 500;
    await controller.disconnect();
  });

  it("preserves active Offline Preview session when browser WebSerial picker is cancelled (PROG-064)", async () => {
    const controller = new OwoTerminalController({
      nowMs: () => 3000,
      openWebSerial: async () => {
        throw new Error("User cancelled port selection");
      },
    });
    await controller.connectVirtual();
    expect(controller.getState().connectionMode).toBe("virtual");

    const attempt = await controller.connectWebSerial();
    expect(attempt.ok).toBe(false);
    expect(controller.getState().connectionMode).toBe("virtual");

    const avatarStillWorks = await controller.setAvatarState("working", "Still alive");
    expect(avatarStillWorks.ok).toBe(true);
    await controller.disconnect();
  });

  it("uploads valid chunked mono 16-bit PCM WAV Foley clips and rejects invalid WAVs before transmission", async () => {
    const controller = new OwoTerminalController({ nowMs: () => 5000 });
    await controller.connectVirtual();

    const validWav = synthesizeMonoPcm16Wav(48000, 0.12, 660);
    expect(validWav.length).toBeGreaterThan(2048);

    const uploadRes = await controller.uploadFoleyWav("custom_ping", validWav);
    expect(uploadRes.ok).toBe(true);
    expect(controller.getState().assets.some((a) => a.asset_id === "custom_ping")).toBe(true);

    const playRes = await controller.playFoley("custom_ping", 80);
    expect(playRes.ok).toBe(true);

    for (const unsupportedRateHz of [22050, 24000]) {
      const badRateWav = new Uint8Array(validWav);
      const view = new DataView(badRateWav.buffer);
      view.setUint32(24, unsupportedRateHz, true);
      view.setUint32(28, unsupportedRateHz * 2, true);
      const badRateRes = await controller.uploadFoleyWav(`bad_${unsupportedRateHz}`, badRateWav);
      expect(badRateRes.ok).toBe(false);
      if (!badRateRes.ok) {
        expect(badRateRes.error.code).toBe(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT);
      }
    }

    const badWav = new Uint8Array([0x00, 0x01, 0x02, 0x03]);
    const badRes = await controller.uploadFoleyWav("broken_clip", badWav);
    expect(badRes.ok).toBe(false);
    if (!badRes.ok) {
      expect(badRes.error.code).toBe(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT);
    }

    const delRes = await controller.deleteAsset("custom_ping");
    expect(delRes.ok).toBe(true);
    expect(controller.getState().assets.some((a) => a.asset_id === "custom_ping")).toBe(false);

    await controller.disconnect();
  });

  it("enforces FACTORY_WIPE confirmation guard and resets device state cleanly on 1-click Factory Wipe", async () => {
    const controller = new OwoTerminalController({ nowMs: () => 9000 });
    await controller.connectVirtual();

    await controller.setAvatarState("alert", "Check logs");
    await controller.updateConfig({
      amoledBrightness: 120,
      audioVolume: 45,
      wifiSsid: "StudioNet",
      wifiPassword: "secret-password",
      wifiEnabled: true,
    });
    expect(controller.getState().wifiConfigured).toBe(true);

    const denied = await controller.factoryWipe("WRONG_TOKEN");
    expect(denied.ok).toBe(false);
    if (!denied.ok) {
      expect(denied.error.code).toBe(OWO_ERROR_CODE.ERR_CONFIRMATION_REQUIRED);
    }
    expect(controller.getState().activeAvatar).toBe("alert");
    expect(controller.getState().wifiConfigured).toBe(true);

    const wiped = await controller.factoryWipe("FACTORY_WIPE");
    expect(wiped.ok).toBe(true);
    expect(controller.getState().activeAvatar).toBe("idle");
    expect(controller.getState().audioVolume).toBe(70);
    expect(controller.getState().wifiConfigured).toBe(false);
    expect(controller.getState().wifiEnabled).toBe(false);

    await controller.disconnect();
  });
});

describe("OwOPadController (Vial WebHID companion & coplanar RGB sync)", () => {
  it("tracks 3-key XDA presses, encodes VIA keycode packets, syncs follow_avatar color, and resets defaults", async () => {
    const pad = new OwOPadController();

    expect(pad.getState().keys.length).toBe(3);
    pad.setKeyPressed(1, true);
    expect(pad.getState().pressedKeys).toEqual([false, true, false]);

    // Verify VIA switch matrix state response parsing ([0x02, 0x03, row0_mask])
    const reportBytes = new Uint8Array([0x02, 0x03, 0b101]);
    pad.handleHidInputReport(new DataView(reportBytes.buffer));
    expect(pad.getState().pressedKeys).toEqual([true, false, true]);

    pad.setActiveLayer(1);
    const updateRes = await pad.updateKeyBinding(1, 0, {
      label: "Build",
      keycode: "MACRO_0",
      macroText: "npm run ci",
    });
    expect(updateRes.ok).toBe(true);
    expect(pad.getState().layers[1]?.[0]?.label).toBe("Build");

    // Verify VIA dynamic keymap packet encodes layer, row=0, col=0, and 16-bit BE QMK keycode 0x7700
    const packet = buildVialSetKeycodePacket(1, 0, "MACRO_0");
    expect(packet[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE);
    expect(packet[1]).toBe(1);
    expect(packet[2]).toBe(0);
    expect(packet[3]).toBe(0);
    expect(packet[4]).toBe(0x77);
    expect(packet[5]).toBe(0x00);

    // Verify <= 148 mA Pad RGB cap and activeAvatar follow_avatar color propagation
    await pad.syncRgbFromTerminal({
      mode: "solid",
      color: "#FFFFFF",
      brightness: 100,
      activeAvatar: "alert",
    });
    expect(pad.getState().rgbEstMa).toBeLessThanOrEqual(OWO_PAD_RGB_HARD_MAX_CAP_MA);
    expect(pad.getState().rgbClamped).toBe(true);

    await pad.syncRgbFromTerminal({
      mode: "follow_avatar",
      color: OWO_AVATAR_ACCENT_HEX.alert,
      brightness: 80,
      activeAvatar: "alert",
    });
    const firstLed = pad.getState().leds[0];
    expect(firstLed?.r).toBeGreaterThan(firstLed?.b ?? 255);

    // Verify canonical VialRGB SET_MODE packet (0x07, subcmd 0x41) maps solid -> 2 (VIALRGB_EFFECT_SOLID_COLOR)
    // and caps brightness <= 85 (<= 148.2 mA)
    const rgbPacket = buildVialRgbModePacket({
      mode: "solid",
      colorHex: "#FFFFFF",
      brightnessPercent: 100,
      speedPercent: 50,
    });
    expect(rgbPacket[0]).toBe(VIA_CMD_LIGHTING_SET_VALUE);
    expect(rgbPacket[1]).toBe(VIALRGB_CMD_MODE);
    expect(rgbPacket[2]).toBe(2);
    expect(rgbPacket[3]).toBe(0);
    expect(rgbPacket[7]).toBe(OWO_PAD_VIALRGB_SAFE_MAX_BRIGHTNESS);

    await pad.resetDefaults();
    expect(pad.getState().activeLayer).toBe(0);
    expect(pad.getState().layers[0]?.[0]?.keycode).toBe("KC_RCTL");
    expect(pad.getState().layers[0]?.[1]?.keycode).toBe("LT(1, KC_F13)");
    expect(pad.getState().layers[0]?.[2]?.keycode).toBe("LT(2, KC_ENT)");
    expect(pad.getState().layers[1]?.[0]?.keycode).toBe("KC_F16");
  });

  it("encodes Talk / Hop / Confirm keycodes and applies the 1-click preset across all 12 VIA slots", async () => {
    expect(resolveQmkKeycode("KC_RCTL")).toEqual({ ok: true, code: 0x00e4, normalized: "KC_RCTL" });
    expect(resolveQmkKeycode("KC_F16")).toEqual({ ok: true, code: 0x006b, normalized: "KC_F16" });
    expect(resolveQmkKeycode("KC_F17")).toEqual({ ok: true, code: 0x006c, normalized: "KC_F17" });
    expect(resolveQmkKeycode("KC_F18")).toEqual({ ok: true, code: 0x006d, normalized: "KC_F18" });
    expect(resolveQmkKeycode("LT(1, KC_F13)")).toEqual({
      ok: true,
      code: 0x4168,
      normalized: "LT(1, KC_F13)",
    });
    expect(resolveQmkKeycode("LT(2, KC_ENT)")).toEqual({
      ok: true,
      code: 0x4228,
      normalized: "LT(2, KC_ENT)",
    });
    expect(resolveQmkKeycode("LT(3, KC_NO)")).toEqual({
      ok: true,
      code: 0x4300,
      normalized: "LT(3, KC_NO)",
    });
    const badLtRgb = resolveQmkKeycode("LT(3, RGB_MOD)");
    expect(badLtRgb.ok).toBe(false);
    if (!badLtRgb.ok) {
      expect(badLtRgb.message).toMatch(/LT\(\) only wraps basic keycodes/i);
    }

    for (const requiredCode of [
      "KC_RCTL",
      "KC_F13",
      "KC_F16",
      "KC_F17",
      "KC_F18",
      "LT(1, KC_F13)",
      "LT(2, KC_ENT)",
      "LT(3, KC_NO)",
    ]) {
      expect(PAD_COMMON_KEYCODES).toContain(requiredCode);
    }

    const sentReports: Uint8Array[] = [];
    let failOnCallNumber: number | null = null;
    let sendCallCount = 0;
    const fakeDevice: BrowserHidDeviceLike = {
      productName: "OwO Pad Vial",
      opened: true,
      open: vi.fn(async () => undefined),
      close: vi.fn(async () => undefined),
      sendReport: vi.fn(async (_reportId: number, data: BufferSource) => {
        sendCallCount += 1;
        if (failOnCallNumber !== null && sendCallCount === failOnCallNumber) {
          failOnCallNumber = null;
          throw new Error("USB HID transfer stalled");
        }
        const bytes =
          data instanceof ArrayBuffer
            ? new Uint8Array(data)
            : new Uint8Array(data.buffer, data.byteOffset, data.byteLength);
        sentReports.push(bytes.slice());
      }),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    };

    const originalNavigator = globalThis.navigator;
    Object.defineProperty(globalThis, "navigator", {
      configurable: true,
      value: {
        hid: {
          requestDevice: vi.fn(async () => [fakeDevice]),
          addEventListener: vi.fn(),
          removeEventListener: vi.fn(),
        },
      },
    });

    try {
      const pad = new OwOPadController({ matrixPollIntervalMs: 0 });
      const connectRes = await pad.connectWebHid();
      expect(connectRes.ok).toBe(true);

      // Mutate a key first so we can verify applyTalkHopConfirmPreset restores every layer cleanly.
      await pad.updateKeyBinding(0, 0, { label: "Custom", keycode: "KC_A", macroText: "" });
      pad.setActiveLayer(2);
      sentReports.length = 0;

      const presetRes = await pad.applyTalkHopConfirmPreset();
      expect(presetRes.ok).toBe(true);
      expect(sentReports).toHaveLength(12);

      const expectedCodes: readonly [number, number, number][] = [
        [0, 0, 0x00e4], // L0 K0: KC_RCTL
        [0, 1, 0x4168], // L0 K1: LT(1, KC_F13)
        [0, 2, 0x4228], // L0 K2: LT(2, KC_ENT)
        [1, 0, 0x006b], // L1 K0: KC_F16
        [1, 1, 0x0001], // L1 K1: KC_TRNS
        [1, 2, 0x006c], // L1 K2: KC_F17
        [2, 0, 0x006d], // L2 K0: KC_F18
        [2, 1, 0x4300], // L2 K1: LT(3, KC_NO)
        [2, 2, 0x0001], // L2 K2: KC_TRNS
        [3, 0, 0x7c00], // L3 K0: QK_BOOT
        [3, 1, 0x0001], // L3 K1: KC_TRNS
        [3, 2, 0x7c03], // L3 K2: EE_CLR
      ];

      expectedCodes.forEach(([layer, key, code], idx) => {
        const pkt = sentReports[idx];
        expect(pkt?.[0]).toBe(VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE);
        expect(pkt?.[1]).toBe(layer);
        expect(pkt?.[2]).toBe(0);
        expect(pkt?.[3]).toBe(key);
        expect(((pkt?.[4] ?? 0) << 8) | (pkt?.[5] ?? 0)).toBe(code);
      });

      expect(pad.getState().activeLayer).toBe(0);
      expect(pad.getState().layers).toEqual(TALK_HOP_CONFIRM_PRESET_LAYERS);
      expect(pad.getState().keys[0]?.label).toBe("Talk");
      expect(pad.getState().keys[1]?.label).toBe("Hop");
      expect(pad.getState().keys[2]?.label).toBe("Confirm");

      // Failure on packet 1: local state stays untouched and exact error is returned (PROG-019).
      await pad.updateKeyBinding(0, 0, { label: "Temp", keycode: "KC_B", macroText: "" });
      pad.setActiveLayer(1);
      sendCallCount = 0;
      failOnCallNumber = 1;
      const failedPreset = await pad.applyTalkHopConfirmPreset();
      expect(failedPreset.ok).toBe(false);
      if (!failedPreset.ok) {
        expect(failedPreset.message).toBe("USB HID transfer stalled");
      }
      expect(pad.getState().layers[0]?.[0]?.keycode).toBe("KC_B");
      expect(pad.getState().activeLayer).toBe(1);

      // Mid-loop partial write (failure on packet 4): slots 0..2 already written to EEPROM sync into state.
      await pad.updateKeyBinding(0, 0, { label: "Temp0", keycode: "KC_B", macroText: "" });
      await pad.updateKeyBinding(1, 0, { label: "Temp1", keycode: "KC_C", macroText: "" });
      sendCallCount = 0;
      failOnCallNumber = 4;
      const partialPreset = await pad.applyTalkHopConfirmPreset();
      expect(partialPreset.ok).toBe(false);
      if (!partialPreset.ok) {
        expect(partialPreset.message).toMatch(/Partial write \(3\/12 slots written/i);
        expect(partialPreset.message).toMatch(/USB HID transfer stalled/);
      }
      expect(pad.getState().layers[0]?.[0]?.keycode).toBe("KC_RCTL");
      expect(pad.getState().layers[1]?.[0]?.keycode).toBe("KC_C");

      // Offline virtual mode still updates local Twin state immediately.
      await pad.disconnectWebHid();
      const virtualPreset = await pad.applyTalkHopConfirmPreset();
      expect(virtualPreset.ok).toBe(true);
      expect(pad.getState().layers[0]?.[0]?.keycode).toBe("KC_RCTL");
      expect(pad.getState().layers[1]?.[0]?.keycode).toBe("KC_F16");
    } finally {
      Object.defineProperty(globalThis, "navigator", {
        configurable: true,
        value: originalNavigator,
      });
    }
  });

  it("exposes bindable mux.focus_next_attention OwO Macros action preset for OwO Pad keys", async () => {
    expect(OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID).toBe("mux.focus_next_attention");
    const preset = findHelperActionPreset("mux.focus_next_attention");
    expect(preset).not.toBeNull();
    expect(preset?.actionId).toBe("mux.focus_next_attention");
    expect(preset?.recommendedKeycode).toBe("KC_F16");
    expect(preset?.supportedKeycodes).toEqual(["KC_F13", "KC_F16", "KC_F17", "KC_F18"]);
    expect(preset?.helperActionJson).toBe('{"action": "mux.focus_next_attention"}');
    expect(OWO_HELPER_ACTION_PRESETS.some((entry) => entry.actionId === "mux.focus_next_attention")).toBe(true);
    expect(findHelperActionPreset("mux.does_not_exist")).toBeNull();

    const pad = new OwOPadController({ matrixPollIntervalMs: 0 });
    const bound = await pad.bindHelperActionPreset(1, 0, "mux.focus_next_attention");
    expect(bound.ok).toBe(true);
    expect(pad.getState().layers[1]?.[0]).toEqual({
      label: "Next Attn",
      keycode: "KC_F16",
      macroText: "",
    });
    expect(pad.getState().lastEventNote).toContain("mux.focus_next_attention");

    const rejected = await pad.bindHelperActionPreset(1, 0, "mux.unknown");
    expect(rejected.ok).toBe(false);
  });
});

describe("OwO Hardware Zero-Network CSP, self-hosted OFL fonts (<30 kB), and design tokens", () => {
  const webRoot = path.resolve(import.meta.dirname, "..");

  it("enforces strict same-origin CSP (connect-src 'self') and zero Google Fonts / GitHub API references in index.html", () => {
    const indexHtml = readFileSync(path.join(webRoot, "index.html"), "utf8");

    expect(indexHtml).not.toMatch(/fonts\.googleapis\.com/i);
    expect(indexHtml).not.toMatch(/fonts\.gstatic\.com/i);
    expect(indexHtml).not.toMatch(/api\.github\.com/i);
    expect(indexHtml).not.toContain('id="check-release-btn"');
    expect(indexHtml).toContain('data-tab="viewer"');
    expect(indexHtml).toContain('id="panel-viewer"');

    const cspMatch = /<meta\s+http-equiv="Content-Security-Policy"\s+content="([^"]+)"\s*\/>/i.exec(
      indexHtml,
    );
    expect(cspMatch).not.toBeNull();
    const csp = cspMatch?.[1] ?? "";
    for (const directive of [
      "default-src 'self'",
      "script-src 'self'",
      "style-src 'self'",
      "img-src 'self' data:",
      "font-src 'self'",
      "connect-src 'self'",
      "object-src 'none'",
      "base-uri 'none'",
      "form-action 'none'",
    ]) {
      expect(csp).toContain(directive);
    }
  });

  it("contains zero runtime outbound network calls across host/web/src", () => {
    const srcRoot = path.join(webRoot, "src");
    const tsFiles = readdirSync(srcRoot, { recursive: true })
      .map((entry) => String(entry))
      .filter((entry) => entry.endsWith(".ts"))
      .map((entry) => path.join(srcRoot, entry));
    expect(tsFiles.length).toBeGreaterThan(0);

    for (const filePath of tsFiles) {
      const source = readFileSync(filePath, "utf8");
      expect(source, `${filePath} must not call fetch()`).not.toMatch(/\bfetch\s*\(/);
      expect(source, `${filePath} must not reference api.github.com`).not.toMatch(/api\.github\.com/i);
      expect(source, `${filePath} must not use XMLHttpRequest/WebSocket/EventSource`).not.toMatch(
        /\b(XMLHttpRequest|WebSocket|EventSource)\b/,
      );
    }
  });

  it("bundles subsetted OFL-1.1 .woff2 fonts under 30 kB and aligns semantic alert/ok tokens", () => {
    const stylesCss = readFileSync(path.join(webRoot, "src", "styles.css"), "utf8");
    const fontUrlMatches = [...stylesCss.matchAll(/url\(["']?([^"')]+?\.woff2)["']?\)/g)];
    expect(fontUrlMatches.length).toBeGreaterThanOrEqual(2);

    const fontsDir = path.join(webRoot, "public", "fonts");
    let combinedFontBytes = 0;
    const seenFiles = new Set<string>();

    for (const match of fontUrlMatches) {
      const rawUrl = match[1] ?? "";
      expect(rawUrl, "font URL must reference /fonts/ in public/ so Vite rewrites relative to base").toMatch(
        /^\/fonts\/sub-[A-Za-z0-9-]+\.woff2$/,
      );
      const fileName = path.basename(rawUrl);
      const fontPath = path.join(fontsDir, fileName);
      const fontBytes = readFileSync(fontPath);
      expect(fontBytes.subarray(0, 4).toString("ascii")).toBe("wOF2");
      if (!seenFiles.has(fileName)) {
        seenFiles.add(fileName);
        combinedFontBytes += statSync(fontPath).size;
      }
    }

    expect(combinedFontBytes).toBeGreaterThan(0);
    expect(combinedFontBytes).toBeLessThan(30_000);

    for (const licenseFile of ["OFL-SpaceGrotesk.txt", "OFL-JetBrainsMono.txt"]) {
      const licenseText = readFileSync(path.join(fontsDir, licenseFile), "utf8");
      expect(licenseText).toContain("SIL OPEN FONT LICENSE");
    }

    expect(stylesCss).toMatch(/--danger:\s*var\(--owo-status-error,\s*#ff6a5c\)\s*;/i);
    expect(stylesCss).toMatch(/--ok:\s*var\(--owo-status-running,\s*#56d364\)\s*;/i);

    const indexHtml = readFileSync(path.join(webRoot, "index.html"), "utf8");
    const cardAccentMatch = indexHtml.match(/<input\b[^>]*id="card-accent"[^>]*value="([^"]+)"/i);
    expect(cardAccentMatch?.[1]?.toUpperCase()).toBe(OWO_AVATAR_ACCENT_HEX.happy);
  });

  it("wires canonical Figma product icons from .owo-spec/assets/product-icons/svg/ into Hardware HTML and README", () => {
    const repoRoot = path.resolve(webRoot, "..", "..");
    for (const slug of ["owo-terminal", "owo-pad"]) {
      const svgPath = path.join(repoRoot, ".owo-spec", "assets", "product-icons", "svg", `${slug}.svg`);
      const svg = readFileSync(svgPath, "utf8");
      expect(svg, `${slug}.svg must be a valid SVG`).toMatch(/<svg\b/i);
    }

    const indexHtml = readFileSync(path.join(webRoot, "index.html"), "utf8");
    expect(indexHtml).not.toContain("data:image/svg+xml");
    expect(indexHtml).not.toMatch(/\sstyle=/i);
    expect(indexHtml).not.toMatch(/OwO Studio|OwO Helper/i);
    expect(indexHtml).toMatch(
      /<link\s+rel="icon"\s+type="image\/svg\+xml"\s+href="\.\.\/\.\.\/\.owo-spec\/assets\/product-icons\/svg\/owo-terminal\.svg"\s*\/>/,
    );
    expect(indexHtml).toMatch(
      /<img\b[^>]*class="owo-product-badge-icon"[^>]*src="\.\.\/\.\.\/\.owo-spec\/assets\/product-icons\/svg\/owo-terminal\.svg"/,
    );

    const readme = readFileSync(path.join(repoRoot, "README.md"), "utf8");
    expect(readme).toContain(".owo-spec/assets/product-icons/svg/owo-terminal.svg");
    expect(readme).toContain(".owo-spec/assets/product-icons/svg/owo-pad.svg");
  });
});

describe("Air-gapped local firmware binary validation", () => {
  it("validates local .bin filename, size, and flash-offset boundaries with exact domain codes (PROG-019/PROG-020)", () => {
    const empty = validateLocalFirmwareBinary(new Uint8Array(0), "firmware.bin");
    expect(empty.ok).toBe(false);
    if (!empty.ok) {
      expect(empty.code).toBe(LOCAL_FIRMWARE_ERROR_CODE.EMPTY_BINARY);
    }

    const wrongExt = validateLocalFirmwareBinary(new Uint8Array([0xe9, 0x00]), "firmware.elf");
    expect(wrongExt.ok).toBe(false);
    if (!wrongExt.ok) {
      expect(wrongExt.code).toBe(LOCAL_FIRMWARE_ERROR_CODE.INVALID_EXTENSION);
    }

    const bareExt = validateLocalFirmwareMetadata(".bin", 16);
    expect(bareExt.ok).toBe(false);
    if (!bareExt.ok) {
      expect(bareExt.code).toBe(LOCAL_FIRMWARE_ERROR_CODE.INVALID_EXTENSION);
    }

    const controlCharName = validateLocalFirmwareMetadata("fw\nFlashed.bin", 16);
    expect(controlCharName.ok).toBe(false);
    if (!controlCharName.ok) {
      expect(controlCharName.code).toBe(LOCAL_FIRMWARE_ERROR_CODE.INVALID_FILENAME);
    }

    const pathSepName = validateLocalFirmwareMetadata("../fw.bin", 16);
    expect(pathSepName.ok).toBe(false);
    if (!pathSepName.ok) {
      expect(pathSepName.code).toBe(LOCAL_FIRMWARE_ERROR_CODE.INVALID_FILENAME);
    }

    const tooLarge = validateLocalFirmwareMetadata("oversized.bin", ESP32_S3_MAX_FIRMWARE_BYTES + 1);
    expect(tooLarge.ok).toBe(false);
    if (!tooLarge.ok) {
      expect(tooLarge.code).toBe(LOCAL_FIRMWARE_ERROR_CODE.TOO_LARGE);
    }

    const minValid = validateLocalFirmwareBinary(new Uint8Array([0xe9]), "  MIN.BIN  ");
    expect(minValid).toEqual({
      ok: true,
      byteLength: 1,
      fileName: "MIN.BIN",
    });

    const maxValid = validateLocalFirmwareBinary(
      new Uint8Array(ESP32_S3_MAX_FIRMWARE_BYTES),
      "owo-terminal-s1-audio-v3-merged.bin",
    );
    expect(maxValid).toEqual({
      ok: true,
      byteLength: ESP32_S3_MAX_FIRMWARE_BYTES,
      fileName: "owo-terminal-s1-audio-v3-merged.bin",
    });

    expect(validateFlashAddressBounds(0, ESP32_S3_MAX_FIRMWARE_BYTES)).toEqual({ ok: true });
    const badOffset = validateFlashAddressBounds(-1, 16);
    expect(badOffset.ok).toBe(false);
    if (!badOffset.ok) {
      expect(badOffset.code).toBe(LOCAL_FIRMWARE_ERROR_CODE.INVALID_FLASH_ADDRESS);
    }
    const overflowOffset = validateFlashAddressBounds(0x10000, ESP32_S3_MAX_FIRMWARE_BYTES);
    expect(overflowOffset.ok).toBe(false);
    if (!overflowOffset.ok) {
      expect(overflowOffset.code).toBe(LOCAL_FIRMWARE_ERROR_CODE.INVALID_FLASH_ADDRESS);
    }
  });
});

describe("3D Digital Twin geometry locks & real-time state bindings (ADR-0011)", () => {
  it("locks exact ADR-0011 S1-Audio V3 + 2x1 OwO Pad dimensions and coplanar plinth Z-datums", () => {
    expect(TERMINAL_DIMENSIONS_MM.width).toBe(78.0);
    expect(TERMINAL_DIMENSIONS_MM.depth).toBe(67.0);
    expect(TERMINAL_DIMENSIONS_MM.height).toBe(50.0);
    expect(TERMINAL_DIMENSIONS_MM.diffuserBottomZ).toBe(4.5);
    expect(TERMINAL_DIMENSIONS_MM.diffuserTopZ).toBe(6.7);

    expect(PAD_DIMENSIONS_MM.width).toBe(78.0);
    expect(PAD_DIMENSIONS_MM.depth).toBe(40.0);
    expect(PAD_DIMENSIONS_MM.height).toBe(20.0);
    expect(PAD_DIMENSIONS_MM.diffuserBottomZ).toBe(4.5);
    expect(PAD_DIMENSIONS_MM.diffuserTopZ).toBe(6.7);
    expect(TERMINAL_DIMENSIONS_MM.depth + PAD_DIMENSIONS_MM.depth).toBe(107.0);
    expect(CAMERA_PRESETS.length).toBeGreaterThanOrEqual(4);

    const docked = computeDigitalTwinTransforms({
      padDocked: true,
      pressedKeys: [false, true, false],
      foleyPulseElapsedMs: 120,
    });
    expect(docked.padSeparationMm).toBe(0);
    expect(docked.keyDepressionsMm).toEqual([0, 3.6, 0]);
    expect(docked.foleyRippleProgress).toBeGreaterThan(0);
    expect(docked.foleyRippleProgress).toBeLessThan(1);

    const detached = computeDigitalTwinTransforms({
      padDocked: false,
      pressedKeys: [false, false, false],
      foleyPulseElapsedMs: 2000,
    });
    expect(detached.padSeparationMm).toBeGreaterThan(15);
    expect(detached.foleyRippleProgress).toBe(0);
  });
});

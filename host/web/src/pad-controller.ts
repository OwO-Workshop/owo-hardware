import {
  OWO_AVATAR_ACCENT_HEX,
  OWO_PAD_RGB_HARD_MAX_CAP_MA,
  OWO_PAD_RGB_LED_COUNT,
  OWO_PAD_VIAL_USAGE,
  OWO_PAD_VIAL_USAGE_PAGE,
  parseHexColor,
  renderAmbientRgbFrame,
  type OwoAvatarState,
  type OwoRgbMode,
  type RgbColor,
} from "@owo-terminal/protocol";

export interface PadKeyBinding {
  readonly label: string;
  readonly keycode: string;
  readonly macroText: string;
}

export interface OwOPadState {
  readonly connectedMode: "virtual" | "webhid";
  readonly deviceName: string;
  readonly activeLayer: number;
  readonly layers: readonly (readonly [PadKeyBinding, PadKeyBinding, PadKeyBinding])[];
  readonly keys: readonly [PadKeyBinding, PadKeyBinding, PadKeyBinding];
  readonly macros: readonly string[];
  readonly pressedKeys: readonly [boolean, boolean, boolean];
  readonly rgbMode: OwoRgbMode;
  readonly rgbColor: string;
  readonly rgbBrightness: number;
  readonly rgbEstMa: number;
  readonly rgbClamped: boolean;
  readonly leds: readonly RgbColor[];
  readonly lastEventNote: string;
}

export interface BrowserHidDeviceLike {
  readonly productName?: string;
  readonly opened: boolean;
  open(): Promise<void>;
  close(): Promise<void>;
  sendReport(reportId: number, data: BufferSource): Promise<void>;
  addEventListener(type: "inputreport", listener: (event: { data: DataView }) => void): void;
  removeEventListener(type: "inputreport", listener: (event: { data: DataView }) => void): void;
}

interface BrowserHidNavigatorLike {
  hid?: {
    requestDevice(options: {
      filters: Array<{ usagePage: number; usage: number }>;
    }): Promise<BrowserHidDeviceLike[]>;
    addEventListener?(type: "disconnect", listener: (event: { device: BrowserHidDeviceLike }) => void): void;
    removeEventListener?(type: "disconnect", listener: (event: { device: BrowserHidDeviceLike }) => void): void;
  };
}

export interface OwOPadControllerOptions {
  /** Switch matrix polling interval in milliseconds while WebHID is open (0 disables background polling). */
  readonly matrixPollIntervalMs?: number;
}

export type QmkKeycodeResolution =
  | { readonly ok: true; readonly code: number; readonly normalized: string }
  | { readonly ok: false; readonly message: string };

/**
 * Canonical VIA / VialRGB Raw HID command & subcommand IDs matching
 * vial-kb/vial-qmk (quantum/via.h, quantum/vialrgb.h, quantum/vialrgb_effects.inc)
 * and firmware/owo-pad/core/owo_pad_keymap_logic.h (32-byte packets).
 */
export const VIA_RAW_HID_PACKET_SIZE = 32;
export const VIA_CMD_GET_KEYBOARD_VALUE = 0x02;
export const VIA_KB_VALUE_SWITCH_MATRIX_STATE = 0x03;
export const VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE = 0x05;
export const VIA_CMD_LIGHTING_SET_VALUE = 0x07;
export const VIA_CMD_LIGHTING_GET_VALUE = 0x08;
export const VIA_CMD_EEPROM_RESET = 0x0a;
export const VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER = 0x0e;
export const VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER = 0x0f;
export const VIA_MACRO_CHUNK_MAX_BYTES = 28;

export const VIALRGB_CMD_GET_INFO = 0x40;
export const VIALRGB_CMD_MODE = 0x41;
export const VIALRGB_CMD_SUPPORTED_OR_DIRECT = 0x42;
export const VIALRGB_CMD_GET_NUMBER_LEDS = 0x43;
export const VIALRGB_CMD_GET_LED_INFO = 0x44;

/** Canonical VialRGB effect IDs from vial-kb/vial-qmk quantum/vialrgb_effects.inc. */
export const VIALRGB_EFFECT_OFF = 0;
export const VIALRGB_EFFECT_DIRECT = 1;
export const VIALRGB_EFFECT_SOLID_COLOR = 2;
export const VIALRGB_EFFECT_GRADIENT_LEFT_RIGHT = 5;
export const VIALRGB_EFFECT_BREATHING = 6;

/**
 * Hardware-safe QMK/VialRGB brightness ceiling (0..255) locked in firmware/owo-pad:
 * 7 * 1.0 mA + 7 * 60.0 mA * (85 / 255) = 147.0 mA <= 148.2 mA.
 */
export const OWO_PAD_VIALRGB_SAFE_MAX_BRIGHTNESS = 85;
export const OWO_PAD_VIALRGB_MAX_EFFECT_ID = VIALRGB_EFFECT_BREATHING;
export const OWO_PAD_LAYER_COUNT = 4;
export const OWO_PAD_MACRO_SLOT_COUNT = 16;
export const OWO_PAD_MATRIX_POLL_INTERVAL_MS = 50;

const QK_BASIC_MAX = 0x00ff;
const QK_MODS_MIN = 0x0100;
const QK_MODS_MAX = 0x1fff;
const QK_MODS_RIGHT_BIT = 0x1000;
const QK_LAYER_TAP_BASE = 0x4000;
const QK_TO_BASE = 0x5200;
const QK_MOMENTARY_BASE = 0x5220;
const QK_TOGGLE_LAYER_BASE = 0x5260;
const QK_MACRO_BASE = 0x7700;

const MODIFIER_WRAPPER_BITS: Readonly<Record<string, number>> = {
  LCTL: 0x0100,
  C: 0x0100,
  LSFT: 0x0200,
  S: 0x0200,
  LALT: 0x0400,
  A: 0x0400,
  LGUI: 0x0800,
  G: 0x0800,
  RCTL: 0x1100,
  RSFT: 0x1200,
  RALT: 0x1400,
  RGUI: 0x1800,
};

function buildQmkKeycodeTable(): Readonly<Record<string, number>> {
  const table: Record<string, number> = {
    KC_NO: 0x0000,
    KC_TRNS: 0x0001,
    _______: 0x0001,
    KC_ENT: 0x0028,
    KC_ENTER: 0x0028,
    KC_ESC: 0x0029,
    KC_ESCAPE: 0x0029,
    KC_BSPC: 0x002a,
    KC_BACKSPACE: 0x002a,
    KC_TAB: 0x002b,
    KC_SPC: 0x002c,
    KC_SPACE: 0x002c,
    KC_MINS: 0x002d,
    KC_MINUS: 0x002d,
    KC_EQL: 0x002e,
    KC_EQUAL: 0x002e,
    KC_LBRC: 0x002f,
    KC_RBRC: 0x0030,
    KC_BSLS: 0x0031,
    KC_NUHS: 0x0032,
    KC_SCLN: 0x0033,
    KC_QUOT: 0x0034,
    KC_GRV: 0x0035,
    KC_COMM: 0x0036,
    KC_DOT: 0x0037,
    KC_SLSH: 0x0038,
    KC_CAPS: 0x0039,
    KC_PSCR: 0x0046,
    KC_SCRL: 0x0047,
    KC_PAUS: 0x0048,
    KC_INS: 0x0049,
    KC_HOME: 0x004a,
    KC_PGUP: 0x004b,
    KC_DEL: 0x004c,
    KC_DELETE: 0x004c,
    KC_END: 0x004d,
    KC_PGDN: 0x004e,
    KC_RGHT: 0x004f,
    KC_RIGHT: 0x004f,
    KC_LEFT: 0x0050,
    KC_DOWN: 0x0051,
    KC_UP: 0x0052,
    KC_MUTE: 0x00a8,
    KC_VOLU: 0x00a9,
    KC_VOLD: 0x00aa,
    KC_MNXT: 0x00ab,
    KC_MPRV: 0x00ac,
    KC_MSTP: 0x00ad,
    KC_MPLY: 0x00ae,
    KC_LCTL: 0x00e0,
    KC_LSFT: 0x00e1,
    KC_LALT: 0x00e2,
    KC_LGUI: 0x00e3,
    KC_RCTL: 0x00e4,
    KC_RSFT: 0x00e5,
    KC_RALT: 0x00e6,
    KC_RGUI: 0x00e7,
    RM_ON: 0x7840,
    RM_OFF: 0x7841,
    RM_TOGG: 0x7842,
    RGB_TOG: 0x7842,
    RM_NEXT: 0x7843,
    RGB_MOD: 0x7843,
    RM_PREV: 0x7844,
    RGB_RMOD: 0x7844,
    RM_HUEU: 0x7845,
    RGB_HUI: 0x7845,
    RM_HUED: 0x7846,
    RGB_HUD: 0x7846,
    RM_SATU: 0x7847,
    RGB_SAI: 0x7847,
    RM_SATD: 0x7848,
    RGB_SAD: 0x7848,
    RM_VALU: 0x7849,
    RGB_VAI: 0x7849,
    RM_VALD: 0x784a,
    RGB_VAD: 0x784a,
    RM_SPDU: 0x784b,
    RGB_SPI: 0x784b,
    RM_SPDD: 0x784c,
    RGB_SPD: 0x784c,
    QK_BOOT: 0x7c00,
    EE_CLR: 0x7c03,
  };

  for (let i = 0; i < 26; i += 1) {
    table[`KC_${String.fromCharCode(65 + i)}`] = 0x0004 + i;
  }
  for (let i = 1; i <= 9; i += 1) {
    table[`KC_${i}`] = 0x001d + i;
  }
  table.KC_0 = 0x0027;
  for (let i = 1; i <= 12; i += 1) {
    table[`KC_F${i}`] = 0x0039 + i;
  }
  for (let i = 13; i <= 24; i += 1) {
    table[`KC_F${i}`] = 0x0068 + (i - 13);
  }
  for (let i = 0; i < OWO_PAD_MACRO_SLOT_COUNT; i += 1) {
    const code = QK_MACRO_BASE + i;
    table[`MACRO_${i}`] = code;
    table[`MC_${i}`] = code;
    table[`M${i}`] = code;
  }
  return table;
}

const QMK_KEYCODE_TABLE = buildQmkKeycodeTable();

export const PAD_COMMON_KEYCODES = [
  "KC_F13",
  "KC_ENT",
  "KC_ESC",
  "KC_SPC",
  "KC_MPLY",
  "KC_MUTE",
  "LCTL(KC_C)",
  "LCTL(KC_V)",
  "RM_NEXT",
  "RM_VALU",
  "QK_BOOT",
  "EE_CLR",
  "MACRO_0",
  "MACRO_1",
  "MACRO_2",
] as const;

/** Default 4-layer AI companion keymap matching firmware/owo-pad/core/owo_pad_keymap_logic.c. */
const DEFAULT_LAYER_ZERO: readonly [PadKeyBinding, PadKeyBinding, PadKeyBinding] = [
  { label: "Voice", keycode: "KC_F13", macroText: "" },
  { label: "Accept", keycode: "KC_ENT", macroText: "" },
  { label: "Cancel", keycode: "KC_ESC", macroText: "" },
];

const DEFAULT_LAYERS: readonly (readonly [PadKeyBinding, PadKeyBinding, PadKeyBinding])[] = [
  DEFAULT_LAYER_ZERO,
  [
    { label: "Hold L1", keycode: "KC_TRNS", macroText: "" },
    { label: "Play", keycode: "KC_MPLY", macroText: "" },
    { label: "Mute", keycode: "KC_MUTE", macroText: "" },
  ],
  [
    { label: "RGB Next", keycode: "RM_NEXT", macroText: "" },
    { label: "Bright+", keycode: "RM_VALU", macroText: "" },
    { label: "Hold L2", keycode: "KC_TRNS", macroText: "" },
  ],
  [
    { label: "UF2 Boot", keycode: "QK_BOOT", macroText: "" },
    { label: "Hold L3", keycode: "KC_TRNS", macroText: "" },
    { label: "EE Clear", keycode: "EE_CLR", macroText: "" },
  ],
];

function createEmptyMacroSlots(): readonly string[] {
  return Array.from({ length: OWO_PAD_MACRO_SLOT_COUNT }, () => "");
}

/**
 * Resolves a QMK/Vial keycode string (basic, media, RGB Matrix, macros, layer ops,
 * modifier wrappers, or explicit 16-bit hex 0x0000..0xFFFF). Rejects unknown inputs
 * instead of silently falling back to KC_NO (0x0000).
 */
export function resolveQmkKeycode(keycodeInput: string): QmkKeycodeResolution {
  const trimmed = keycodeInput.trim();
  if (trimmed.length === 0) {
    return { ok: false, message: "Keycode cannot be empty." };
  }

  if (/^0x/i.test(trimmed)) {
    const hexMatch = /^0x([0-9a-fA-F]{1,4})$/.exec(trimmed);
    if (!hexMatch || !hexMatch[1]) {
      return {
        ok: false,
        message: `Invalid hex keycode "${trimmed}". Expected 16-bit hex from 0x0000 to 0xFFFF.`,
      };
    }
    const code = Number.parseInt(hexMatch[1], 16);
    const normalized = `0x${code.toString(16).toUpperCase().padStart(4, "0")}`;
    return { ok: true, code, normalized };
  }

  const upper = trimmed.toUpperCase();
  const direct = QMK_KEYCODE_TABLE[upper];
  if (direct !== undefined) {
    return { ok: true, code: direct, normalized: upper };
  }

  const funcMatch = /^([A-Z0-9_]+)\((.+)\)$/.exec(upper);
  if (funcMatch && funcMatch[1] && funcMatch[2]) {
    const fnName = funcMatch[1];
    const innerRaw = funcMatch[2].trim();

    if (fnName === "MO" || fnName === "TG" || fnName === "TO") {
      if (!/^[0-9]+$/.test(innerRaw)) {
        return { ok: false, message: `Invalid layer index in "${trimmed}". Expected 0..${OWO_PAD_LAYER_COUNT - 1}.` };
      }
      const layer = Number.parseInt(innerRaw, 10);
      if (layer < 0 || layer >= OWO_PAD_LAYER_COUNT) {
        return {
          ok: false,
          message: `Layer ${layer} in "${trimmed}" is out of range (0..${OWO_PAD_LAYER_COUNT - 1}).`,
        };
      }
      const base = fnName === "MO" ? QK_MOMENTARY_BASE : fnName === "TG" ? QK_TOGGLE_LAYER_BASE : QK_TO_BASE;
      return { ok: true, code: base + layer, normalized: `${fnName}(${layer})` };
    }

    if (fnName === "LT") {
      const commaIndex = innerRaw.indexOf(",");
      if (commaIndex === -1) {
        return { ok: false, message: `Invalid layer-tap syntax "${trimmed}". Expected LT(layer, KC_...).` };
      }
      const layerPart = innerRaw.slice(0, commaIndex).trim();
      const keyPart = innerRaw.slice(commaIndex + 1).trim();
      if (!/^[0-9]+$/.test(layerPart)) {
        return { ok: false, message: `Invalid layer index in "${trimmed}".` };
      }
      const layer = Number.parseInt(layerPart, 10);
      if (layer < 0 || layer >= OWO_PAD_LAYER_COUNT) {
        return {
          ok: false,
          message: `Layer ${layer} in "${trimmed}" is out of range (0..${OWO_PAD_LAYER_COUNT - 1}).`,
        };
      }
      const innerKey = resolveQmkKeycode(keyPart);
      if (!innerKey.ok) {
        return innerKey;
      }
      if (innerKey.code > QK_BASIC_MAX) {
        return {
          ok: false,
          message: `LT() only wraps basic keycodes (0x0000..0x00FF); "${keyPart}" is not a basic keycode.`,
        };
      }
      return {
        ok: true,
        code: QK_LAYER_TAP_BASE | (layer << 8) | innerKey.code,
        normalized: `LT(${layer}, ${innerKey.normalized})`,
      };
    }

    const modBits = MODIFIER_WRAPPER_BITS[fnName];
    if (modBits !== undefined) {
      const innerKey = resolveQmkKeycode(innerRaw);
      if (!innerKey.ok) {
        return innerKey;
      }
      if (innerKey.code > QK_MODS_MAX) {
        return {
          ok: false,
          message: `Modifier ${fnName}() can only wrap basic or modified keycodes; "${innerRaw}" cannot be modified.`,
        };
      }
      const outerRight = (modBits & QK_MODS_RIGHT_BIT) !== 0;
      const innerHasMods = innerKey.code >= QK_MODS_MIN;
      const innerRight = (innerKey.code & QK_MODS_RIGHT_BIT) !== 0;
      if (innerHasMods && outerRight !== innerRight) {
        return {
          ok: false,
          message: `Cannot combine left and right modifiers in one QMK keycode: "${trimmed}".`,
        };
      }
      return {
        ok: true,
        code: modBits | innerKey.code,
        normalized: `${fnName}(${innerKey.normalized})`,
      };
    }
  }

  return {
    ok: false,
    message: `Unknown QMK/Vial keycode "${trimmed}". Use a standard QMK keycode (e.g. KC_A, LCTL(KC_C), MACRO_0) or 16-bit hex (0x0000–0xFFFF).`,
  };
}

/** Returns the 0..15 macro slot index if `numericKeycode` is QK_MACRO_0..15, otherwise null. */
export function extractMacroSlotIndex(numericKeycode: number): number | null {
  if (numericKeycode >= QK_MACRO_BASE && numericKeycode < QK_MACRO_BASE + OWO_PAD_MACRO_SLOT_COUNT) {
    return numericKeycode - QK_MACRO_BASE;
  }
  return null;
}

/**
 * Encodes a VIA dynamic keymap keycode assignment into a 32-byte Raw HID packet.
 * Throws if `keycodeName` is unknown or layer/key indices are out of bounds.
 */
export function buildVialSetKeycodePacket(
  layerIndex: number,
  keyIndex: 0 | 1 | 2,
  keycodeName: string,
): Uint8Array<ArrayBuffer> {
  if (!Number.isInteger(layerIndex) || layerIndex < 0 || layerIndex >= OWO_PAD_LAYER_COUNT) {
    throw new Error(`Invalid OwO Pad layer index ${layerIndex}; expected 0..${OWO_PAD_LAYER_COUNT - 1}.`);
  }
  if (!Number.isInteger(keyIndex) || keyIndex < 0 || keyIndex > 2) {
    throw new Error(`Invalid OwO Pad key index ${keyIndex}; expected 0..2.`);
  }
  const resolved = resolveQmkKeycode(keycodeName);
  if (!resolved.ok) {
    throw new Error(resolved.message);
  }
  const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
  packet[0] = VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE;
  packet[1] = layerIndex & 0xff;
  packet[2] = 0; // Row 0 (1x3 OwO Pad direct-pin matrix)
  packet[3] = keyIndex & 0xff;
  packet[4] = (resolved.code >>> 8) & 0xff;
  packet[5] = resolved.code & 0xff;
  return packet;
}

/**
 * Serializes all 16 OwO Pad VIA macro slots as null-terminated printable ASCII strings
 * matching vial-kb/vial-qmk `dynamic_keymap_macro_send()`.
 */
export function encodeViaMacroBuffer(
  macros: readonly string[],
): { readonly ok: true; readonly bytes: Uint8Array } | { readonly ok: false; readonly message: string } {
  if (macros.length > OWO_PAD_MACRO_SLOT_COUNT) {
    return {
      ok: false,
      message: `Expected at most ${OWO_PAD_MACRO_SLOT_COUNT} macro slots, got ${macros.length}.`,
    };
  }
  const encoded: number[] = [];
  for (let slot = 0; slot < OWO_PAD_MACRO_SLOT_COUNT; slot += 1) {
    const text = macros[slot] ?? "";
    for (let i = 0; i < text.length; i += 1) {
      const code = text.charCodeAt(i);
      const isAllowedAscii = (code >= 0x20 && code <= 0x7e) || code === 0x09 || code === 0x0a;
      if (!isAllowedAscii) {
        return {
          ok: false,
          message: `Macro slot ${slot} contains unsupported character (code 0x${code.toString(16)}); use printable ASCII only.`,
        };
      }
      encoded.push(code);
    }
    encoded.push(0x00);
  }
  return { ok: true, bytes: new Uint8Array(encoded) };
}

/**
 * Splits a serialized VIA macro buffer into 32-byte `id_dynamic_keymap_macro_set_buffer` (0x0F)
 * Raw HID packets of at most 28 payload bytes per packet.
 */
export function buildViaMacroSetBufferPackets(buffer: Uint8Array): readonly Uint8Array<ArrayBuffer>[] {
  const packets: Uint8Array<ArrayBuffer>[] = [];
  for (let offset = 0; offset < buffer.length; offset += VIA_MACRO_CHUNK_MAX_BYTES) {
    const chunkLength = Math.min(VIA_MACRO_CHUNK_MAX_BYTES, buffer.length - offset);
    const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
    packet[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER;
    packet[1] = (offset >>> 8) & 0xff;
    packet[2] = offset & 0xff;
    packet[3] = chunkLength;
    packet.set(buffer.subarray(offset, offset + chunkLength), 4);
    packets.push(packet);
  }
  return packets;
}

/** Builds a 32-byte VIA `id_get_keyboard_value` (0x02) + `id_switch_matrix_state` (0x03) poll packet. */
export function buildViaPollMatrixStatePacket(): Uint8Array<ArrayBuffer> {
  const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
  packet[0] = VIA_CMD_GET_KEYBOARD_VALUE;
  packet[1] = VIA_KB_VALUE_SWITCH_MATRIX_STATE;
  return packet;
}

/** Converts #RRGGBB to QMK/VialRGB 8-bit HSV [hue(0..255), sat(0..255)]. */
function hexToQmkHueSat(hexColor: string): readonly [number, number] {
  const parsed = parseHexColor(hexColor);
  if (!parsed.ok) return [175, 255];
  const r = parsed.value.r / 255;
  const g = parsed.value.g / 255;
  const b = parsed.value.b / 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const delta = max - min;
  const sat = max === 0 ? 0 : Math.round((delta / max) * 255);
  let hueDeg = 0;
  if (delta > 0) {
    if (max === r) hueDeg = 60 * (((g - b) / delta) % 6);
    else if (max === g) hueDeg = 60 * ((b - r) / delta + 2);
    else hueDeg = 60 * ((r - g) / delta + 4);
  }
  const normalizedDeg = (hueDeg + 360) % 360;
  return [Math.round((normalizedDeg / 360) * 255), sat];
}

function mapTerminalModeToVialRgbEffect(mode: OwoRgbMode): number {
  switch (mode) {
    case "off":
      return VIALRGB_EFFECT_OFF;
    case "solid":
    case "follow_avatar":
    case "pad_sync":
    case "uwu_match":
      return VIALRGB_EFFECT_SOLID_COLOR;
    case "breathe":
    case "pulse":
      return VIALRGB_EFFECT_BREATHING;
  }
}

/**
 * Builds a canonical 32-byte VialRGB SET_MODE packet (0x07, subcmd 0x41) matching
 * vial-kb/vial-qmk `vialrgb_effects.inc` & firmware/owo-pad, clamping brightness <= 85 (<= 148.2 mA).
 */
export function buildVialRgbModePacket(params: {
  readonly mode: OwoRgbMode;
  readonly colorHex: string;
  readonly brightnessPercent: number;
  readonly speedPercent?: number;
}): Uint8Array<ArrayBuffer> {
  const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
  const effectId = Math.min(OWO_PAD_VIALRGB_MAX_EFFECT_ID, mapTerminalModeToVialRgbEffect(params.mode));
  const [hue, sat] = hexToQmkHueSat(params.colorHex);
  const speed = Math.max(0, Math.min(255, Math.round(((params.speedPercent ?? 50) / 100) * 255)));
  const scaledValue = Math.round(
    (Math.max(0, Math.min(100, params.brightnessPercent)) / 100) * OWO_PAD_VIALRGB_SAFE_MAX_BRIGHTNESS,
  );
  const clampedValue = params.mode === "off" ? 0 : Math.min(OWO_PAD_VIALRGB_SAFE_MAX_BRIGHTNESS, scaledValue);

  packet[0] = VIA_CMD_LIGHTING_SET_VALUE;
  packet[1] = VIALRGB_CMD_MODE;
  packet[2] = effectId & 0xff;
  packet[3] = (effectId >>> 8) & 0xff;
  packet[4] = speed;
  packet[5] = hue;
  packet[6] = sat;
  packet[7] = clampedValue;
  return packet;
}

export function isWebHidSupported(): boolean {
  if (typeof navigator === "undefined") {
    return false;
  }
  return Boolean((navigator as unknown as BrowserHidNavigatorLike).hid);
}

/**
 * OwO Pad companion controller supporting Vial WebHID (0xFF60/0x61, VialRGB 0x40..0x44,
 * VIA macro buffer 0x0F, VIA switch matrix polling 0x02/0x03) and Offline Virtual Pad mode.
 * Enforces <= 148.2 mA (brightness <= 85) across 7x SK6812MINI-E.
 */
export class OwOPadController {
  private readonly listeners = new Set<(state: OwOPadState) => void>();
  private readonly matrixPollIntervalMs: number;
  private hidDevice: BrowserHidDeviceLike | null = null;
  private inputReportHandler: ((event: { data: DataView }) => void) | null = null;
  private hidDisconnectHandler: ((event: { device: BrowserHidDeviceLike }) => void) | null = null;
  private matrixPollTimer: ReturnType<typeof setInterval> | null = null;
  private matrixPollInFlight = false;
  private state: OwOPadState;

  public constructor(options: OwOPadControllerOptions = {}) {
    this.matrixPollIntervalMs = options.matrixPollIntervalMs ?? OWO_PAD_MATRIX_POLL_INTERVAL_MS;
    const initialRgb = this.computePadRgb("follow_avatar", OWO_AVATAR_ACCENT_HEX.idle, 65, "idle");
    this.state = {
      connectedMode: "virtual",
      deviceName: "Virtual OwO Pad (2×1 XDA)",
      activeLayer: 0,
      layers: DEFAULT_LAYERS,
      keys: DEFAULT_LAYER_ZERO,
      macros: createEmptyMacroSlots(),
      pressedKeys: [false, false, false],
      rgbMode: "follow_avatar",
      rgbColor: OWO_AVATAR_ACCENT_HEX.idle,
      rgbBrightness: 65,
      rgbEstMa: initialRgb.estimatedMa,
      rgbClamped: initialRgb.wasClamped,
      leds: initialRgb.leds,
      lastEventNote: "Offline simulator ready — click any 3D keycap or pad tile to test",
    };
  }

  public getState(): OwOPadState {
    return this.state;
  }

  public subscribe(listener: (state: OwOPadState) => void): () => void {
    this.listeners.add(listener);
    listener(this.state);
    return () => {
      this.listeners.delete(listener);
    };
  }

  public async connectWebHid(): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    const hidApi = (navigator as unknown as BrowserHidNavigatorLike).hid;
    if (!hidApi) {
      return {
        ok: false,
        message: "WebHID is unavailable in this browser. Use Chromium for live Vial WebHID configuration.",
      };
    }

    try {
      const devices = await hidApi.requestDevice({
        filters: [{ usagePage: OWO_PAD_VIAL_USAGE_PAGE, usage: OWO_PAD_VIAL_USAGE }],
      });
      const selected = devices[0];
      if (!selected) {
        return { ok: false, message: "No OwO Pad Vial HID device selected." };
      }
      if (!selected.opened) {
        await selected.open();
      }
      await this.closeExistingHidDevice();
      this.hidDevice = selected;

      const onReport = (event: { data: DataView }): void => {
        this.handleHidInputReport(event.data);
      };
      this.inputReportHandler = onReport;
      selected.addEventListener("inputreport", onReport);

      if (typeof hidApi.addEventListener === "function") {
        const onHidDisconnect = (event: { device: BrowserHidDeviceLike }): void => {
          if (event.device === this.hidDevice) {
            this.detachHidListeners();
            this.updateState({
              connectedMode: "virtual",
              deviceName: "Virtual OwO Pad (2×1 XDA)",
              pressedKeys: [false, false, false],
              lastEventNote: "OwO Pad USB disconnected — returned to virtual preview",
            });
          }
        };
        this.hidDisconnectHandler = onHidDisconnect;
        hidApi.addEventListener("disconnect", onHidDisconnect);
      }

      this.startMatrixPolling();

      this.updateState({
        connectedMode: "webhid",
        deviceName: selected.productName || "OwO Pad (Vial WebHID)",
        lastEventNote: "Connected over Vial Raw HID (0xFF60 / 0x61)",
      });
      return { ok: true };
    } catch (connectError) {
      const message = connectError instanceof Error ? connectError.message : String(connectError);
      return { ok: false, message };
    }
  }

  /** Sends one VIA [0x02, 0x03] switch matrix state poll if a WebHID device is open. */
  public async pollMatrixState(): Promise<boolean> {
    if (!this.hidDevice?.opened || this.matrixPollInFlight) {
      return false;
    }
    this.matrixPollInFlight = true;
    try {
      await this.hidDevice.sendReport(0, buildViaPollMatrixStatePacket());
      return true;
    } catch {
      return false;
    } finally {
      this.matrixPollInFlight = false;
    }
  }

  /** Handles VIA [0x02, 0x03, row0_mask] switch matrix responses from `id_get_keyboard_value`. */
  public handleHidInputReport(data: DataView): void {
    if (data.byteLength < 3) return;
    const commandId = data.getUint8(0);
    const valueId = data.getUint8(1);
    if (commandId === VIA_CMD_GET_KEYBOARD_VALUE && valueId === VIA_KB_VALUE_SWITCH_MATRIX_STATE) {
      const mask = data.getUint8(2);
      const nextPressed: readonly [boolean, boolean, boolean] = [
        (mask & 0x01) !== 0,
        (mask & 0x02) !== 0,
        (mask & 0x04) !== 0,
      ];
      const prev = this.state.pressedKeys;
      if (prev[0] === nextPressed[0] && prev[1] === nextPressed[1] && prev[2] === nextPressed[2]) {
        return;
      }
      this.updateState({
        pressedKeys: nextPressed,
        lastEventNote: `Live VIA matrix mask 0x${mask.toString(16)}`,
      });
    }
  }

  public async disconnectWebHid(): Promise<void> {
    await this.closeExistingHidDevice();
    this.updateState({
      connectedMode: "virtual",
      deviceName: "Virtual OwO Pad (2×1 XDA)",
      pressedKeys: [false, false, false],
      lastEventNote: "Switched back to Virtual OwO Pad preview",
    });
  }

  public setActiveLayer(layerIndex: number): void {
    if (layerIndex < 0 || layerIndex >= this.state.layers.length) {
      return;
    }
    const layerKeys = this.state.layers[layerIndex];
    if (!layerKeys) return;
    this.updateState({
      activeLayer: layerIndex,
      keys: layerKeys,
      lastEventNote: `Active layer → Layer ${layerIndex}`,
    });
  }

  public async updateKeyBinding(
    layerIndex: number,
    keyIndex: 0 | 1 | 2,
    binding: PadKeyBinding,
  ): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    // Checks before effects (PROG-064): validate layer, keycode, and macro text before mutating state or sending HID.
    if (!Number.isInteger(layerIndex) || layerIndex < 0 || layerIndex >= OWO_PAD_LAYER_COUNT) {
      return { ok: false, message: `Invalid layer index ${layerIndex}; expected 0..${OWO_PAD_LAYER_COUNT - 1}.` };
    }
    const resolved = resolveQmkKeycode(binding.keycode);
    if (!resolved.ok) {
      return { ok: false, message: resolved.message };
    }

    const macroSlot = extractMacroSlotIndex(resolved.code);
    let nextMacros = this.state.macros;
    let macroPackets: readonly Uint8Array<ArrayBuffer>[] = [];
    if (macroSlot !== null) {
      const updatedMacros = [...this.state.macros];
      updatedMacros[macroSlot] = binding.macroText;
      const encodedMacros = encodeViaMacroBuffer(updatedMacros);
      if (!encodedMacros.ok) {
        return { ok: false, message: encodedMacros.message };
      }
      nextMacros = updatedMacros;
      macroPackets = buildViaMacroSetBufferPackets(encodedMacros.bytes);
    }

    const normalizedBinding: PadKeyBinding = {
      label: binding.label,
      keycode: resolved.normalized,
      macroText: macroSlot !== null ? binding.macroText : "",
    };

    if (this.hidDevice?.opened) {
      const keycodePacket = buildVialSetKeycodePacket(layerIndex, keyIndex, resolved.normalized);
      try {
        await this.hidDevice.sendReport(0, keycodePacket);
        for (const macroPacket of macroPackets) {
          await this.hidDevice.sendReport(0, macroPacket);
        }
      } catch (sendError) {
        const message = sendError instanceof Error ? sendError.message : String(sendError);
        this.updateState({ lastEventNote: `Vial HID write failed: ${message}` });
        return { ok: false, message };
      }
    }

    const nextLayers = this.state.layers.map((layer, index) => {
      if (index !== layerIndex) return layer;
      const updated: [PadKeyBinding, PadKeyBinding, PadKeyBinding] = [layer[0], layer[1], layer[2]];
      updated[keyIndex] = normalizedBinding;
      return updated;
    });

    const activeKeys = nextLayers[this.state.activeLayer] ?? this.state.keys;
    this.updateState({
      layers: nextLayers,
      keys: activeKeys,
      macros: nextMacros,
      lastEventNote:
        macroSlot !== null
          ? `Key ${keyIndex + 1} (L${layerIndex}) → ${normalizedBinding.label} (${normalizedBinding.keycode}, macro slot ${macroSlot} updated)`
          : `Key ${keyIndex + 1} (L${layerIndex}) → ${normalizedBinding.label} (${normalizedBinding.keycode})`,
    });
    return { ok: true };
  }

  public async resetDefaults(): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    if (this.hidDevice?.opened) {
      const packet = new Uint8Array(VIA_RAW_HID_PACKET_SIZE);
      packet[0] = VIA_CMD_EEPROM_RESET;
      try {
        await this.hidDevice.sendReport(0, packet);
      } catch (sendError) {
        const message = sendError instanceof Error ? sendError.message : String(sendError);
        this.updateState({ lastEventNote: `Pad EEPROM reset failed: ${message}` });
        return { ok: false, message };
      }
    }

    const initialRgb = this.computePadRgb("follow_avatar", OWO_AVATAR_ACCENT_HEX.idle, 65, "idle");
    this.updateState({
      activeLayer: 0,
      layers: DEFAULT_LAYERS,
      keys: DEFAULT_LAYER_ZERO,
      macros: createEmptyMacroSlots(),
      pressedKeys: [false, false, false],
      rgbMode: "follow_avatar",
      rgbColor: OWO_AVATAR_ACCENT_HEX.idle,
      rgbBrightness: 65,
      rgbEstMa: initialRgb.estimatedMa,
      rgbClamped: initialRgb.wasClamped,
      leds: initialRgb.leds,
      lastEventNote: "OwO Pad keymaps & lighting restored to factory defaults",
    });
    return { ok: true };
  }

  public setKeyPressed(keyIndex: 0 | 1 | 2, pressed: boolean): void {
    const nextPressed: [boolean, boolean, boolean] = [
      this.state.pressedKeys[0],
      this.state.pressedKeys[1],
      this.state.pressedKeys[2],
    ];
    nextPressed[keyIndex] = pressed;
    const keyLabel = this.state.keys[keyIndex]?.label ?? `Key ${keyIndex + 1}`;
    this.updateState({
      pressedKeys: nextPressed,
      lastEventNote: pressed ? `Pressed ${keyLabel} (3.6 mm travel)` : `Released ${keyLabel}`,
    });
  }

  public async syncRgbFromTerminal(params: {
    readonly mode: OwoRgbMode;
    readonly color: string;
    readonly brightness: number;
    readonly speed?: number;
    readonly activeAvatar?: OwoAvatarState;
  }): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    const avatarState = params.activeAvatar ?? "idle";
    const effectiveColor =
      params.mode === "follow_avatar" ? OWO_AVATAR_ACCENT_HEX[avatarState] : params.color;
    const frame = this.computePadRgb(params.mode, effectiveColor, params.brightness, avatarState);
    this.updateState({
      rgbMode: params.mode,
      rgbColor: effectiveColor,
      rgbBrightness: params.brightness,
      rgbEstMa: frame.estimatedMa,
      rgbClamped: frame.wasClamped,
      leds: frame.leds,
      lastEventNote: `Coplanar RGB synced (${frame.estimatedMa} / ${OWO_PAD_RGB_HARD_MAX_CAP_MA} mA, max val ≤ ${OWO_PAD_VIALRGB_SAFE_MAX_BRIGHTNESS})`,
    });

    if (this.hidDevice?.opened) {
      const modePacket = buildVialRgbModePacket({
        mode: params.mode,
        colorHex: effectiveColor,
        brightnessPercent: params.brightness,
        speedPercent: params.speed,
      });

      try {
        await this.hidDevice.sendReport(0, modePacket);
      } catch (sendError) {
        const message = sendError instanceof Error ? sendError.message : String(sendError);
        this.updateState({ lastEventNote: `VialRGB HID sync failed: ${message}` });
        return { ok: false, message };
      }
    }
    return { ok: true };
  }

  private computePadRgb(
    mode: OwoRgbMode,
    hexColor: string,
    brightness: number,
    activeAvatar: OwoAvatarState,
  ) {
    const parsed = parseHexColor(hexColor);
    const color = parsed.ok ? parsed.value : { r: 0x7c, g: 0x5c, b: 0xff };
    return renderAmbientRgbFrame(
      {
        mode,
        color,
        brightnessPercent: brightness,
        speedPercent: 50,
        capMa: OWO_PAD_RGB_HARD_MAX_CAP_MA,
      },
      activeAvatar,
      0,
      OWO_PAD_RGB_LED_COUNT,
      OWO_PAD_RGB_HARD_MAX_CAP_MA,
    );
  }

  private startMatrixPolling(): void {
    this.stopMatrixPolling();
    if (this.matrixPollIntervalMs <= 0) {
      return;
    }
    this.matrixPollTimer = setInterval(() => {
      void this.pollMatrixState();
    }, this.matrixPollIntervalMs);
  }

  private stopMatrixPolling(): void {
    if (this.matrixPollTimer !== null) {
      clearInterval(this.matrixPollTimer);
      this.matrixPollTimer = null;
    }
    this.matrixPollInFlight = false;
  }

  private detachHidListeners(): void {
    this.stopMatrixPolling();
    if (this.hidDevice && this.inputReportHandler) {
      this.hidDevice.removeEventListener("inputreport", this.inputReportHandler);
    }
    if (this.hidDisconnectHandler && typeof navigator !== "undefined") {
      const hidApi = (navigator as unknown as BrowserHidNavigatorLike).hid;
      hidApi?.removeEventListener?.("disconnect", this.hidDisconnectHandler);
    }
    this.hidDevice = null;
    this.inputReportHandler = null;
    this.hidDisconnectHandler = null;
  }

  private async closeExistingHidDevice(): Promise<void> {
    const existing = this.hidDevice;
    this.detachHidListeners();
    if (existing && existing.opened) {
      try {
        await existing.close();
      } catch {
        // Ignore OS teardown errors if HID keypad was unplugged.
      }
    }
  }

  private updateState(patch: Partial<OwOPadState>): void {
    this.state = { ...this.state, ...patch };
    for (const listener of this.listeners) {
      listener(this.state);
    }
  }
}

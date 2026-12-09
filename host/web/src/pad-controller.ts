import {
  OWO_AVATAR_ACCENT_HEX,
  OWO_PAD_RGB_HARD_MAX_CAP_MA,
  OWO_PAD_RGB_LED_COUNT,
  parseHexColor,
  renderAmbientRgbFrame,
  type OwoAvatarState,
  type OwoRgbMode,
  type RgbColor,
} from "@owo-workshop/protocol";
import {
  BrokerTransport,
  WebHidTransport,
  createDefaultPadHidTransport,
  isWebHidSupported,
  type BrowserHidDeviceLike,
  type OwOControlCaller,
  type PadHidTransport,
} from "./pad-hid-transport.js";

export { isWebHidSupported, type BrowserHidDeviceLike };

export interface PadKeyBinding {
  readonly label: string;
  readonly keycode: string;
  readonly macroText: string;
}

/** Bindable OwO Macros built-in action metadata surfaced in OwO Hardware for 1-tap OwO Pad keys. */
export interface PadHelperActionPreset {
  readonly actionId: string;
  readonly label: string;
  readonly keyLabel: string;
  readonly recommendedKeycode: string;
  readonly supportedKeycodes: readonly string[];
  readonly helperActionJson: string;
  readonly description: string;
}

export const OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID = "mux.focus_next_attention";

export const OWO_HELPER_ACTION_PRESETS: readonly PadHelperActionPreset[] = [
  {
    actionId: OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID,
    label: "Focus Next Attention (OwO Mux)",
    keyLabel: "Next Attn",
    recommendedKeycode: "KC_F16",
    supportedKeycodes: ["KC_F13", "KC_F16", "KC_F17", "KC_F18"],
    helperActionJson: '{"action": "mux.focus_next_attention"}',
    description:
      "Bind an OwO Pad key to F16-F18 (or F13 Hop) and select Focus Next Attention (OwO Mux) in OwO Macros to jump to any yellow or red session in one tap.",
  },
] as const;

/** Looks up a built-in OwO Macros action preset by canonical action ID (`null` when unknown). */
export function findHelperActionPreset(actionId: string): PadHelperActionPreset | null {
  return OWO_HELPER_ACTION_PRESETS.find((preset) => preset.actionId === actionId) ?? null;
}

export interface OwOPadState {
  readonly connectedMode: "virtual" | "webhid" | "broker";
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

export interface OwOPadControllerOptions {
  /** Switch matrix polling interval in ms while HID is open (0 disables background polling). */
  readonly matrixPollIntervalMs?: number;
  /** Timeout in ms for VIA request-response transactions (0x0D/0x0E macro buffer reads). */
  readonly hidResponseTimeoutMs?: number;
  /** Optional explicit HID transport (defaults to WebHID when supported, else BrokerTransport). */
  readonly transport?: PadHidTransport;
  /** Optional OwO Control RPC caller forwarded to default BrokerTransport when WebHID is absent. */
  readonly controlCall?: OwOControlCaller;
}

export type PadMacroPresetId = "yes" | "yes_return" | "no" | "no_return";

export interface PadMacroPreset {
  readonly id: PadMacroPresetId;
  readonly label: string;
  readonly text: string;
  readonly description: string;
}

/** Four built-in Vial macro-slot presets for quick agent confirmation/rejection on OwO Pad. */
export const OWO_PAD_MACRO_PRESETS: readonly PadMacroPreset[] = [
  {
    id: "yes",
    label: "yes",
    text: "yes",
    description: 'Types "yes" without pressing Return.',
  },
  {
    id: "yes_return",
    label: "yes + Return",
    text: "yes\n",
    description: 'Types "yes" followed by Return.',
  },
  {
    id: "no",
    label: "no",
    text: "no",
    description: 'Types "no" without pressing Return.',
  },
  {
    id: "no_return",
    label: "no + Return",
    text: "no\n",
    description: 'Types "no" followed by Return.',
  },
] as const;

export function findPadMacroPreset(presetId: string): PadMacroPreset | null {
  return OWO_PAD_MACRO_PRESETS.find((preset) => preset.id === presetId) ?? null;
}

export type QmkKeycodeResolution =
  | { readonly ok: true; readonly code: number; readonly normalized: string }
  | { readonly ok: false; readonly message: string };

/**
 * Canonical VIA / VialRGB Raw HID command & subcommand IDs matching
 * vial-kb/vial-qmk (quantum/via.h, quantum/vialrgb.h, quantum/vialrgb_effects.inc)
 * and firmware/owo-pad/keyboards/owo_pad/ (32-byte packets).
 */
export const VIA_RAW_HID_PACKET_SIZE = 32;
export const VIA_CMD_GET_KEYBOARD_VALUE = 0x02;
export const VIA_KB_VALUE_SWITCH_MATRIX_STATE = 0x03;
export const VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE = 0x05;
export const VIA_CMD_LIGHTING_SET_VALUE = 0x07;
export const VIA_CMD_LIGHTING_GET_VALUE = 0x08;
export const VIA_CMD_EEPROM_RESET = 0x0a;
export const VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE = 0x0d;
export const VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER = 0x0e;
export const VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER = 0x0f;
/** Max payload bytes per 32-byte VIA macro buffer packet (32 - 4 header bytes). */
export const VIA_MACRO_CHUNK_MAX_BYTES = 28;
/** Max addressable byte length for VIA 16-bit big-endian macro buffer offsets. */
export const VIA_MACRO_BUFFER_MAX_BYTES = 0xffff;

export const VIALRGB_CMD_GET_INFO = 0x40;
export const VIALRGB_CMD_MODE = 0x41;
export const VIALRGB_CMD_SUPPORTED_OR_DIRECT = 0x42;
export const VIALRGB_CMD_GET_NUMBER_LEDS = 0x43;
export const VIALRGB_CMD_GET_LED_INFO = 0x44;

/** Canonical VialRGB effect IDs from vial-kb/vial-qmk quantum/vialrgb_effects.inc. */
export const VIALRGB_EFFECT_OFF = 0;
export const VIALRGB_EFFECT_SOLID_COLOR = 2;
export const VIALRGB_EFFECT_BREATHING = 6;

/**
 * Hardware-safe QMK/VialRGB brightness ceiling (0..255) locked in firmware/owo-pad/keyboards/owo_pad/keyboard.json:
 * 7 * 1.0 mA + 7 * 60.0 mA * (85 / 255) = 147.0 mA <= 148.2 mA.
 */
export const OWO_PAD_VIALRGB_SAFE_MAX_BRIGHTNESS = 85;
export const OWO_PAD_VIALRGB_MAX_EFFECT_ID = VIALRGB_EFFECT_BREATHING;
/** Physical 1x3 direct-pin switch count on OwO Pad (GP2/GP3/GP4). */
export const OWO_PAD_KEY_COUNT = 3;
/** Dynamic keymap layer count configured in firmware/owo-pad/keyboards/owo_pad/config.h. */
export const OWO_PAD_LAYER_COUNT = 4;
/** Dynamic macro slot count configured in firmware/owo-pad/keyboards/owo_pad/config.h. */
export const OWO_PAD_MACRO_SLOT_COUNT = 16;
/** 20 Hz VIA switch matrix polling cadence when OwO Pad WebHID is open. */
export const OWO_PAD_MATRIX_POLL_INTERVAL_MS = 50;
/** Default timeout for VIA 0x0D/0x0E EEPROM macro buffer queries over USB HID. */
const DEFAULT_HID_RESPONSE_TIMEOUT_MS = 500;
/** Minimum response length for VIA [0x02, 0x03, row0_mask] switch matrix reports. */
const VIA_MATRIX_RESPONSE_MIN_BYTES = 3;
/** Header bytes before payload in VIA 0x0E/0x0F macro buffer packets: [cmd, offHi, offLo, len]. */
const VIA_MACRO_PACKET_HEADER_BYTES = 4;
/** Allowed ASCII byte bounds for VIA null-delimited macro text (tab, LF, printable 0x20..0x7E). */
const ASCII_TAB = 0x09;
const ASCII_NEWLINE = 0x0a;
const ASCII_PRINTABLE_MIN = 0x20;
const ASCII_PRINTABLE_MAX = 0x7e;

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
  "KC_RCTL",
  "KC_F13",
  "KC_F16",
  "KC_F17",
  "KC_F18",
  "LT(1, KC_F13)",
  "LT(2, KC_ENT)",
  "LT(3, KC_NO)",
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

/** Default 4-layer "Talk / Hop / Confirm" keymap matching firmware/owo-pad/keyboards/owo_pad/keymaps/vial/keymap.c. */
const DEFAULT_LAYER_ZERO: readonly [PadKeyBinding, PadKeyBinding, PadKeyBinding] = [
  { label: "Talk", keycode: "KC_RCTL", macroText: "" },
  { label: "Hop", keycode: "LT(1, KC_F13)", macroText: "" },
  { label: "Confirm", keycode: "LT(2, KC_ENT)", macroText: "" },
];

export const TALK_HOP_CONFIRM_PRESET_LAYERS: readonly (readonly [PadKeyBinding, PadKeyBinding, PadKeyBinding])[] = [
  DEFAULT_LAYER_ZERO,
  [
    { label: "Macro 1", keycode: "KC_F16", macroText: "" },
    { label: "Hold L1", keycode: "KC_TRNS", macroText: "" },
    { label: "Macro 2", keycode: "KC_F17", macroText: "" },
  ],
  [
    { label: "Macro 3", keycode: "KC_F18", macroText: "" },
    { label: "RGB Next", keycode: "LT(3, KC_NO)", macroText: "" },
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

function validatePadKeyAddress(
  layerIndex: number,
  keyIndex: number,
): { readonly ok: true } | { readonly ok: false; readonly message: string } {
  if (!Number.isInteger(layerIndex) || layerIndex < 0 || layerIndex >= OWO_PAD_LAYER_COUNT) {
    return {
      ok: false,
      message: `Invalid OwO Pad layer index ${layerIndex}; expected 0..${OWO_PAD_LAYER_COUNT - 1}.`,
    };
  }
  if (!Number.isInteger(keyIndex) || keyIndex < 0 || keyIndex >= OWO_PAD_KEY_COUNT) {
    return {
      ok: false,
      message: `Invalid OwO Pad key index ${keyIndex}; expected 0..${OWO_PAD_KEY_COUNT - 1}.`,
    };
  }
  return { ok: true };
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
    const hexMatch = /^0x([0-9a-fA-F]{1,4})$/i.exec(trimmed);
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
    const functionName = funcMatch[1];
    const innerRaw = funcMatch[2].trim();

    if (functionName === "MO" || functionName === "TG" || functionName === "TO") {
      if (!/^[0-9]+$/.test(innerRaw)) {
        return {
          ok: false,
          message: `Invalid layer index in "${trimmed}". Expected 0..${OWO_PAD_LAYER_COUNT - 1}.`,
        };
      }
      const layer = Number.parseInt(innerRaw, 10);
      if (layer < 0 || layer >= OWO_PAD_LAYER_COUNT) {
        return {
          ok: false,
          message: `Layer ${layer} in "${trimmed}" is out of range (0..${OWO_PAD_LAYER_COUNT - 1}).`,
        };
      }
      const base =
        functionName === "MO" ? QK_MOMENTARY_BASE : functionName === "TG" ? QK_TOGGLE_LAYER_BASE : QK_TO_BASE;
      return { ok: true, code: base + layer, normalized: `${functionName}(${layer})` };
    }

    if (functionName === "LT") {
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

    const modifierBits = MODIFIER_WRAPPER_BITS[functionName];
    if (modifierBits !== undefined) {
      const innerKey = resolveQmkKeycode(innerRaw);
      if (!innerKey.ok) {
        return innerKey;
      }
      if (innerKey.code > QK_MODS_MAX) {
        return {
          ok: false,
          message: `Modifier ${functionName}() can only wrap basic or modified keycodes; "${innerRaw}" cannot be modified.`,
        };
      }
      const outerRight = (modifierBits & QK_MODS_RIGHT_BIT) !== 0;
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
        code: modifierBits | innerKey.code,
        normalized: `${functionName}(${innerKey.normalized})`,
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
  const addressCheck = validatePadKeyAddress(layerIndex, keyIndex);
  if (!addressCheck.ok) {
    throw new Error(addressCheck.message);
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
 * matching vial-kb/vial-qmk `dynamic_keymap_macro_send()`, bounded by `maxBufferBytes`.
 */
export function encodeViaMacroBuffer(
  macros: readonly string[],
  maxBufferBytes: number = VIA_MACRO_BUFFER_MAX_BYTES,
): { readonly ok: true; readonly bytes: Uint8Array } | { readonly ok: false; readonly message: string } {
  if (macros.length > OWO_PAD_MACRO_SLOT_COUNT) {
    return {
      ok: false,
      message: `Expected at most ${OWO_PAD_MACRO_SLOT_COUNT} macro slots, got ${macros.length}.`,
    };
  }
  const effectiveMax = Math.min(VIA_MACRO_BUFFER_MAX_BYTES, Math.max(0, Math.floor(maxBufferBytes)));
  const encoded: number[] = [];
  for (let slot = 0; slot < OWO_PAD_MACRO_SLOT_COUNT; slot += 1) {
    const text = macros[slot] ?? "";
    for (let i = 0; i < text.length; i += 1) {
      const code = text.charCodeAt(i);
      const isAllowedAscii =
        (code >= ASCII_PRINTABLE_MIN && code <= ASCII_PRINTABLE_MAX) ||
        code === ASCII_TAB ||
        code === ASCII_NEWLINE;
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
  if (encoded.length > effectiveMax) {
    return {
      ok: false,
      message: `Encoded macro buffer (${encoded.length} bytes) exceeds device EEPROM limit (${effectiveMax} bytes).`,
    };
  }
  return { ok: true, bytes: new Uint8Array(encoded) };
}

/** Decodes 16 null-terminated macro slots from a VIA EEPROM macro buffer read via 0x0E. */
export function decodeViaMacroBuffer(buffer: Uint8Array): readonly string[] {
  const slots: string[] = [];
  let cursor = 0;
  for (let slot = 0; slot < OWO_PAD_MACRO_SLOT_COUNT; slot += 1) {
    const chars: string[] = [];
    while (cursor < buffer.length) {
      const byte = buffer[cursor] ?? 0;
      cursor += 1;
      if (byte === 0x00) {
        break;
      }
      if (
        (byte >= ASCII_PRINTABLE_MIN && byte <= ASCII_PRINTABLE_MAX) ||
        byte === ASCII_TAB ||
        byte === ASCII_NEWLINE
      ) {
        chars.push(String.fromCharCode(byte));
      }
    }
    slots.push(chars.join(""));
  }
  return slots;
}

/** Builds a 32-byte VIA `id_dynamic_keymap_macro_get_buffer_size` (0x0D) query packet. */
export function buildViaMacroGetBufferSizePacket(): Uint8Array<ArrayBuffer> {
  const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
  packet[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE;
  return packet;
}

/** Builds a 32-byte VIA `id_dynamic_keymap_macro_get_buffer` (0x0E) chunk read packet. */
export function buildViaMacroGetBufferPacket(
  offset: number,
  size: number,
): Uint8Array<ArrayBuffer> {
  if (!Number.isInteger(offset) || offset < 0 || offset > VIA_MACRO_BUFFER_MAX_BYTES) {
    throw new Error(`Invalid VIA macro read offset ${offset}; expected 0..${VIA_MACRO_BUFFER_MAX_BYTES}.`);
  }
  if (!Number.isInteger(size) || size <= 0 || size > VIA_MACRO_CHUNK_MAX_BYTES) {
    throw new Error(`Invalid VIA macro read size ${size}; expected 1..${VIA_MACRO_CHUNK_MAX_BYTES}.`);
  }
  const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
  packet[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER;
  packet[1] = (offset >>> 8) & 0xff;
  packet[2] = offset & 0xff;
  packet[3] = size;
  return packet;
}

/**
 * Splits a serialized VIA macro buffer into 32-byte `id_dynamic_keymap_macro_set_buffer` (0x0F)
 * Raw HID packets of at most 28 payload bytes per packet.
 */
export function buildViaMacroSetBufferPackets(buffer: Uint8Array): readonly Uint8Array<ArrayBuffer>[] {
  if (buffer.length > VIA_MACRO_BUFFER_MAX_BYTES) {
    throw new Error(
      `VIA macro buffer length ${buffer.length} exceeds 16-bit offset ceiling (${VIA_MACRO_BUFFER_MAX_BYTES} bytes).`,
    );
  }
  const packets: Uint8Array<ArrayBuffer>[] = [];
  for (let offset = 0; offset < buffer.length; offset += VIA_MACRO_CHUNK_MAX_BYTES) {
    const chunkLength = Math.min(VIA_MACRO_CHUNK_MAX_BYTES, buffer.length - offset);
    const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
    packet[0] = VIA_CMD_DYNAMIC_KEYMAP_MACRO_SET_BUFFER;
    packet[1] = (offset >>> 8) & 0xff;
    packet[2] = offset & 0xff;
    packet[3] = chunkLength;
    packet.set(buffer.subarray(offset, offset + chunkLength), VIA_MACRO_PACKET_HEADER_BYTES);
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
  if (!Number.isFinite(params.brightnessPercent)) {
    throw new Error(`Invalid VialRGB brightnessPercent: ${String(params.brightnessPercent)}.`);
  }
  const rawSpeedPercent = params.speedPercent ?? 50;
  if (!Number.isFinite(rawSpeedPercent)) {
    throw new Error(`Invalid VialRGB speedPercent: ${String(rawSpeedPercent)}.`);
  }
  const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
  const effectId = Math.min(OWO_PAD_VIALRGB_MAX_EFFECT_ID, mapTerminalModeToVialRgbEffect(params.mode));
  const [hue, sat] = hexToQmkHueSat(params.colorHex);
  const speed = Math.max(0, Math.min(255, Math.round((rawSpeedPercent / 100) * 255)));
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

/**
 * Encodes one of the 4 built-in Vial macro presets (`yes`, `yes_return`, `no`, `no_return`)
 * into a null-delimited 16-slot VIA macro buffer using `encodeViaMacroBuffer`.
 */
export function buildPadMacroPresetBuffer(
  presetId: PadMacroPresetId,
  slotIndex: number,
  existingMacros: readonly string[] = createEmptyMacroSlots(),
  maxBufferBytes: number = VIA_MACRO_BUFFER_MAX_BYTES,
): { readonly ok: true; readonly bytes: Uint8Array; readonly preset: PadMacroPreset } | { readonly ok: false; readonly message: string } {
  const preset = findPadMacroPreset(presetId);
  if (!preset) {
    return { ok: false, message: `Unknown OwO Pad macro preset "${presetId}".` };
  }
  if (!Number.isInteger(slotIndex) || slotIndex < 0 || slotIndex >= OWO_PAD_MACRO_SLOT_COUNT) {
    return {
      ok: false,
      message: `Invalid OwO Pad macro slot ${slotIndex}; expected 0..${OWO_PAD_MACRO_SLOT_COUNT - 1}.`,
    };
  }
  const updatedMacros = Array.from(
    { length: OWO_PAD_MACRO_SLOT_COUNT },
    (_item, idx) => existingMacros[idx] ?? "",
  );
  updatedMacros[slotIndex] = preset.text;
  const encoded = encodeViaMacroBuffer(updatedMacros, maxBufferBytes);
  if (!encoded.ok) {
    return encoded;
  }
  return { ok: true, bytes: encoded.bytes, preset };
}

/**
 * Encodes one of the 4 built-in Vial macro presets into 32-byte VIA
 * `id_dynamic_keymap_macro_set_buffer` (0x0F) packets using `buildViaMacroSetBufferPackets`.
 */
export function buildPadMacroPresetPackets(
  presetId: PadMacroPresetId,
  slotIndex: number,
  existingMacros: readonly string[] = createEmptyMacroSlots(),
  maxBufferBytes: number = VIA_MACRO_BUFFER_MAX_BYTES,
):
  | { readonly ok: true; readonly packets: readonly Uint8Array<ArrayBuffer>[]; readonly preset: PadMacroPreset }
  | { readonly ok: false; readonly message: string } {
  const encoded = buildPadMacroPresetBuffer(presetId, slotIndex, existingMacros, maxBufferBytes);
  if (!encoded.ok) {
    return encoded;
  }
  return {
    ok: true,
    packets: buildViaMacroSetBufferPackets(encoded.bytes),
    preset: encoded.preset,
  };
}

/**
 * OwO Pad companion controller supporting Vial Raw HID over WebHID (`WebHidTransport`)
 * or `owo-control`'s `/api/svc/hardware/vial_*` proxy (`BrokerTransport`), plus Offline Virtual Pad mode.
 * Enforces <= 148.2 mA (brightness <= 85) across 7x SK6812MINI-E.
 */
export class OwOPadController {
  private readonly listeners = new Set<(state: OwOPadState) => void>();
  private readonly matrixPollIntervalMs: number;
  private readonly hidResponseTimeoutMs: number;
  private readonly configuredTransport: PadHidTransport | undefined;
  private readonly controlCall: OwOControlCaller | undefined;
  private activeTransport: PadHidTransport | null = null;
  private detachInputListener: (() => void) | null = null;
  private detachDisconnectListener: (() => void) | null = null;
  private matrixPollTimer: ReturnType<typeof setInterval> | null = null;
  private matrixPollInFlight = false;
  private hidOpQueue: Promise<void> = Promise.resolve();
  private deviceMacroBufferSize: number | null = null;
  private macrosHydratedFromDevice = false;
  private state: OwOPadState;

  public constructor(options: OwOPadControllerOptions = {}) {
    this.matrixPollIntervalMs = options.matrixPollIntervalMs ?? OWO_PAD_MATRIX_POLL_INTERVAL_MS;
    this.hidResponseTimeoutMs = options.hidResponseTimeoutMs ?? DEFAULT_HID_RESPONSE_TIMEOUT_MS;
    this.configuredTransport = options.transport;
    this.controlCall = options.controlCall;
    const initialRgb = this.computePadRgb("follow_avatar", OWO_AVATAR_ACCENT_HEX.idle, 65, "idle");
    this.state = {
      connectedMode: "virtual",
      deviceName: "Virtual OwO Pad (2×1 XDA)",
      activeLayer: 0,
      layers: TALK_HOP_CONFIRM_PRESET_LAYERS,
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

  /**
   * Connects using the configured transport, or automatically picks WebHID when available
   * and falls back to `BrokerTransport` (`/api/svc/hardware/vial_*`) when WebHID is missing.
   */
  public async connect(): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    const preferredMode = isWebHidSupported() ? "webhid" : "broker";
    const transport =
      this.configuredTransport ??
      (this.activeTransport && this.activeTransport.mode === preferredMode
        ? this.activeTransport
        : createDefaultPadHidTransport({ call: this.controlCall }));
    return this.connectWithTransport(transport);
  }

  /** Connects explicitly over browser WebHID (preserving GitHub Pages fallback behavior). */
  public async connectWebHid(): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    const transport =
      this.activeTransport instanceof WebHidTransport
        ? this.activeTransport
        : new WebHidTransport();
    return this.connectWithTransport(transport);
  }

  private async connectWithTransport(
    transport: PadHidTransport,
  ): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    const result = await transport.connect();
    if (!result.ok) {
      return result;
    }

    if (
      result.reusedExisting === true &&
      this.activeTransport === transport &&
      this.state.connectedMode === transport.mode
    ) {
      return { ok: true };
    }

    if (this.activeTransport && this.activeTransport !== transport) {
      await this.closeExistingTransport();
    } else {
      this.detachTransportListeners();
    }

    this.activeTransport = transport;
    this.deviceMacroBufferSize = null;
    this.macrosHydratedFromDevice = false;

    this.detachInputListener = transport.onInputReport((data) => {
      this.processMatrixInputReport(data);
    });
    this.detachDisconnectListener = transport.onDisconnect(() => {
      this.detachTransportListeners();
      this.activeTransport = null;
      this.updateState({
        connectedMode: "virtual",
        deviceName: "Virtual OwO Pad (2×1 XDA)",
        pressedKeys: [false, false, false],
        lastEventNote: "OwO Pad USB disconnected — returned to virtual preview",
      });
    });

    this.startMatrixPolling();

    this.updateState({
      connectedMode: transport.mode,
      deviceName: result.deviceName,
      lastEventNote:
        transport.mode === "broker"
          ? "Connected over owo-hw-broker Vial HID (/api/svc/hardware/vial_*)"
          : "Connected over Vial Raw HID (0xFF60 / 0x61)",
    });
    return { ok: true };
  }

  /** Sends one VIA [0x02, 0x03] switch matrix state poll if a HID transport is open. */
  public async pollMatrixState(): Promise<boolean> {
    const transport = this.activeTransport;
    if (!transport?.isOpen() || this.matrixPollInFlight) {
      return false;
    }
    this.matrixPollInFlight = true;
    try {
      await this.enqueueHidOperation(async () => {
        if (this.activeTransport !== transport || !transport.isOpen()) {
          return;
        }
        await transport.sendReport(buildViaPollMatrixStatePacket());
      });
      return this.activeTransport === transport && transport.isOpen();
    } catch (pollError) {
      const message = pollError instanceof Error ? pollError.message : String(pollError);
      if (this.activeTransport === transport) {
        this.stopMatrixPolling();
        this.updateState({ lastEventNote: `VIA matrix poll stopped: ${message}` });
      }
      return false;
    } finally {
      if (this.activeTransport === transport) {
        this.matrixPollInFlight = false;
      }
    }
  }

  /** Handles VIA [0x02, 0x03, row0_mask] switch matrix responses and pending 0x0D/0x0E replies. */
  public handleHidInputReport(data: DataView): void {
    if (this.activeTransport instanceof WebHidTransport) {
      this.activeTransport.handleInputReport(data);
      return;
    }
    this.processMatrixInputReport(data);
  }

  private processMatrixInputReport(data: DataView): void {
    if (data.byteLength < VIA_MATRIX_RESPONSE_MIN_BYTES) return;
    const commandId = data.getUint8(0);
    const valueId = data.getUint8(1);
    if (commandId === VIA_CMD_GET_KEYBOARD_VALUE && valueId === VIA_KB_VALUE_SWITCH_MATRIX_STATE) {
      const mask = data.getUint8(2);
      const nextPressed: readonly [boolean, boolean, boolean] = [
        (mask & 0x01) !== 0,
        (mask & 0x02) !== 0,
        (mask & 0x04) !== 0,
      ];
      const previousPressed = this.state.pressedKeys;
      if (
        previousPressed[0] === nextPressed[0] &&
        previousPressed[1] === nextPressed[1] &&
        previousPressed[2] === nextPressed[2]
      ) {
        return;
      }
      this.updateState({
        pressedKeys: nextPressed,
        lastEventNote: `Live VIA matrix mask 0x${mask.toString(16)}`,
      });
    }
  }

  public async disconnect(): Promise<void> {
    await this.closeExistingTransport();
    this.updateState({
      connectedMode: "virtual",
      deviceName: "Virtual OwO Pad (2×1 XDA)",
      pressedKeys: [false, false, false],
      lastEventNote: "Switched back to Virtual OwO Pad preview",
    });
  }

  public async disconnectWebHid(): Promise<void> {
    await this.disconnect();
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
    // Checks before effects (PROG-064): validate address and keycode before any HID I/O or state write.
    const addressCheck = validatePadKeyAddress(layerIndex, keyIndex);
    if (!addressCheck.ok) {
      return addressCheck;
    }
    const resolved = resolveQmkKeycode(binding.keycode);
    if (!resolved.ok) {
      return { ok: false, message: resolved.message };
    }

    const macroSlot = extractMacroSlotIndex(resolved.code);
    const normalizedBinding: PadKeyBinding = {
      label: binding.label,
      keycode: resolved.normalized,
      macroText: macroSlot !== null ? binding.macroText : "",
    };

    return this.enqueueHidOperation(async () => {
      let nextMacros = this.state.macros;
      let encodedMacroBytes: Uint8Array | null = null;
      let macroPackets: readonly Uint8Array<ArrayBuffer>[] = [];

      if (macroSlot !== null) {
        // Hydrate existing hardware EEPROM macros via 0x0D/0x0E (or broker vial_get_macro_buffer) before writing offset 0 so sibling slots survive.
        if (this.activeTransport?.isOpen() && !this.macrosHydratedFromDevice) {
          const hydrateRes = await this.hydrateMacrosFromDeviceLocked(this.activeTransport);
          if (!hydrateRes.ok) {
            this.updateState({ lastEventNote: `Vial macro sync failed: ${hydrateRes.message}` });
            return hydrateRes;
          }
        }

        const updatedMacros = [...this.state.macros];
        updatedMacros[macroSlot] = binding.macroText;
        const maxBytes = this.deviceMacroBufferSize ?? VIA_MACRO_BUFFER_MAX_BYTES;
        const encodedMacros = encodeViaMacroBuffer(updatedMacros, maxBytes);
        if (!encodedMacros.ok) {
          return { ok: false, message: encodedMacros.message };
        }
        nextMacros = updatedMacros;
        encodedMacroBytes = encodedMacros.bytes;
        macroPackets = buildViaMacroSetBufferPackets(encodedMacros.bytes);
      }

      if (this.activeTransport?.isOpen()) {
        try {
          if (this.activeTransport instanceof BrokerTransport) {
            if (encodedMacroBytes !== null) {
              await this.activeTransport.setMacroBuffer({
                offset: 0,
                data: Array.from(encodedMacroBytes),
              });
            }
            await this.activeTransport.setKeymap({
              layer: layerIndex,
              row: 0,
              col: keyIndex,
              keycode: resolved.code,
            });
          } else {
            const keycodePacket = buildVialSetKeycodePacket(layerIndex, keyIndex, resolved.normalized);
            // Write macro buffer (0x0F) BEFORE binding keycode (0x05) so USB error never points key at partial data.
            for (const macroPacket of macroPackets) {
              await this.activeTransport.sendReport(macroPacket);
            }
            await this.activeTransport.sendReport(keycodePacket);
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
    });
  }

  /**
   * Writes the locked 4-layer "Talk / Hop / Confirm" preset (12 VIA slots) over Vial WebHID
   * when connected and updates virtual Digital Twin state immediately.
   */
  public async applyTalkHopConfirmPreset(): Promise<
    { readonly ok: true } | { readonly ok: false; readonly message: string }
  > {
    // Pre-build all 12 VIA packets before any HID I/O or state write (PROG-064).
    const plannedWrites: {
      readonly layerIndex: number;
      readonly keyIndex: 0 | 1 | 2;
      readonly binding: PadKeyBinding;
      readonly packet: Uint8Array<ArrayBuffer>;
    }[] = [];
    for (let layerIndex = 0; layerIndex < TALK_HOP_CONFIRM_PRESET_LAYERS.length; layerIndex += 1) {
      const layer = TALK_HOP_CONFIRM_PRESET_LAYERS[layerIndex];
      if (!layer) continue;
      for (let keyIndex = 0; keyIndex < OWO_PAD_KEY_COUNT; keyIndex += 1) {
        const slotIndex = keyIndex as 0 | 1 | 2;
        const binding = layer[slotIndex];
        plannedWrites.push({
          layerIndex,
          keyIndex: slotIndex,
          binding,
          packet: buildVialSetKeycodePacket(layerIndex, slotIndex, binding.keycode),
        });
      }
    }

    return this.enqueueHidOperation(async () => {
      const transport = this.activeTransport;
      const viaLive = Boolean(transport?.isOpen());
      let writtenCount = 0;

      if (transport?.isOpen()) {
        try {
          for (const write of plannedWrites) {
            if (this.activeTransport !== transport || !transport.isOpen()) {
              throw new Error("OwO Pad HID disconnected during preset write");
            }
            if (transport instanceof BrokerTransport) {
              const resolvedKey = resolveQmkKeycode(write.binding.keycode);
              if (!resolvedKey.ok) {
                throw new Error(resolvedKey.message);
              }
              await transport.setKeymap({
                layer: write.layerIndex,
                row: 0,
                col: write.keyIndex,
                keycode: resolvedKey.code,
              });
            } else {
              await transport.sendReport(write.packet);
            }
            writtenCount += 1;
          }
        } catch (sendError) {
          const reason = sendError instanceof Error ? sendError.message : String(sendError);
          if (writtenCount > 0) {
            // Mirror slots already committed to RP2040 EEPROM so Digital Twin stays truthful.
            const partialLayers: [PadKeyBinding, PadKeyBinding, PadKeyBinding][] = this.state.layers.map(
              (layer) => [layer[0], layer[1], layer[2]],
            );
            for (let i = 0; i < writtenCount; i += 1) {
              const applied = plannedWrites[i];
              const targetLayer = applied ? partialLayers[applied.layerIndex] : undefined;
              if (applied && targetLayer) {
                targetLayer[applied.keyIndex] = applied.binding;
              }
            }
            const activeKeys = partialLayers[this.state.activeLayer] ?? this.state.keys;
            const partialMessage = `Partial write (${writtenCount}/${plannedWrites.length} slots written to hardware before error: ${reason}); retry preset or reset defaults`;
            this.updateState({
              layers: partialLayers,
              keys: activeKeys,
              lastEventNote: partialMessage,
            });
            return { ok: false, message: partialMessage };
          }
          this.updateState({ lastEventNote: `Talk / Hop / Confirm preset write failed: ${reason}` });
          return { ok: false, message: reason };
        }
      }

      this.updateState({
        activeLayer: 0,
        layers: TALK_HOP_CONFIRM_PRESET_LAYERS,
        keys: DEFAULT_LAYER_ZERO,
        lastEventNote: viaLive
          ? "Applied Talk / Hop / Confirm preset across all 4 layers (12 VIA slots written)"
          : "Applied Talk / Hop / Confirm preset to Virtual OwO Pad (connect Vial WebHID to flash)",
      });
      return { ok: true };
    });
  }

  public async bindHelperActionPreset(
    layerIndex: number,
    keyIndex: 0 | 1 | 2,
    actionId: string,
  ): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    const preset = findHelperActionPreset(actionId);
    if (!preset) {
      return {
        ok: false,
        message: `Unknown OwO Macros action "${actionId}".`,
      };
    }
    const result = await this.updateKeyBinding(layerIndex, keyIndex, {
      label: preset.keyLabel,
      keycode: preset.recommendedKeycode,
      macroText: "",
    });
    if (!result.ok) {
      return result;
    }
    this.updateState({
      lastEventNote: `Bound L${layerIndex} Key ${keyIndex + 1} to ${preset.recommendedKeycode} for OwO Macros ${preset.actionId} (${preset.helperActionJson})`,
    });
    return { ok: true };
  }

  public async applyMacroPreset(
    layerIndex: number,
    keyIndex: 0 | 1 | 2,
    slotIndex: number,
    presetId: PadMacroPresetId,
  ): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    const preset = findPadMacroPreset(presetId);
    if (!preset) {
      return { ok: false, message: `Unknown OwO Pad macro preset "${presetId}".` };
    }
    if (!Number.isInteger(slotIndex) || slotIndex < 0 || slotIndex >= OWO_PAD_MACRO_SLOT_COUNT) {
      return {
        ok: false,
        message: `Invalid OwO Pad macro slot ${slotIndex}; expected 0..${OWO_PAD_MACRO_SLOT_COUNT - 1}.`,
      };
    }
    return this.updateKeyBinding(layerIndex, keyIndex, {
      label: preset.label,
      keycode: `MACRO_${slotIndex}`,
      macroText: preset.text,
    });
  }

  public async resetDefaults(): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    return this.enqueueHidOperation(async () => {
      if (this.activeTransport?.isOpen()) {
        try {
          if (this.activeTransport instanceof BrokerTransport) {
            await this.activeTransport.resetEeprom();
          } else {
            const packet = new Uint8Array(new ArrayBuffer(VIA_RAW_HID_PACKET_SIZE));
            packet[0] = VIA_CMD_EEPROM_RESET;
            await this.activeTransport.sendReport(packet);
          }
        } catch (sendError) {
          const message = sendError instanceof Error ? sendError.message : String(sendError);
          this.updateState({ lastEventNote: `Pad EEPROM reset failed: ${message}` });
          return { ok: false, message };
        }
      }

      this.macrosHydratedFromDevice = true;
      const initialRgb = this.computePadRgb("follow_avatar", OWO_AVATAR_ACCENT_HEX.idle, 65, "idle");
      this.updateState({
        activeLayer: 0,
        layers: TALK_HOP_CONFIRM_PRESET_LAYERS,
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
    });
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

    let modePacket: Uint8Array<ArrayBuffer>;
    try {
      modePacket = buildVialRgbModePacket({
        mode: params.mode,
        colorHex: effectiveColor,
        brightnessPercent: params.brightness,
        speedPercent: params.speed,
      });
    } catch (buildError) {
      const message = buildError instanceof Error ? buildError.message : String(buildError);
      return { ok: false, message };
    }

    return this.enqueueHidOperation(async () => {
      if (this.activeTransport?.isOpen()) {
        try {
          await this.activeTransport.sendReport(modePacket);
        } catch (sendError) {
          const message = sendError instanceof Error ? sendError.message : String(sendError);
          this.updateState({ lastEventNote: `VialRGB HID sync failed: ${message}` });
          return { ok: false, message };
        }
      }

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
      return { ok: true };
    });
  }

  private async hydrateMacrosFromDeviceLocked(
    transport: PadHidTransport,
  ): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    try {
      if (transport instanceof BrokerTransport) {
        const firstPage = await transport.getMacroBuffer({ offset: 0 });
        if (firstPage.bufferSize === 0) {
          return { ok: false, message: "OwO Pad reported 0-byte VIA macro buffer." };
        }
        const rawBuffer = new Uint8Array(firstPage.bufferSize);
        let filled = Math.min(firstPage.data.length, firstPage.bufferSize);
        rawBuffer.set(firstPage.data.subarray(0, filled), 0);
        while (filled < firstPage.bufferSize) {
          const nextPage = await transport.getMacroBuffer({ offset: filled });
          if (nextPage.data.length === 0) {
            return {
              ok: false,
              message: `OwO Pad macro buffer read stalled at offset ${filled}/${firstPage.bufferSize}.`,
            };
          }
          const copyLen = Math.min(nextPage.data.length, firstPage.bufferSize - filled);
          rawBuffer.set(nextPage.data.subarray(0, copyLen), filled);
          filled += copyLen;
        }
        this.deviceMacroBufferSize = firstPage.bufferSize;
        this.macrosHydratedFromDevice = true;
        this.updateState({ macros: decodeViaMacroBuffer(rawBuffer) });
        return { ok: true };
      }

      const sizeResponse = await transport.transactReport(
        buildViaMacroGetBufferSizePacket(),
        (data) => data.byteLength >= 3 && data.getUint8(0) === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER_SIZE,
        this.hidResponseTimeoutMs,
      );
      const bufferSize = (sizeResponse.getUint8(1) << 8) | sizeResponse.getUint8(2);
      if (bufferSize === 0) {
        return { ok: false, message: "OwO Pad reported 0-byte VIA macro buffer." };
      }

      const rawBuffer = new Uint8Array(bufferSize);
      for (let offset = 0; offset < bufferSize; offset += VIA_MACRO_CHUNK_MAX_BYTES) {
        const chunkLen = Math.min(VIA_MACRO_CHUNK_MAX_BYTES, bufferSize - offset);
        const chunkResponse = await transport.transactReport(
          buildViaMacroGetBufferPacket(offset, chunkLen),
          (data) =>
            data.byteLength >= VIA_MACRO_PACKET_HEADER_BYTES + chunkLen &&
            data.getUint8(0) === VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_BUFFER &&
            ((data.getUint8(1) << 8) | data.getUint8(2)) === offset,
          this.hidResponseTimeoutMs,
        );
        for (let i = 0; i < chunkLen; i += 1) {
          rawBuffer[offset + i] = chunkResponse.getUint8(VIA_MACRO_PACKET_HEADER_BYTES + i);
        }
      }

      this.deviceMacroBufferSize = bufferSize;
      this.macrosHydratedFromDevice = true;
      this.updateState({ macros: decodeViaMacroBuffer(rawBuffer) });
      return { ok: true };
    } catch (hydrateError) {
      const message = hydrateError instanceof Error ? hydrateError.message : String(hydrateError);
      return { ok: false, message: `Could not read existing OwO Pad macros before saving: ${message}` };
    }
  }

  private enqueueHidOperation<T>(operation: () => Promise<T>): Promise<T> {
    const next = this.hidOpQueue.then(operation, operation);
    this.hidOpQueue = next.then(
      () => undefined,
      () => undefined,
    );
    return next;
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
    if (this.matrixPollIntervalMs <= 0 || this.activeTransport?.mode === "broker") {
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

  private detachTransportListeners(): void {
    this.stopMatrixPolling();
    if (this.detachInputListener) {
      this.detachInputListener();
      this.detachInputListener = null;
    }
    if (this.detachDisconnectListener) {
      this.detachDisconnectListener();
      this.detachDisconnectListener = null;
    }
    this.deviceMacroBufferSize = null;
    this.macrosHydratedFromDevice = false;
  }

  private async closeExistingTransport(): Promise<void> {
    const existing = this.activeTransport;
    this.detachTransportListeners();
    this.activeTransport = null;
    if (existing) {
      try {
        await existing.disconnect();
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

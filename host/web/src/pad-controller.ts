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

/**
 * Canonical VIA / VialRGB Raw HID command & subcommand IDs matching
 * firmware/owo-pad/core/owo_pad_keymap_logic.h (32-byte packets).
 */
export const VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE = 0x05;
export const VIA_CMD_LIGHTING_SET_VALUE = 0x07;
export const VIA_CMD_LIGHTING_GET_VALUE = 0x08;
export const VIA_CMD_EEPROM_RESET = 0x0b;

export const VIALRGB_CMD_GET_INFO = 0x40;
export const VIALRGB_CMD_MODE = 0x41;
export const VIALRGB_CMD_SUPPORTED_OR_DIRECT = 0x42;
export const VIALRGB_CMD_GET_NUMBER_LEDS = 0x43;
export const VIALRGB_CMD_GET_LED_INFO = 0x44;

/**
 * Hardware-safe QMK/VialRGB brightness ceiling (0..255) locked in firmware/owo-pad:
 * 7 * 1.0 mA + 7 * 60.0 mA * (85 / 255) = 147.0 mA <= 148.2 mA.
 */
export const OWO_PAD_VIALRGB_SAFE_MAX_BRIGHTNESS = 85;
export const OWO_PAD_VIALRGB_MAX_EFFECT_ID = 6;

const QMK_KEYCODE_MAP: Readonly<Record<string, number>> = {
  KC_NO: 0x0000,
  KC_TRNS: 0x0001,
  KC_ENT: 0x0028,
  KC_ESC: 0x0029,
  KC_F13: 0x0068,
  KC_MUTE: 0x00a8,
  KC_MPLY: 0x00ae,
  KC_MPRV: 0x00ac,
  KC_MNXT: 0x00ab,
  RM_TOGG: 0x7842,
  RM_NEXT: 0x7843,
  RM_VALU: 0x7849,
  QK_BOOT: 0x7c00,
  EE_CLR: 0x7c03,
  MACRO_0: 0x7700,
  MACRO_1: 0x7701,
  MACRO_2: 0x7702,
};

export const PAD_COMMON_KEYCODES = [
  "KC_F13",
  "KC_ENT",
  "KC_ESC",
  "KC_MPLY",
  "KC_MUTE",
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

/** Encodes a VIA dynamic keymap keycode assignment into a 32-byte Raw HID packet. */
export function buildVialSetKeycodePacket(
  layerIndex: number,
  keyIndex: 0 | 1 | 2,
  keycodeName: string,
): Uint8Array<ArrayBuffer> {
  const packet = new Uint8Array(new ArrayBuffer(32));
  const numericKeycode = QMK_KEYCODE_MAP[keycodeName.trim()] ?? 0x0000;
  packet[0] = VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE;
  packet[1] = layerIndex & 0x03;
  packet[2] = 0; // Row 0 (1x3 OwO Pad direct-pin matrix)
  packet[3] = keyIndex & 0x03;
  packet[4] = (numericKeycode >>> 8) & 0xff;
  packet[5] = numericKeycode & 0xff;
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
      return 0;
    case "solid":
    case "follow_avatar":
    case "pad_sync":
    case "uwu_match":
      return 1;
    case "breathe":
      return 2;
    case "pulse":
      return 3;
  }
}

/**
 * Builds a canonical 32-byte VialRGB SET_MODE packet (0x07, subcmd 0x41) matching
 * firmware/owo-pad/core/owo_pad_keymap_logic.c, strictly clamping brightness <= 85 (<= 148.2 mA).
 */
export function buildVialRgbModePacket(params: {
  readonly mode: OwoRgbMode;
  readonly colorHex: string;
  readonly brightnessPercent: number;
  readonly speedPercent?: number;
}): Uint8Array<ArrayBuffer> {
  const packet = new Uint8Array(new ArrayBuffer(32));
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
 * OwO Pad companion controller supporting Vial WebHID (0xFF60/0x61, VialRGB 0x40..0x44)
 * and Offline Virtual Pad mode. Enforces <= 148.2 mA (brightness <= 85) across 7x SK6812MINI-E.
 */
export class OwOPadController {
  private readonly listeners = new Set<(state: OwOPadState) => void>();
  private hidDevice: BrowserHidDeviceLike | null = null;
  private inputReportHandler: ((event: { data: DataView }) => void) | null = null;
  private hidDisconnectHandler: ((event: { device: BrowserHidDeviceLike }) => void) | null = null;
  private state: OwOPadState;

  public constructor() {
    const initialRgb = this.computePadRgb("follow_avatar", OWO_AVATAR_ACCENT_HEX.idle, 65, "idle");
    this.state = {
      connectedMode: "virtual",
      deviceName: "Virtual OwO Pad (2×1 XDA)",
      activeLayer: 0,
      layers: DEFAULT_LAYERS,
      keys: DEFAULT_LAYER_ZERO,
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

  public handleHidInputReport(data: DataView): void {
    if (data.byteLength < 2) return;
    const reportTag = data.getUint8(0);
    if (reportTag === 0x02) {
      const mask = data.getUint8(1);
      this.updateState({
        pressedKeys: [(mask & 0x01) !== 0, (mask & 0x02) !== 0, (mask & 0x04) !== 0],
        lastEventNote: `Live HID matrix mask 0x${mask.toString(16)}`,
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
    const nextLayers = this.state.layers.map((layer, index) => {
      if (index !== layerIndex) return layer;
      const updated: [PadKeyBinding, PadKeyBinding, PadKeyBinding] = [layer[0], layer[1], layer[2]];
      updated[keyIndex] = binding;
      return updated;
    });

    const activeKeys = nextLayers[this.state.activeLayer] ?? this.state.keys;
    this.updateState({
      layers: nextLayers,
      keys: activeKeys,
      lastEventNote: `Key ${keyIndex + 1} (L${layerIndex}) → ${binding.label} (${binding.keycode})`,
    });

    if (this.hidDevice?.opened) {
      const packet = buildVialSetKeycodePacket(layerIndex, keyIndex, binding.keycode);
      try {
        await this.hidDevice.sendReport(0, packet);
      } catch (sendError) {
        const message = sendError instanceof Error ? sendError.message : String(sendError);
        this.updateState({ lastEventNote: `Vial HID write failed: ${message}` });
        return { ok: false, message };
      }
    }
    return { ok: true };
  }

  public async resetDefaults(): Promise<{ readonly ok: true } | { readonly ok: false; readonly message: string }> {
    const initialRgb = this.computePadRgb("follow_avatar", OWO_AVATAR_ACCENT_HEX.idle, 65, "idle");
    this.updateState({
      activeLayer: 0,
      layers: DEFAULT_LAYERS,
      keys: DEFAULT_LAYER_ZERO,
      pressedKeys: [false, false, false],
      rgbMode: "follow_avatar",
      rgbColor: OWO_AVATAR_ACCENT_HEX.idle,
      rgbBrightness: 65,
      rgbEstMa: initialRgb.estimatedMa,
      rgbClamped: initialRgb.wasClamped,
      leds: initialRgb.leds,
      lastEventNote: "OwO Pad keymaps & lighting restored to factory defaults",
    });

    if (this.hidDevice?.opened) {
      const packet = new Uint8Array(32);
      packet[0] = VIA_CMD_EEPROM_RESET;
      try {
        await this.hidDevice.sendReport(0, packet);
      } catch (sendError) {
        const message = sendError instanceof Error ? sendError.message : String(sendError);
        this.updateState({ lastEventNote: `Pad EEPROM reset failed: ${message}` });
        return { ok: false, message };
      }
    }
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

  private detachHidListeners(): void {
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

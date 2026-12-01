import {
  OWO_AVATAR_ACCENT_HEX,
  OWO_ERROR_CODE,
  OWO_RGB_CHANNEL_MAX_MA,
  OWO_RGB_HARD_MAX_CAP_MA,
  OWO_RGB_LED_COUNT,
  OWO_RGB_LED_IDLE_MA,
  type OwoAvatarState,
  type OwoRgbMode,
} from "./constants.js";
import { ok, protocolError, type Result } from "./errors.js";

export interface RgbColor {
  readonly r: number;
  readonly g: number;
  readonly b: number;
}

export interface RgbCurrentCapResult {
  readonly leds: readonly RgbColor[];
  readonly estimatedMa: number;
  readonly wasClamped: boolean;
}

export interface RgbRenderConfig {
  readonly mode: OwoRgbMode;
  readonly color: RgbColor;
  readonly brightnessPercent: number;
  readonly speedPercent: number;
  readonly capMa: number;
}

const RGB_CHANNEL_FULL_SCALE = 255;
const HEX_COLOR_PATTERN = /^#[0-9a-fA-F]{6}$/;

export function parseHexColor(hexString: string): Result<RgbColor> {
  if (!HEX_COLOR_PATTERN.test(hexString)) {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, `color "${hexString}" must match #RRGGBB`);
  }
  return ok({
    r: Number.parseInt(hexString.slice(1, 3), 16),
    g: Number.parseInt(hexString.slice(3, 5), 16),
    b: Number.parseInt(hexString.slice(5, 7), 16),
  });
}

export function formatHexColor(color: RgbColor): string {
  const clamp = (channel: number): string =>
    Math.max(0, Math.min(255, Math.round(channel)))
      .toString(16)
      .toUpperCase()
      .padStart(2, "0");
  return `#${clamp(color.r)}${clamp(color.g)}${clamp(color.b)}`;
}

/** Exact integer ceiling current model matching firmware/components/owo_core/src/owo_rgb_budget.c. */
export function estimateRgbMilliamps(leds: readonly RgbColor[]): number {
  if (leds.length === 0) {
    return 0;
  }
  const channelSum = leds.reduce((sum, led) => sum + led.r + led.g + led.b, 0);
  const activeMa = Math.floor(
    (channelSum * OWO_RGB_CHANNEL_MAX_MA + (RGB_CHANNEL_FULL_SCALE - 1)) / RGB_CHANNEL_FULL_SCALE,
  );
  const idleMa = leds.length * OWO_RGB_LED_IDLE_MA;
  return Math.min(65535, idleMa + activeMa);
}

/** Uniformly scales LED channels so total current never exceeds min(capMa, hardCapMa). */
export function applyRgbCurrentCap(
  leds: readonly RgbColor[],
  capMa: number,
  hardCapMa: number = OWO_RGB_HARD_MAX_CAP_MA,
): RgbCurrentCapResult {
  const effectiveCapMa = Math.min(capMa, hardCapMa);
  const initialMa = estimateRgbMilliamps(leds);
  const idleMa = leds.length * OWO_RGB_LED_IDLE_MA;

  if (initialMa <= effectiveCapMa) {
    return {
      leds: leds.map((led) => ({ r: led.r, g: led.g, b: led.b })),
      estimatedMa: initialMa,
      wasClamped: false,
    };
  }

  if (effectiveCapMa <= idleMa) {
    const black = leds.map(() => ({ r: 0, g: 0, b: 0 }));
    return {
      leds: black,
      estimatedMa: estimateRgbMilliamps(black),
      wasClamped: true,
    };
  }

  const channelSum = leds.reduce((sum, led) => sum + led.r + led.g + led.b, 0);
  const maxActiveMa = effectiveCapMa - idleMa;
  const maxChannelSum = Math.floor((maxActiveMa * RGB_CHANNEL_FULL_SCALE) / OWO_RGB_CHANNEL_MAX_MA);

  const scaledLeds = leds.map((led) => ({
    r: Math.floor((led.r * maxChannelSum) / channelSum),
    g: Math.floor((led.g * maxChannelSum) / channelSum),
    b: Math.floor((led.b * maxChannelSum) / channelSum),
  }));

  return {
    leds: scaledLeds,
    estimatedMa: estimateRgbMilliamps(scaledLeds),
    wasClamped: true,
  };
}

export function avatarAccentRgbColor(state: OwoAvatarState): RgbColor {
  const parsed = parseHexColor(OWO_AVATAR_ACCENT_HEX[state]);
  return parsed.ok ? parsed.value : { r: 0x7c, g: 0x5c, b: 0xff };
}

/** Renders a 6-LED SK6812MINI-E frame with current cap enforcement matching firmware owo_rgb_render_frame. */
export function renderAmbientRgbFrame(
  config: RgbRenderConfig,
  avatarState: OwoAvatarState,
  timeMs: number,
  ledCount: number = OWO_RGB_LED_COUNT,
  hardCapMa: number = OWO_RGB_HARD_MAX_CAP_MA,
): RgbCurrentCapResult {
  if (config.mode === "off" || config.brightnessPercent <= 0) {
    const offLeds = Array.from({ length: ledCount }, () => ({ r: 0, g: 0, b: 0 }));
    return applyRgbCurrentCap(offLeds, config.capMa, hardCapMa);
  }

  const baseColor = config.mode === "follow_avatar" ? avatarAccentRgbColor(avatarState) : config.color;
  const globalScale = Math.max(0, Math.min(100, config.brightnessPercent)) / 100;
  const speedHz = 0.25 + (Math.max(0, Math.min(100, config.speedPercent)) / 100) * 1.75;
  const phase = 2 * Math.PI * speedHz * (timeMs * 0.001);

  const rawLeds: RgbColor[] = Array.from({ length: ledCount }, (_, index) => {
    let modulation = 1.0;
    if (config.mode === "breathe") {
      modulation = 0.35 + 0.65 * (0.5 * (1 + Math.sin(phase)));
    } else if (config.mode === "pulse") {
      const ledPhase = phase + index * ((2 * Math.PI) / ledCount);
      modulation = 0.25 + 0.75 * (0.5 * (1 + Math.sin(ledPhase)));
    }
    const factor = globalScale * modulation;
    return {
      r: Math.max(0, Math.min(255, Math.round(baseColor.r * factor))),
      g: Math.max(0, Math.min(255, Math.round(baseColor.g * factor))),
      b: Math.max(0, Math.min(255, Math.round(baseColor.b * factor))),
    };
  });

  return applyRgbCurrentCap(rawLeds, config.capMa, hardCapMa);
}

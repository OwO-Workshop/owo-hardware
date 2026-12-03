/** Wire Protocol v1 constants matching docs/PROTOCOL.md and firmware/components/owo_core byte-for-byte. */

export const OWO_PROTOCOL_VERSION_V1 = 0x01;
export const OWO_PROTOCOL_HEADER_BYTES = 4;
export const OWO_PROTOCOL_CRC_BYTES = 2;
export const OWO_PROTOCOL_MIN_RAW_FRAME_BYTES = OWO_PROTOCOL_HEADER_BYTES + OWO_PROTOCOL_CRC_BYTES;
export const OWO_PROTOCOL_MAX_RAW_FRAME_BYTES = 4096;
export const OWO_PROTOCOL_MAX_PAYLOAD_BYTES =
  OWO_PROTOCOL_MAX_RAW_FRAME_BYTES - OWO_PROTOCOL_MIN_RAW_FRAME_BYTES;
/** Canonical COBS worst-case encoded size for 4096 bytes: 4096 + ceil(4096 / 254) = 4113 bytes. */
export const OWO_PROTOCOL_MAX_COBS_BYTES =
  OWO_PROTOCOL_MAX_RAW_FRAME_BYTES + Math.ceil(OWO_PROTOCOL_MAX_RAW_FRAME_BYTES / 254);
export const OWO_PROTOCOL_FRAME_DELIMITER = 0x00;

export const OWO_CRC16_POLYNOMIAL = 0x1021;
export const OWO_CRC16_INITIAL_VALUE = 0xffff;

export const OWO_FRAME_TYPE = {
  COMMAND: 0x01,
  BINARY_PIXEL: 0x02,
  RESPONSE: 0x03,
  EVENT: 0x04,
} as const;

export type OwoFrameType = (typeof OWO_FRAME_TYPE)[keyof typeof OWO_FRAME_TYPE];

/** Permanent Wire Protocol v1 numeric error codes (docs/PROTOCOL.md §4.3, PROG-069). */
export const OWO_ERROR_CODE = {
  OK: 0,
  ERR_INVALID_ARG: 1,
  ERR_FRAMING: 2,
  ERR_CRC: 3,
  ERR_UNSUPPORTED_VERSION: 4,
  ERR_UNKNOWN_COMMAND: 5,
  ERR_PAYLOAD_TOO_LARGE: 6,
  ERR_BOUNDS: 7,
  ERR_CONFIRMATION_REQUIRED: 8,
  ERR_AUDIO_NOT_READY: 9,
  ERR_STORAGE: 10,
  ERR_NOT_FOUND: 11,
  ERR_UNSUPPORTED_FORMAT: 12,
  ERR_OVERFLOW: 13,
} as const;

export type OwoErrorCode = (typeof OWO_ERROR_CODE)[keyof typeof OWO_ERROR_CODE];

export const OWO_ERROR_NAMES: Readonly<Record<OwoErrorCode, string>> = {
  [OWO_ERROR_CODE.OK]: "OK",
  [OWO_ERROR_CODE.ERR_INVALID_ARG]: "ERR_INVALID_ARG",
  [OWO_ERROR_CODE.ERR_FRAMING]: "ERR_FRAMING",
  [OWO_ERROR_CODE.ERR_CRC]: "ERR_CRC",
  [OWO_ERROR_CODE.ERR_UNSUPPORTED_VERSION]: "ERR_UNSUPPORTED_VERSION",
  [OWO_ERROR_CODE.ERR_UNKNOWN_COMMAND]: "ERR_UNKNOWN_COMMAND",
  [OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE]: "ERR_PAYLOAD_TOO_LARGE",
  [OWO_ERROR_CODE.ERR_BOUNDS]: "ERR_BOUNDS",
  [OWO_ERROR_CODE.ERR_CONFIRMATION_REQUIRED]: "ERR_CONFIRMATION_REQUIRED",
  [OWO_ERROR_CODE.ERR_AUDIO_NOT_READY]: "ERR_AUDIO_NOT_READY",
  [OWO_ERROR_CODE.ERR_STORAGE]: "ERR_STORAGE",
  [OWO_ERROR_CODE.ERR_NOT_FOUND]: "ERR_NOT_FOUND",
  [OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT]: "ERR_UNSUPPORTED_FORMAT",
  [OWO_ERROR_CODE.ERR_OVERFLOW]: "ERR_OVERFLOW",
};

export const OWO_DISPLAY_WIDTH = 600;
export const OWO_DISPLAY_HEIGHT = 450;
export const OWO_DISPLAY_BRIGHTNESS_DEFAULT = 200;
export const OWO_DISPLAY_BRIGHTNESS_MAX = 255;

export const OWO_PIXEL_HEADER_BYTES = 12;
export const OWO_PIXEL_MAX_DATA_BYTES =
  OWO_PROTOCOL_MAX_PAYLOAD_BYTES - OWO_PIXEL_HEADER_BYTES;
export const OWO_PIXEL_FLAG_FLUSH_ON_VSYNC = 0x01;

export const OWO_PIXEL_ENCODING = {
  RGB565_RAW: 0,
  RGB565_RLE: 1,
  QOI_RESERVED: 2,
} as const;

export type OwoPixelEncoding = (typeof OWO_PIXEL_ENCODING)[keyof typeof OWO_PIXEL_ENCODING];

export const OWO_AVATAR_STATES = [
  "idle",
  "thinking",
  "working",
  "happy",
  "alert",
  "sleeping",
] as const;

export type OwoAvatarState = (typeof OWO_AVATAR_STATES)[number];

export const OWO_AVATAR_ACCENT_HEX: Readonly<Record<OwoAvatarState, string>> = {
  idle: "#7C5CFF",
  thinking: "#00C8FF",
  working: "#FFA826",
  happy: "#22C55E",
  alert: "#FF3B30",
  sleeping: "#282A5C",
};

export const OWO_RGB_MODES = [
  "follow_avatar",
  "breathe",
  "pulse",
  "solid",
  "pad_sync",
  "uwu_match",
  "off",
] as const;

export type OwoRgbMode = (typeof OWO_RGB_MODES)[number];

export const OWO_BUILTIN_FOLEY_CLIPS = [
  "click_confirm",
  "chime_soft",
  "pulse_think",
  "ding_happy",
  "tone_alert",
  "whoosh_sleep",
] as const;

export type OwoBuiltinFoleyClipId = (typeof OWO_BUILTIN_FOLEY_CLIPS)[number];

export const OWO_RGB_LED_COUNT = 6;
export const OWO_PAD_RGB_LED_COUNT = 7;
export const OWO_RGB_LED_IDLE_MA = 1;
export const OWO_RGB_CHANNEL_MAX_MA = 20;
export const OWO_RGB_MIN_CAP_MA = 50;
export const OWO_RGB_DEFAULT_CAP_MA = 180;
export const OWO_RGB_HARD_MAX_CAP_MA = 200;
export const OWO_PAD_RGB_HARD_MAX_CAP_MA = 148;
export const OWO_RGB_BRIGHTNESS_DEFAULT = 65;
export const OWO_RGB_SPEED_DEFAULT = 50;

export const OWO_AUDIO_VOLUME_DEFAULT = 70;
export const OWO_AUDIO_VOLUME_MAX = 100;
export const OWO_AUDIO_HPF_CUTOFF_HZ = 300;
export const OWO_AUDIO_HW_GAIN_DB = 6;
export const OWO_AUDIO_MAX_WAV_BYTES = 262144;
export const OWO_AUDIO_ALLOWED_SAMPLE_RATES_HZ = [16000, 22050, 24000, 44100, 48000] as const;

export const OWO_ASSET_ID_MAX_LENGTH = 48;
export const OWO_ASSET_MAX_LIST = 16;
export const OWO_ASSET_UPLOAD_MAX_CHUNK_RAW_BYTES = 2048;

export const OWO_AVATAR_SUBTITLE_MAX_BYTES = 64;
export const OWO_TIMER_MAX_DURATION_MS = 2147483647;
export const OWO_CARD_TITLE_MAX_BYTES = 64;
export const OWO_CARD_LINE_MAX_BYTES = 80;
export const OWO_CARD_MAX_LINES = 6;
export const OWO_CARD_MONO_MAX_BYTES = 128;

export const OWO_TELEMETRY_MIN_RATE_HZ = 1;
export const OWO_TELEMETRY_MAX_RATE_HZ = 30;
export const OWO_TELEMETRY_DEFAULT_RATE_HZ = 25;

export const OWO_WIFI_SSID_MAX_BYTES = 32;
export const OWO_WIFI_PASSWORD_MAX_BYTES = 64;

export const OWO_FACTORY_WIPE_CONFIRM_TOKEN = "FACTORY_WIPE";
export const OWO_FIRMWARE_VERSION_DEFAULT = "0.1.0";
export const OWO_HW_REV_V3 = "S1-Audio V3";
export const OWO_BOARD_NAME_V3 = "OwO-Terminal-S1-Audio-V3";
export const OWO_CAPABILITIES_V3 = [
  "display_rm690b0",
  "audio_max98357a_300hz_hpf",
  "rgb_sk6812_6x",
  "telemetry_state",
  "factory_wipe",
] as const;

/** Known USB vendor IDs for auto-discovery prioritization (Espressif native CDC Port 2, Silicon Labs CP2102N Port 3). */
export const OWO_USB_ESPRESSIF_VENDOR_ID = 0x303a;
export const OWO_USB_SILABS_CP2102N_VENDOR_ID = 0x10c4;
export const OWO_USB_SILABS_CP2102N_PRODUCT_ID = 0xea60;
export const OWO_USB_DEFAULT_BAUD_RATE = 115200;

/** OwO Pad USB VID/PID (pid.codes VID 0x1209; test PID 0x0002 pending docs/pid-codes-registration.md PR merge). */
export const OWO_PAD_USB_VENDOR_ID = 0x1209;
export const OWO_PAD_USB_PRODUCT_ID = 0x0002;

/** Vial Raw HID usage page and usage ID for OwO Pad companion WebHID discovery. */
export const OWO_PAD_VIAL_USAGE_PAGE = 0xff60;
export const OWO_PAD_VIAL_USAGE = 0x61;

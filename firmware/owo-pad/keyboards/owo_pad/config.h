#pragma once

/* --- Locked Direct-Pin 1x3 MX Matrix (Zero Diodes, ADR-0011) --- */
#define MATRIX_ROWS 1
#define MATRIX_COLS 3
#define DIRECT_PINS { { GP2, GP3, GP4 } }
#define DEBOUNCE 5

/* --- Zero-External-Button RP2040 ROM UF2 Bootloader Entry --- */
#define BOOTMAGIC_ROW 0
#define BOOTMAGIC_COLUMN 0
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET_TIMEOUT 250U

/* --- Active GigaDevice GD25Q16ESIGR (208-mil SOP-8, 2 MB) QSPI Flash Boot2 ---
 * Default QMK RP2040 boot2 (W25Q080) is compatible with GD25Q16ESIGR and 2nd-source
 * Winbond W25Q128JVSIQ. Validate across 50x Rev A cold-boots; uncomment a fallback
 * below if any lot exhibits cold-boot XIP sensitivity:
 */
/* #define RP2040_FLASH_GD25Q64CS */
/* #define RP2040_FLASH_GENERIC_03H */

/* --- Dual-Source USB Handoff Sense (TI TPS2116DRLR ST -> GP29) --- */
#define OWO_PAD_USB_SRC_DET_PIN GP29
#define OWO_PAD_USB_HANDOFF_DEBOUNCE_MS 20
#define OWO_PAD_USB_HANDOFF_DISCONNECT_MS 50
#define OWO_PAD_USB_HANDOFF_COOLDOWN_MS 500

/* --- 7x Dual-Side SK6812MINI-E RGB Matrix (3 Per-Key +Z + 4 Underglow -Z) ---
 * Hard <= 148.2 mA firmware current budget per ADR-0011:
 *   7 LEDs * 1.0 mA quiescent + 7 * 60.0 mA * (85 / 255) = 7.0 + 140.0 = 147.0 mA <= 148.2 mA.
 */
#define WS2812_DI_PIN GP16
#define RGB_MATRIX_LED_COUNT 7
#define RGB_MATRIX_MAXIMUM_BRIGHTNESS 85
#define RGB_MATRIX_DEFAULT_VAL 70
#define RGB_MATRIX_SLEEP
#define RGB_MATRIX_FRAMEBUFFER_EFFECTS
#define RGB_MATRIX_KEYPRESSES

/* Curated VialRGB effects matching OwO Terminal coplanar Diffuser Rim modes. */
#define ENABLE_RGB_MATRIX_SOLID_COLOR
#define ENABLE_RGB_MATRIX_BREATHING
#define ENABLE_RGB_MATRIX_GRADIENT_LEFT_RIGHT
#define ENABLE_RGB_MATRIX_CYCLE_LEFT_RIGHT
#define ENABLE_RGB_MATRIX_SOLID_REACTIVE_SIMPLE
#define ENABLE_RGB_MATRIX_SOLID_REACTIVE_MULTIWIDE

/* --- VIA / Vial Dynamic Keymap Capacity --- */
#define DYNAMIC_KEYMAP_LAYER_COUNT 4
#define DYNAMIC_KEYMAP_MACRO_COUNT 16

#pragma once

/*
 * Non-JSON firmware configuration for OwO Pad (RP2040).
 * Matrix pins (GP2/GP3/GP4), WS2812 pin (GP16), 7-LED layout, max_brightness (85 ->
 * 147.0 mA <= 148.2 mA), USB VID/PID, Bootmagic, and animations live in keyboard.json
 * as the single data-driven source of truth (RULE-027).
 */

/* --- Zero-External-Button RP2040 ROM UF2 Bootloader Double-Tap Reset --- */
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET_TIMEOUT 250U

/* --- Active Winbond W25Q16JVSSIQ (208-mil SOP-8, 2 MB) QSPI Flash Boot2 ---
 * Default QMK RP2040 boot2 (W25Q080) is compatible with W25Q16JVSSIQ and capacity-matched
 * 2nd-source GigaDevice GD25Q16ESIGR (2 MB). Validate across 50x Rev A cold-boots; uncomment a fallback
 * below if any lot exhibits cold-boot XIP sensitivity:
 */
/* #define RP2040_FLASH_GD25Q64CS */
/* #define RP2040_FLASH_GENERIC_03H */

/* --- Dual-Source USB Handoff Sense (TI TPS2116DRLR ST -> GP29) ---
 * Debounce (20 ms), disconnect (50 ms), and cooldown (500 ms) timings are defined
 * once in core/owo_pad_usb_source.h (RULE-027).
 */
#define OWO_PAD_USB_SRC_DET_PIN GP29

/* --- Reactive RGB Matrix Keypress Support --- */
#define RGB_MATRIX_KEYPRESSES

/* --- VIA / Vial Dynamic Keymap Capacity --- */
#define DYNAMIC_KEYMAP_LAYER_COUNT 4
#define DYNAMIC_KEYMAP_MACRO_COUNT 16

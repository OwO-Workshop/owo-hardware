#ifndef OWO_PAD_KEYMAP_LOGIC_H
#define OWO_PAD_KEYMAP_LOGIC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_pad_error.h"
#include "owo_pad_rgb_budget.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Locked 1x3 OwO Pad matrix geometry, layer count, and debounce timing. */
#define OWO_PAD_MATRIX_ROWS 1u
#define OWO_PAD_MATRIX_COLS 3u
#define OWO_PAD_KEY_COUNT 3u
#define OWO_PAD_LAYER_COUNT 4u
#define OWO_PAD_MACRO_COUNT 16u
#define OWO_PAD_KEY_DEBOUNCE_MS 5u

/** Standard VIA / Vial raw HID report size (bytes). */
#define OWO_PAD_VIAL_RAW_HID_PACKET_SIZE 32u

/** Subset of canonical QMK keycodes used in OwO Pad default layers. */
#define OWO_PAD_KC_NO 0x0000u
#define OWO_PAD_KC_TRNS 0x0001u
#define OWO_PAD_KC_ENT 0x0028u
#define OWO_PAD_KC_ESC 0x0029u
#define OWO_PAD_KC_F13 0x0068u
#define OWO_PAD_KC_MUTE 0x00A8u
#define OWO_PAD_KC_MPLY 0x00AEu
#define OWO_PAD_KC_RGB_TOG 0x7820u
#define OWO_PAD_KC_RGB_MOD 0x7821u
#define OWO_PAD_KC_RGB_VAI 0x7827u
#define OWO_PAD_KC_QK_BOOT 0x7C00u
#define OWO_PAD_KC_EE_CLR 0x7C01u

/** VIA / Vial raw HID command IDs. */
#define OWO_PAD_VIA_CMD_GET_PROTOCOL_VERSION 0x01u
#define OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_GET_KEYCODE 0x04u
#define OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE 0x05u
#define OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE 0x07u
#define OWO_PAD_VIA_CMD_LIGHTING_GET_VALUE 0x08u
#define OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_COUNT 0x0Cu
#define OWO_PAD_VIAL_CMD_PREFIX 0xFEu

/** VialRGB / VIA lighting property IDs for coplanar Terminal <-> Pad RGB sync. */
#define OWO_PAD_VIA_LIGHTING_BRIGHTNESS 0x01u
#define OWO_PAD_VIA_LIGHTING_EFFECT 0x02u
#define OWO_PAD_VIA_LIGHTING_EFFECT_SPEED 0x03u
#define OWO_PAD_VIA_LIGHTING_COLOR 0x04u

/** Maximum supported curated RGB matrix effect index (0..6 inclusive). */
#define OWO_PAD_RGB_MAX_EFFECT_ID 6u

typedef struct {
    bool stable_pressed[OWO_PAD_KEY_COUNT];
    bool pending_pressed[OWO_PAD_KEY_COUNT];
    bool debounce_active[OWO_PAD_KEY_COUNT];
    uint32_t edge_detected_ms[OWO_PAD_KEY_COUNT];
    uint32_t debounce_window_ms;
} owo_pad_debounce_state_t;

typedef struct {
    uint16_t layers[OWO_PAD_LAYER_COUNT][OWO_PAD_KEY_COUNT];
} owo_pad_keymap_t;

typedef struct {
    uint8_t command_id;
    uint8_t layer;
    uint8_t row;
    uint8_t col;
    uint16_t keycode;
    uint8_t lighting_property;
    uint8_t lighting_value_primary;
    uint8_t lighting_value_secondary;
} owo_pad_vial_packet_t;

/** Initializes per-key debounce state with OWO_PAD_KEY_DEBOUNCE_MS (5 ms). */
owo_pad_error_t owo_pad_debounce_init(owo_pad_debounce_state_t *state);

/**
 * Updates 3-key symmetric debounce state at `now_ms`.
 * Writes current stable key states to `debounced_pressed_out` and bitmask of keys
 * that changed state on this tick to `*changed_mask_out` (optional if NULL).
 */
owo_pad_error_t owo_pad_debounce_update(
    owo_pad_debounce_state_t *state,
    const bool raw_pressed[OWO_PAD_KEY_COUNT],
    uint32_t now_ms,
    bool debounced_pressed_out[OWO_PAD_KEY_COUNT],
    uint8_t *changed_mask_out);

/** Populates `keymap` with OwO Pad's 4-layer AI companion default keymap. */
owo_pad_error_t owo_pad_keymap_init_default(owo_pad_keymap_t *keymap);

/**
 * Resolves the effective keycode for `key_index` (0..2) across `active_layer_mask`
 * (bit 0..3), walking from highest active layer down through OWO_PAD_KC_TRNS.
 */
owo_pad_error_t owo_pad_keymap_resolve_keycode(
    const owo_pad_keymap_t *keymap,
    uint8_t active_layer_mask,
    size_t key_index,
    uint16_t *keycode_out);

/**
 * Returns true iff the Vial unlock / utility chord (Left Key 0 + Right Key 2)
 * is held simultaneously (false on NULL).
 */
bool owo_pad_is_unlock_chord_pressed(const bool debounced_pressed[OWO_PAD_KEY_COUNT]);

/**
 * Validates a 32-byte VIA/Vial raw HID payload and extracts checked command fields.
 * Rejects NULL, invalid length, unsupported commands, and out-of-bounds layer/row/col/lighting.
 */
owo_pad_error_t owo_pad_vial_validate_raw_hid_packet(
    const uint8_t *packet,
    size_t packet_length,
    owo_pad_vial_packet_t *parsed_out);

/**
 * Applies a validated Vial lighting sync HSV color + brightness onto a 7-LED OwO Pad frame
 * while strictly enforcing the <= 148.2 mA hardware current budget.
 */
owo_pad_error_t owo_pad_vial_build_synced_rgb_frame(
    uint8_t hue,
    uint8_t saturation,
    uint8_t brightness,
    owo_pad_rgb_frame_t *frame_out);

#ifdef __cplusplus
}
#endif

#endif /* OWO_PAD_KEYMAP_LOGIC_H */

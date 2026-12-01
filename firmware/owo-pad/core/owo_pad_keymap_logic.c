#include "owo_pad_keymap_logic.h"

#include <string.h>

#define OWO_PAD_VALID_LAYER_MASK ((uint8_t)((1u << OWO_PAD_LAYER_COUNT) - 1u))

owo_pad_error_t owo_pad_debounce_init(owo_pad_debounce_state_t *state) {
    if (state == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    memset(state, 0, sizeof(*state));
    state->debounce_window_ms = OWO_PAD_KEY_DEBOUNCE_MS;
    return OWO_PAD_OK;
}

owo_pad_error_t owo_pad_debounce_update(
    owo_pad_debounce_state_t *state,
    const bool raw_pressed[OWO_PAD_KEY_COUNT],
    uint32_t now_ms,
    bool debounced_pressed_out[OWO_PAD_KEY_COUNT],
    uint8_t *changed_mask_out) {
    if (state == NULL || raw_pressed == NULL || debounced_pressed_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    uint8_t changed_mask = 0u;
    for (size_t i = 0u; i < OWO_PAD_KEY_COUNT; i++) {
        if (raw_pressed[i] == state->stable_pressed[i]) {
            state->debounce_active[i] = false;
            state->pending_pressed[i] = state->stable_pressed[i];
        } else {
            if (!state->debounce_active[i] || raw_pressed[i] != state->pending_pressed[i]) {
                state->debounce_active[i] = true;
                state->pending_pressed[i] = raw_pressed[i];
                state->edge_detected_ms[i] = now_ms;
            } else {
                uint32_t elapsed_ms = (uint32_t)(now_ms - state->edge_detected_ms[i]);
                if (elapsed_ms >= state->debounce_window_ms) {
                    state->stable_pressed[i] = state->pending_pressed[i];
                    state->debounce_active[i] = false;
                    changed_mask |= (uint8_t)(1u << i);
                }
            }
        }
        debounced_pressed_out[i] = state->stable_pressed[i];
    }

    if (changed_mask_out != NULL) {
        *changed_mask_out = changed_mask;
    }
    return OWO_PAD_OK;
}

owo_pad_error_t owo_pad_keymap_init_default(owo_pad_keymap_t *keymap) {
    if (keymap == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    /* Layer 0 (Base): Voice/Dictation (F13), Accept (ENT), Interrupt/Cancel (ESC). */
    keymap->layers[0][0] = OWO_PAD_KC_F13;
    keymap->layers[0][1] = OWO_PAD_KC_ENT;
    keymap->layers[0][2] = OWO_PAD_KC_ESC;

    /* Layer 1 (Media & Quick Actions): Transparent, Play/Pause, Mute. */
    keymap->layers[1][0] = OWO_PAD_KC_TRNS;
    keymap->layers[1][1] = OWO_PAD_KC_MPLY;
    keymap->layers[1][2] = OWO_PAD_KC_MUTE;

    /* Layer 2 (RGB & Coplanar Sync): Next Effect, Brightness Up, Transparent. */
    keymap->layers[2][0] = OWO_PAD_KC_RGB_MOD;
    keymap->layers[2][1] = OWO_PAD_KC_RGB_VAI;
    keymap->layers[2][2] = OWO_PAD_KC_TRNS;

    /* Layer 3 (Utility & Buttonless Recovery): RGB Toggle, UF2 Bootloader, EEPROM Clear. */
    keymap->layers[3][0] = OWO_PAD_KC_RGB_TOG;
    keymap->layers[3][1] = OWO_PAD_KC_QK_BOOT;
    keymap->layers[3][2] = OWO_PAD_KC_EE_CLR;

    return OWO_PAD_OK;
}

owo_pad_error_t owo_pad_keymap_resolve_keycode(
    const owo_pad_keymap_t *keymap,
    uint8_t active_layer_mask,
    size_t key_index,
    uint16_t *keycode_out) {
    if (keymap == NULL || keycode_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }
    if (key_index >= OWO_PAD_KEY_COUNT) {
        return OWO_PAD_ERR_OUT_OF_BOUNDS;
    }
    if ((active_layer_mask & (uint8_t)(~OWO_PAD_VALID_LAYER_MASK)) != 0u) {
        return OWO_PAD_ERR_OUT_OF_BOUNDS;
    }

    /* Layer 0 is always active as base fallback, matching QMK layer semantics. */
    uint8_t effective_mask = (uint8_t)(active_layer_mask | 0x01u);

    for (size_t layer = OWO_PAD_LAYER_COUNT; layer > 0u; layer--) {
        size_t idx = layer - 1u;
        if ((effective_mask & (uint8_t)(1u << idx)) != 0u) {
            uint16_t candidate = keymap->layers[idx][key_index];
            if (candidate != OWO_PAD_KC_TRNS) {
                *keycode_out = candidate;
                return OWO_PAD_OK;
            }
        }
    }

    *keycode_out = OWO_PAD_KC_NO;
    return OWO_PAD_OK;
}

bool owo_pad_is_unlock_chord_pressed(const bool debounced_pressed[OWO_PAD_KEY_COUNT]) {
    if (debounced_pressed == NULL) {
        return false;
    }
    return debounced_pressed[0] && debounced_pressed[2];
}

owo_pad_error_t owo_pad_vial_validate_raw_hid_packet(
    const uint8_t *packet,
    size_t packet_length,
    owo_pad_vial_packet_t *parsed_out) {
    if (packet == NULL || parsed_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }
    if (packet_length != OWO_PAD_VIAL_RAW_HID_PACKET_SIZE) {
        return OWO_PAD_ERR_INVALID_PACKET_LENGTH;
    }

    memset(parsed_out, 0, sizeof(*parsed_out));
    uint8_t command_id = packet[0];
    parsed_out->command_id = command_id;

    switch (command_id) {
        case OWO_PAD_VIA_CMD_GET_PROTOCOL_VERSION:
        case OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_COUNT:
        case OWO_PAD_VIAL_CMD_PREFIX:
            return OWO_PAD_OK;

        case OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_GET_KEYCODE:
        case OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE: {
            uint8_t layer = packet[1];
            uint8_t row = packet[2];
            uint8_t col = packet[3];
            if (layer >= OWO_PAD_LAYER_COUNT ||
                row >= OWO_PAD_MATRIX_ROWS ||
                col >= OWO_PAD_MATRIX_COLS) {
                return OWO_PAD_ERR_OUT_OF_BOUNDS;
            }
            parsed_out->layer = layer;
            parsed_out->row = row;
            parsed_out->col = col;
            if (command_id == OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE) {
                parsed_out->keycode = (uint16_t)(((uint16_t)packet[4] << 8u) | packet[5]);
            }
            return OWO_PAD_OK;
        }

        case OWO_PAD_VIA_CMD_LIGHTING_GET_VALUE:
        case OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE: {
            uint8_t property = packet[1];
            if (property != OWO_PAD_VIA_LIGHTING_BRIGHTNESS &&
                property != OWO_PAD_VIA_LIGHTING_EFFECT &&
                property != OWO_PAD_VIA_LIGHTING_EFFECT_SPEED &&
                property != OWO_PAD_VIA_LIGHTING_COLOR) {
                return OWO_PAD_ERR_OUT_OF_BOUNDS;
            }
            if (command_id == OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE &&
                property == OWO_PAD_VIA_LIGHTING_EFFECT &&
                packet[2] > OWO_PAD_RGB_MAX_EFFECT_ID) {
                return OWO_PAD_ERR_OUT_OF_BOUNDS;
            }
            parsed_out->lighting_property = property;
            parsed_out->lighting_value_primary = packet[2];
            parsed_out->lighting_value_secondary = packet[3];
            return OWO_PAD_OK;
        }

        default:
            return OWO_PAD_ERR_UNSUPPORTED_COMMAND;
    }
}

owo_pad_error_t owo_pad_vial_build_synced_rgb_frame(
    uint8_t hue,
    uint8_t saturation,
    uint8_t brightness,
    owo_pad_rgb_frame_t *frame_out) {
    if (frame_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    owo_pad_rgb_color_t synced_color = {0u, 0u, 0u};
    owo_pad_error_t hsv_err = owo_pad_rgb_from_hsv(hue, saturation, 255u, &synced_color);
    if (hsv_err != OWO_PAD_OK) {
        return hsv_err;
    }

    owo_pad_rgb_zone_config_t zone_config = {
        .per_key_enabled = true,
        .per_key_color = synced_color,
        .per_key_brightness = brightness,
        .underglow_enabled = true,
        .underglow_color = synced_color,
        .underglow_brightness = brightness,
        .requested_cap_tenths_ma = OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA,
    };
    return owo_pad_rgb_render_zones(&zone_config, frame_out);
}

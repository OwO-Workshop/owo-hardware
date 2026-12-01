#include "owo_pad_keymap_logic.h"

#include <string.h>

#define OWO_PAD_BASE_LAYER_MASK 0x01u
#define OWO_PAD_VALID_LAYER_MASK ((uint8_t)((1u << OWO_PAD_LAYER_COUNT) - 1u))

/* Named byte offsets inside 32-byte VIA / VialRGB raw HID packets (PROG-051). */
#define OWO_PAD_HID_OFFSET_CMD 0u
#define OWO_PAD_HID_OFFSET_KEYMAP_LAYER 1u
#define OWO_PAD_HID_OFFSET_KEYMAP_ROW 2u
#define OWO_PAD_HID_OFFSET_KEYMAP_COL 3u
#define OWO_PAD_HID_OFFSET_KEYMAP_KC_HI 4u
#define OWO_PAD_HID_OFFSET_KEYMAP_KC_LO 5u
#define OWO_PAD_HID_OFFSET_VIALRGB_SUBCMD 1u
#define OWO_PAD_HID_OFFSET_VIALRGB_MODE_LO 2u
#define OWO_PAD_HID_OFFSET_VIALRGB_MODE_HI 3u
#define OWO_PAD_HID_OFFSET_VIALRGB_SPEED 4u
#define OWO_PAD_HID_OFFSET_VIALRGB_HUE 5u
#define OWO_PAD_HID_OFFSET_VIALRGB_SAT 6u
#define OWO_PAD_HID_OFFSET_VIALRGB_VAL 7u
#define OWO_PAD_HID_OFFSET_VIALRGB_DIRECT_START_LO 2u
#define OWO_PAD_HID_OFFSET_VIALRGB_DIRECT_COUNT 3u
#define OWO_PAD_HID_OFFSET_VIALRGB_LED_INDEX 2u

#define OWO_PAD_KEY_LEFT_INDEX 0u
#define OWO_PAD_KEY_MIDDLE_INDEX 1u
#define OWO_PAD_KEY_RIGHT_INDEX 2u

#define OWO_PAD_LAYER_BASE_INDEX 0u
#define OWO_PAD_LAYER_MEDIA_INDEX 1u
#define OWO_PAD_LAYER_RGB_INDEX 2u
#define OWO_PAD_LAYER_UTILITY_INDEX 3u

owo_pad_error_t owo_pad_debounce_init(owo_pad_debounce_state_t *state) {
    if (state == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    memset(state, 0, sizeof(*state));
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
                if (elapsed_ms >= OWO_PAD_KEY_DEBOUNCE_MS) {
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

    /* Layer 0 (Base tap actions): Voice/Dictation (F13), Accept (ENT), Interrupt/Cancel (ESC). */
    keymap->layers[OWO_PAD_LAYER_BASE_INDEX][OWO_PAD_KEY_LEFT_INDEX] = OWO_PAD_KC_F13;
    keymap->layers[OWO_PAD_LAYER_BASE_INDEX][OWO_PAD_KEY_MIDDLE_INDEX] = OWO_PAD_KC_ENT;
    keymap->layers[OWO_PAD_LAYER_BASE_INDEX][OWO_PAD_KEY_RIGHT_INDEX] = OWO_PAD_KC_ESC;

    /* Layer 1 (Hold Key 0 - Media): Transparent (held), Play/Pause, Mute. */
    keymap->layers[OWO_PAD_LAYER_MEDIA_INDEX][OWO_PAD_KEY_LEFT_INDEX] = OWO_PAD_KC_TRNS;
    keymap->layers[OWO_PAD_LAYER_MEDIA_INDEX][OWO_PAD_KEY_MIDDLE_INDEX] = OWO_PAD_KC_MPLY;
    keymap->layers[OWO_PAD_LAYER_MEDIA_INDEX][OWO_PAD_KEY_RIGHT_INDEX] = OWO_PAD_KC_MUTE;

    /* Layer 2 (Hold Key 2 - RGB & Coplanar Sync): Next Effect, Brightness Up, Transparent (held). */
    keymap->layers[OWO_PAD_LAYER_RGB_INDEX][OWO_PAD_KEY_LEFT_INDEX] = OWO_PAD_KC_RM_NEXT;
    keymap->layers[OWO_PAD_LAYER_RGB_INDEX][OWO_PAD_KEY_MIDDLE_INDEX] = OWO_PAD_KC_RM_VALU;
    keymap->layers[OWO_PAD_LAYER_RGB_INDEX][OWO_PAD_KEY_RIGHT_INDEX] = OWO_PAD_KC_TRNS;

    /* Layer 3 (Hold Key 1 - Utility & Recovery): UF2 Bootloader, Transparent (held), EEPROM Clear. */
    keymap->layers[OWO_PAD_LAYER_UTILITY_INDEX][OWO_PAD_KEY_LEFT_INDEX] = OWO_PAD_KC_QK_BOOT;
    keymap->layers[OWO_PAD_LAYER_UTILITY_INDEX][OWO_PAD_KEY_MIDDLE_INDEX] = OWO_PAD_KC_TRNS;
    keymap->layers[OWO_PAD_LAYER_UTILITY_INDEX][OWO_PAD_KEY_RIGHT_INDEX] = OWO_PAD_KC_EE_CLR;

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
    uint8_t effective_mask = (uint8_t)(active_layer_mask | OWO_PAD_BASE_LAYER_MASK);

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
    return debounced_pressed[OWO_PAD_KEY_LEFT_INDEX] && debounced_pressed[OWO_PAD_KEY_RIGHT_INDEX];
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

    /* Build into local struct so rejected packets never partially mutate parsed_out (PROG-064). */
    owo_pad_vial_packet_t parsed;
    memset(&parsed, 0, sizeof(parsed));
    uint8_t command_id = packet[OWO_PAD_HID_OFFSET_CMD];
    parsed.command_id = command_id;

    switch (command_id) {
        case OWO_PAD_VIA_CMD_GET_PROTOCOL_VERSION:
        case OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_MACRO_GET_COUNT:
        case OWO_PAD_VIAL_CMD_PREFIX:
            *parsed_out = parsed;
            return OWO_PAD_OK;

        case OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_GET_KEYCODE:
        case OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE: {
            uint8_t layer = packet[OWO_PAD_HID_OFFSET_KEYMAP_LAYER];
            uint8_t row = packet[OWO_PAD_HID_OFFSET_KEYMAP_ROW];
            uint8_t col = packet[OWO_PAD_HID_OFFSET_KEYMAP_COL];
            if (layer >= OWO_PAD_LAYER_COUNT ||
                row >= OWO_PAD_MATRIX_ROWS ||
                col >= OWO_PAD_MATRIX_COLS) {
                return OWO_PAD_ERR_OUT_OF_BOUNDS;
            }
            parsed.layer = layer;
            parsed.row = row;
            parsed.col = col;
            if (command_id == OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE) {
                parsed.keycode =
                    (uint16_t)(((uint16_t)packet[OWO_PAD_HID_OFFSET_KEYMAP_KC_HI] << 8u) |
                               packet[OWO_PAD_HID_OFFSET_KEYMAP_KC_LO]);
            }
            *parsed_out = parsed;
            return OWO_PAD_OK;
        }

        case OWO_PAD_VIA_CMD_LIGHTING_GET_VALUE:
        case OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE: {
            uint8_t subcommand = packet[OWO_PAD_HID_OFFSET_VIALRGB_SUBCMD];
            parsed.vialrgb_subcommand = subcommand;

            if (subcommand == OWO_PAD_VIALRGB_CMD_GET_INFO ||
                subcommand == OWO_PAD_VIALRGB_CMD_GET_NUMBER_LEDS) {
                if (command_id != OWO_PAD_VIA_CMD_LIGHTING_GET_VALUE) {
                    return OWO_PAD_ERR_UNSUPPORTED_COMMAND;
                }
                *parsed_out = parsed;
                return OWO_PAD_OK;
            }

            if (subcommand == OWO_PAD_VIALRGB_CMD_GET_LED_INFO) {
                if (command_id != OWO_PAD_VIA_CMD_LIGHTING_GET_VALUE) {
                    return OWO_PAD_ERR_UNSUPPORTED_COMMAND;
                }
                uint8_t led_index = packet[OWO_PAD_HID_OFFSET_VIALRGB_LED_INDEX];
                if (led_index >= OWO_PAD_RGB_LED_COUNT) {
                    return OWO_PAD_ERR_OUT_OF_BOUNDS;
                }
                parsed.vialrgb_led_index = led_index;
                *parsed_out = parsed;
                return OWO_PAD_OK;
            }

            if (subcommand == OWO_PAD_VIALRGB_CMD_MODE) {
                if (command_id == OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE) {
                    uint16_t mode =
                        (uint16_t)(((uint16_t)packet[OWO_PAD_HID_OFFSET_VIALRGB_MODE_HI] << 8u) |
                                   packet[OWO_PAD_HID_OFFSET_VIALRGB_MODE_LO]);
                    if (mode > OWO_PAD_RGB_MAX_EFFECT_ID) {
                        return OWO_PAD_ERR_OUT_OF_BOUNDS;
                    }
                    parsed.vialrgb_mode = mode;
                    parsed.vialrgb_speed = packet[OWO_PAD_HID_OFFSET_VIALRGB_SPEED];
                    parsed.vialrgb_hue = packet[OWO_PAD_HID_OFFSET_VIALRGB_HUE];
                    parsed.vialrgb_saturation = packet[OWO_PAD_HID_OFFSET_VIALRGB_SAT];
                    parsed.vialrgb_value = packet[OWO_PAD_HID_OFFSET_VIALRGB_VAL];
                }
                *parsed_out = parsed;
                return OWO_PAD_OK;
            }

            if (subcommand == OWO_PAD_VIALRGB_CMD_SUPPORTED_OR_DIRECT) {
                if (command_id == OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE) {
                    uint8_t start_led = packet[OWO_PAD_HID_OFFSET_VIALRGB_DIRECT_START_LO];
                    uint8_t led_count = packet[OWO_PAD_HID_OFFSET_VIALRGB_DIRECT_COUNT];
                    if (led_count == 0u ||
                        led_count > OWO_PAD_VIALRGB_DIRECT_MAX_LEDS_PER_PACKET ||
                        (uint32_t)start_led + (uint32_t)led_count > OWO_PAD_RGB_LED_COUNT) {
                        return OWO_PAD_ERR_OUT_OF_BOUNDS;
                    }
                    parsed.vialrgb_led_index = start_led;
                    parsed.vialrgb_led_count = led_count;
                }
                *parsed_out = parsed;
                return OWO_PAD_OK;
            }

            return OWO_PAD_ERR_OUT_OF_BOUNDS;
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
    owo_pad_error_t hsv_err =
        owo_pad_rgb_from_hsv(hue, saturation, OWO_PAD_RGB_CHANNEL_FULL_SCALE, &synced_color);
    if (hsv_err != OWO_PAD_OK) {
        return hsv_err;
    }

    owo_pad_rgb_zone_config_t zone_config = {
        .per_key =
            {
                .enabled = true,
                .color = synced_color,
                .brightness = brightness,
            },
        .underglow =
            {
                .enabled = true,
                .color = synced_color,
                .brightness = brightness,
            },
        .requested_cap_tenths_ma = OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA,
    };
    return owo_pad_rgb_render_zones(&zone_config, frame_out);
}

#include "test_framework.h"
#include "owo_pad_keymap_logic.h"

static bool test_three_key_debounce_rejects_chatter_and_detects_unlock_chord(void) {
    owo_pad_debounce_state_t state;
    bool out[OWO_PAD_KEY_COUNT] = {false, false, false};
    uint8_t changed_mask = 0u;

    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_debounce_init(&state));

    /* Short 4 ms bounce on Key 0 must NOT commit (boundary check against 5 ms). */
    const bool bounce_press[OWO_PAD_KEY_COUNT] = {true, false, false};
    const bool all_released[OWO_PAD_KEY_COUNT] = {false, false, false};
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_debounce_update(&state, bounce_press, 10u, out, &changed_mask));
    OWO_PAD_ASSERT_EQ_INT(0, changed_mask);
    OWO_PAD_ASSERT(!out[0]);

    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_debounce_update(&state, bounce_press, 14u, out, &changed_mask));
    OWO_PAD_ASSERT_EQ_INT(0, changed_mask);
    OWO_PAD_ASSERT(!out[0]);

    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_debounce_update(&state, all_released, 14u, out, &changed_mask));
    OWO_PAD_ASSERT(!out[0]);

    /* Real Key 0 + Key 2 press held >= 5 ms commits both and triggers unlock chord. */
    const bool chord_press[OWO_PAD_KEY_COUNT] = {true, false, true};
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_debounce_update(&state, chord_press, 20u, out, &changed_mask));
    OWO_PAD_ASSERT_EQ_INT(0, changed_mask);
    OWO_PAD_ASSERT(!owo_pad_is_unlock_chord_pressed(out));

    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_debounce_update(&state, chord_press, 25u, out, &changed_mask));
    OWO_PAD_ASSERT_EQ_INT(0x05, changed_mask);
    OWO_PAD_ASSERT(out[0]);
    OWO_PAD_ASSERT(!out[1]);
    OWO_PAD_ASSERT(out[2]);
    OWO_PAD_ASSERT(owo_pad_is_unlock_chord_pressed(out));

    /* NULL guards. */
    OWO_PAD_ASSERT(!owo_pad_is_unlock_chord_pressed(NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_debounce_init(NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_debounce_update(&state, NULL, 30u, out, NULL));
    return true;
}

static bool test_four_layer_keymap_resolution_and_transparent_fallthrough(void) {
    owo_pad_keymap_t keymap;
    uint16_t keycode = 0u;

    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_init_default(&keymap));

    /* Layer 0 base: Key 0 = F13, Key 1 = ENT, Key 2 = ESC. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x01u, 0u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_F13, keycode);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x01u, 1u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_ENT, keycode);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x01u, 2u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_ESC, keycode);

    /* Layer 1 active (mask 0x03): Key 0 = TRNS -> F13, Key 1 = MPLY, Key 2 = MUTE. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x03u, 0u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_F13, keycode);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x03u, 1u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_MPLY, keycode);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x03u, 2u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_MUTE, keycode);

    /* Layer 3 utility (mask 0x09, hold Key 1): Key 0 = QK_BOOT, Key 1 = TRNS -> ENT, Key 2 = EE_CLR (0x7C03). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x09u, 0u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_QK_BOOT, keycode);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x09u, 1u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_ENT, keycode);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&keymap, 0x09u, 2u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_EE_CLR, keycode);
    OWO_PAD_ASSERT_EQ_INT(0x7C03, keycode);

    /* All-transparent column resolves to OWO_PAD_KC_NO cleanly. */
    owo_pad_keymap_t all_trns;
    for (size_t layer = 0u; layer < OWO_PAD_LAYER_COUNT; layer++) {
        for (size_t key = 0u; key < OWO_PAD_KEY_COUNT; key++) {
            all_trns.layers[layer][key] = OWO_PAD_KC_TRNS;
        }
    }
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_keymap_resolve_keycode(&all_trns, 0x0Fu, 1u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_NO, keycode);

    /* Out-of-bounds key index (3) and invalid layer mask (bit 4 set) return typed errors. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_keymap_resolve_keycode(&keymap, 0x01u, 3u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_keymap_resolve_keycode(&keymap, 0x10u, 0u, &keycode));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_keymap_resolve_keycode(NULL, 0x01u, 0u, &keycode));
    return true;
}

static bool test_vial_raw_hid_vialrgb_validation_and_rgb_sync_cap(void) {
    uint8_t packet[OWO_PAD_VIAL_RAW_HID_PACKET_SIZE];
    owo_pad_vial_packet_t parsed;
    memset(&parsed, 0, sizeof(parsed));

    /* Valid SET_KEYCODE: layer=2, row=0, col=1, keycode=0x0028 (KC_ENT). */
    memset(packet, 0, sizeof(packet));
    packet[0] = OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE;
    packet[1] = 2u;
    packet[2] = 0u;
    packet[3] = 1u;
    packet[4] = 0x00u;
    packet[5] = 0x28u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    OWO_PAD_ASSERT_EQ_INT(2, parsed.layer);
    OWO_PAD_ASSERT_EQ_INT(0, parsed.row);
    OWO_PAD_ASSERT_EQ_INT(1, parsed.col);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_ENT, parsed.keycode);

    /* Reject truncated (31 bytes) and oversized (33 bytes) packets without mutating parsed (PROG-064). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_PACKET_LENGTH, owo_pad_vial_validate_raw_hid_packet(packet, 31u, &parsed));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_KC_ENT, parsed.keycode);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_PACKET_LENGTH, owo_pad_vial_validate_raw_hid_packet(packet, 33u, &parsed));

    /* Reject out-of-bounds layer=4, row=1, col=3 without mutating parsed (PROG-064). */
    packet[1] = 4u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    OWO_PAD_ASSERT_EQ_INT(2, parsed.layer);
    packet[1] = 0u;
    packet[2] = 1u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    packet[2] = 0u;
    packet[3] = 3u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));

    /* Reject unknown command ID without mutating parsed. */
    memset(packet, 0, sizeof(packet));
    packet[0] = 0xAAu;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_UNSUPPORTED_COMMAND, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_VIA_CMD_DYNAMIC_KEYMAP_SET_KEYCODE, parsed.command_id);

    /* Valid VialRGB SET_MODE (0x07, 0x41, mode_lo=6, mode_hi=0, speed=128, h=129, s=255, v=200). */
    memset(packet, 0, sizeof(packet));
    packet[0] = OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE;
    packet[1] = OWO_PAD_VIALRGB_CMD_MODE;
    packet[2] = 6u;
    packet[3] = 0u;
    packet[4] = 128u;
    packet[5] = 129u;
    packet[6] = 255u;
    packet[7] = 200u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_VIALRGB_CMD_MODE, parsed.vialrgb_subcommand);
    OWO_PAD_ASSERT_EQ_INT(6, parsed.vialrgb_mode);
    OWO_PAD_ASSERT_EQ_INT(129, parsed.vialrgb_hue);
    OWO_PAD_ASSERT_EQ_INT(200, parsed.vialrgb_value);

    /* Reject VialRGB mode > 6 (7) and legacy non-VialRGB property ID (0x01). */
    packet[2] = 7u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    packet[1] = 0x01u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));

    /* VialRGB direct_fastset (0x07, 0x42): 0+7 valid, 1+7 out of bounds (>7 LEDs). */
    memset(packet, 0, sizeof(packet));
    packet[0] = OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE;
    packet[1] = OWO_PAD_VIALRGB_CMD_SUPPORTED_OR_DIRECT;
    packet[2] = 0u;
    packet[3] = 7u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    OWO_PAD_ASSERT_EQ_INT(7, parsed.vialrgb_led_count);
    packet[2] = 1u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));

    /* VialRGB GET_LED_INFO (0x08, 0x44): LED 6 valid, LED 7 out of bounds, SET_VALUE unsupported. */
    memset(packet, 0, sizeof(packet));
    packet[0] = OWO_PAD_VIA_CMD_LIGHTING_GET_VALUE;
    packet[1] = OWO_PAD_VIALRGB_CMD_GET_LED_INFO;
    packet[2] = 6u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    packet[2] = 7u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));
    packet[0] = OWO_PAD_VIA_CMD_LIGHTING_SET_VALUE;
    packet[2] = 0u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_UNSUPPORTED_COMMAND, owo_pad_vial_validate_raw_hid_packet(packet, sizeof(packet), &parsed));

    /* VialRGB sync with full-white HSV (sat=0, val=255) MUST clamp strictly <= 148.2 mA. */
    owo_pad_rgb_frame_t frame;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_vial_build_synced_rgb_frame(0u, 0u, 255u, &frame));
    OWO_PAD_ASSERT(frame.was_clamped);
    OWO_PAD_ASSERT(frame.estimated_tenths_ma <= OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA);

    /* NULL guards. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_vial_validate_raw_hid_packet(NULL, 32u, &parsed));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_vial_validate_raw_hid_packet(packet, 32u, NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_vial_build_synced_rgb_frame(0u, 0u, 0u, NULL));
    return true;
}

void run_keymap_logic_tests(void) {
    OWO_PAD_RUN_TEST(test_three_key_debounce_rejects_chatter_and_detects_unlock_chord);
    OWO_PAD_RUN_TEST(test_four_layer_keymap_resolution_and_transparent_fallthrough);
    OWO_PAD_RUN_TEST(test_vial_raw_hid_vialrgb_validation_and_rgb_sync_cap);
}

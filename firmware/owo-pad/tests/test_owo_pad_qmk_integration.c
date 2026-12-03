#include "test_framework.h"
#include "owo_pad.h"
#include "owo_pad_rgb_budget.h"
#include "owo_pad_usb_source.h"
#include "hal.h"

owo_pad_test_stats_t g_owo_pad_test_stats = {0, 0};

USBDriver USBD1 = {0};

#define QMK_TEST_DEFAULT_SAFE_VAL 70u
#define QMK_TEST_RUNTIME_SPIKE_VAL 200u
#define QMK_TEST_LAYER_BASE 0u
#define QMK_TEST_LAYER_MACROS 1u
#define QMK_TEST_LAYER_RGB 2u
#define QMK_TEST_LAYER_UTILITY 3u
#define QMK_LAYER_TAP_MASK 0xF000u
#define QMK_LAYER_TAP_PREFIX 0x4000u
#define QMK_BASIC_KEYCODE_MASK 0x00FFu

typedef struct {
    pin_t configured_input_pin;
    uint32_t set_pin_input_calls;
    uint8_t usb_src_det_level;
    uint32_t now_ms;
    uint32_t event_sequence;
    uint32_t usb_connect_calls;
    uint32_t usb_disconnect_calls;
    uint32_t clear_keyboard_calls;
    uint32_t last_clear_keyboard_seq;
    uint32_t last_usb_disconnect_seq;
    uint8_t rgb_hue;
    uint8_t rgb_sat;
    uint8_t rgb_val;
    uint32_t rgb_sethsv_calls;
    uint32_t rgb_step_calls;
    uint32_t post_init_user_calls;
    uint32_t housekeeping_user_calls;
} qmk_stub_state_t;

static qmk_stub_state_t g_qmk_stub;

static void reset_qmk_stub(uint8_t initial_pin_level, uint8_t hue, uint8_t sat, uint8_t val) {
    memset(&g_qmk_stub, 0, sizeof(g_qmk_stub));
    g_qmk_stub.usb_src_det_level = initial_pin_level;
    g_qmk_stub.rgb_hue = hue;
    g_qmk_stub.rgb_sat = sat;
    g_qmk_stub.rgb_val = val;
}

void setPinInput(pin_t pin) {
    g_qmk_stub.configured_input_pin = pin;
    g_qmk_stub.set_pin_input_calls++;
}

uint8_t readPin(pin_t pin) {
    return (pin == OWO_PAD_USB_SRC_DET_PIN) ? g_qmk_stub.usb_src_det_level : 0u;
}

uint32_t timer_read32(void) {
    return g_qmk_stub.now_ms;
}

void clear_keyboard(void) {
    g_qmk_stub.event_sequence++;
    g_qmk_stub.last_clear_keyboard_seq = g_qmk_stub.event_sequence;
    g_qmk_stub.clear_keyboard_calls++;
}

void usbConnectBus(USBDriver *usbp) {
    if (usbp == &USBD1) {
        g_qmk_stub.event_sequence++;
        g_qmk_stub.usb_connect_calls++;
    }
}

void usbDisconnectBus(USBDriver *usbp) {
    if (usbp == &USBD1) {
        g_qmk_stub.event_sequence++;
        g_qmk_stub.last_usb_disconnect_seq = g_qmk_stub.event_sequence;
        g_qmk_stub.usb_disconnect_calls++;
    }
}

uint8_t rgb_matrix_get_hue(void) {
    return g_qmk_stub.rgb_hue;
}

uint8_t rgb_matrix_get_sat(void) {
    return g_qmk_stub.rgb_sat;
}

uint8_t rgb_matrix_get_val(void) {
    return g_qmk_stub.rgb_val;
}

void rgb_matrix_sethsv_noeeprom(uint8_t hue, uint8_t sat, uint8_t val) {
    g_qmk_stub.rgb_hue = hue;
    g_qmk_stub.rgb_sat = sat;
    g_qmk_stub.rgb_val = val;
    g_qmk_stub.rgb_sethsv_calls++;
}

void rgb_matrix_step(void) {
    g_qmk_stub.rgb_step_calls++;
}

void keyboard_post_init_user(void) {
    g_qmk_stub.post_init_user_calls++;
}

void housekeeping_task_user(void) {
    g_qmk_stub.housekeeping_user_calls++;
}

static bool assert_rgb_val_within_148_2_ma_budget(uint8_t val) {
    owo_pad_rgb_color_t worst_case[OWO_PAD_RGB_LED_COUNT];
    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        worst_case[i].red = val;
        worst_case[i].green = val;
        worst_case[i].blue = val;
    }
    uint16_t estimated_tenths_ma = 0u;
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_estimate_tenths_ma(worst_case, OWO_PAD_RGB_LED_COUNT, &estimated_tenths_ma));
    OWO_PAD_ASSERT(estimated_tenths_ma <= OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA);
    return true;
}

static bool test_qmk_housekeeping_recovers_before_post_init_and_clamps_rgb(void) {
    /* Must run first before keyboard_post_init_kb() sets g_usb_source_initialized = true. */
    reset_qmk_stub(0u, 90u, 150u, OWO_PAD_RGB_CHANNEL_FULL_SCALE);
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.usb_connect_calls);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, g_qmk_stub.rgb_val);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.housekeeping_user_calls);
    OWO_PAD_ASSERT(assert_rgb_val_within_148_2_ma_budget(g_qmk_stub.rgb_val));
    return true;
}

static bool test_qmk_post_init_clamps_unsafe_rgb_and_preserves_safe_boundary(void) {
    /* Stale EEPROM brightness 255 -> clamped via core/owo_pad_rgb_budget.c to 85 (<= 148.2 mA). */
    reset_qmk_stub(0u, 120u, 200u, OWO_PAD_RGB_CHANNEL_FULL_SCALE);
    keyboard_post_init_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.set_pin_input_calls);
    OWO_PAD_ASSERT_EQ_INT(GP29, g_qmk_stub.configured_input_pin);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.post_init_user_calls);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(120, g_qmk_stub.rgb_hue);
    OWO_PAD_ASSERT_EQ_INT(200, g_qmk_stub.rgb_sat);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, g_qmk_stub.rgb_val);
    OWO_PAD_ASSERT(assert_rgb_val_within_148_2_ma_budget(g_qmk_stub.rgb_val));

    /* Boundary check (PROG-020): val = max + 1 exceeds 148.2 mA -> clamped to safe max. */
    reset_qmk_stub(0u, 42u, 180u, (uint8_t)(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS + 1u));
    keyboard_post_init_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, g_qmk_stub.rgb_val);

    /* Boundary check (PROG-020): val = safe max stays <= 148.2 mA -> zero redundant writes. */
    reset_qmk_stub(0u, 42u, 180u, OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS);
    keyboard_post_init_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, g_qmk_stub.rgb_val);
    return true;
}

static bool test_qmk_housekeeping_clamps_runtime_rgb_spike_and_runs_bidirectional_usb_handoff(void) {
    /* Boot docked (GP29 = LOW) with safe RGB default val=70. */
    reset_qmk_stub(0u, 16u, OWO_PAD_RGB_CHANNEL_FULL_SCALE, QMK_TEST_DEFAULT_SAFE_VAL);
    keyboard_post_init_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.rgb_sethsv_calls);

    /* Simulate out-of-band HID/EEPROM write raising brightness to 200 -> clamped on next tick. */
    g_qmk_stub.rgb_val = QMK_TEST_RUNTIME_SPIKE_VAL;
    g_qmk_stub.now_ms = 10u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.housekeeping_user_calls);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, g_qmk_stub.rgb_val);
    OWO_PAD_ASSERT_EQ_INT(16, g_qmk_stub.rgb_hue);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_CHANNEL_FULL_SCALE, g_qmk_stub.rgb_sat);
    OWO_PAD_ASSERT(assert_rgb_val_within_148_2_ma_budget(g_qmk_stub.rgb_val));

    /* Glitch 1 ms short of debounce boundary must NOT disconnect USB. */
    const uint32_t glitch_start_ms = 100u;
    g_qmk_stub.usb_src_det_level = 1u;
    g_qmk_stub.now_ms = glitch_start_ms;
    housekeeping_task_kb();
    g_qmk_stub.now_ms = glitch_start_ms + OWO_PAD_USB_HANDOFF_DEBOUNCE_MS - 1u;
    housekeeping_task_kb();
    g_qmk_stub.usb_src_det_level = 0u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.clear_keyboard_calls);
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.usb_disconnect_calls);

    /* Forward handoff (POGO_DOCK -> REAR_USBC): clear_keyboard MUST precede usbDisconnectBus. */
    const uint32_t forward_start_ms = 200u;
    const uint32_t forward_disconnect_ms = forward_start_ms + OWO_PAD_USB_HANDOFF_DEBOUNCE_MS;
    const uint32_t forward_reconnect_ms = forward_disconnect_ms + OWO_PAD_USB_HANDOFF_DISCONNECT_MS;

    g_qmk_stub.usb_src_det_level = 1u;
    g_qmk_stub.now_ms = forward_start_ms;
    housekeeping_task_kb();
    g_qmk_stub.now_ms = forward_disconnect_ms - 1u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.usb_disconnect_calls);

    g_qmk_stub.now_ms = forward_disconnect_ms;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.clear_keyboard_calls);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.usb_disconnect_calls);
    OWO_PAD_ASSERT(g_qmk_stub.last_clear_keyboard_seq < g_qmk_stub.last_usb_disconnect_seq);
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.usb_connect_calls);

    g_qmk_stub.now_ms = forward_reconnect_ms - 1u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.usb_connect_calls);

    g_qmk_stub.now_ms = forward_reconnect_ms;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.usb_connect_calls);

    /* Reverse handoff (REAR_USBC -> POGO_DOCK) after cooldown elapses. */
    const uint32_t reverse_start_ms = forward_reconnect_ms + OWO_PAD_USB_HANDOFF_COOLDOWN_MS;
    const uint32_t reverse_disconnect_ms = reverse_start_ms + OWO_PAD_USB_HANDOFF_DEBOUNCE_MS;
    const uint32_t reverse_reconnect_ms = reverse_disconnect_ms + OWO_PAD_USB_HANDOFF_DISCONNECT_MS;

    g_qmk_stub.usb_src_det_level = 0u;
    g_qmk_stub.now_ms = reverse_start_ms;
    housekeeping_task_kb();
    g_qmk_stub.now_ms = reverse_disconnect_ms;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(2, g_qmk_stub.clear_keyboard_calls);
    OWO_PAD_ASSERT_EQ_INT(2, g_qmk_stub.usb_disconnect_calls);
    OWO_PAD_ASSERT(g_qmk_stub.last_clear_keyboard_seq < g_qmk_stub.last_usb_disconnect_seq);

    g_qmk_stub.now_ms = reverse_reconnect_ms;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(2, g_qmk_stub.usb_connect_calls);

    /* Safe ticks after clamping must perform zero redundant RGB writes. */
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_sethsv_calls);
    return true;
}

static bool test_compiled_vial_keymap_matches_locked_four_layer_layout(void) {
    OWO_PAD_ASSERT_EQ_INT(4, DYNAMIC_KEYMAP_LAYER_COUNT);

    /* Key 0 on LAYER_BASE must be unwrapped KC_RCTL (never LT()) for zero-lag Talk modifier. */
    const uint16_t base_left = keymaps[QMK_TEST_LAYER_BASE][0][0];
    const uint16_t base_middle = keymaps[QMK_TEST_LAYER_BASE][0][1];
    const uint16_t base_right = keymaps[QMK_TEST_LAYER_BASE][0][2];
    OWO_PAD_ASSERT_EQ_INT(KC_RCTL, base_left);
    OWO_PAD_ASSERT((base_left & QMK_LAYER_TAP_MASK) != QMK_LAYER_TAP_PREFIX);

    /* Key 1 tap must be F13 (Hop) and hold activates LAYER_MACROS; Key 2 tap is Enter (Confirm). */
    OWO_PAD_ASSERT_EQ_INT(LT(QMK_TEST_LAYER_MACROS, KC_F13), base_middle);
    OWO_PAD_ASSERT_EQ_INT(KC_F13, base_middle & QMK_BASIC_KEYCODE_MASK);
    OWO_PAD_ASSERT_EQ_INT(LT(QMK_TEST_LAYER_RGB, KC_ENT), base_right);
    OWO_PAD_ASSERT_EQ_INT(KC_ENT, base_right & QMK_BASIC_KEYCODE_MASK);

    /* Layer 1 (Hold Middle): Macro 1 (F16), held, Macro 2 (F17). */
    OWO_PAD_ASSERT_EQ_INT(KC_F16, keymaps[QMK_TEST_LAYER_MACROS][0][0]);
    OWO_PAD_ASSERT_EQ_INT(KC_TRNS, keymaps[QMK_TEST_LAYER_MACROS][0][1]);
    OWO_PAD_ASSERT_EQ_INT(KC_F17, keymaps[QMK_TEST_LAYER_MACROS][0][2]);

    /* Layer 2 (Hold Right): Macro 3 (F18), Tap RGB Next / Hold Utility, held. */
    OWO_PAD_ASSERT_EQ_INT(KC_F18, keymaps[QMK_TEST_LAYER_RGB][0][0]);
    OWO_PAD_ASSERT_EQ_INT(LT(QMK_TEST_LAYER_UTILITY, KC_NO), keymaps[QMK_TEST_LAYER_RGB][0][1]);
    OWO_PAD_ASSERT_EQ_INT(KC_TRNS, keymaps[QMK_TEST_LAYER_RGB][0][2]);

    /* Layer 3 (Hold Right -> Hold Middle): UF2 Bootloader, held, Factory EEPROM Reset. */
    OWO_PAD_ASSERT_EQ_INT(QK_BOOT, keymaps[QMK_TEST_LAYER_UTILITY][0][0]);
    OWO_PAD_ASSERT_EQ_INT(KC_TRNS, keymaps[QMK_TEST_LAYER_UTILITY][0][1]);
    OWO_PAD_ASSERT_EQ_INT(EE_CLR, keymaps[QMK_TEST_LAYER_UTILITY][0][2]);
    return true;
}

static bool test_layer_rgb_middle_tap_steps_rgb_matrix_and_hold_enters_utility(void) {
    reset_qmk_stub(0u, 0u, 255u, QMK_TEST_DEFAULT_SAFE_VAL);

    /* Tap on LT(LAYER_UTILITY, KC_NO) steps RGB Matrix effect and consumes the KC_NO tap. */
    keyrecord_t tap_press = { .event = { .pressed = true }, .tap = { .count = 1u } };
    OWO_PAD_ASSERT(!process_record_user(LT(QMK_TEST_LAYER_UTILITY, KC_NO), &tap_press));
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_step_calls);

    /* Tap release is also consumed and does not step RGB a second time. */
    keyrecord_t tap_release = { .event = { .pressed = false }, .tap = { .count = 1u } };
    OWO_PAD_ASSERT(!process_record_user(LT(QMK_TEST_LAYER_UTILITY, KC_NO), &tap_release));
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_step_calls);

    /* Hold (tap.count == 0) passes through to QMK so LAYER_UTILITY activates cleanly. */
    keyrecord_t hold_press = { .event = { .pressed = true }, .tap = { .count = 0u } };
    OWO_PAD_ASSERT(process_record_user(LT(QMK_TEST_LAYER_UTILITY, KC_NO), &hold_press));
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_step_calls);

    /* Unrelated keycodes pass through untouched. */
    OWO_PAD_ASSERT(process_record_user(KC_RCTL, &tap_press));
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_step_calls);
    return true;
}

int main(void) {
    OWO_PAD_RUN_TEST(test_qmk_housekeeping_recovers_before_post_init_and_clamps_rgb);
    OWO_PAD_RUN_TEST(test_qmk_post_init_clamps_unsafe_rgb_and_preserves_safe_boundary);
    OWO_PAD_RUN_TEST(test_qmk_housekeeping_clamps_runtime_rgb_spike_and_runs_bidirectional_usb_handoff);
    OWO_PAD_RUN_TEST(test_compiled_vial_keymap_matches_locked_four_layer_layout);
    OWO_PAD_RUN_TEST(test_layer_rgb_middle_tap_steps_rgb_matrix_and_hold_enters_utility);

    printf("OwO Pad QMK integration tests: %d passed, %d failed\n",
           g_owo_pad_test_stats.passed,
           g_owo_pad_test_stats.failed);
    return (g_owo_pad_test_stats.failed == 0) ? 0 : 1;
}

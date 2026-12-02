#include "test_framework.h"
#include "owo_pad.h"
#include "owo_pad_rgb_budget.h"
#include "owo_pad_usb_source.h"
#include "hal.h"

owo_pad_test_stats_t g_owo_pad_test_stats = {0, 0};

USBDriver USBD1 = {0};

typedef struct {
    pin_t configured_input_pin;
    uint32_t set_pin_input_calls;
    uint8_t usb_src_det_level;
    uint32_t now_ms;
    uint32_t usb_connect_calls;
    uint32_t usb_disconnect_calls;
    uint32_t clear_keyboard_calls;
    uint8_t rgb_hue;
    uint8_t rgb_sat;
    uint8_t rgb_val;
    uint32_t rgb_sethsv_calls;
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
    g_qmk_stub.clear_keyboard_calls++;
}

void usbConnectBus(USBDriver *usbp) {
    if (usbp == &USBD1) {
        g_qmk_stub.usb_connect_calls++;
    }
}

void usbDisconnectBus(USBDriver *usbp) {
    if (usbp == &USBD1) {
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
    uint16_t est_tenths_ma = 0u;
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_estimate_tenths_ma(worst_case, OWO_PAD_RGB_LED_COUNT, &est_tenths_ma));
    OWO_PAD_ASSERT(est_tenths_ma <= OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA);
    return true;
}

static bool test_qmk_post_init_clamps_unsafe_rgb_and_preserves_safe_boundary(void) {
    /* Stale EEPROM brightness 255 -> clamped via core/owo_pad_rgb_budget.c to 85 (147.0 mA <= 148.2 mA). */
    reset_qmk_stub(0u, 120u, 200u, 255u);
    keyboard_post_init_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.set_pin_input_calls);
    OWO_PAD_ASSERT_EQ_INT(GP29, g_qmk_stub.configured_input_pin);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.post_init_user_calls);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(120, g_qmk_stub.rgb_hue);
    OWO_PAD_ASSERT_EQ_INT(200, g_qmk_stub.rgb_sat);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, g_qmk_stub.rgb_val);
    OWO_PAD_ASSERT(assert_rgb_val_within_148_2_ma_budget(g_qmk_stub.rgb_val));

    /* Boundary check (PROG-020): val=86 exceeds 148.2 mA -> clamped to 85. */
    reset_qmk_stub(0u, 42u, 180u, 86u);
    keyboard_post_init_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(85, g_qmk_stub.rgb_val);

    /* Boundary check (PROG-020): val=85 stays <= 148.2 mA -> untouched (zero redundant writes). */
    reset_qmk_stub(0u, 42u, 180u, 85u);
    keyboard_post_init_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(85, g_qmk_stub.rgb_val);
    return true;
}

static bool test_qmk_housekeeping_clamps_runtime_rgb_spike_and_runs_usb_handoff(void) {
    /* Boot docked (GP29 = LOW) with safe RGB default val=70. */
    reset_qmk_stub(0u, 16u, 255u, 70u);
    keyboard_post_init_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.rgb_sethsv_calls);

    /* Simulate out-of-band HID/EEPROM write raising brightness to 200 -> clamped on next tick. */
    g_qmk_stub.rgb_val = 200u;
    g_qmk_stub.now_ms = 10u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.housekeeping_user_calls);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.rgb_sethsv_calls);
    OWO_PAD_ASSERT_EQ_INT(85, g_qmk_stub.rgb_val);
    OWO_PAD_ASSERT_EQ_INT(16, g_qmk_stub.rgb_hue);
    OWO_PAD_ASSERT_EQ_INT(255, g_qmk_stub.rgb_sat);
    OWO_PAD_ASSERT(assert_rgb_val_within_148_2_ma_budget(g_qmk_stub.rgb_val));

    /* Short 19 ms glitch on GP29 must NOT disconnect USB. */
    g_qmk_stub.usb_src_det_level = 1u;
    g_qmk_stub.now_ms = 100u;
    housekeeping_task_kb();
    g_qmk_stub.now_ms = 119u;
    housekeeping_task_kb();
    g_qmk_stub.usb_src_det_level = 0u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.clear_keyboard_calls);
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.usb_disconnect_calls);

    /* Sustained 20 ms switch to rear USB-C clears keys, drops USB D+ for exact 50 ms, then reconnects. */
    g_qmk_stub.usb_src_det_level = 1u;
    g_qmk_stub.now_ms = 200u;
    housekeeping_task_kb();
    g_qmk_stub.now_ms = 219u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.usb_disconnect_calls);

    g_qmk_stub.now_ms = 220u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.clear_keyboard_calls);
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.usb_disconnect_calls);
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.usb_connect_calls);

    g_qmk_stub.now_ms = 269u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(0, g_qmk_stub.usb_connect_calls);

    g_qmk_stub.now_ms = 270u;
    housekeeping_task_kb();
    OWO_PAD_ASSERT_EQ_INT(1, g_qmk_stub.usb_connect_calls);
    return true;
}

int main(void) {
    OWO_PAD_RUN_TEST(test_qmk_post_init_clamps_unsafe_rgb_and_preserves_safe_boundary);
    OWO_PAD_RUN_TEST(test_qmk_housekeeping_clamps_runtime_rgb_spike_and_runs_usb_handoff);

    printf("OwO Pad QMK integration tests: %d passed, %d failed\n",
           g_owo_pad_test_stats.passed,
           g_owo_pad_test_stats.failed);
    return (g_owo_pad_test_stats.failed == 0) ? 0 : 1;
}

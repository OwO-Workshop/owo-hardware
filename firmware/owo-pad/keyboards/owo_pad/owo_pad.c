#include "owo_pad.h"
#include "owo_pad_pins.h"
#include "owo_pad_rgb_budget.h"
#include "owo_pad_usb_source.h"

#include "ch.h"
#include "hal.h"

/*
 * 7x dual-side SK6812MINI-E LED coordinates and KEYLIGHT/UNDERGLOW flags are
 * auto-generated from keyboards/owo_pad/keyboard.json (rgb_matrix.layout) to
 * avoid duplicate g_led_config linker definitions (RULE-027).
 */

static owo_pad_usb_source_state_t g_usb_source_state;
static bool g_usb_source_initialized = false;

static void enforce_safe_rgb_brightness(void) {
#ifdef RGB_MATRIX_ENABLE
    /* Defense-in-depth <= 148.2 mA safety ceiling via core/owo_pad_rgb_budget.c (RULE-027). */
    uint8_t current_brightness = rgb_matrix_get_val();
    uint8_t safe_brightness = OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS;
    bool was_clamped = false;

    owo_pad_error_t cap_err = owo_pad_rgb_clamp_uniform_brightness(
        current_brightness,
        &safe_brightness,
        &was_clamped);
    if (cap_err != OWO_PAD_OK) {
        safe_brightness = OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS;
        was_clamped = (current_brightness > safe_brightness);
    }

    if (was_clamped) {
        rgb_matrix_sethsv_noeeprom(
            rgb_matrix_get_hue(),
            rgb_matrix_get_sat(),
            safe_brightness);
    }
#endif
}

static void recover_usb_source_state(bool current_source_is_usbc) {
    /* Recover explicitly on any state-machine error (RULE-025) and keep USB bus connected. */
    g_usb_source_initialized =
        (owo_pad_usb_source_init(&g_usb_source_state, current_source_is_usbc) == OWO_PAD_OK);
    usbConnectBus(&USBD1);
}

void keyboard_post_init_kb(void) {
    /* TPS2116DRLR ST has an external 10 kOhm pull-up to 3V3_SYS; configure plain input. */
    setPinInput(OWO_PAD_USB_SRC_DET_PIN);
    bool initial_source_is_usbc = (readPin(OWO_PAD_USB_SRC_DET_PIN) != 0);

    if (owo_pad_usb_source_init(&g_usb_source_state, initial_source_is_usbc) == OWO_PAD_OK) {
        g_usb_source_initialized = true;
    } else {
        recover_usb_source_state(initial_source_is_usbc);
    }

    enforce_safe_rgb_brightness();
    keyboard_post_init_user();
}

void housekeeping_task_kb(void) {
    bool raw_source_is_usbc = (readPin(OWO_PAD_USB_SRC_DET_PIN) != 0);

    if (!g_usb_source_initialized) {
        recover_usb_source_state(raw_source_is_usbc);
    } else {
        owo_pad_usb_action_t usb_action = OWO_PAD_USB_ACTION_NONE;
        owo_pad_error_t tick_err = owo_pad_usb_source_tick(
            &g_usb_source_state,
            raw_source_is_usbc,
            timer_read32(),
            &usb_action);

        if (tick_err != OWO_PAD_OK) {
            recover_usb_source_state(raw_source_is_usbc);
        } else if (usb_action == OWO_PAD_USB_ACTION_DISCONNECT_BUS) {
            /* Release held keys before dropping USB D+ pull-up so host never sees a stuck key. */
            clear_keyboard();
            usbDisconnectBus(&USBD1);
        } else if (usb_action == OWO_PAD_USB_ACTION_CONNECT_BUS) {
            usbConnectBus(&USBD1);
        }
    }

    enforce_safe_rgb_brightness();
    housekeeping_task_user();
}

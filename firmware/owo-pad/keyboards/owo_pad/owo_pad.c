#include "owo_pad.h"
#include "owo_pad_rgb_budget.h"
#include "owo_pad_usb_source.h"

#include "ch.h"
#include "hal.h"

/*
 * 7x dual-side SK6812MINI-E physical mapping on the 72.0 x 34.5 mm OwO Pad PCB:
 *   Indices 0..2: Per-key south-facing LEDs on BOTTOM shining +Z (LED_FLAG_KEYLIGHT)
 *   Indices 3..6: Perimeter coplanar Z=4.5-6.7 mm Diffuser Rim LEDs on TOP shining -Z
 */
led_config_t g_led_config = {
    {
        { 0, 1, 2 }
    },
    {
        {  56, 32 }, /* LED1 (Idx 0): Key 1 Left  (X = -19.05 mm, Y = -27.55 mm) */
        { 112, 32 }, /* LED2 (Idx 1): Key 2 Mid   (X =   0.00 mm, Y = -27.55 mm) */
        { 168, 32 }, /* LED3 (Idx 2): Key 3 Right (X = +19.05 mm, Y = -27.55 mm) */
        { 174, 60 }, /* LED4 (Idx 3): Underglow Front-Right (X = +20.0, Y = -34.2 mm) */
        {  50, 60 }, /* LED5 (Idx 4): Underglow Front-Left  (X = -20.0, Y = -34.2 mm) */
        {   4, 34 }, /* LED6 (Idx 5): Underglow Left Flank  (X = -32.8, Y = -23.0 mm) */
        { 220, 34 }, /* LED7 (Idx 6): Underglow Right Flank (X = +32.8, Y = -23.0 mm) */
    },
    {
        LED_FLAG_KEYLIGHT,
        LED_FLAG_KEYLIGHT,
        LED_FLAG_KEYLIGHT,
        LED_FLAG_UNDERGLOW,
        LED_FLAG_UNDERGLOW,
        LED_FLAG_UNDERGLOW,
        LED_FLAG_UNDERGLOW
    }
};

static owo_pad_usb_source_state_t g_usb_source_state;
static bool g_usb_source_initialized = false;

void keyboard_post_init_kb(void) {
    /* TPS2116DRLR ST has an external 10 kOhm pull-up to 3V3_SYS; configure plain input. */
    setPinInput(OWO_PAD_USB_SRC_DET_PIN);
    bool initial_source_is_usbc = (readPin(OWO_PAD_USB_SRC_DET_PIN) != 0);

    if (owo_pad_usb_source_init(&g_usb_source_state, initial_source_is_usbc) == OWO_PAD_OK) {
        g_usb_source_initialized = true;
    }

#ifdef RGB_MATRIX_ENABLE
    /* Enforce <= 148.2 mA safety ceiling even if stale EEPROM held a higher value. */
    if (rgb_matrix_get_val() > OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS) {
        rgb_matrix_sethsv_noeeprom(
            rgb_matrix_get_hue(),
            rgb_matrix_get_sat(),
            OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS);
    }
#endif

    keyboard_post_init_user();
}

void housekeeping_task_kb(void) {
    if (g_usb_source_initialized) {
        bool raw_source_is_usbc = (readPin(OWO_PAD_USB_SRC_DET_PIN) != 0);
        owo_pad_usb_action_t usb_action = OWO_PAD_USB_ACTION_NONE;
        owo_pad_error_t tick_err = owo_pad_usb_source_tick(
            &g_usb_source_state,
            raw_source_is_usbc,
            timer_read32(),
            &usb_action);

        if (tick_err == OWO_PAD_OK) {
            if (usb_action == OWO_PAD_USB_ACTION_DISCONNECT_BUS) {
                /* Drop USB D+ pull-up cleanly for 50 ms SE0 so newly active host re-enumerates. */
                usbDisconnectBus(&USBD1);
            } else if (usb_action == OWO_PAD_USB_ACTION_CONNECT_BUS) {
                usbConnectBus(&USBD1);
            }
        }
    }

    housekeeping_task_user();
}

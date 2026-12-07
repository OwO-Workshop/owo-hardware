#include "test_framework.h"
#include "owo_pins.h"

/* Compile-time assertions confirming ADR-0012 GPIO1/GPIO2/GPIO5 locks and GPIO35-37 forbidden. */
_Static_assert(!OWO_PIN_IS_NOT_OCTAL_PSRAM(35), "GPIO35 must be flagged as forbidden Octal PSRAM");
_Static_assert(!OWO_PIN_IS_NOT_OCTAL_PSRAM(36), "GPIO36 must be flagged as forbidden Octal PSRAM");
_Static_assert(!OWO_PIN_IS_NOT_OCTAL_PSRAM(37), "GPIO37 must be flagged as forbidden Octal PSRAM");
_Static_assert(!OWO_PIN_IS_SAFE_GPIO(35), "GPIO35 must be rejected by OWO_PIN_IS_SAFE_GPIO");
_Static_assert(!OWO_PIN_IS_SAFE_GPIO(36), "GPIO36 must be rejected by OWO_PIN_IS_SAFE_GPIO");
_Static_assert(!OWO_PIN_IS_SAFE_GPIO(37), "GPIO37 must be rejected by OWO_PIN_IS_SAFE_GPIO");

#if defined(CONFIG_OWO_BOARD_TERMINAL_V3)
_Static_assert(OWO_PIN_POGO_DOCK_POWER_ENABLE == 1, "Terminal V3 locks POGO_DOCK_POWER_ENABLE to GPIO1");
_Static_assert(OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N == 2, "Terminal V3 locks POGO_DOCK_PORT4_OVERCURRENT_N to GPIO2");
_Static_assert(OWO_PIN_POGO_DOCK_ID_ADC == 5, "Terminal V3 locks POGO_DOCK_ID_ADC to GPIO5 (ADC1_CH4)");
_Static_assert(OWO_PIN_USB_HOST_CC1_ADC == 6, "Terminal V3 locks USB_HOST_CC1_ADC to GPIO6 (ADC1_CH5)");
_Static_assert(OWO_PIN_USB_HOST_CC2_ADC == 7, "Terminal V3 locks USB_HOST_CC2_ADC to GPIO7 (ADC1_CH6)");
_Static_assert(OWO_PIN_AUDIO_BCLK == 47, "Terminal V3 locks AUDIO_BCLK to GPIO47");
_Static_assert(OWO_PIN_AUDIO_LRCLK == 48, "Terminal V3 locks AUDIO_LRCLK to GPIO48");
#else
_Static_assert(OWO_PIN_POGO_DOCK_POWER_ENABLE == OWO_PIN_NC, "Waveshare dev board has no POGO_DOCK_POWER_ENABLE");
_Static_assert(OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N == OWO_PIN_NC, "Waveshare dev board has no POGO_DOCK_PORT4_OVERCURRENT_N");
_Static_assert(OWO_PIN_POGO_DOCK_ID_ADC == OWO_PIN_NC, "Waveshare dev board has no POGO_DOCK_ID_ADC");
_Static_assert(OWO_PIN_USB_HOST_CC1_ADC == OWO_PIN_NC, "Waveshare dev board has no USB_HOST_CC1_ADC");
_Static_assert(OWO_PIN_USB_HOST_CC2_ADC == OWO_PIN_NC, "Waveshare dev board has no USB_HOST_CC2_ADC");
#endif

static bool test_active_board_pinout_valid_and_no_octal_psram_conflict(void) {
    owo_board_pins_t pins = owo_board_pins_active();
    OWO_ASSERT(owo_board_pins_validate(&pins));

#if defined(CONFIG_OWO_BOARD_TERMINAL_V3)
    OWO_ASSERT_EQ_INT(5, pins.pogo_dock_id_adc);
    OWO_ASSERT_EQ_INT(1, pins.pogo_dock_power_enable);
    OWO_ASSERT_EQ_INT(2, pins.pogo_dock_port4_overcurrent_n);
    OWO_ASSERT_EQ_INT(6, pins.usb_host_cc1_adc);
    OWO_ASSERT_EQ_INT(7, pins.usb_host_cc2_adc);
    OWO_ASSERT_EQ_INT(47, pins.audio_bclk);
    OWO_ASSERT_EQ_INT(48, pins.audio_lrclk);
#else
    OWO_ASSERT_EQ_INT(OWO_PIN_NC, pins.pogo_dock_id_adc);
    OWO_ASSERT_EQ_INT(OWO_PIN_NC, pins.pogo_dock_power_enable);
    OWO_ASSERT_EQ_INT(OWO_PIN_NC, pins.pogo_dock_port4_overcurrent_n);
    OWO_ASSERT_EQ_INT(OWO_PIN_NC, pins.usb_host_cc1_adc);
    OWO_ASSERT_EQ_INT(OWO_PIN_NC, pins.usb_host_cc2_adc);
#endif

    /* Explicitly verify GPIO35, GPIO36, GPIO37 are forbidden by predicate. */
    OWO_ASSERT(!OWO_PIN_IS_NOT_OCTAL_PSRAM(35));
    OWO_ASSERT(!OWO_PIN_IS_NOT_OCTAL_PSRAM(36));
    OWO_ASSERT(!OWO_PIN_IS_NOT_OCTAL_PSRAM(37));
    OWO_ASSERT(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_NC));
    OWO_ASSERT(!OWO_PIN_IS_SAFE_GPIO(35));
    OWO_ASSERT(!OWO_PIN_IS_SAFE_GPIO(36));
    OWO_ASSERT(!OWO_PIN_IS_SAFE_GPIO(37));
    return true;
}

static bool test_pinout_rejects_gpio35_to_37_and_duplicates(void) {
    owo_board_pins_t bad = owo_board_pins_active();
    bad.audio_bclk = 35;
    OWO_ASSERT(!owo_board_pins_validate(&bad));

    bad = owo_board_pins_active();
    bad.audio_lrclk = 36;
    OWO_ASSERT(!owo_board_pins_validate(&bad));

    bad = owo_board_pins_active();
    bad.audio_din = 37;
    OWO_ASSERT(!owo_board_pins_validate(&bad));

    /* ADR-0012 pogo dock pins must also reject forbidden GPIOs and duplicates. */
    bad = owo_board_pins_active();
    bad.pogo_dock_id_adc = 35;
    OWO_ASSERT(!owo_board_pins_validate(&bad));

    bad = owo_board_pins_active();
    bad.pogo_dock_power_enable = bad.disp_clk;
    OWO_ASSERT(!owo_board_pins_validate(&bad));

    bad = owo_board_pins_active();
    bad.pogo_dock_port4_overcurrent_n = 46;
    OWO_ASSERT(!owo_board_pins_validate(&bad));

    /* Strapping pins must also be rejected. */
    bad = owo_board_pins_active();
    bad.rgb_data = 45;
    OWO_ASSERT(!owo_board_pins_validate(&bad));

    /* Duplicate active pins must be rejected. */
    bad = owo_board_pins_active();
    bad.audio_bclk = bad.disp_clk;
    OWO_ASSERT(!owo_board_pins_validate(&bad));

    /* NULL pointer rejected cleanly. */
    OWO_ASSERT(!owo_board_pins_validate(NULL));
    return true;
}

void run_pins_tests(void) {
    OWO_RUN_TEST(test_active_board_pinout_valid_and_no_octal_psram_conflict);
    OWO_RUN_TEST(test_pinout_rejects_gpio35_to_37_and_duplicates);
}

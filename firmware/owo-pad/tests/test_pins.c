#include "test_framework.h"
#include "owo_pad_pins.h"

static bool test_default_pinout_matches_locked_schematic_and_passes(void) {
    owo_pad_pinout_t pinout = owo_pad_pinout_default();
    OWO_PAD_ASSERT_EQ_INT(2, pinout.key_left_gpio);
    OWO_PAD_ASSERT_EQ_INT(3, pinout.key_middle_gpio);
    OWO_PAD_ASSERT_EQ_INT(4, pinout.key_right_gpio);
    OWO_PAD_ASSERT_EQ_INT(16, pinout.rgb_data_gpio);
    OWO_PAD_ASSERT_EQ_INT(29, pinout.usb_source_detect_gpio);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_pinout_validate(&pinout));
    return true;
}

static bool test_pinout_rejects_null_out_of_bounds_and_conflicts(void) {
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_pinout_validate(NULL));

    /* Boundary check: GP29 is valid, GP30 is out of RP2040 user GPIO range (PROG-020). */
    owo_pad_pinout_t bad_range = owo_pad_pinout_default();
    bad_range.usb_source_detect_gpio = 30u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_pinout_validate(&bad_range));

    /* Duplicate pin between RGB data and key switch must fail with PIN_CONFLICT. */
    owo_pad_pinout_t duplicate = owo_pad_pinout_default();
    duplicate.rgb_data_gpio = duplicate.key_left_gpio;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_PIN_CONFLICT, owo_pad_pinout_validate(&duplicate));

    /* Duplicate pin between USB_SRC_DET and key switch must fail with PIN_CONFLICT. */
    owo_pad_pinout_t usb_conflict = owo_pad_pinout_default();
    usb_conflict.usb_source_detect_gpio = usb_conflict.key_right_gpio;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_PIN_CONFLICT, owo_pad_pinout_validate(&usb_conflict));
    return true;
}

void run_pins_tests(void) {
    OWO_PAD_RUN_TEST(test_default_pinout_matches_locked_schematic_and_passes);
    OWO_PAD_RUN_TEST(test_pinout_rejects_null_out_of_bounds_and_conflicts);
}

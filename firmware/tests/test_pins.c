#include "test_framework.h"
#include "owo_pins.h"

static bool test_active_board_pinout_valid_and_no_octal_psram_conflict(void) {
    owo_board_pins_t pins = owo_board_pins_active();
    OWO_ASSERT(owo_board_pins_validate(&pins));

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

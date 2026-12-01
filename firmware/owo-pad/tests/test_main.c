#include "test_framework.h"

owo_pad_test_stats_t g_owo_pad_test_stats = {0, 0};

int main(void) {
    run_pins_tests();
    run_rgb_budget_tests();
    run_usb_source_tests();
    run_keymap_logic_tests();

    printf("OwO Pad host tests: %d passed, %d failed\n",
           g_owo_pad_test_stats.passed,
           g_owo_pad_test_stats.failed);
    return (g_owo_pad_test_stats.failed == 0) ? 0 : 1;
}

#include "test_framework.h"
#include "owo_pins.h"

owo_test_stats_t g_owo_test_stats = {0, 0};

int main(void) {
    printf("Running OwO Terminal host tests [%s]...\n", OWO_BOARD_NAME);
    run_pins_tests();
    run_pogo_dock_tests();
    run_cobs_crc_tests();
    run_audio_dsp_tests();
    run_rgb_budget_tests();
    run_display_core_tests();
    run_state_wipe_tests();
    run_protocol_integration_tests();
    run_drivers_tests();

    printf("[%s] PASSED: %d, FAILED: %d\n",
           OWO_BOARD_NAME,
           g_owo_test_stats.passed,
           g_owo_test_stats.failed);
    return g_owo_test_stats.failed == 0 ? 0 : 1;
}

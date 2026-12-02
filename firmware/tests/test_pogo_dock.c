#include "test_framework.h"
#include "owo_pogo_dock.h"

static bool test_pogo_dock_voltage_band_classification_boundaries(void) {
    /* Dead short / paperclip / metal bezel: strictly < 500 mV. */
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_SHORT_FAULT, owo_pogo_dock_classify_mv(0u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_SHORT_FAULT, owo_pogo_dock_classify_mv(100u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_SHORT_FAULT, owo_pogo_dock_classify_mv(499u));

    /* Lower intermediate / guard band: 500..1349 mV (safe-OFF). */
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE, owo_pogo_dock_classify_mv(500u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE, owo_pogo_dock_classify_mv(900u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE, owo_pogo_dock_classify_mv(1349u));

    /* Valid OwO Pad resistive divider window: 1350..1950 mV inclusive (nominal 1650 mV). */
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_VALID_PAD, owo_pogo_dock_classify_mv(1350u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_VALID_PAD, owo_pogo_dock_classify_mv(1650u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_VALID_PAD, owo_pogo_dock_classify_mv(1950u));

    /* Upper intermediate / guard band: 1951..2800 mV (safe-OFF). */
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE, owo_pogo_dock_classify_mv(1951u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE, owo_pogo_dock_classify_mv(2400u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE, owo_pogo_dock_classify_mv(2800u));

    /* Open circuit (undocked): strictly > 2800 mV (nominal 3300 mV). */
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_UNDOCKED_OPEN, owo_pogo_dock_classify_mv(2801u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_UNDOCKED_OPEN, owo_pogo_dock_classify_mv(3300u));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_BAND_UNDOCKED_OPEN, owo_pogo_dock_classify_mv(5000u));
    return true;
}

static bool test_pogo_dock_valid_pad_debounce_engage_and_undock(void) {
    owo_pogo_dock_state_t dock;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_init(&dock, true));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_UNDOCKED, dock.state);
    OWO_ASSERT(!owo_pogo_dock_is_pad_docked(&dock));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));

    bool transitioned = false;

    /* Valid window starts debounce; power stays LOW until full debounce elapses. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 100u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_DEBOUNCING_VALID, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1640u, true, 124u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_DEBOUNCING_VALID, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    /* Bounce back to open before debounce completes resets timer and keeps power LOW. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 124u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_UNDOCKED, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    /* Stable valid window across 25 ms engages DOCKED and enables Port 4 5V. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 200u, &transitioned));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 225u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_DOCKED, dock.state);
    OWO_ASSERT(owo_pogo_dock_is_pad_docked(&dock));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(transitioned);

    /* Stays docked across both edges of the valid 1.35..1.95 V window. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1350u, true, 230u, &transitioned));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1950u, true, 235u, &transitioned));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    /* Undock (> 2.8 V) immediately drops Port 4 5V LOW and reports transition. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 240u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_UNDOCKED, dock.state);
    OWO_ASSERT(!owo_pogo_dock_is_pad_docked(&dock));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(transitioned);
    return true;
}

static bool test_pogo_dock_short_and_intermediate_bands_safe_off(void) {
    owo_pogo_dock_state_t dock;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_init(&dock, true));
    bool transitioned = false;

    /* Dead short (< 0.5 V) is rejected and never energizes Port 4 5V even if sustained. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 0u, true, 10u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_SHORT_REJECTED, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 499u, true, 1000u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_SHORT_REJECTED, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    /* Both intermediate bands stay strictly safe-OFF even when sustained. */
    const uint32_t intermediate_samples[] = {500u, 1349u, 1951u, 2800u};
    for (size_t i = 0u; i < sizeof(intermediate_samples) / sizeof(intermediate_samples[0]); i++) {
        uint32_t base_ms = 2000u + (uint32_t)(i * 200u);
        OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, intermediate_samples[i], true, base_ms, &transitioned));
        OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_INVALID_BAND, dock.state);
        OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
        OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, intermediate_samples[i], true, base_ms + 100u, &transitioned));
        OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_INVALID_BAND, dock.state);
        OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    }

    /* Sudden dead short while docked immediately drops Port 4 5V LOW. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 4000u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 4025u, &transitioned));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 0u, true, 4030u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_SHORT_REJECTED, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(transitioned);

    /* Sudden drift into lower or upper intermediate band while docked immediately drops 5V LOW. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 5000u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 5025u, &transitioned));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1349u, true, 5030u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_INVALID_BAND, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(transitioned);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 6000u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 6025u, &transitioned));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1951u, true, 6030u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_INVALID_BAND, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(transitioned);
    return true;
}

static bool test_pogo_dock_overcurrent_fault_latch_and_recovery(void) {
    owo_pogo_dock_state_t dock;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_init(&dock, true));
    bool transitioned = false;

    /* Engage valid docked state first. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 100u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 125u, &transitioned));
    OWO_ASSERT(owo_pogo_dock_is_pad_docked(&dock));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));

    /* Port 4 TPS2553DBVR FAULT# asserts LOW -> immediately drop POGO_DOCK_POWER_ENABLE LOW & latch! */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, false, 130u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT(!owo_pogo_dock_is_pad_docked(&dock));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(transitioned);

    /* Once ENABLE drops LOW, TPS2553 releases FAULT# back HIGH. Fault MUST stay latched until undocked! */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 135u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 635u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));

    /* Transient ADC sensor error while faulted must NOT clear the latched overcurrent fault. */
    owo_pogo_dock_on_sensor_error(&dock);
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));

    /* Physical undock (> 2.8 V) clears latch only after uninterrupted fault-clear debounce. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 1000u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));

    /* Mid-debounce bounce into intermediate band resets the fault-clear timer. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 2000u, true, 1010u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 1015u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 1039u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));

    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 1040u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_UNDOCKED, dock.state);
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));

    /* Healthy Pad can now re-dock cleanly. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 1100u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 1125u, &transitioned));
    OWO_ASSERT(owo_pogo_dock_is_pad_docked(&dock));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(transitioned);
    return true;
}

static bool test_pogo_dock_disabled_sensor_error_wrap_and_null_guards(void) {
    /* NULL safety checks (RULE-025). */
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_pogo_dock_init(NULL, true));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_pogo_dock_step(NULL, 1650u, true, 0u, NULL));
    OWO_ASSERT(!owo_pogo_dock_is_pad_docked(NULL));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(NULL));
    owo_pogo_dock_on_sensor_error(NULL);

    /* Waveshare dev board (hardware_present = false) stays safely disabled across steps & errors. */
    owo_pogo_dock_state_t disabled_dock;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_init(&disabled_dock, false));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_DISABLED, disabled_dock.state);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&disabled_dock, 1650u, true, 0u, NULL));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&disabled_dock, 1650u, true, 100u, NULL));
    owo_pogo_dock_on_sensor_error(&disabled_dock);
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_DISABLED, disabled_dock.state);
    OWO_ASSERT(!owo_pogo_dock_is_pad_docked(&disabled_dock));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&disabled_dock));

    /* Wrap-safe 32-bit engage debounce: 24 ms must NOT engage early, 25 ms engages cleanly. */
    owo_pogo_dock_state_t dock;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_init(&dock, true));
    bool transitioned = false;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 0xFFFFFFF0u, &transitioned));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 0x00000008u, &transitioned));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(!transitioned);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 0x00000009u, &transitioned));
    OWO_ASSERT(owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT(transitioned);

    /* Sensor read error while docked immediately drops power OFF. */
    owo_pogo_dock_on_sensor_error(&dock);
    OWO_ASSERT(!owo_pogo_dock_is_pad_docked(&dock));
    OWO_ASSERT(!owo_pogo_dock_should_enable_power(&dock));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_INVALID_BAND, dock.state);

    /* Wrap-safe 32-bit overcurrent fault-clear debounce across rollover. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 0u, false, 0xFFFFFFE0u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 0xFFFFFFF0u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 0x00000008u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT, dock.state);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 3300u, true, 0x00000009u, &transitioned));
    OWO_ASSERT_EQ_INT(OWO_POGO_DOCK_STATE_UNDOCKED, dock.state);
    return true;
}

void run_pogo_dock_tests(void) {
    OWO_RUN_TEST(test_pogo_dock_voltage_band_classification_boundaries);
    OWO_RUN_TEST(test_pogo_dock_valid_pad_debounce_engage_and_undock);
    OWO_RUN_TEST(test_pogo_dock_short_and_intermediate_bands_safe_off);
    OWO_RUN_TEST(test_pogo_dock_overcurrent_fault_latch_and_recovery);
    OWO_RUN_TEST(test_pogo_dock_disabled_sensor_error_wrap_and_null_guards);
}

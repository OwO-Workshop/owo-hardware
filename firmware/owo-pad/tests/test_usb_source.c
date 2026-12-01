#include "test_framework.h"
#include "owo_pad_usb_source.h"

static bool test_glitch_shorter_than_debounce_window_does_not_drop_usb(void) {
    owo_pad_usb_source_state_t state;
    owo_pad_usb_action_t action = OWO_PAD_USB_ACTION_CONNECT_BUS;

    /* Boot docked (GP29 = LOW -> POGO_DOCK). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_init(&state, false));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_SOURCE_POGO_DOCK, state.stable_source);

    /* Transient HIGH glitch for 19 ms (1 ms short of 20 ms debounce boundary, PROG-020). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, 100u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_HANDOFF_PHASE_DEBOUNCING, state.phase);

    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, 119u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);

    /* Pin drops back LOW at 119 ms -> glitch rejected, USB stays connected on POGO_DOCK. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, false, 119u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_HANDOFF_PHASE_IDLE, state.phase);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_SOURCE_POGO_DOCK, state.stable_source);
    OWO_PAD_ASSERT_EQ_INT(0, state.handoff_count);
    return true;
}

static bool test_real_source_switch_runs_exact_50ms_soft_disconnect_and_reconnect(void) {
    owo_pad_usb_source_state_t state;
    owo_pad_usb_action_t action = OWO_PAD_USB_ACTION_NONE;

    /* Boot docked (LOW = POGO_DOCK), then hot-plug rear USB-C (HIGH = REAR_USBC) early at t=10 ms. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_init(&state, false));

    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, 10u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);

    /* At t=29 ms (19 ms elapsed): still debouncing, no disconnect yet. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, 29u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);

    /* At t=30 ms (exact 20 ms debounce): MUST emit DISCONNECT_BUS immediately. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, 30u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_DISCONNECT_BUS, action);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_HANDOFF_PHASE_DISCONNECTING, state.phase);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_SOURCE_REAR_USBC, state.stable_source);
    OWO_PAD_ASSERT_EQ_INT(1, state.handoff_count);

    /* At t=79 ms (49 ms into disconnect): MUST stay disconnected (boundary check). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, 79u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_HANDOFF_PHASE_DISCONNECTING, state.phase);

    /* At t=80 ms (exact 50 ms SE0 elapsed): MUST emit CONNECT_BUS and return to IDLE. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, 80u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_CONNECT_BUS, action);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_HANDOFF_PHASE_IDLE, state.phase);
    return true;
}

static bool test_cooldown_rate_limits_and_handles_uint32_timer_wraparound(void) {
    owo_pad_usb_source_state_t state;
    owo_pad_usb_action_t action = OWO_PAD_USB_ACTION_NONE;

    /* Start near UINT32_MAX to verify wrap-safe subtraction across 32-bit timer rollover. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_init(&state, true));

    uint32_t t0 = UINT32_MAX - 10u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, false, t0, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);

    /* 20 ms later wraps past 0 -> t = 9. */
    uint32_t t_disconnect = t0 + OWO_PAD_USB_HANDOFF_DEBOUNCE_MS;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, false, t_disconnect, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_DISCONNECT_BUS, action);

    /* 50 ms later -> reconnect completes at t_reconnect = 59. */
    uint32_t t_reconnect = t_disconnect + OWO_PAD_USB_HANDOFF_DISCONNECT_MS;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, false, t_reconnect, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_CONNECT_BUS, action);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_SOURCE_POGO_DOCK, state.stable_source);

    /* Immediate flip back HIGH during 500 ms cooldown must wait until cooldown elapses. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, t_reconnect + 10u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, t_reconnect + 499u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_NONE, action);

    /* At exact cooldown boundary (+500 ms) with pin still HIGH (>20 ms debounced), handoff fires! */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_tick(&state, true, t_reconnect + 500u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_ACTION_DISCONNECT_BUS, action);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_USB_SOURCE_REAR_USBC, state.stable_source);
    OWO_PAD_ASSERT_EQ_INT(2, state.handoff_count);
    return true;
}

static bool test_usb_source_rejects_null_arguments(void) {
    owo_pad_usb_source_state_t state;
    owo_pad_usb_action_t action = OWO_PAD_USB_ACTION_NONE;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_usb_source_init(NULL, false));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_usb_source_tick(NULL, false, 0u, &action));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_usb_source_init(&state, false));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_usb_source_tick(&state, false, 0u, NULL));
    return true;
}

void run_usb_source_tests(void) {
    OWO_PAD_RUN_TEST(test_glitch_shorter_than_debounce_window_does_not_drop_usb);
    OWO_PAD_RUN_TEST(test_real_source_switch_runs_exact_50ms_soft_disconnect_and_reconnect);
    OWO_PAD_RUN_TEST(test_cooldown_rate_limits_and_handles_uint32_timer_wraparound);
    OWO_PAD_RUN_TEST(test_usb_source_rejects_null_arguments);
}

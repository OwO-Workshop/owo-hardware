#include "owo_pad_usb_source.h"

#include <string.h>

static owo_pad_usb_source_t usb_source_from_pin(bool source_pin_high) {
    return source_pin_high ? OWO_PAD_USB_SOURCE_REAR_USBC : OWO_PAD_USB_SOURCE_POGO_DOCK;
}

owo_pad_error_t owo_pad_usb_source_init(
    owo_pad_usb_source_state_t *state,
    bool initial_source_pin_high) {
    if (state == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    memset(state, 0, sizeof(*state));
    state->stable_source = usb_source_from_pin(initial_source_pin_high);
    state->pending_source = state->stable_source;
    state->phase = OWO_PAD_USB_HANDOFF_PHASE_IDLE;
    return OWO_PAD_OK;
}

owo_pad_error_t owo_pad_usb_source_tick(
    owo_pad_usb_source_state_t *state,
    bool raw_source_pin_high,
    uint32_t now_ms,
    owo_pad_usb_action_t *action_out) {
    if (state == NULL || action_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    *action_out = OWO_PAD_USB_ACTION_NONE;
    owo_pad_usb_source_t raw_source = usb_source_from_pin(raw_source_pin_high);

    if (state->phase == OWO_PAD_USB_HANDOFF_PHASE_DISCONNECTING) {
        /* If physical mux flips mid-SE0, track active path and give it a clean 50 ms SE0
         * (bounded by OWO_PAD_USB_HANDOFF_MAX_DISCONNECT_MS so chatter cannot starve reconnect). */
        if (raw_source != state->stable_source) {
            state->stable_source = raw_source;
            state->disconnect_window_started_ms = now_ms;
        }
        uint32_t window_elapsed_ms = (uint32_t)(now_ms - state->disconnect_window_started_ms);
        uint32_t total_elapsed_ms = (uint32_t)(now_ms - state->disconnect_total_started_ms);
        if (window_elapsed_ms >= OWO_PAD_USB_HANDOFF_DISCONNECT_MS ||
            total_elapsed_ms >= OWO_PAD_USB_HANDOFF_MAX_DISCONNECT_MS) {
            state->phase = OWO_PAD_USB_HANDOFF_PHASE_IDLE;
            state->pending_source = state->stable_source;
            state->last_handoff_completed_ms = now_ms;
            state->cooldown_active = true;
            *action_out = OWO_PAD_USB_ACTION_CONNECT_BUS;
        }
        return OWO_PAD_OK;
    }

    if (state->phase != OWO_PAD_USB_HANDOFF_PHASE_IDLE &&
        state->phase != OWO_PAD_USB_HANDOFF_PHASE_DEBOUNCING) {
        return OWO_PAD_ERR_INVALID_STATE;
    }

    /* Clear cooldown flag once elapsed so a 49.7-day uint32_t rollover never triggers false cooldown. */
    if (state->cooldown_active) {
        uint32_t cooldown_elapsed_ms = (uint32_t)(now_ms - state->last_handoff_completed_ms);
        if (cooldown_elapsed_ms >= OWO_PAD_USB_HANDOFF_COOLDOWN_MS) {
            state->cooldown_active = false;
        }
    }

    if (raw_source == state->stable_source) {
        state->phase = OWO_PAD_USB_HANDOFF_PHASE_IDLE;
        state->pending_source = state->stable_source;
        return OWO_PAD_OK;
    }

    if (state->phase != OWO_PAD_USB_HANDOFF_PHASE_DEBOUNCING ||
        raw_source != state->pending_source) {
        state->phase = OWO_PAD_USB_HANDOFF_PHASE_DEBOUNCING;
        state->pending_source = raw_source;
        state->edge_detected_ms = now_ms;
        return OWO_PAD_OK;
    }

    uint32_t debounce_elapsed_ms = (uint32_t)(now_ms - state->edge_detected_ms);
    if (debounce_elapsed_ms < OWO_PAD_USB_HANDOFF_DEBOUNCE_MS) {
        return OWO_PAD_OK;
    }

    if (state->cooldown_active) {
        return OWO_PAD_OK;
    }

    state->stable_source = state->pending_source;
    state->phase = OWO_PAD_USB_HANDOFF_PHASE_DISCONNECTING;
    state->disconnect_window_started_ms = now_ms;
    state->disconnect_total_started_ms = now_ms;
    /* Saturating telemetry counter (PROG-072): clamping at UINT32_MAX is intentional. */
    if (state->handoff_count < UINT32_MAX) {
        state->handoff_count++;
    }
    *action_out = OWO_PAD_USB_ACTION_DISCONNECT_BUS;
    return OWO_PAD_OK;
}

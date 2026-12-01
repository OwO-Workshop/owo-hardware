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
    state->debounce_window_ms = OWO_PAD_USB_HANDOFF_DEBOUNCE_MS;
    state->soft_disconnect_duration_ms = OWO_PAD_USB_HANDOFF_DISCONNECT_MS;
    state->cooldown_window_ms = OWO_PAD_USB_HANDOFF_COOLDOWN_MS;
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

    if (state->phase == OWO_PAD_USB_HANDOFF_PHASE_DISCONNECTING) {
        uint32_t disconnect_elapsed_ms = (uint32_t)(now_ms - state->disconnect_started_ms);
        if (disconnect_elapsed_ms >= state->soft_disconnect_duration_ms) {
            state->phase = OWO_PAD_USB_HANDOFF_PHASE_IDLE;
            state->pending_source = state->stable_source;
            state->last_handoff_completed_ms = now_ms;
            state->has_completed_handoff = true;
            *action_out = OWO_PAD_USB_ACTION_CONNECT_BUS;
        }
        return OWO_PAD_OK;
    }

    if (state->phase != OWO_PAD_USB_HANDOFF_PHASE_IDLE &&
        state->phase != OWO_PAD_USB_HANDOFF_PHASE_DEBOUNCING) {
        return OWO_PAD_ERR_INVALID_STATE;
    }

    owo_pad_usb_source_t raw_source = usb_source_from_pin(raw_source_pin_high);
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
    if (debounce_elapsed_ms < state->debounce_window_ms) {
        return OWO_PAD_OK;
    }

    if (state->has_completed_handoff) {
        uint32_t cooldown_elapsed_ms = (uint32_t)(now_ms - state->last_handoff_completed_ms);
        if (cooldown_elapsed_ms < state->cooldown_window_ms) {
            return OWO_PAD_OK;
        }
    }

    state->stable_source = state->pending_source;
    state->phase = OWO_PAD_USB_HANDOFF_PHASE_DISCONNECTING;
    state->disconnect_started_ms = now_ms;
    state->handoff_count++;
    *action_out = OWO_PAD_USB_ACTION_DISCONNECT_BUS;
    return OWO_PAD_OK;
}

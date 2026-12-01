#ifndef OWO_PAD_USB_SOURCE_H
#define OWO_PAD_USB_SOURCE_H

#include <stdbool.h>
#include <stdint.h>

#include "owo_pad_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Locked USB_SRC_DET timing constants (docs/mfg-prep/03-owo-pad-schematic-and-pinout.md). */
#define OWO_PAD_USB_HANDOFF_DEBOUNCE_MS 20u
#define OWO_PAD_USB_HANDOFF_DISCONNECT_MS 50u
#define OWO_PAD_USB_HANDOFF_COOLDOWN_MS 500u

/**
 * Active USB power/data path reported by TI TPS2116DRLR ST (GP29):
 *   - LOW  (0 V)   -> Magnetic Pogo Dock (VIN2 / TS3USB221A 1D+-)
 *   - HIGH (3.3 V) -> Rear Standalone USB-C (VIN1 / TS3USB221A 2D+-)
 */
typedef enum {
    OWO_PAD_USB_SOURCE_POGO_DOCK = 0,
    OWO_PAD_USB_SOURCE_REAR_USBC = 1,
} owo_pad_usb_source_t;

typedef enum {
    OWO_PAD_USB_HANDOFF_PHASE_IDLE = 0,
    OWO_PAD_USB_HANDOFF_PHASE_DEBOUNCING = 1,
    OWO_PAD_USB_HANDOFF_PHASE_DISCONNECTING = 2,
} owo_pad_usb_handoff_phase_t;

typedef enum {
    OWO_PAD_USB_ACTION_NONE = 0,
    OWO_PAD_USB_ACTION_DISCONNECT_BUS = 1,
    OWO_PAD_USB_ACTION_CONNECT_BUS = 2,
} owo_pad_usb_action_t;

typedef struct {
    owo_pad_usb_source_t stable_source;
    owo_pad_usb_source_t pending_source;
    owo_pad_usb_handoff_phase_t phase;
    uint32_t edge_detected_ms;
    uint32_t disconnect_started_ms;
    uint32_t last_handoff_completed_ms;
    bool has_completed_handoff;
    uint32_t handoff_count;
    uint32_t debounce_window_ms;
    uint32_t soft_disconnect_duration_ms;
    uint32_t cooldown_window_ms;
} owo_pad_usb_source_state_t;

/** Initializes the USB_SRC_DET handoff state machine with default locked timings. */
owo_pad_error_t owo_pad_usb_source_init(
    owo_pad_usb_source_state_t *state,
    bool initial_source_pin_high);

/**
 * Advances the non-blocking USB_SRC_DET state machine at `now_ms`.
 * Uses unsigned wrap-safe delta math so 32-bit millisecond rollovers behave cleanly.
 */
owo_pad_error_t owo_pad_usb_source_tick(
    owo_pad_usb_source_state_t *state,
    bool raw_source_pin_high,
    uint32_t now_ms,
    owo_pad_usb_action_t *action_out);

#ifdef __cplusplus
}
#endif

#endif /* OWO_PAD_USB_SOURCE_H */

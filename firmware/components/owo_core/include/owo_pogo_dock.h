#ifndef OWO_POGO_DOCK_H
#define OWO_POGO_DOCK_H

#include <stdbool.h>
#include <stdint.h>

#include "owo_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Upper exclusive bound for dead-short / foreign metal detection (< 0.50 V per ADR-0012). */
#define OWO_POGO_DOCK_SHORT_MAX_MV 500u

/** Lower inclusive bound for valid OwO Pad 10 kOhm / 10 kOhm divider window (1.35 V per ADR-0012). */
#define OWO_POGO_DOCK_VALID_MIN_MV 1350u

/** Upper inclusive bound for valid OwO Pad 10 kOhm / 10 kOhm divider window (1.95 V per ADR-0012). */
#define OWO_POGO_DOCK_VALID_MAX_MV 1950u

/** Lower exclusive bound for undocked open-circuit detection (> 2.80 V per ADR-0012). */
#define OWO_POGO_DOCK_OPEN_MIN_MV 2800u

/**
 * Consecutive valid-window dwell required before driving POGO_DOCK_POWER_ENABLE HIGH (ms).
 * Exceeds both the 10 kOhm / 100 nF RC settle (5*tau = 5 ms) and mechanical pogo snap bounce.
 */
#define OWO_POGO_DOCK_ENGAGE_DEBOUNCE_MS 25u

/**
 * Consecutive open-circuit (> 2.80 V) dwell required to clear a latched Port 4 overcurrent fault (ms).
 * Forces physical removal of a faulted accessory before re-enabling Port 4 TPS2553DBVR.
 */
#define OWO_POGO_DOCK_FAULT_CLEAR_DEBOUNCE_MS 25u

/** Classified ADR-0012 voltage window band for POGO_DOCK_ID_ADC (GPIO5 / ADC1_CH4). */
typedef enum {
    /** Strictly below 500 mV: dead short, paperclip, or conductive bezel (rejected). */
    OWO_POGO_DOCK_BAND_SHORT_FAULT = 0,
    /** Guard bands 500..1349 mV and 1951..2800 mV: unknown or transient voltage (safe-OFF). */
    OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE = 1,
    /** Valid OwO Pad 10 kOhm divider window 1350..1950 mV inclusive (nominal 1650 mV). */
    OWO_POGO_DOCK_BAND_VALID_PAD = 2,
    /** Strictly above 2800 mV: open circuit, no accessory docked (nominal 3300 mV). */
    OWO_POGO_DOCK_BAND_UNDOCKED_OPEN = 3,
} owo_pogo_dock_band_t;

/** Pure ADR-0012 Magnetic Pogo Dock power-gating finite state machine states. */
typedef enum {
    /** Board lacks Pogo Dock hardware (e.g., Waveshare dev board); Port 4 5V permanently OFF. */
    OWO_POGO_DOCK_STATE_DISABLED = 0,
    /** Open circuit (> 2.80 V); Port 4 5V OFF. */
    OWO_POGO_DOCK_STATE_UNDOCKED = 1,
    /** Inside 1.35..1.95 V window awaiting engage debounce; Port 4 5V still OFF. */
    OWO_POGO_DOCK_STATE_DEBOUNCING_VALID = 2,
    /** Validated OwO Pad docked and no overcurrent fault; Port 4 5V ON. */
    OWO_POGO_DOCK_STATE_DOCKED = 3,
    /** Dead short (< 0.50 V) detected; Port 4 5V OFF. */
    OWO_POGO_DOCK_STATE_SHORT_REJECTED = 4,
    /** Intermediate guard voltage or sensor error; Port 4 5V OFF. */
    OWO_POGO_DOCK_STATE_INVALID_BAND = 5,
    /** Port 4 TPS2553DBVR active-LOW FAULT# latched; Port 4 5V OFF until physically undocked. */
    OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT = 6,
} owo_pogo_dock_fsm_state_t;

/** Pure runtime state for ADR-0012 resistive POGO_DOCK_ID sensing and Port 4 power safety. */
typedef struct {
    /** True on boards populated with the 5-pin pogo dock and TPS2553DBVR (Terminal V3). */
    bool hardware_present;
    /** Active finite state machine state. */
    owo_pogo_dock_fsm_state_t state;
    /** Most recently classified POGO_DOCK_ID_ADC voltage band. */
    owo_pogo_dock_band_t last_band;
    /** Most recent calibrated POGO_DOCK_ID_ADC sample in millivolts. */
    uint32_t last_adc_mv;
    /** Desired output level for POGO_DOCK_POWER_ENABLE (GPIO1, active-HIGH). */
    bool power_enable_gpio_high;
    /** True while a Port 4 overcurrent fault is latched to prevent hiccup re-enable loops. */
    bool overcurrent_latched;
    /** True while an engage or fault-clear debounce timer is actively counting. */
    bool debounce_timer_active;
    /** Monotonic timestamp (ms) when the current debounce timer started. */
    uint32_t debounce_started_ms;
} owo_pogo_dock_state_t;

/**
 * Classifies a calibrated POGO_DOCK_ID_ADC voltage reading (in mV) into its ADR-0012 band.
 * Pure function with no side effects.
 */
owo_pogo_dock_band_t owo_pogo_dock_classify_mv(uint32_t voltage_mv);

/**
 * Initializes the Pogo Dock state machine with Port 4 5V strictly OFF.
 * Fails with OWO_ERR_INVALID_ARG if `dock` is NULL.
 */
owo_error_t owo_pogo_dock_init(owo_pogo_dock_state_t *dock, bool hardware_present);

/**
 * Advances the ADR-0012 Pogo Dock state machine for one sensor sample at `now_ms`.
 * `overcurrent_n_high` is true when GPIO2 (POGO_DOCK_PORT4_OVERCURRENT_N) is HIGH (normal)
 * and false when Port 4 TPS2553DBVR FAULT# asserts LOW.
 * Sets `*dock_transitioned_out` (if non-NULL) to true iff `owo_pogo_dock_is_pad_docked` changed.
 * Fails with OWO_ERR_INVALID_ARG if `dock` is NULL.
 */
owo_error_t owo_pogo_dock_step(
    owo_pogo_dock_state_t *dock,
    uint32_t adc_mv,
    bool overcurrent_n_high,
    uint32_t now_ms,
    bool *dock_transitioned_out);

/**
 * Handles an ADC hardware read failure by immediately dropping POGO_DOCK_POWER_ENABLE LOW
 * while preserving any active overcurrent fault latch or disabled board state.
 * Safe no-op if `dock` is NULL.
 */
void owo_pogo_dock_on_sensor_error(owo_pogo_dock_state_t *dock);

/**
 * Explicitly clears a latched Port 4 overcurrent fault, keeping Port 4 5V OFF until re-debounced.
 * Fails with OWO_ERR_INVALID_ARG if `dock` is NULL.
 */
owo_error_t owo_pogo_dock_clear_overcurrent_fault(owo_pogo_dock_state_t *dock);

/** Returns true iff a validated OwO Pad is currently docked with no active or latched fault. */
bool owo_pogo_dock_is_pad_docked(const owo_pogo_dock_state_t *dock);

/** Returns true iff firmware may drive GPIO1 (POGO_DOCK_POWER_ENABLE) HIGH. */
bool owo_pogo_dock_should_enable_power(const owo_pogo_dock_state_t *dock);

#ifdef __cplusplus
}
#endif

#endif /* OWO_POGO_DOCK_H */

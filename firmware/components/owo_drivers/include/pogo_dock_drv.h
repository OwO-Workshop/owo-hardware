#ifndef POGO_DOCK_DRV_H
#define POGO_DOCK_DRV_H

#include <stdbool.h>
#include <stdint.h>

#include "owo_error.h"
#include "owo_pogo_dock.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Configures ADR-0012 Magnetic Pogo Dock hardware:
 * 1) Drives GPIO1 (POGO_DOCK_POWER_ENABLE) LOW (fail-safe OFF matching external 10 kOhm PD).
 * 2) Configures GPIO2 (POGO_DOCK_PORT4_OVERCURRENT_N) as active-LOW fault input.
 * 3) Configures GPIO5 (ADC1_CH4, POGO_DOCK_ID_ADC) with calibrated oneshot ADC reads.
 * On boards without Pogo Dock hardware (e.g. Waveshare dev board), initializes `state`
 * in OWO_POGO_DOCK_STATE_DISABLED and returns OWO_OK.
 */
owo_error_t pogo_dock_drv_init(owo_pogo_dock_state_t *state);

/**
 * Samples GPIO2 (overcurrent fault) and GPIO5 (POGO_DOCK_ID_ADC), advances the pure
 * ADR-0012 state machine at `now_ms`, and drives GPIO1 (POGO_DOCK_POWER_ENABLE).
 * Immediately drops GPIO1 LOW on overcurrent fault or ADC read failure.
 */
owo_error_t pogo_dock_drv_poll(
    owo_pogo_dock_state_t *state,
    uint32_t now_ms,
    bool *dock_transitioned_out);

/** Immediately drops GPIO1 (POGO_DOCK_POWER_ENABLE) LOW before reboot or shutdown. */
void pogo_dock_drv_force_power_off(owo_pogo_dock_state_t *state);

#ifdef __cplusplus
}
#endif

#endif /* POGO_DOCK_DRV_H */

#include "owo_pogo_dock.h"

#include <stddef.h>
#include <string.h>

owo_pogo_dock_band_t owo_pogo_dock_classify_mv(uint32_t voltage_mv) {
    if (voltage_mv < OWO_POGO_DOCK_SHORT_MAX_MV) {
        return OWO_POGO_DOCK_BAND_SHORT_FAULT;
    }
    if (voltage_mv >= OWO_POGO_DOCK_VALID_MIN_MV && voltage_mv <= OWO_POGO_DOCK_VALID_MAX_MV) {
        return OWO_POGO_DOCK_BAND_VALID_PAD;
    }
    if (voltage_mv > OWO_POGO_DOCK_OPEN_MIN_MV) {
        return OWO_POGO_DOCK_BAND_UNDOCKED_OPEN;
    }
    return OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE;
}

owo_error_t owo_pogo_dock_init(owo_pogo_dock_state_t *dock, bool hardware_present) {
    if (dock == NULL) {
        return OWO_ERR_INVALID_ARG;
    }

    memset(dock, 0, sizeof(*dock));
    dock->hardware_present = hardware_present;
    dock->state = hardware_present ? OWO_POGO_DOCK_STATE_UNDOCKED : OWO_POGO_DOCK_STATE_DISABLED;
    dock->last_band = OWO_POGO_DOCK_BAND_UNDOCKED_OPEN;
    dock->power_enable_gpio_high = false;
    dock->overcurrent_latched = false;
    dock->debounce_timer_active = false;
    return OWO_OK;
}

bool owo_pogo_dock_is_pad_docked(const owo_pogo_dock_state_t *dock) {
    if (dock == NULL) {
        return false;
    }
    return dock->hardware_present &&
           dock->state == OWO_POGO_DOCK_STATE_DOCKED &&
           dock->power_enable_gpio_high &&
           !dock->overcurrent_latched;
}

bool owo_pogo_dock_should_enable_power(const owo_pogo_dock_state_t *dock) {
    return owo_pogo_dock_is_pad_docked(dock);
}

/**
 * Transitions the state machine into a latched Port 4 overcurrent fault and drops power LOW.
 */
static void latch_overcurrent_fault(owo_pogo_dock_state_t *dock) {
    dock->power_enable_gpio_high = false;
    dock->overcurrent_latched = true;
    dock->debounce_timer_active = false;
    dock->state = OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT;
}

/**
 * Advances recovery while a Port 4 overcurrent fault is latched; requires sustained open-circuit
 * (> 2.80 V) after hardware FAULT# releases so firmware never hiccups into a shorted accessory.
 */
static void step_overcurrent_recovery(
    owo_pogo_dock_state_t *dock,
    owo_pogo_dock_band_t band,
    uint32_t now_ms) {
    dock->power_enable_gpio_high = false;
    dock->state = OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT;

    if (band != OWO_POGO_DOCK_BAND_UNDOCKED_OPEN) {
        dock->debounce_timer_active = false;
        return;
    }
    if (!dock->debounce_timer_active) {
        dock->debounce_timer_active = true;
        dock->debounce_started_ms = now_ms;
        return;
    }
    /* Unsigned subtraction handles 32-bit millisecond rollover cleanly. */
    uint32_t open_elapsed_ms = (uint32_t)(now_ms - dock->debounce_started_ms);
    if (open_elapsed_ms >= OWO_POGO_DOCK_FAULT_CLEAR_DEBOUNCE_MS) {
        dock->overcurrent_latched = false;
        dock->debounce_timer_active = false;
        dock->state = OWO_POGO_DOCK_STATE_UNDOCKED;
    }
}

owo_error_t owo_pogo_dock_step(
    owo_pogo_dock_state_t *dock,
    uint32_t adc_mv,
    bool overcurrent_n_high,
    uint32_t now_ms,
    bool *dock_transitioned_out) {
    if (dock == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (dock_transitioned_out != NULL) {
        *dock_transitioned_out = false;
    }

    const bool was_docked = owo_pogo_dock_is_pad_docked(dock);
    if (!dock->hardware_present) {
        dock->state = OWO_POGO_DOCK_STATE_DISABLED;
        dock->power_enable_gpio_high = false;
        return OWO_OK;
    }

    const owo_pogo_dock_band_t band = owo_pogo_dock_classify_mv(adc_mv);
    dock->last_adc_mv = adc_mv;
    dock->last_band = band;

    if (!overcurrent_n_high) {
        latch_overcurrent_fault(dock);
    } else if (dock->overcurrent_latched) {
        step_overcurrent_recovery(dock, band, now_ms);
    } else if (band == OWO_POGO_DOCK_BAND_SHORT_FAULT) {
        dock->power_enable_gpio_high = false;
        dock->debounce_timer_active = false;
        dock->state = OWO_POGO_DOCK_STATE_SHORT_REJECTED;
    } else if (band == OWO_POGO_DOCK_BAND_INVALID_INTERMEDIATE) {
        dock->power_enable_gpio_high = false;
        dock->debounce_timer_active = false;
        dock->state = OWO_POGO_DOCK_STATE_INVALID_BAND;
    } else if (band == OWO_POGO_DOCK_BAND_UNDOCKED_OPEN) {
        dock->power_enable_gpio_high = false;
        dock->debounce_timer_active = false;
        dock->state = OWO_POGO_DOCK_STATE_UNDOCKED;
    } else if (dock->state == OWO_POGO_DOCK_STATE_DOCKED) {
        dock->power_enable_gpio_high = true;
    } else if (!dock->debounce_timer_active) {
        dock->debounce_timer_active = true;
        dock->debounce_started_ms = now_ms;
        dock->power_enable_gpio_high = false;
        dock->state = OWO_POGO_DOCK_STATE_DEBOUNCING_VALID;
    } else {
        /* Unsigned subtraction handles 32-bit millisecond rollover cleanly. */
        uint32_t valid_elapsed_ms = (uint32_t)(now_ms - dock->debounce_started_ms);
        if (valid_elapsed_ms >= OWO_POGO_DOCK_ENGAGE_DEBOUNCE_MS) {
            dock->debounce_timer_active = false;
            dock->power_enable_gpio_high = true;
            dock->state = OWO_POGO_DOCK_STATE_DOCKED;
        } else {
            dock->power_enable_gpio_high = false;
            dock->state = OWO_POGO_DOCK_STATE_DEBOUNCING_VALID;
        }
    }

    if (dock_transitioned_out != NULL) {
        *dock_transitioned_out = (owo_pogo_dock_is_pad_docked(dock) != was_docked);
    }
    return OWO_OK;
}

void owo_pogo_dock_on_sensor_error(owo_pogo_dock_state_t *dock) {
    if (dock == NULL) {
        return;
    }
    dock->power_enable_gpio_high = false;
    dock->debounce_timer_active = false;
    if (!dock->hardware_present) {
        dock->state = OWO_POGO_DOCK_STATE_DISABLED;
        return;
    }
    if (dock->overcurrent_latched) {
        dock->state = OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT;
        return;
    }
    dock->state = OWO_POGO_DOCK_STATE_INVALID_BAND;
}

owo_error_t owo_pogo_dock_clear_overcurrent_fault(owo_pogo_dock_state_t *dock) {
    if (dock == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (!dock->hardware_present) {
        return OWO_OK;
    }
    dock->overcurrent_latched = false;
    dock->debounce_timer_active = false;
    dock->power_enable_gpio_high = false;
    if (dock->state == OWO_POGO_DOCK_STATE_OVERCURRENT_FAULT) {
        dock->state = OWO_POGO_DOCK_STATE_UNDOCKED;
    }
    return OWO_OK;
}

#include "pogo_dock_drv.h"

#include <stddef.h>

#include "driver/gpio.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"

#include "owo_gpio_util.h"
#include "owo_pins.h"

#if (OWO_PIN_POGO_DOCK_ID_ADC != OWO_PIN_NC) && \
    (OWO_PIN_POGO_DOCK_POWER_ENABLE != OWO_PIN_NC) && \
    (OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N != OWO_PIN_NC)
#define OWO_POGO_DOCK_HW_PRESENT 1
#else
#define OWO_POGO_DOCK_HW_PRESENT 0
#endif

#if OWO_POGO_DOCK_HW_PRESENT

static const char *TAG = "pogo_dock_drv";

/** ESP32-S3 ADC_ATTEN_DB_12 effective full-scale mV and 12-bit saturation ceiling. */
#define OWO_ADC_DB12_FULL_SCALE_MV 3100u
#define OWO_ADC_RAW_MAX            4095u

static adc_oneshot_unit_handle_t s_adc_handle = NULL;
static adc_cali_handle_t s_cali_handle = NULL;
static adc_channel_t s_adc_channel = ADC_CHANNEL_4;
static bool s_adc_calibrated = false;

/** Returns the median of three raw ADC samples to reject single-sample SAR/EMI spikes. */
static int median_of_three(int a, int b, int c) {
    if ((a >= b && a <= c) || (a <= b && a >= c)) {
        return a;
    }
    if ((b >= a && b <= c) || (b <= a && b >= c)) {
        return b;
    }
    return c;
}

/** Drives GPIO1 (POGO_DOCK_POWER_ENABLE) to match the pure state machine output. */
static void sync_power_enable_gpio(const owo_pogo_dock_state_t *state) {
    const int level = owo_pogo_dock_should_enable_power(state) ? 1 : 0;
    if (gpio_set_level((gpio_num_t)OWO_PIN_POGO_DOCK_POWER_ENABLE, level) != ESP_OK) {
        ESP_LOGW(TAG, "Failed to update POGO_DOCK_POWER_ENABLE GPIO");
    }
}

/** Releases ADC calibration and oneshot handles on re-init or init failure. */
static void release_adc_handles(void) {
#if ADC_CALI_SCHEME_CURVE_FITTING_SUPPORTED
    if (s_cali_handle != NULL) {
        esp_err_t cerr = adc_cali_delete_scheme_curve_fitting(s_cali_handle);
        if (cerr != ESP_OK) {
            ESP_LOGW(TAG, "adc_cali_delete warning: %s", esp_err_to_name(cerr));
        }
        s_cali_handle = NULL;
    }
#endif
    s_adc_calibrated = false;
    if (s_adc_handle != NULL) {
        esp_err_t uerr = adc_oneshot_del_unit(s_adc_handle);
        if (uerr != ESP_OK) {
            ESP_LOGW(TAG, "adc_oneshot_del_unit warning: %s", esp_err_to_name(uerr));
        }
        s_adc_handle = NULL;
    }
}

/**
 * Reads 3 back-to-back ADC samples from GPIO5 (POGO_DOCK_ID_ADC), takes their median to
 * reject single-sample SAR/EMI glitches, and converts to millivolts.
 * Fails with OWO_ERR_STORAGE if any ADC hardware read or calibration conversion errors.
 */
static owo_error_t read_pogo_dock_id_mv(uint32_t *voltage_mv_out) {
    if (s_adc_handle == NULL || voltage_mv_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    int samples[3] = {0, 0, 0};
    for (int i = 0; i < 3; i++) {
        if (adc_oneshot_read(s_adc_handle, s_adc_channel, &samples[i]) != ESP_OK) {
            return OWO_ERR_STORAGE;
        }
    }
    int raw = median_of_three(samples[0], samples[1], samples[2]);
    if (raw < 0) {
        raw = 0;
    }
    /* Rail-saturated 12-bit reading on 3.30 V pull-up is unambiguously open-circuit (> 2.80 V). */
    if ((uint32_t)raw >= OWO_ADC_RAW_MAX) {
        *voltage_mv_out = OWO_ADC_DB12_FULL_SCALE_MV;
        return OWO_OK;
    }
    if (s_adc_calibrated && s_cali_handle != NULL) {
        int calibrated_mv = 0;
        if (adc_cali_raw_to_voltage(s_cali_handle, raw, &calibrated_mv) != ESP_OK) {
            return OWO_ERR_STORAGE;
        }
        *voltage_mv_out = (calibrated_mv > 0) ? (uint32_t)calibrated_mv : 0u;
        return OWO_OK;
    }
    *voltage_mv_out = ((uint32_t)raw * OWO_ADC_DB12_FULL_SCALE_MV) / OWO_ADC_RAW_MAX;
    return OWO_OK;
}

owo_error_t pogo_dock_drv_init(owo_pogo_dock_state_t *state) {
    if (state == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    /* Start safely disabled until every GPIO and ADC init step succeeds (PROG-064). */
    release_adc_handles();
    owo_error_t init_err = owo_pogo_dock_init(state, false);
    if (init_err != OWO_OK) {
        return init_err;
    }

    if (owo_gpio_init_output_low(OWO_PIN_POGO_DOCK_POWER_ENABLE) != OWO_OK) {
        ESP_LOGE(TAG, "Failed to configure POGO_DOCK_POWER_ENABLE GPIO%d LOW",
                 (int)OWO_PIN_POGO_DOCK_POWER_ENABLE);
        return OWO_ERR_STORAGE;
    }

    gpio_config_t fault_io = {
        .pin_bit_mask = 1ULL << (uint32_t)OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    if (gpio_config(&fault_io) != ESP_OK) {
        ESP_LOGE(TAG, "Failed to configure POGO_DOCK_PORT4_OVERCURRENT_N GPIO%d",
                 (int)OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N);
        return OWO_ERR_STORAGE;
    }

    adc_unit_t unit_id = ADC_UNIT_1;
    if (adc_oneshot_io_to_channel(OWO_PIN_POGO_DOCK_ID_ADC, &unit_id, &s_adc_channel) != ESP_OK ||
        unit_id != ADC_UNIT_1) {
        ESP_LOGE(TAG, "Failed to map POGO_DOCK_ID_ADC GPIO%d to ADC1 channel",
                 (int)OWO_PIN_POGO_DOCK_ID_ADC);
        return OWO_ERR_STORAGE;
    }

    adc_oneshot_unit_init_cfg_t unit_cfg = {
        .unit_id = unit_id,
        .ulp_mode = ADC_ULP_MODE_DISABLE,
    };
    if (adc_oneshot_new_unit(&unit_cfg, &s_adc_handle) != ESP_OK) {
        ESP_LOGE(TAG, "Failed to initialize ADC oneshot unit %d", (int)unit_id);
        return OWO_ERR_STORAGE;
    }

    adc_oneshot_chan_cfg_t chan_cfg = {
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    if (adc_oneshot_config_channel(s_adc_handle, s_adc_channel, &chan_cfg) != ESP_OK) {
        ESP_LOGE(TAG, "Failed to configure ADC channel %d", (int)s_adc_channel);
        release_adc_handles();
        return OWO_ERR_STORAGE;
    }

#if ADC_CALI_SCHEME_CURVE_FITTING_SUPPORTED
    adc_cali_curve_fitting_config_t cali_cfg = {
        .unit_id = unit_id,
        .chan = s_adc_channel,
        .atten = ADC_ATTEN_DB_12,
        .bitwidth = ADC_BITWIDTH_DEFAULT,
    };
    if (adc_cali_create_scheme_curve_fitting(&cali_cfg, &s_cali_handle) == ESP_OK) {
        s_adc_calibrated = true;
    } else {
        ESP_LOGW(TAG, "ADC curve-fitting calibration unavailable; using linear fallback");
        s_adc_calibrated = false;
    }
#endif

    return owo_pogo_dock_init(state, true);
}

owo_error_t pogo_dock_drv_poll(
    owo_pogo_dock_state_t *state,
    uint32_t now_ms,
    bool *dock_transitioned_out) {
    if (state == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (dock_transitioned_out != NULL) {
        *dock_transitioned_out = false;
    }
    if (!state->hardware_present) {
        sync_power_enable_gpio(state);
        return OWO_OK;
    }

    /* Check Port 4 TPS2553DBVR active-LOW FAULT# first so overcurrent shuts off immediately. */
    const bool overcurrent_n_high =
        (gpio_get_level((gpio_num_t)OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N) != 0);
    if (!overcurrent_n_high) {
        owo_error_t fault_err = owo_pogo_dock_step(
            state, 0u, false, now_ms, dock_transitioned_out);
        sync_power_enable_gpio(state);
        return fault_err;
    }

    uint32_t adc_mv = 0u;
    owo_error_t read_err = read_pogo_dock_id_mv(&adc_mv);
    if (read_err != OWO_OK) {
        const bool was_docked = owo_pogo_dock_is_pad_docked(state);
        owo_pogo_dock_on_sensor_error(state);
        sync_power_enable_gpio(state);
        if (dock_transitioned_out != NULL) {
            *dock_transitioned_out = (owo_pogo_dock_is_pad_docked(state) != was_docked);
        }
        return read_err;
    }

    owo_error_t step_err = owo_pogo_dock_step(
        state, adc_mv, true, now_ms, dock_transitioned_out);
    sync_power_enable_gpio(state);
    return step_err;
}

void pogo_dock_drv_force_power_off(owo_pogo_dock_state_t *state) {
    owo_pogo_dock_on_sensor_error(state);
    if (gpio_set_level((gpio_num_t)OWO_PIN_POGO_DOCK_POWER_ENABLE, 0) != ESP_OK) {
        ESP_LOGW(TAG, "Failed to force POGO_DOCK_POWER_ENABLE LOW");
    }
}

#else /* !OWO_POGO_DOCK_HW_PRESENT */

owo_error_t pogo_dock_drv_init(owo_pogo_dock_state_t *state) {
    return owo_pogo_dock_init(state, false);
}

owo_error_t pogo_dock_drv_poll(
    owo_pogo_dock_state_t *state,
    uint32_t now_ms,
    bool *dock_transitioned_out) {
    (void)now_ms;
    if (state == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (dock_transitioned_out != NULL) {
        *dock_transitioned_out = false;
    }
    return OWO_OK;
}

void pogo_dock_drv_force_power_off(owo_pogo_dock_state_t *state) {
    owo_pogo_dock_on_sensor_error(state);
}

#endif /* OWO_POGO_DOCK_HW_PRESENT */

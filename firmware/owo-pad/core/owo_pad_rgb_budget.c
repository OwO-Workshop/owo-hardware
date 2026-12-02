#include "owo_pad_rgb_budget.h"

#include <string.h>

/**
 * Maximum LED count accepted in a single estimate/cap call to guarantee
 * zero intermediate integer overflow in 32-bit arithmetic (PROG-072).
 */
#define OWO_PAD_RGB_MAX_BATCH_LEDS 1024u

static uint32_t sum_rgb_channels(const owo_pad_rgb_color_t *leds, size_t led_count) {
    uint32_t channel_sum = 0u;
    for (size_t i = 0u; i < led_count; i++) {
        channel_sum += (uint32_t)leds[i].red + (uint32_t)leds[i].green + (uint32_t)leds[i].blue;
    }
    return channel_sum;
}

owo_pad_error_t owo_pad_rgb_estimate_tenths_ma(
    const owo_pad_rgb_color_t *leds,
    size_t led_count,
    uint16_t *estimated_tenths_ma_out) {
    if (leds == NULL || led_count == 0u || estimated_tenths_ma_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }
    if (led_count > OWO_PAD_RGB_MAX_BATCH_LEDS) {
        return OWO_PAD_ERR_ARITHMETIC_OVERFLOW;
    }

    uint32_t channel_sum = sum_rgb_channels(leds, led_count);

    /* Ceiling division so estimated current never under-reports worst-case hardware draw. */
    uint32_t active_tenths_ma =
        (channel_sum * OWO_PAD_RGB_CHANNEL_MAX_TENTHS_MA + (OWO_PAD_RGB_CHANNEL_FULL_SCALE - 1u)) /
        OWO_PAD_RGB_CHANNEL_FULL_SCALE;
    uint32_t idle_tenths_ma = (uint32_t)led_count * OWO_PAD_RGB_LED_IDLE_TENTHS_MA;
    uint32_t total_tenths_ma = idle_tenths_ma + active_tenths_ma;

    if (total_tenths_ma > UINT16_MAX) {
        return OWO_PAD_ERR_ARITHMETIC_OVERFLOW;
    }

    *estimated_tenths_ma_out = (uint16_t)total_tenths_ma;
    return OWO_PAD_OK;
}

owo_pad_error_t owo_pad_rgb_apply_current_cap(
    owo_pad_rgb_color_t *leds,
    size_t led_count,
    uint16_t requested_cap_tenths_ma,
    uint16_t *estimated_tenths_ma_out,
    bool *was_clamped_out) {
    if (leds == NULL || led_count == 0u) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }
    if (led_count > OWO_PAD_RGB_MAX_BATCH_LEDS) {
        return OWO_PAD_ERR_ARITHMETIC_OVERFLOW;
    }

    uint16_t effective_cap_tenths_ma = requested_cap_tenths_ma;
    if (effective_cap_tenths_ma > OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA) {
        effective_cap_tenths_ma = OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA;
    }

    uint16_t initial_tenths_ma = 0u;
    owo_pad_error_t estimate_err =
        owo_pad_rgb_estimate_tenths_ma(leds, led_count, &initial_tenths_ma);
    if (estimate_err != OWO_PAD_OK) {
        return estimate_err;
    }

    uint32_t idle_tenths_ma = (uint32_t)led_count * OWO_PAD_RGB_LED_IDLE_TENTHS_MA;
    uint16_t final_tenths_ma = initial_tenths_ma;
    bool clamped = false;

    if (initial_tenths_ma > effective_cap_tenths_ma) {
        clamped = true;
        if ((uint32_t)effective_cap_tenths_ma <= idle_tenths_ma) {
            memset(leds, 0, led_count * sizeof(owo_pad_rgb_color_t));
        } else {
            uint32_t channel_sum = sum_rgb_channels(leds, led_count);
            if (channel_sum > 0u) {
                uint32_t max_active_tenths_ma = (uint32_t)effective_cap_tenths_ma - idle_tenths_ma;
                uint32_t max_channel_sum =
                    (max_active_tenths_ma * OWO_PAD_RGB_CHANNEL_FULL_SCALE) /
                    OWO_PAD_RGB_CHANNEL_MAX_TENTHS_MA;
                for (size_t i = 0u; i < led_count; i++) {
                    leds[i].red =
                        (uint8_t)(((uint32_t)leds[i].red * max_channel_sum) / channel_sum);
                    leds[i].green =
                        (uint8_t)(((uint32_t)leds[i].green * max_channel_sum) / channel_sum);
                    leds[i].blue =
                        (uint8_t)(((uint32_t)leds[i].blue * max_channel_sum) / channel_sum);
                }
            }
        }

        if (estimated_tenths_ma_out != NULL) {
            estimate_err = owo_pad_rgb_estimate_tenths_ma(leds, led_count, &final_tenths_ma);
            if (estimate_err != OWO_PAD_OK) {
                return estimate_err;
            }
        }
    }

    if (estimated_tenths_ma_out != NULL) {
        *estimated_tenths_ma_out = final_tenths_ma;
    }
    if (was_clamped_out != NULL) {
        *was_clamped_out = clamped;
    }
    return OWO_PAD_OK;
}

owo_pad_error_t owo_pad_rgb_clamp_uniform_brightness(
    uint8_t requested_brightness,
    uint8_t *safe_brightness_out,
    bool *was_clamped_out) {
    if (safe_brightness_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    /* Evaluate worst-case full white across all 7 LEDs so any QMK animation stays <= 148.2 mA. */
    owo_pad_rgb_color_t worst_case_leds[OWO_PAD_RGB_LED_COUNT];
    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        worst_case_leds[i].red = requested_brightness;
        worst_case_leds[i].green = requested_brightness;
        worst_case_leds[i].blue = requested_brightness;
    }

    bool clamped = false;
    owo_pad_error_t cap_err = owo_pad_rgb_apply_current_cap(
        worst_case_leds,
        OWO_PAD_RGB_LED_COUNT,
        OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA,
        NULL,
        &clamped);
    if (cap_err != OWO_PAD_OK) {
        return cap_err;
    }

    *safe_brightness_out = worst_case_leds[0].red;
    if (was_clamped_out != NULL) {
        *was_clamped_out = clamped;
    }
    return OWO_PAD_OK;
}

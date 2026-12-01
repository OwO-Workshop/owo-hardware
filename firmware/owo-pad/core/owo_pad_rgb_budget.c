#include "owo_pad_rgb_budget.h"

#include <string.h>

/**
 * Maximum LED count accepted in a single estimate/cap call to guarantee
 * zero intermediate integer overflow in 32-bit arithmetic (PROG-072).
 */
#define OWO_PAD_RGB_MAX_BATCH_LEDS 1024u

/** Standard 6-sector 8-bit HSV wheel geometry (6 * 43 = 258, covering 0..255). */
#define OWO_PAD_HSV_SECTOR_WIDTH 43u
#define OWO_PAD_HSV_SECTOR_COUNT 6u

static uint8_t scale_channel_u8(uint8_t channel_value, uint8_t brightness) {
    return (uint8_t)(((uint32_t)channel_value * (uint32_t)brightness) /
                     OWO_PAD_RGB_CHANNEL_FULL_SCALE);
}

static owo_pad_rgb_color_t scale_zone_color(const owo_pad_rgb_zone_setting_t *zone_setting) {
    owo_pad_rgb_color_t scaled = {0u, 0u, 0u};
    if (!zone_setting->enabled) {
        return scaled;
    }
    scaled.red = scale_channel_u8(zone_setting->color.red, zone_setting->brightness);
    scaled.green = scale_channel_u8(zone_setting->color.green, zone_setting->brightness);
    scaled.blue = scale_channel_u8(zone_setting->color.blue, zone_setting->brightness);
    return scaled;
}

static uint32_t sum_rgb_channels(const owo_pad_rgb_color_t *leds, size_t led_count) {
    uint32_t channel_sum = 0u;
    for (size_t i = 0u; i < led_count; i++) {
        channel_sum += (uint32_t)leds[i].red + (uint32_t)leds[i].green + (uint32_t)leds[i].blue;
    }
    return channel_sum;
}

owo_pad_error_t owo_pad_rgb_led_zone(size_t led_index, owo_pad_rgb_zone_t *zone_out) {
    if (zone_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }
    if (led_index < OWO_PAD_RGB_PER_KEY_LED_COUNT) {
        *zone_out = OWO_PAD_RGB_ZONE_PER_KEY;
        return OWO_PAD_OK;
    }
    if (led_index < OWO_PAD_RGB_LED_COUNT) {
        *zone_out = OWO_PAD_RGB_ZONE_UNDERGLOW;
        return OWO_PAD_OK;
    }
    return OWO_PAD_ERR_OUT_OF_BOUNDS;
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

        estimate_err = owo_pad_rgb_estimate_tenths_ma(leds, led_count, &final_tenths_ma);
        if (estimate_err != OWO_PAD_OK) {
            return estimate_err;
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

owo_pad_error_t owo_pad_rgb_render_zones(
    const owo_pad_rgb_zone_config_t *config,
    owo_pad_rgb_frame_t *frame_out) {
    if (config == NULL || frame_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    /* Build into local frame first so failed calls never partially mutate frame_out (PROG-064). */
    owo_pad_rgb_frame_t local_frame;
    memset(&local_frame, 0, sizeof(local_frame));

    owo_pad_rgb_color_t per_key_scaled = scale_zone_color(&config->per_key);
    owo_pad_rgb_color_t underglow_scaled = scale_zone_color(&config->underglow);

    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        owo_pad_rgb_zone_t zone = OWO_PAD_RGB_ZONE_PER_KEY;
        owo_pad_error_t zone_err = owo_pad_rgb_led_zone(i, &zone);
        if (zone_err != OWO_PAD_OK) {
            return zone_err;
        }
        local_frame.leds[i] =
            (zone == OWO_PAD_RGB_ZONE_PER_KEY) ? per_key_scaled : underglow_scaled;
    }

    owo_pad_error_t cap_err = owo_pad_rgb_apply_current_cap(
        local_frame.leds,
        OWO_PAD_RGB_LED_COUNT,
        config->requested_cap_tenths_ma,
        &local_frame.estimated_tenths_ma,
        &local_frame.was_clamped);
    if (cap_err != OWO_PAD_OK) {
        return cap_err;
    }

    *frame_out = local_frame;
    return OWO_PAD_OK;
}

owo_pad_error_t owo_pad_rgb_from_hsv(
    uint8_t hue,
    uint8_t saturation,
    uint8_t value,
    owo_pad_rgb_color_t *color_out) {
    if (color_out == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    if (saturation == 0u) {
        color_out->red = value;
        color_out->green = value;
        color_out->blue = value;
        return OWO_PAD_OK;
    }

    /* Exact 0..255 integer HSV -> RGB using 255 scaling to avoid off-by-one secondary colors. */
    uint32_t sector = (uint32_t)hue / OWO_PAD_HSV_SECTOR_WIDTH;
    uint32_t sector_offset =
        ((uint32_t)hue - (sector * OWO_PAD_HSV_SECTOR_WIDTH)) * OWO_PAD_HSV_SECTOR_COUNT;
    uint32_t full_scale = OWO_PAD_RGB_CHANNEL_FULL_SCALE;

    uint32_t sat_scaled_falling = ((uint32_t)saturation * sector_offset) / full_scale;
    uint32_t sat_scaled_rising =
        ((uint32_t)saturation * (full_scale - sector_offset)) / full_scale;

    uint8_t min_component =
        (uint8_t)(((uint32_t)value * (full_scale - (uint32_t)saturation)) / full_scale);
    uint8_t falling_component =
        (uint8_t)(((uint32_t)value * (full_scale - sat_scaled_falling)) / full_scale);
    uint8_t rising_component =
        (uint8_t)(((uint32_t)value * (full_scale - sat_scaled_rising)) / full_scale);

    switch (sector) {
        case 0u:
            color_out->red = value;
            color_out->green = rising_component;
            color_out->blue = min_component;
            break;
        case 1u:
            color_out->red = falling_component;
            color_out->green = value;
            color_out->blue = min_component;
            break;
        case 2u:
            color_out->red = min_component;
            color_out->green = value;
            color_out->blue = rising_component;
            break;
        case 3u:
            color_out->red = min_component;
            color_out->green = falling_component;
            color_out->blue = value;
            break;
        case 4u:
            color_out->red = rising_component;
            color_out->green = min_component;
            color_out->blue = value;
            break;
        default:
            color_out->red = value;
            color_out->green = min_component;
            color_out->blue = falling_component;
            break;
    }

    return OWO_PAD_OK;
}

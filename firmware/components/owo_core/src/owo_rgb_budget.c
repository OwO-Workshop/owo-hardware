#include "owo_rgb_budget.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

#define OWO_PI_F 3.14159265358979323846f
#define OWO_RGB_CHANNEL_FULL_SCALE 255u
#define OWO_RGB_PERCENT_MAX 100u

static const char *const k_rgb_mode_names[] = {
    "follow_avatar",
    "breathe",
    "pulse",
    "solid",
    "pad_sync",
    "uwu_match",
    "off",
};

_Static_assert(
    (sizeof(k_rgb_mode_names) / sizeof(k_rgb_mode_names[0])) == ((size_t)OWO_RGB_MODE_OFF + 1u),
    "RGB mode name table must match owo_rgb_mode_t enum");

static int hex_nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return 10 + (c - 'a');
    if (c >= 'A' && c <= 'F') return 10 + (c - 'A');
    return -1;
}

const char *owo_rgb_mode_to_string(owo_rgb_mode_t mode) {
    unsigned idx = (unsigned)mode;
    if (idx <= (unsigned)OWO_RGB_MODE_OFF) {
        return k_rgb_mode_names[idx];
    }
    return "off";
}

owo_error_t owo_rgb_mode_from_string(const char *name, owo_rgb_mode_t *mode_out) {
    if (name == NULL || mode_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    for (unsigned i = 0u; i <= (unsigned)OWO_RGB_MODE_OFF; i++) {
        if (strcmp(name, k_rgb_mode_names[i]) == 0) {
            *mode_out = (owo_rgb_mode_t)i;
            return OWO_OK;
        }
    }
    return OWO_ERR_INVALID_ARG;
}

owo_error_t owo_rgb_parse_hex_color(const char *hex_str, owo_rgb_color_t *color_out) {
    if (hex_str == NULL || color_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (strlen(hex_str) != 7u || hex_str[0] != '#') {
        return OWO_ERR_INVALID_ARG;
    }
    int n[6];
    for (int i = 0; i < 6; i++) {
        n[i] = hex_nibble(hex_str[i + 1]);
        if (n[i] < 0) {
            return OWO_ERR_INVALID_ARG;
        }
    }
    color_out->r = (uint8_t)((n[0] << 4) | n[1]);
    color_out->g = (uint8_t)((n[2] << 4) | n[3]);
    color_out->b = (uint8_t)((n[4] << 4) | n[5]);
    return OWO_OK;
}

owo_error_t owo_rgb_format_hex_color(owo_rgb_color_t color, char *out, size_t out_capacity) {
    if (out == NULL || out_capacity < 8u) {
        return OWO_ERR_INVALID_ARG;
    }
    int written = snprintf(out, out_capacity, "#%02X%02X%02X", color.r, color.g, color.b);
    if (written != 7) {
        return OWO_ERR_OVERFLOW;
    }
    return OWO_OK;
}

uint16_t owo_rgb_estimate_ma(const owo_rgb_color_t *leds, size_t led_count) {
    if (leds == NULL || led_count == 0u) {
        return 0u;
    }
    uint32_t channel_sum = 0u;
    for (size_t i = 0u; i < led_count; i++) {
        channel_sum += (uint32_t)leds[i].r + (uint32_t)leds[i].g + (uint32_t)leds[i].b;
    }
    /* Ceiling integer division so estimated mA never under-reports hardware load. */
    uint32_t active_ma =
        (channel_sum * OWO_RGB_CHANNEL_MAX_MA + (OWO_RGB_CHANNEL_FULL_SCALE - 1u)) /
        OWO_RGB_CHANNEL_FULL_SCALE;
    uint32_t idle_ma = (uint32_t)led_count * OWO_RGB_LED_IDLE_MA;
    uint32_t total = idle_ma + active_ma;
    return (total > 65535u) ? 65535u : (uint16_t)total;
}

owo_error_t owo_rgb_apply_current_cap(
    owo_rgb_color_t *leds,
    size_t led_count,
    uint16_t cap_ma,
    uint16_t *estimated_ma_out,
    bool *was_clamped_out) {
    if (leds == NULL || led_count == 0u) {
        return OWO_ERR_INVALID_ARG;
    }

    uint16_t effective_cap = cap_ma;
    if (effective_cap > OWO_RGB_HARD_MAX_CAP_MA) {
        effective_cap = OWO_RGB_HARD_MAX_CAP_MA;
    }

    uint16_t initial_ma = owo_rgb_estimate_ma(leds, led_count);
    uint32_t idle_ma = (uint32_t)led_count * OWO_RGB_LED_IDLE_MA;
    bool clamped = false;

    if (initial_ma > effective_cap) {
        clamped = true;
        if ((uint32_t)effective_cap <= idle_ma) {
            memset(leds, 0, led_count * sizeof(owo_rgb_color_t));
        } else {
            uint32_t channel_sum = 0u;
            for (size_t i = 0u; i < led_count; i++) {
                channel_sum += (uint32_t)leds[i].r + (uint32_t)leds[i].g + (uint32_t)leds[i].b;
            }
            uint32_t max_active_ma = (uint32_t)effective_cap - idle_ma;
            uint32_t max_channel_sum =
                (max_active_ma * OWO_RGB_CHANNEL_FULL_SCALE) / OWO_RGB_CHANNEL_MAX_MA;
            for (size_t i = 0u; i < led_count; i++) {
                leds[i].r = (uint8_t)(((uint32_t)leds[i].r * max_channel_sum) / channel_sum);
                leds[i].g = (uint8_t)(((uint32_t)leds[i].g * max_channel_sum) / channel_sum);
                leds[i].b = (uint8_t)(((uint32_t)leds[i].b * max_channel_sum) / channel_sum);
            }
        }
    }

    uint16_t final_ma = owo_rgb_estimate_ma(leds, led_count);
    if (estimated_ma_out != NULL) {
        *estimated_ma_out = final_ma;
    }
    if (was_clamped_out != NULL) {
        *was_clamped_out = clamped;
    }
    return OWO_OK;
}

owo_error_t owo_rgb_render_frame(
    const owo_rgb_config_t *config,
    owo_rgb_color_t avatar_accent,
    uint32_t time_ms,
    owo_rgb_frame_t *frame_out) {
    if (config == NULL || frame_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (config->brightness_percent > OWO_RGB_PERCENT_MAX ||
        config->speed_percent > OWO_RGB_PERCENT_MAX) {
        return OWO_ERR_INVALID_ARG;
    }

    memset(frame_out, 0, sizeof(*frame_out));
    if (config->mode == OWO_RGB_MODE_OFF || config->brightness_percent == 0u) {
        return owo_rgb_apply_current_cap(
            frame_out->leds,
            OWO_RGB_LED_COUNT,
            config->cap_ma,
            &frame_out->estimated_ma,
            &frame_out->was_clamped);
    }

    owo_rgb_color_t base =
        (config->mode == OWO_RGB_MODE_FOLLOW_AVATAR) ? avatar_accent : config->color;

    /* Single-precision float math for ESP32-S3 hardware FPU. */
    float global_scale = (float)config->brightness_percent / (float)OWO_RGB_PERCENT_MAX;
    float speed_hz = 0.25f + ((float)config->speed_percent / (float)OWO_RGB_PERCENT_MAX) * 1.75f;
    float phase = 2.0f * OWO_PI_F * speed_hz * ((float)time_ms * 0.001f);

    for (size_t i = 0u; i < OWO_RGB_LED_COUNT; i++) {
        float mod = 1.0f;
        if (config->mode == OWO_RGB_MODE_BREATHE) {
            mod = 0.35f + 0.65f * (0.5f * (1.0f + sinf(phase)));
        } else if (config->mode == OWO_RGB_MODE_PULSE) {
            float led_phase = phase + ((float)i * (2.0f * OWO_PI_F / (float)OWO_RGB_LED_COUNT));
            mod = 0.25f + 0.75f * (0.5f * (1.0f + sinf(led_phase)));
        }
        float factor = global_scale * mod;
        long r = lrintf((float)base.r * factor);
        long g = lrintf((float)base.g * factor);
        long b = lrintf((float)base.b * factor);
        frame_out->leds[i].r = (uint8_t)(r > 255 ? 255 : (r < 0 ? 0 : r));
        frame_out->leds[i].g = (uint8_t)(g > 255 ? 255 : (g < 0 ? 0 : g));
        frame_out->leds[i].b = (uint8_t)(b > 255 ? 255 : (b < 0 ? 0 : b));
    }

    return owo_rgb_apply_current_cap(
        frame_out->leds,
        OWO_RGB_LED_COUNT,
        config->cap_ma,
        &frame_out->estimated_ma,
        &frame_out->was_clamped);
}

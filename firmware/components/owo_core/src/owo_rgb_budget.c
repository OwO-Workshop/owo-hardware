#include "owo_rgb_budget.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static int hex_nibble(char c) {
    if (c >= '0' && c <= '9') {
        return c - '0';
    }
    if (c >= 'a' && c <= 'f') {
        return 10 + (c - 'a');
    }
    if (c >= 'A' && c <= 'F') {
        return 10 + (c - 'A');
    }
    return -1;
}

const char *owo_rgb_mode_to_string(owo_rgb_mode_t mode) {
    switch (mode) {
        case OWO_RGB_MODE_FOLLOW_AVATAR:
            return "follow_avatar";
        case OWO_RGB_MODE_BREATHE:
            return "breathe";
        case OWO_RGB_MODE_PULSE:
            return "pulse";
        case OWO_RGB_MODE_SOLID:
            return "solid";
        case OWO_RGB_MODE_PAD_SYNC:
            return "pad_sync";
        case OWO_RGB_MODE_UWU_MATCH:
            return "uwu_match";
        case OWO_RGB_MODE_OFF:
            return "off";
    }
    return "off";
}

owo_error_t owo_rgb_mode_from_string(const char *name, owo_rgb_mode_t *mode_out) {
    if (name == NULL || mode_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (strcmp(name, "follow_avatar") == 0) {
        *mode_out = OWO_RGB_MODE_FOLLOW_AVATAR;
        return OWO_OK;
    }
    if (strcmp(name, "breathe") == 0) {
        *mode_out = OWO_RGB_MODE_BREATHE;
        return OWO_OK;
    }
    if (strcmp(name, "pulse") == 0) {
        *mode_out = OWO_RGB_MODE_PULSE;
        return OWO_OK;
    }
    if (strcmp(name, "solid") == 0) {
        *mode_out = OWO_RGB_MODE_SOLID;
        return OWO_OK;
    }
    if (strcmp(name, "pad_sync") == 0) {
        *mode_out = OWO_RGB_MODE_PAD_SYNC;
        return OWO_OK;
    }
    if (strcmp(name, "uwu_match") == 0) {
        *mode_out = OWO_RGB_MODE_UWU_MATCH;
        return OWO_OK;
    }
    if (strcmp(name, "off") == 0) {
        *mode_out = OWO_RGB_MODE_OFF;
        return OWO_OK;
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
    uint32_t active_ma = (channel_sum * OWO_RGB_CHANNEL_MAX_MA + 254u) / 255u;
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

    /* Hardware safety ceiling (ADR-0006): never allow more than OWO_RGB_HARD_MAX_CAP_MA. */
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
            /* Target max channel sum such that ceil(sum * 20 / 255) <= max_active_ma. */
            uint32_t max_channel_sum = (max_active_ma * 255u) / OWO_RGB_CHANNEL_MAX_MA;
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
    if (config->brightness_percent > 100u || config->speed_percent > 100u) {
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

    double global_scale = (double)config->brightness_percent / 100.0;
    double speed_hz = 0.25 + ((double)config->speed_percent / 100.0) * 1.75;
    double phase = 2.0 * M_PI * speed_hz * ((double)time_ms / 1000.0);

    for (size_t i = 0u; i < OWO_RGB_LED_COUNT; i++) {
        double mod = 1.0;
        if (config->mode == OWO_RGB_MODE_BREATHE) {
            mod = 0.35 + 0.65 * (0.5 * (1.0 + sin(phase)));
        } else if (config->mode == OWO_RGB_MODE_PULSE) {
            double led_phase = phase + ((double)i * (2.0 * M_PI / (double)OWO_RGB_LED_COUNT));
            mod = 0.25 + 0.75 * (0.5 * (1.0 + sin(led_phase)));
        }
        double factor = global_scale * mod;
        frame_out->leds[i].r = (uint8_t)lround((double)base.r * factor);
        frame_out->leds[i].g = (uint8_t)lround((double)base.g * factor);
        frame_out->leds[i].b = (uint8_t)lround((double)base.b * factor);
    }

    return owo_rgb_apply_current_cap(
        frame_out->leds,
        OWO_RGB_LED_COUNT,
        config->cap_ma,
        &frame_out->estimated_ma,
        &frame_out->was_clamped);
}

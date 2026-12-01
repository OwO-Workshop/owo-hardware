#ifndef OWO_RGB_BUDGET_H
#define OWO_RGB_BUDGET_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/** OwO Terminal V3 has 6x reverse-mount SK6812MINI-E LEDs aligned to Z = 4.5-6.7 mm Diffuser Rim. */
#define OWO_RGB_LED_COUNT 6u

/** Per-LED quiescent current in mA (SK6812MINI-E datasheet ~1 mA). */
#define OWO_RGB_LED_IDLE_MA 1u

/** Per-channel full-scale current in mA at PWM=255 (20 mA * 3 channels = 60 mA/LED uncapped). */
#define OWO_RGB_CHANNEL_MAX_MA 20u

/** Default software current cap in mA (ADR-0006: <=150-200 mA). */
#ifdef CONFIG_OWO_RGB_DEFAULT_CAP_MA_CFG
#define OWO_RGB_DEFAULT_CAP_MA ((uint16_t)CONFIG_OWO_RGB_DEFAULT_CAP_MA_CFG)
#else
#define OWO_RGB_DEFAULT_CAP_MA 180u
#endif

/** Minimum configurable RGB cap in mA. */
#define OWO_RGB_MIN_CAP_MA 50u

/** Hard absolute maximum RGB cap in mA (ADR-0006 hardware safety ceiling). */
#define OWO_RGB_HARD_MAX_CAP_MA 200u

_Static_assert(
    OWO_RGB_DEFAULT_CAP_MA >= OWO_RGB_MIN_CAP_MA && OWO_RGB_DEFAULT_CAP_MA <= OWO_RGB_HARD_MAX_CAP_MA,
    "OWO_RGB_DEFAULT_CAP_MA must stay inside [50, 200] mA (ADR-0006)");

typedef enum {
    OWO_RGB_MODE_FOLLOW_AVATAR = 0,
    OWO_RGB_MODE_BREATHE = 1,
    OWO_RGB_MODE_PULSE = 2,
    OWO_RGB_MODE_SOLID = 3,
    OWO_RGB_MODE_PAD_SYNC = 4,
    OWO_RGB_MODE_UWU_MATCH = 5,
    OWO_RGB_MODE_OFF = 6,
} owo_rgb_mode_t;

typedef struct {
    uint8_t r;
    uint8_t g;
    uint8_t b;
} owo_rgb_color_t;

typedef struct {
    owo_rgb_mode_t mode;
    owo_rgb_color_t color;
    uint8_t brightness_percent; /* 0..100 */
    uint8_t speed_percent;      /* 0..100 */
    uint16_t cap_ma;            /* OWO_RGB_MIN_CAP_MA..OWO_RGB_HARD_MAX_CAP_MA */
} owo_rgb_config_t;

typedef struct {
    owo_rgb_color_t leds[OWO_RGB_LED_COUNT];
    uint16_t estimated_ma;
    bool was_clamped;
} owo_rgb_frame_t;

/** Converts an RGB mode enum to its Wire Protocol string name. */
const char *owo_rgb_mode_to_string(owo_rgb_mode_t mode);

/** Parses a Wire Protocol RGB mode string into `*mode_out`. */
owo_error_t owo_rgb_mode_from_string(const char *name, owo_rgb_mode_t *mode_out);

/** Parses "#RRGGBB" into `*color_out`; rejects malformed hex strings with OWO_ERR_INVALID_ARG. */
owo_error_t owo_rgb_parse_hex_color(const char *hex_str, owo_rgb_color_t *color_out);

/** Formats an RGB color as "#RRGGBB" into `out` (requires at least 8 bytes). */
owo_error_t owo_rgb_format_hex_color(owo_rgb_color_t color, char *out, size_t out_capacity);

/** Estimates worst-case current draw (mA, rounded up) for `led_count` SK6812MINI-E LEDs. */
uint16_t owo_rgb_estimate_ma(const owo_rgb_color_t *leds, size_t led_count);

/**
 * Uniformly scales `leds` in-place so `owo_rgb_estimate_ma(leds, led_count) <= effective_cap_ma`,
 * where `effective_cap_ma` is clamped to `OWO_RGB_HARD_MAX_CAP_MA`.
 * Preserves hue ratios across R/G/B channels.
 */
owo_error_t owo_rgb_apply_current_cap(
    owo_rgb_color_t *leds,
    size_t led_count,
    uint16_t cap_ma,
    uint16_t *estimated_ma_out,
    bool *was_clamped_out);

/**
 * Renders one 6-LED frame for `config` at `time_ms` (using `avatar_accent` when mode is
 * `follow_avatar`) and enforces the hard current cap.
 */
owo_error_t owo_rgb_render_frame(
    const owo_rgb_config_t *config,
    owo_rgb_color_t avatar_accent,
    uint32_t time_ms,
    owo_rgb_frame_t *frame_out);

#ifdef __cplusplus
}
#endif

#endif /* OWO_RGB_BUDGET_H */

#ifndef OWO_PAD_RGB_BUDGET_H
#define OWO_PAD_RGB_BUDGET_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_pad_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/** OwO Pad has 7x dual-side SK6812MINI-E LEDs: 3 per-key (+Z) + 4 underglow (-Z). */
#define OWO_PAD_RGB_PER_KEY_LED_COUNT 3u
#define OWO_PAD_RGB_UNDERGLOW_LED_COUNT 4u
#define OWO_PAD_RGB_LED_COUNT (OWO_PAD_RGB_PER_KEY_LED_COUNT + OWO_PAD_RGB_UNDERGLOW_LED_COUNT)
#define OWO_PAD_RGB_CHANNELS_PER_LED 3u

/**
 * Current units are tenths of a milliamp (100 uA) to enforce exact integer comparisons
 * without floating-point rounding drift (PROG-057).
 *
 * SK6812MINI-E datasheet worst-case budget:
 *   - Quiescent idle draw: 1.0 mA per LED (10 tenths mA)
 *   - Per-channel full-scale PWM=255 draw: 20.0 mA (200 tenths mA -> 60.0 mA full white/LED)
 */
#define OWO_PAD_RGB_LED_IDLE_TENTHS_MA 10u
#define OWO_PAD_RGB_CHANNEL_MAX_TENTHS_MA 200u
#define OWO_PAD_RGB_CHANNEL_FULL_SCALE 255u

/** Hard absolute firmware current cap per ADR-0011: 148.2 mA = 1482 tenths of mA. */
#define OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA 1482u

/**
 * Compile-time QMK maximum brightness value (0..255) guaranteeing <= 148.2 mA even when
 * all 7 LEDs drive full white (255,255,255) including 7.0 mA quiescent draw:
 *   7 * 1.0 mA + 7 * 60.0 mA * (85 / 255) = 7.0 + 140.0 = 147.0 mA <= 148.2 mA.
 */
#define OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS 85u

_Static_assert(OWO_PAD_RGB_LED_COUNT == 7u, "OwO Pad must have exactly 7 SK6812MINI-E LEDs");
_Static_assert(
    (OWO_PAD_RGB_LED_COUNT * OWO_PAD_RGB_LED_IDLE_TENTHS_MA) +
        ((OWO_PAD_RGB_LED_COUNT * OWO_PAD_RGB_CHANNELS_PER_LED *
              OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS * OWO_PAD_RGB_CHANNEL_MAX_TENTHS_MA +
          (OWO_PAD_RGB_CHANNEL_FULL_SCALE - 1u)) /
         OWO_PAD_RGB_CHANNEL_FULL_SCALE) <= OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA,
    "OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS must stay strictly <= 148.2 mA including idle draw");

typedef enum {
    OWO_PAD_RGB_ZONE_PER_KEY = 0,
    OWO_PAD_RGB_ZONE_UNDERGLOW = 1,
} owo_pad_rgb_zone_t;

typedef struct {
    uint8_t red;
    uint8_t green;
    uint8_t blue;
} owo_pad_rgb_color_t;

typedef struct {
    bool enabled;
    owo_pad_rgb_color_t color;
    uint8_t brightness; /* 0..255 */
} owo_pad_rgb_zone_setting_t;

typedef struct {
    owo_pad_rgb_zone_setting_t per_key;
    owo_pad_rgb_zone_setting_t underglow;
    uint16_t requested_cap_tenths_ma; /* Clamped to OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA */
} owo_pad_rgb_zone_config_t;

typedef struct {
    owo_pad_rgb_color_t leds[OWO_PAD_RGB_LED_COUNT];
    uint16_t estimated_tenths_ma;
    bool was_clamped;
} owo_pad_rgb_frame_t;

/** Returns the hardware zone for `led_index` (0..2 = per-key, 3..6 = underglow). */
owo_pad_error_t owo_pad_rgb_led_zone(size_t led_index, owo_pad_rgb_zone_t *zone_out);

/**
 * Estimates worst-case total current draw in tenths of a milliamp (100 uA, rounded up)
 * for `led_count` SK6812MINI-E LEDs, including per-LED quiescent draw.
 */
owo_pad_error_t owo_pad_rgb_estimate_tenths_ma(
    const owo_pad_rgb_color_t *leds,
    size_t led_count,
    uint16_t *estimated_tenths_ma_out);

/**
 * Uniformly scales `leds` in-place so total draw never exceeds
 * `min(requested_cap_tenths_ma, OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA)` (148.2 mA).
 * Preserves per-LED hue ratios and never overflows.
 */
owo_pad_error_t owo_pad_rgb_apply_current_cap(
    owo_pad_rgb_color_t *leds,
    size_t led_count,
    uint16_t requested_cap_tenths_ma,
    uint16_t *estimated_tenths_ma_out,
    bool *was_clamped_out);

/**
 * Renders a complete 7-LED OwO Pad frame from separate per-key (indices 0..2) and
 * coplanar underglow (indices 3..6) zone settings, enforcing the hard <= 148.2 mA cap.
 */
owo_pad_error_t owo_pad_rgb_render_zones(
    const owo_pad_rgb_zone_config_t *config,
    owo_pad_rgb_frame_t *frame_out);

/**
 * Converts standard QMK/Vial 8-bit HSV (hue 0..255, sat 0..255, val 0..255) to RGB
 * for coplanar Terminal <-> Pad RGB sync without floating-point arithmetic.
 */
owo_pad_error_t owo_pad_rgb_from_hsv(
    uint8_t hue,
    uint8_t saturation,
    uint8_t value,
    owo_pad_rgb_color_t *color_out);

#ifdef __cplusplus
}
#endif

#endif /* OWO_PAD_RGB_BUDGET_H */

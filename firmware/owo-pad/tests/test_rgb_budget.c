#include "test_framework.h"
#include "owo_pad_rgb_budget.h"

static bool test_seven_full_white_leds_strictly_clamped_at_or_below_148_2_ma(void) {
    owo_pad_rgb_color_t leds[OWO_PAD_RGB_LED_COUNT];
    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        leds[i].red = 255u;
        leds[i].green = 255u;
        leds[i].blue = 255u;
    }

    /* Uncapped: 7 * 1.0 mA idle + 7 * 60.0 mA active = 427.0 mA (4270 tenths mA). */
    uint16_t raw_tenths_ma = 0u;
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_estimate_tenths_ma(leds, OWO_PAD_RGB_LED_COUNT, &raw_tenths_ma));
    OWO_PAD_ASSERT_EQ_INT(4270, raw_tenths_ma);

    /* Requesting 148.2 mA cap must clamp strictly <= 148.2 mA (1482 tenths mA) with preserved white hue. */
    uint16_t clamped_tenths_ma = 0u;
    bool was_clamped = false;
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_apply_current_cap(
            leds,
            OWO_PAD_RGB_LED_COUNT,
            OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA,
            &clamped_tenths_ma,
            &was_clamped));
    OWO_PAD_ASSERT(was_clamped);
    OWO_PAD_ASSERT(clamped_tenths_ma <= 1482u);
    /* Exact worked value: floor(1412*255/200)=1800 -> floor(255*1800/5355)=85 -> 70 + 1400 = 1470 (147.0 mA). */
    OWO_PAD_ASSERT_EQ_INT(1470, clamped_tenths_ma);
    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        OWO_PAD_ASSERT_EQ_INT(85, leds[i].red);
        OWO_PAD_ASSERT_EQ_INT(85, leds[i].green);
        OWO_PAD_ASSERT_EQ_INT(85, leds[i].blue);
    }

    /* Boundary on both sides (PROG-020): 1483 and 5000 tenths mA must both clamp to <= 1482. */
    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        leds[i].red = 255u;
        leds[i].green = 255u;
        leds[i].blue = 255u;
    }
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_apply_current_cap(leds, OWO_PAD_RGB_LED_COUNT, 1483u, &clamped_tenths_ma, &was_clamped));
    OWO_PAD_ASSERT(was_clamped);
    OWO_PAD_ASSERT_EQ_INT(1470, clamped_tenths_ma);

    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        leds[i].red = 255u;
        leds[i].green = 255u;
        leds[i].blue = 255u;
    }
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_apply_current_cap(leds, OWO_PAD_RGB_LED_COUNT, 5000u, &clamped_tenths_ma, &was_clamped));
    OWO_PAD_ASSERT(was_clamped);
    OWO_PAD_ASSERT_EQ_INT(1470, clamped_tenths_ma);
    OWO_PAD_ASSERT(clamped_tenths_ma <= OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA);

    /* Exact boundary check: 147.0 mA frame under 148.2 mA cap is NOT clamped; under 146.9 mA cap IS clamped. */
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_apply_current_cap(leds, OWO_PAD_RGB_LED_COUNT, 1482u, &clamped_tenths_ma, &was_clamped));
    OWO_PAD_ASSERT(!was_clamped);
    OWO_PAD_ASSERT_EQ_INT(1470, clamped_tenths_ma);

    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_apply_current_cap(leds, OWO_PAD_RGB_LED_COUNT, 1469u, &clamped_tenths_ma, &was_clamped));
    OWO_PAD_ASSERT(was_clamped);
    OWO_PAD_ASSERT(clamped_tenths_ma <= 1469u);
    return true;
}

static bool test_rgb_zones_per_key_vs_underglow_and_low_power_passthrough(void) {
    owo_pad_rgb_zone_t zone = OWO_PAD_RGB_ZONE_PER_KEY;
    for (size_t i = 0u; i < 3u; i++) {
        OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_led_zone(i, &zone));
        OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_ZONE_PER_KEY, zone);
    }
    for (size_t i = 3u; i < 7u; i++) {
        OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_led_zone(i, &zone));
        OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_ZONE_UNDERGLOW, zone);
    }
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_OUT_OF_BOUNDS, owo_pad_rgb_led_zone(7u, &zone));

    /* Independent zone colors at moderate brightness should NOT clamp and should isolate zones. */
    owo_pad_rgb_zone_config_t cfg = {
        .per_key =
            {
                .enabled = true,
                .color = {0u, 200u, 100u},
                .brightness = 64u,
            },
        .underglow =
            {
                .enabled = true,
                .color = {255u, 64u, 0u},
                .brightness = 64u,
            },
        .requested_cap_tenths_ma = OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA,
    };
    owo_pad_rgb_frame_t frame;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_render_zones(&cfg, &frame));
    OWO_PAD_ASSERT(!frame.was_clamped);
    OWO_PAD_ASSERT(frame.estimated_tenths_ma <= 1482u);
    OWO_PAD_ASSERT_EQ_INT(0, frame.leds[0].red);
    OWO_PAD_ASSERT(frame.leds[0].green > 0u);
    OWO_PAD_ASSERT(frame.leds[3].red > 0u);
    OWO_PAD_ASSERT_EQ_INT(0, frame.leds[3].blue);

    /* Disabled per-key zone drives indices 0..2 to black while underglow stays lit and <= 148.2 mA. */
    cfg.per_key.enabled = false;
    cfg.underglow.color = (owo_pad_rgb_color_t){255u, 255u, 255u};
    cfg.underglow.brightness = 255u;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_render_zones(&cfg, &frame));
    OWO_PAD_ASSERT(frame.was_clamped);
    OWO_PAD_ASSERT(frame.estimated_tenths_ma <= 1482u);
    OWO_PAD_ASSERT_EQ_INT(0, frame.leds[0].red);
    OWO_PAD_ASSERT_EQ_INT(0, frame.leds[1].green);
    OWO_PAD_ASSERT_EQ_INT(0, frame.leds[2].blue);
    OWO_PAD_ASSERT(frame.leds[3].red > 85u);
    return true;
}

static bool test_rgb_hsv_all_six_sectors_and_error_handling(void) {
    owo_pad_rgb_color_t color;

    /* Sector 0 (hue=0): pure red (255, 0, 0). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_from_hsv(0u, 255u, 255u, &color));
    OWO_PAD_ASSERT_EQ_INT(255, color.red);
    OWO_PAD_ASSERT_EQ_INT(0, color.green);
    OWO_PAD_ASSERT_EQ_INT(0, color.blue);

    /* Sector 1 (hue=43): exact yellow (255, 255, 0) with zero off-by-one. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_from_hsv(43u, 255u, 255u, &color));
    OWO_PAD_ASSERT_EQ_INT(255, color.red);
    OWO_PAD_ASSERT_EQ_INT(255, color.green);
    OWO_PAD_ASSERT_EQ_INT(0, color.blue);

    /* Sector 2 (hue=86): pure green (0, 255, 0). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_from_hsv(86u, 255u, 255u, &color));
    OWO_PAD_ASSERT_EQ_INT(0, color.red);
    OWO_PAD_ASSERT_EQ_INT(255, color.green);
    OWO_PAD_ASSERT_EQ_INT(0, color.blue);

    /* Sector 3 (hue=129): exact cyan (0, 255, 255). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_from_hsv(129u, 255u, 255u, &color));
    OWO_PAD_ASSERT_EQ_INT(0, color.red);
    OWO_PAD_ASSERT_EQ_INT(255, color.green);
    OWO_PAD_ASSERT_EQ_INT(255, color.blue);

    /* Sector 4 (hue=172): pure blue (0, 0, 255). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_from_hsv(172u, 255u, 255u, &color));
    OWO_PAD_ASSERT_EQ_INT(0, color.red);
    OWO_PAD_ASSERT_EQ_INT(0, color.green);
    OWO_PAD_ASSERT_EQ_INT(255, color.blue);

    /* Sector 5 (hue=215): exact magenta (255, 0, 255). */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_from_hsv(215u, 255u, 255u, &color));
    OWO_PAD_ASSERT_EQ_INT(255, color.red);
    OWO_PAD_ASSERT_EQ_INT(0, color.green);
    OWO_PAD_ASSERT_EQ_INT(255, color.blue);

    /* Sat=0 -> grayscale equal to value. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_from_hsv(120u, 0u, 180u, &color));
    OWO_PAD_ASSERT_EQ_INT(180, color.red);
    OWO_PAD_ASSERT_EQ_INT(180, color.green);
    OWO_PAD_ASSERT_EQ_INT(180, color.blue);

    /* NULL / zero-length / overflow / cap-below-idle edge cases. */
    uint16_t est = 0u;
    bool clamped = false;
    owo_pad_rgb_color_t single[1] = {{255u, 255u, 255u}};
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_estimate_tenths_ma(NULL, 7u, &est));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_estimate_tenths_ma(single, 0u, &est));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_estimate_tenths_ma(single, 1u, NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_ARITHMETIC_OVERFLOW, owo_pad_rgb_estimate_tenths_ma(single, 1025u, &est));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_ARITHMETIC_OVERFLOW, owo_pad_rgb_apply_current_cap(single, 1025u, 1482u, &est, &clamped));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_apply_current_cap(NULL, 7u, 1482u, &est, &clamped));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_apply_current_cap(single, 0u, 1482u, &est, &clamped));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_render_zones(NULL, NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_from_hsv(0u, 0u, 0u, NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_led_zone(0u, NULL));

    /* Cap <= idle current (e.g. 5 tenths mA for 1 LED with 10 tenths mA idle) zeros channels cleanly. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_apply_current_cap(single, 1u, 5u, &est, &clamped));
    OWO_PAD_ASSERT(clamped);
    OWO_PAD_ASSERT_EQ_INT(0, single[0].red);
    OWO_PAD_ASSERT_EQ_INT(0, single[0].green);
    OWO_PAD_ASSERT_EQ_INT(0, single[0].blue);
    OWO_PAD_ASSERT_EQ_INT(10, est);
    return true;
}

void run_rgb_budget_tests(void) {
    OWO_PAD_RUN_TEST(test_seven_full_white_leds_strictly_clamped_at_or_below_148_2_ma);
    OWO_PAD_RUN_TEST(test_rgb_zones_per_key_vs_underglow_and_low_power_passthrough);
    OWO_PAD_RUN_TEST(test_rgb_hsv_all_six_sectors_and_error_handling);
}

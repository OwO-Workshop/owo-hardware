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

static bool test_uniform_brightness_clamp_boundaries_and_passthrough(void) {
    uint8_t safe_brightness = 0u;
    bool was_clamped = true;

    /* Zero brightness passes through cleanly without clamping. */
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_clamp_uniform_brightness(0u, &safe_brightness, &was_clamped));
    OWO_PAD_ASSERT_EQ_INT(0, safe_brightness);
    OWO_PAD_ASSERT(!was_clamped);

    /* Exact boundary on both sides (PROG-020): 85 passes untouched; 86 clamps to 85. */
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_clamp_uniform_brightness(85u, &safe_brightness, &was_clamped));
    OWO_PAD_ASSERT_EQ_INT(85, safe_brightness);
    OWO_PAD_ASSERT(!was_clamped);

    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_clamp_uniform_brightness(86u, &safe_brightness, &was_clamped));
    OWO_PAD_ASSERT_EQ_INT(85, safe_brightness);
    OWO_PAD_ASSERT(was_clamped);

    /* Max 255 clamps to 85 and allows optional NULL was_clamped_out. */
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_clamp_uniform_brightness(255u, &safe_brightness, NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, safe_brightness);

    /* NULL safe_brightness_out rejected cleanly. */
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_ERR_INVALID_ARGUMENT,
        owo_pad_rgb_clamp_uniform_brightness(100u, NULL, &was_clamped));
    return true;
}

static bool test_rgb_budget_error_handling_and_cap_below_idle(void) {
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
    OWO_PAD_RUN_TEST(test_uniform_brightness_clamp_boundaries_and_passthrough);
    OWO_PAD_RUN_TEST(test_rgb_budget_error_handling_and_cap_below_idle);
}

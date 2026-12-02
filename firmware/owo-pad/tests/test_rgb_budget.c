#include "test_framework.h"
#include "owo_pad_rgb_budget.h"

static bool test_seven_full_white_leds_strictly_clamped_at_or_below_148_2_ma(void) {
    owo_pad_rgb_color_t leds[OWO_PAD_RGB_LED_COUNT];
    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        leds[i].red = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
        leds[i].green = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
        leds[i].blue = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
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
    OWO_PAD_ASSERT(clamped_tenths_ma <= OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA);
    /* Exact worked value: floor(1412*255/200)=1800 -> floor(255*1800/5355)=85 -> 70 + 1400 = 1470 (147.0 mA). */
    OWO_PAD_ASSERT_EQ_INT(1470, clamped_tenths_ma);
    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, leds[i].red);
        OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, leds[i].green);
        OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, leds[i].blue);
    }

    /* Boundary on both sides (PROG-020): 1483 and 5000 tenths mA must both clamp to <= 1482. */
    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        leds[i].red = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
        leds[i].green = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
        leds[i].blue = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
    }
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_apply_current_cap(
            leds,
            OWO_PAD_RGB_LED_COUNT,
            (uint16_t)(OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA + 1u),
            &clamped_tenths_ma,
            &was_clamped));
    OWO_PAD_ASSERT(was_clamped);
    OWO_PAD_ASSERT_EQ_INT(1470, clamped_tenths_ma);

    for (size_t i = 0u; i < OWO_PAD_RGB_LED_COUNT; i++) {
        leds[i].red = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
        leds[i].green = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
        leds[i].blue = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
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
        owo_pad_rgb_apply_current_cap(
            leds,
            OWO_PAD_RGB_LED_COUNT,
            OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA,
            &clamped_tenths_ma,
            &was_clamped));
    OWO_PAD_ASSERT(!was_clamped);
    OWO_PAD_ASSERT_EQ_INT(1470, clamped_tenths_ma);

    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_apply_current_cap(leds, OWO_PAD_RGB_LED_COUNT, 1469u, &clamped_tenths_ma, &was_clamped));
    OWO_PAD_ASSERT(was_clamped);
    OWO_PAD_ASSERT(clamped_tenths_ma <= 1469u);
    return true;
}

static bool test_non_uniform_seven_led_colors_preserve_hue_ratios_under_cap(void) {
    /* Per-key (0..2) cyan-green vs underglow (3..6) amber-red at full scale -> clamps <= 148.2 mA. */
    owo_pad_rgb_color_t leds[OWO_PAD_RGB_LED_COUNT] = {
        {0u, 200u, 100u},
        {0u, 200u, 100u},
        {0u, 200u, 100u},
        {255u, 128u, 0u},
        {255u, 128u, 0u},
        {255u, 128u, 0u},
        {255u, 128u, 0u},
    };
    uint16_t estimated_tenths_ma = 0u;
    bool was_clamped = false;

    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_apply_current_cap(
            leds,
            OWO_PAD_RGB_LED_COUNT,
            OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA,
            &estimated_tenths_ma,
            &was_clamped));
    OWO_PAD_ASSERT(was_clamped);
    OWO_PAD_ASSERT(estimated_tenths_ma <= OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA);
    /* Zero channels stay zero and dominant channels remain roughly 2:1 over secondary channels. */
    OWO_PAD_ASSERT_EQ_INT(0, leds[0].red);
    OWO_PAD_ASSERT(leds[0].green > leds[0].blue);
    OWO_PAD_ASSERT_EQ_INT(0, leds[3].blue);
    OWO_PAD_ASSERT(leds[3].red > leds[3].green);
    return true;
}

static bool test_uniform_brightness_clamp_full_domain_sweep_and_errors(void) {
    uint8_t safe_brightness = 0u;
    bool was_clamped = false;

    /* Sweep every possible uint8_t (0..255): 0..85 pass through, 86..255 clamp strictly to 85. */
    for (uint32_t requested = 0u; requested <= OWO_PAD_RGB_CHANNEL_FULL_SCALE; requested++) {
        uint8_t requested_u8 = (uint8_t)requested;
        OWO_PAD_ASSERT_EQ_INT(
            OWO_PAD_OK,
            owo_pad_rgb_clamp_uniform_brightness(requested_u8, &safe_brightness, &was_clamped));
        if (requested <= OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS) {
            OWO_PAD_ASSERT_EQ_INT(requested, safe_brightness);
            OWO_PAD_ASSERT(!was_clamped);
        } else {
            OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, safe_brightness);
            OWO_PAD_ASSERT(was_clamped);
        }
    }

    /* Optional NULL was_clamped_out succeeds cleanly. */
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_OK,
        owo_pad_rgb_clamp_uniform_brightness(OWO_PAD_RGB_CHANNEL_FULL_SCALE, &safe_brightness, NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_QMK_SAFE_MAX_BRIGHTNESS, safe_brightness);

    /* NULL safe_brightness_out rejected without mutating was_clamped (PROG-019 / PROG-064). */
    was_clamped = true;
    OWO_PAD_ASSERT_EQ_INT(
        OWO_PAD_ERR_INVALID_ARGUMENT,
        owo_pad_rgb_clamp_uniform_brightness(100u, NULL, &was_clamped));
    OWO_PAD_ASSERT(was_clamped);
    return true;
}

static bool test_rgb_budget_error_handling_and_boundaries(void) {
    uint16_t estimated_tenths_ma = 0u;
    bool clamped = false;
    owo_pad_rgb_color_t single[1] = {
        {OWO_PAD_RGB_CHANNEL_FULL_SCALE, OWO_PAD_RGB_CHANNEL_FULL_SCALE, OWO_PAD_RGB_CHANNEL_FULL_SCALE},
    };

    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_estimate_tenths_ma(NULL, OWO_PAD_RGB_LED_COUNT, &estimated_tenths_ma));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_estimate_tenths_ma(single, 0u, &estimated_tenths_ma));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_estimate_tenths_ma(single, 1u, NULL));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_ARITHMETIC_OVERFLOW, owo_pad_rgb_estimate_tenths_ma(single, 1025u, &estimated_tenths_ma));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_ARITHMETIC_OVERFLOW, owo_pad_rgb_apply_current_cap(single, 1025u, OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA, &estimated_tenths_ma, &clamped));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_apply_current_cap(NULL, OWO_PAD_RGB_LED_COUNT, OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA, &estimated_tenths_ma, &clamped));
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_INVALID_ARGUMENT, owo_pad_rgb_apply_current_cap(single, 0u, OWO_PAD_RGB_HARD_MAX_CAP_TENTHS_MA, &estimated_tenths_ma, &clamped));

    /* UINT16_MAX boundary (PROG-020): 107 full-white LEDs = 65270 (OK); 108 = 65880 (OVERFLOW). */
    owo_pad_rgb_color_t large_batch[108];
    for (size_t i = 0u; i < 108u; i++) {
        large_batch[i].red = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
        large_batch[i].green = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
        large_batch[i].blue = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
    }
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_estimate_tenths_ma(large_batch, 107u, &estimated_tenths_ma));
    OWO_PAD_ASSERT_EQ_INT(65270, estimated_tenths_ma);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_ERR_ARITHMETIC_OVERFLOW, owo_pad_rgb_estimate_tenths_ma(large_batch, 108u, &estimated_tenths_ma));

    /* Exact cap == idle current (10 tenths mA for 1 LED) zeros channels cleanly. */
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_apply_current_cap(single, 1u, OWO_PAD_RGB_LED_IDLE_TENTHS_MA, &estimated_tenths_ma, &clamped));
    OWO_PAD_ASSERT(clamped);
    OWO_PAD_ASSERT_EQ_INT(0, single[0].red);
    OWO_PAD_ASSERT_EQ_INT(0, single[0].green);
    OWO_PAD_ASSERT_EQ_INT(0, single[0].blue);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_LED_IDLE_TENTHS_MA, estimated_tenths_ma);

    /* Cap < idle current (5 tenths mA for 1 LED) also zeros channels cleanly. */
    single[0].red = OWO_PAD_RGB_CHANNEL_FULL_SCALE;
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_OK, owo_pad_rgb_apply_current_cap(single, 1u, 5u, &estimated_tenths_ma, &clamped));
    OWO_PAD_ASSERT(clamped);
    OWO_PAD_ASSERT_EQ_INT(0, single[0].red);
    OWO_PAD_ASSERT_EQ_INT(OWO_PAD_RGB_LED_IDLE_TENTHS_MA, estimated_tenths_ma);
    return true;
}

void run_rgb_budget_tests(void) {
    OWO_PAD_RUN_TEST(test_seven_full_white_leds_strictly_clamped_at_or_below_148_2_ma);
    OWO_PAD_RUN_TEST(test_non_uniform_seven_led_colors_preserve_hue_ratios_under_cap);
    OWO_PAD_RUN_TEST(test_uniform_brightness_clamp_full_domain_sweep_and_errors);
    OWO_PAD_RUN_TEST(test_rgb_budget_error_handling_and_boundaries);
}

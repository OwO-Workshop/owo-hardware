#include "test_framework.h"
#include "owo_rgb_budget.h"

static bool test_full_white_clamped_to_180ma_and_200ma_hard_cap(void) {
    owo_rgb_color_t leds[OWO_RGB_LED_COUNT];
    for (size_t i = 0; i < OWO_RGB_LED_COUNT; i++) {
        leds[i].r = 255u;
        leds[i].g = 255u;
        leds[i].b = 255u;
    }

    /* Uncapped 6x full white = 6 * (1 + 60) = 366 mA. */
    uint16_t raw_ma = owo_rgb_estimate_ma(leds, OWO_RGB_LED_COUNT);
    OWO_ASSERT(raw_ma > 350u);

    /* Apply default 180 mA cap -> strictly <= 180 mA and flagged clamped. */
    uint16_t est_ma = 0;
    bool clamped = false;
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_rgb_apply_current_cap(leds, OWO_RGB_LED_COUNT, OWO_RGB_DEFAULT_CAP_MA, &est_ma, &clamped));
    OWO_ASSERT(clamped);
    OWO_ASSERT(est_ma <= OWO_RGB_DEFAULT_CAP_MA);
    OWO_ASSERT(est_ma >= 165u);
    /* Hue preserved: R == G == B on pure white. */
    OWO_ASSERT_EQ_INT(leds[0].r, leds[0].g);
    OWO_ASSERT_EQ_INT(leds[0].g, leds[0].b);

    /* Attempting to pass cap > 200 mA must still clamp to hard 200 mA ceiling (ADR-0006). */
    for (size_t i = 0; i < OWO_RGB_LED_COUNT; i++) {
        leds[i].r = 255u;
        leds[i].g = 255u;
        leds[i].b = 255u;
    }
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_rgb_apply_current_cap(leds, OWO_RGB_LED_COUNT, 500u, &est_ma, &clamped));
    OWO_ASSERT(clamped);
    OWO_ASSERT(est_ma <= OWO_RGB_HARD_MAX_CAP_MA);
    return true;
}

static bool test_rgb_render_modes_and_hex_parsing(void) {
    owo_rgb_color_t color;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rgb_parse_hex_color("#7C5CFF", &color));
    OWO_ASSERT_EQ_INT(0x7Cu, color.r);
    OWO_ASSERT_EQ_INT(0x5Cu, color.g);
    OWO_ASSERT_EQ_INT(0xFFu, color.b);

    char hex_out[8];
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rgb_format_hex_color(color, hex_out, sizeof(hex_out)));
    OWO_ASSERT_EQ_STR("#7C5CFF", hex_out);

    /* Reject malformed hex strings. */
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_rgb_parse_hex_color("7C5CFF", &color));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_rgb_parse_hex_color("#ZZZZZZ", &color));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_rgb_parse_hex_color("#1234", &color));

    /* OFF mode drives all LEDs to 0,0,0 (idle current only, <= 6 mA). */
    owo_rgb_config_t cfg = {
        .mode = OWO_RGB_MODE_OFF,
        .color = {255u, 255u, 255u},
        .brightness_percent = 100u,
        .speed_percent = 50u,
        .cap_ma = OWO_RGB_DEFAULT_CAP_MA,
    };
    owo_rgb_frame_t frame;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rgb_render_frame(&cfg, color, 1000u, &frame));
    OWO_ASSERT(!frame.was_clamped);
    OWO_ASSERT_EQ_INT(6u, frame.estimated_ma);
    OWO_ASSERT_EQ_INT(0u, frame.leds[0].r);

    /* SOLID full white 100% clamps cleanly <= 180 mA. */
    cfg.mode = OWO_RGB_MODE_SOLID;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rgb_render_frame(&cfg, color, 1000u, &frame));
    OWO_ASSERT(frame.was_clamped);
    OWO_ASSERT(frame.estimated_ma <= OWO_RGB_DEFAULT_CAP_MA);
    return true;
}

void run_rgb_budget_tests(void) {
    OWO_RUN_TEST(test_full_white_clamped_to_180ma_and_200ma_hard_cap);
    OWO_RUN_TEST(test_rgb_render_modes_and_hex_parsing);
}

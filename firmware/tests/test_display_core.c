#include "test_framework.h"
#include "owo_display_core.h"

static bool test_rm690b0_window_alignment_and_gram_y_offset(void) {
    owo_rm690b0_window_t win;

    owo_rect_t r = {.x = 3u, .y = 5u, .w = 10u, .h = 10u};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rm690b0_align_window(r, &win));
    OWO_ASSERT_EQ_INT(2u, win.col_start);
    OWO_ASSERT_EQ_INT(13u, win.col_end);
    OWO_ASSERT_EQ_INT(4u + OWO_RM690B0_GRAM_Y_OFFSET, win.row_start);
    OWO_ASSERT_EQ_INT(15u + OWO_RM690B0_GRAM_Y_OFFSET, win.row_end);

    owo_rect_t full = {.x = 0u, .y = 0u, .w = 600u, .h = 450u};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rm690b0_align_window(full, &win));
    OWO_ASSERT_EQ_INT(0u, win.col_start);
    OWO_ASSERT_EQ_INT(599u, win.col_end);
    OWO_ASSERT_EQ_INT(16u, win.row_start);
    OWO_ASSERT_EQ_INT(465u, win.row_end);

    owo_rect_t oob = {.x = 590u, .y = 0u, .w = 20u, .h = 10u};
    OWO_ASSERT_EQ_INT(OWO_ERR_BOUNDS, owo_rm690b0_align_window(oob, &win));

    owo_rect_t zero = {.x = 0u, .y = 0u, .w = 0u, .h = 10u};
    OWO_ASSERT_EQ_INT(OWO_ERR_BOUNDS, owo_rm690b0_align_window(zero, &win));
    return true;
}

static bool test_pixel_push_header_and_rle_decode(void) {
    uint8_t buf[20];
    memset(buf, 0, sizeof(buf));
    buf[1] = 10; buf[3] = 20; buf[5] = 2; buf[7] = 2;
    buf[8] = OWO_PIXEL_ENC_RGB565_RAW;
    buf[9] = 1;
    buf[11] = 8;

    owo_pixel_push_header_t hdr;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pixel_push_parse_header(buf, sizeof(buf), &hdr));
    OWO_ASSERT_EQ_INT(10u, hdr.x);
    OWO_ASSERT_EQ_INT(8u, hdr.data_len);

    buf[1] = 11;
    OWO_ASSERT_EQ_INT(OWO_ERR_BOUNDS, owo_pixel_push_parse_header(buf, sizeof(buf), &hdr));
    buf[1] = 10;

    /* Reserved QOI (2) explicitly rejected as unsupported in v1. */
    buf[8] = OWO_PIXEL_ENC_QOI;
    OWO_ASSERT_EQ_INT(OWO_ERR_UNSUPPORTED_FORMAT, owo_pixel_push_parse_header(buf, sizeof(buf), &hdr));
    buf[8] = OWO_PIXEL_ENC_RGB565_RAW;

    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_pixel_push_parse_header(buf, sizeof(buf) - 1u, &hdr));

    /* RGB565_RLE decode: 2x red (0xF800) + 2x blue (0x001F) = 4 pixels (8 bytes). */
    const uint8_t rle_ok[] = {2u, 0xF8u, 0x00u, 2u, 0x00u, 0x1Fu};
    uint8_t decoded[8];
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rgb565_rle_decode(rle_ok, sizeof(rle_ok), 4u, decoded, sizeof(decoded)));
    OWO_ASSERT_EQ_INT(0xF8u, decoded[0]);
    OWO_ASSERT_EQ_INT(0x1Fu, decoded[7]);

    /* Zero run rejected with OWO_ERR_FRAMING; excess pixels rejected with OWO_ERR_BOUNDS. */
    const uint8_t rle_zero[] = {0u, 0xF8u, 0x00u};
    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_rgb565_rle_decode(rle_zero, sizeof(rle_zero), 4u, decoded, sizeof(decoded)));
    OWO_ASSERT_EQ_INT(OWO_ERR_BOUNDS, owo_rgb565_rle_decode(rle_ok, sizeof(rle_ok), 3u, decoded, sizeof(decoded)));
    return true;
}

static bool test_avatar_sm_anim_expiry_and_status_card(void) {
    owo_avatar_sm_t sm;
    owo_avatar_sm_init(&sm, OWO_AVATAR_IDLE);
    OWO_ASSERT_EQ_INT(OWO_AVATAR_IDLE, sm.current_state);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_avatar_sm_set(&sm, OWO_AVATAR_HAPPY, "Done!", 500u, 1000u));
    OWO_ASSERT(!owo_avatar_sm_tick(&sm, 1499u));
    OWO_ASSERT_EQ_INT(OWO_AVATAR_HAPPY, sm.current_state);
    OWO_ASSERT(owo_avatar_sm_tick(&sm, 1500u));
    OWO_ASSERT_EQ_INT(OWO_AVATAR_IDLE, sm.current_state);

    /* One-shot anim expiry works even when target timestamp wraps to 0u. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_avatar_sm_play_anim(&sm, "sparkle_01", 100u, false, 0xFFFFFF9Cu));
    OWO_ASSERT(sm.anim_active && sm.anim_has_expiry);
    OWO_ASSERT_EQ_INT(0u, sm.anim_expires_ms);
    (void)owo_avatar_sm_tick(&sm, 0u);
    OWO_ASSERT(!sm.anim_active);

    OWO_ASSERT(!owo_asset_id_is_valid("../etc/passwd"));
    OWO_ASSERT(!owo_asset_id_is_valid(""));
    OWO_ASSERT(owo_asset_id_is_valid("sparkle_01-a"));

    owo_status_card_t card;
    owo_status_card_clear(&card);
    const char *lines[] = {"Step 1", "Step 2"};
    owo_rgb_color_t accent = {0x22, 0xC5, 0x5E};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_status_card_set(&card, "Build", lines, 2u, 75, accent, "make test"));
    OWO_ASSERT(card.active);
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_status_card_set(&card, "Bad", lines, 2u, 150, accent, NULL));
    OWO_ASSERT_EQ_STR("Build", card.title);
    return true;
}

static bool test_avatar_accent_colors_match_spec_tokens(void) {
    const struct {
        owo_avatar_state_t state;
        owo_rgb_color_t expected;
    } cases[] = {
        {OWO_AVATAR_IDLE, {0x7Cu, 0x5Cu, 0xFFu}},
        {OWO_AVATAR_THINKING, {0x39u, 0xC5u, 0xCFu}},
        {OWO_AVATAR_WORKING, {0xE3u, 0xB3u, 0x41u}},
        {OWO_AVATAR_HAPPY, {0x56u, 0xD3u, 0x64u}},
        {OWO_AVATAR_ALERT, {0xFFu, 0x6Au, 0x5Cu}},
        {OWO_AVATAR_SLEEPING, {0x28u, 0x2Au, 0x5Cu}},
    };

    for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        owo_rgb_color_t actual = owo_avatar_accent_color(cases[i].state);
        OWO_ASSERT_EQ_INT(cases[i].expected.r, actual.r);
        OWO_ASSERT_EQ_INT(cases[i].expected.g, actual.g);
        OWO_ASSERT_EQ_INT(cases[i].expected.b, actual.b);
    }

    owo_rgb_color_t fallback = owo_avatar_accent_color((owo_avatar_state_t)99);
    OWO_ASSERT_EQ_INT(0x7Cu, fallback.r);
    OWO_ASSERT_EQ_INT(0x5Cu, fallback.g);
    OWO_ASSERT_EQ_INT(0xFFu, fallback.b);
    return true;
}

void run_display_core_tests(void) {
    OWO_RUN_TEST(test_rm690b0_window_alignment_and_gram_y_offset);
    OWO_RUN_TEST(test_pixel_push_header_and_rle_decode);
    OWO_RUN_TEST(test_avatar_sm_anim_expiry_and_status_card);
    OWO_RUN_TEST(test_avatar_accent_colors_match_spec_tokens);
}

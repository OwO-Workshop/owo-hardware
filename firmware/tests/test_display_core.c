#include "test_framework.h"
#include "owo_display_core.h"

static bool test_rm690b0_window_alignment_and_gram_y_offset(void) {
    owo_rm690b0_window_t win;

    /* Odd start/end gets rounded down to even start, up to odd end, plus +16 GRAM Y-offset. */
    owo_rect_t r = {.x = 3u, .y = 5u, .w = 10u, .h = 10u};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rm690b0_align_window(r, &win));
    OWO_ASSERT_EQ_INT(2u, win.col_start);
    OWO_ASSERT_EQ_INT(13u, win.col_end);
    OWO_ASSERT_EQ_INT(4u + OWO_RM690B0_GRAM_Y_OFFSET, win.row_start);
    OWO_ASSERT_EQ_INT(15u + OWO_RM690B0_GRAM_Y_OFFSET, win.row_end);

    /* Full screen 600x450 maps to 0..599, 16..465. */
    owo_rect_t full = {.x = 0u, .y = 0u, .w = 600u, .h = 450u};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rm690b0_align_window(full, &win));
    OWO_ASSERT_EQ_INT(0u, win.col_start);
    OWO_ASSERT_EQ_INT(599u, win.col_end);
    OWO_ASSERT_EQ_INT(16u, win.row_start);
    OWO_ASSERT_EQ_INT(465u, win.row_end);

    /* Out-of-bounds or zero-size rejected with OWO_ERR_BOUNDS. */
    owo_rect_t oob = {.x = 590u, .y = 0u, .w = 20u, .h = 10u};
    OWO_ASSERT_EQ_INT(OWO_ERR_BOUNDS, owo_rm690b0_align_window(oob, &win));

    owo_rect_t zero = {.x = 0u, .y = 0u, .w = 0u, .h = 10u};
    OWO_ASSERT_EQ_INT(OWO_ERR_BOUNDS, owo_rm690b0_align_window(zero, &win));
    return true;
}

static bool test_pixel_push_header_bounds_and_alignment(void) {
    /* Valid 2x2 RGB565_RAW (8 bytes pixel data) -> 20 bytes total payload. */
    uint8_t buf[20];
    memset(buf, 0, sizeof(buf));
    /* x=10, y=20, w=2, h=2, encoding=0, flags=1, data_len=8 */
    buf[1] = 10;
    buf[3] = 20;
    buf[5] = 2;
    buf[7] = 2;
    buf[8] = OWO_PIXEL_ENC_RGB565_RAW;
    buf[9] = 1;
    buf[11] = 8;

    owo_pixel_push_header_t hdr;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pixel_push_parse_header(buf, sizeof(buf), &hdr));
    OWO_ASSERT_EQ_INT(10u, hdr.x);
    OWO_ASSERT_EQ_INT(20u, hdr.y);
    OWO_ASSERT_EQ_INT(2u, hdr.w);
    OWO_ASSERT_EQ_INT(2u, hdr.h);
    OWO_ASSERT_EQ_INT(8u, hdr.data_len);

    /* Odd x coordinate rejected with OWO_ERR_BOUNDS. */
    buf[1] = 11;
    OWO_ASSERT_EQ_INT(OWO_ERR_BOUNDS, owo_pixel_push_parse_header(buf, sizeof(buf), &hdr));
    buf[1] = 10;

    /* Unsupported encoding rejected with OWO_ERR_UNSUPPORTED_FORMAT. */
    buf[8] = 9;
    OWO_ASSERT_EQ_INT(OWO_ERR_UNSUPPORTED_FORMAT, owo_pixel_push_parse_header(buf, sizeof(buf), &hdr));
    buf[8] = OWO_PIXEL_ENC_RGB565_RAW;

    /* Mismatched payload length rejected with OWO_ERR_FRAMING. */
    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_pixel_push_parse_header(buf, sizeof(buf) - 1u, &hdr));
    return true;
}

static bool test_avatar_sm_and_status_card_lifecycle(void) {
    owo_avatar_sm_t sm;
    owo_avatar_sm_init(&sm, OWO_AVATAR_IDLE);
    OWO_ASSERT_EQ_INT(OWO_AVATAR_IDLE, sm.current_state);

    /* Timed override reverts to default_state on expiry. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_avatar_sm_set(&sm, OWO_AVATAR_HAPPY, "Done!", 500u, 1000u));
    OWO_ASSERT_EQ_INT(OWO_AVATAR_HAPPY, sm.current_state);
    OWO_ASSERT_EQ_STR("Done!", sm.subtitle);

    owo_avatar_sm_tick(&sm, 1499u);
    OWO_ASSERT_EQ_INT(OWO_AVATAR_HAPPY, sm.current_state);
    owo_avatar_sm_tick(&sm, 1500u);
    OWO_ASSERT_EQ_INT(OWO_AVATAR_IDLE, sm.current_state);

    /* Path traversal rejected on asset IDs. */
    OWO_ASSERT(!owo_asset_id_is_valid("../etc/passwd"));
    OWO_ASSERT(!owo_asset_id_is_valid(""));
    OWO_ASSERT(owo_asset_id_is_valid("sparkle_01-a"));

    /* Status card validation and clear. */
    owo_status_card_t card;
    owo_status_card_clear(&card);
    OWO_ASSERT(!card.active);
    const char *lines[] = {"Step 1", "Step 2"};
    owo_rgb_color_t accent = {0x22, 0xC5, 0x5E};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_status_card_set(&card, "Build", lines, 2u, 75, accent, "make test"));
    OWO_ASSERT(card.active);
    OWO_ASSERT_EQ_INT(75, card.progress);

    /* Progress > 100 rejected without mutating existing card state. */
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_status_card_set(&card, "Bad", lines, 2u, 150, accent, NULL));
    OWO_ASSERT_EQ_STR("Build", card.title);
    return true;
}

void run_display_core_tests(void) {
    OWO_RUN_TEST(test_rm690b0_window_alignment_and_gram_y_offset);
    OWO_RUN_TEST(test_pixel_push_header_bounds_and_alignment);
    OWO_RUN_TEST(test_avatar_sm_and_status_card_lifecycle);
}

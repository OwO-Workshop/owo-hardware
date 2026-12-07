#include "owo_display_core.h"

#include <string.h>

static const char *const k_avatar_state_names[] = {
    "idle",
    "thinking",
    "working",
    "happy",
    "alert",
    "sleeping",
};

_Static_assert(
    (sizeof(k_avatar_state_names) / sizeof(k_avatar_state_names[0])) == ((size_t)OWO_AVATAR_SLEEPING + 1u),
    "Avatar state name table must match owo_avatar_state_t enum");

static uint16_t read_u16_be(const uint8_t *p) {
    return (uint16_t)(((uint16_t)p[0] << 8u) | (uint16_t)p[1]);
}

const char *owo_avatar_state_to_string(owo_avatar_state_t state) {
    unsigned idx = (unsigned)state;
    if (idx <= (unsigned)OWO_AVATAR_SLEEPING) {
        return k_avatar_state_names[idx];
    }
    return "idle";
}

owo_error_t owo_avatar_state_from_string(const char *name, owo_avatar_state_t *state_out) {
    if (name == NULL || state_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    for (unsigned i = 0u; i <= (unsigned)OWO_AVATAR_SLEEPING; i++) {
        if (strcmp(name, k_avatar_state_names[i]) == 0) {
            *state_out = (owo_avatar_state_t)i;
            return OWO_OK;
        }
    }
    return OWO_ERR_INVALID_ARG;
}

owo_rgb_color_t owo_avatar_accent_color(owo_avatar_state_t state) {
    switch (state) {
        case OWO_AVATAR_IDLE:
            return (owo_rgb_color_t){0x7Cu, 0x5Cu, 0xFFu};
        case OWO_AVATAR_THINKING:
            return (owo_rgb_color_t){0x39u, 0xC5u, 0xCFu};
        case OWO_AVATAR_WORKING:
            return (owo_rgb_color_t){0xE3u, 0xB3u, 0x41u};
        case OWO_AVATAR_HAPPY:
            return (owo_rgb_color_t){0x56u, 0xD3u, 0x64u};
        case OWO_AVATAR_ALERT:
            return (owo_rgb_color_t){0xFFu, 0x6Au, 0x5Cu};
        case OWO_AVATAR_SLEEPING:
            return (owo_rgb_color_t){0x28u, 0x2Au, 0x5Cu};
    }
    return (owo_rgb_color_t){0x7Cu, 0x5Cu, 0xFFu};
}

owo_error_t owo_rm690b0_align_window(owo_rect_t logical_rect, owo_rm690b0_window_t *window_out) {
    if (window_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (logical_rect.w == 0u || logical_rect.h == 0u) {
        return OWO_ERR_BOUNDS;
    }
    uint32_t x2_excl = (uint32_t)logical_rect.x + (uint32_t)logical_rect.w;
    uint32_t y2_excl = (uint32_t)logical_rect.y + (uint32_t)logical_rect.h;
    if (x2_excl > OWO_DISPLAY_WIDTH || y2_excl > OWO_DISPLAY_HEIGHT) {
        return OWO_ERR_BOUNDS;
    }

    uint16_t col_start = (uint16_t)(logical_rect.x & (uint16_t)~1u);
    uint16_t col_end = (uint16_t)((x2_excl - 1u) | 1u);
    uint16_t row_start = (uint16_t)(logical_rect.y & (uint16_t)~1u);
    uint16_t row_end = (uint16_t)((y2_excl - 1u) | 1u);

    if (col_end >= OWO_DISPLAY_WIDTH || row_end >= OWO_DISPLAY_HEIGHT) {
        return OWO_ERR_BOUNDS;
    }

    window_out->col_start = col_start;
    window_out->col_end = col_end;
    window_out->row_start = (uint16_t)(row_start + OWO_RM690B0_GRAM_Y_OFFSET);
    window_out->row_end = (uint16_t)(row_end + OWO_RM690B0_GRAM_Y_OFFSET);
    return OWO_OK;
}

owo_error_t owo_pixel_push_parse_header(
    const uint8_t *payload,
    size_t payload_length,
    owo_pixel_push_header_t *header_out) {
    if (payload == NULL || header_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (payload_length < OWO_PIXEL_HEADER_BYTES) {
        return OWO_ERR_FRAMING;
    }

    owo_pixel_push_header_t hdr;
    hdr.x = read_u16_be(payload + 0u);
    hdr.y = read_u16_be(payload + 2u);
    hdr.w = read_u16_be(payload + 4u);
    hdr.h = read_u16_be(payload + 6u);
    hdr.encoding = payload[8u];
    hdr.flags = payload[9u];
    hdr.data_len = read_u16_be(payload + 10u);

    if (hdr.w < 2u || hdr.h < 2u ||
        (hdr.x & 1u) != 0u || (hdr.y & 1u) != 0u ||
        (hdr.w & 1u) != 0u || (hdr.h & 1u) != 0u) {
        return OWO_ERR_BOUNDS;
    }
    if ((uint32_t)hdr.x + (uint32_t)hdr.w > OWO_DISPLAY_WIDTH ||
        (uint32_t)hdr.y + (uint32_t)hdr.h > OWO_DISPLAY_HEIGHT) {
        return OWO_ERR_BOUNDS;
    }
    if (hdr.encoding != OWO_PIXEL_ENC_RGB565_RAW &&
        hdr.encoding != OWO_PIXEL_ENC_RGB565_RLE) {
        return OWO_ERR_UNSUPPORTED_FORMAT;
    }
    if (payload_length - OWO_PIXEL_HEADER_BYTES != (size_t)hdr.data_len) {
        return OWO_ERR_FRAMING;
    }
    if (hdr.encoding == OWO_PIXEL_ENC_RGB565_RAW) {
        uint32_t expected_bytes = (uint32_t)hdr.w * (uint32_t)hdr.h * 2u;
        if (expected_bytes != (uint32_t)hdr.data_len) {
            return OWO_ERR_FRAMING;
        }
    } else if ((hdr.data_len % 3u) != 0u || hdr.data_len == 0u) {
        return OWO_ERR_FRAMING;
    }

    *header_out = hdr;
    return OWO_OK;
}

owo_error_t owo_rgb565_rle_decode(
    const uint8_t *rle_in,
    size_t rle_len,
    size_t expected_pixels,
    uint8_t *rgb565_out,
    size_t out_capacity_bytes) {
    if (rle_in == NULL || rgb565_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (rle_len == 0u || (rle_len % 3u) != 0u) {
        return OWO_ERR_FRAMING;
    }
    if (expected_pixels > (out_capacity_bytes / 2u)) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }

    size_t decoded_pixels = 0u;
    for (size_t i = 0u; i < rle_len; i += 3u) {
        uint8_t run = rle_in[i];
        uint8_t hi = rle_in[i + 1u];
        uint8_t lo = rle_in[i + 2u];
        if (run == 0u) {
            return OWO_ERR_FRAMING;
        }
        if (decoded_pixels + (size_t)run > expected_pixels) {
            return OWO_ERR_BOUNDS;
        }
        for (uint8_t k = 0u; k < run; k++) {
            size_t pos = (decoded_pixels + (size_t)k) * 2u;
            rgb565_out[pos] = hi;
            rgb565_out[pos + 1u] = lo;
        }
        decoded_pixels += (size_t)run;
    }

    if (decoded_pixels != expected_pixels) {
        return OWO_ERR_FRAMING;
    }
    return OWO_OK;
}

bool owo_asset_id_is_valid(const char *asset_id) {
    if (asset_id == NULL) {
        return false;
    }
    size_t len = strlen(asset_id);
    if (len == 0u || len > OWO_ASSET_ID_MAX) {
        return false;
    }
    for (size_t i = 0u; i < len; i++) {
        char c = asset_id[i];
        bool ok = (c >= 'a' && c <= 'z') ||
                  (c >= 'A' && c <= 'Z') ||
                  (c >= '0' && c <= '9') ||
                  c == '_' || c == '-';
        if (!ok) {
            return false;
        }
    }
    return true;
}

void owo_avatar_sm_init(owo_avatar_sm_t *sm, owo_avatar_state_t default_state) {
    if (sm == NULL) {
        return;
    }
    memset(sm, 0, sizeof(*sm));
    sm->current_state = default_state;
    sm->default_state = default_state;
}

owo_error_t owo_avatar_sm_set(
    owo_avatar_sm_t *sm,
    owo_avatar_state_t state,
    const char *subtitle,
    uint32_t duration_ms,
    uint32_t now_ms) {
    if (sm == NULL || duration_ms > OWO_TIMER_MAX_DURATION_MS) {
        return OWO_ERR_INVALID_ARG;
    }
    if (subtitle != NULL && strlen(subtitle) > OWO_AVATAR_SUBTITLE_MAX) {
        return OWO_ERR_INVALID_ARG;
    }

    sm->current_state = state;
    if (subtitle != NULL) {
        size_t len = strlen(subtitle);
        memcpy(sm->subtitle, subtitle, len + 1u);
    } else {
        sm->subtitle[0] = '\0';
    }
    if (duration_ms > 0u) {
        sm->timed_override_active = true;
        sm->override_expires_ms = now_ms + duration_ms;
    } else {
        sm->timed_override_active = false;
        sm->override_expires_ms = 0u;
    }
    sm->anim_active = false;
    sm->anim_has_expiry = false;
    return OWO_OK;
}

owo_error_t owo_avatar_sm_play_anim(
    owo_avatar_sm_t *sm,
    const char *asset_id,
    uint32_t duration_ms,
    bool loop,
    uint32_t now_ms) {
    if (sm == NULL || !owo_asset_id_is_valid(asset_id) || duration_ms > OWO_TIMER_MAX_DURATION_MS) {
        return OWO_ERR_INVALID_ARG;
    }
    size_t len = strlen(asset_id);
    memcpy(sm->anim_asset_id, asset_id, len + 1u);
    sm->anim_active = true;
    sm->anim_loop = loop;
    sm->anim_has_expiry = (!loop && duration_ms > 0u);
    sm->anim_expires_ms = sm->anim_has_expiry ? (now_ms + duration_ms) : 0u;
    return OWO_OK;
}

bool owo_avatar_sm_tick(owo_avatar_sm_t *sm, uint32_t now_ms) {
    if (sm == NULL) {
        return false;
    }
    bool state_changed = false;
    if (sm->timed_override_active && (int32_t)(now_ms - sm->override_expires_ms) >= 0) {
        sm->timed_override_active = false;
        if (sm->current_state != sm->default_state || sm->subtitle[0] != '\0') {
            sm->current_state = sm->default_state;
            state_changed = true;
        }
        sm->subtitle[0] = '\0';
    }
    if (sm->anim_active && sm->anim_has_expiry &&
        (int32_t)(now_ms - sm->anim_expires_ms) >= 0) {
        sm->anim_active = false;
        sm->anim_has_expiry = false;
        sm->anim_asset_id[0] = '\0';
        state_changed = true;
    }
    return state_changed;
}

void owo_status_card_clear(owo_status_card_t *card) {
    if (card == NULL) {
        return;
    }
    memset(card, 0, sizeof(*card));
    card->active = false;
    card->progress = -1;
}

owo_error_t owo_status_card_set(
    owo_status_card_t *card,
    const char *title,
    const char *const *lines,
    size_t line_count,
    int32_t progress,
    owo_rgb_color_t accent,
    const char *mono_snippet) {
    if (card == NULL || title == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    size_t title_len = strlen(title);
    if (title_len == 0u || title_len > OWO_CARD_TITLE_MAX) {
        return OWO_ERR_INVALID_ARG;
    }
    if (line_count > OWO_CARD_MAX_LINES || (line_count > 0u && lines == NULL)) {
        return OWO_ERR_INVALID_ARG;
    }
    if (progress < -1 || progress > 100) {
        return OWO_ERR_INVALID_ARG;
    }
    if (mono_snippet != NULL && strlen(mono_snippet) > OWO_CARD_MONO_MAX) {
        return OWO_ERR_INVALID_ARG;
    }
    for (size_t i = 0u; i < line_count; i++) {
        if (lines[i] == NULL || strlen(lines[i]) > OWO_CARD_LINE_MAX) {
            return OWO_ERR_INVALID_ARG;
        }
    }

    owo_status_card_clear(card);
    card->active = true;
    memcpy(card->title, title, title_len + 1u);
    card->line_count = (uint8_t)line_count;
    for (size_t i = 0u; i < line_count; i++) {
        size_t len = strlen(lines[i]);
        memcpy(card->lines[i], lines[i], len + 1u);
    }
    card->progress = (int8_t)progress;
    card->accent = accent;
    if (mono_snippet != NULL) {
        size_t mlen = strlen(mono_snippet);
        memcpy(card->mono_snippet, mono_snippet, mlen + 1u);
    }
    return OWO_OK;
}

/* --- Zero-heap 600x450 RM690B0 strip-based RGB565 compositor --- */

#define OWO_DISP_FONT_W          5u
#define OWO_DISP_FONT_H          7u
#define OWO_DISP_FONT_ADVANCE    6u
#define OWO_CARD_PROGRESS_MAX    100
#define OWO_CARD_CONTENT_RIGHT_X 558
#define OWO_CARD_MONO_RIGHT_X    552
#define OWO_ANIM_BADGE_RIGHT_X   304

/* Compact 5x7 uppercase + digits + common punctuation glyphs (5 columns x 7 rows, bit 0 = top). */
static const uint8_t *lookup_glyph_5x7(char c) {
    static const uint8_t k_space[5] = {0x00, 0x00, 0x00, 0x00, 0x00};
    static const uint8_t k_excl[5]  = {0x00, 0x00, 0x5F, 0x00, 0x00};
    static const uint8_t k_hash[5]  = {0x14, 0x7F, 0x14, 0x7F, 0x14};
    static const uint8_t k_pct[5]   = {0x23, 0x13, 0x08, 0x64, 0x62};
    static const uint8_t k_dash[5]  = {0x08, 0x08, 0x08, 0x08, 0x08};
    static const uint8_t k_dot[5]   = {0x00, 0x60, 0x60, 0x00, 0x00};
    static const uint8_t k_slash[5] = {0x20, 0x10, 0x08, 0x04, 0x02};
    static const uint8_t k_colon[5] = {0x00, 0x36, 0x36, 0x00, 0x00};
    static const uint8_t k_under[5] = {0x40, 0x40, 0x40, 0x40, 0x40};
    static const uint8_t k_digits[10][5] = {
        {0x3E, 0x51, 0x49, 0x45, 0x3E}, {0x00, 0x42, 0x7F, 0x40, 0x00},
        {0x42, 0x61, 0x51, 0x49, 0x46}, {0x21, 0x41, 0x45, 0x4B, 0x31},
        {0x18, 0x14, 0x12, 0x7F, 0x10}, {0x27, 0x45, 0x45, 0x45, 0x39},
        {0x3C, 0x4A, 0x49, 0x49, 0x30}, {0x01, 0x71, 0x09, 0x05, 0x03},
        {0x36, 0x49, 0x49, 0x49, 0x36}, {0x06, 0x49, 0x49, 0x29, 0x1E},
    };
    static const uint8_t k_alpha[26][5] = {
        {0x7E, 0x11, 0x11, 0x11, 0x7E}, {0x7F, 0x49, 0x49, 0x49, 0x36},
        {0x3E, 0x41, 0x41, 0x41, 0x22}, {0x7F, 0x41, 0x41, 0x22, 0x1C},
        {0x7F, 0x49, 0x49, 0x49, 0x41}, {0x7F, 0x09, 0x09, 0x09, 0x01},
        {0x3E, 0x41, 0x49, 0x49, 0x7A}, {0x7F, 0x08, 0x08, 0x08, 0x7F},
        {0x00, 0x41, 0x7F, 0x41, 0x00}, {0x20, 0x40, 0x41, 0x3F, 0x01},
        {0x7F, 0x08, 0x14, 0x22, 0x41}, {0x7F, 0x40, 0x40, 0x40, 0x40},
        {0x7F, 0x02, 0x0C, 0x02, 0x7F}, {0x7F, 0x04, 0x08, 0x10, 0x7F},
        {0x3E, 0x41, 0x41, 0x41, 0x3E}, {0x7F, 0x09, 0x09, 0x09, 0x06},
        {0x3E, 0x41, 0x51, 0x21, 0x5E}, {0x7F, 0x09, 0x19, 0x29, 0x46},
        {0x46, 0x49, 0x49, 0x49, 0x31}, {0x01, 0x01, 0x7F, 0x01, 0x01},
        {0x3F, 0x40, 0x40, 0x40, 0x3F}, {0x1F, 0x20, 0x40, 0x20, 0x1F},
        {0x3F, 0x40, 0x38, 0x40, 0x3F}, {0x63, 0x14, 0x08, 0x14, 0x63},
        {0x07, 0x08, 0x70, 0x08, 0x07}, {0x61, 0x51, 0x49, 0x45, 0x43},
    };
    static const uint8_t k_fallback[5] = {0x3E, 0x22, 0x22, 0x22, 0x3E};

    if (c >= 'a' && c <= 'z') {
        return k_alpha[c - 'a'];
    }
    if (c >= 'A' && c <= 'Z') {
        return k_alpha[c - 'A'];
    }
    if (c >= '0' && c <= '9') {
        return k_digits[c - '0'];
    }
    switch (c) {
        case ' ': return k_space;
        case '!': return k_excl;
        case '#': return k_hash;
        case '%': return k_pct;
        case '-': return k_dash;
        case '.': return k_dot;
        case '/': return k_slash;
        case ':': return k_colon;
        case '_': return k_under;
        default: return k_fallback;
    }
}

static uint16_t rgb888_to_rgb565(owo_rgb_color_t c) {
    return (uint16_t)((((uint16_t)(c.r & 0xF8u)) << 8u) |
                      (((uint16_t)(c.g & 0xFCu)) << 3u) |
                      (((uint16_t)(c.b)) >> 3u));
}

static void strip_fill_rect(
    uint8_t *buf,
    uint16_t strip_y,
    uint16_t strip_h,
    int32_t rx,
    int32_t ry,
    int32_t rw,
    int32_t rh,
    uint16_t rgb565) {
    if (rw <= 0 || rh <= 0) {
        return;
    }
    int32_t x0 = (rx < 0) ? 0 : rx;
    int32_t y0 = (ry < (int32_t)strip_y) ? (int32_t)strip_y : ry;
    int32_t x1 = rx + rw;
    int32_t y1 = ry + rh;
    if (x1 > (int32_t)OWO_DISPLAY_WIDTH) x1 = (int32_t)OWO_DISPLAY_WIDTH;
    int32_t strip_end = (int32_t)strip_y + (int32_t)strip_h;
    if (y1 > strip_end) y1 = strip_end;
    if (x0 >= x1 || y0 >= y1) {
        return;
    }
    uint8_t hi = (uint8_t)(rgb565 >> 8u);
    uint8_t lo = (uint8_t)(rgb565 & 0xFFu);
    for (int32_t y = y0; y < y1; y++) {
        size_t row_off = (size_t)(y - (int32_t)strip_y) * (size_t)OWO_DISPLAY_WIDTH * 2u;
        for (int32_t x = x0; x < x1; x++) {
            size_t px = row_off + (size_t)x * 2u;
            buf[px] = hi;
            buf[px + 1u] = lo;
        }
    }
}

static void strip_draw_text(
    uint8_t *buf,
    uint16_t strip_y,
    uint16_t strip_h,
    int32_t x,
    int32_t y,
    int32_t max_x,
    int32_t scale,
    const char *text,
    uint16_t rgb565) {
    if (text == NULL || scale <= 0) {
        return;
    }
    int32_t text_bottom = y + (int32_t)OWO_DISP_FONT_H * scale;
    if (text_bottom <= (int32_t)strip_y || y >= (int32_t)strip_y + (int32_t)strip_h) {
        return;
    }
    if (max_x > (int32_t)OWO_DISPLAY_WIDTH) {
        max_x = (int32_t)OWO_DISPLAY_WIDTH;
    }
    int32_t glyph_w = (int32_t)OWO_DISP_FONT_W * scale;
    int32_t cursor_x = x;
    for (const char *p = text; *p != '\0' && cursor_x + glyph_w <= max_x; p++) {
        const uint8_t *glyph = lookup_glyph_5x7(*p);
        for (uint32_t col = 0u; col < OWO_DISP_FONT_W; col++) {
            uint8_t bits = glyph[col];
            for (uint32_t row = 0u; row < OWO_DISP_FONT_H; row++) {
                if ((bits & (1u << row)) != 0u) {
                    strip_fill_rect(
                        buf, strip_y, strip_h,
                        cursor_x + (int32_t)col * scale,
                        y + (int32_t)row * scale,
                        scale, scale, rgb565);
                }
            }
        }
        cursor_x += (int32_t)OWO_DISP_FONT_ADVANCE * scale;
    }
}

static void render_avatar_scene_strip(
    const owo_avatar_sm_t *sm,
    uint16_t strip_y,
    uint16_t strip_h,
    uint8_t *buf) {
    owo_rgb_color_t accent = owo_avatar_accent_color(sm->current_state);
    uint16_t c_accent = rgb888_to_rgb565(accent);
    uint16_t c_white = rgb888_to_rgb565((owo_rgb_color_t){0xF0u, 0xF4u, 0xFFu});
    uint16_t c_muted = rgb888_to_rgb565((owo_rgb_color_t){0x88u, 0x92u, 0xA8u});
    uint16_t c_dim = rgb888_to_rgb565((owo_rgb_color_t){0x18u, 0x1Cu, 0x28u});

    /* Top accent hairline + subtle status bezel. */
    strip_fill_rect(buf, strip_y, strip_h, 0, 0, (int32_t)OWO_DISPLAY_WIDTH, 6, c_accent);

    /* Expressive face geometry distinct per Avatar State. */
    switch (sm->current_state) {
        case OWO_AVATAR_IDLE:
            strip_fill_rect(buf, strip_y, strip_h, 150, 120, 80, 96, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 370, 120, 80, 96, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 172, 144, 24, 24, c_white);
            strip_fill_rect(buf, strip_y, strip_h, 392, 144, 24, 24, c_white);
            strip_fill_rect(buf, strip_y, strip_h, 250, 268, 100, 12, c_accent);
            break;
        case OWO_AVATAR_THINKING:
            strip_fill_rect(buf, strip_y, strip_h, 145, 130, 88, 60, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 367, 112, 88, 86, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 224, 262, 24, 24, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 288, 262, 24, 24, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 352, 262, 24, 24, c_accent);
            break;
        case OWO_AVATAR_WORKING:
            strip_fill_rect(buf, strip_y, strip_h, 136, 136, 112, 46, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 352, 136, 112, 46, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 180, 260, 240, 16, c_dim);
            strip_fill_rect(buf, strip_y, strip_h, 180, 260, 144, 16, c_accent);
            break;
        case OWO_AVATAR_HAPPY:
            /* Uplifted chevron eyes + wide smile. */
            strip_fill_rect(buf, strip_y, strip_h, 146, 130, 96, 22, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 146, 130, 22, 54, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 220, 130, 22, 54, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 358, 130, 96, 22, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 358, 130, 22, 54, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 432, 130, 22, 54, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 220, 264, 160, 18, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 204, 246, 18, 24, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 378, 246, 18, 24, c_accent);
            break;
        case OWO_AVATAR_ALERT:
            /* Wide warning eyes + exclamation badge. */
            strip_fill_rect(buf, strip_y, strip_h, 128, 110, 108, 108, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 364, 110, 108, 108, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 286, 116, 28, 72, c_white);
            strip_fill_rect(buf, strip_y, strip_h, 286, 204, 28, 24, c_white);
            strip_fill_rect(buf, strip_y, strip_h, 210, 272, 180, 16, c_accent);
            break;
        case OWO_AVATAR_SLEEPING:
            strip_fill_rect(buf, strip_y, strip_h, 146, 174, 104, 14, c_accent);
            strip_fill_rect(buf, strip_y, strip_h, 350, 174, 104, 14, c_accent);
            strip_draw_text(buf, strip_y, strip_h, 456, 94, (int32_t)OWO_DISPLAY_WIDTH - 24, 4, "ZZZ", c_muted);
            break;
    }

    /* Active uploaded animation badge. */
    if (sm->anim_active && sm->anim_asset_id[0] != '\0') {
        strip_fill_rect(buf, strip_y, strip_h, 28, 26, 280, 34, c_dim);
        strip_fill_rect(buf, strip_y, strip_h, 28, 26, 8, 34, c_accent);
        strip_draw_text(buf, strip_y, strip_h, 46, 36, OWO_ANIM_BADGE_RIGHT_X, 2, sm->anim_asset_id, c_white);
    }

    /* Bottom state label + optional subtitle. */
    strip_fill_rect(buf, strip_y, strip_h, 0, 350, (int32_t)OWO_DISPLAY_WIDTH, 100, c_dim);
    strip_draw_text(buf, strip_y, strip_h, 32, 368, (int32_t)OWO_DISPLAY_WIDTH - 24, 3, owo_avatar_state_to_string(sm->current_state), c_accent);
    if (sm->subtitle[0] != '\0') {
        strip_draw_text(buf, strip_y, strip_h, 32, 408, (int32_t)OWO_DISPLAY_WIDTH - 24, 2, sm->subtitle, c_white);
    }
}

static void render_status_card_strip(
    const owo_status_card_t *card,
    uint16_t strip_y,
    uint16_t strip_h,
    uint8_t *buf) {
    uint16_t c_accent = rgb888_to_rgb565(card->accent);
    uint16_t c_white = rgb888_to_rgb565((owo_rgb_color_t){0xF4u, 0xF7u, 0xFFu});
    uint16_t c_panel = rgb888_to_rgb565((owo_rgb_color_t){0x14u, 0x18u, 0x22u});
    uint16_t c_track = rgb888_to_rgb565((owo_rgb_color_t){0x28u, 0x30u, 0x42u});
    uint16_t c_mono = rgb888_to_rgb565((owo_rgb_color_t){0x9Au, 0xB8u, 0xD8u});

    /* Outer accent frame + card surface. */
    strip_fill_rect(buf, strip_y, strip_h, 16, 16, 568, 418, c_panel);
    strip_fill_rect(buf, strip_y, strip_h, 16, 16, 568, 10, c_accent);
    strip_fill_rect(buf, strip_y, strip_h, 16, 16, 8, 418, c_accent);

    /* Card title. */
    strip_draw_text(buf, strip_y, strip_h, 42, 44, OWO_CARD_CONTENT_RIGHT_X, 3, card->title, c_white);
    strip_fill_rect(buf, strip_y, strip_h, 42, 80, 516, 2, c_track);

    /* Up to 6 body lines. */
    for (uint8_t i = 0u; i < card->line_count && i < OWO_CARD_MAX_LINES; i++) {
        int32_t line_y = 98 + (int32_t)i * 34;
        strip_draw_text(buf, strip_y, strip_h, 42, line_y, OWO_CARD_CONTENT_RIGHT_X, 2, card->lines[i], c_white);
    }

    /* Optional mono snippet box. */
    if (card->mono_snippet[0] != '\0') {
        strip_fill_rect(buf, strip_y, strip_h, 42, 314, 516, 38, c_track);
        strip_draw_text(buf, strip_y, strip_h, 54, 326, OWO_CARD_MONO_RIGHT_X, 2, card->mono_snippet, c_mono);
    }

    /* Determinate progress bar (0..100). */
    if (card->progress >= 0 && card->progress <= OWO_CARD_PROGRESS_MAX) {
        int32_t bar_w = 516;
        int32_t fill_w = (bar_w * (int32_t)card->progress) / OWO_CARD_PROGRESS_MAX;
        strip_fill_rect(buf, strip_y, strip_h, 42, 374, bar_w, 24, c_track);
        if (fill_w > 0) {
            strip_fill_rect(buf, strip_y, strip_h, 42, 374, fill_w, 24, c_accent);
        }
    }
}

owo_error_t owo_display_render_strip_rgb565(
    const owo_avatar_sm_t *avatar_sm,
    const owo_status_card_t *status_card,
    uint16_t strip_y,
    uint16_t strip_h,
    uint8_t *rgb565_be_out,
    size_t out_capacity_bytes) {
    if (avatar_sm == NULL || rgb565_be_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (strip_h == 0u || (strip_y & 1u) != 0u || (strip_h & 1u) != 0u ||
        (uint32_t)strip_y + (uint32_t)strip_h > OWO_DISPLAY_HEIGHT) {
        return OWO_ERR_BOUNDS;
    }
    size_t required_bytes = (size_t)OWO_DISPLAY_WIDTH * (size_t)strip_h * 2u;
    if (out_capacity_bytes < required_bytes) {
        return OWO_ERR_OVERFLOW;
    }

    /* True-black OLED background minimizes power draw on AMOLED. */
    memset(rgb565_be_out, 0, required_bytes);

    if (status_card != NULL && status_card->active) {
        render_status_card_strip(status_card, strip_y, strip_h, rgb565_be_out);
    } else {
        render_avatar_scene_strip(avatar_sm, strip_y, strip_h, rgb565_be_out);
    }
    return OWO_OK;
}

owo_error_t owo_display_composite_scene(
    const owo_avatar_sm_t *avatar_sm,
    const owo_status_card_t *status_card,
    uint8_t *strip_buf,
    size_t strip_buf_bytes,
    uint16_t strip_lines,
    owo_display_push_strip_fn push_fn,
    void *push_ctx) {
    if (avatar_sm == NULL || strip_buf == NULL || push_fn == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (strip_lines == 0u || (strip_lines & 1u) != 0u ||
        (OWO_DISPLAY_HEIGHT % strip_lines) != 0u) {
        return OWO_ERR_BOUNDS;
    }
    size_t strip_bytes = (size_t)OWO_DISPLAY_WIDTH * (size_t)strip_lines * 2u;
    if (strip_buf_bytes < strip_bytes || strip_bytes > UINT16_MAX) {
        return OWO_ERR_OVERFLOW;
    }

    for (uint16_t y = 0u; y < OWO_DISPLAY_HEIGHT; y = (uint16_t)(y + strip_lines)) {
        owo_error_t err = owo_display_render_strip_rgb565(
            avatar_sm, status_card, y, strip_lines, strip_buf, strip_bytes);
        if (err != OWO_OK) {
            return err;
        }
        bool is_last = ((uint32_t)y + (uint32_t)strip_lines) >= OWO_DISPLAY_HEIGHT;
        owo_pixel_push_header_t hdr = {
            .x = 0u,
            .y = y,
            .w = OWO_DISPLAY_WIDTH,
            .h = strip_lines,
            .encoding = OWO_PIXEL_ENC_RGB565_RAW,
            .flags = is_last ? OWO_PIXEL_FLAG_FLUSH : 0u,
            .data_len = (uint16_t)strip_bytes,
        };
        owo_rm690b0_window_t win;
        err = owo_rm690b0_align_window((owo_rect_t){0u, y, OWO_DISPLAY_WIDTH, strip_lines}, &win);
        if (err != OWO_OK) {
            return err;
        }
        err = push_fn(push_ctx, &hdr, &win, strip_buf, strip_bytes);
        if (err != OWO_OK) {
            return err;
        }
    }
    return OWO_OK;
}

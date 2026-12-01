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
            return (owo_rgb_color_t){0x00u, 0xC8u, 0xFFu};
        case OWO_AVATAR_WORKING:
            return (owo_rgb_color_t){0xFFu, 0xA8u, 0x26u};
        case OWO_AVATAR_HAPPY:
            return (owo_rgb_color_t){0x22u, 0xC5u, 0x5Eu};
        case OWO_AVATAR_ALERT:
            return (owo_rgb_color_t){0xFFu, 0x3Bu, 0x30u};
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
        if (sm->current_state != sm->default_state) {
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

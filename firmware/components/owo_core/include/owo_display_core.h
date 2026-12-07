#ifndef OWO_DISPLAY_CORE_H
#define OWO_DISPLAY_CORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_error.h"
#include "owo_rgb_budget.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Locked 2.41" RM690B0 AMOLED landscape resolution (ADR-0011). */
#define OWO_DISPLAY_WIDTH  600u
#define OWO_DISPLAY_HEIGHT 450u

_Static_assert((OWO_DISPLAY_WIDTH % 2u) == 0u && (OWO_DISPLAY_HEIGHT % 2u) == 0u,
               "RM690B0 display dimensions must be even for 2-pixel alignment");

/** RM690B0 480x600 controller driving 450x600 glass: +16 GRAM Y-offset in 0x36=0x30 landscape. */
#define OWO_RM690B0_GRAM_Y_OFFSET 16u

/** Maximum subtitle bytes (excluding NUL). */
#define OWO_AVATAR_SUBTITLE_MAX 64u

/** Maximum Status Card dimensions. */
#define OWO_CARD_TITLE_MAX 64u
#define OWO_CARD_MAX_LINES 6u
#define OWO_CARD_LINE_MAX  80u
#define OWO_CARD_MONO_MAX  128u

/** Maximum asset identifier length (excluding NUL). */
#define OWO_ASSET_ID_MAX 48u

/** Default RM690B0 DMA strip height (even divisor of 450: 25 strips of 600x18 RGB565 = 21,600 B). */
#define OWO_DISPLAY_STRIP_LINES_DEFAULT 18u
#define OWO_DISPLAY_STRIP_BYTES_DEFAULT (OWO_DISPLAY_WIDTH * OWO_DISPLAY_STRIP_LINES_DEFAULT * 2u)

_Static_assert(
    (OWO_DISPLAY_STRIP_LINES_DEFAULT % 2u) == 0u &&
        (OWO_DISPLAY_HEIGHT % OWO_DISPLAY_STRIP_LINES_DEFAULT) == 0u,
    "OWO_DISPLAY_STRIP_LINES_DEFAULT must be even and evenly divide OWO_DISPLAY_HEIGHT");
_Static_assert(
    OWO_DISPLAY_STRIP_BYTES_DEFAULT <= 32768u,
    "ESP32-S3 SPI2 DMA ceiling is 32,768 B (18-bit SPI_MS_DATA_BITLEN)");

/** Binary pixel push header length in bytes. */
#define OWO_PIXEL_HEADER_BYTES 12u

/** Binary pixel push header flags bit 0: synchronize flush on next RM690B0 TE VSYNC. */
#define OWO_PIXEL_FLAG_FLUSH 0x01u

/** Maximum duration_ms accepted by timers (INT32_MAX for wrap-safe signed delta). */
#define OWO_TIMER_MAX_DURATION_MS 2147483647u

typedef enum {
    OWO_AVATAR_IDLE = 0,
    OWO_AVATAR_THINKING = 1,
    OWO_AVATAR_WORKING = 2,
    OWO_AVATAR_HAPPY = 3,
    OWO_AVATAR_ALERT = 4,
    OWO_AVATAR_SLEEPING = 5,
} owo_avatar_state_t;

typedef enum {
    OWO_PIXEL_ENC_RGB565_RAW = 0,
    OWO_PIXEL_ENC_RGB565_RLE = 1,
    OWO_PIXEL_ENC_QOI = 2, /* Reserved for v1.1 */
} owo_pixel_encoding_t;

typedef struct {
    uint16_t x;
    uint16_t y;
    uint16_t w;
    uint16_t h;
} owo_rect_t;

/** RM690B0 physical GRAM inclusive coordinates (CASET/RASET) with 2-px align and +16 Y offset. */
typedef struct {
    uint16_t col_start;
    uint16_t col_end;
    uint16_t row_start;
    uint16_t row_end;
} owo_rm690b0_window_t;

typedef struct {
    uint16_t x;
    uint16_t y;
    uint16_t w;
    uint16_t h;
    uint8_t encoding;
    uint8_t flags;
    uint16_t data_len;
} owo_pixel_push_header_t;

typedef struct {
    owo_avatar_state_t current_state;
    owo_avatar_state_t default_state;
    char subtitle[OWO_AVATAR_SUBTITLE_MAX + 1u];
    bool timed_override_active;
    uint32_t override_expires_ms;
    bool anim_active;
    char anim_asset_id[OWO_ASSET_ID_MAX + 1u];
    bool anim_loop;
    bool anim_has_expiry;
    uint32_t anim_expires_ms;
} owo_avatar_sm_t;

typedef struct {
    bool active;
    char title[OWO_CARD_TITLE_MAX + 1u];
    char lines[OWO_CARD_MAX_LINES][OWO_CARD_LINE_MAX + 1u];
    uint8_t line_count;
    int8_t progress; /* -1 hidden, 0..100 determinate */
    owo_rgb_color_t accent;
    char mono_snippet[OWO_CARD_MONO_MAX + 1u];
} owo_status_card_t;

const char *owo_avatar_state_to_string(owo_avatar_state_t state);
owo_error_t owo_avatar_state_from_string(const char *name, owo_avatar_state_t *state_out);

/** Returns the stock Ambient RGB accent color associated with an Avatar State. */
owo_rgb_color_t owo_avatar_accent_color(owo_avatar_state_t state);

/**
 * Aligns a logical dirty rectangle to RM690B0's 2-pixel requirement (even start, odd inclusive end),
 * clamps within 600x450, and applies the +16 GRAM Y-offset for landscape mode.
 * Rejects zero-area or out-of-bounds rectangles with OWO_ERR_BOUNDS.
 */
owo_error_t owo_rm690b0_align_window(owo_rect_t logical_rect, owo_rm690b0_window_t *window_out);

/**
 * Parses and strictly validates a 12-byte big-endian binary `frame.push` header:
 * - x, y, w, h must be even, w >= 2, h >= 2, x + w <= 600, y + h <= 450
 * - encoding must be RGB565_RAW (0) or RGB565_RLE (1); QOI (2) returns OWO_ERR_UNSUPPORTED_FORMAT
 * - data_len must equal payload_length - 12, and for RAW must equal w * h * 2.
 */
owo_error_t owo_pixel_push_parse_header(
    const uint8_t *payload,
    size_t payload_length,
    owo_pixel_push_header_t *header_out);

/**
 * Decodes v1 RGB565_RLE triples `[uint8_t count (1..255), uint8_t hi, uint8_t lo]`
 * into big-endian RGB565 bytes, verifying exact `expected_pixels` output count.
 */
owo_error_t owo_rgb565_rle_decode(
    const uint8_t *rle_in,
    size_t rle_len,
    size_t expected_pixels,
    uint8_t *rgb565_out,
    size_t out_capacity_bytes);

/** Validates an asset/clip identifier: 1..48 ASCII chars in [a-zA-Z0-9_-]. */
bool owo_asset_id_is_valid(const char *asset_id);

void owo_avatar_sm_init(owo_avatar_sm_t *sm, owo_avatar_state_t default_state);

owo_error_t owo_avatar_sm_set(
    owo_avatar_sm_t *sm,
    owo_avatar_state_t state,
    const char *subtitle,
    uint32_t duration_ms,
    uint32_t now_ms);

owo_error_t owo_avatar_sm_play_anim(
    owo_avatar_sm_t *sm,
    const char *asset_id,
    uint32_t duration_ms,
    bool loop,
    uint32_t now_ms);

/**
 * Advances timers, reverting expired timed avatar overrides or one-shot animations cleanly.
 * Returns true if the visible avatar state changed (so callers can refresh follow_avatar RGB).
 */
bool owo_avatar_sm_tick(owo_avatar_sm_t *sm, uint32_t now_ms);

void owo_status_card_clear(owo_status_card_t *card);

owo_error_t owo_status_card_set(
    owo_status_card_t *card,
    const char *title,
    const char *const *lines,
    size_t line_count,
    int32_t progress,
    owo_rgb_color_t accent,
    const char *mono_snippet);

/** Callback sink receiving one composited RGB565 big-endian strip for RM690B0 push. */
typedef owo_error_t (*owo_display_push_strip_fn)(
    void *ctx,
    const owo_pixel_push_header_t *header,
    const owo_rm690b0_window_t *window,
    const uint8_t *pixel_data,
    size_t pixel_len);

/**
 * Renders one horizontal band `[strip_y, strip_y + strip_h)` of the 600x450 AMOLED scene
 * (Status Card when active, otherwise Avatar State + subtitle/animation indicator) into
 * big-endian RGB565 pixels with zero heap allocation.
 */
owo_error_t owo_display_render_strip_rgb565(
    const owo_avatar_sm_t *avatar_sm,
    const owo_status_card_t *status_card,
    uint16_t strip_y,
    uint16_t strip_h,
    uint8_t *rgb565_be_out,
    size_t out_capacity_bytes);

/**
 * Composites the full 600x450 scene strip-by-strip into caller-provided `strip_buf`
 * (`strip_lines` must be even and evenly divide OWO_DISPLAY_HEIGHT) and pushes each strip
 * to `push_fn` with `flags = 0x01` (TE VSYNC flush) on the final strip.
 */
owo_error_t owo_display_composite_scene(
    const owo_avatar_sm_t *avatar_sm,
    const owo_status_card_t *status_card,
    uint8_t *strip_buf,
    size_t strip_buf_bytes,
    uint16_t strip_lines,
    owo_display_push_strip_fn push_fn,
    void *push_ctx);

#ifdef __cplusplus
}
#endif

#endif /* OWO_DISPLAY_CORE_H */

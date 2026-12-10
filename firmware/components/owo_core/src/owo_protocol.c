#include "owo_protocol.h"

#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "owo_pins.h"

#define OWO_MS_PER_SECOND 1000u
#define OWO_PERCENT_MAX 100
#define OWO_BRIGHTNESS_MAX 255

/* --- Minimal strict top-level JSON scanner (zero heap, full-object validated) --- */

typedef struct {
    const char *start;
    size_t len;
} json_slice_t;

typedef struct {
    owo_protocol_engine_t *engine;
    uint16_t seq;
    const char *json;
    size_t json_len;
    uint8_t *wire_out;
    size_t wire_cap;
    size_t *wire_len_out;
} cmd_ctx_t;

static const char *skip_ws(const char *p, const char *end) {
    while (p < end && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) {
        p++;
    }
    return p;
}

static int hex_val(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return 10 + (c - 'a');
    if (c >= 'A' && c <= 'F') return 10 + (c - 'A');
    return -1;
}

static bool skip_json_string(const char **cursor, const char *end) {
    const char *p = *cursor;
    if (p >= end || *p != '"') {
        return false;
    }
    p++;
    while (p < end) {
        unsigned char uc = (unsigned char)*p;
        if (uc < 0x20u) {
            return false; /* Unescaped control chars are invalid JSON. */
        }
        if (*p == '\\') {
            if (end - p < 2) {
                return false;
            }
            p += 2;
            continue;
        }
        if (*p == '"') {
            *cursor = p + 1;
            return true;
        }
        p++;
    }
    return false;
}

static bool skip_json_value(const char **cursor, const char *end);

static bool skip_json_array(const char **cursor, const char *end) {
    const char *p = *cursor;
    if (p >= end || *p != '[') {
        return false;
    }
    p = skip_ws(p + 1, end);
    if (p < end && *p == ']') {
        *cursor = p + 1;
        return true;
    }
    while (p < end) {
        if (!skip_json_value(&p, end)) {
            return false;
        }
        p = skip_ws(p, end);
        if (p >= end) {
            return false;
        }
        if (*p == ']') {
            *cursor = p + 1;
            return true;
        }
        if (*p != ',') {
            return false;
        }
        p = skip_ws(p + 1, end);
    }
    return false;
}

static bool skip_json_object(const char **cursor, const char *end) {
    const char *p = *cursor;
    if (p >= end || *p != '{') {
        return false;
    }
    p = skip_ws(p + 1, end);
    if (p < end && *p == '}') {
        *cursor = p + 1;
        return true;
    }
    while (p < end) {
        if (!skip_json_string(&p, end)) {
            return false;
        }
        p = skip_ws(p, end);
        if (p >= end || *p != ':') {
            return false;
        }
        p = skip_ws(p + 1, end);
        if (!skip_json_value(&p, end)) {
            return false;
        }
        p = skip_ws(p, end);
        if (p >= end) {
            return false;
        }
        if (*p == '}') {
            *cursor = p + 1;
            return true;
        }
        if (*p != ',') {
            return false;
        }
        p = skip_ws(p + 1, end);
    }
    return false;
}

static bool skip_json_value(const char **cursor, const char *end) {
    const char *p = skip_ws(*cursor, end);
    if (p >= end) {
        return false;
    }
    if (*p == '"') {
        if (!skip_json_string(&p, end)) return false;
        *cursor = p;
        return true;
    }
    if (*p == '{') {
        if (!skip_json_object(&p, end)) return false;
        *cursor = p;
        return true;
    }
    if (*p == '[') {
        if (!skip_json_array(&p, end)) return false;
        *cursor = p;
        return true;
    }
    const char *start = p;
    while (p < end && *p != ',' && *p != '}' && *p != ']' &&
           *p != ' ' && *p != '\t' && *p != '\r' && *p != '\n') {
        p++;
    }
    if (p == start) {
        return false;
    }
    *cursor = p;
    return true;
}

static bool json_validate_object(const char *json, size_t json_len) {
    const char *p = skip_ws(json, json + json_len);
    const char *end = json + json_len;
    if (!skip_json_object(&p, end)) {
        return false;
    }
    p = skip_ws(p, end);
    return p == end;
}

static owo_error_t json_find_top_level(
    const char *json,
    size_t json_len,
    const char *key,
    json_slice_t *val_out) {
    const char *p = skip_ws(json, json + json_len);
    const char *end = json + json_len;
    if (p >= end || *p != '{') {
        return OWO_ERR_FRAMING;
    }
    p = skip_ws(p + 1, end);
    if (p < end && *p == '}') {
        return OWO_ERR_NOT_FOUND;
    }
    size_t key_len = strlen(key);

    while (p < end) {
        const char *k_start = p + 1;
        if (!skip_json_string(&p, end)) {
            return OWO_ERR_FRAMING;
        }
        size_t k_len = (size_t)((p - 1) - k_start);

        p = skip_ws(p, end);
        if (p >= end || *p != ':') {
            return OWO_ERR_FRAMING;
        }
        p = skip_ws(p + 1, end);
        const char *v_start = p;
        if (!skip_json_value(&p, end)) {
            return OWO_ERR_FRAMING;
        }
        const char *v_end = p;

        if (k_len == key_len && memcmp(k_start, key, key_len) == 0) {
            val_out->start = v_start;
            val_out->len = (size_t)(v_end - v_start);
            return OWO_OK;
        }

        p = skip_ws(p, end);
        if (p >= end) {
            return OWO_ERR_FRAMING;
        }
        if (*p == ',') {
            p = skip_ws(p + 1, end);
            continue;
        }
        if (*p == '}') {
            return OWO_ERR_NOT_FOUND;
        }
        return OWO_ERR_FRAMING;
    }
    return OWO_ERR_FRAMING;
}

static bool encode_utf8_bmp(uint16_t cp, char *out, size_t out_cap, size_t *w_io) {
    size_t w = *w_io;
    if (cp <= 0x7Fu) {
        if (w + 1u >= out_cap) return false;
        out[w++] = (char)cp;
    } else if (cp <= 0x7FFu) {
        if (w + 2u >= out_cap) return false;
        out[w++] = (char)(0xC0u | (cp >> 6u));
        out[w++] = (char)(0x80u | (cp & 0x3Fu));
    } else {
        if (w + 3u >= out_cap) return false;
        out[w++] = (char)(0xE0u | (cp >> 12u));
        out[w++] = (char)(0x80u | ((cp >> 6u) & 0x3Fu));
        out[w++] = (char)(0x80u | (cp & 0x3Fu));
    }
    *w_io = w;
    return true;
}

static owo_error_t json_parse_string_slice(json_slice_t slice, char *out, size_t out_cap) {
    if (out == NULL || out_cap == 0u || slice.len < 2u ||
        slice.start[0] != '"' || slice.start[slice.len - 1u] != '"') {
        return OWO_ERR_INVALID_ARG;
    }
    const char *p = slice.start + 1u;
    const char *end = slice.start + slice.len - 1u;
    size_t w = 0u;
    while (p < end) {
        char c = *p++;
        if (c == '\\') {
            if (p >= end) {
                return OWO_ERR_FRAMING;
            }
            char esc = *p++;
            switch (esc) {
                case '"': c = '"'; break;
                case '\\': c = '\\'; break;
                case '/': c = '/'; break;
                case 'b': c = '\b'; break;
                case 'f': c = '\f'; break;
                case 'n': c = '\n'; break;
                case 'r': c = '\r'; break;
                case 't': c = '\t'; break;
                case 'u': {
                    if (end - p < 4) {
                        return OWO_ERR_FRAMING;
                    }
                    int d0 = hex_val(p[0]);
                    int d1 = hex_val(p[1]);
                    int d2 = hex_val(p[2]);
                    int d3 = hex_val(p[3]);
                    if (d0 < 0 || d1 < 0 || d2 < 0 || d3 < 0) {
                        return OWO_ERR_INVALID_ARG;
                    }
                    uint16_t cp = (uint16_t)((d0 << 12) | (d1 << 8) | (d2 << 4) | d3);
                    if (cp == 0u) {
                        return OWO_ERR_INVALID_ARG;
                    }
                    if (!encode_utf8_bmp(cp, out, out_cap, &w)) {
                        return OWO_ERR_INVALID_ARG;
                    }
                    p += 4;
                    continue;
                }
                default:
                    return OWO_ERR_INVALID_ARG;
            }
        }
        if (w + 1u >= out_cap) {
            return OWO_ERR_INVALID_ARG;
        }
        out[w++] = c;
    }
    out[w] = '\0';
    return OWO_OK;
}

static owo_error_t json_get_string(
    const char *json,
    size_t json_len,
    const char *key,
    char *out,
    size_t out_cap,
    bool *present_out) {
    json_slice_t sl;
    owo_error_t err = json_find_top_level(json, json_len, key, &sl);
    if (err == OWO_ERR_NOT_FOUND) {
        if (present_out != NULL) *present_out = false;
        return OWO_OK;
    }
    if (err != OWO_OK) {
        return err;
    }
    err = json_parse_string_slice(sl, out, out_cap);
    if (err != OWO_OK) {
        return err;
    }
    if (present_out != NULL) *present_out = true;
    return OWO_OK;
}

static owo_error_t json_get_int_range(
    const char *json,
    size_t json_len,
    const char *key,
    int64_t min_val,
    int64_t max_val,
    int64_t *val_out,
    bool *present_out) {
    json_slice_t sl;
    owo_error_t err = json_find_top_level(json, json_len, key, &sl);
    if (err == OWO_ERR_NOT_FOUND) {
        if (present_out != NULL) *present_out = false;
        return OWO_OK;
    }
    if (err != OWO_OK) {
        return err;
    }
    if (sl.len == 0u || sl.len >= 32u) {
        return OWO_ERR_INVALID_ARG;
    }
    char tmp[32];
    memcpy(tmp, sl.start, sl.len);
    tmp[sl.len] = '\0';

    char *endptr = NULL;
    errno = 0;
    long long parsed = strtoll(tmp, &endptr, 10);
    if (errno != 0 || endptr == tmp || *endptr != '\0') {
        return OWO_ERR_INVALID_ARG;
    }
    if ((int64_t)parsed < min_val || (int64_t)parsed > max_val) {
        return OWO_ERR_INVALID_ARG;
    }
    *val_out = (int64_t)parsed;
    if (present_out != NULL) *present_out = true;
    return OWO_OK;
}

static owo_error_t json_get_bool(
    const char *json,
    size_t json_len,
    const char *key,
    bool *val_out,
    bool *present_out) {
    json_slice_t sl;
    owo_error_t err = json_find_top_level(json, json_len, key, &sl);
    if (err == OWO_ERR_NOT_FOUND) {
        if (present_out != NULL) *present_out = false;
        return OWO_OK;
    }
    if (err != OWO_OK) {
        return err;
    }
    if (sl.len == 4u && memcmp(sl.start, "true", 4u) == 0) {
        *val_out = true;
    } else if (sl.len == 5u && memcmp(sl.start, "false", 5u) == 0) {
        *val_out = false;
    } else {
        return OWO_ERR_INVALID_ARG;
    }
    if (present_out != NULL) *present_out = true;
    return OWO_OK;
}

static int b64_val(char c) {
    if (c >= 'A' && c <= 'Z') return c - 'A';
    if (c >= 'a' && c <= 'z') return 26 + (c - 'a');
    if (c >= '0' && c <= '9') return 52 + (c - '0');
    if (c == '+') return 62;
    if (c == '/') return 63;
    return -1;
}

static owo_error_t base64_decode(
    const char *in,
    size_t in_len,
    uint8_t *out,
    size_t out_cap,
    size_t *out_len) {
    if (in_len == 0u) {
        *out_len = 0u;
        return OWO_OK;
    }
    if ((in_len % 4u) != 0u) {
        return OWO_ERR_INVALID_ARG;
    }
    size_t w = 0u;
    for (size_t i = 0u; i < in_len; i += 4u) {
        int v0 = b64_val(in[i]);
        int v1 = b64_val(in[i + 1u]);
        bool pad2 = (in[i + 2u] == '=');
        bool pad3 = (in[i + 3u] == '=');
        int v2 = pad2 ? 0 : b64_val(in[i + 2u]);
        int v3 = pad3 ? 0 : b64_val(in[i + 3u]);
        if (v0 < 0 || v1 < 0 || v2 < 0 || v3 < 0 || (pad2 && !pad3)) {
            return OWO_ERR_INVALID_ARG;
        }
        if ((pad2 || pad3) && (i + 4u != in_len)) {
            return OWO_ERR_INVALID_ARG;
        }
        uint32_t triple = ((uint32_t)v0 << 18u) | ((uint32_t)v1 << 12u) |
                          ((uint32_t)v2 << 6u) | (uint32_t)v3;
        if (w >= out_cap) return OWO_ERR_PAYLOAD_TOO_LARGE;
        out[w++] = (uint8_t)((triple >> 16u) & 0xFFu);
        if (!pad2) {
            if (w >= out_cap) return OWO_ERR_PAYLOAD_TOO_LARGE;
            out[w++] = (uint8_t)((triple >> 8u) & 0xFFu);
        }
        if (!pad3) {
            if (w >= out_cap) return OWO_ERR_PAYLOAD_TOO_LARGE;
            out[w++] = (uint8_t)(triple & 0xFFu);
        }
    }
    *out_len = w;
    return OWO_OK;
}

/* --- Checked response formatting & JSON string sanitization --- */

static uint32_t engine_now_ms(const owo_protocol_engine_t *engine) {
    return (engine->runtime.now_ms != NULL) ? engine->runtime.now_ms(engine->runtime.ctx) : 0u;
}

static bool engine_is_audio_ready(const owo_protocol_engine_t *engine) {
    if (engine->runtime.is_audio_ready != NULL) {
        return engine->runtime.is_audio_ready(engine->runtime.ctx);
    }
    return owo_audio_sequencer_is_ready(&engine->audio_seq);
}

static owo_error_t engine_stop_foley(owo_protocol_engine_t *engine) {
    if (engine->runtime.stop_foley != NULL) {
        engine->runtime.stop_foley(engine->runtime.ctx);
        return OWO_OK;
    }
    return owo_audio_sequencer_end_playback(&engine->audio_seq);
}

static bool parse_asset_kind_str(const char *kind_str, owo_asset_kind_t *kind_out) {
    if (strcmp(kind_str, "avatar") == 0) {
        *kind_out = OWO_ASSET_KIND_AVATAR;
        return true;
    }
    if (strcmp(kind_str, "foley_wav") == 0) {
        *kind_out = OWO_ASSET_KIND_FOLEY_WAV;
        return true;
    }
    return false;
}

static void abort_active_upload(owo_protocol_engine_t *engine) {
    if (engine == NULL || !engine->upload_session.active) {
        return;
    }
    if (engine->storage.abort_asset_upload != NULL) {
        engine->storage.abort_asset_upload(
            engine->storage.ctx,
            engine->upload_session.asset_id,
            engine->upload_session.kind);
    }
    memset(&engine->upload_session, 0, sizeof(engine->upload_session));
}

static void json_escape_copy(const char *src, char *dst, size_t dst_cap) {
    if (dst_cap == 0u) return;
    if (src == NULL) {
        dst[0] = '\0';
        return;
    }
    size_t w = 0u;
    for (const char *p = src; *p != '\0' && w + 2u < dst_cap; p++) {
        unsigned char uc = (unsigned char)*p;
        if (*p == '"' || *p == '\\') {
            dst[w++] = '\\';
            dst[w++] = *p;
        } else if (uc < 0x20u) {
            dst[w++] = '_';
        } else {
            dst[w++] = *p;
        }
    }
    dst[w] = '\0';
}

static owo_error_t checked_append_fmt(char *buf, size_t cap, size_t *pos_io, const char *fmt, ...) {
    if (*pos_io >= cap) {
        return OWO_ERR_OVERFLOW;
    }
    va_list args;
    va_start(args, fmt);
    int n = vsnprintf(buf + *pos_io, cap - *pos_io, fmt, args);
    va_end(args);
    if (n < 0 || (size_t)n >= cap - *pos_io) {
        return OWO_ERR_OVERFLOW;
    }
    *pos_io += (size_t)n;
    return OWO_OK;
}

static owo_error_t pack_fmt_response(const cmd_ctx_t *ctx, const char *fmt, ...) {
    char *buf = ctx->engine->resp_json_buf;
    size_t cap = sizeof(ctx->engine->resp_json_buf);
    va_list args;
    va_start(args, fmt);
    int n = vsnprintf(buf, cap, fmt, args);
    va_end(args);
    if (n < 0 || (size_t)n >= cap) {
        return OWO_ERR_OVERFLOW;
    }
    return owo_frame_pack_wire(
        OWO_FRAME_RESPONSE,
        ctx->seq,
        (const uint8_t *)buf,
        (size_t)n,
        ctx->wire_out,
        ctx->wire_cap,
        ctx->wire_len_out);
}

static owo_error_t pack_error_response(
    owo_protocol_engine_t *engine,
    uint16_t seq,
    const char *cmd,
    owo_error_t err_code,
    const char *detail,
    uint8_t *wire_out,
    size_t wire_cap,
    size_t *wire_len_out) {
    char safe_cmd[96];
    char safe_detail[160];
    json_escape_copy(cmd != NULL ? cmd : "frame", safe_cmd, sizeof(safe_cmd));
    json_escape_copy(detail != NULL ? detail : "request failed", safe_detail, sizeof(safe_detail));

    cmd_ctx_t ctx = {engine, seq, NULL, 0u, wire_out, wire_cap, wire_len_out};
    return pack_fmt_response(
        &ctx,
        "{\"ok\":false,\"cmd\":\"%s\",\"code\":%d,\"err\":\"%s\",\"message\":\"%s\"}",
        safe_cmd,
        (int)err_code,
        owo_error_name(err_code),
        safe_detail);
}

static owo_error_t ctx_err(const cmd_ctx_t *ctx, const char *cmd, owo_error_t code, const char *msg) {
    return pack_error_response(ctx->engine, ctx->seq, cmd, code, msg, ctx->wire_out, ctx->wire_cap, ctx->wire_len_out);
}

static owo_error_t format_rgb_hex_checked(owo_rgb_color_t color, char out[8]) {
    return owo_rgb_format_hex_color(color, out, 8u);
}

static owo_error_t trigger_foley_clip(
    owo_protocol_engine_t *engine,
    const char *clip_id,
    uint8_t effective_volume,
    bool *played_out) {
    *played_out = false;
    if (!owo_asset_id_is_valid(clip_id)) {
        return OWO_ERR_INVALID_ARG;
    }
    bool exists = owo_foley_is_builtin_clip(clip_id);
    if (!exists && engine->storage.asset_exists != NULL) {
        exists = engine->storage.asset_exists(engine->storage.ctx, clip_id, OWO_ASSET_KIND_FOLEY_WAV);
    }
    if (!exists) {
        return OWO_ERR_NOT_FOUND;
    }
    if (engine->config.audio_muted || effective_volume == 0u) {
        return OWO_OK;
    }
    if (!engine_is_audio_ready(engine)) {
        return OWO_ERR_AUDIO_NOT_READY;
    }
    if (engine->runtime.play_foley != NULL) {
        owo_error_t err = engine->runtime.play_foley(engine->runtime.ctx, clip_id, effective_volume);
        if (err != OWO_OK) {
            return err;
        }
    }
    *played_out = true;
    return OWO_OK;
}

/* --- Per-command handlers --- */

static owo_error_t cmd_hello(const cmd_ctx_t *ctx, const char *cmd) {
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"%s\",\"code\":0,\"protocol_version\":%u,"
        "\"fw_version\":\"%s\",\"hw_rev\":\"%s\",\"board\":\"%s\","
        "\"capabilities\":[\"display_rm690b0\",\"audio_max98357a_300hz_hpf\","
        "\"rgb_sk6812_6x\",\"telemetry_state\",\"factory_wipe\"]}",
        cmd,
        (unsigned)OWO_PROTOCOL_VERSION_V1,
        OWO_FIRMWARE_VERSION_STR,
        OWO_HW_REV_STR,
        OWO_BOARD_NAME);
}

static owo_error_t cmd_device_info(const cmd_ctx_t *ctx, const char *cmd) {
    owo_protocol_engine_t *e = ctx->engine;
    char rgb_hex[8];
    owo_error_t err = format_rgb_hex_checked(e->config.rgb.color, rgb_hex);
    if (err != OWO_OK) {
        return ctx_err(ctx, cmd, err, "rgb color format failed");
    }
    bool pad_docked = (e->runtime.read_pad_docked != NULL) ? e->runtime.read_pad_docked(e->runtime.ctx) : false;
    uint32_t free_kb = (e->storage.free_storage_kb != NULL) ? e->storage.free_storage_kb(e->storage.ctx) : 0u;
    size_t asset_count = 0u;
    if (e->storage.list_assets != NULL) {
        owo_asset_meta_t tmp[OWO_ASSET_MAX_LIST];
        err = e->storage.list_assets(e->storage.ctx, tmp, OWO_ASSET_MAX_LIST, &asset_count);
        if (err != OWO_OK) {
            return ctx_err(ctx, cmd, err, "asset count query failed");
        }
    }
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"%s\",\"code\":0,\"protocol_version\":%u,"
        "\"fw_version\":\"%s\",\"hw_rev\":\"%s\",\"board\":\"%s\","
        "\"display_width\":%u,\"display_height\":%u,"
        "\"active_avatar\":\"%s\",\"card_active\":%s,"
        "\"amoled_brightness\":%u,\"audio_volume\":%u,\"audio_muted\":%s,"
        "\"audio_rail_ready\":%s,\"audio_hpf_hz\":%u,\"audio_gain_db\":%u,"
        "\"rgb_mode\":\"%s\",\"rgb_color\":\"%s\",\"rgb_brightness\":%u,\"rgb_speed\":%u,"
        "\"rgb_cap_ma\":%u,\"rgb_est_ma\":%u,\"pad_docked\":%s,"
        "\"wifi_configured\":%s,\"user_asset_count\":%zu,"
        "\"free_storage_kb\":%u,\"uptime_ms\":%u}",
        cmd,
        (unsigned)OWO_PROTOCOL_VERSION_V1,
        OWO_FIRMWARE_VERSION_STR,
        OWO_HW_REV_STR,
        OWO_BOARD_NAME,
        (unsigned)OWO_DISPLAY_WIDTH,
        (unsigned)OWO_DISPLAY_HEIGHT,
        owo_avatar_state_to_string(e->avatar_sm.current_state),
        e->status_card.active ? "true" : "false",
        (unsigned)e->config.amoled_brightness,
        (unsigned)e->config.audio_volume,
        e->config.audio_muted ? "true" : "false",
        engine_is_audio_ready(e) ? "true" : "false",
        (unsigned)OWO_AUDIO_HPF_CUTOFF_HZ,
        (unsigned)OWO_AUDIO_HW_GAIN_DB,
        owo_rgb_mode_to_string(e->config.rgb.mode),
        rgb_hex,
        (unsigned)e->config.rgb.brightness_percent,
        (unsigned)e->config.rgb.speed_percent,
        (unsigned)e->config.rgb.cap_ma,
        (unsigned)e->last_rgb_frame.estimated_ma,
        pad_docked ? "true" : "false",
        e->config.wifi_configured ? "true" : "false",
        asset_count,
        (unsigned)free_kb,
        (unsigned)engine_now_ms(e));
}

static owo_error_t cmd_avatar_set(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    char state_str[24];
    bool has_state = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "state", state_str, sizeof(state_str), &has_state);
    if (err != OWO_OK || !has_state) {
        return ctx_err(ctx, "avatar.set", OWO_ERR_INVALID_ARG, "missing state");
    }
    owo_avatar_state_t state = OWO_AVATAR_IDLE;
    err = owo_avatar_state_from_string(state_str, &state);
    if (err != OWO_OK) {
        return ctx_err(ctx, "avatar.set", err, "invalid avatar state");
    }

    char subtitle[OWO_AVATAR_SUBTITLE_MAX + 1u] = "";
    bool has_sub = false;
    err = json_get_string(ctx->json, ctx->json_len, "subtitle", subtitle, sizeof(subtitle), &has_sub);
    if (err != OWO_OK) {
        return ctx_err(ctx, "avatar.set", err, "invalid subtitle");
    }

    int64_t duration_i64 = 0;
    bool has_dur = false;
    err = json_get_int_range(ctx->json, ctx->json_len, "duration_ms", 0, OWO_TIMER_MAX_DURATION_MS, &duration_i64, &has_dur);
    if (err != OWO_OK) {
        return ctx_err(ctx, "avatar.set", OWO_ERR_INVALID_ARG, "invalid duration_ms");
    }

    char foley_clip[OWO_ASSET_ID_MAX + 1u] = "";
    bool has_foley = false;
    err = json_get_string(ctx->json, ctx->json_len, "foley", foley_clip, sizeof(foley_clip), &has_foley);
    if (err != OWO_OK) {
        return ctx_err(ctx, "avatar.set", err, "invalid foley clip id");
    }

    /* Checks before effects (PROG-064): stage avatar transition before audio side effect. */
    owo_avatar_sm_t next_sm = e->avatar_sm;
    uint32_t now = engine_now_ms(e);
    err = owo_avatar_sm_set(&next_sm, state, has_sub ? subtitle : NULL, has_dur ? (uint32_t)duration_i64 : 0u, now);
    if (err != OWO_OK) {
        return ctx_err(ctx, "avatar.set", err, "avatar transition failed");
    }

    bool foley_played = false;
    if (has_foley && foley_clip[0] != '\0') {
        err = trigger_foley_clip(e, foley_clip, e->config.audio_volume, &foley_played);
        if (err != OWO_OK) {
            return ctx_err(ctx, "avatar.set", err, "foley clip failed");
        }
    }

    e->avatar_sm = next_sm;
    e->display_dirty = true;
    (void)owo_protocol_refresh_rgb(e, now);
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"avatar.set\",\"code\":0,\"active_avatar\":\"%s\",\"foley_played\":%s}",
        owo_avatar_state_to_string(e->avatar_sm.current_state),
        foley_played ? "true" : "false");
}

static owo_error_t cmd_anim_play(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    char asset_id[OWO_ASSET_ID_MAX + 1u];
    bool has_id = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "asset_id", asset_id, sizeof(asset_id), &has_id);
    if (err != OWO_OK || !has_id || !owo_asset_id_is_valid(asset_id)) {
        return ctx_err(ctx, "anim.play", OWO_ERR_INVALID_ARG, "invalid asset_id");
    }
    int64_t duration_i64 = 0;
    bool has_dur = false;
    err = json_get_int_range(ctx->json, ctx->json_len, "duration_ms", 0, OWO_TIMER_MAX_DURATION_MS, &duration_i64, &has_dur);
    if (err != OWO_OK) {
        return ctx_err(ctx, "anim.play", OWO_ERR_INVALID_ARG, "invalid duration_ms");
    }
    bool loop = false;
    bool has_loop = false;
    err = json_get_bool(ctx->json, ctx->json_len, "loop", &loop, &has_loop);
    if (err != OWO_OK) {
        return ctx_err(ctx, "anim.play", err, "invalid loop flag");
    }
    if (e->storage.asset_exists != NULL &&
        !e->storage.asset_exists(e->storage.ctx, asset_id, OWO_ASSET_KIND_AVATAR)) {
        return ctx_err(ctx, "anim.play", OWO_ERR_NOT_FOUND, "animation asset not found");
    }
    err = owo_avatar_sm_play_anim(&e->avatar_sm, asset_id, has_dur ? (uint32_t)duration_i64 : 0u, loop, engine_now_ms(e));
    if (err != OWO_OK) {
        return ctx_err(ctx, "anim.play", err, "anim play failed");
    }
    e->display_dirty = true;
    return pack_fmt_response(ctx, "{\"ok\":true,\"cmd\":\"anim.play\",\"code\":0,\"asset_id\":\"%s\"}", asset_id);
}

static owo_error_t cmd_foley_play(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    char clip_id[OWO_ASSET_ID_MAX + 1u];
    bool has_clip = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "clip_id", clip_id, sizeof(clip_id), &has_clip);
    if (err != OWO_OK || !has_clip) {
        return ctx_err(ctx, "foley.play", OWO_ERR_INVALID_ARG, "missing clip_id");
    }
    int64_t vol_i64 = (int64_t)e->config.audio_volume;
    bool has_vol = false;
    err = json_get_int_range(ctx->json, ctx->json_len, "volume", 0, OWO_AUDIO_VOLUME_MAX, &vol_i64, &has_vol);
    if (err != OWO_OK) {
        return ctx_err(ctx, "foley.play", OWO_ERR_INVALID_ARG, "volume must be 0..100");
    }
    bool played = false;
    err = trigger_foley_clip(e, clip_id, (uint8_t)vol_i64, &played);
    if (err != OWO_OK) {
        return ctx_err(ctx, "foley.play", err, "foley playback rejected");
    }
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"foley.play\",\"code\":0,\"clip_id\":\"%s\","
        "\"played\":%s,\"muted\":%s,\"effective_volume\":%u}",
        clip_id,
        played ? "true" : "false",
        e->config.audio_muted ? "true" : "false",
        (unsigned)vol_i64);
}

static owo_error_t cmd_foley_stop(const cmd_ctx_t *ctx) {
    owo_error_t err = engine_stop_foley(ctx->engine);
    if (err != OWO_OK) {
        return ctx_err(ctx, "foley.stop", err, "audio stop failed");
    }
    return pack_fmt_response(ctx, "{\"ok\":true,\"cmd\":\"foley.stop\",\"code\":0}");
}

static owo_error_t cmd_foley_mute(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    bool muted = false;
    bool has_muted = false;
    owo_error_t err = json_get_bool(ctx->json, ctx->json_len, "muted", &muted, &has_muted);
    if (err != OWO_OK || !has_muted) {
        return ctx_err(ctx, "foley.mute", OWO_ERR_INVALID_ARG, "missing muted boolean");
    }
    /* Checks before effects (PROG-064): persist config copy before mutating state. */
    owo_device_config_t next = e->config;
    next.audio_muted = muted;
    if (e->storage.save_config != NULL) {
        err = e->storage.save_config(e->storage.ctx, &next);
        if (err != OWO_OK) {
            return ctx_err(ctx, "foley.mute", err, "failed saving mute state");
        }
    }
    e->config.audio_muted = muted;
    if (muted) {
        (void)engine_stop_foley(e);
    }
    return pack_fmt_response(ctx, "{\"ok\":true,\"cmd\":\"foley.mute\",\"code\":0,\"audio_muted\":%s}", muted ? "true" : "false");
}

static owo_error_t cmd_card_show(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    char title[OWO_CARD_TITLE_MAX + 1u];
    bool has_title = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "title", title, sizeof(title), &has_title);
    if (err != OWO_OK || !has_title) {
        return ctx_err(ctx, "card.show", OWO_ERR_INVALID_ARG, "missing title");
    }
    int64_t progress_i64 = -1;
    bool has_progress = false;
    err = json_get_int_range(ctx->json, ctx->json_len, "progress", -1, OWO_PERCENT_MAX, &progress_i64, &has_progress);
    if (err != OWO_OK) {
        return ctx_err(ctx, "card.show", OWO_ERR_INVALID_ARG, "progress must be -1..100");
    }
    owo_rgb_color_t accent = owo_avatar_accent_color(OWO_AVATAR_IDLE);
    char accent_hex[16];
    bool has_accent = false;
    err = json_get_string(ctx->json, ctx->json_len, "accent", accent_hex, sizeof(accent_hex), &has_accent);
    if (err != OWO_OK || (has_accent && owo_rgb_parse_hex_color(accent_hex, &accent) != OWO_OK)) {
        return ctx_err(ctx, "card.show", OWO_ERR_INVALID_ARG, "invalid accent hex color");
    }
    char mono[OWO_CARD_MONO_MAX + 1u] = "";
    bool has_mono = false;
    err = json_get_string(ctx->json, ctx->json_len, "mono_snippet", mono, sizeof(mono), &has_mono);
    if (err != OWO_OK) {
        return ctx_err(ctx, "card.show", err, "invalid mono_snippet");
    }

    char line_bufs[OWO_CARD_MAX_LINES][OWO_CARD_LINE_MAX + 1u];
    const char *line_ptrs[OWO_CARD_MAX_LINES];
    size_t line_count = 0u;
    json_slice_t lines_slice;
    err = json_find_top_level(ctx->json, ctx->json_len, "lines", &lines_slice);
    if (err == OWO_OK) {
        if (lines_slice.len < 2u || lines_slice.start[0] != '[' || lines_slice.start[lines_slice.len - 1u] != ']') {
            return ctx_err(ctx, "card.show", OWO_ERR_INVALID_ARG, "lines must be array");
        }
        const char *p = skip_ws(lines_slice.start + 1u, lines_slice.start + lines_slice.len - 1u);
        const char *end = lines_slice.start + lines_slice.len - 1u;
        while (p < end) {
            const char *elem_start = p;
            if (!skip_json_string(&p, end)) {
                return ctx_err(ctx, "card.show", OWO_ERR_INVALID_ARG, "lines elements must be strings");
            }
            if (line_count >= OWO_CARD_MAX_LINES) {
                return ctx_err(ctx, "card.show", OWO_ERR_INVALID_ARG, "too many card lines");
            }
            json_slice_t elem = {elem_start, (size_t)(p - elem_start)};
            err = json_parse_string_slice(elem, line_bufs[line_count], sizeof(line_bufs[line_count]));
            if (err != OWO_OK) {
                return ctx_err(ctx, "card.show", err, "card line too long");
            }
            line_ptrs[line_count] = line_bufs[line_count];
            line_count++;
            p = skip_ws(p, end);
            if (p < end) {
                if (*p != ',') {
                    return ctx_err(ctx, "card.show", OWO_ERR_FRAMING, "malformed lines array");
                }
                p = skip_ws(p + 1u, end);
                if (p >= end) {
                    return ctx_err(ctx, "card.show", OWO_ERR_FRAMING, "trailing comma in lines");
                }
            }
        }
    } else if (err != OWO_ERR_NOT_FOUND) {
        return ctx_err(ctx, "card.show", err, "malformed json");
    }

    err = owo_status_card_set(&e->status_card, title, line_ptrs, line_count, (int32_t)progress_i64, accent, has_mono ? mono : NULL);
    if (err != OWO_OK) {
        return ctx_err(ctx, "card.show", err, "invalid status card");
    }
    e->display_dirty = true;
    return pack_fmt_response(ctx, "{\"ok\":true,\"cmd\":\"card.show\",\"code\":0,\"card_active\":true}");
}

static owo_error_t cmd_card_clear(const cmd_ctx_t *ctx) {
    owo_status_card_clear(&ctx->engine->status_card);
    ctx->engine->display_dirty = true;
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"card.clear\",\"code\":0,\"card_active\":false,\"active_avatar\":\"%s\"}",
        owo_avatar_state_to_string(ctx->engine->avatar_sm.current_state));
}

static owo_error_t cmd_rgb_set(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    owo_rgb_config_t next_rgb = e->config.rgb;
    char mode_str[24];
    bool has_mode = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "mode", mode_str, sizeof(mode_str), &has_mode);
    if (err != OWO_OK || !has_mode) {
        return ctx_err(ctx, "rgb.set", OWO_ERR_INVALID_ARG, "missing rgb mode");
    }
    err = owo_rgb_mode_from_string(mode_str, &next_rgb.mode);
    if (err != OWO_OK) {
        return ctx_err(ctx, "rgb.set", err, "invalid rgb mode");
    }

    char color_hex[16];
    bool has_color = false;
    err = json_get_string(ctx->json, ctx->json_len, "color", color_hex, sizeof(color_hex), &has_color);
    if (err != OWO_OK || (has_color && owo_rgb_parse_hex_color(color_hex, &next_rgb.color) != OWO_OK)) {
        return ctx_err(ctx, "rgb.set", OWO_ERR_INVALID_ARG, "invalid rgb hex color");
    }

    int64_t bright_i64 = (int64_t)next_rgb.brightness_percent;
    bool has_bright = false;
    err = json_get_int_range(ctx->json, ctx->json_len, "brightness", 0, OWO_PERCENT_MAX, &bright_i64, &has_bright);
    if (err != OWO_OK) {
        return ctx_err(ctx, "rgb.set", OWO_ERR_INVALID_ARG, "brightness must be 0..100");
    }
    next_rgb.brightness_percent = (uint8_t)bright_i64;

    int64_t speed_i64 = (int64_t)next_rgb.speed_percent;
    bool has_speed = false;
    err = json_get_int_range(ctx->json, ctx->json_len, "speed", 0, OWO_PERCENT_MAX, &speed_i64, &has_speed);
    if (err != OWO_OK) {
        return ctx_err(ctx, "rgb.set", OWO_ERR_INVALID_ARG, "speed must be 0..100");
    }
    next_rgb.speed_percent = (uint8_t)speed_i64;

    e->config.rgb = next_rgb;
    err = owo_protocol_refresh_rgb(e, engine_now_ms(e));
    if (err != OWO_OK) {
        return ctx_err(ctx, "rgb.set", err, "rgb render failed");
    }
    char hex_out[8];
    err = format_rgb_hex_checked(e->config.rgb.color, hex_out);
    if (err != OWO_OK) {
        return ctx_err(ctx, "rgb.set", err, "rgb hex format failed");
    }
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"rgb.set\",\"code\":0,\"rgb_mode\":\"%s\","
        "\"rgb_color\":\"%s\",\"rgb_brightness\":%u,\"rgb_speed\":%u,\"rgb_cap_ma\":%u,"
        "\"rgb_est_ma\":%u,\"clamped\":%s}",
        owo_rgb_mode_to_string(e->config.rgb.mode),
        hex_out,
        (unsigned)e->config.rgb.brightness_percent,
        (unsigned)e->config.rgb.speed_percent,
        (unsigned)e->config.rgb.cap_ma,
        (unsigned)e->last_rgb_frame.estimated_ma,
        e->last_rgb_frame.was_clamped ? "true" : "false");
}

static owo_error_t cmd_asset_upload(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    char asset_id[OWO_ASSET_ID_MAX + 1u];
    char kind_str[24];
    bool has_id = false, has_kind = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "asset_id", asset_id, sizeof(asset_id), &has_id);
    if (err != OWO_OK || !has_id || !owo_asset_id_is_valid(asset_id)) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_INVALID_ARG, "invalid asset_id");
    }
    if (owo_foley_is_builtin_clip(asset_id)) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_INVALID_ARG, "cannot overwrite builtin clip");
    }
    err = json_get_string(ctx->json, ctx->json_len, "kind", kind_str, sizeof(kind_str), &has_kind);
    if (err != OWO_OK || !has_kind) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_INVALID_ARG, "missing asset kind");
    }
    owo_asset_kind_t kind = OWO_ASSET_KIND_AVATAR;
    if (!parse_asset_kind_str(kind_str, &kind)) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_UNSUPPORTED_FORMAT, "unsupported asset kind");
    }

    int64_t offset_i64 = 0, total_i64 = 0;
    bool has_off = false, has_tot = false;
    err = json_get_int_range(ctx->json, ctx->json_len, "offset", 0, (int64_t)OWO_AUDIO_MAX_WAV_BYTES, &offset_i64, &has_off);
    if (err != OWO_OK || !has_off) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_INVALID_ARG, "invalid offset");
    }
    err = json_get_int_range(ctx->json, ctx->json_len, "total_size", INT64_MIN, INT64_MAX, &total_i64, &has_tot);
    if (err != OWO_OK || !has_tot || total_i64 <= 0) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_INVALID_ARG, "total_size must be positive");
    }
    if (total_i64 > (int64_t)OWO_AUDIO_MAX_WAV_BYTES) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_PAYLOAD_TOO_LARGE, "asset exceeds 256 KiB limit");
    }

    bool is_final = false;
    bool has_final = false;
    err = json_get_bool(ctx->json, ctx->json_len, "final", &is_final, &has_final);
    if (err != OWO_OK) {
        return ctx_err(ctx, "asset.upload", err, "invalid final flag");
    }

    bool has_data = false;
    err = json_get_string(ctx->json, ctx->json_len, "data_b64", e->upload_b64_buf, sizeof(e->upload_b64_buf), &has_data);
    if (err != OWO_OK || !has_data) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_INVALID_ARG, "missing or oversized data_b64");
    }

    size_t chunk_len = 0u;
    err = base64_decode(e->upload_b64_buf, strlen(e->upload_b64_buf), e->upload_raw_buf, sizeof(e->upload_raw_buf), &chunk_len);
    if (err != OWO_OK) {
        return ctx_err(ctx, "asset.upload", err, "invalid base64 data");
    }
    if (chunk_len == 0u) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_INVALID_ARG, "empty upload chunk");
    }
    uint64_t next_offset = (uint64_t)offset_i64 + (uint64_t)chunk_len;
    if (next_offset > (uint64_t)total_i64) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_OVERFLOW, "chunk exceeds total_size");
    }
    if (is_final != (next_offset == (uint64_t)total_i64)) {
        return ctx_err(ctx, "asset.upload", OWO_ERR_FRAMING, "final flag must match total_size completion");
    }
    /* Validate WAV header on chunk 0 for BOTH single-chunk and multi-chunk Foley uploads. */
    if (kind == OWO_ASSET_KIND_FOLEY_WAV && offset_i64 == 0) {
        owo_wav_info_t wav_info;
        err = owo_wav_parse_header(e->upload_raw_buf, chunk_len, (size_t)total_i64, &wav_info);
        if (err != OWO_OK) {
            return ctx_err(ctx, "asset.upload", err, "invalid mono 16-bit PCM WAV");
        }
    }

    /* Enforce contiguous chunk sequencing from offset 0 (checks before effects, PROG-064). */
    if (offset_i64 > 0) {
        if (!e->upload_session.active ||
            strcmp(e->upload_session.asset_id, asset_id) != 0 ||
            e->upload_session.kind != kind ||
            e->upload_session.total_size != (uint32_t)total_i64 ||
            e->upload_session.expected_offset != (uint32_t)offset_i64) {
            return ctx_err(ctx, "asset.upload", OWO_ERR_FRAMING, "upload chunk offset must be contiguous from offset 0");
        }
    } else if (e->upload_session.active) {
        /* Clean up any abandoned prior upload .tmp before starting a fresh offset-0 transfer. */
        if (strcmp(e->upload_session.asset_id, asset_id) != 0 || e->upload_session.kind != kind) {
            abort_active_upload(e);
        } else {
            memset(&e->upload_session, 0, sizeof(e->upload_session));
        }
    }

    if (is_final && kind == OWO_ASSET_KIND_FOLEY_WAV) {
        /* Stop active WAV playback before renaming over an audio file in SPIFFS. */
        (void)engine_stop_foley(e);
    }

    if (e->storage.write_asset_chunk != NULL) {
        err = e->storage.write_asset_chunk(
            e->storage.ctx,
            asset_id,
            kind,
            (uint32_t)offset_i64,
            (uint32_t)total_i64,
            e->upload_raw_buf,
            chunk_len,
            is_final);
        if (err != OWO_OK) {
            if (e->storage.abort_asset_upload != NULL) {
                e->storage.abort_asset_upload(e->storage.ctx, asset_id, kind);
            }
            memset(&e->upload_session, 0, sizeof(e->upload_session));
            return ctx_err(ctx, "asset.upload", err, "asset write failed");
        }
    }

    if (is_final) {
        memset(&e->upload_session, 0, sizeof(e->upload_session));
    } else {
        e->upload_session.active = true;
        size_t id_len = strlen(asset_id);
        memcpy(e->upload_session.asset_id, asset_id, id_len + 1u);
        e->upload_session.kind = kind;
        e->upload_session.total_size = (uint32_t)total_i64;
        e->upload_session.expected_offset = (uint32_t)offset_i64 + (uint32_t)chunk_len;
        e->upload_session.last_chunk_ms = engine_now_ms(e);
    }
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"asset.upload\",\"code\":0,\"asset_id\":\"%s\","
        "\"bytes_written\":%zu,\"complete\":%s}",
        asset_id,
        chunk_len,
        is_final ? "true" : "false");
}

static owo_error_t cmd_asset_list(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    owo_asset_meta_t items[OWO_ASSET_MAX_LIST];
    size_t count = 0u;
    if (e->storage.list_assets != NULL) {
        owo_error_t err = e->storage.list_assets(e->storage.ctx, items, OWO_ASSET_MAX_LIST, &count);
        if (err != OWO_OK) {
            return ctx_err(ctx, "asset.list", err, "asset list failed");
        }
    }
    char *buf = e->resp_json_buf;
    size_t cap = sizeof(e->resp_json_buf);
    size_t pos = 0u;
    owo_error_t err = checked_append_fmt(buf, cap, &pos, "{\"ok\":true,\"cmd\":\"asset.list\",\"code\":0,\"assets\":[");
    for (size_t i = 0u; err == OWO_OK && i < count; i++) {
        err = checked_append_fmt(
            buf,
            cap,
            &pos,
            "%s{\"asset_id\":\"%s\",\"kind\":\"%s\",\"size\":%u}",
            (i > 0u) ? "," : "",
            items[i].asset_id,
            (items[i].kind == OWO_ASSET_KIND_FOLEY_WAV) ? "foley_wav" : "avatar",
            (unsigned)items[i].size_bytes);
    }
    if (err == OWO_OK) {
        err = checked_append_fmt(buf, cap, &pos, "]}");
    }
    if (err != OWO_OK) {
        return ctx_err(ctx, "asset.list", OWO_ERR_OVERFLOW, "asset list exceeded response buffer");
    }
    return owo_frame_pack_wire(
        OWO_FRAME_RESPONSE, ctx->seq, (const uint8_t *)buf, pos, ctx->wire_out, ctx->wire_cap, ctx->wire_len_out);
}

static owo_error_t cmd_asset_delete(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    char asset_id[OWO_ASSET_ID_MAX + 1u];
    bool has_id = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "asset_id", asset_id, sizeof(asset_id), &has_id);
    if (err != OWO_OK || !has_id || !owo_asset_id_is_valid(asset_id)) {
        return ctx_err(ctx, "asset.delete", OWO_ERR_INVALID_ARG, "invalid asset_id");
    }

    char kind_str[24];
    bool has_kind = false;
    owo_asset_kind_t kind = OWO_ASSET_KIND_AVATAR;
    err = json_get_string(ctx->json, ctx->json_len, "kind", kind_str, sizeof(kind_str), &has_kind);
    if (err != OWO_OK) {
        return ctx_err(ctx, "asset.delete", OWO_ERR_INVALID_ARG, "invalid asset kind");
    }
    if (has_kind && !parse_asset_kind_str(kind_str, &kind)) {
        return ctx_err(ctx, "asset.delete", OWO_ERR_UNSUPPORTED_FORMAT, "unsupported asset kind");
    }

    if (!has_kind || kind == OWO_ASSET_KIND_FOLEY_WAV) {
        /* Ensure audio task closes any open SPIFFS WAV FILE* before unlinking. */
        (void)engine_stop_foley(e);
    }

    if (e->storage.delete_asset != NULL) {
        err = e->storage.delete_asset(e->storage.ctx, asset_id, has_kind, kind);
        if (err != OWO_OK) {
            return ctx_err(ctx, "asset.delete", err, "asset delete failed");
        }
    }
    return pack_fmt_response(ctx, "{\"ok\":true,\"cmd\":\"asset.delete\",\"code\":0,\"asset_id\":\"%s\"}", asset_id);
}

static owo_error_t cmd_config(const cmd_ctx_t *ctx, const char *cmd, bool is_set) {
    owo_protocol_engine_t *e = ctx->engine;
    if (is_set) {
        owo_device_config_t next = e->config;
        int64_t i64 = 0;
        bool present = false;
        owo_error_t err = OWO_OK;

        err = json_get_int_range(ctx->json, ctx->json_len, "amoled_brightness", 0, OWO_BRIGHTNESS_MAX, &i64, &present);
        if (err != OWO_OK) return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "amoled_brightness must be 0..255");
        if (present) next.amoled_brightness = (uint8_t)i64;

        err = json_get_int_range(ctx->json, ctx->json_len, "audio_volume", 0, OWO_AUDIO_VOLUME_MAX, &i64, &present);
        if (err != OWO_OK) return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "audio_volume must be 0..100");
        if (present) next.audio_volume = (uint8_t)i64;

        bool bval = false;
        err = json_get_bool(ctx->json, ctx->json_len, "audio_muted", &bval, &present);
        if (err != OWO_OK) return ctx_err(ctx, cmd, err, "invalid audio_muted");
        if (present) next.audio_muted = bval;

        err = json_get_int_range(ctx->json, ctx->json_len, "rgb_brightness", 0, OWO_PERCENT_MAX, &i64, &present);
        if (err != OWO_OK) return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "rgb_brightness must be 0..100");
        if (present) next.rgb.brightness_percent = (uint8_t)i64;

        err = json_get_int_range(ctx->json, ctx->json_len, "rgb_speed", 0, OWO_PERCENT_MAX, &i64, &present);
        if (err != OWO_OK) return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "rgb_speed must be 0..100");
        if (present) next.rgb.speed_percent = (uint8_t)i64;

        err = json_get_int_range(ctx->json, ctx->json_len, "rgb_cap_ma", OWO_RGB_MIN_CAP_MA, OWO_RGB_HARD_MAX_CAP_MA, &i64, &present);
        if (err != OWO_OK) return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "rgb_cap_ma must be 50..200");
        if (present) next.rgb.cap_ma = (uint16_t)i64;

        char tmp_str[24];
        err = json_get_string(ctx->json, ctx->json_len, "rgb_mode", tmp_str, sizeof(tmp_str), &present);
        if (err != OWO_OK || (present && owo_rgb_mode_from_string(tmp_str, &next.rgb.mode) != OWO_OK)) {
            return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "invalid rgb_mode");
        }

        err = json_get_string(ctx->json, ctx->json_len, "rgb_color", tmp_str, sizeof(tmp_str), &present);
        if (err != OWO_OK || (present && owo_rgb_parse_hex_color(tmp_str, &next.rgb.color) != OWO_OK)) {
            return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "invalid rgb_color");
        }

        err = json_get_string(ctx->json, ctx->json_len, "default_avatar", tmp_str, sizeof(tmp_str), &present);
        if (err != OWO_OK || (present && owo_avatar_state_from_string(tmp_str, &next.default_avatar) != OWO_OK)) {
            return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "invalid default_avatar");
        }

        err = json_get_bool(ctx->json, ctx->json_len, "wifi_enabled", &bval, &present);
        if (err != OWO_OK) return ctx_err(ctx, cmd, err, "invalid wifi_enabled");
        if (present) next.wifi_enabled = bval;

        /* Optional write-only Wi-Fi credentials (SPEC.md §9-10; never returned in config.get). */
        char wifi_ssid[OWO_WIFI_SSID_MAX + 1u] = "";
        char wifi_pass[OWO_WIFI_PASSWORD_MAX + 1u] = "";
        bool has_ssid = false, has_pass = false;
        err = json_get_string(ctx->json, ctx->json_len, "wifi_ssid", wifi_ssid, sizeof(wifi_ssid), &has_ssid);
        if (err != OWO_OK) return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "invalid wifi_ssid");
        err = json_get_string(ctx->json, ctx->json_len, "wifi_password", wifi_pass, sizeof(wifi_pass), &has_pass);
        if (err != OWO_OK) return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "invalid wifi_password");
        if (has_pass && !has_ssid) {
            return ctx_err(ctx, cmd, OWO_ERR_INVALID_ARG, "wifi_password requires wifi_ssid");
        }

        err = owo_config_validate(&next);
        if (err != OWO_OK) {
            return ctx_err(ctx, cmd, err, "config validation failed");
        }
        if (has_ssid) {
            if (wifi_ssid[0] == '\0') {
                if (e->storage.erase_wifi_creds != NULL) {
                    err = e->storage.erase_wifi_creds(e->storage.ctx);
                    if (err != OWO_OK) return ctx_err(ctx, cmd, err, "wifi credential clear failed");
                }
                next.wifi_configured = false;
                next.wifi_enabled = false;
            } else {
                if (e->storage.save_wifi_creds != NULL) {
                    err = e->storage.save_wifi_creds(e->storage.ctx, wifi_ssid, has_pass ? wifi_pass : "");
                    if (err != OWO_OK) return ctx_err(ctx, cmd, err, "wifi credential save failed");
                }
                next.wifi_configured = true;
            }
        }
        if (e->storage.save_config != NULL) {
            err = e->storage.save_config(e->storage.ctx, &next);
            if (err != OWO_OK) {
                return ctx_err(ctx, cmd, err, "config save failed");
            }
        }

        e->config = next;
        e->avatar_sm.default_state = next.default_avatar;
        if (next.audio_muted) {
            (void)engine_stop_foley(e);
        }
        if (e->runtime.apply_amoled_brightness != NULL) {
            e->runtime.apply_amoled_brightness(e->runtime.ctx, next.amoled_brightness);
        }
        (void)owo_protocol_refresh_rgb(e, engine_now_ms(e));
    }

    char hex_out[8];
    owo_error_t fmt_err = format_rgb_hex_checked(e->config.rgb.color, hex_out);
    if (fmt_err != OWO_OK) {
        return ctx_err(ctx, cmd, fmt_err, "rgb color format failed");
    }
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"%s\",\"code\":0,\"amoled_brightness\":%u,"
        "\"audio_volume\":%u,\"audio_muted\":%s,\"rgb_mode\":\"%s\","
        "\"rgb_color\":\"%s\",\"rgb_brightness\":%u,\"rgb_speed\":%u,\"rgb_cap_ma\":%u,"
        "\"default_avatar\":\"%s\",\"wifi_enabled\":%s,\"wifi_configured\":%s}",
        cmd,
        (unsigned)e->config.amoled_brightness,
        (unsigned)e->config.audio_volume,
        e->config.audio_muted ? "true" : "false",
        owo_rgb_mode_to_string(e->config.rgb.mode),
        hex_out,
        (unsigned)e->config.rgb.brightness_percent,
        (unsigned)e->config.rgb.speed_percent,
        (unsigned)e->config.rgb.cap_ma,
        owo_avatar_state_to_string(e->config.default_avatar),
        e->config.wifi_enabled ? "true" : "false",
        e->config.wifi_configured ? "true" : "false");
}

static owo_error_t cmd_telemetry_subscribe(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    bool enabled = false;
    bool has_en = false;
    owo_error_t err = json_get_bool(ctx->json, ctx->json_len, "enabled", &enabled, &has_en);
    if (err != OWO_OK || !has_en) {
        return ctx_err(ctx, "telemetry.subscribe", OWO_ERR_INVALID_ARG, "missing enabled boolean");
    }
    int64_t rate_i64 = OWO_TELEMETRY_DEFAULT_RATE_HZ;
    bool has_rate = false;
    err = json_get_int_range(
        ctx->json, ctx->json_len, "rate_hz",
        enabled ? (int64_t)OWO_TELEMETRY_MIN_RATE_HZ : 0,
        (int64_t)OWO_TELEMETRY_MAX_RATE_HZ,
        &rate_i64,
        &has_rate);
    if (err != OWO_OK) {
        return ctx_err(ctx, "telemetry.subscribe", OWO_ERR_INVALID_ARG, "rate_hz must be 1..30");
    }
    e->telemetry_enabled = enabled;
    e->telemetry_rate_hz = enabled ? (uint8_t)rate_i64 : 0u;
    e->telemetry_has_emitted = false;
    e->last_telemetry_ms = 0u;
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"telemetry.subscribe\",\"code\":0,\"enabled\":%s,\"rate_hz\":%u}",
        enabled ? "true" : "false",
        (unsigned)e->telemetry_rate_hz);
}

static owo_error_t cmd_factory_wipe(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    char confirm[32] = "";
    bool has_confirm = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "confirm", confirm, sizeof(confirm), &has_confirm);
    if (err != OWO_OK) {
        return ctx_err(ctx, "system.factory_wipe", OWO_ERR_CONFIRMATION_REQUIRED, "confirm must equal FACTORY_WIPE");
    }
    const char *failed_step = NULL;
    err = owo_factory_wipe_execute(has_confirm ? confirm : NULL, &e->config, &e->storage, &failed_step);
    if (err != OWO_OK) {
        return ctx_err(ctx, "system.factory_wipe", err, failed_step != NULL ? failed_step : "factory wipe failed");
    }
    owo_avatar_sm_init(&e->avatar_sm, e->config.default_avatar);
    owo_status_card_clear(&e->status_card);
    memset(&e->upload_session, 0, sizeof(e->upload_session));
    e->display_dirty = true;
    e->telemetry_enabled = false;
    e->telemetry_has_emitted = false;
    e->reboot_pending = true;
    (void)owo_protocol_refresh_rgb(e, engine_now_ms(e));
    return pack_fmt_response(ctx, "{\"ok\":true,\"cmd\":\"system.factory_wipe\",\"code\":0,\"rebooting\":true}");
}

static bool is_ascii_hex_sha256(const char *s) {
    if (s == NULL) {
        return false;
    }
    size_t len = strlen(s);
    if (len != 64u) {
        return false;
    }
    for (size_t i = 0u; i < len; i++) {
        unsigned char c = (unsigned char)s[i];
        bool is_hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
        if (!is_hex) {
            return false;
        }
    }
    return true;
}

static owo_error_t cmd_bootloader(const cmd_ctx_t *ctx) {
    owo_protocol_engine_t *e = ctx->engine;
    char confirm[32] = "";
    bool has_confirm = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "confirm", confirm, sizeof(confirm), &has_confirm);
    if (err != OWO_OK || !has_confirm || strcmp(confirm, OWO_BOOTLOADER_CONFIRM_TOKEN) != 0) {
        return ctx_err(ctx, "system.bootloader", OWO_ERR_CONFIRMATION_REQUIRED, "confirm must equal ESPFLASH");
    }

    char mode[32] = "espflash";
    bool has_mode = false;
    err = json_get_string(ctx->json, ctx->json_len, "mode", mode, sizeof(mode), &has_mode);
    if (err != OWO_OK) {
        return ctx_err(ctx, "system.bootloader", OWO_ERR_INVALID_ARG, "invalid mode");
    }
    if (has_mode && strcmp(mode, "espflash") != 0) {
        return ctx_err(ctx, "system.bootloader", OWO_ERR_INVALID_ARG, "mode must equal espflash");
    }

    char sha[80] = "";
    bool has_sha = false;
    err = json_get_string(ctx->json, ctx->json_len, "firmware_sha256", sha, sizeof(sha), &has_sha);
    if (err != OWO_OK || (has_sha && !is_ascii_hex_sha256(sha))) {
        return ctx_err(ctx, "system.bootloader", OWO_ERR_INVALID_ARG, "firmware_sha256 must be 64 hex chars");
    }

    (void)engine_stop_foley(e);
    e->telemetry_enabled = false;
    e->telemetry_has_emitted = false;
    e->bootloader_pending = true;
    return pack_fmt_response(
        ctx,
        "{\"ok\":true,\"cmd\":\"system.bootloader\",\"code\":0,\"mode\":\"espflash\",\"bootloader\":true}");
}

static owo_error_t handle_json_command(const cmd_ctx_t *ctx) {
    if (!json_validate_object(ctx->json, ctx->json_len)) {
        return ctx_err(ctx, "frame", OWO_ERR_FRAMING, "malformed json object");
    }
    char cmd[48];
    bool has_cmd = false;
    owo_error_t err = json_get_string(ctx->json, ctx->json_len, "cmd", cmd, sizeof(cmd), &has_cmd);
    if (err != OWO_OK || !has_cmd) {
        return ctx_err(ctx, "frame", (err != OWO_OK) ? err : OWO_ERR_INVALID_ARG, "missing or invalid cmd field");
    }

    if (strcmp(cmd, "hello") == 0 || strcmp(cmd, "device.ping") == 0) return cmd_hello(ctx, cmd);
    if (strcmp(cmd, "device.info") == 0 || strcmp(cmd, "info") == 0) return cmd_device_info(ctx, cmd);
    if (strcmp(cmd, "avatar.set") == 0) return cmd_avatar_set(ctx);
    if (strcmp(cmd, "anim.play") == 0) return cmd_anim_play(ctx);
    if (strcmp(cmd, "foley.play") == 0) return cmd_foley_play(ctx);
    if (strcmp(cmd, "foley.stop") == 0) return cmd_foley_stop(ctx);
    if (strcmp(cmd, "foley.mute") == 0) return cmd_foley_mute(ctx);
    if (strcmp(cmd, "card.show") == 0) return cmd_card_show(ctx);
    if (strcmp(cmd, "card.clear") == 0) return cmd_card_clear(ctx);
    if (strcmp(cmd, "rgb.set") == 0) return cmd_rgb_set(ctx);
    if (strcmp(cmd, "asset.upload") == 0) return cmd_asset_upload(ctx);
    if (strcmp(cmd, "asset.list") == 0) return cmd_asset_list(ctx);
    if (strcmp(cmd, "asset.delete") == 0) return cmd_asset_delete(ctx);
    if (strcmp(cmd, "config.get") == 0) return cmd_config(ctx, cmd, false);
    if (strcmp(cmd, "config.set") == 0) return cmd_config(ctx, cmd, true);
    if (strcmp(cmd, "telemetry.subscribe") == 0) return cmd_telemetry_subscribe(ctx);
    if (strcmp(cmd, "system.factory_wipe") == 0) return cmd_factory_wipe(ctx);
    if (strcmp(cmd, "system.bootloader") == 0) return cmd_bootloader(ctx);

    return ctx_err(ctx, cmd, OWO_ERR_UNKNOWN_COMMAND, "unknown command");
}

static owo_error_t handle_binary_pixel_frame(
    owo_protocol_engine_t *engine,
    uint16_t seq,
    const uint8_t *payload,
    size_t payload_len,
    uint8_t *wire_out,
    size_t wire_cap,
    size_t *wire_len_out) {
    cmd_ctx_t ctx = {engine, seq, NULL, 0u, wire_out, wire_cap, wire_len_out};
    owo_pixel_push_header_t hdr;
    owo_error_t err = owo_pixel_push_parse_header(payload, payload_len, &hdr);
    if (err != OWO_OK) {
        return ctx_err(&ctx, "frame.push", err, "invalid pixel header or bounds");
    }

    owo_rm690b0_window_t win;
    owo_rect_t rect = {hdr.x, hdr.y, hdr.w, hdr.h};
    err = owo_rm690b0_align_window(rect, &win);
    if (err != OWO_OK) {
        return ctx_err(&ctx, "frame.push", err, "display window out of bounds");
    }

    if (engine->display_dirty) {
        if (hdr.w < OWO_DISPLAY_WIDTH || hdr.h < OWO_DISPLAY_HEIGHT) {
            /* Flush queued scene before overlaying a partial-rect binary frame.push. */
            (void)owo_protocol_flush_display(engine);
        } else {
            /* Full-screen raw frame replaces the entire panel; suppress redundant scene redraw. */
            engine->display_dirty = false;
        }
    }

    if (engine->runtime.push_pixels != NULL) {
        err = engine->runtime.push_pixels(
            engine->runtime.ctx,
            &hdr,
            &win,
            payload + OWO_PIXEL_HEADER_BYTES,
            (size_t)hdr.data_len);
        if (err != OWO_OK) {
            return ctx_err(&ctx, "frame.push", err, "display push failed");
        }
    }

    return pack_fmt_response(
        &ctx,
        "{\"ok\":true,\"cmd\":\"frame.push\",\"code\":0,\"x\":%u,\"y\":%u,\"w\":%u,\"h\":%u,\"flushed\":%s}",
        (unsigned)hdr.x,
        (unsigned)hdr.y,
        (unsigned)hdr.w,
        (unsigned)hdr.h,
        ((hdr.flags & OWO_PIXEL_FLAG_FLUSH) != 0u) ? "true" : "false");
}

/* --- Public API --- */

void owo_protocol_engine_init(
    owo_protocol_engine_t *engine,
    bool has_audio_soft_start_switch,
    const owo_storage_port_t *storage,
    const owo_runtime_port_t *runtime) {
    if (engine == NULL) {
        return;
    }
    memset(engine, 0, sizeof(*engine));
    owo_config_set_stock_defaults(&engine->config);
    owo_avatar_sm_init(&engine->avatar_sm, engine->config.default_avatar);
    owo_status_card_clear(&engine->status_card);
    owo_audio_sequencer_init(&engine->audio_seq, has_audio_soft_start_switch);
    if (storage != NULL) {
        engine->storage = *storage;
    }
    if (runtime != NULL) {
        engine->runtime = *runtime;
    }
    engine->display_dirty = true;
    (void)owo_protocol_refresh_rgb(engine, engine_now_ms(engine));
}

owo_error_t owo_protocol_refresh_rgb(owo_protocol_engine_t *engine, uint32_t now_ms) {
    if (engine == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    owo_rgb_color_t accent = owo_avatar_accent_color(engine->avatar_sm.current_state);
    owo_error_t err = owo_rgb_render_frame(&engine->config.rgb, accent, now_ms, &engine->last_rgb_frame);
    if (err != OWO_OK) {
        return err;
    }
    if (engine->runtime.apply_rgb_frame != NULL) {
        engine->runtime.apply_rgb_frame(engine->runtime.ctx, &engine->last_rgb_frame);
    }
    return OWO_OK;
}

void owo_protocol_mark_display_dirty(owo_protocol_engine_t *engine) {
    if (engine == NULL) {
        return;
    }
    engine->display_dirty = true;
}

owo_error_t owo_protocol_flush_display(owo_protocol_engine_t *engine) {
    if (engine == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (!engine->display_dirty) {
        return OWO_OK;
    }
    if (engine->runtime.render_display != NULL) {
        owo_error_t err = engine->runtime.render_display(
            engine->runtime.ctx, &engine->avatar_sm, &engine->status_card);
        if (err != OWO_OK) {
            return err;
        }
    }
    engine->display_dirty = false;
    return OWO_OK;
}

void owo_protocol_tick_upload_timeout(owo_protocol_engine_t *engine, uint32_t now_ms) {
    if (engine == NULL || !engine->upload_session.active) {
        return;
    }
    if ((uint32_t)(now_ms - engine->upload_session.last_chunk_ms) >= OWO_UPLOAD_SESSION_TIMEOUT_MS) {
        abort_active_upload(engine);
    }
}

owo_error_t owo_protocol_handle_cobs_frame(
    owo_protocol_engine_t *engine,
    const uint8_t *cobs_frame,
    size_t cobs_length,
    uint8_t *wire_resp_out,
    size_t wire_resp_capacity,
    size_t *wire_resp_length_out) {
    if (engine == NULL || wire_resp_out == NULL || wire_resp_length_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }

    owo_frame_view_t view;
    owo_error_t err = owo_frame_unpack_wire(
        cobs_frame, cobs_length, engine->rx_raw_buf, sizeof(engine->rx_raw_buf), &view);
    if (err != OWO_OK) {
        return pack_error_response(
            engine, 0u, "frame", err, "frame decode or CRC check failed",
            wire_resp_out, wire_resp_capacity, wire_resp_length_out);
    }

    if (view.frame_type == OWO_FRAME_COMMAND) {
        cmd_ctx_t ctx = {
            engine,
            view.sequence_id,
            (const char *)view.payload,
            view.payload_length,
            wire_resp_out,
            wire_resp_capacity,
            wire_resp_length_out,
        };
        return handle_json_command(&ctx);
    }
    if (view.frame_type == OWO_FRAME_BINARY_PIXEL) {
        return handle_binary_pixel_frame(
            engine, view.sequence_id, view.payload, view.payload_length,
            wire_resp_out, wire_resp_capacity, wire_resp_length_out);
    }

    return pack_error_response(
        engine, view.sequence_id, "frame", OWO_ERR_FRAMING, "unexpected host frame_type",
        wire_resp_out, wire_resp_capacity, wire_resp_length_out);
}

owo_error_t owo_protocol_feed_byte(
    owo_protocol_engine_t *engine,
    uint8_t byte_in,
    uint8_t *wire_resp_out,
    size_t wire_resp_capacity,
    size_t *wire_resp_length_out,
    bool *has_response_out) {
    if (engine == NULL || wire_resp_out == NULL || wire_resp_length_out == NULL || has_response_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    *has_response_out = false;
    *wire_resp_length_out = 0u;

    if (byte_in == OWO_PROTOCOL_FRAME_DELIMITER) {
        if (engine->rx_overflowed) {
            engine->rx_overflowed = false;
            engine->rx_cobs_len = 0u;
            owo_error_t err = pack_error_response(
                engine, 0u, "frame", OWO_ERR_PAYLOAD_TOO_LARGE, "frame exceeded maximum wire length",
                wire_resp_out, wire_resp_capacity, wire_resp_length_out);
            *has_response_out = (err == OWO_OK);
            return err;
        }
        if (engine->rx_cobs_len == 0u) {
            return OWO_OK;
        }
        size_t len = engine->rx_cobs_len;
        engine->rx_cobs_len = 0u;
        owo_error_t err = owo_protocol_handle_cobs_frame(
            engine, engine->rx_cobs_buf, len, wire_resp_out, wire_resp_capacity, wire_resp_length_out);
        *has_response_out = (err == OWO_OK);
        return err;
    }

    if (engine->rx_overflowed) {
        return OWO_OK;
    }
    if (engine->rx_cobs_len >= OWO_PROTOCOL_MAX_COBS_BYTES) {
        engine->rx_overflowed = true;
        return OWO_OK;
    }
    engine->rx_cobs_buf[engine->rx_cobs_len++] = byte_in;
    return OWO_OK;
}

owo_error_t owo_protocol_maybe_emit_telemetry(
    owo_protocol_engine_t *engine,
    uint32_t now_ms,
    uint8_t *wire_event_out,
    size_t wire_event_capacity,
    size_t *wire_event_length_out,
    bool *emitted_out) {
    if (engine == NULL || wire_event_out == NULL || wire_event_length_out == NULL || emitted_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    *emitted_out = false;
    *wire_event_length_out = 0u;
    if (!engine->telemetry_enabled || engine->telemetry_rate_hz == 0u) {
        return OWO_OK;
    }

    uint32_t period_ms = OWO_MS_PER_SECOND / (uint32_t)engine->telemetry_rate_hz;
    if (engine->telemetry_has_emitted && (uint32_t)(now_ms - engine->last_telemetry_ms) < period_ms) {
        return OWO_OK;
    }

    char rgb_hex[8];
    owo_error_t err = format_rgb_hex_checked(engine->config.rgb.color, rgb_hex);
    if (err != OWO_OK) {
        return err;
    }
    bool pad_docked = (engine->runtime.read_pad_docked != NULL)
                          ? engine->runtime.read_pad_docked(engine->runtime.ctx)
                          : false;
    bool audio_active = (engine->runtime.is_audio_active != NULL)
                            ? engine->runtime.is_audio_active(engine->runtime.ctx)
                            : false;

    const owo_rgb_color_t *l = engine->last_rgb_frame.leds;
    char *body = engine->resp_json_buf;
    size_t body_cap = sizeof(engine->resp_json_buf);
    int n = snprintf(
        body,
        body_cap,
        "{\"event\":\"telemetry.state\",\"uptime_ms\":%u,\"pad_docked\":%s,"
        "\"active_avatar\":\"%s\",\"card_active\":%s,\"amoled_brightness\":%u,"
        "\"audio_active\":%s,\"audio_volume\":%u,\"audio_muted\":%s,"
        "\"rgb_mode\":\"%s\",\"rgb_color\":\"%s\",\"rgb_est_ma\":%u,"
        "\"leds\":[[%u,%u,%u],[%u,%u,%u],[%u,%u,%u],[%u,%u,%u],[%u,%u,%u],[%u,%u,%u]],"
        "\"body\":null}",
        (unsigned)now_ms,
        pad_docked ? "true" : "false",
        owo_avatar_state_to_string(engine->avatar_sm.current_state),
        engine->status_card.active ? "true" : "false",
        (unsigned)engine->config.amoled_brightness,
        audio_active ? "true" : "false",
        (unsigned)engine->config.audio_volume,
        engine->config.audio_muted ? "true" : "false",
        owo_rgb_mode_to_string(engine->config.rgb.mode),
        rgb_hex,
        (unsigned)engine->last_rgb_frame.estimated_ma,
        l[0].r, l[0].g, l[0].b,
        l[1].r, l[1].g, l[1].b,
        l[2].r, l[2].g, l[2].b,
        l[3].r, l[3].g, l[3].b,
        l[4].r, l[4].g, l[4].b,
        l[5].r, l[5].g, l[5].b);
    if (n < 0 || (size_t)n >= body_cap) {
        return OWO_ERR_OVERFLOW;
    }

    err = owo_frame_pack_wire(
        OWO_FRAME_EVENT, 0u, (const uint8_t *)body, (size_t)n,
        wire_event_out, wire_event_capacity, wire_event_length_out);
    if (err != OWO_OK) {
        return err;
    }

    /* Update emit timestamp strictly AFTER packing succeeds (PROG-064). */
    engine->telemetry_has_emitted = true;
    engine->last_telemetry_ms = now_ms;
    *emitted_out = true;
    return OWO_OK;
}

void owo_protocol_request_immediate_telemetry(owo_protocol_engine_t *engine) {
    if (engine == NULL || !engine->telemetry_enabled) {
        return;
    }
    engine->telemetry_has_emitted = false;
}

void owo_protocol_on_disconnect(owo_protocol_engine_t *engine) {
    if (engine == NULL) {
        return;
    }
    abort_active_upload(engine);
    engine->rx_cobs_len = 0u;
    engine->rx_overflowed = false;
    engine->telemetry_enabled = false;
    engine->telemetry_rate_hz = 0u;
    engine->telemetry_has_emitted = false;
    engine->last_telemetry_ms = 0u;
}

bool owo_protocol_execute_pending_bootloader(owo_protocol_engine_t *engine) {
    if (engine == NULL || !engine->bootloader_pending) {
        return false;
    }
    engine->bootloader_pending = false;
    if (engine->runtime.enter_bootloader != NULL) {
        engine->runtime.enter_bootloader(engine->runtime.ctx);
    }
    return true;
}

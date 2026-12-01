#include "owo_protocol.h"

#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "owo_pins.h"

#define OWO_JSON_MAX_RESP_BYTES 2048u
#define OWO_UPLOAD_MAX_CHUNK_RAW_BYTES 2048u
#define OWO_UPLOAD_MAX_B64_CHARS 2800u

/* --- Minimal strict top-level JSON scanner (zero heap, depth-aware) --- */

typedef struct {
    const char *start;
    size_t len;
} json_slice_t;

static const char *skip_ws(const char *p, const char *end) {
    while (p < end && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) {
        p++;
    }
    return p;
}

static bool skip_json_string(const char **cursor, const char *end) {
    const char *p = *cursor;
    if (p >= end || *p != '"') {
        return false;
    }
    p++;
    while (p < end) {
        if (*p == '\\') {
            p += 2;
            if (p > end) {
                return false;
            }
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

static bool skip_json_value(const char **cursor, const char *end) {
    const char *p = skip_ws(*cursor, end);
    if (p >= end) {
        return false;
    }
    if (*p == '"') {
        if (!skip_json_string(&p, end)) {
            return false;
        }
        *cursor = p;
        return true;
    }
    if (*p == '{' || *p == '[') {
        char open = *p;
        char close = (open == '{') ? '}' : ']';
        int depth = 1;
        p++;
        while (p < end && depth > 0) {
            if (*p == '"') {
                if (!skip_json_string(&p, end)) {
                    return false;
                }
                continue;
            }
            if (*p == open) {
                depth++;
            } else if (*p == close) {
                depth--;
            }
            p++;
        }
        if (depth != 0) {
            return false;
        }
        *cursor = p;
        return true;
    }
    /* Number, boolean, or null literal. */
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

/**
 * Finds a top-level key in a JSON object and returns its raw value slice.
 * Returns OWO_OK if found, OWO_ERR_NOT_FOUND if absent, OWO_ERR_FRAMING if JSON is malformed.
 */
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
    p++;
    size_t key_len = strlen(key);

    while (p < end) {
        p = skip_ws(p, end);
        if (p >= end) {
            return OWO_ERR_FRAMING;
        }
        if (*p == '}') {
            return OWO_ERR_NOT_FOUND;
        }
        if (*p != '"') {
            return OWO_ERR_FRAMING;
        }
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
            p++;
            continue;
        }
        if (*p == '}') {
            return OWO_ERR_NOT_FOUND;
        }
        return OWO_ERR_FRAMING;
    }
    return OWO_ERR_FRAMING;
}

static owo_error_t json_parse_string_slice(json_slice_t slice, char *out, size_t out_cap) {
    if (slice.len < 2u || slice.start[0] != '"' || slice.start[slice.len - 1u] != '"') {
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
                case 'n': c = '\n'; break;
                case 'r': c = '\r'; break;
                case 't': c = '\t'; break;
                default: return OWO_ERR_INVALID_ARG;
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
        if (present_out != NULL) {
            *present_out = false;
        }
        return OWO_OK;
    }
    if (err != OWO_OK) {
        return err;
    }
    err = json_parse_string_slice(sl, out, out_cap);
    if (err != OWO_OK) {
        return err;
    }
    if (present_out != NULL) {
        *present_out = true;
    }
    return OWO_OK;
}

static owo_error_t json_get_int(
    const char *json,
    size_t json_len,
    const char *key,
    int64_t *val_out,
    bool *present_out) {
    json_slice_t sl;
    owo_error_t err = json_find_top_level(json, json_len, key, &sl);
    if (err == OWO_ERR_NOT_FOUND) {
        if (present_out != NULL) {
            *present_out = false;
        }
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
    *val_out = (int64_t)parsed;
    if (present_out != NULL) {
        *present_out = true;
    }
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
        if (present_out != NULL) {
            *present_out = false;
        }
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
    if (present_out != NULL) {
        *present_out = true;
    }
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

static uint32_t engine_now_ms(const owo_protocol_engine_t *engine) {
    if (engine->runtime.now_ms != NULL) {
        return engine->runtime.now_ms(engine->runtime.ctx);
    }
    return 0u;
}

static owo_error_t pack_json_response(
    uint16_t seq,
    const char *json_body,
    uint8_t *wire_out,
    size_t wire_cap,
    size_t *wire_len_out) {
    return owo_frame_pack_wire(
        OWO_FRAME_RESPONSE,
        seq,
        (const uint8_t *)json_body,
        strlen(json_body),
        wire_out,
        wire_cap,
        wire_len_out);
}

static owo_error_t pack_error_response(
    uint16_t seq,
    const char *cmd,
    owo_error_t err_code,
    const char *detail,
    uint8_t *wire_out,
    size_t wire_cap,
    size_t *wire_len_out) {
    char buf[512];
    int n = snprintf(
        buf,
        sizeof(buf),
        "{\"ok\":false,\"cmd\":\"%s\",\"code\":%d,\"err\":\"%s\",\"message\":\"%s\"}",
        cmd != NULL ? cmd : "frame",
        (int)err_code,
        owo_error_name(err_code),
        detail != NULL ? detail : "request failed");
    if (n < 0 || (size_t)n >= sizeof(buf)) {
        return OWO_ERR_OVERFLOW;
    }
    return pack_json_response(seq, buf, wire_out, wire_cap, wire_len_out);
}

static void refresh_rgb_output(owo_protocol_engine_t *engine) {
    owo_rgb_color_t accent = owo_avatar_accent_color(engine->avatar_sm.current_state);
    (void)owo_rgb_render_frame(
        &engine->config.rgb,
        accent,
        engine_now_ms(engine),
        &engine->last_rgb_frame);
    if (engine->runtime.apply_rgb_frame != NULL) {
        engine->runtime.apply_rgb_frame(engine->runtime.ctx, &engine->last_rgb_frame);
    }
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
    if (!owo_audio_sequencer_is_ready(&engine->audio_seq)) {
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

static owo_error_t handle_json_command(
    owo_protocol_engine_t *engine,
    uint16_t seq,
    const char *json,
    size_t json_len,
    uint8_t *wire_out,
    size_t wire_cap,
    size_t *wire_len_out) {
    char cmd[48];
    bool has_cmd = false;
    owo_error_t err = json_get_string(json, json_len, "cmd", cmd, sizeof(cmd), &has_cmd);
    if (err != OWO_OK || !has_cmd) {
        return pack_error_response(
            seq, "frame", (err != OWO_OK) ? err : OWO_ERR_INVALID_ARG,
            "missing or invalid cmd field", wire_out, wire_cap, wire_len_out);
    }

    char resp[OWO_JSON_MAX_RESP_BYTES];

    /* --- hello / device.ping --- */
    if (strcmp(cmd, "hello") == 0 || strcmp(cmd, "device.ping") == 0) {
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"%s\",\"code\":0,\"protocol_version\":%u,"
            "\"fw_version\":\"%s\",\"hw_rev\":\"%s\","
            "\"capabilities\":[\"display_rm690b0\",\"audio_max98357a_300hz_hpf\","
            "\"rgb_sk6812_6x\",\"telemetry_state\",\"factory_wipe\"]}",
            cmd,
            (unsigned)OWO_PROTOCOL_VERSION_V1,
            OWO_FIRMWARE_VERSION_STR,
            OWO_HW_REV_STR);
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- device.info / info --- */
    if (strcmp(cmd, "device.info") == 0 || strcmp(cmd, "info") == 0) {
        char rgb_hex[8];
        (void)owo_rgb_format_hex_color(engine->config.rgb.color, rgb_hex, sizeof(rgb_hex));
        bool pad_docked = (engine->runtime.read_pad_docked != NULL)
                              ? engine->runtime.read_pad_docked(engine->runtime.ctx)
                              : false;
        uint32_t free_kb = (engine->storage.free_storage_kb != NULL)
                               ? engine->storage.free_storage_kb(engine->storage.ctx)
                               : 0u;
        size_t asset_count = 0u;
        if (engine->storage.list_assets != NULL) {
            owo_asset_meta_t tmp[OWO_ASSET_MAX_LIST];
            (void)engine->storage.list_assets(engine->storage.ctx, tmp, OWO_ASSET_MAX_LIST, &asset_count);
        }
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"%s\",\"code\":0,\"protocol_version\":%u,"
            "\"fw_version\":\"%s\",\"hw_rev\":\"%s\","
            "\"display_width\":%u,\"display_height\":%u,"
            "\"active_avatar\":\"%s\",\"card_active\":%s,"
            "\"amoled_brightness\":%u,\"audio_volume\":%u,\"audio_muted\":%s,"
            "\"audio_rail_ready\":%s,\"audio_hpf_hz\":300,\"audio_gain_db\":%u,"
            "\"rgb_mode\":\"%s\",\"rgb_color\":\"%s\",\"rgb_brightness\":%u,"
            "\"rgb_cap_ma\":%u,\"rgb_est_ma\":%u,\"pad_docked\":%s,"
            "\"wifi_configured\":%s,\"user_asset_count\":%zu,"
            "\"free_storage_kb\":%u,\"uptime_ms\":%u}",
            cmd,
            (unsigned)OWO_PROTOCOL_VERSION_V1,
            OWO_FIRMWARE_VERSION_STR,
            OWO_HW_REV_STR,
            (unsigned)OWO_DISPLAY_WIDTH,
            (unsigned)OWO_DISPLAY_HEIGHT,
            owo_avatar_state_to_string(engine->avatar_sm.current_state),
            engine->status_card.active ? "true" : "false",
            (unsigned)engine->config.amoled_brightness,
            (unsigned)engine->config.audio_volume,
            engine->config.audio_muted ? "true" : "false",
            owo_audio_sequencer_is_ready(&engine->audio_seq) ? "true" : "false",
            (unsigned)OWO_AUDIO_HW_GAIN_DB,
            owo_rgb_mode_to_string(engine->config.rgb.mode),
            rgb_hex,
            (unsigned)engine->config.rgb.brightness_percent,
            (unsigned)engine->config.rgb.cap_ma,
            (unsigned)engine->last_rgb_frame.estimated_ma,
            pad_docked ? "true" : "false",
            engine->config.wifi_configured ? "true" : "false",
            asset_count,
            (unsigned)free_kb,
            (unsigned)engine_now_ms(engine));
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- avatar.set --- */
    if (strcmp(cmd, "avatar.set") == 0) {
        char state_str[24];
        bool has_state = false;
        err = json_get_string(json, json_len, "state", state_str, sizeof(state_str), &has_state);
        if (err != OWO_OK || !has_state) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing state", wire_out, wire_cap, wire_len_out);
        }
        owo_avatar_state_t state = OWO_AVATAR_IDLE;
        err = owo_avatar_state_from_string(state_str, &state);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid avatar state", wire_out, wire_cap, wire_len_out);
        }

        char subtitle[OWO_AVATAR_SUBTITLE_MAX + 1u] = "";
        bool has_sub = false;
        err = json_get_string(json, json_len, "subtitle", subtitle, sizeof(subtitle), &has_sub);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid subtitle", wire_out, wire_cap, wire_len_out);
        }

        int64_t duration_i64 = 0;
        bool has_dur = false;
        err = json_get_int(json, json_len, "duration_ms", &duration_i64, &has_dur);
        if (err != OWO_OK || (has_dur && (duration_i64 < 0 || duration_i64 > UINT32_MAX))) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid duration_ms", wire_out, wire_cap, wire_len_out);
        }

        char foley_clip[OWO_ASSET_ID_MAX + 1u] = "";
        bool has_foley = false;
        err = json_get_string(json, json_len, "foley", foley_clip, sizeof(foley_clip), &has_foley);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid foley clip id", wire_out, wire_cap, wire_len_out);
        }

        bool foley_played = false;
        if (has_foley && foley_clip[0] != '\0') {
            err = trigger_foley_clip(engine, foley_clip, engine->config.audio_volume, &foley_played);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "foley clip failed", wire_out, wire_cap, wire_len_out);
            }
        }

        err = owo_avatar_sm_set(
            &engine->avatar_sm,
            state,
            has_sub ? subtitle : NULL,
            has_dur ? (uint32_t)duration_i64 : 0u,
            engine_now_ms(engine));
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "avatar transition failed", wire_out, wire_cap, wire_len_out);
        }
        refresh_rgb_output(engine);
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"avatar.set\",\"code\":0,\"active_avatar\":\"%s\",\"foley_played\":%s}",
            owo_avatar_state_to_string(engine->avatar_sm.current_state),
            foley_played ? "true" : "false");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- anim.play --- */
    if (strcmp(cmd, "anim.play") == 0) {
        char asset_id[OWO_ASSET_ID_MAX + 1u];
        bool has_id = false;
        err = json_get_string(json, json_len, "asset_id", asset_id, sizeof(asset_id), &has_id);
        if (err != OWO_OK || !has_id) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing asset_id", wire_out, wire_cap, wire_len_out);
        }
        int64_t duration_i64 = 0;
        bool has_dur = false;
        err = json_get_int(json, json_len, "duration_ms", &duration_i64, &has_dur);
        if (err != OWO_OK || (has_dur && (duration_i64 < 0 || duration_i64 > UINT32_MAX))) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid duration_ms", wire_out, wire_cap, wire_len_out);
        }
        bool loop = false;
        bool has_loop = false;
        err = json_get_bool(json, json_len, "loop", &loop, &has_loop);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid loop flag", wire_out, wire_cap, wire_len_out);
        }
        err = owo_avatar_sm_play_anim(
            &engine->avatar_sm,
            asset_id,
            has_dur ? (uint32_t)duration_i64 : 0u,
            loop,
            engine_now_ms(engine));
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid anim asset_id", wire_out, wire_cap, wire_len_out);
        }
        snprintf(resp, sizeof(resp), "{\"ok\":true,\"cmd\":\"anim.play\",\"code\":0,\"asset_id\":\"%s\"}", asset_id);
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- foley.play --- */
    if (strcmp(cmd, "foley.play") == 0) {
        char clip_id[OWO_ASSET_ID_MAX + 1u];
        bool has_clip = false;
        err = json_get_string(json, json_len, "clip_id", clip_id, sizeof(clip_id), &has_clip);
        if (err != OWO_OK || !has_clip) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing clip_id", wire_out, wire_cap, wire_len_out);
        }
        int64_t vol_i64 = (int64_t)engine->config.audio_volume;
        bool has_vol = false;
        err = json_get_int(json, json_len, "volume", &vol_i64, &has_vol);
        if (err != OWO_OK || vol_i64 < 0 || vol_i64 > OWO_AUDIO_VOLUME_MAX) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "volume must be 0..100", wire_out, wire_cap, wire_len_out);
        }
        bool played = false;
        err = trigger_foley_clip(engine, clip_id, (uint8_t)vol_i64, &played);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "foley playback rejected", wire_out, wire_cap, wire_len_out);
        }
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"foley.play\",\"code\":0,\"clip_id\":\"%s\","
            "\"played\":%s,\"muted\":%s,\"effective_volume\":%u}",
            clip_id,
            played ? "true" : "false",
            engine->config.audio_muted ? "true" : "false",
            (unsigned)vol_i64);
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- foley.stop --- */
    if (strcmp(cmd, "foley.stop") == 0) {
        if (engine->runtime.stop_foley != NULL) {
            engine->runtime.stop_foley(engine->runtime.ctx);
        }
        (void)owo_audio_sequencer_end_playback(&engine->audio_seq);
        snprintf(resp, sizeof(resp), "{\"ok\":true,\"cmd\":\"foley.stop\",\"code\":0}");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- foley.mute --- */
    if (strcmp(cmd, "foley.mute") == 0) {
        bool muted = false;
        bool has_muted = false;
        err = json_get_bool(json, json_len, "muted", &muted, &has_muted);
        if (err != OWO_OK || !has_muted) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing muted boolean", wire_out, wire_cap, wire_len_out);
        }
        engine->config.audio_muted = muted;
        if (muted && engine->runtime.stop_foley != NULL) {
            engine->runtime.stop_foley(engine->runtime.ctx);
        }
        if (engine->storage.save_config != NULL) {
            err = engine->storage.save_config(engine->storage.ctx, &engine->config);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "failed saving mute state", wire_out, wire_cap, wire_len_out);
            }
        }
        snprintf(resp, sizeof(resp), "{\"ok\":true,\"cmd\":\"foley.mute\",\"code\":0,\"audio_muted\":%s}", muted ? "true" : "false");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- card.show --- */
    if (strcmp(cmd, "card.show") == 0) {
        char title[OWO_CARD_TITLE_MAX + 1u];
        bool has_title = false;
        err = json_get_string(json, json_len, "title", title, sizeof(title), &has_title);
        if (err != OWO_OK || !has_title) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing title", wire_out, wire_cap, wire_len_out);
        }
        int64_t progress_i64 = -1;
        bool has_progress = false;
        err = json_get_int(json, json_len, "progress", &progress_i64, &has_progress);
        if (err != OWO_OK || progress_i64 < -1 || progress_i64 > 100) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "progress must be -1..100", wire_out, wire_cap, wire_len_out);
        }
        owo_rgb_color_t accent = owo_avatar_accent_color(OWO_AVATAR_IDLE);
        char accent_hex[16];
        bool has_accent = false;
        err = json_get_string(json, json_len, "accent", accent_hex, sizeof(accent_hex), &has_accent);
        if (err != OWO_OK || (has_accent && owo_rgb_parse_hex_color(accent_hex, &accent) != OWO_OK)) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid accent hex color", wire_out, wire_cap, wire_len_out);
        }
        char mono[OWO_CARD_MONO_MAX + 1u] = "";
        bool has_mono = false;
        err = json_get_string(json, json_len, "mono_snippet", mono, sizeof(mono), &has_mono);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid mono_snippet", wire_out, wire_cap, wire_len_out);
        }

        char line_bufs[OWO_CARD_MAX_LINES][OWO_CARD_LINE_MAX + 1u];
        const char *line_ptrs[OWO_CARD_MAX_LINES];
        size_t line_count = 0u;
        json_slice_t lines_slice;
        err = json_find_top_level(json, json_len, "lines", &lines_slice);
        if (err == OWO_OK) {
            if (lines_slice.len < 2u || lines_slice.start[0] != '[' ||
                lines_slice.start[lines_slice.len - 1u] != ']') {
                return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "lines must be array", wire_out, wire_cap, wire_len_out);
            }
            const char *p = lines_slice.start + 1u;
            const char *end = lines_slice.start + lines_slice.len - 1u;
            while (p < end) {
                p = skip_ws(p, end);
                if (p >= end) break;
                const char *elem_start = p;
                if (!skip_json_string(&p, end)) {
                    return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "lines elements must be strings", wire_out, wire_cap, wire_len_out);
                }
                if (line_count >= OWO_CARD_MAX_LINES) {
                    return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "too many card lines", wire_out, wire_cap, wire_len_out);
                }
                json_slice_t elem = {elem_start, (size_t)(p - elem_start)};
                err = json_parse_string_slice(elem, line_bufs[line_count], sizeof(line_bufs[line_count]));
                if (err != OWO_OK) {
                    return pack_error_response(seq, cmd, err, "card line too long", wire_out, wire_cap, wire_len_out);
                }
                line_ptrs[line_count] = line_bufs[line_count];
                line_count++;
                p = skip_ws(p, end);
                if (p < end) {
                    if (*p != ',') {
                        return pack_error_response(seq, cmd, OWO_ERR_FRAMING, "malformed lines array", wire_out, wire_cap, wire_len_out);
                    }
                    p++;
                }
            }
        } else if (err != OWO_ERR_NOT_FOUND) {
            return pack_error_response(seq, cmd, err, "malformed json", wire_out, wire_cap, wire_len_out);
        }

        err = owo_status_card_set(
            &engine->status_card,
            title,
            line_ptrs,
            line_count,
            (int32_t)progress_i64,
            accent,
            has_mono ? mono : NULL);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid status card", wire_out, wire_cap, wire_len_out);
        }
        snprintf(resp, sizeof(resp), "{\"ok\":true,\"cmd\":\"card.show\",\"code\":0,\"card_active\":true}");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- card.clear --- */
    if (strcmp(cmd, "card.clear") == 0) {
        owo_status_card_clear(&engine->status_card);
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"card.clear\",\"code\":0,\"card_active\":false,\"active_avatar\":\"%s\"}",
            owo_avatar_state_to_string(engine->avatar_sm.current_state));
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- rgb.set --- */
    if (strcmp(cmd, "rgb.set") == 0) {
        owo_rgb_config_t next_rgb = engine->config.rgb;
        char mode_str[24];
        bool has_mode = false;
        err = json_get_string(json, json_len, "mode", mode_str, sizeof(mode_str), &has_mode);
        if (err != OWO_OK || !has_mode) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing rgb mode", wire_out, wire_cap, wire_len_out);
        }
        err = owo_rgb_mode_from_string(mode_str, &next_rgb.mode);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid rgb mode", wire_out, wire_cap, wire_len_out);
        }

        char color_hex[16];
        bool has_color = false;
        err = json_get_string(json, json_len, "color", color_hex, sizeof(color_hex), &has_color);
        if (err != OWO_OK || (has_color && owo_rgb_parse_hex_color(color_hex, &next_rgb.color) != OWO_OK)) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid rgb hex color", wire_out, wire_cap, wire_len_out);
        }

        int64_t bright_i64 = (int64_t)next_rgb.brightness_percent;
        bool has_bright = false;
        err = json_get_int(json, json_len, "brightness", &bright_i64, &has_bright);
        if (err != OWO_OK || bright_i64 < 0 || bright_i64 > 100) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "brightness must be 0..100", wire_out, wire_cap, wire_len_out);
        }
        next_rgb.brightness_percent = (uint8_t)bright_i64;

        int64_t speed_i64 = (int64_t)next_rgb.speed_percent;
        bool has_speed = false;
        err = json_get_int(json, json_len, "speed", &speed_i64, &has_speed);
        if (err != OWO_OK || speed_i64 < 0 || speed_i64 > 100) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "speed must be 0..100", wire_out, wire_cap, wire_len_out);
        }
        next_rgb.speed_percent = (uint8_t)speed_i64;

        engine->config.rgb = next_rgb;
        refresh_rgb_output(engine);
        char hex_out[8];
        (void)owo_rgb_format_hex_color(engine->config.rgb.color, hex_out, sizeof(hex_out));
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"rgb.set\",\"code\":0,\"rgb_mode\":\"%s\","
            "\"rgb_color\":\"%s\",\"rgb_brightness\":%u,\"rgb_cap_ma\":%u,"
            "\"rgb_est_ma\":%u,\"clamped\":%s}",
            owo_rgb_mode_to_string(engine->config.rgb.mode),
            hex_out,
            (unsigned)engine->config.rgb.brightness_percent,
            (unsigned)engine->config.rgb.cap_ma,
            (unsigned)engine->last_rgb_frame.estimated_ma,
            engine->last_rgb_frame.was_clamped ? "true" : "false");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- asset.upload --- */
    if (strcmp(cmd, "asset.upload") == 0) {
        char asset_id[OWO_ASSET_ID_MAX + 1u];
        char kind_str[24];
        bool has_id = false, has_kind = false;
        err = json_get_string(json, json_len, "asset_id", asset_id, sizeof(asset_id), &has_id);
        if (err != OWO_OK || !has_id || !owo_asset_id_is_valid(asset_id)) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid asset_id", wire_out, wire_cap, wire_len_out);
        }
        err = json_get_string(json, json_len, "kind", kind_str, sizeof(kind_str), &has_kind);
        if (err != OWO_OK || !has_kind) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing asset kind", wire_out, wire_cap, wire_len_out);
        }
        owo_asset_kind_t kind;
        if (strcmp(kind_str, "avatar") == 0) {
            kind = OWO_ASSET_KIND_AVATAR;
        } else if (strcmp(kind_str, "foley_wav") == 0) {
            kind = OWO_ASSET_KIND_FOLEY_WAV;
        } else {
            return pack_error_response(seq, cmd, OWO_ERR_UNSUPPORTED_FORMAT, "unsupported asset kind", wire_out, wire_cap, wire_len_out);
        }

        int64_t offset_i64 = 0, total_i64 = 0;
        bool has_off = false, has_tot = false;
        err = json_get_int(json, json_len, "offset", &offset_i64, &has_off);
        if (err != OWO_OK || !has_off || offset_i64 < 0 || offset_i64 > (int64_t)OWO_AUDIO_MAX_WAV_BYTES) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid offset", wire_out, wire_cap, wire_len_out);
        }
        err = json_get_int(json, json_len, "total_size", &total_i64, &has_tot);
        if (err != OWO_OK || !has_tot || total_i64 <= 0 || total_i64 > (int64_t)OWO_AUDIO_MAX_WAV_BYTES) {
            return pack_error_response(seq, cmd, OWO_ERR_PAYLOAD_TOO_LARGE, "invalid total_size", wire_out, wire_cap, wire_len_out);
        }

        bool is_final = false;
        bool has_final = false;
        err = json_get_bool(json, json_len, "final", &is_final, &has_final);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid final flag", wire_out, wire_cap, wire_len_out);
        }

        static char b64_buf[OWO_UPLOAD_MAX_B64_CHARS];
        bool has_data = false;
        err = json_get_string(json, json_len, "data_b64", b64_buf, sizeof(b64_buf), &has_data);
        if (err != OWO_OK || !has_data) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing or oversized data_b64", wire_out, wire_cap, wire_len_out);
        }

        uint8_t raw_chunk[OWO_UPLOAD_MAX_CHUNK_RAW_BYTES];
        size_t chunk_len = 0u;
        err = base64_decode(b64_buf, strlen(b64_buf), raw_chunk, sizeof(raw_chunk), &chunk_len);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "invalid base64 data", wire_out, wire_cap, wire_len_out);
        }
        if ((uint64_t)offset_i64 + (uint64_t)chunk_len > (uint64_t)total_i64) {
            return pack_error_response(seq, cmd, OWO_ERR_OVERFLOW, "chunk exceeds total_size", wire_out, wire_cap, wire_len_out);
        }
        if (kind == OWO_ASSET_KIND_FOLEY_WAV && offset_i64 == 0 && is_final) {
            owo_wav_info_t wav_info;
            err = owo_wav_parse_header(raw_chunk, chunk_len, &wav_info);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "invalid mono 16-bit PCM WAV", wire_out, wire_cap, wire_len_out);
            }
        }
        if (engine->storage.write_asset_chunk != NULL) {
            err = engine->storage.write_asset_chunk(
                engine->storage.ctx,
                asset_id,
                kind,
                (uint32_t)offset_i64,
                (uint32_t)total_i64,
                raw_chunk,
                chunk_len,
                is_final);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "asset write failed", wire_out, wire_cap, wire_len_out);
            }
        }
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"asset.upload\",\"code\":0,\"asset_id\":\"%s\","
            "\"bytes_written\":%zu,\"complete\":%s}",
            asset_id,
            chunk_len,
            is_final ? "true" : "false");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- asset.list --- */
    if (strcmp(cmd, "asset.list") == 0) {
        owo_asset_meta_t items[OWO_ASSET_MAX_LIST];
        size_t count = 0u;
        if (engine->storage.list_assets != NULL) {
            err = engine->storage.list_assets(engine->storage.ctx, items, OWO_ASSET_MAX_LIST, &count);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "asset list failed", wire_out, wire_cap, wire_len_out);
            }
        }
        size_t pos = (size_t)snprintf(resp, sizeof(resp), "{\"ok\":true,\"cmd\":\"asset.list\",\"code\":0,\"assets\":[");
        for (size_t i = 0u; i < count && pos + 128u < sizeof(resp); i++) {
            pos += (size_t)snprintf(
                resp + pos,
                sizeof(resp) - pos,
                "%s{\"asset_id\":\"%s\",\"kind\":\"%s\",\"size\":%u}",
                (i > 0u) ? "," : "",
                items[i].asset_id,
                (items[i].kind == OWO_ASSET_KIND_FOLEY_WAV) ? "foley_wav" : "avatar",
                (unsigned)items[i].size_bytes);
        }
        snprintf(resp + pos, sizeof(resp) - pos, "]}");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- asset.delete --- */
    if (strcmp(cmd, "asset.delete") == 0) {
        char asset_id[OWO_ASSET_ID_MAX + 1u];
        bool has_id = false;
        err = json_get_string(json, json_len, "asset_id", asset_id, sizeof(asset_id), &has_id);
        if (err != OWO_OK || !has_id || !owo_asset_id_is_valid(asset_id)) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid asset_id", wire_out, wire_cap, wire_len_out);
        }
        if (engine->storage.delete_asset != NULL) {
            err = engine->storage.delete_asset(engine->storage.ctx, asset_id);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "asset delete failed", wire_out, wire_cap, wire_len_out);
            }
        }
        snprintf(resp, sizeof(resp), "{\"ok\":true,\"cmd\":\"asset.delete\",\"code\":0,\"asset_id\":\"%s\"}", asset_id);
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- config.get / config.set --- */
    if (strcmp(cmd, "config.get") == 0 || strcmp(cmd, "config.set") == 0) {
        if (strcmp(cmd, "config.set") == 0) {
            /* Checks before effects (PROG-064): stage edits in a copy and validate atomically. */
            owo_device_config_t next = engine->config;
            int64_t i64 = 0;
            bool present = false;

            err = json_get_int(json, json_len, "amoled_brightness", &i64, &present);
            if (err != OWO_OK || (present && (i64 < 0 || i64 > 255))) {
                return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "amoled_brightness must be 0..255", wire_out, wire_cap, wire_len_out);
            }
            if (present) next.amoled_brightness = (uint8_t)i64;

            err = json_get_int(json, json_len, "audio_volume", &i64, &present);
            if (err != OWO_OK || (present && (i64 < 0 || i64 > OWO_AUDIO_VOLUME_MAX))) {
                return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "audio_volume must be 0..100", wire_out, wire_cap, wire_len_out);
            }
            if (present) next.audio_volume = (uint8_t)i64;

            bool bval = false;
            err = json_get_bool(json, json_len, "audio_muted", &bval, &present);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "invalid audio_muted", wire_out, wire_cap, wire_len_out);
            }
            if (present) next.audio_muted = bval;

            err = json_get_int(json, json_len, "rgb_brightness", &i64, &present);
            if (err != OWO_OK || (present && (i64 < 0 || i64 > 100))) {
                return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "rgb_brightness must be 0..100", wire_out, wire_cap, wire_len_out);
            }
            if (present) next.rgb.brightness_percent = (uint8_t)i64;

            err = json_get_int(json, json_len, "rgb_cap_ma", &i64, &present);
            if (err != OWO_OK || (present && (i64 < OWO_RGB_MIN_CAP_MA || i64 > OWO_RGB_HARD_MAX_CAP_MA))) {
                return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "rgb_cap_ma must be 50..200", wire_out, wire_cap, wire_len_out);
            }
            if (present) next.rgb.cap_ma = (uint16_t)i64;

            char tmp_str[24];
            err = json_get_string(json, json_len, "rgb_mode", tmp_str, sizeof(tmp_str), &present);
            if (err != OWO_OK || (present && owo_rgb_mode_from_string(tmp_str, &next.rgb.mode) != OWO_OK)) {
                return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid rgb_mode", wire_out, wire_cap, wire_len_out);
            }

            err = json_get_string(json, json_len, "rgb_color", tmp_str, sizeof(tmp_str), &present);
            if (err != OWO_OK || (present && owo_rgb_parse_hex_color(tmp_str, &next.rgb.color) != OWO_OK)) {
                return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid rgb_color", wire_out, wire_cap, wire_len_out);
            }

            err = json_get_string(json, json_len, "default_avatar", tmp_str, sizeof(tmp_str), &present);
            if (err != OWO_OK || (present && owo_avatar_state_from_string(tmp_str, &next.default_avatar) != OWO_OK)) {
                return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "invalid default_avatar", wire_out, wire_cap, wire_len_out);
            }

            err = json_get_bool(json, json_len, "wifi_enabled", &bval, &present);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "invalid wifi_enabled", wire_out, wire_cap, wire_len_out);
            }
            if (present) next.wifi_enabled = bval;

            err = owo_config_validate(&next);
            if (err != OWO_OK) {
                return pack_error_response(seq, cmd, err, "config validation failed", wire_out, wire_cap, wire_len_out);
            }
            if (engine->storage.save_config != NULL) {
                err = engine->storage.save_config(engine->storage.ctx, &next);
                if (err != OWO_OK) {
                    return pack_error_response(seq, cmd, err, "config save failed", wire_out, wire_cap, wire_len_out);
                }
            }
            engine->config = next;
            engine->avatar_sm.default_state = next.default_avatar;
            if (engine->runtime.apply_amoled_brightness != NULL) {
                engine->runtime.apply_amoled_brightness(engine->runtime.ctx, next.amoled_brightness);
            }
            refresh_rgb_output(engine);
        }

        char hex_out[8];
        (void)owo_rgb_format_hex_color(engine->config.rgb.color, hex_out, sizeof(hex_out));
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"%s\",\"code\":0,\"amoled_brightness\":%u,"
            "\"audio_volume\":%u,\"audio_muted\":%s,\"rgb_mode\":\"%s\","
            "\"rgb_color\":\"%s\",\"rgb_brightness\":%u,\"rgb_cap_ma\":%u,"
            "\"default_avatar\":\"%s\",\"wifi_enabled\":%s,\"wifi_configured\":%s}",
            cmd,
            (unsigned)engine->config.amoled_brightness,
            (unsigned)engine->config.audio_volume,
            engine->config.audio_muted ? "true" : "false",
            owo_rgb_mode_to_string(engine->config.rgb.mode),
            hex_out,
            (unsigned)engine->config.rgb.brightness_percent,
            (unsigned)engine->config.rgb.cap_ma,
            owo_avatar_state_to_string(engine->config.default_avatar),
            engine->config.wifi_enabled ? "true" : "false",
            engine->config.wifi_configured ? "true" : "false");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- telemetry.subscribe --- */
    if (strcmp(cmd, "telemetry.subscribe") == 0) {
        bool enabled = false;
        bool has_en = false;
        err = json_get_bool(json, json_len, "enabled", &enabled, &has_en);
        if (err != OWO_OK || !has_en) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "missing enabled boolean", wire_out, wire_cap, wire_len_out);
        }
        int64_t rate_i64 = OWO_TELEMETRY_DEFAULT_RATE_HZ;
        bool has_rate = false;
        err = json_get_int(json, json_len, "rate_hz", &rate_i64, &has_rate);
        if (err != OWO_OK || (enabled && (rate_i64 < OWO_TELEMETRY_MIN_RATE_HZ || rate_i64 > OWO_TELEMETRY_MAX_RATE_HZ))) {
            return pack_error_response(seq, cmd, OWO_ERR_INVALID_ARG, "rate_hz must be 1..30", wire_out, wire_cap, wire_len_out);
        }
        engine->telemetry_enabled = enabled;
        engine->telemetry_rate_hz = enabled ? (uint8_t)rate_i64 : 0u;
        engine->last_telemetry_ms = 0u;
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"telemetry.subscribe\",\"code\":0,\"enabled\":%s,\"rate_hz\":%u}",
            enabled ? "true" : "false",
            (unsigned)engine->telemetry_rate_hz);
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    /* --- system.factory_wipe --- */
    if (strcmp(cmd, "system.factory_wipe") == 0) {
        char confirm[32] = "";
        bool has_confirm = false;
        err = json_get_string(json, json_len, "confirm", confirm, sizeof(confirm), &has_confirm);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, OWO_ERR_CONFIRMATION_REQUIRED, "confirm must equal FACTORY_WIPE", wire_out, wire_cap, wire_len_out);
        }
        err = owo_factory_wipe_execute(has_confirm ? confirm : NULL, &engine->config, &engine->storage);
        if (err != OWO_OK) {
            return pack_error_response(seq, cmd, err, "factory wipe failed or unconfirmed", wire_out, wire_cap, wire_len_out);
        }
        owo_avatar_sm_init(&engine->avatar_sm, engine->config.default_avatar);
        owo_status_card_clear(&engine->status_card);
        engine->telemetry_enabled = false;
        engine->reboot_pending = true;
        refresh_rgb_output(engine);
        snprintf(
            resp,
            sizeof(resp),
            "{\"ok\":true,\"cmd\":\"system.factory_wipe\",\"code\":0,\"rebooting\":true}");
        return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
    }

    return pack_error_response(seq, cmd, OWO_ERR_UNKNOWN_COMMAND, "unknown command", wire_out, wire_cap, wire_len_out);
}

static owo_error_t handle_binary_pixel_frame(
    owo_protocol_engine_t *engine,
    uint16_t seq,
    const uint8_t *payload,
    size_t payload_len,
    uint8_t *wire_out,
    size_t wire_cap,
    size_t *wire_len_out) {
    owo_pixel_push_header_t hdr;
    owo_error_t err = owo_pixel_push_parse_header(payload, payload_len, &hdr);
    if (err != OWO_OK) {
        return pack_error_response(seq, "frame.push", err, "invalid pixel header or bounds", wire_out, wire_cap, wire_len_out);
    }

    owo_rm690b0_window_t win;
    owo_rect_t rect = {hdr.x, hdr.y, hdr.w, hdr.h};
    err = owo_rm690b0_align_window(rect, &win);
    if (err != OWO_OK) {
        return pack_error_response(seq, "frame.push", err, "display window out of bounds", wire_out, wire_cap, wire_len_out);
    }

    if (engine->runtime.push_pixels != NULL) {
        err = engine->runtime.push_pixels(
            engine->runtime.ctx,
            &hdr,
            &win,
            payload + OWO_PIXEL_HEADER_BYTES,
            (size_t)hdr.data_len);
        if (err != OWO_OK) {
            return pack_error_response(seq, "frame.push", err, "display push failed", wire_out, wire_cap, wire_len_out);
        }
    }

    char resp[256];
    snprintf(
        resp,
        sizeof(resp),
        "{\"ok\":true,\"cmd\":\"frame.push\",\"code\":0,\"x\":%u,\"y\":%u,\"w\":%u,\"h\":%u,\"flushed\":%s}",
        (unsigned)hdr.x,
        (unsigned)hdr.y,
        (unsigned)hdr.w,
        (unsigned)hdr.h,
        ((hdr.flags & 0x01u) != 0u) ? "true" : "false");
    return pack_json_response(seq, resp, wire_out, wire_cap, wire_len_out);
}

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
    refresh_rgb_output(engine);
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

    uint8_t raw_buf[OWO_PROTOCOL_MAX_RAW_FRAME_BYTES];
    owo_frame_view_t view;
    owo_error_t err = owo_frame_unpack_wire(cobs_frame, cobs_length, raw_buf, sizeof(raw_buf), &view);
    if (err != OWO_OK) {
        return pack_error_response(
            0u, "frame", err, "frame decode or CRC check failed", wire_resp_out, wire_resp_capacity, wire_resp_length_out);
    }

    if (view.frame_type == OWO_FRAME_COMMAND) {
        return handle_json_command(
            engine,
            view.sequence_id,
            (const char *)view.payload,
            view.payload_length,
            wire_resp_out,
            wire_resp_capacity,
            wire_resp_length_out);
    }
    if (view.frame_type == OWO_FRAME_BINARY_PIXEL) {
        return handle_binary_pixel_frame(
            engine,
            view.sequence_id,
            view.payload,
            view.payload_length,
            wire_resp_out,
            wire_resp_capacity,
            wire_resp_length_out);
    }

    return pack_error_response(
        view.sequence_id,
        "frame",
        OWO_ERR_FRAMING,
        "unexpected host frame_type",
        wire_resp_out,
        wire_resp_capacity,
        wire_resp_length_out);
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
            *has_response_out = true;
            return pack_error_response(
                0u,
                "frame",
                OWO_ERR_PAYLOAD_TOO_LARGE,
                "frame exceeded maximum wire length",
                wire_resp_out,
                wire_resp_capacity,
                wire_resp_length_out);
        }
        if (engine->rx_cobs_len == 0u) {
            /* Consecutive 0x00 delimiters are ignored for clean resync. */
            return OWO_OK;
        }
        size_t len = engine->rx_cobs_len;
        engine->rx_cobs_len = 0u;
        *has_response_out = true;
        return owo_protocol_handle_cobs_frame(
            engine,
            engine->rx_cobs_buf,
            len,
            wire_resp_out,
            wire_resp_capacity,
            wire_resp_length_out);
    }

    if (engine->rx_overflowed) {
        /* Discard remaining bytes until the next 0x00 delimiter. */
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

    uint32_t period_ms = 1000u / (uint32_t)engine->telemetry_rate_hz;
    if (engine->last_telemetry_ms != 0u && (now_ms - engine->last_telemetry_ms) < period_ms) {
        return OWO_OK;
    }
    engine->last_telemetry_ms = now_ms;

    char rgb_hex[8];
    (void)owo_rgb_format_hex_color(engine->config.rgb.color, rgb_hex, sizeof(rgb_hex));
    bool pad_docked = (engine->runtime.read_pad_docked != NULL)
                          ? engine->runtime.read_pad_docked(engine->runtime.ctx)
                          : false;
    bool audio_active = (engine->runtime.is_audio_active != NULL)
                            ? engine->runtime.is_audio_active(engine->runtime.ctx)
                            : false;

    const owo_rgb_color_t *l = engine->last_rgb_frame.leds;
    char body[768];
    int n = snprintf(
        body,
        sizeof(body),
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
    if (n < 0 || (size_t)n >= sizeof(body)) {
        return OWO_ERR_OVERFLOW;
    }

    owo_error_t err = owo_frame_pack_wire(
        OWO_FRAME_EVENT,
        0u,
        (const uint8_t *)body,
        (size_t)n,
        wire_event_out,
        wire_event_capacity,
        wire_event_length_out);
    if (err != OWO_OK) {
        return err;
    }
    *emitted_out = true;
    return OWO_OK;
}

void owo_protocol_on_disconnect(owo_protocol_engine_t *engine) {
    if (engine == NULL) {
        return;
    }
    engine->rx_cobs_len = 0u;
    engine->rx_overflowed = false;
    engine->telemetry_enabled = false;
    engine->telemetry_rate_hz = 0u;
    engine->last_telemetry_ms = 0u;
}

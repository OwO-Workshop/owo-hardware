#include "test_framework.h"
#include "owo_pins.h"
#include "owo_pogo_dock.h"
#include "owo_protocol.h"

typedef struct {
    bool pad_docked;
    bool audio_active;
    uint32_t now_ms;
    int play_foley_calls;
    int stop_foley_calls;
    char last_foley_clip[OWO_ASSET_ID_MAX + 1u];
    uint8_t last_foley_vol;
    int pixel_push_calls;
    owo_rm690b0_window_t last_window;
    int render_display_calls;
    int scene_strip_push_calls;
    owo_avatar_state_t last_rendered_avatar;
    bool last_rendered_card_active;
    bool last_rendered_anim_active;
    int abort_upload_calls;
    char last_aborted_asset[OWO_ASSET_ID_MAX + 1u];
    owo_asset_kind_t last_aborted_kind;
    int rgb_apply_calls;
    int brightness_apply_calls;
    uint8_t last_brightness;
    int wipe_nvs_calls;
    int wipe_wifi_calls;
    int wipe_fs_calls;
    int enter_bootloader_calls;
    int save_wifi_calls;
    char last_wifi_ssid[OWO_WIFI_SSID_MAX + 1u];
    owo_asset_meta_t assets[OWO_ASSET_MAX_LIST];
    size_t asset_count;
} sim_env_t;

static owo_error_t sim_save_cfg(void *ctx, const owo_device_config_t *cfg) {
    (void)ctx; (void)cfg; return OWO_OK;
}
static owo_error_t sim_save_wifi(void *ctx, const char *ssid, const char *password) {
    (void)password;
    sim_env_t *e = (sim_env_t *)ctx;
    e->save_wifi_calls++;
    strncpy(e->last_wifi_ssid, ssid, OWO_WIFI_SSID_MAX);
    e->last_wifi_ssid[OWO_WIFI_SSID_MAX] = '\0';
    return OWO_OK;
}
static owo_error_t sim_erase_nvs(void *ctx) { ((sim_env_t *)ctx)->wipe_nvs_calls++; return OWO_OK; }
static owo_error_t sim_erase_wifi(void *ctx) { ((sim_env_t *)ctx)->wipe_wifi_calls++; return OWO_OK; }
static owo_error_t sim_format_fs(void *ctx) {
    sim_env_t *e = (sim_env_t *)ctx;
    e->wipe_fs_calls++;
    e->asset_count = 0u;
    return OWO_OK;
}
static owo_error_t sim_write_asset(
    void *ctx,
    const char *asset_id,
    owo_asset_kind_t kind,
    uint32_t offset,
    uint32_t total_size,
    const uint8_t *data,
    size_t data_len,
    bool is_final) {
    (void)offset; (void)data; (void)data_len;
    sim_env_t *e = (sim_env_t *)ctx;
    if (is_final) {
        for (size_t i = 0; i < e->asset_count; i++) {
            if (strcmp(e->assets[i].asset_id, asset_id) == 0 && e->assets[i].kind == kind) {
                e->assets[i].size_bytes = total_size;
                return OWO_OK;
            }
        }
        if (e->asset_count >= OWO_ASSET_MAX_LIST) return OWO_ERR_OVERFLOW;
        strncpy(e->assets[e->asset_count].asset_id, asset_id, OWO_ASSET_ID_MAX);
        e->assets[e->asset_count].asset_id[OWO_ASSET_ID_MAX] = '\0';
        e->assets[e->asset_count].kind = kind;
        e->assets[e->asset_count].size_bytes = total_size;
        e->asset_count++;
    }
    return OWO_OK;
}
static void sim_abort_upload(void *ctx, const char *asset_id, owo_asset_kind_t kind) {
    sim_env_t *e = (sim_env_t *)ctx;
    e->abort_upload_calls++;
    strncpy(e->last_aborted_asset, asset_id, OWO_ASSET_ID_MAX);
    e->last_aborted_asset[OWO_ASSET_ID_MAX] = '\0';
    e->last_aborted_kind = kind;
}
static owo_error_t sim_delete_asset(
    void *ctx,
    const char *asset_id,
    bool has_kind,
    owo_asset_kind_t kind) {
    sim_env_t *e = (sim_env_t *)ctx;
    size_t matches = 0u;
    size_t match_idx = 0u;
    for (size_t i = 0; i < e->asset_count; i++) {
        if (strcmp(e->assets[i].asset_id, asset_id) == 0 &&
            (!has_kind || e->assets[i].kind == kind)) {
            matches++;
            match_idx = i;
        }
    }
    if (matches == 0u) {
        return OWO_ERR_NOT_FOUND;
    }
    if (!has_kind && matches > 1u) {
        return OWO_ERR_INVALID_ARG;
    }
    e->assets[match_idx] = e->assets[e->asset_count - 1u];
    e->asset_count--;
    return OWO_OK;
}
static owo_error_t sim_list_assets(void *ctx, owo_asset_meta_t *out_items, size_t max_items, size_t *out_count) {
    sim_env_t *e = (sim_env_t *)ctx;
    size_t n = e->asset_count < max_items ? e->asset_count : max_items;
    for (size_t i = 0; i < n; i++) out_items[i] = e->assets[i];
    *out_count = n;
    return OWO_OK;
}
static bool sim_asset_exists(void *ctx, const char *asset_id, owo_asset_kind_t kind) {
    sim_env_t *e = (sim_env_t *)ctx;
    for (size_t i = 0; i < e->asset_count; i++) {
        if (strcmp(e->assets[i].asset_id, asset_id) == 0 && e->assets[i].kind == kind) return true;
    }
    return false;
}
static uint32_t sim_free_kb(void *ctx) { (void)ctx; return 10240u; }
static bool sim_mute_now(void *ctx) { ((sim_env_t *)ctx)->audio_active = false; return true; }

static owo_error_t sim_play_foley(void *ctx, const char *clip_id, uint8_t vol) {
    sim_env_t *e = (sim_env_t *)ctx;
    e->play_foley_calls++;
    strncpy(e->last_foley_clip, clip_id, OWO_ASSET_ID_MAX);
    e->last_foley_clip[OWO_ASSET_ID_MAX] = '\0';
    e->last_foley_vol = vol;
    e->audio_active = true;
    return OWO_OK;
}
static void sim_stop_foley(void *ctx) {
    sim_env_t *e = (sim_env_t *)ctx;
    e->stop_foley_calls++;
    e->audio_active = false;
}
static owo_error_t sim_push_pixels(
    void *ctx, const owo_pixel_push_header_t *hdr, const owo_rm690b0_window_t *win,
    const uint8_t *data, size_t len) {
    (void)hdr; (void)data; (void)len;
    sim_env_t *e = (sim_env_t *)ctx;
    e->pixel_push_calls++;
    e->last_window = *win;
    return OWO_OK;
}
static owo_error_t sim_scene_push_strip(
    void *ctx, const owo_pixel_push_header_t *hdr, const owo_rm690b0_window_t *win,
    const uint8_t *data, size_t len) {
    (void)hdr; (void)win; (void)data; (void)len;
    ((sim_env_t *)ctx)->scene_strip_push_calls++;
    return OWO_OK;
}
static owo_error_t sim_render_display(
    void *ctx, const owo_avatar_sm_t *avatar_sm, const owo_status_card_t *card) {
    static uint8_t strip_buf[OWO_DISPLAY_STRIP_BYTES_DEFAULT];
    sim_env_t *e = (sim_env_t *)ctx;
    e->render_display_calls++;
    e->last_rendered_avatar = avatar_sm->current_state;
    e->last_rendered_card_active = card->active;
    e->last_rendered_anim_active = avatar_sm->anim_active;
    return owo_display_composite_scene(
        avatar_sm, card, strip_buf, sizeof(strip_buf),
        OWO_DISPLAY_STRIP_LINES_DEFAULT, sim_scene_push_strip, ctx);
}
static void sim_apply_brightness(void *ctx, uint8_t b) {
    sim_env_t *e = (sim_env_t *)ctx;
    e->brightness_apply_calls++;
    e->last_brightness = b;
}
static void sim_apply_rgb(void *ctx, const owo_rgb_frame_t *frame) {
    (void)frame; ((sim_env_t *)ctx)->rgb_apply_calls++;
}
static bool sim_pad_docked(void *ctx) { return ((sim_env_t *)ctx)->pad_docked; }
static bool sim_is_audio_active(void *ctx) { return ((sim_env_t *)ctx)->audio_active; }
static uint32_t sim_now_ms(void *ctx) { return ((sim_env_t *)ctx)->now_ms; }
static void sim_enter_bootloader(void *ctx) { ((sim_env_t *)ctx)->enter_bootloader_calls++; }

static bool init_sim_engine(owo_protocol_engine_t *eng, sim_env_t *env) {
    memset(env, 0, sizeof(*env));
    env->pad_docked = true;
    env->now_ms = 1000u;

    owo_storage_port_t sp = {
        .ctx = env,
        .save_config = sim_save_cfg,
        .save_wifi_creds = sim_save_wifi,
        .erase_nvs_user = sim_erase_nvs,
        .erase_wifi_creds = sim_erase_wifi,
        .format_asset_fs = sim_format_fs,
        .write_asset_chunk = sim_write_asset,
        .abort_asset_upload = sim_abort_upload,
        .delete_asset = sim_delete_asset,
        .list_assets = sim_list_assets,
        .asset_exists = sim_asset_exists,
        .free_storage_kb = sim_free_kb,
        .mute_audio_now = sim_mute_now,
    };
    owo_runtime_port_t rp = {
        .ctx = env,
        .play_foley = sim_play_foley,
        .stop_foley = sim_stop_foley,
        .push_pixels = sim_push_pixels,
        .render_display = sim_render_display,
        .apply_amoled_brightness = sim_apply_brightness,
        .apply_rgb_frame = sim_apply_rgb,
        .read_pad_docked = sim_pad_docked,
        .is_audio_active = sim_is_audio_active,
        .now_ms = sim_now_ms,
        .enter_bootloader = sim_enter_bootloader,
    };

    const bool has_soft_start = (OWO_PIN_AUDIO_PWR_EN != OWO_PIN_NC);
    owo_protocol_engine_init(eng, has_soft_start, &sp, &rp);
    if (owo_audio_sequencer_on_usb_enumerated(&eng->audio_seq, 100u) != OWO_OK) return false;
    if (owo_audio_sequencer_tick(&eng->audio_seq, 150u) != OWO_OK) return false;
    return true;
}

static bool send_json_command(
    owo_protocol_engine_t *eng,
    uint16_t seq,
    const char *json_cmd,
    char *resp_json_out,
    size_t resp_cap,
    uint16_t *resp_seq_out) {
    uint8_t wire_req[OWO_PROTOCOL_MAX_COBS_BYTES + 1u];
    size_t wire_req_len = 0;
    if (owo_frame_pack_wire(
            OWO_FRAME_COMMAND, seq, (const uint8_t *)json_cmd, strlen(json_cmd),
            wire_req, sizeof(wire_req), &wire_req_len) != OWO_OK) {
        return false;
    }
    uint8_t wire_resp[OWO_PROTOCOL_MAX_COBS_BYTES + 1u];
    size_t wire_resp_len = 0;
    bool has_resp = false;
    for (size_t i = 0; i < wire_req_len; i++) {
        if (owo_protocol_feed_byte(eng, wire_req[i], wire_resp, sizeof(wire_resp), &wire_resp_len, &has_resp) != OWO_OK) {
            return false;
        }
    }
    if (!has_resp || wire_resp_len < 2u || wire_resp[wire_resp_len - 1u] != 0x00u) return false;

    uint8_t raw_resp[OWO_PROTOCOL_MAX_RAW_FRAME_BYTES];
    owo_frame_view_t view;
    if (owo_frame_unpack_wire(wire_resp, wire_resp_len - 1u, raw_resp, sizeof(raw_resp), &view) != OWO_OK) return false;
    if (view.frame_type != OWO_FRAME_RESPONSE || view.payload_length >= resp_cap) return false;
    memcpy(resp_json_out, view.payload, view.payload_length);
    resp_json_out[view.payload_length] = '\0';
    if (resp_seq_out != NULL) *resp_seq_out = view.sequence_id;
    return true;
}

static bool test_hello_info_avatar_foley_rgb_and_card_flow(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    char resp[1024];
    uint16_t rseq = 0;

    OWO_ASSERT(send_json_command(&eng, 1u, "{\"cmd\":\"hello\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_EQ_INT(1u, rseq);
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"hw_rev\":\"S1-Audio V3\"");
    OWO_ASSERT_CONTAINS(resp, OWO_BOARD_NAME);

    OWO_ASSERT(send_json_command(&eng, 2u, "{\"cmd\":\"device.info\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"audio_hpf_hz\":300");
    OWO_ASSERT_CONTAINS(resp, "\"audio_gain_db\":6");
    OWO_ASSERT_CONTAINS(resp, "\"rgb_speed\":50");

    OWO_ASSERT(send_json_command(
        &eng, 3u,
        "{\"cmd\":\"avatar.set\",\"state\":\"thinking\",\"subtitle\":\"Coding\\u2026\",\"foley\":\"chime_soft\"}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"foley_played\":true");
    OWO_ASSERT_EQ_INT(1, env.play_foley_calls);
    OWO_ASSERT_EQ_STR("chime_soft", env.last_foley_clip);

    OWO_ASSERT(send_json_command(
        &eng, 4u, "{\"cmd\":\"foley.play\",\"clip_id\":\"click_confirm\",\"volume\":85}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_EQ_INT(85u, env.last_foley_vol);

    OWO_ASSERT(send_json_command(
        &eng, 5u, "{\"cmd\":\"foley.play\",\"clip_id\":\"missing_clip\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_NOT_FOUND\"");

    OWO_ASSERT(send_json_command(
        &eng, 6u, "{\"cmd\":\"rgb.set\",\"mode\":\"solid\",\"color\":\"#FFFFFF\",\"brightness\":100}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"clamped\":true");
    OWO_ASSERT(eng.last_rgb_frame.estimated_ma <= OWO_RGB_DEFAULT_CAP_MA);

    OWO_ASSERT(send_json_command(
        &eng, 7u, "{\"cmd\":\"card.show\",\"title\":\"Tests\",\"lines\":[\"All green\"],\"progress\":100,\"accent\":\"#22C55E\"}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"card_active\":true");

    OWO_ASSERT(send_json_command(&eng, 8u, "{\"cmd\":\"card.clear\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"card_active\":false");
    return true;
}

static bool test_binary_frame_push_telemetry_throttle_and_factory_wipe(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    /* Binary frame.push RLE: 2x2 rect encoded as 1 run of 4 pixels (3 bytes). */
    uint8_t pix[15];
    memset(pix, 0, sizeof(pix));
    pix[1] = 4; pix[3] = 6; pix[5] = 2; pix[7] = 2;
    pix[8] = OWO_PIXEL_ENC_RGB565_RLE;
    pix[9] = 1;
    pix[11] = 3;
    pix[12] = 4; pix[13] = 0xF8; pix[14] = 0x00;

    uint8_t wire_req[128];
    size_t wire_req_len = 0;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_pack_wire(OWO_FRAME_BINARY_PIXEL, 20u, pix, sizeof(pix), wire_req, sizeof(wire_req), &wire_req_len));

    uint8_t wire_resp[512];
    size_t wire_resp_len = 0;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_handle_cobs_frame(&eng, wire_req, wire_req_len - 1u, wire_resp, sizeof(wire_resp), &wire_resp_len));

    uint8_t raw_resp[512];
    owo_frame_view_t view;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_unpack_wire(wire_resp, wire_resp_len - 1u, raw_resp, sizeof(raw_resp), &view));
    OWO_ASSERT_EQ_INT(20u, view.sequence_id);
    OWO_ASSERT_EQ_INT(1, env.pixel_push_calls);
    OWO_ASSERT_EQ_INT(6u + OWO_RM690B0_GRAM_Y_OFFSET, env.last_window.row_start);

    /* Subscribe @ 25 Hz (40 ms period) and verify emission at now_ms == 0 + rate throttling. */
    char resp[1024];
    uint16_t rseq = 0;
    OWO_ASSERT(send_json_command(&eng, 21u, "{\"cmd\":\"telemetry.subscribe\",\"enabled\":true,\"rate_hz\":25}", resp, sizeof(resp), &rseq));

    uint8_t evt_wire[1024];
    size_t evt_len = 0;
    bool emitted = false;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_maybe_emit_telemetry(&eng, 0u, evt_wire, sizeof(evt_wire), &evt_len, &emitted));
    OWO_ASSERT(emitted);
    /* Too soon (20 ms < 40 ms) -> throttled! */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_maybe_emit_telemetry(&eng, 20u, evt_wire, sizeof(evt_wire), &evt_len, &emitted));
    OWO_ASSERT(!emitted);
    /* At 40 ms -> emits again! */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_maybe_emit_telemetry(&eng, 40u, evt_wire, sizeof(evt_wire), &evt_len, &emitted));
    OWO_ASSERT(emitted);

    /* Factory wipe without confirm fails; with FACTORY_WIPE sets reboot_pending and purges storage. */
    OWO_ASSERT(send_json_command(&eng, 22u, "{\"cmd\":\"system.factory_wipe\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_CONFIRMATION_REQUIRED\"");
    OWO_ASSERT(!eng.reboot_pending);

    OWO_ASSERT(send_json_command(&eng, 23u, "{\"cmd\":\"system.factory_wipe\",\"confirm\":\"FACTORY_WIPE\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"rebooting\":true");
    OWO_ASSERT_EQ_INT(1, env.wipe_nvs_calls);
    OWO_ASSERT_EQ_INT(1, env.wipe_wifi_calls);
    OWO_ASSERT_EQ_INT(1, env.wipe_fs_calls);
    OWO_ASSERT(eng.reboot_pending);
    return true;
}

static bool test_json_hardening_and_corrupt_oversized_resync(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    char resp[512];
    uint16_t rseq = 0;

    /* Trailing garbage after valid JSON object must be rejected as ERR_FRAMING. */
    OWO_ASSERT(send_json_command(&eng, 50u, "{\"cmd\":\"hello\"} GARBAGE", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_FRAMING\"");

    /* Unknown cmd containing escaped quote must produce valid escaped JSON NACK. */
    OWO_ASSERT(send_json_command(&eng, 51u, "{\"cmd\":\"bad\\\"cmd\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_UNKNOWN_COMMAND\"");
    OWO_ASSERT_CONTAINS(resp, "\"cmd\":\"bad\\\"cmd\"");

    /* Trailing comma in card.show lines must be rejected. */
    OWO_ASSERT(send_json_command(&eng, 52u, "{\"cmd\":\"card.show\",\"title\":\"T\",\"lines\":[\"a\",]}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":false");

    /* Oversized frame NACKs cleanly and recovers immediately. */
    uint8_t wire_resp[512];
    size_t wire_resp_len = 0;
    bool has_resp = false;
    for (size_t i = 0; i < OWO_PROTOCOL_MAX_COBS_BYTES + 20u; i++) {
        OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_feed_byte(&eng, 0x41u, wire_resp, sizeof(wire_resp), &wire_resp_len, &has_resp));
        OWO_ASSERT(!has_resp);
    }
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_feed_byte(&eng, 0x00u, wire_resp, sizeof(wire_resp), &wire_resp_len, &has_resp));
    OWO_ASSERT(has_resp);

    OWO_ASSERT(send_json_command(&eng, 99u, "{\"cmd\":\"hello\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_EQ_INT(99u, rseq);
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    return true;
}

static bool test_config_wifi_assets_multichunk_wav_and_anim(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    char resp[1024];
    uint16_t rseq = 0;

    /* config.set rejects unsafe rgb_cap_ma atomically; accepts write-only wifi creds without leaking password. */
    OWO_ASSERT(send_json_command(
        &eng, 30u, "{\"cmd\":\"config.set\",\"amoled_brightness\":120,\"rgb_cap_ma\":250}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_INVALID_ARG\"");
    OWO_ASSERT_EQ_INT(OWO_DISPLAY_BRIGHTNESS_DEFAULT, eng.config.amoled_brightness);

    OWO_ASSERT(send_json_command(
        &eng, 31u,
        "{\"cmd\":\"config.set\",\"amoled_brightness\":120,\"audio_volume\":55,\"rgb_speed\":80,"
        "\"rgb_cap_ma\":160,\"wifi_ssid\":\"LabWiFi\",\"wifi_password\":\"supersecret\"}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"wifi_configured\":true");
    OWO_ASSERT(strstr(resp, "supersecret") == NULL);
    OWO_ASSERT_EQ_INT(1, env.save_wifi_calls);
    OWO_ASSERT_EQ_STR("LabWiFi", env.last_wifi_ssid);

    /* config.set audio_muted=true stops playback; foley.mute also works. */
    OWO_ASSERT(send_json_command(&eng, 32u, "{\"cmd\":\"config.set\",\"audio_muted\":true}", resp, sizeof(resp), &rseq));
    OWO_ASSERT(env.stop_foley_calls >= 1);

    /* Built-in clip ID overwrite rejected. */
    OWO_ASSERT(send_json_command(
        &eng, 33u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"click_confirm\",\"kind\":\"foley_wav\","
        "\"offset\":0,\"total_size\":4,\"data_b64\":\"AAAA\",\"final\":true}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_INVALID_ARG\"");

    /* Multi-chunk non-WAV foley_wav upload rejected immediately on chunk 0! */
    OWO_ASSERT(send_json_command(
        &eng, 34u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"bad_wav\",\"kind\":\"foley_wav\","
        "\"offset\":0,\"total_size\":4096,\"data_b64\":\"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\",\"final\":false}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_UNSUPPORTED_FORMAT\"");

    /* Avatar upload + anim.play existence check. */
    OWO_ASSERT(send_json_command(&eng, 35u, "{\"cmd\":\"anim.play\",\"asset_id\":\"avatar_01\",\"duration_ms\":500}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_NOT_FOUND\"");

    OWO_ASSERT(send_json_command(
        &eng, 36u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"avatar_01\",\"kind\":\"avatar\","
        "\"offset\":0,\"total_size\":4,\"data_b64\":\"AQIDBA==\",\"final\":true}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");

    OWO_ASSERT(send_json_command(&eng, 37u, "{\"cmd\":\"anim.play\",\"asset_id\":\"avatar_01\",\"duration_ms\":500}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT(eng.avatar_sm.anim_active);

    OWO_ASSERT(send_json_command(&eng, 38u, "{\"cmd\":\"asset.delete\",\"asset_id\":\"avatar_01\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    return true;
}

static bool test_pogo_dock_transition_emits_immediate_telemetry_state(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    owo_pogo_dock_state_t dock;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_init(&dock, true));
    env.pad_docked = owo_pogo_dock_is_pad_docked(&dock);

    /* Subscribe telemetry at 1 Hz (1000 ms period) and emit initial undocked frame at t=0. */
    char resp[512];
    uint16_t rseq = 0;
    OWO_ASSERT(send_json_command(&eng, 60u, "{\"cmd\":\"telemetry.subscribe\",\"enabled\":true,\"rate_hz\":1}", resp, sizeof(resp), &rseq));

    uint8_t evt_wire[1024];
    uint8_t evt_raw[1024];
    owo_frame_view_t evt_view;
    char evt_json[1024];
    size_t evt_len = 0;
    bool emitted = false;

    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_maybe_emit_telemetry(&eng, 0u, evt_wire, sizeof(evt_wire), &evt_len, &emitted));
    OWO_ASSERT(emitted);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_unpack_wire(evt_wire, evt_len - 1u, evt_raw, sizeof(evt_raw), &evt_view));
    OWO_ASSERT(evt_view.payload_length < sizeof(evt_json));
    memcpy(evt_json, evt_view.payload, evt_view.payload_length);
    evt_json[evt_view.payload_length] = '\0';
    OWO_ASSERT_CONTAINS(evt_json, "\"pad_docked\":false");

    /* Valid OwO Pad docks across 25 ms (still well inside 1000 ms telemetry throttle window). */
    bool transitioned = false;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 10u, &transitioned));
    OWO_ASSERT(!transitioned);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, true, 35u, &transitioned));
    OWO_ASSERT(transitioned);
    env.pad_docked = owo_pogo_dock_is_pad_docked(&dock);
    owo_protocol_request_immediate_telemetry(&eng);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_maybe_emit_telemetry(&eng, 35u, evt_wire, sizeof(evt_wire), &evt_len, &emitted));
    OWO_ASSERT(emitted);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_unpack_wire(evt_wire, evt_len - 1u, evt_raw, sizeof(evt_raw), &evt_view));
    OWO_ASSERT(evt_view.payload_length < sizeof(evt_json));
    memcpy(evt_json, evt_view.payload, evt_view.payload_length);
    evt_json[evt_view.payload_length] = '\0';
    OWO_ASSERT_CONTAINS(evt_json, "\"pad_docked\":true");

    /* Port 4 overcurrent fault drops power & triggers immediate pad_docked=false telemetry. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_pogo_dock_step(&dock, 1650u, false, 40u, &transitioned));
    OWO_ASSERT(transitioned);
    env.pad_docked = owo_pogo_dock_is_pad_docked(&dock);
    owo_protocol_request_immediate_telemetry(&eng);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_maybe_emit_telemetry(&eng, 40u, evt_wire, sizeof(evt_wire), &evt_len, &emitted));
    OWO_ASSERT(emitted);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_unpack_wire(evt_wire, evt_len - 1u, evt_raw, sizeof(evt_raw), &evt_view));
    OWO_ASSERT(evt_view.payload_length < sizeof(evt_json));
    memcpy(evt_json, evt_view.payload, evt_view.payload_length);
    evt_json[evt_view.payload_length] = '\0';
    OWO_ASSERT_CONTAINS(evt_json, "\"pad_docked\":false");
    return true;
}

static bool test_display_dirty_and_render_dispatch_for_avatar_card_anim(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    /* Engine starts dirty so boot flush draws the stock idle avatar (25 strips = 600x450). */
    OWO_ASSERT(eng.display_dirty);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_flush_display(&eng));
    OWO_ASSERT(!eng.display_dirty);
    OWO_ASSERT_EQ_INT(1, env.render_display_calls);
    OWO_ASSERT_EQ_INT(25, env.scene_strip_push_calls);
    OWO_ASSERT_EQ_INT(OWO_AVATAR_IDLE, env.last_rendered_avatar);

    /* Second flush with nothing dirty is a clean no-op. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_flush_display(&eng));
    OWO_ASSERT_EQ_INT(1, env.render_display_calls);

    char resp[1024];
    uint16_t rseq = 0;

    /* avatar.set marks display dirty and flush renders the new state. */
    OWO_ASSERT(send_json_command(&eng, 60u, "{\"cmd\":\"avatar.set\",\"state\":\"working\",\"subtitle\":\"Compiling\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT(eng.display_dirty);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_flush_display(&eng));
    OWO_ASSERT(!eng.display_dirty);
    OWO_ASSERT_EQ_INT(2, env.render_display_calls);
    OWO_ASSERT_EQ_INT(OWO_AVATAR_WORKING, env.last_rendered_avatar);

    /* card.show marks display dirty and flush renders the active status card. */
    OWO_ASSERT(send_json_command(&eng, 61u, "{\"cmd\":\"card.show\",\"title\":\"Deploy\",\"progress\":50}", resp, sizeof(resp), &rseq));
    OWO_ASSERT(eng.display_dirty);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_flush_display(&eng));
    OWO_ASSERT_EQ_INT(3, env.render_display_calls);
    OWO_ASSERT(env.last_rendered_card_active);

    /* card.clear marks display dirty and flush restores avatar rendering. */
    OWO_ASSERT(send_json_command(&eng, 62u, "{\"cmd\":\"card.clear\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT(eng.display_dirty);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_flush_display(&eng));
    OWO_ASSERT_EQ_INT(4, env.render_display_calls);
    OWO_ASSERT(!env.last_rendered_card_active);

    /* anim.play marks display dirty and flush renders with anim_active == true. */
    OWO_ASSERT(send_json_command(
        &eng, 63u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"sparkle\",\"kind\":\"avatar\","
        "\"offset\":0,\"total_size\":4,\"data_b64\":\"AQIDBA==\",\"final\":true}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT(send_json_command(&eng, 64u, "{\"cmd\":\"anim.play\",\"asset_id\":\"sparkle\",\"duration_ms\":500}", resp, sizeof(resp), &rseq));
    OWO_ASSERT(eng.display_dirty);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_flush_display(&eng));
    OWO_ASSERT_EQ_INT(5, env.render_display_calls);
    OWO_ASSERT(env.last_rendered_anim_active);

    /* Partial-rect frame.push while display_dirty flushes the queued scene first. */
    OWO_ASSERT(send_json_command(&eng, 65u, "{\"cmd\":\"avatar.set\",\"state\":\"happy\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT(eng.display_dirty);
    uint8_t pix[15];
    memset(pix, 0, sizeof(pix));
    pix[1] = 4; pix[3] = 6; pix[5] = 2; pix[7] = 2;
    pix[8] = OWO_PIXEL_ENC_RGB565_RLE;
    pix[9] = 1;
    pix[11] = 3;
    pix[12] = 4; pix[13] = 0xF8; pix[14] = 0x00;
    uint8_t wire_req[128], wire_resp[512];
    size_t wire_req_len = 0u, wire_resp_len = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_pack_wire(OWO_FRAME_BINARY_PIXEL, 66u, pix, sizeof(pix), wire_req, sizeof(wire_req), &wire_req_len));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_handle_cobs_frame(&eng, wire_req, wire_req_len - 1u, wire_resp, sizeof(wire_resp), &wire_resp_len));
    OWO_ASSERT(!eng.display_dirty);
    OWO_ASSERT_EQ_INT(6, env.render_display_calls);
    return true;
}

static bool test_asset_upload_contiguous_offset_and_abort_cleanup(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    char resp[1024];
    uint16_t rseq = 0;

    /* Chunk starting at offset > 0 with no active session MUST be rejected with ERR_FRAMING. */
    OWO_ASSERT(send_json_command(
        &eng, 70u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"gap_ava\",\"kind\":\"avatar\","
        "\"offset\":4,\"total_size\":8,\"data_b64\":\"AQIDBA==\",\"final\":true}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_FRAMING\"");

    /* Start valid multi-chunk upload at offset 0 (4 of 8 bytes). */
    OWO_ASSERT(send_json_command(
        &eng, 71u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"multi_ava\",\"kind\":\"avatar\","
        "\"offset\":0,\"total_size\":8,\"data_b64\":\"AQIDBA==\",\"final\":false}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT(eng.upload_session.active);
    OWO_ASSERT_EQ_INT(4u, eng.upload_session.expected_offset);

    /* Out-of-order offset (1 instead of 4) or mismatched total_size MUST be rejected with ERR_FRAMING. */
    OWO_ASSERT(send_json_command(
        &eng, 72u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"multi_ava\",\"kind\":\"avatar\","
        "\"offset\":1,\"total_size\":8,\"data_b64\":\"AQIDBA==\",\"final\":false}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_FRAMING\"");

    OWO_ASSERT(send_json_command(
        &eng, 73u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"multi_ava\",\"kind\":\"avatar\","
        "\"offset\":4,\"total_size\":12,\"data_b64\":\"AQIDBA==\",\"final\":false}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_FRAMING\"");

    /* Non-final chunk reaching total_size must be rejected with ERR_FRAMING (prevents wedged .tmp). */
    OWO_ASSERT(send_json_command(
        &eng, 74u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"multi_ava\",\"kind\":\"avatar\","
        "\"offset\":4,\"total_size\":8,\"data_b64\":\"BQYHCA==\",\"final\":false}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_FRAMING\"");

    /* Contiguous chunk 2 at offset 4 with final:true completes upload cleanly. */
    OWO_ASSERT(send_json_command(
        &eng, 75u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"multi_ava\",\"kind\":\"avatar\","
        "\"offset\":4,\"total_size\":8,\"data_b64\":\"BQYHCA==\",\"final\":true}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"complete\":true");
    OWO_ASSERT(!eng.upload_session.active);

    /* Starting a different upload at offset 0 aborts the prior unfinished upload .tmp. */
    OWO_ASSERT(send_json_command(
        &eng, 76u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"first_partial\",\"kind\":\"avatar\","
        "\"offset\":0,\"total_size\":8,\"data_b64\":\"AQIDBA==\",\"final\":false}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT(send_json_command(
        &eng, 77u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"second_full\",\"kind\":\"avatar\","
        "\"offset\":0,\"total_size\":4,\"data_b64\":\"AQIDBA==\",\"final\":true}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_EQ_INT(1, env.abort_upload_calls);
    OWO_ASSERT_EQ_STR("first_partial", env.last_aborted_asset);

    /* Disconnect during an unfinished upload MUST invoke abort_asset_upload to unlink .tmp. */
    OWO_ASSERT(send_json_command(
        &eng, 78u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"abandoned_ava\",\"kind\":\"avatar\","
        "\"offset\":0,\"total_size\":8,\"data_b64\":\"AQIDBA==\",\"final\":false}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT(eng.upload_session.active);
    owo_protocol_on_disconnect(&eng);
    OWO_ASSERT(!eng.upload_session.active);
    OWO_ASSERT_EQ_INT(2, env.abort_upload_calls);
    OWO_ASSERT_EQ_STR("abandoned_ava", env.last_aborted_asset);

    /* Idle timeout also cleans up unfinished upload .tmp. */
    env.now_ms = 5000u;
    OWO_ASSERT(send_json_command(
        &eng, 79u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"timed_out_ava\",\"kind\":\"avatar\","
        "\"offset\":0,\"total_size\":8,\"data_b64\":\"AQIDBA==\",\"final\":false}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT(eng.upload_session.active);
    owo_protocol_tick_upload_timeout(&eng, 5000u + OWO_UPLOAD_SESSION_TIMEOUT_MS - 1u);
    OWO_ASSERT(eng.upload_session.active);
    owo_protocol_tick_upload_timeout(&eng, 5000u + OWO_UPLOAD_SESSION_TIMEOUT_MS);
    OWO_ASSERT(!eng.upload_session.active);
    OWO_ASSERT_EQ_INT(3, env.abort_upload_calls);
    OWO_ASSERT_EQ_STR("timed_out_ava", env.last_aborted_asset);
    return true;
}

static bool test_asset_delete_disambiguates_kind_when_sharing_asset_id(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    char resp[1024];
    uint16_t rseq = 0;

    /* Seed both avatar and foley_wav sharing the exact same asset_id "shared_item". */
    OWO_ASSERT_EQ_INT(OWO_OK, sim_write_asset(&env, "shared_item", OWO_ASSET_KIND_AVATAR, 0u, 16u, NULL, 16u, true));
    OWO_ASSERT_EQ_INT(OWO_OK, sim_write_asset(&env, "shared_item", OWO_ASSET_KIND_FOLEY_WAV, 0u, 64u, NULL, 64u, true));
    OWO_ASSERT_EQ_INT(2u, env.asset_count);

    /* Omitting kind when BOTH exist must fail with ERR_INVALID_ARG without deleting either. */
    OWO_ASSERT(send_json_command(&eng, 80u, "{\"cmd\":\"asset.delete\",\"asset_id\":\"shared_item\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_INVALID_ARG\"");
    OWO_ASSERT_EQ_INT(2u, env.asset_count);

    /* Invalid kind string rejected with ERR_UNSUPPORTED_FORMAT. */
    OWO_ASSERT(send_json_command(&eng, 81u, "{\"cmd\":\"asset.delete\",\"asset_id\":\"shared_item\",\"kind\":\"mp3\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_UNSUPPORTED_FORMAT\"");

    /* Deleting kind="avatar" removes ONLY the avatar, keeping the foley_wav intact! */
    OWO_ASSERT(send_json_command(&eng, 82u, "{\"cmd\":\"asset.delete\",\"asset_id\":\"shared_item\",\"kind\":\"avatar\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT(!sim_asset_exists(&env, "shared_item", OWO_ASSET_KIND_AVATAR));
    OWO_ASSERT(sim_asset_exists(&env, "shared_item", OWO_ASSET_KIND_FOLEY_WAV));

    /* Now only foley_wav remains -> deleting kind="foley_wav" removes it cleanly. */
    OWO_ASSERT(send_json_command(&eng, 83u, "{\"cmd\":\"asset.delete\",\"asset_id\":\"shared_item\",\"kind\":\"foley_wav\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_EQ_INT(0u, env.asset_count);
    return true;
}

static bool test_system_bootloader_confirm_bounds_and_fuzz(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    OWO_ASSERT(init_sim_engine(&eng, &env));

    char resp[1024];
    uint16_t rseq = 0;

    /* Missing or bad confirm tokens MUST return ERR_CONFIRMATION_REQUIRED (never ERR_UNKNOWN_COMMAND). */
    const char *bad_confirms[] = {
        "{\"cmd\":\"system.bootloader\"}",
        "{\"cmd\":\"system.bootloader\",\"mode\":\"espflash\"}",
        "{\"cmd\":\"system.bootloader\",\"mode\":\"espflash\",\"confirm\":\"\"}",
        "{\"cmd\":\"system.bootloader\",\"mode\":\"espflash\",\"confirm\":\"espflash\"}",
        "{\"cmd\":\"system.bootloader\",\"mode\":\"espflash\",\"confirm\":\"FACTORY_WIPE\"}",
        "{\"cmd\":\"system.bootloader\",\"mode\":\"espflash\",\"confirm\":123}",
        "{\"cmd\":\"system.bootloader\",\"mode\":\"espflash\",\"confirm\":\"ESPFLASH_EXTRA\"}",
    };
    for (size_t i = 0u; i < sizeof(bad_confirms) / sizeof(bad_confirms[0]); i++) {
        OWO_ASSERT(send_json_command(&eng, (uint16_t)(90u + i), bad_confirms[i], resp, sizeof(resp), &rseq));
        OWO_ASSERT_CONTAINS(resp, "\"ok\":false");
        OWO_ASSERT_CONTAINS(resp, "\"cmd\":\"system.bootloader\"");
        OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_CONFIRMATION_REQUIRED\"");
        OWO_ASSERT(!eng.bootloader_pending);
    }

    /* Invalid mode or malformed firmware_sha256 MUST return ERR_INVALID_ARG. */
    OWO_ASSERT(send_json_command(
        &eng, 100u,
        "{\"cmd\":\"system.bootloader\",\"mode\":\"jtag\",\"confirm\":\"ESPFLASH\"}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_INVALID_ARG\"");
    OWO_ASSERT(!eng.bootloader_pending);

    OWO_ASSERT(send_json_command(
        &eng, 101u,
        "{\"cmd\":\"system.bootloader\",\"mode\":\"espflash\",\"confirm\":\"ESPFLASH\",\"firmware_sha256\":\"not-hex\"}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_INVALID_ARG\"");
    OWO_ASSERT(!eng.bootloader_pending);

    /* Calling execute_pending_bootloader when not pending is a no-op. */
    OWO_ASSERT(!owo_protocol_execute_pending_bootloader(&eng));
    OWO_ASSERT_EQ_INT(0, env.enter_bootloader_calls);

    /* Valid payload with exact ESPFLASH confirm token + valid 64-char sha256 succeeds and arms hook. */
    OWO_ASSERT(send_json_command(
        &eng, 102u,
        "{\"cmd\":\"system.bootloader\",\"mode\":\"espflash\",\"confirm\":\"ESPFLASH\","
        "\"firmware_sha256\":\"0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef\"}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"cmd\":\"system.bootloader\"");
    OWO_ASSERT_CONTAINS(resp, "\"mode\":\"espflash\"");
    OWO_ASSERT_CONTAINS(resp, "\"bootloader\":true");
    OWO_ASSERT(eng.bootloader_pending);
    OWO_ASSERT(!eng.reboot_pending);
    OWO_ASSERT_EQ_INT(0, env.enter_bootloader_calls);

    /* Post-flush bootloader execution invokes runtime hook exactly once and clears pending flag. */
    OWO_ASSERT(owo_protocol_execute_pending_bootloader(&eng));
    OWO_ASSERT(!eng.bootloader_pending);
    OWO_ASSERT_EQ_INT(1, env.enter_bootloader_calls);
    OWO_ASSERT(!owo_protocol_execute_pending_bootloader(&eng));
    OWO_ASSERT_EQ_INT(1, env.enter_bootloader_calls);

    /* Omitting optional mode/sha256 with exact ESPFLASH confirm also succeeds. */
    OWO_ASSERT(send_json_command(
        &eng, 103u,
        "{\"cmd\":\"system.bootloader\",\"confirm\":\"ESPFLASH\"}",
        resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT(eng.bootloader_pending);
    return true;
}

void run_protocol_integration_tests(void) {
    OWO_RUN_TEST(test_hello_info_avatar_foley_rgb_and_card_flow);
    OWO_RUN_TEST(test_binary_frame_push_telemetry_throttle_and_factory_wipe);
    OWO_RUN_TEST(test_json_hardening_and_corrupt_oversized_resync);
    OWO_RUN_TEST(test_config_wifi_assets_multichunk_wav_and_anim);
    OWO_RUN_TEST(test_pogo_dock_transition_emits_immediate_telemetry_state);
    OWO_RUN_TEST(test_display_dirty_and_render_dispatch_for_avatar_card_anim);
    OWO_RUN_TEST(test_asset_upload_contiguous_offset_and_abort_cleanup);
    OWO_RUN_TEST(test_asset_delete_disambiguates_kind_when_sharing_asset_id);
    OWO_RUN_TEST(test_system_bootloader_confirm_bounds_and_fuzz);
}

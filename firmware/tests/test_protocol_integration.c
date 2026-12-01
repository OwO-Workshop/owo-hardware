#include "test_framework.h"
#include "owo_protocol.h"

typedef struct {
    bool pad_docked;
    bool audio_active;
    uint32_t now_ms;
    int play_foley_calls;
    char last_foley_clip[OWO_ASSET_ID_MAX + 1u];
    uint8_t last_foley_vol;
    int pixel_push_calls;
    owo_rm690b0_window_t last_window;
    int rgb_apply_calls;
    int brightness_apply_calls;
    uint8_t last_brightness;
    int wipe_nvs_calls;
    int wipe_wifi_calls;
    int wipe_fs_calls;
    int reboot_calls;
    owo_asset_meta_t assets[OWO_ASSET_MAX_LIST];
    size_t asset_count;
} sim_env_t;

static owo_error_t sim_save_cfg(void *ctx, const owo_device_config_t *cfg) {
    (void)ctx;
    (void)cfg;
    return OWO_OK;
}
static owo_error_t sim_erase_nvs(void *ctx) {
    ((sim_env_t *)ctx)->wipe_nvs_calls++;
    return OWO_OK;
}
static owo_error_t sim_erase_wifi(void *ctx) {
    ((sim_env_t *)ctx)->wipe_wifi_calls++;
    return OWO_OK;
}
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
    (void)offset;
    (void)data;
    (void)data_len;
    sim_env_t *e = (sim_env_t *)ctx;
    if (is_final) {
        for (size_t i = 0; i < e->asset_count; i++) {
            if (strcmp(e->assets[i].asset_id, asset_id) == 0) {
                e->assets[i].kind = kind;
                e->assets[i].size_bytes = total_size;
                return OWO_OK;
            }
        }
        if (e->asset_count >= OWO_ASSET_MAX_LIST) {
            return OWO_ERR_OVERFLOW;
        }
        strncpy(e->assets[e->asset_count].asset_id, asset_id, OWO_ASSET_ID_MAX);
        e->assets[e->asset_count].asset_id[OWO_ASSET_ID_MAX] = '\0';
        e->assets[e->asset_count].kind = kind;
        e->assets[e->asset_count].size_bytes = total_size;
        e->asset_count++;
    }
    return OWO_OK;
}
static owo_error_t sim_delete_asset(void *ctx, const char *asset_id) {
    sim_env_t *e = (sim_env_t *)ctx;
    for (size_t i = 0; i < e->asset_count; i++) {
        if (strcmp(e->assets[i].asset_id, asset_id) == 0) {
            e->assets[i] = e->assets[e->asset_count - 1u];
            e->asset_count--;
            return OWO_OK;
        }
    }
    return OWO_ERR_NOT_FOUND;
}
static owo_error_t sim_list_assets(
    void *ctx,
    owo_asset_meta_t *out_items,
    size_t max_items,
    size_t *out_count) {
    sim_env_t *e = (sim_env_t *)ctx;
    size_t n = e->asset_count < max_items ? e->asset_count : max_items;
    for (size_t i = 0; i < n; i++) {
        out_items[i] = e->assets[i];
    }
    *out_count = n;
    return OWO_OK;
}
static bool sim_asset_exists(void *ctx, const char *asset_id, owo_asset_kind_t kind) {
    sim_env_t *e = (sim_env_t *)ctx;
    for (size_t i = 0; i < e->asset_count; i++) {
        if (strcmp(e->assets[i].asset_id, asset_id) == 0 && e->assets[i].kind == kind) {
            return true;
        }
    }
    return false;
}
static uint32_t sim_free_kb(void *ctx) {
    (void)ctx;
    return 10240u;
}
static void sim_mute_now(void *ctx) { ((sim_env_t *)ctx)->audio_active = false; }
static void sim_reboot(void *ctx) { ((sim_env_t *)ctx)->reboot_calls++; }

static owo_error_t sim_play_foley(void *ctx, const char *clip_id, uint8_t vol) {
    sim_env_t *e = (sim_env_t *)ctx;
    e->play_foley_calls++;
    strncpy(e->last_foley_clip, clip_id, OWO_ASSET_ID_MAX);
    e->last_foley_clip[OWO_ASSET_ID_MAX] = '\0';
    e->last_foley_vol = vol;
    e->audio_active = true;
    return OWO_OK;
}
static void sim_stop_foley(void *ctx) { ((sim_env_t *)ctx)->audio_active = false; }
static owo_error_t sim_push_pixels(
    void *ctx,
    const owo_pixel_push_header_t *hdr,
    const owo_rm690b0_window_t *win,
    const uint8_t *data,
    size_t len) {
    (void)hdr;
    (void)data;
    (void)len;
    sim_env_t *e = (sim_env_t *)ctx;
    e->pixel_push_calls++;
    e->last_window = *win;
    return OWO_OK;
}
static void sim_apply_brightness(void *ctx, uint8_t b) {
    sim_env_t *e = (sim_env_t *)ctx;
    e->brightness_apply_calls++;
    e->last_brightness = b;
}
static void sim_apply_rgb(void *ctx, const owo_rgb_frame_t *frame) {
    (void)frame;
    ((sim_env_t *)ctx)->rgb_apply_calls++;
}
static bool sim_pad_docked(void *ctx) { return ((sim_env_t *)ctx)->pad_docked; }
static bool sim_is_audio_active(void *ctx) { return ((sim_env_t *)ctx)->audio_active; }
static uint32_t sim_now_ms(void *ctx) { return ((sim_env_t *)ctx)->now_ms; }

static void init_sim_engine(owo_protocol_engine_t *eng, sim_env_t *env) {
    memset(env, 0, sizeof(*env));
    env->pad_docked = true;
    env->now_ms = 1000u;

    owo_storage_port_t sp = {
        .ctx = env,
        .save_config = sim_save_cfg,
        .erase_nvs_user = sim_erase_nvs,
        .erase_wifi_creds = sim_erase_wifi,
        .format_asset_fs = sim_format_fs,
        .write_asset_chunk = sim_write_asset,
        .delete_asset = sim_delete_asset,
        .list_assets = sim_list_assets,
        .asset_exists = sim_asset_exists,
        .free_storage_kb = sim_free_kb,
        .mute_audio_now = sim_mute_now,
        .schedule_reboot = sim_reboot,
    };
    owo_runtime_port_t rp = {
        .ctx = env,
        .play_foley = sim_play_foley,
        .stop_foley = sim_stop_foley,
        .push_pixels = sim_push_pixels,
        .apply_amoled_brightness = sim_apply_brightness,
        .apply_rgb_frame = sim_apply_rgb,
        .read_pad_docked = sim_pad_docked,
        .is_audio_active = sim_is_audio_active,
        .now_ms = sim_now_ms,
    };

    owo_protocol_engine_init(eng, true, &sp, &rp);
    (void)owo_audio_sequencer_on_usb_enumerated(&eng->audio_seq, 100u);
    (void)owo_audio_sequencer_tick(&eng->audio_seq, 150u);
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
            OWO_FRAME_COMMAND,
            seq,
            (const uint8_t *)json_cmd,
            strlen(json_cmd),
            wire_req,
            sizeof(wire_req),
            &wire_req_len) != OWO_OK) {
        return false;
    }

    uint8_t wire_resp[OWO_PROTOCOL_MAX_COBS_BYTES + 1u];
    size_t wire_resp_len = 0;
    bool has_resp = false;
    for (size_t i = 0; i < wire_req_len; i++) {
        if (owo_protocol_feed_byte(
                eng,
                wire_req[i],
                wire_resp,
                sizeof(wire_resp),
                &wire_resp_len,
                &has_resp) != OWO_OK) {
            return false;
        }
    }
    if (!has_resp || wire_resp_len < 2u || wire_resp[wire_resp_len - 1u] != 0x00u) {
        return false;
    }

    uint8_t raw_resp[OWO_PROTOCOL_MAX_RAW_FRAME_BYTES];
    owo_frame_view_t view;
    if (owo_frame_unpack_wire(wire_resp, wire_resp_len - 1u, raw_resp, sizeof(raw_resp), &view) != OWO_OK) {
        return false;
    }
    if (view.frame_type != OWO_FRAME_RESPONSE || view.payload_length >= resp_cap) {
        return false;
    }
    memcpy(resp_json_out, view.payload, view.payload_length);
    resp_json_out[view.payload_length] = '\0';
    if (resp_seq_out != NULL) {
        *resp_seq_out = view.sequence_id;
    }
    return true;
}

static bool test_hello_info_avatar_foley_rgb_and_card_flow(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    init_sim_engine(&eng, &env);

    char resp[1024];
    uint16_t rseq = 0;

    /* 1. hello handshake */
    OWO_ASSERT(send_json_command(&eng, 1u, "{\"cmd\":\"hello\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_EQ_INT(1u, rseq);
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"hw_rev\":\"S1-Audio V3\"");
    OWO_ASSERT_CONTAINS(resp, "audio_max98357a_300hz_hpf");

    /* 2. device.info */
    OWO_ASSERT(send_json_command(&eng, 2u, "{\"cmd\":\"device.info\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"audio_hpf_hz\":300");
    OWO_ASSERT_CONTAINS(resp, "\"audio_gain_db\":6");
    OWO_ASSERT_CONTAINS(resp, "\"display_width\":600");

    /* 3. avatar.set with paired foley clip */
    OWO_ASSERT(send_json_command(
        &eng,
        3u,
        "{\"cmd\":\"avatar.set\",\"state\":\"thinking\",\"subtitle\":\"Coding\",\"foley\":\"chime_soft\"}",
        resp,
        sizeof(resp),
        &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"active_avatar\":\"thinking\"");
    OWO_ASSERT_CONTAINS(resp, "\"foley_played\":true");
    OWO_ASSERT_EQ_INT(1, env.play_foley_calls);
    OWO_ASSERT_EQ_STR("chime_soft", env.last_foley_clip);

    /* 4. foley.play explicit + unknown clip NACK */
    OWO_ASSERT(send_json_command(
        &eng, 4u, "{\"cmd\":\"foley.play\",\"clip_id\":\"click_confirm\",\"volume\":85}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_EQ_INT(85u, env.last_foley_vol);

    OWO_ASSERT(send_json_command(
        &eng, 5u, "{\"cmd\":\"foley.play\",\"clip_id\":\"missing_clip\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":false");
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_NOT_FOUND\"");

    /* 5. rgb.set full white clamps strictly <= 180 mA */
    OWO_ASSERT(send_json_command(
        &eng,
        6u,
        "{\"cmd\":\"rgb.set\",\"mode\":\"solid\",\"color\":\"#FFFFFF\",\"brightness\":100}",
        resp,
        sizeof(resp),
        &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"clamped\":true");
    OWO_ASSERT(eng.last_rgb_frame.estimated_ma <= OWO_RGB_DEFAULT_CAP_MA);
    OWO_ASSERT(env.rgb_apply_calls >= 1);

    /* 6. card.show & card.clear */
    OWO_ASSERT(send_json_command(
        &eng,
        7u,
        "{\"cmd\":\"card.show\",\"title\":\"Tests\",\"lines\":[\"All green\"],\"progress\":100,\"accent\":\"#22C55E\"}",
        resp,
        sizeof(resp),
        &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"card_active\":true");
    OWO_ASSERT(eng.status_card.active);

    OWO_ASSERT(send_json_command(&eng, 8u, "{\"cmd\":\"card.clear\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"card_active\":false");
    OWO_ASSERT(!eng.status_card.active);
    return true;
}

static bool test_binary_frame_push_and_telemetry_and_factory_wipe(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    init_sim_engine(&eng, &env);

    /* Binary frame.push: 2x2 RGB565_RAW at (4, 6), flushed=true */
    uint8_t pix[20];
    memset(pix, 0, sizeof(pix));
    pix[1] = 4;
    pix[3] = 6;
    pix[5] = 2;
    pix[7] = 2;
    pix[8] = OWO_PIXEL_ENC_RGB565_RAW;
    pix[9] = 1;
    pix[11] = 8;

    uint8_t wire_req[128];
    size_t wire_req_len = 0;
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_frame_pack_wire(OWO_FRAME_BINARY_PIXEL, 20u, pix, sizeof(pix), wire_req, sizeof(wire_req), &wire_req_len));

    uint8_t wire_resp[512];
    size_t wire_resp_len = 0;
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_protocol_handle_cobs_frame(&eng, wire_req, wire_req_len - 1u, wire_resp, sizeof(wire_resp), &wire_resp_len));

    uint8_t raw_resp[512];
    owo_frame_view_t view;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_unpack_wire(wire_resp, wire_resp_len - 1u, raw_resp, sizeof(raw_resp), &view));
    OWO_ASSERT_EQ_INT(20u, view.sequence_id);
    OWO_ASSERT_EQ_INT(1, env.pixel_push_calls);
    OWO_ASSERT_EQ_INT(6u + OWO_RM690B0_GRAM_Y_OFFSET, env.last_window.row_start);

    /* Telemetry unsubscribed -> zero emission. */
    uint8_t evt_wire[1024];
    size_t evt_len = 0;
    bool emitted = true;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_maybe_emit_telemetry(&eng, 2000u, evt_wire, sizeof(evt_wire), &evt_len, &emitted));
    OWO_ASSERT(!emitted);

    /* Subscribe @ 25 Hz -> emits frame_type 0x04 with pad_docked and leds. */
    char resp[1024];
    uint16_t rseq = 0;
    OWO_ASSERT(send_json_command(&eng, 21u, "{\"cmd\":\"telemetry.subscribe\",\"enabled\":true,\"rate_hz\":25}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"enabled\":true");

    OWO_ASSERT_EQ_INT(OWO_OK, owo_protocol_maybe_emit_telemetry(&eng, 2050u, evt_wire, sizeof(evt_wire), &evt_len, &emitted));
    OWO_ASSERT(emitted);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_unpack_wire(evt_wire, evt_len - 1u, raw_resp, sizeof(raw_resp), &view));
    OWO_ASSERT_EQ_INT(OWO_FRAME_EVENT, view.frame_type);
    raw_resp[view.payload_length + OWO_PROTOCOL_HEADER_BYTES] = '\0';
    OWO_ASSERT_CONTAINS((const char *)view.payload, "\"event\":\"telemetry.state\"");
    OWO_ASSERT_CONTAINS((const char *)view.payload, "\"pad_docked\":true");

    /* Factory wipe without confirm fails; with FACTORY_WIPE purges and returns clean ACK + rebooting:true. */
    OWO_ASSERT(send_json_command(&eng, 22u, "{\"cmd\":\"system.factory_wipe\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_CONFIRMATION_REQUIRED\"");
    OWO_ASSERT_EQ_INT(0, env.reboot_calls);

    OWO_ASSERT(send_json_command(
        &eng, 23u, "{\"cmd\":\"system.factory_wipe\",\"confirm\":\"FACTORY_WIPE\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"rebooting\":true");
    OWO_ASSERT_EQ_INT(1, env.wipe_nvs_calls);
    OWO_ASSERT_EQ_INT(1, env.wipe_wifi_calls);
    OWO_ASSERT_EQ_INT(1, env.wipe_fs_calls);
    OWO_ASSERT_EQ_INT(1, env.reboot_calls);
    OWO_ASSERT(eng.reboot_pending);
    return true;
}

static bool test_corrupt_and_oversized_frames_nack_and_resync_cleanly(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    init_sim_engine(&eng, &env);

    /* Feed garbage bytes followed by delimiter -> NACK without crash. */
    uint8_t wire_resp[512];
    size_t wire_resp_len = 0;
    bool has_resp = false;
    const uint8_t garbage[] = {0x05, 0xAA, 0xBB, 0x00};
    for (size_t i = 0; i < sizeof(garbage); i++) {
        OWO_ASSERT_EQ_INT(
            OWO_OK,
            owo_protocol_feed_byte(&eng, garbage[i], wire_resp, sizeof(wire_resp), &wire_resp_len, &has_resp));
    }
    OWO_ASSERT(has_resp);

    /* Feed > MAX_COBS_BYTES without delimiter, then 0x00 -> returns ERR_PAYLOAD_TOO_LARGE NACK and recovers. */
    has_resp = false;
    for (size_t i = 0; i < OWO_PROTOCOL_MAX_COBS_BYTES + 20u; i++) {
        OWO_ASSERT_EQ_INT(
            OWO_OK,
            owo_protocol_feed_byte(&eng, 0x41u, wire_resp, sizeof(wire_resp), &wire_resp_len, &has_resp));
        OWO_ASSERT(!has_resp);
    }
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_protocol_feed_byte(&eng, 0x00u, wire_resp, sizeof(wire_resp), &wire_resp_len, &has_resp));
    OWO_ASSERT(has_resp);

    uint8_t raw[512];
    owo_frame_view_t view;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_frame_unpack_wire(wire_resp, wire_resp_len - 1u, raw, sizeof(raw), &view));
    raw[view.payload_length + OWO_PROTOCOL_HEADER_BYTES] = '\0';
    OWO_ASSERT_CONTAINS((const char *)view.payload, "ERR_PAYLOAD_TOO_LARGE");

    /* Immediately after recovery, a valid hello command succeeds cleanly! */
    char resp[512];
    uint16_t rseq = 0;
    OWO_ASSERT(send_json_command(&eng, 99u, "{\"cmd\":\"hello\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_EQ_INT(99u, rseq);
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    return true;
}

static bool test_config_atomicity_assets_mute_and_audio_not_ready(void) {
    owo_protocol_engine_t eng;
    sim_env_t env;
    init_sim_engine(&eng, &env);

    char resp[1024];
    uint16_t rseq = 0;

    /* config.set rejects rgb_cap_ma > 200 without mutating amoled_brightness (checks before effects). */
    OWO_ASSERT(send_json_command(
        &eng,
        30u,
        "{\"cmd\":\"config.set\",\"amoled_brightness\":120,\"rgb_cap_ma\":250}",
        resp,
        sizeof(resp),
        &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":false");
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_INVALID_ARG\"");
    OWO_ASSERT_EQ_INT(OWO_DISPLAY_BRIGHTNESS_DEFAULT, eng.config.amoled_brightness);

    /* Valid config.set persists and updates runtime hooks. */
    OWO_ASSERT(send_json_command(
        &eng,
        31u,
        "{\"cmd\":\"config.set\",\"amoled_brightness\":120,\"audio_volume\":55,\"rgb_cap_ma\":160}",
        resp,
        sizeof(resp),
        &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_EQ_INT(120u, eng.config.amoled_brightness);
    OWO_ASSERT_EQ_INT(120u, env.last_brightness);
    OWO_ASSERT_EQ_INT(55u, eng.config.audio_volume);
    OWO_ASSERT_EQ_INT(160u, eng.config.rgb.cap_ma);

    /* foley.mute suppresses playback cleanly without error. */
    OWO_ASSERT(send_json_command(&eng, 32u, "{\"cmd\":\"foley.mute\",\"muted\":true}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"audio_muted\":true");
    int calls_before = env.play_foley_calls;
    OWO_ASSERT(send_json_command(&eng, 33u, "{\"cmd\":\"foley.play\",\"clip_id\":\"click_confirm\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"played\":false");
    OWO_ASSERT_CONTAINS(resp, "\"muted\":true");
    OWO_ASSERT_EQ_INT(calls_before, env.play_foley_calls);

    /* Unmute + audio rail fault -> foley.play returns ERR_AUDIO_NOT_READY. */
    OWO_ASSERT(send_json_command(&eng, 34u, "{\"cmd\":\"foley.mute\",\"muted\":false}", resp, sizeof(resp), &rseq));
    owo_audio_sequencer_on_fault(&eng.audio_seq);
    OWO_ASSERT(send_json_command(&eng, 35u, "{\"cmd\":\"foley.play\",\"clip_id\":\"click_confirm\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":false");
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_AUDIO_NOT_READY\"");

    /* asset.upload (avatar), asset.list, asset.delete + path traversal rejection. */
    OWO_ASSERT(send_json_command(
        &eng,
        36u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"../evil\",\"kind\":\"avatar\",\"offset\":0,\"total_size\":4,\"data_b64\":\"AAAA\",\"final\":true}",
        resp,
        sizeof(resp),
        &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":false");
    OWO_ASSERT_CONTAINS(resp, "\"err\":\"ERR_INVALID_ARG\"");

    OWO_ASSERT(send_json_command(
        &eng,
        37u,
        "{\"cmd\":\"asset.upload\",\"asset_id\":\"avatar_01\",\"kind\":\"avatar\",\"offset\":0,\"total_size\":4,\"data_b64\":\"AQIDBA==\",\"final\":true}",
        resp,
        sizeof(resp),
        &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");
    OWO_ASSERT_CONTAINS(resp, "\"bytes_written\":4");

    OWO_ASSERT(send_json_command(&eng, 38u, "{\"cmd\":\"asset.list\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"asset_id\":\"avatar_01\"");

    OWO_ASSERT(send_json_command(&eng, 39u, "{\"cmd\":\"asset.delete\",\"asset_id\":\"avatar_01\"}", resp, sizeof(resp), &rseq));
    OWO_ASSERT_CONTAINS(resp, "\"ok\":true");

    /* Disconnect clears telemetry subscription. */
    OWO_ASSERT(send_json_command(&eng, 40u, "{\"cmd\":\"telemetry.subscribe\",\"enabled\":true,\"rate_hz\":20}", resp, sizeof(resp), &rseq));
    OWO_ASSERT(eng.telemetry_enabled);
    owo_protocol_on_disconnect(&eng);
    OWO_ASSERT(!eng.telemetry_enabled);
    return true;
}

void run_protocol_integration_tests(void) {
    OWO_RUN_TEST(test_hello_info_avatar_foley_rgb_and_card_flow);
    OWO_RUN_TEST(test_binary_frame_push_and_telemetry_and_factory_wipe);
    OWO_RUN_TEST(test_corrupt_and_oversized_frames_nack_and_resync_cleanly);
    OWO_RUN_TEST(test_config_atomicity_assets_mute_and_audio_not_ready);
}

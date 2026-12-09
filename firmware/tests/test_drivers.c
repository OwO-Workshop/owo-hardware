#ifndef _POSIX_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#endif
#if defined(__APPLE__) && !defined(_DARWIN_C_SOURCE)
#define _DARWIN_C_SOURCE 1
#endif

#include "test_framework.h"

#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#include "max98357_audio_core.h"
#include "owo_cobs_crc.h"
#include "owo_display_core.h"
#include "owo_driver_core.h"
#include "owo_state.h"
#include "storage_fs_core.h"

/* --- Helper: build a valid mono 16-bit PCM WAV with arbitrary pre-data LIST chunk --- */

static size_t build_test_wav_with_list(
    uint8_t *out,
    size_t out_cap,
    uint32_t sample_rate_hz,
    size_t list_payload_bytes,
    size_t pcm_sample_count) {
    size_t pcm_bytes = pcm_sample_count * sizeof(int16_t);
    size_t list_chunk_total = (list_payload_bytes > 0u) ? (8u + list_payload_bytes + (list_payload_bytes & 1u)) : 0u;
    size_t total_size = 12u + 24u + list_chunk_total + 8u + pcm_bytes;
    if (total_size > out_cap) {
        return 0u;
    }
    memset(out, 0, total_size);
    memcpy(out + 0u, "RIFF", 4u);
    uint32_t riff_size = (uint32_t)(total_size - 8u);
    out[4u] = (uint8_t)(riff_size & 0xFFu);
    out[5u] = (uint8_t)((riff_size >> 8u) & 0xFFu);
    out[6u] = (uint8_t)((riff_size >> 16u) & 0xFFu);
    out[7u] = (uint8_t)((riff_size >> 24u) & 0xFFu);
    memcpy(out + 8u, "WAVE", 4u);

    size_t pos = 12u;
    memcpy(out + pos, "fmt ", 4u);
    out[pos + 4u] = 16u;
    out[pos + 8u] = 1u;  /* PCM */
    out[pos + 10u] = 1u; /* mono */
    out[pos + 12u] = (uint8_t)(sample_rate_hz & 0xFFu);
    out[pos + 13u] = (uint8_t)((sample_rate_hz >> 8u) & 0xFFu);
    out[pos + 14u] = (uint8_t)((sample_rate_hz >> 16u) & 0xFFu);
    out[pos + 15u] = (uint8_t)((sample_rate_hz >> 24u) & 0xFFu);
    uint32_t byte_rate = sample_rate_hz * 2u;
    out[pos + 16u] = (uint8_t)(byte_rate & 0xFFu);
    out[pos + 17u] = (uint8_t)((byte_rate >> 8u) & 0xFFu);
    out[pos + 18u] = (uint8_t)((byte_rate >> 16u) & 0xFFu);
    out[pos + 19u] = (uint8_t)((byte_rate >> 24u) & 0xFFu);
    out[pos + 20u] = 2u;  /* block align */
    out[pos + 22u] = 16u; /* bits per sample */
    pos += 24u;

    if (list_payload_bytes > 0u) {
        memcpy(out + pos, "LIST", 4u);
        uint32_t list_size = (uint32_t)list_payload_bytes;
        out[pos + 4u] = (uint8_t)(list_size & 0xFFu);
        out[pos + 5u] = (uint8_t)((list_size >> 8u) & 0xFFu);
        out[pos + 6u] = (uint8_t)((list_size >> 16u) & 0xFFu);
        out[pos + 7u] = (uint8_t)((list_size >> 24u) & 0xFFu);
        memcpy(out + pos + 8u, "INFO", list_payload_bytes >= 4u ? 4u : list_payload_bytes);
        pos += list_chunk_total;
    }

    memcpy(out + pos, "data", 4u);
    uint32_t data_size = (uint32_t)pcm_bytes;
    out[pos + 4u] = (uint8_t)(data_size & 0xFFu);
    out[pos + 5u] = (uint8_t)((data_size >> 8u) & 0xFFu);
    out[pos + 6u] = (uint8_t)((data_size >> 16u) & 0xFFu);
    out[pos + 7u] = (uint8_t)((data_size >> 24u) & 0xFFu);
    pos += 8u;

    for (size_t i = 0u; i < pcm_sample_count; i++) {
        int16_t s = (int16_t)((i % 2u == 0u) ? 12000 : -12000);
        out[pos + i * 2u] = (uint8_t)(s & 0xFF);
        out[pos + i * 2u + 1u] = (uint8_t)((s >> 8) & 0xFF);
    }
    return total_size;
}

/* --- 1. storage_esp_drv NVS binary record encode/decode + CRC16 (Finding #11) --- */

static bool test_storage_nvs_record_roundtrip_and_corruption(void) {
    owo_device_config_t cfg;
    owo_config_set_stock_defaults(&cfg);
    cfg.amoled_brightness = 142u;
    cfg.audio_volume = 85u;
    cfg.audio_muted = true;
    cfg.rgb.mode = OWO_RGB_MODE_BREATHE;
    cfg.rgb.color = (owo_rgb_color_t){0x12u, 0xABu, 0xCDu};
    cfg.rgb.brightness_percent = 40u;
    cfg.rgb.speed_percent = 75u;
    cfg.rgb.cap_ma = 160u;
    cfg.default_avatar = OWO_AVATAR_THINKING;
    cfg.wifi_enabled = true;
    cfg.wifi_configured = true;

    owo_nvs_config_record_t rec;
    owo_storage_encode_nvs_record(&cfg, &rec);
    OWO_ASSERT_EQ_INT(OWO_CFG_RECORD_MAGIC, rec.magic);
    OWO_ASSERT_EQ_INT(OWO_CFG_RECORD_VERSION, rec.version);

    owo_device_config_t decoded;
    memset(&decoded, 0, sizeof(decoded));
    OWO_ASSERT(owo_storage_decode_nvs_record(&rec, &decoded));
    OWO_ASSERT_EQ_INT(142u, decoded.amoled_brightness);
    OWO_ASSERT_EQ_INT(85u, decoded.audio_volume);
    OWO_ASSERT(decoded.audio_muted);
    OWO_ASSERT_EQ_INT(OWO_RGB_MODE_BREATHE, decoded.rgb.mode);
    OWO_ASSERT_EQ_INT(0x12u, decoded.rgb.color.r);
    OWO_ASSERT_EQ_INT(0xABu, decoded.rgb.color.g);
    OWO_ASSERT_EQ_INT(0xCDu, decoded.rgb.color.b);
    OWO_ASSERT_EQ_INT(160u, decoded.rgb.cap_ma);
    OWO_ASSERT_EQ_INT(OWO_AVATAR_THINKING, decoded.default_avatar);
    OWO_ASSERT(decoded.wifi_enabled && decoded.wifi_configured);

    /* Corrupting 1 bit of payload must fail CRC verification. */
    owo_nvs_config_record_t bad_crc = rec;
    bad_crc.audio_volume ^= 0x01u;
    OWO_ASSERT(!owo_storage_decode_nvs_record(&bad_crc, &decoded));

    /* Wrong magic or version must fail. */
    owo_nvs_config_record_t bad_magic = rec;
    bad_magic.magic = 0xDEADBEEFu;
    OWO_ASSERT(!owo_storage_decode_nvs_record(&bad_magic, &decoded));

    owo_nvs_config_record_t bad_ver = rec;
    bad_ver.version = 2u;
    OWO_ASSERT(!owo_storage_decode_nvs_record(&bad_ver, &decoded));

    /* Out-of-bounds value even with freshly recomputed CRC must fail validation. */
    owo_nvs_config_record_t unsafe_cap = rec;
    unsafe_cap.rgb_cap_ma = 250u;
    unsafe_cap.crc16 = owo_crc16_ccitt_false(
        (const uint8_t *)&unsafe_cap + offsetof(owo_nvs_config_record_t, amoled_brightness),
        sizeof(unsafe_cap) - offsetof(owo_nvs_config_record_t, amoled_brightness));
    OWO_ASSERT(!owo_storage_decode_nvs_record(&unsafe_cap, &decoded));
    return true;
}

/* --- 2. storage_fs_core POSIX chunk staging, offset check, abort & kind delete (#5, #11, #12) --- */

static bool make_clean_test_dir(char *dir_out, size_t cap, const char *suffix) {
    const char *tmp_root = getenv("TMPDIR");
    if (tmp_root == NULL || tmp_root[0] == '\0') {
        tmp_root = "/tmp";
    }
    size_t root_len = strlen(tmp_root);
    while (root_len > 0u && tmp_root[root_len - 1u] == '/') {
        root_len--;
    }
    int n = snprintf(dir_out, cap, "%.*s/owo_test_fs_%s_XXXXXX", (int)root_len, tmp_root, suffix);
    if (n < 0 || (size_t)n >= cap) return false;
    return mkdtemp(dir_out) != NULL;
}

static void remove_test_dir_files(const char *dir) {
    owo_asset_meta_t items[OWO_ASSET_MAX_LIST];
    size_t count = 0u;
    if (owo_storage_fs_list_assets(dir, items, OWO_ASSET_MAX_LIST, &count) == OWO_OK) {
        for (size_t i = 0u; i < count; i++) {
            (void)owo_storage_fs_delete_asset(dir, items[i].asset_id, true, items[i].kind);
        }
    }
    (void)owo_storage_fs_cleanup_orphaned_tmps(dir);
    (void)rmdir(dir);
}

static bool test_storage_fs_chunk_integrity_abort_and_kind_delete(void) {
    char dir[256];
    OWO_ASSERT(make_clean_test_dir(dir, sizeof(dir), "assets"));

    /* Path building & filename parsing. */
    char path[320];
    OWO_ASSERT_EQ_INT(OWO_OK, owo_storage_build_asset_path(dir, "beep_01", OWO_ASSET_KIND_FOLEY_WAV, path, sizeof(path)));
    OWO_ASSERT_CONTAINS(path, "/beep_01.wav");
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_storage_build_asset_path(dir, "../bad", OWO_ASSET_KIND_AVATAR, path, sizeof(path)));

    char parsed_id[OWO_ASSET_ID_MAX + 1u];
    owo_asset_kind_t parsed_kind = OWO_ASSET_KIND_AVATAR;
    OWO_ASSERT(owo_storage_parse_asset_filename("hero.ava", parsed_id, sizeof(parsed_id), &parsed_kind));
    OWO_ASSERT_EQ_STR("hero", parsed_id);
    OWO_ASSERT_EQ_INT(OWO_ASSET_KIND_AVATAR, parsed_kind);
    OWO_ASSERT(!owo_storage_parse_asset_filename("hero.ava.tmp", parsed_id, sizeof(parsed_id), &parsed_kind));

    /* Non-contiguous offset > 0 with no .tmp must be rejected with OWO_ERR_FRAMING. */
    const uint8_t chunk_a[4] = {1u, 2u, 3u, 4u};
    const uint8_t chunk_b[4] = {5u, 6u, 7u, 8u};
    OWO_ASSERT_EQ_INT(
        OWO_ERR_FRAMING,
        owo_storage_fs_write_chunk(dir, "gap_file", OWO_ASSET_KIND_AVATAR, 4u, 8u, chunk_b, 4u, true));
    OWO_ASSERT(!owo_storage_fs_asset_exists(dir, "gap_file", OWO_ASSET_KIND_AVATAR));

    /* Multi-chunk contiguous upload stages .tmp (hidden from list) then commits on is_final. */
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "shared", OWO_ASSET_KIND_AVATAR, 0u, 8u, chunk_a, 4u, false));
    OWO_ASSERT(!owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_AVATAR));

    /* Wrong offset mid-upload AND non-final chunk reaching total_size must fail with OWO_ERR_FRAMING. */
    OWO_ASSERT_EQ_INT(
        OWO_ERR_FRAMING,
        owo_storage_fs_write_chunk(dir, "shared", OWO_ASSET_KIND_AVATAR, 2u, 8u, chunk_b, 4u, false));
    OWO_ASSERT_EQ_INT(
        OWO_ERR_FRAMING,
        owo_storage_fs_write_chunk(dir, "shared", OWO_ASSET_KIND_AVATAR, 6u, 8u, chunk_b, 2u, true));
    OWO_ASSERT_EQ_INT(
        OWO_ERR_FRAMING,
        owo_storage_fs_write_chunk(dir, "shared", OWO_ASSET_KIND_AVATAR, 4u, 8u, chunk_b, 4u, false));

    /* Contiguous final chunk commits cleanly. */
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "shared", OWO_ASSET_KIND_AVATAR, 4u, 8u, chunk_b, 4u, true));
    OWO_ASSERT(owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_AVATAR));

    /* Abort & orphan .tmp cleanup. */
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "aborted_clip", OWO_ASSET_KIND_FOLEY_WAV, 0u, 8u, chunk_a, 4u, false));
    owo_storage_fs_abort_upload(dir, "aborted_clip", OWO_ASSET_KIND_FOLEY_WAV);
    OWO_ASSERT_EQ_INT(
        OWO_ERR_FRAMING,
        owo_storage_fs_write_chunk(dir, "aborted_clip", OWO_ASSET_KIND_FOLEY_WAV, 4u, 8u, chunk_b, 4u, true));

    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "orphan_clip", OWO_ASSET_KIND_FOLEY_WAV, 0u, 8u, chunk_a, 4u, false));
    OWO_ASSERT_EQ_INT(1u, owo_storage_fs_cleanup_orphaned_tmps(dir));
    OWO_ASSERT(owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_AVATAR));

    /* Finding #12: commit BOTH shared.ava and shared.wav and verify disambiguated delete! */
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "shared", OWO_ASSET_KIND_FOLEY_WAV, 0u, 4u, chunk_a, 4u, true));
    OWO_ASSERT(owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_AVATAR));
    OWO_ASSERT(owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_FOLEY_WAV));

    /* Invalid asset_id rejected with OWO_ERR_INVALID_ARG even when has_kind=false. */
    OWO_ASSERT_EQ_INT(
        OWO_ERR_INVALID_ARG,
        owo_storage_fs_delete_asset(dir, "../bad", false, OWO_ASSET_KIND_AVATAR));

    /* Deleting without kind when BOTH exist refuses with OWO_ERR_INVALID_ARG leaving both intact. */
    OWO_ASSERT_EQ_INT(
        OWO_ERR_INVALID_ARG,
        owo_storage_fs_delete_asset(dir, "shared", false, OWO_ASSET_KIND_AVATAR));
    OWO_ASSERT(owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_AVATAR));
    OWO_ASSERT(owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_FOLEY_WAV));

    /* Deleting with explicit kind=AVATAR unlinks ONLY shared.ava, preserving shared.wav. */
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_delete_asset(dir, "shared", true, OWO_ASSET_KIND_AVATAR));
    OWO_ASSERT(!owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_AVATAR));
    OWO_ASSERT(owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_FOLEY_WAV));

    /* Now only shared.wav exists -> deleting without kind succeeds unambiguously. */
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_delete_asset(dir, "shared", false, OWO_ASSET_KIND_AVATAR));
    OWO_ASSERT(!owo_storage_fs_asset_exists(dir, "shared", OWO_ASSET_KIND_FOLEY_WAV));
    OWO_ASSERT_EQ_INT(
        OWO_ERR_NOT_FOUND,
        owo_storage_fs_delete_asset(dir, "shared", false, OWO_ASSET_KIND_AVATAR));

    remove_test_dir_files(dir);
    return true;
}

/* --- 3. MAX98357A Audio Core: 2048B WAV header boundary (#4) + pthread stop barrier (#3, #11) --- */

typedef struct {
    pthread_mutex_t state_mtx;
    pthread_mutex_t wake_mtx;
    pthread_cond_t wake_cv;
    bool wake_signaled;
    bool worker_stop;
    pthread_mutex_t idle_mtx;
    pthread_cond_t idle_cv;
    bool idle_signaled;

    pthread_mutex_t io_mtx;
    pthread_cond_t io_cv;
    bool block_first_i2s_write;
    bool in_i2s_write;
    bool release_i2s_write;

    size_t i2s_samples_written;
    uint32_t last_i2s_rate_hz;
    bool i2s_enabled;
    int warn_count;
    owo_audio_ctrl_t *ctrl;
} mock_audio_harness_t;

static void mock_audio_lock(void *ctx) { (void)pthread_mutex_lock(&((mock_audio_harness_t *)ctx)->state_mtx); }
static void mock_audio_unlock(void *ctx) { (void)pthread_mutex_unlock(&((mock_audio_harness_t *)ctx)->state_mtx); }

static void mock_wake_give(void *ctx) {
    mock_audio_harness_t *h = (mock_audio_harness_t *)ctx;
    (void)pthread_mutex_lock(&h->wake_mtx);
    h->wake_signaled = true;
    (void)pthread_cond_signal(&h->wake_cv);
    (void)pthread_mutex_unlock(&h->wake_mtx);
}

static bool mock_wake_take(mock_audio_harness_t *h) {
    (void)pthread_mutex_lock(&h->wake_mtx);
    while (!h->wake_signaled && !h->worker_stop) {
        (void)pthread_cond_wait(&h->wake_cv, &h->wake_mtx);
    }
    bool should_run = (!h->worker_stop && h->wake_signaled);
    h->wake_signaled = false;
    (void)pthread_mutex_unlock(&h->wake_mtx);
    return should_run;
}

static void mock_idle_give(void *ctx) {
    mock_audio_harness_t *h = (mock_audio_harness_t *)ctx;
    (void)pthread_mutex_lock(&h->idle_mtx);
    h->idle_signaled = true;
    (void)pthread_cond_broadcast(&h->idle_cv);
    (void)pthread_mutex_unlock(&h->idle_mtx);
}

static bool mock_idle_take_timeout(void *ctx, uint32_t timeout_ms) {
    mock_audio_harness_t *h = (mock_audio_harness_t *)ctx;
    struct timespec ts;
    (void)clock_gettime(CLOCK_REALTIME, &ts);
    ts.tv_sec += (time_t)(timeout_ms / 1000u);
    ts.tv_nsec += (long)((timeout_ms % 1000u) * 1000000u);
    if (ts.tv_nsec >= 1000000000L) {
        ts.tv_sec += 1;
        ts.tv_nsec -= 1000000000L;
    }
    (void)pthread_mutex_lock(&h->idle_mtx);
    int rc = 0;
    while (!h->idle_signaled && rc == 0) {
        rc = pthread_cond_timedwait(&h->idle_cv, &h->idle_mtx, &ts);
    }
    bool got = h->idle_signaled;
    if (got) {
        h->idle_signaled = false;
    }
    (void)pthread_mutex_unlock(&h->idle_mtx);
    return got;
}

static void mock_sync_gpios(void *ctx, const owo_audio_sequencer_t *seq) {
    (void)ctx;
    (void)seq;
}

static owo_error_t mock_i2s_reconfig(void *ctx, uint32_t rate_hz) {
    mock_audio_harness_t *h = (mock_audio_harness_t *)ctx;
    (void)pthread_mutex_lock(&h->io_mtx);
    h->last_i2s_rate_hz = rate_hz;
    (void)pthread_mutex_unlock(&h->io_mtx);
    return OWO_OK;
}

static owo_error_t mock_i2s_enable(void *ctx) {
    mock_audio_harness_t *h = (mock_audio_harness_t *)ctx;
    (void)pthread_mutex_lock(&h->io_mtx);
    h->i2s_enabled = true;
    (void)pthread_mutex_unlock(&h->io_mtx);
    return OWO_OK;
}

static owo_error_t mock_i2s_write(void *ctx, const int16_t *pcm, size_t sample_count) {
    (void)pcm;
    mock_audio_harness_t *h = (mock_audio_harness_t *)ctx;
    (void)pthread_mutex_lock(&h->io_mtx);
    h->i2s_samples_written += sample_count;
    if (h->block_first_i2s_write) {
        h->block_first_i2s_write = false;
        h->in_i2s_write = true;
        (void)pthread_cond_broadcast(&h->io_cv);
        while (!h->release_i2s_write) {
            (void)pthread_cond_wait(&h->io_cv, &h->io_mtx);
        }
        h->in_i2s_write = false;
    }
    (void)pthread_mutex_unlock(&h->io_mtx);
    return OWO_OK;
}

static void mock_i2s_disable(void *ctx) {
    mock_audio_harness_t *h = (mock_audio_harness_t *)ctx;
    (void)pthread_mutex_lock(&h->io_mtx);
    h->i2s_enabled = false;
    (void)pthread_mutex_unlock(&h->io_mtx);
}

static void mock_log_warn(void *ctx, const char *msg) {
    (void)msg;
    mock_audio_harness_t *h = (mock_audio_harness_t *)ctx;
    (void)pthread_mutex_lock(&h->io_mtx);
    h->warn_count++;
    (void)pthread_mutex_unlock(&h->io_mtx);
}

static bool harness_init(mock_audio_harness_t *h, owo_audio_ctrl_t *ctrl) {
    memset(h, 0, sizeof(*h));
    if (pthread_mutex_init(&h->state_mtx, NULL) != 0) return false;
    if (pthread_mutex_init(&h->wake_mtx, NULL) != 0) return false;
    if (pthread_cond_init(&h->wake_cv, NULL) != 0) return false;
    if (pthread_mutex_init(&h->idle_mtx, NULL) != 0) return false;
    if (pthread_cond_init(&h->idle_cv, NULL) != 0) return false;
    if (pthread_mutex_init(&h->io_mtx, NULL) != 0) return false;
    if (pthread_cond_init(&h->io_cv, NULL) != 0) return false;
    h->ctrl = ctrl;
    return true;
}

static void harness_destroy(mock_audio_harness_t *h) {
    (void)pthread_mutex_destroy(&h->state_mtx);
    (void)pthread_mutex_destroy(&h->wake_mtx);
    (void)pthread_cond_destroy(&h->wake_cv);
    (void)pthread_mutex_destroy(&h->idle_mtx);
    (void)pthread_cond_destroy(&h->idle_cv);
    (void)pthread_mutex_destroy(&h->io_mtx);
    (void)pthread_cond_destroy(&h->io_cv);
}

static owo_audio_driver_ops_t harness_ops(mock_audio_harness_t *h) {
    owo_audio_driver_ops_t ops = {
        .ctx = h,
        .mutex_lock = mock_audio_lock,
        .mutex_unlock = mock_audio_unlock,
        .wake_give = mock_wake_give,
        .idle_give = mock_idle_give,
        .idle_take_timeout = mock_idle_take_timeout,
        .sync_power_gpios = mock_sync_gpios,
        .i2s_reconfig_clock = mock_i2s_reconfig,
        .i2s_enable = mock_i2s_enable,
        .i2s_write = mock_i2s_write,
        .i2s_disable = mock_i2s_disable,
        .log_warn = mock_log_warn,
    };
    return ops;
}

static void *audio_worker_thread_fn(void *arg) {
    mock_audio_harness_t *h = (mock_audio_harness_t *)arg;
    while (mock_wake_take(h)) {
        owo_audio_ctrl_process_pending(h->ctrl);
    }
    return NULL;
}

static void *delayed_release_thread_fn(void *arg) {
    mock_audio_harness_t *h = (mock_audio_harness_t *)arg;
    struct timespec nap = {.tv_sec = 0, .tv_nsec = 30000000L}; /* 30 ms */
    (void)nanosleep(&nap, NULL);
    (void)pthread_mutex_lock(&h->io_mtx);
    h->release_i2s_write = true;
    (void)pthread_cond_broadcast(&h->io_cv);
    (void)pthread_mutex_unlock(&h->io_mtx);
    return NULL;
}

typedef struct {
    owo_audio_ctrl_t *ctrl;
    mock_audio_harness_t *harness;
    uint32_t stop_timeout_ms;
    bool file_open_at_format_time;
    bool i2s_enabled_at_format_time;
    int format_calls;
} wipe_sync_ctx_t;

static bool wipe_mute_cb(void *ctx) {
    wipe_sync_ctx_t *w = (wipe_sync_ctx_t *)ctx;
    return owo_audio_ctrl_stop_sync(w->ctrl, w->stop_timeout_ms);
}

static owo_error_t wipe_format_cb(void *ctx) {
    wipe_sync_ctx_t *w = (wipe_sync_ctx_t *)ctx;
    w->file_open_at_format_time = owo_audio_ctrl_is_file_open(w->ctrl);
    (void)pthread_mutex_lock(&w->harness->io_mtx);
    w->i2s_enabled_at_format_time = w->harness->i2s_enabled;
    (void)pthread_mutex_unlock(&w->harness->io_mtx);
    w->format_calls++;
    return OWO_OK;
}

static bool test_max98357_wav_large_list_header_and_sync_stop_before_wipe(void) {
    char dir[256];
    OWO_ASSERT(make_clean_test_dir(dir, sizeof(dir), "audio"));

    /* Finding #4 + PROG-020 boundary: exact 2048 B header (12+24+8+1996+8=2048) MUST pass;
     * 2050 B header (12+24+8+1998+8=2050) MUST fail with warning. */
    uint8_t wav_buf[4096];
    size_t wav_exact_len = build_test_wav_with_list(wav_buf, sizeof(wav_buf), 32000u, 1996u, 600u);
    OWO_ASSERT(wav_exact_len > OWO_AUDIO_WAV_HEADER_MAX_BYTES);
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "exact_2048_hdr", OWO_ASSET_KIND_FOLEY_WAV, 0u, (uint32_t)wav_exact_len, wav_buf, wav_exact_len, true));

    size_t wav_over_len = build_test_wav_with_list(wav_buf, sizeof(wav_buf), 32000u, 1998u, 600u);
    OWO_ASSERT(wav_over_len > OWO_AUDIO_WAV_HEADER_MAX_BYTES);
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "over_2048_hdr", OWO_ASSET_KIND_FOLEY_WAV, 0u, (uint32_t)wav_over_len, wav_buf, wav_over_len, true));

    owo_audio_sequencer_t seq;
    owo_audio_sequencer_init(&seq, true);

    owo_audio_ctrl_t ctrl;
    mock_audio_harness_t harness;
    OWO_ASSERT(harness_init(&harness, &ctrl));
    owo_audio_driver_ops_t ops = harness_ops(&harness);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_init(&ctrl, &seq, dir, &ops));
    OWO_ASSERT(!owo_audio_ctrl_is_rail_ready(&ctrl));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_on_usb_enumerated(&ctrl, 100u));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_tick(&ctrl, 125u));
    OWO_ASSERT(owo_audio_ctrl_is_rail_ready(&ctrl));

    /* Builtin clip frequency table sanity: every registered built-in clip in owo_state.c
     * must have an explicit, distinct frequency above the 300 Hz HPF cutoff (not the fallback). */
    size_t builtin_count = 0u;
    const char *const *builtin_clips = owo_foley_builtin_clips(&builtin_count);
    OWO_ASSERT(builtin_clips != NULL && builtin_count == 6u);
    float fallback_freq = owo_audio_builtin_clip_freq_hz("__unknown_clip__");
    OWO_ASSERT(fallback_freq == owo_audio_builtin_clip_freq_hz(NULL));
    for (size_t i = 0u; i < builtin_count; i++) {
        OWO_ASSERT(owo_foley_is_builtin_clip(builtin_clips[i]));
        float f_i = owo_audio_builtin_clip_freq_hz(builtin_clips[i]);
        OWO_ASSERT(f_i > (float)OWO_AUDIO_HPF_CUTOFF_HZ);
        OWO_ASSERT(f_i != fallback_freq);
        for (size_t j = i + 1u; j < builtin_count; j++) {
            OWO_ASSERT(f_i != owo_audio_builtin_clip_freq_hz(builtin_clips[j]));
        }
    }
    OWO_ASSERT(owo_audio_builtin_clip_freq_hz("click_confirm") > 800.0f);
    OWO_ASSERT(owo_audio_builtin_clip_freq_hz("chime_soft") > 600.0f);

    /* Exact 2048 B header WAV (>>128 B) must parse and stream all 600 PCM samples at 32 kHz! */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_play_clip(&ctrl, "exact_2048_hdr", 80u));
    owo_audio_ctrl_process_pending(&ctrl);
    OWO_ASSERT_EQ_INT(32000u, harness.last_i2s_rate_hz);
    OWO_ASSERT_EQ_INT(600u, harness.i2s_samples_written);
    OWO_ASSERT(!owo_audio_ctrl_is_file_open(&ctrl));
    OWO_ASSERT(!harness.i2s_enabled);

    /* Over-2048 B header WAV logs warning, streams 0 samples, and closes FILE* cleanly. */
    harness.i2s_samples_written = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_play_clip(&ctrl, "over_2048_hdr", 80u));
    owo_audio_ctrl_process_pending(&ctrl);
    OWO_ASSERT_EQ_INT(0u, harness.i2s_samples_written);
    OWO_ASSERT(harness.warn_count >= 1);
    OWO_ASSERT(!owo_audio_ctrl_is_file_open(&ctrl));

    /* Missing WAV and undersized 43 B WAV (<44 B min) warn and close cleanly; 46 B 1-sample WAV plays. */
    int warns_before = harness.warn_count;
    harness.i2s_samples_written = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_play_clip(&ctrl, "missing_wav", 80u));
    owo_audio_ctrl_process_pending(&ctrl);
    OWO_ASSERT_EQ_INT(0u, harness.i2s_samples_written);
    OWO_ASSERT_EQ_INT(warns_before + 1, harness.warn_count);
    OWO_ASSERT(!owo_audio_ctrl_is_file_open(&ctrl));

    uint8_t tiny_wav[43];
    memset(tiny_wav, 0, sizeof(tiny_wav));
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "too_small_43", OWO_ASSET_KIND_FOLEY_WAV, 0u, (uint32_t)sizeof(tiny_wav), tiny_wav, sizeof(tiny_wav), true));
    warns_before = harness.warn_count;
    harness.i2s_samples_written = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_play_clip(&ctrl, "too_small_43", 80u));
    owo_audio_ctrl_process_pending(&ctrl);
    OWO_ASSERT_EQ_INT(0u, harness.i2s_samples_written);
    OWO_ASSERT_EQ_INT(warns_before + 1, harness.warn_count);
    OWO_ASSERT(!owo_audio_ctrl_is_file_open(&ctrl));

    uint8_t min_wav[64];
    size_t min_wav_len = build_test_wav_with_list(min_wav, sizeof(min_wav), 44100u, 0u, 1u);
    OWO_ASSERT_EQ_INT(46u, min_wav_len);
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "min_valid_46", OWO_ASSET_KIND_FOLEY_WAV, 0u, (uint32_t)min_wav_len, min_wav, min_wav_len, true));
    warns_before = harness.warn_count;
    harness.i2s_samples_written = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_play_clip(&ctrl, "min_valid_46", 80u));
    owo_audio_ctrl_process_pending(&ctrl);
    OWO_ASSERT_EQ_INT(1u, harness.i2s_samples_written);
    OWO_ASSERT_EQ_INT(warns_before, harness.warn_count);
    OWO_ASSERT(!owo_audio_ctrl_is_file_open(&ctrl));

    /* Unsupported 24 kHz WAV must be rejected cleanly with zero I2S writes. */
    uint8_t unsupported_wav[64];
    size_t unsupported_wav_len = build_test_wav_with_list(unsupported_wav, sizeof(unsupported_wav), 24000u, 0u, 1u);
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_storage_fs_write_chunk(dir, "bad_rate_24k", OWO_ASSET_KIND_FOLEY_WAV, 0u, (uint32_t)unsupported_wav_len, unsupported_wav, unsupported_wav_len, true));
    warns_before = harness.warn_count;
    harness.i2s_samples_written = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_play_clip(&ctrl, "bad_rate_24k", 80u));
    owo_audio_ctrl_process_pending(&ctrl);
    OWO_ASSERT_EQ_INT(0u, harness.i2s_samples_written);
    OWO_ASSERT_EQ_INT(warns_before + 1, harness.warn_count);
    OWO_ASSERT(!owo_audio_ctrl_is_file_open(&ctrl));

    /* Builtin clip plays cleanly through 300 Hz HPF at 48 kHz. */
    harness.i2s_samples_written = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_play_clip(&ctrl, "click_confirm", 70u));
    owo_audio_ctrl_process_pending(&ctrl);
    OWO_ASSERT_EQ_INT(48000u, harness.last_i2s_rate_hz);
    OWO_ASSERT_EQ_INT(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, harness.last_i2s_rate_hz);
    OWO_ASSERT(harness.i2s_samples_written > 0u);

    /* Finding #3: real multi-threaded barrier test — stop_sync MUST wait until FILE* is closed before SPIFFS format! */
    harness.block_first_i2s_write = true;
    harness.release_i2s_write = false;
    harness.in_i2s_write = false;
    harness.worker_stop = false;

    pthread_t worker_tid;
    OWO_ASSERT_EQ_INT(0, pthread_create(&worker_tid, NULL, audio_worker_thread_fn, &harness));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_ctrl_play_clip(&ctrl, "exact_2048_hdr", 80u));

    /* Wait until worker has opened the WAV FILE* and is blocked inside i2s_write. */
    OWO_ASSERT_EQ_INT(0, pthread_mutex_lock(&harness.io_mtx));
    while (!harness.in_i2s_write) {
        OWO_ASSERT_EQ_INT(0, pthread_cond_wait(&harness.io_cv, &harness.io_mtx));
    }
    OWO_ASSERT_EQ_INT(0, pthread_mutex_unlock(&harness.io_mtx));
    OWO_ASSERT(owo_audio_ctrl_is_file_open(&ctrl));

    /* First verify a short timeout aborts factory wipe WITHOUT formatting SPIFFS while FILE* is still open! */
    wipe_sync_ctx_t wctx_timeout = {
        .ctrl = &ctrl,
        .harness = &harness,
        .stop_timeout_ms = 10u,
        .file_open_at_format_time = true,
        .i2s_enabled_at_format_time = true,
        .format_calls = 0,
    };
    owo_storage_port_t wipe_port;
    memset(&wipe_port, 0, sizeof(wipe_port));
    wipe_port.ctx = &wctx_timeout;
    wipe_port.mute_audio_now = wipe_mute_cb;
    wipe_port.format_asset_fs = wipe_format_cb;

    owo_device_config_t cfg;
    owo_config_set_stock_defaults(&cfg);
    const char *failed_step = NULL;
    OWO_ASSERT_EQ_INT(OWO_ERR_STORAGE, owo_factory_wipe_execute(OWO_FACTORY_WIPE_CONFIRM_TOKEN, &cfg, &wipe_port, &failed_step));
    OWO_ASSERT_EQ_INT(0, wctx_timeout.format_calls);
    OWO_ASSERT(owo_audio_ctrl_is_file_open(&ctrl));

    /* Now release the blocked i2s_write 30 ms later and verify full stop_sync closes FILE* BEFORE format_asset_fs! */
    pthread_t releaser_tid;
    OWO_ASSERT_EQ_INT(0, pthread_create(&releaser_tid, NULL, delayed_release_thread_fn, &harness));

    wipe_sync_ctx_t wctx = {
        .ctrl = &ctrl,
        .harness = &harness,
        .stop_timeout_ms = OWO_AUDIO_STOP_WAIT_MAX_MS,
        .file_open_at_format_time = true,
        .i2s_enabled_at_format_time = true,
        .format_calls = 0,
    };
    wipe_port.ctx = &wctx;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_factory_wipe_execute(OWO_FACTORY_WIPE_CONFIRM_TOKEN, &cfg, &wipe_port, &failed_step));
    OWO_ASSERT_EQ_INT(1, wctx.format_calls);
    OWO_ASSERT(!wctx.file_open_at_format_time);
    OWO_ASSERT(!wctx.i2s_enabled_at_format_time);
    OWO_ASSERT(!owo_audio_ctrl_is_active(&ctrl));
    OWO_ASSERT(!seq.sd_mode_gpio_high);

    /* Tear down threads cleanly under lock (zero data race on worker_stop). */
    OWO_ASSERT_EQ_INT(0, pthread_join(releaser_tid, NULL));
    OWO_ASSERT_EQ_INT(0, pthread_mutex_lock(&harness.wake_mtx));
    harness.worker_stop = true;
    OWO_ASSERT_EQ_INT(0, pthread_cond_broadcast(&harness.wake_cv));
    OWO_ASSERT_EQ_INT(0, pthread_mutex_unlock(&harness.wake_mtx));
    OWO_ASSERT_EQ_INT(0, pthread_join(worker_tid, NULL));

    harness_destroy(&harness);
    remove_test_dir_files(dir);
    return true;
}

/* --- 4. RM690B0 QSPI driver helpers & AMOLED scene compositor (#2, #11) --- */

typedef struct {
    int strip_calls;
    int flush_flag_count;
    bool last_had_flush;
    uint32_t pixel_checksum;
    size_t nonzero_bytes;
} scene_capture_t;

static owo_error_t capture_strip_cb(
    void *ctx,
    const owo_pixel_push_header_t *header,
    const owo_rm690b0_window_t *window,
    const uint8_t *pixel_data,
    size_t pixel_len) {
    scene_capture_t *cap = (scene_capture_t *)ctx;
    if (header == NULL || window == NULL || pixel_data == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    cap->strip_calls++;
    bool flushed = (header->flags & OWO_PIXEL_FLAG_FLUSH) != 0u;
    if (flushed) cap->flush_flag_count++;
    cap->last_had_flush = flushed;
    for (size_t i = 0u; i < pixel_len; i++) {
        if (pixel_data[i] != 0u) cap->nonzero_bytes++;
        cap->pixel_checksum = (cap->pixel_checksum * 33u) ^ pixel_data[i];
    }
    return OWO_OK;
}

static bool test_rm690b0_driver_helpers_and_scene_compositor(void) {
    /* Init sequence contains required DCS commands and omits BV6804 SWIRE 0x5A/0x5B (ADR-0011). */
    size_t cmd_count = 0u;
    const owo_rm690b0_init_cmd_t *cmds = owo_rm690b0_init_sequence(&cmd_count);
    OWO_ASSERT(cmds != NULL && cmd_count >= 9u);
    bool saw_madctl = false, saw_slpout = false;
    for (size_t i = 0u; i < cmd_count; i++) {
        OWO_ASSERT(cmds[i].cmd != 0x5Au && cmds[i].cmd != 0x5Bu);
        if (cmds[i].cmd == OWO_RM690B0_DCS_MADCTL && cmds[i].param == 0x30u) saw_madctl = true;
        if (cmds[i].cmd == OWO_RM690B0_DCS_SLPOUT) saw_slpout = true;
    }
    OWO_ASSERT(saw_madctl && saw_slpout);

    /* CASET/RASET big-endian encoding for full 600x450 landscape window with +16 GRAM Y offset. */
    owo_rm690b0_window_t full_win;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rm690b0_align_window((owo_rect_t){0u, 0u, 600u, 450u}, &full_win));
    uint8_t caset[4], raset[4];
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rm690b0_encode_caset_raset(&full_win, caset, raset));
    OWO_ASSERT_EQ_INT(0x00u, caset[0]);
    OWO_ASSERT_EQ_INT(0x00u, caset[1]);
    OWO_ASSERT_EQ_INT(0x02u, caset[2]); /* 599 = 0x0257 */
    OWO_ASSERT_EQ_INT(0x57u, caset[3]);
    OWO_ASSERT_EQ_INT(0x00u, raset[0]); /* 16 = 0x0010 */
    OWO_ASSERT_EQ_INT(0x10u, raset[1]);
    OWO_ASSERT_EQ_INT(0x01u, raset[2]); /* 465 = 0x01D1 */
    OWO_ASSERT_EQ_INT(0xD1u, raset[3]);

    /* Payload prep: RAW + RLE + bounds & 32-bit overflow guard checks. */
    uint8_t dma_small[16];
    size_t decoded_bytes = 0u;
    owo_pixel_push_header_t raw_hdr = {.x = 0u, .y = 0u, .w = 2u, .h = 2u, .encoding = OWO_PIXEL_ENC_RGB565_RAW, .flags = 1u, .data_len = 8u};
    const uint8_t raw_px[8] = {0xF8u, 0x00u, 0x07u, 0xE0u, 0x00u, 0x1Fu, 0xFFu, 0xFFu};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rm690b0_prepare_window_payload(&raw_hdr, raw_px, 8u, dma_small, sizeof(dma_small), &decoded_bytes));
    OWO_ASSERT_EQ_INT(8u, decoded_bytes);
    OWO_ASSERT_EQ_INT(0xF8u, dma_small[0]);
    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_rm690b0_prepare_window_payload(&raw_hdr, raw_px, 6u, dma_small, sizeof(dma_small), &decoded_bytes));

    owo_pixel_push_header_t rle_hdr = {.x = 0u, .y = 0u, .w = 2u, .h = 2u, .encoding = OWO_PIXEL_ENC_RGB565_RLE, .flags = 1u, .data_len = 3u};
    const uint8_t rle_px[3] = {4u, 0xAAu, 0x55u};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_rm690b0_prepare_window_payload(&rle_hdr, rle_px, 3u, dma_small, sizeof(dma_small), &decoded_bytes));
    OWO_ASSERT_EQ_INT(8u, decoded_bytes);
    OWO_ASSERT_EQ_INT(0xAAu, dma_small[0]);
    OWO_ASSERT_EQ_INT(0x55u, dma_small[7]);

    owo_pixel_push_header_t huge_hdr = {.x = 0u, .y = 0u, .w = 20u, .h = 20u, .encoding = OWO_PIXEL_ENC_RGB565_RAW, .flags = 0u, .data_len = 800u};
    OWO_ASSERT_EQ_INT(OWO_ERR_PAYLOAD_TOO_LARGE, owo_rm690b0_prepare_window_payload(&huge_hdr, raw_px, 8u, dma_small, sizeof(dma_small), &decoded_bytes));

    owo_pixel_push_header_t oob_hdr = {.x = 0u, .y = 0u, .w = 46341u, .h = 46341u, .encoding = OWO_PIXEL_ENC_RGB565_RAW, .flags = 0u, .data_len = 8u};
    OWO_ASSERT_EQ_INT(OWO_ERR_BOUNDS, owo_rm690b0_prepare_window_payload(&oob_hdr, raw_px, 8u, dma_small, sizeof(dma_small), &decoded_bytes));

    /* Full 600x450 compositor pushes 25 strips of 18 lines (21,600 B <= 32,768 B ESP32-S3 SPI2 DMA
     * ceiling), flushes only on last strip, and produces distinct non-zero RGB565 frames. */
    static uint8_t strip_buf[OWO_DISPLAY_STRIP_BYTES_DEFAULT];
    owo_avatar_sm_t sm;
    owo_status_card_t card;
    owo_avatar_sm_init(&sm, OWO_AVATAR_IDLE);
    owo_status_card_clear(&card);

    scene_capture_t cap_idle = {0};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_display_composite_scene(&sm, &card, strip_buf, sizeof(strip_buf), OWO_DISPLAY_STRIP_LINES_DEFAULT, capture_strip_cb, &cap_idle));
    OWO_ASSERT_EQ_INT(25, cap_idle.strip_calls);
    OWO_ASSERT_EQ_INT(1, cap_idle.flush_flag_count);
    OWO_ASSERT(cap_idle.last_had_flush);
    OWO_ASSERT(cap_idle.nonzero_bytes > 1000u);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_avatar_sm_set(&sm, OWO_AVATAR_ALERT, "Check build!", 0u, 100u));
    scene_capture_t cap_alert = {0};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_display_composite_scene(&sm, &card, strip_buf, sizeof(strip_buf), OWO_DISPLAY_STRIP_LINES_DEFAULT, capture_strip_cb, &cap_alert));
    OWO_ASSERT(cap_alert.pixel_checksum != cap_idle.pixel_checksum);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_avatar_sm_play_anim(&sm, "sparkle_01", 1000u, false, 100u));
    scene_capture_t cap_anim = {0};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_display_composite_scene(&sm, &card, strip_buf, sizeof(strip_buf), OWO_DISPLAY_STRIP_LINES_DEFAULT, capture_strip_cb, &cap_anim));
    OWO_ASSERT(cap_anim.pixel_checksum != cap_alert.pixel_checksum);

    const char *lines[] = {"Tests passing", "0 warnings"};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_status_card_set(&card, "Build #47", lines, 2u, 25, (owo_rgb_color_t){0x22u, 0xC5u, 0x5Eu}, "make test"));
    scene_capture_t cap_card_25 = {0};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_display_composite_scene(&sm, &card, strip_buf, sizeof(strip_buf), OWO_DISPLAY_STRIP_LINES_DEFAULT, capture_strip_cb, &cap_card_25));
    OWO_ASSERT(cap_card_25.pixel_checksum != cap_anim.pixel_checksum);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_status_card_set(&card, "Build #47", lines, 2u, 90, (owo_rgb_color_t){0x22u, 0xC5u, 0x5Eu}, "make test"));
    scene_capture_t cap_card_90 = {0};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_display_composite_scene(&sm, &card, strip_buf, sizeof(strip_buf), OWO_DISPLAY_STRIP_LINES_DEFAULT, capture_strip_cb, &cap_card_90));
    OWO_ASSERT(cap_card_90.pixel_checksum != cap_card_25.pixel_checksum);
    return true;
}

/* --- 5. SK6812MINI-E RMT GRB packing + <=200 mA cap defense-in-depth (#11) --- */

static bool test_sk6812_grb_packing_and_current_cap(void) {
    OWO_ASSERT_EQ_INT(10000000u, OWO_SK6812_RMT_RESOLUTION_HZ);
    OWO_ASSERT_EQ_INT(3u, OWO_SK6812_T0H_TICKS);
    OWO_ASSERT_EQ_INT(9u, OWO_SK6812_T0L_TICKS);
    OWO_ASSERT_EQ_INT(6u, OWO_SK6812_T1H_TICKS);
    OWO_ASSERT_EQ_INT(6u, OWO_SK6812_T1L_TICKS);
    OWO_ASSERT(OWO_SK6812_RESET_TICKS >= 800u);

    /* Low-power color verifies exact G-R-B byte ordering without clamping. */
    owo_rgb_frame_t frame;
    memset(&frame, 0, sizeof(frame));
    for (size_t i = 0u; i < OWO_RGB_LED_COUNT; i++) {
        frame.leds[i] = (owo_rgb_color_t){10u, 20u, 30u};
    }
    uint8_t grb[OWO_RGB_LED_COUNT * 3u];
    OWO_ASSERT_EQ_INT(OWO_OK, owo_sk6812_encode_grb_frame(&frame, 180u, grb));
    OWO_ASSERT_EQ_INT(20u, grb[0]); /* G */
    OWO_ASSERT_EQ_INT(10u, grb[1]); /* R */
    OWO_ASSERT_EQ_INT(30u, grb[2]); /* B */

    /* Full-white 6x(255,255,255) = 366 mA MUST be scaled down to <=180 mA! */
    for (size_t i = 0u; i < OWO_RGB_LED_COUNT; i++) {
        frame.leds[i] = (owo_rgb_color_t){255u, 255u, 255u};
    }
    OWO_ASSERT_EQ_INT(OWO_OK, owo_sk6812_encode_grb_frame(&frame, 180u, grb));
    owo_rgb_color_t decoded[OWO_RGB_LED_COUNT];
    for (size_t i = 0u; i < OWO_RGB_LED_COUNT; i++) {
        decoded[i] = (owo_rgb_color_t){grb[i * 3u + 1u], grb[i * 3u + 0u], grb[i * 3u + 2u]};
    }
    OWO_ASSERT(owo_rgb_estimate_ma(decoded, OWO_RGB_LED_COUNT) <= 180u);
    return true;
}

/* --- 6. USB CDC chunked write/flush retry helper (#11) --- */

typedef struct {
    size_t max_per_write;
    bool fail_flush;
    uint8_t captured[64];
    size_t captured_len;
    int flush_calls;
    int delay_calls;
} mock_cdc_tx_t;

static size_t mock_cdc_queue(void *ctx, const uint8_t *data, size_t len) {
    mock_cdc_tx_t *m = (mock_cdc_tx_t *)ctx;
    size_t n = (len < m->max_per_write) ? len : m->max_per_write;
    if (m->captured_len + n <= sizeof(m->captured)) {
        memcpy(m->captured + m->captured_len, data, n);
        m->captured_len += n;
    }
    return n;
}

static bool mock_cdc_flush(void *ctx) {
    mock_cdc_tx_t *m = (mock_cdc_tx_t *)ctx;
    m->flush_calls++;
    return !m->fail_flush;
}

static void mock_cdc_delay(void *ctx, uint32_t ms) {
    (void)ms;
    ((mock_cdc_tx_t *)ctx)->delay_calls++;
}

static bool test_usb_cdc_write_all_retries_and_errors(void) {
    const uint8_t msg[10] = {1u, 2u, 3u, 4u, 5u, 6u, 7u, 8u, 9u, 10u};

    /* Partial writes (4 bytes per call) succeed in 3 attempts with 2 delays. */
    mock_cdc_tx_t m = {.max_per_write = 4u, .fail_flush = false};
    owo_usb_cdc_tx_ops_t ops = {&m, mock_cdc_queue, mock_cdc_flush, mock_cdc_delay};
    OWO_ASSERT_EQ_INT(OWO_OK, owo_usb_cdc_write_all(msg, sizeof(msg), &ops));
    OWO_ASSERT_EQ_INT(10u, m.captured_len);
    OWO_ASSERT(memcmp(msg, m.captured, sizeof(msg)) == 0);
    OWO_ASSERT_EQ_INT(3, m.flush_calls);
    OWO_ASSERT_EQ_INT(2, m.delay_calls);

    /* Flush failure returns OWO_ERR_STORAGE immediately. */
    mock_cdc_tx_t m_fail = {.max_per_write = 10u, .fail_flush = true};
    owo_usb_cdc_tx_ops_t ops_fail = {&m_fail, mock_cdc_queue, mock_cdc_flush, mock_cdc_delay};
    OWO_ASSERT_EQ_INT(OWO_ERR_STORAGE, owo_usb_cdc_write_all(msg, sizeof(msg), &ops_fail));

    /* Stalled FIFO (0 bytes accepted per attempt) returns OWO_ERR_OVERFLOW after max retries. */
    mock_cdc_tx_t m_stall = {.max_per_write = 0u, .fail_flush = false};
    owo_usb_cdc_tx_ops_t ops_stall = {&m_stall, mock_cdc_queue, mock_cdc_flush, mock_cdc_delay};
    OWO_ASSERT_EQ_INT(OWO_ERR_OVERFLOW, owo_usb_cdc_write_all(msg, sizeof(msg), &ops_stall));
    OWO_ASSERT_EQ_INT((int)OWO_USB_CDC_WRITE_RETRIES, m_stall.flush_calls);

    /* Invalid args rejected. */
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_usb_cdc_write_all(NULL, 10u, &ops));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_usb_cdc_write_all(msg, 0u, &ops));
    return true;
}

void run_drivers_tests(void) {
    OWO_RUN_TEST(test_storage_nvs_record_roundtrip_and_corruption);
    OWO_RUN_TEST(test_storage_fs_chunk_integrity_abort_and_kind_delete);
    OWO_RUN_TEST(test_max98357_wav_large_list_header_and_sync_stop_before_wipe);
    OWO_RUN_TEST(test_rm690b0_driver_helpers_and_scene_compositor);
    OWO_RUN_TEST(test_sk6812_grb_packing_and_current_cap);
    OWO_RUN_TEST(test_usb_cdc_write_all_retries_and_errors);
}

#include "storage_esp_drv.h"

#include <dirent.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "esp_log.h"
#include "esp_spiffs.h"
#include "esp_wifi.h"
#include "nvs.h"
#include "nvs_flash.h"

#include "owo_cobs_crc.h"

static const char *TAG = "storage_esp";

#define OWO_NVS_NAMESPACE       "owo_cfg"
#define OWO_NVS_WIFI_NAMESPACE  "owo_wifi"
#define OWO_NVS_ESP_WIFI_NS     "nvs.net80211"
#define OWO_NVS_KEY_RECORD      "v1_rec"
#define OWO_NVS_KEY_SSID        "ssid"
#define OWO_NVS_KEY_PASS        "pass"
#define OWO_ASSETS_MOUNT        "/assets"
#define OWO_ASSETS_PART         "assets"
#define OWO_CFG_RECORD_MAGIC    0x4F574F31u /* "OWO1" */
#define OWO_CFG_RECORD_VERSION  1u

/** Fixed-width versioned + CRC16-protected NVS config record (immune to struct ABI drift). */
typedef struct {
    uint32_t magic;
    uint16_t version;
    uint16_t crc16;
    uint8_t amoled_brightness;
    uint8_t audio_volume;
    uint8_t audio_muted;
    uint8_t rgb_mode;
    uint8_t rgb_r;
    uint8_t rgb_g;
    uint8_t rgb_b;
    uint8_t rgb_brightness;
    uint8_t rgb_speed;
    uint8_t default_avatar;
    uint8_t wifi_enabled;
    uint8_t wifi_configured;
    uint16_t rgb_cap_ma;
    uint16_t reserved;
} owo_nvs_config_record_t;

typedef struct {
    void (*mute_audio_cb)(void);
} storage_ctx_t;

static storage_ctx_t s_ctx = {0};

static void encode_nvs_record(const owo_device_config_t *cfg, owo_nvs_config_record_t *rec) {
    memset(rec, 0, sizeof(*rec));
    rec->magic = OWO_CFG_RECORD_MAGIC;
    rec->version = OWO_CFG_RECORD_VERSION;
    rec->amoled_brightness = cfg->amoled_brightness;
    rec->audio_volume = cfg->audio_volume;
    rec->audio_muted = cfg->audio_muted ? 1u : 0u;
    rec->rgb_mode = (uint8_t)cfg->rgb.mode;
    rec->rgb_r = cfg->rgb.color.r;
    rec->rgb_g = cfg->rgb.color.g;
    rec->rgb_b = cfg->rgb.color.b;
    rec->rgb_brightness = cfg->rgb.brightness_percent;
    rec->rgb_speed = cfg->rgb.speed_percent;
    rec->default_avatar = (uint8_t)cfg->default_avatar;
    rec->wifi_enabled = cfg->wifi_enabled ? 1u : 0u;
    rec->wifi_configured = cfg->wifi_configured ? 1u : 0u;
    rec->rgb_cap_ma = cfg->rgb.cap_ma;
    rec->crc16 = owo_crc16_ccitt_false(
        (const uint8_t *)rec + offsetof(owo_nvs_config_record_t, amoled_brightness),
        sizeof(*rec) - offsetof(owo_nvs_config_record_t, amoled_brightness));
}

static bool decode_nvs_record(const owo_nvs_config_record_t *rec, owo_device_config_t *cfg_out) {
    if (rec->magic != OWO_CFG_RECORD_MAGIC || rec->version != OWO_CFG_RECORD_VERSION) {
        return false;
    }
    uint16_t expected_crc = owo_crc16_ccitt_false(
        (const uint8_t *)rec + offsetof(owo_nvs_config_record_t, amoled_brightness),
        sizeof(*rec) - offsetof(owo_nvs_config_record_t, amoled_brightness));
    if (rec->crc16 != expected_crc) {
        return false;
    }
    owo_device_config_t cfg;
    owo_config_set_stock_defaults(&cfg);
    cfg.amoled_brightness = rec->amoled_brightness;
    cfg.audio_volume = rec->audio_volume;
    cfg.audio_muted = (rec->audio_muted != 0u);
    cfg.rgb.mode = (owo_rgb_mode_t)rec->rgb_mode;
    cfg.rgb.color.r = rec->rgb_r;
    cfg.rgb.color.g = rec->rgb_g;
    cfg.rgb.color.b = rec->rgb_b;
    cfg.rgb.brightness_percent = rec->rgb_brightness;
    cfg.rgb.speed_percent = rec->rgb_speed;
    cfg.rgb.cap_ma = rec->rgb_cap_ma;
    cfg.default_avatar = (owo_avatar_state_t)rec->default_avatar;
    cfg.wifi_enabled = (rec->wifi_enabled != 0u);
    cfg.wifi_configured = (rec->wifi_configured != 0u);
    if (owo_config_validate(&cfg) != OWO_OK) {
        return false;
    }
    *cfg_out = cfg;
    return true;
}

owo_error_t storage_esp_drv_asset_path(
    const char *asset_id,
    owo_asset_kind_t kind,
    char *path_out,
    size_t path_cap) {
    if (!owo_asset_id_is_valid(asset_id) || path_out == NULL || path_cap == 0u) {
        return OWO_ERR_INVALID_ARG;
    }
    const char *ext = (kind == OWO_ASSET_KIND_FOLEY_WAV) ? "wav" : "ava";
    int n = snprintf(path_out, path_cap, "%s/%s.%s", OWO_ASSETS_MOUNT, asset_id, ext);
    if (n < 0 || (size_t)n >= path_cap) {
        return OWO_ERR_OVERFLOW;
    }
    return OWO_OK;
}

static owo_error_t erase_nvs_namespace_if_present(const char *ns_name) {
    nvs_handle_t h = 0;
    esp_err_t err = nvs_open(ns_name, NVS_READWRITE, &h);
    if (err == ESP_ERR_NVS_NOT_FOUND) {
        return OWO_OK;
    }
    if (err != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    err = nvs_erase_all(h);
    if (err == ESP_OK) {
        err = nvs_commit(h);
    }
    nvs_close(h);
    return (err == ESP_OK) ? OWO_OK : OWO_ERR_STORAGE;
}

static owo_error_t esp_save_config(void *ctx, const owo_device_config_t *config) {
    (void)ctx;
    owo_nvs_config_record_t rec;
    encode_nvs_record(config, &rec);

    nvs_handle_t h = 0;
    if (nvs_open(OWO_NVS_NAMESPACE, NVS_READWRITE, &h) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    esp_err_t err = nvs_set_blob(h, OWO_NVS_KEY_RECORD, &rec, sizeof(rec));
    if (err == ESP_OK) {
        err = nvs_commit(h);
    }
    nvs_close(h);
    return (err == ESP_OK) ? OWO_OK : OWO_ERR_STORAGE;
}

static owo_error_t esp_save_wifi_creds(void *ctx, const char *ssid, const char *password) {
    (void)ctx;
    if (ssid == NULL || password == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    nvs_handle_t h = 0;
    if (nvs_open(OWO_NVS_WIFI_NAMESPACE, NVS_READWRITE, &h) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    esp_err_t err = nvs_set_str(h, OWO_NVS_KEY_SSID, ssid);
    if (err == ESP_OK) {
        err = nvs_set_str(h, OWO_NVS_KEY_PASS, password);
    }
    if (err == ESP_OK) {
        err = nvs_commit(h);
    }
    nvs_close(h);
    return (err == ESP_OK) ? OWO_OK : OWO_ERR_STORAGE;
}

static owo_error_t esp_erase_nvs_user(void *ctx) {
    (void)ctx;
    return erase_nvs_namespace_if_present(OWO_NVS_NAMESPACE);
}

static owo_error_t esp_erase_wifi_creds(void *ctx) {
    (void)ctx;
    /* Erase ESP-IDF Wi-Fi NVS namespace directly even when Wi-Fi radio is OFF/uninitialized. */
    esp_err_t wifi_err = esp_wifi_restore();
    if (wifi_err != ESP_OK && wifi_err != ESP_ERR_WIFI_NOT_INIT) {
        return OWO_ERR_STORAGE;
    }
    if (erase_nvs_namespace_if_present(OWO_NVS_ESP_WIFI_NS) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }
    return erase_nvs_namespace_if_present(OWO_NVS_WIFI_NAMESPACE);
}

static owo_error_t esp_format_asset_fs(void *ctx) {
    (void)ctx;
    if (esp_spiffs_format(OWO_ASSETS_PART) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

static owo_error_t esp_write_asset_chunk(
    void *ctx,
    const char *asset_id,
    owo_asset_kind_t kind,
    uint32_t offset,
    uint32_t total_size,
    const uint8_t *data,
    size_t data_len,
    bool is_final) {
    (void)ctx;
    (void)total_size;
    char final_path[80];
    owo_error_t err = storage_esp_drv_asset_path(asset_id, kind, final_path, sizeof(final_path));
    if (err != OWO_OK) {
        return err;
    }
    /* Stage multi-chunk uploads into a .tmp file and rename atomically only on is_final. */
    char tmp_path[88];
    int n = snprintf(tmp_path, sizeof(tmp_path), "%s.tmp", final_path);
    if (n < 0 || (size_t)n >= sizeof(tmp_path)) {
        return OWO_ERR_OVERFLOW;
    }

    const char *mode = (offset == 0u) ? "wb" : "r+b";
    FILE *fp = fopen(tmp_path, mode);
    if (fp == NULL) {
        return OWO_ERR_STORAGE;
    }
    if (offset > 0u && fseek(fp, (long)offset, SEEK_SET) != 0) {
        (void)fclose(fp);
        return OWO_ERR_STORAGE;
    }
    size_t written = fwrite(data, 1u, data_len, fp);
    int close_res = fclose(fp);
    if (written != data_len || close_res != 0) {
        return OWO_ERR_STORAGE;
    }

    if (is_final) {
        (void)unlink(final_path);
        if (rename(tmp_path, final_path) != 0) {
            (void)unlink(tmp_path);
            return OWO_ERR_STORAGE;
        }
    }
    return OWO_OK;
}

static owo_error_t esp_delete_asset(void *ctx, const char *asset_id) {
    (void)ctx;
    char path[80];
    if (storage_esp_drv_asset_path(asset_id, OWO_ASSET_KIND_FOLEY_WAV, path, sizeof(path)) == OWO_OK &&
        unlink(path) == 0) {
        return OWO_OK;
    }
    if (storage_esp_drv_asset_path(asset_id, OWO_ASSET_KIND_AVATAR, path, sizeof(path)) == OWO_OK &&
        unlink(path) == 0) {
        return OWO_OK;
    }
    return OWO_ERR_NOT_FOUND;
}

static owo_error_t esp_list_assets(
    void *ctx,
    owo_asset_meta_t *out_items,
    size_t max_items,
    size_t *out_count) {
    (void)ctx;
    *out_count = 0u;
    DIR *dir = opendir(OWO_ASSETS_MOUNT);
    if (dir == NULL) {
        return OWO_ERR_STORAGE;
    }
    struct dirent *ent = NULL;
    while ((ent = readdir(dir)) != NULL && *out_count < max_items) {
        size_t namelen = strlen(ent->d_name);
        if (namelen < 5u) {
            continue;
        }
        const char *ext = ent->d_name + namelen - 4u;
        owo_asset_kind_t kind;
        if (strcmp(ext, ".wav") == 0) {
            kind = OWO_ASSET_KIND_FOLEY_WAV;
        } else if (strcmp(ext, ".ava") == 0) {
            kind = OWO_ASSET_KIND_AVATAR;
        } else {
            continue;
        }
        size_t id_len = namelen - 4u;
        if (id_len > OWO_ASSET_ID_MAX) {
            continue;
        }
        char id_buf[OWO_ASSET_ID_MAX + 1u];
        memcpy(id_buf, ent->d_name, id_len);
        id_buf[id_len] = '\0';
        if (!owo_asset_id_is_valid(id_buf)) {
            continue;
        }

        char full[128];
        int fn = snprintf(full, sizeof(full), "%s/%s", OWO_ASSETS_MOUNT, ent->d_name);
        if (fn < 0 || (size_t)fn >= sizeof(full)) {
            continue;
        }
        struct stat st;
        uint32_t sz = (stat(full, &st) == 0) ? (uint32_t)st.st_size : 0u;

        owo_asset_meta_t *item = &out_items[*out_count];
        memcpy(item->asset_id, id_buf, id_len + 1u);
        item->kind = kind;
        item->size_bytes = sz;
        (*out_count)++;
    }
    closedir(dir);
    return OWO_OK;
}

static bool esp_asset_exists(void *ctx, const char *asset_id, owo_asset_kind_t kind) {
    (void)ctx;
    char path[80];
    if (storage_esp_drv_asset_path(asset_id, kind, path, sizeof(path)) != OWO_OK) {
        return false;
    }
    struct stat st;
    return stat(path, &st) == 0;
}

static uint32_t esp_free_storage_kb(void *ctx) {
    (void)ctx;
    size_t total = 0u, used = 0u;
    if (esp_spiffs_info(OWO_ASSETS_PART, &total, &used) != ESP_OK || used > total) {
        return 0u;
    }
    return (uint32_t)((total - used) / 1024u);
}

static void esp_mute_audio_now(void *ctx) {
    storage_ctx_t *c = (storage_ctx_t *)ctx;
    if (c != NULL && c->mute_audio_cb != NULL) {
        c->mute_audio_cb();
    }
}

owo_error_t storage_esp_drv_init(owo_device_config_t *config_out) {
    if (config_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }

    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        if (nvs_flash_erase() != ESP_OK || nvs_flash_init() != ESP_OK) {
            return OWO_ERR_STORAGE;
        }
    } else if (err != ESP_OK) {
        return OWO_ERR_STORAGE;
    }

    esp_vfs_spiffs_conf_t fs_cfg = {
        .base_path = OWO_ASSETS_MOUNT,
        .partition_label = OWO_ASSETS_PART,
        .max_files = 8,
        .format_if_mount_failed = true,
    };
    if (esp_vfs_spiffs_register(&fs_cfg) != ESP_OK) {
        ESP_LOGE(TAG, "Failed to mount assets partition");
        return OWO_ERR_STORAGE;
    }

    owo_config_set_stock_defaults(config_out);
    nvs_handle_t h = 0;
    if (nvs_open(OWO_NVS_NAMESPACE, NVS_READONLY, &h) == ESP_OK) {
        owo_nvs_config_record_t rec;
        size_t sz = sizeof(rec);
        if (nvs_get_blob(h, OWO_NVS_KEY_RECORD, &rec, &sz) == ESP_OK && sz == sizeof(rec)) {
            if (!decode_nvs_record(&rec, config_out)) {
                ESP_LOGW(TAG, "Stored NVS config CRC/version invalid; using stock defaults");
            }
        }
        nvs_close(h);
    }
    return OWO_OK;
}

owo_storage_port_t storage_esp_drv_port(void (*mute_audio_cb)(void)) {
    s_ctx.mute_audio_cb = mute_audio_cb;
    owo_storage_port_t port = {
        .ctx = &s_ctx,
        .save_config = esp_save_config,
        .save_wifi_creds = esp_save_wifi_creds,
        .erase_nvs_user = esp_erase_nvs_user,
        .erase_wifi_creds = esp_erase_wifi_creds,
        .format_asset_fs = esp_format_asset_fs,
        .write_asset_chunk = esp_write_asset_chunk,
        .delete_asset = esp_delete_asset,
        .list_assets = esp_list_assets,
        .asset_exists = esp_asset_exists,
        .free_storage_kb = esp_free_storage_kb,
        .mute_audio_now = esp_mute_audio_now,
    };
    return port;
}

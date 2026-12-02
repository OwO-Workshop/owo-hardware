#include "storage_esp_drv.h"

#include <stddef.h>

#include "esp_log.h"
#include "esp_spiffs.h"
#include "esp_wifi.h"
#include "nvs.h"
#include "nvs_flash.h"

#include "owo_driver_core.h"
#include "storage_fs_core.h"

static const char *TAG = "storage_esp";

#define OWO_NVS_NAMESPACE       "owo_cfg"
#define OWO_NVS_WIFI_NAMESPACE  "owo_wifi"
#define OWO_NVS_ESP_WIFI_NS     "nvs.net80211"
#define OWO_NVS_KEY_RECORD      "v1_rec"
#define OWO_NVS_KEY_SSID        "ssid"
#define OWO_NVS_KEY_PASS        "pass"
#define OWO_ASSETS_MOUNT        "/assets"
#define OWO_ASSETS_PART         "assets"

typedef struct {
    void (*mute_audio_cb)(void);
} storage_ctx_t;

static storage_ctx_t s_ctx = {0};

owo_error_t storage_esp_drv_asset_path(
    const char *asset_id,
    owo_asset_kind_t kind,
    char *path_out,
    size_t path_cap) {
    return owo_storage_build_asset_path(OWO_ASSETS_MOUNT, asset_id, kind, path_out, path_cap);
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
    owo_storage_encode_nvs_record(config, &rec);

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
    return owo_storage_fs_write_chunk(
        OWO_ASSETS_MOUNT, asset_id, kind, offset, total_size, data, data_len, is_final);
}

static void esp_abort_asset_upload(void *ctx, const char *asset_id, owo_asset_kind_t kind) {
    (void)ctx;
    owo_storage_fs_abort_upload(OWO_ASSETS_MOUNT, asset_id, kind);
}

static owo_error_t esp_delete_asset(
    void *ctx,
    const char *asset_id,
    bool has_kind,
    owo_asset_kind_t kind) {
    (void)ctx;
    return owo_storage_fs_delete_asset(OWO_ASSETS_MOUNT, asset_id, has_kind, kind);
}

static owo_error_t esp_list_assets(
    void *ctx,
    owo_asset_meta_t *out_items,
    size_t max_items,
    size_t *out_count) {
    (void)ctx;
    return owo_storage_fs_list_assets(OWO_ASSETS_MOUNT, out_items, max_items, out_count);
}

static bool esp_asset_exists(void *ctx, const char *asset_id, owo_asset_kind_t kind) {
    (void)ctx;
    return owo_storage_fs_asset_exists(OWO_ASSETS_MOUNT, asset_id, kind);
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

    size_t swept = owo_storage_fs_cleanup_orphaned_tmps(OWO_ASSETS_MOUNT);
    if (swept > 0u) {
        ESP_LOGI(TAG, "Swept %zu orphaned .tmp upload file(s) from %s", swept, OWO_ASSETS_MOUNT);
    }

    owo_config_set_stock_defaults(config_out);
    nvs_handle_t h = 0;
    if (nvs_open(OWO_NVS_NAMESPACE, NVS_READONLY, &h) == ESP_OK) {
        owo_nvs_config_record_t rec;
        size_t sz = sizeof(rec);
        if (nvs_get_blob(h, OWO_NVS_KEY_RECORD, &rec, &sz) == ESP_OK && sz == sizeof(rec)) {
            if (!owo_storage_decode_nvs_record(&rec, config_out)) {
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
        .abort_asset_upload = esp_abort_asset_upload,
        .delete_asset = esp_delete_asset,
        .list_assets = esp_list_assets,
        .asset_exists = esp_asset_exists,
        .free_storage_kb = esp_free_storage_kb,
        .mute_audio_now = esp_mute_audio_now,
    };
    return port;
}

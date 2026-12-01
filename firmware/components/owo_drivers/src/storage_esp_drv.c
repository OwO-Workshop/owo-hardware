#include "storage_esp_drv.h"

#include <dirent.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "esp_log.h"
#include "esp_spiffs.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"

static const char *TAG = "storage_esp";

#define OWO_NVS_NAMESPACE "owo_cfg"
#define OWO_NVS_KEY_BLOB  "v1_blob"
#define OWO_ASSETS_MOUNT  "/assets"
#define OWO_ASSETS_PART   "assets"

typedef struct {
    void (*mute_audio_cb)(void);
} storage_ctx_t;

static storage_ctx_t s_ctx = {0};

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

static owo_error_t esp_save_config(void *ctx, const owo_device_config_t *config) {
    (void)ctx;
    nvs_handle_t h = 0;
    if (nvs_open(OWO_NVS_NAMESPACE, NVS_READWRITE, &h) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    esp_err_t err = nvs_set_blob(h, OWO_NVS_KEY_BLOB, config, sizeof(*config));
    if (err == ESP_OK) {
        err = nvs_commit(h);
    }
    nvs_close(h);
    return (err == ESP_OK) ? OWO_OK : OWO_ERR_STORAGE;
}

static owo_error_t esp_erase_nvs_user(void *ctx) {
    (void)ctx;
    nvs_handle_t h = 0;
    if (nvs_open(OWO_NVS_NAMESPACE, NVS_READWRITE, &h) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    esp_err_t err = nvs_erase_all(h);
    if (err == ESP_OK) {
        err = nvs_commit(h);
    }
    nvs_close(h);
    return (err == ESP_OK) ? OWO_OK : OWO_ERR_STORAGE;
}

static owo_error_t esp_erase_wifi_creds(void *ctx) {
    (void)ctx;
    /* Clear persisted Wi-Fi NVS namespace cleanly; radio remains OFF by default (ADR-0004). */
    esp_err_t err = esp_wifi_restore();
    if (err != ESP_OK && err != ESP_ERR_WIFI_NOT_INIT) {
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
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
    (void)is_final;
    char path[96];
    owo_error_t err = storage_esp_drv_asset_path(asset_id, kind, path, sizeof(path));
    if (err != OWO_OK) {
        return err;
    }
    const char *mode = (offset == 0u) ? "wb" : "r+b";
    FILE *fp = fopen(path, mode);
    if (fp == NULL) {
        return OWO_ERR_STORAGE;
    }
    if (offset > 0u && fseek(fp, (long)offset, SEEK_SET) != 0) {
        fclose(fp);
        return OWO_ERR_STORAGE;
    }
    size_t written = fwrite(data, 1u, data_len, fp);
    fclose(fp);
    return (written == data_len) ? OWO_OK : OWO_ERR_STORAGE;
}

static owo_error_t esp_delete_asset(void *ctx, const char *asset_id) {
    (void)ctx;
    char path[96];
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
        char full[128];
        snprintf(full, sizeof(full), "%s/%s", OWO_ASSETS_MOUNT, ent->d_name);
        struct stat st;
        uint32_t sz = (stat(full, &st) == 0) ? (uint32_t)st.st_size : 0u;

        owo_asset_meta_t *item = &out_items[*out_count];
        memcpy(item->asset_id, ent->d_name, id_len);
        item->asset_id[id_len] = '\0';
        item->kind = kind;
        item->size_bytes = sz;
        (*out_count)++;
    }
    closedir(dir);
    return OWO_OK;
}

static bool esp_asset_exists(void *ctx, const char *asset_id, owo_asset_kind_t kind) {
    (void)ctx;
    char path[96];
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

static void reboot_task(void *arg) {
    (void)arg;
    /* Allow clean ACK packet flush over USB CDC before resetting. */
    vTaskDelay(pdMS_TO_TICKS(50));
    esp_restart();
}

static void esp_schedule_reboot(void *ctx) {
    (void)ctx;
    (void)xTaskCreate(reboot_task, "owo_reboot", 2048, NULL, 5, NULL);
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
        owo_device_config_t loaded;
        size_t sz = sizeof(loaded);
        if (nvs_get_blob(h, OWO_NVS_KEY_BLOB, &loaded, &sz) == ESP_OK &&
            sz == sizeof(loaded) &&
            owo_config_validate(&loaded) == OWO_OK) {
            *config_out = loaded;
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
        .erase_nvs_user = esp_erase_nvs_user,
        .erase_wifi_creds = esp_erase_wifi_creds,
        .format_asset_fs = esp_format_asset_fs,
        .write_asset_chunk = esp_write_asset_chunk,
        .delete_asset = esp_delete_asset,
        .list_assets = esp_list_assets,
        .asset_exists = esp_asset_exists,
        .free_storage_kb = esp_free_storage_kb,
        .mute_audio_now = esp_mute_audio_now,
        .schedule_reboot = esp_schedule_reboot,
    };
    return port;
}

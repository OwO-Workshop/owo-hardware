#ifndef STORAGE_ESP_DRV_H
#define STORAGE_ESP_DRV_H

#include "owo_error.h"
#include "owo_state.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Initializes NVS + assets filesystem partition and loads persisted config (or seeds stock defaults). */
owo_error_t storage_esp_drv_init(owo_device_config_t *config_out);

/** Populates an `owo_storage_port_t` backed by ESP-IDF NVS, Wi-Fi erase, SPIFFS/LittleFS, and esp_restart. */
owo_storage_port_t storage_esp_drv_port(void (*mute_audio_cb)(void));

/** Resolves the mounted filesystem path for an uploaded asset ID. */
owo_error_t storage_esp_drv_asset_path(
    const char *asset_id,
    owo_asset_kind_t kind,
    char *path_out,
    size_t path_cap);

#ifdef __cplusplus
}
#endif

#endif /* STORAGE_ESP_DRV_H */

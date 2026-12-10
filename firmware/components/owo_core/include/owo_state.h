#ifndef OWO_STATE_H
#define OWO_STATE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_audio_dsp.h"
#include "owo_display_core.h"
#include "owo_error.h"
#include "owo_rgb_budget.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Exact confirmation string required for system.factory_wipe (docs/PROTOCOL.md §5.8). */
#define OWO_FACTORY_WIPE_CONFIRM_TOKEN "FACTORY_WIPE"

/** Exact confirmation string required for system.bootloader (espflash recovery mode). */
#define OWO_BOOTLOADER_CONFIRM_TOKEN "ESPFLASH"

/** Default AMOLED brightness (MIPI DCS 0x51, 0..255). */
#define OWO_DISPLAY_BRIGHTNESS_DEFAULT 200u

/** Default Ambient RGB brightness percent (0..100). */
#define OWO_RGB_BRIGHTNESS_DEFAULT 65u

/** Default Ambient RGB animation speed percent (0..100). */
#define OWO_RGB_SPEED_DEFAULT 50u

/** Maximum user assets tracked in asset listings. */
#define OWO_ASSET_MAX_LIST 16u

/** Optional Wi-Fi credential bounds (IEEE 802.11). */
#define OWO_WIFI_SSID_MAX 32u
#define OWO_WIFI_PASSWORD_MAX 64u

typedef enum {
    OWO_ASSET_KIND_AVATAR = 0,
    OWO_ASSET_KIND_FOLEY_WAV = 1,
} owo_asset_kind_t;

typedef struct {
    char asset_id[OWO_ASSET_ID_MAX + 1u];
    owo_asset_kind_t kind;
    uint32_t size_bytes;
} owo_asset_meta_t;

/** Persisted user configuration stored in NVS (Wi-Fi password is never held here). */
typedef struct {
    uint8_t amoled_brightness; /* 0..255 */
    uint8_t audio_volume;      /* 0..100 */
    bool audio_muted;
    owo_rgb_config_t rgb;
    owo_avatar_state_t default_avatar;
    bool wifi_enabled;
    bool wifi_configured;
} owo_device_config_t;

/**
 * Storage & system seam injected into owo_state (PROG-035, PROG-039).
 * Implemented by storage_esp_drv on target and in-memory sim adapters in host tests.
 */
typedef struct {
    void *ctx;
    owo_error_t (*save_config)(void *ctx, const owo_device_config_t *config);
    owo_error_t (*save_wifi_creds)(void *ctx, const char *ssid, const char *password);
    owo_error_t (*erase_nvs_user)(void *ctx);
    owo_error_t (*erase_wifi_creds)(void *ctx);
    owo_error_t (*format_asset_fs)(void *ctx);
    owo_error_t (*write_asset_chunk)(
        void *ctx,
        const char *asset_id,
        owo_asset_kind_t kind,
        uint32_t offset,
        uint32_t total_size,
        const uint8_t *data,
        size_t data_len,
        bool is_final);
    void (*abort_asset_upload)(void *ctx, const char *asset_id, owo_asset_kind_t kind);
    owo_error_t (*delete_asset)(
        void *ctx,
        const char *asset_id,
        bool has_kind,
        owo_asset_kind_t kind);
    owo_error_t (*list_assets)(
        void *ctx,
        owo_asset_meta_t *out_items,
        size_t max_items,
        size_t *out_count);
    bool (*asset_exists)(void *ctx, const char *asset_id, owo_asset_kind_t kind);
    uint32_t (*free_storage_kb)(void *ctx);
    /** Stops and mutes audio synchronously; returns false if playback worker timed out. */
    bool (*mute_audio_now)(void *ctx);
} owo_storage_port_t;

/** Populates stock gift-ready defaults (wifi off, idle avatar, 70% audio, 180 mA RGB cap). */
void owo_config_set_stock_defaults(owo_device_config_t *config);

/** Validates all fields in `config`; returns OWO_ERR_INVALID_ARG if any field is out of range. */
owo_error_t owo_config_validate(const owo_device_config_t *config);

/** Returns true iff `clip_id` is one of the 6 built-in stock Foley clips. */
bool owo_foley_is_builtin_clip(const char *clip_id);

/** Returns the read-only table of all built-in stock Foley clip IDs and its length. */
const char *const *owo_foley_builtin_clips(size_t *count_out);

/**
 * Executes the checked 1-click Factory Wipe storage purge sequence:
 * 1) Verifies exact confirmation token ("FACTORY_WIPE") BEFORE any mutation (PROG-064).
 * 2) Immediately mutes audio via `storage->mute_audio_now`.
 * 3) Erases NVS user config, Wi-Fi creds, and asset filesystem partition.
 * 4) Restores stock gift-ready defaults into `*config` and persists defaults.
 * On failure, writes the failing step name to `*failed_step_out` (if non-NULL).
 * Note: actual device reboot is executed by app_main AFTER flushing the Wire Protocol ACK.
 */
owo_error_t owo_factory_wipe_execute(
    const char *confirm_token,
    owo_device_config_t *config,
    const owo_storage_port_t *storage,
    const char **failed_step_out);

#ifdef __cplusplus
}
#endif

#endif /* OWO_STATE_H */

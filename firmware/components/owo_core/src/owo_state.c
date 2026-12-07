#include "owo_state.h"

#include <string.h>

static const char *const k_builtin_foley_clips[] = {
    "click_confirm",
    "chime_soft",
    "pulse_think",
    "ding_happy",
    "tone_alert",
    "whoosh_sleep",
};

void owo_config_set_stock_defaults(owo_device_config_t *config) {
    if (config == NULL) {
        return;
    }
    memset(config, 0, sizeof(*config));
    config->amoled_brightness = OWO_DISPLAY_BRIGHTNESS_DEFAULT;
    config->audio_volume = OWO_AUDIO_VOLUME_DEFAULT;
    config->audio_muted = false;
    config->rgb.mode = OWO_RGB_MODE_FOLLOW_AVATAR;
    config->rgb.color = owo_avatar_accent_color(OWO_AVATAR_IDLE);
    config->rgb.brightness_percent = OWO_RGB_BRIGHTNESS_DEFAULT;
    config->rgb.speed_percent = OWO_RGB_SPEED_DEFAULT;
    config->rgb.cap_ma = OWO_RGB_DEFAULT_CAP_MA;
    config->default_avatar = OWO_AVATAR_IDLE;
    config->wifi_enabled = false;
    config->wifi_configured = false;
}

owo_error_t owo_config_validate(const owo_device_config_t *config) {
    if (config == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (config->audio_volume > OWO_AUDIO_VOLUME_MAX) {
        return OWO_ERR_INVALID_ARG;
    }
    if (config->rgb.brightness_percent > 100u || config->rgb.speed_percent > 100u) {
        return OWO_ERR_INVALID_ARG;
    }
    if (config->rgb.cap_ma < OWO_RGB_MIN_CAP_MA || config->rgb.cap_ma > OWO_RGB_HARD_MAX_CAP_MA) {
        return OWO_ERR_INVALID_ARG;
    }
    if ((unsigned)config->rgb.mode > (unsigned)OWO_RGB_MODE_OFF) {
        return OWO_ERR_INVALID_ARG;
    }
    if ((unsigned)config->default_avatar > (unsigned)OWO_AVATAR_SLEEPING) {
        return OWO_ERR_INVALID_ARG;
    }
    return OWO_OK;
}

bool owo_foley_is_builtin_clip(const char *clip_id) {
    if (clip_id == NULL) {
        return false;
    }
    const size_t count = sizeof(k_builtin_foley_clips) / sizeof(k_builtin_foley_clips[0]);
    for (size_t i = 0u; i < count; i++) {
        if (strcmp(clip_id, k_builtin_foley_clips[i]) == 0) {
            return true;
        }
    }
    return false;
}

const char *const *owo_foley_builtin_clips(size_t *count_out) {
    if (count_out != NULL) {
        *count_out = sizeof(k_builtin_foley_clips) / sizeof(k_builtin_foley_clips[0]);
    }
    return k_builtin_foley_clips;
}

owo_error_t owo_factory_wipe_execute(
    const char *confirm_token,
    owo_device_config_t *config,
    const owo_storage_port_t *storage,
    const char **failed_step_out) {
    if (failed_step_out != NULL) {
        *failed_step_out = NULL;
    }
    if (config == NULL || storage == NULL) {
        if (failed_step_out != NULL) *failed_step_out = "invalid_args";
        return OWO_ERR_INVALID_ARG;
    }
    if (confirm_token == NULL || strcmp(confirm_token, OWO_FACTORY_WIPE_CONFIRM_TOKEN) != 0) {
        if (failed_step_out != NULL) *failed_step_out = "confirm must equal FACTORY_WIPE";
        return OWO_ERR_CONFIRMATION_REQUIRED;
    }

    if (storage->mute_audio_now != NULL) {
        if (!storage->mute_audio_now(storage->ctx)) {
            if (failed_step_out != NULL) *failed_step_out = "mute_audio_now timed out";
            return OWO_ERR_STORAGE;
        }
    }

    if (storage->erase_nvs_user != NULL) {
        owo_error_t err = storage->erase_nvs_user(storage->ctx);
        if (err != OWO_OK) {
            if (failed_step_out != NULL) *failed_step_out = "erase_nvs_user failed";
            return err;
        }
    }
    if (storage->erase_wifi_creds != NULL) {
        owo_error_t err = storage->erase_wifi_creds(storage->ctx);
        if (err != OWO_OK) {
            if (failed_step_out != NULL) *failed_step_out = "erase_wifi_creds failed";
            return err;
        }
    }
    if (storage->format_asset_fs != NULL) {
        owo_error_t err = storage->format_asset_fs(storage->ctx);
        if (err != OWO_OK) {
            if (failed_step_out != NULL) *failed_step_out = "format_asset_fs failed";
            return err;
        }
    }

    owo_device_config_t stock;
    owo_config_set_stock_defaults(&stock);
    if (storage->save_config != NULL) {
        owo_error_t err = storage->save_config(storage->ctx, &stock);
        if (err != OWO_OK) {
            if (failed_step_out != NULL) *failed_step_out = "seed_stock_defaults failed";
            return err;
        }
    }

    *config = stock;
    return OWO_OK;
}

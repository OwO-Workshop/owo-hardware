#include "max98357_i2s_drv.h"

#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "esp_err.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

#include "max98357_audio_core.h"
#include "owo_gpio_util.h"
#include "owo_pins.h"
#include "storage_esp_drv.h"

static const char *TAG = "max98357_i2s";

#define OWO_I2S_WRITE_TMO_MS   200u
#define OWO_AUDIO_TASK_STACK   6144u
#define OWO_AUDIO_TASK_PRIO    4u

static i2s_chan_handle_t s_tx_chan = NULL;
static SemaphoreHandle_t s_state_mutex = NULL;
static SemaphoreHandle_t s_wake_sem = NULL;
static SemaphoreHandle_t s_idle_sem = NULL;
static owo_audio_ctrl_t s_ctrl;

static void esp_sync_power_gpios(void *ctx, const owo_audio_sequencer_t *sequencer) {
    (void)ctx;
    if (sequencer == NULL) {
        return;
    }
    if (OWO_PIN_AUDIO_PWR_EN != OWO_PIN_NC) {
        if (gpio_set_level((gpio_num_t)OWO_PIN_AUDIO_PWR_EN, sequencer->rail_en_gpio_high ? 1 : 0) != ESP_OK) {
            ESP_LOGW(TAG, "Failed to update AUDIO_PWR_EN GPIO");
        }
    }
    if (OWO_PIN_AUDIO_SD_MODE != OWO_PIN_NC) {
        if (gpio_set_level((gpio_num_t)OWO_PIN_AUDIO_SD_MODE, sequencer->sd_mode_gpio_high ? 1 : 0) != ESP_OK) {
            ESP_LOGW(TAG, "Failed to update AUDIO_SD_MODE GPIO");
        }
    }
}

static void esp_mutex_lock(void *ctx) {
    (void)ctx;
    if (s_state_mutex != NULL) {
        (void)xSemaphoreTake(s_state_mutex, portMAX_DELAY);
    }
}

static void esp_mutex_unlock(void *ctx) {
    (void)ctx;
    if (s_state_mutex != NULL) {
        (void)xSemaphoreGive(s_state_mutex);
    }
}

static void esp_wake_give(void *ctx) {
    (void)ctx;
    if (s_wake_sem != NULL) {
        (void)xSemaphoreGive(s_wake_sem);
    }
}

static void esp_idle_give(void *ctx) {
    (void)ctx;
    if (s_idle_sem != NULL) {
        (void)xSemaphoreGive(s_idle_sem);
    }
}

static bool esp_idle_take_timeout(void *ctx, uint32_t timeout_ms) {
    (void)ctx;
    if (s_idle_sem == NULL) {
        return false;
    }
    return xSemaphoreTake(s_idle_sem, pdMS_TO_TICKS(timeout_ms)) == pdTRUE;
}

static owo_error_t esp_i2s_reconfig_clock(void *ctx, uint32_t target_rate_hz) {
    (void)ctx;
    if (s_tx_chan == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    i2s_std_clk_config_t clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(target_rate_hz);
    if (i2s_channel_reconfig_std_clock(s_tx_chan, &clk_cfg) != ESP_OK) {
        ESP_LOGE(TAG, "Failed to reconfigure I2S clock to %u Hz", (unsigned)target_rate_hz);
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

static owo_error_t esp_i2s_enable(void *ctx) {
    (void)ctx;
    if (s_tx_chan == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    return (i2s_channel_enable(s_tx_chan) == ESP_OK) ? OWO_OK : OWO_ERR_STORAGE;
}

static owo_error_t esp_i2s_write(void *ctx, const int16_t *pcm, size_t sample_count) {
    (void)ctx;
    if (s_tx_chan == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    size_t expected_bytes = sample_count * sizeof(int16_t);
    size_t written = 0u;
    /* ESP-IDF v5 i2s_channel_write() takes timeout in milliseconds directly. */
    esp_err_t err = i2s_channel_write(
        s_tx_chan, pcm, expected_bytes, &written, OWO_I2S_WRITE_TMO_MS);
    return (err == ESP_OK && written == expected_bytes) ? OWO_OK : OWO_ERR_STORAGE;
}

static void esp_i2s_disable(void *ctx) {
    (void)ctx;
    if (s_tx_chan != NULL) {
        esp_err_t derr = i2s_channel_disable(s_tx_chan);
        if (derr != ESP_OK && derr != ESP_ERR_INVALID_STATE) {
            ESP_LOGW(TAG, "i2s_channel_disable warning: %s", esp_err_to_name(derr));
        }
    }
}

static void esp_log_warn_cb(void *ctx, const char *msg) {
    (void)ctx;
    ESP_LOGW(TAG, "%s", msg);
}

static void cleanup_init_resources(void) {
    owo_audio_ctrl_reset(&s_ctrl);
    if (s_state_mutex != NULL) {
        vSemaphoreDelete(s_state_mutex);
        s_state_mutex = NULL;
    }
    if (s_wake_sem != NULL) {
        vSemaphoreDelete(s_wake_sem);
        s_wake_sem = NULL;
    }
    if (s_idle_sem != NULL) {
        vSemaphoreDelete(s_idle_sem);
        s_idle_sem = NULL;
    }
    if (s_tx_chan != NULL) {
        (void)i2s_del_channel(s_tx_chan);
        s_tx_chan = NULL;
    }
}

static void audio_playback_task(void *arg) {
    (void)arg;
    while (true) {
        if (s_wake_sem != NULL && xSemaphoreTake(s_wake_sem, portMAX_DELAY) == pdTRUE) {
            owo_audio_ctrl_process_pending(&s_ctrl);
        }
    }
}

owo_error_t max98357_i2s_init(owo_audio_sequencer_t *shared_sequencer) {
    if (shared_sequencer == NULL) {
        return OWO_ERR_INVALID_ARG;
    }

    if (owo_gpio_init_output_low(OWO_PIN_AUDIO_PWR_EN) != OWO_OK ||
        owo_gpio_init_output_low(OWO_PIN_AUDIO_SD_MODE) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }

    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    if (i2s_new_channel(&chan_cfg, &s_tx_chan, NULL) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }

    i2s_std_config_t std_cfg = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = (gpio_num_t)OWO_PIN_AUDIO_BCLK,
            .ws = (gpio_num_t)OWO_PIN_AUDIO_LRCLK,
            .dout = (gpio_num_t)OWO_PIN_AUDIO_DIN,
            .din = I2S_GPIO_UNUSED,
        },
    };
    if (i2s_channel_init_std_mode(s_tx_chan, &std_cfg) != ESP_OK) {
        cleanup_init_resources();
        return OWO_ERR_STORAGE;
    }

    s_state_mutex = xSemaphoreCreateMutex();
    s_wake_sem = xSemaphoreCreateBinary();
    s_idle_sem = xSemaphoreCreateBinary();
    if (s_state_mutex == NULL || s_wake_sem == NULL || s_idle_sem == NULL) {
        cleanup_init_resources();
        return OWO_ERR_OVERFLOW;
    }

    owo_audio_driver_ops_t ops = {
        .ctx = NULL,
        .mutex_lock = esp_mutex_lock,
        .mutex_unlock = esp_mutex_unlock,
        .wake_give = esp_wake_give,
        .idle_give = esp_idle_give,
        .idle_take_timeout = esp_idle_take_timeout,
        .sync_power_gpios = esp_sync_power_gpios,
        .i2s_reconfig_clock = esp_i2s_reconfig_clock,
        .i2s_enable = esp_i2s_enable,
        .i2s_write = esp_i2s_write,
        .i2s_disable = esp_i2s_disable,
        .log_warn = esp_log_warn_cb,
    };
    owo_error_t ctrl_err = owo_audio_ctrl_init(&s_ctrl, shared_sequencer, OWO_ASSETS_MOUNT, &ops);
    if (ctrl_err != OWO_OK) {
        cleanup_init_resources();
        return ctrl_err;
    }

    if (xTaskCreate(audio_playback_task, "owo_audio", OWO_AUDIO_TASK_STACK, NULL, OWO_AUDIO_TASK_PRIO, NULL) != pdPASS) {
        cleanup_init_resources();
        return OWO_ERR_OVERFLOW;
    }

    ESP_LOGI(TAG, "MAX98357A mutex-guarded I2S ready (300 Hz HPF, 6 dB HW strap, %u B WAV hdr)",
             (unsigned)OWO_AUDIO_WAV_HEADER_MAX_BYTES);
    return OWO_OK;
}

owo_error_t max98357_i2s_on_usb_enumerated(uint32_t now_ms) {
    return owo_audio_ctrl_on_usb_enumerated(&s_ctrl, now_ms);
}

owo_error_t max98357_i2s_tick(uint32_t now_ms) {
    return owo_audio_ctrl_tick(&s_ctrl, now_ms);
}

bool max98357_i2s_is_rail_ready(void) {
    return owo_audio_ctrl_is_rail_ready(&s_ctrl);
}

owo_error_t max98357_i2s_play_clip(const char *clip_id, uint8_t volume_percent) {
    return owo_audio_ctrl_play_clip(&s_ctrl, clip_id, volume_percent);
}

bool max98357_i2s_stop(void) {
    bool stopped = owo_audio_ctrl_stop_sync(&s_ctrl, OWO_AUDIO_STOP_WAIT_MAX_MS);
    if (!stopped) {
        ESP_LOGE(TAG, "Audio playback task did not reach idle within %u ms", (unsigned)OWO_AUDIO_STOP_WAIT_MAX_MS);
    }
    return stopped;
}

bool max98357_i2s_is_active(void) {
    return owo_audio_ctrl_is_active(&s_ctrl);
}

#include "max98357_i2s_drv.h"

#include <math.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"

#include "owo_display_core.h"
#include "owo_gpio_util.h"
#include "owo_pins.h"
#include "owo_state.h"
#include "storage_esp_drv.h"

static const char *TAG = "max98357_i2s";

#define OWO_PI_F               3.14159265358979323846f
#define OWO_I2S_CHUNK_SAMPLES  256u
#define OWO_I2S_WRITE_TMO_MS   200u
#define OWO_BUILTIN_TONE_MS    120u
#define OWO_WAV_HDR_READ_BYTES 128u
#define OWO_AUDIO_TASK_STACK   4096u
#define OWO_AUDIO_TASK_PRIO    4u

typedef struct {
    char clip_id[OWO_ASSET_ID_MAX + 1u];
    uint8_t volume_percent;
} audio_play_req_t;

static i2s_chan_handle_t s_tx_chan = NULL;
static owo_audio_sequencer_t *s_seq = NULL;
static owo_biquad_hpf_t s_hpf;
static uint32_t s_active_rate_hz = OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ;
static QueueHandle_t s_play_queue = NULL;
static volatile bool s_playing = false;
static volatile bool s_abort_req = false;

void max98357_i2s_sync_power_gpios(const owo_audio_sequencer_t *sequencer) {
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

static owo_error_t ensure_sample_rate(uint32_t target_rate_hz) {
    if (s_tx_chan == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (target_rate_hz != s_active_rate_hz) {
        i2s_std_clk_config_t clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(target_rate_hz);
        if (i2s_channel_reconfig_std_clock(s_tx_chan, &clk_cfg) != ESP_OK) {
            ESP_LOGE(TAG, "Failed to reconfigure I2S clock to %u Hz", (unsigned)target_rate_hz);
            return OWO_ERR_STORAGE;
        }
        s_active_rate_hz = target_rate_hz;
    }
    /* Always re-initialize 300 Hz HPF for the active sample rate (protects CES-693118 F0=300Hz). */
    return owo_biquad_hpf_init(&s_hpf, target_rate_hz, OWO_AUDIO_HPF_CUTOFF_HZ);
}

static float builtin_clip_freq_hz(const char *clip_id) {
    if (strcmp(clip_id, "click_confirm") == 0) return 920.0f;
    if (strcmp(clip_id, "chime_soft") == 0) return 660.0f;
    if (strcmp(clip_id, "pulse_think") == 0) return 520.0f;
    if (strcmp(clip_id, "ding_happy") == 0) return 880.0f;
    if (strcmp(clip_id, "tone_alert") == 0) return 740.0f;
    return 440.0f;
}

static void finish_playback(void) {
    s_playing = false;
    if (s_seq != NULL) {
        (void)owo_audio_sequencer_end_playback(s_seq);
        max98357_i2s_sync_power_gpios(s_seq);
    }
    if (s_tx_chan != NULL) {
        esp_err_t derr = i2s_channel_disable(s_tx_chan);
        if (derr != ESP_OK && derr != ESP_ERR_INVALID_STATE) {
            ESP_LOGW(TAG, "i2s_channel_disable warning: %s", esp_err_to_name(derr));
        }
    }
}

static void execute_play_request(const audio_play_req_t *req) {
    if (s_seq == NULL || s_tx_chan == NULL || req == NULL) {
        return;
    }
    s_abort_req = false;
    int16_t pcm[OWO_I2S_CHUNK_SAMPLES];
    size_t written = 0u;

    if (owo_foley_is_builtin_clip(req->clip_id)) {
        if (ensure_sample_rate(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ) != OWO_OK) {
            return;
        }
        if (owo_audio_sequencer_begin_playback(s_seq) != OWO_OK) {
            return;
        }
        if (i2s_channel_enable(s_tx_chan) != ESP_OK) {
            finish_playback();
            return;
        }
        max98357_i2s_sync_power_gpios(s_seq);
        s_playing = true;

        float freq_hz = builtin_clip_freq_hz(req->clip_id);
        size_t total_samples = (OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ * OWO_BUILTIN_TONE_MS) / 1000u;
        size_t produced = 0u;
        while (produced < total_samples && !s_abort_req) {
            size_t n = total_samples - produced;
            if (n > OWO_I2S_CHUNK_SAMPLES) n = OWO_I2S_CHUNK_SAMPLES;
            for (size_t i = 0u; i < n; i++) {
                float t = (float)(produced + i) / (float)OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ;
                float env = expf(-18.0f * t);
                pcm[i] = (int16_t)(24000.0f * env * sinf(2.0f * OWO_PI_F * freq_hz * t));
            }
            if (owo_audio_process_pcm16_block(&s_hpf, pcm, n, req->volume_percent, false) != OWO_OK) {
                break;
            }
            if (i2s_channel_write(s_tx_chan, pcm, n * sizeof(int16_t), &written, pdMS_TO_TICKS(OWO_I2S_WRITE_TMO_MS)) != ESP_OK) {
                ESP_LOGW(TAG, "I2S write error during builtin clip");
                break;
            }
            produced += n;
        }
        finish_playback();
        return;
    }

    char path[96];
    if (storage_esp_drv_asset_path(req->clip_id, OWO_ASSET_KIND_FOLEY_WAV, path, sizeof(path)) != OWO_OK) {
        return;
    }
    struct stat st;
    if (stat(path, &st) != 0 || st.st_size < 44) {
        ESP_LOGW(TAG, "Uploaded WAV missing or too small: %s", path);
        return;
    }
    FILE *fp = fopen(path, "rb");
    if (fp == NULL) {
        return;
    }

    uint8_t hdr_buf[OWO_WAV_HDR_READ_BYTES];
    size_t hdr_read = fread(hdr_buf, 1u, sizeof(hdr_buf), fp);
    owo_wav_info_t info;
    if (owo_wav_parse_header(hdr_buf, hdr_read, (size_t)st.st_size, &info) != OWO_OK ||
        fseek(fp, (long)info.pcm_data_offset, SEEK_SET) != 0 ||
        ensure_sample_rate(info.sample_rate_hz) != OWO_OK ||
        owo_audio_sequencer_begin_playback(s_seq) != OWO_OK) {
        fclose(fp);
        return;
    }

    if (i2s_channel_enable(s_tx_chan) != ESP_OK) {
        fclose(fp);
        finish_playback();
        return;
    }
    max98357_i2s_sync_power_gpios(s_seq);
    s_playing = true;

    /* Bound PCM reads strictly to info.pcm_data_bytes so trailing WAV chunks are never played. */
    size_t bytes_left = (size_t)info.pcm_data_bytes;
    while (bytes_left >= 2u && !s_abort_req) {
        size_t max_samples = bytes_left / sizeof(int16_t);
        if (max_samples > OWO_I2S_CHUNK_SAMPLES) max_samples = OWO_I2S_CHUNK_SAMPLES;
        size_t read_n = fread(pcm, sizeof(int16_t), max_samples, fp);
        if (read_n == 0u) {
            break;
        }
        if (owo_audio_process_pcm16_block(&s_hpf, pcm, read_n, req->volume_percent, false) != OWO_OK) {
            break;
        }
        if (i2s_channel_write(s_tx_chan, pcm, read_n * sizeof(int16_t), &written, pdMS_TO_TICKS(OWO_I2S_WRITE_TMO_MS)) != ESP_OK) {
            ESP_LOGW(TAG, "I2S write error during WAV playback");
            break;
        }
        bytes_left -= read_n * sizeof(int16_t);
    }

    fclose(fp);
    finish_playback();
}

static void audio_playback_task(void *arg) {
    (void)arg;
    audio_play_req_t req;
    while (true) {
        if (xQueueReceive(s_play_queue, &req, portMAX_DELAY) == pdTRUE) {
            execute_play_request(&req);
        }
    }
}

owo_error_t max98357_i2s_init(owo_audio_sequencer_t *shared_sequencer) {
    if (shared_sequencer == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    s_seq = shared_sequencer;

    if (owo_gpio_init_output_low(OWO_PIN_AUDIO_PWR_EN) != OWO_OK ||
        owo_gpio_init_output_low(OWO_PIN_AUDIO_SD_MODE) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }

    owo_error_t hpf_err =
        owo_biquad_hpf_init(&s_hpf, OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, OWO_AUDIO_HPF_CUTOFF_HZ);
    if (hpf_err != OWO_OK) {
        return hpf_err;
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
        return OWO_ERR_STORAGE;
    }

    s_play_queue = xQueueCreate(1u, sizeof(audio_play_req_t));
    if (s_play_queue == NULL) {
        return OWO_ERR_OVERFLOW;
    }
    if (xTaskCreate(audio_playback_task, "owo_audio", OWO_AUDIO_TASK_STACK, NULL, OWO_AUDIO_TASK_PRIO, NULL) != pdPASS) {
        return OWO_ERR_OVERFLOW;
    }

    ESP_LOGI(TAG, "MAX98357A non-blocking I2S ready (300 Hz Butterworth HPF, 6 dB HW strap)");
    return OWO_OK;
}

owo_error_t max98357_i2s_play_clip(const char *clip_id, uint8_t volume_percent) {
    if (s_seq == NULL || s_play_queue == NULL || clip_id == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (!owo_audio_sequencer_is_ready(s_seq)) {
        return OWO_ERR_AUDIO_NOT_READY;
    }
    audio_play_req_t req;
    memset(&req, 0, sizeof(req));
    strncpy(req.clip_id, clip_id, OWO_ASSET_ID_MAX);
    req.volume_percent = volume_percent;

    /* Preempt any in-flight clip cleanly and enqueue the latest non-blocking request. */
    s_abort_req = true;
    (void)xQueueOverwrite(s_play_queue, &req);
    return OWO_OK;
}

void max98357_i2s_stop(void) {
    s_abort_req = true;
    if (s_play_queue != NULL) {
        (void)xQueueReset(s_play_queue);
    }
    if (!s_playing && s_seq != NULL) {
        (void)owo_audio_sequencer_end_playback(s_seq);
        max98357_i2s_sync_power_gpios(s_seq);
    }
}

bool max98357_i2s_is_active(void) {
    return s_playing;
}

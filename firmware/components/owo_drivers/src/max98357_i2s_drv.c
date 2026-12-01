#include "max98357_i2s_drv.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "esp_log.h"

#include "owo_pins.h"
#include "owo_state.h"
#include "storage_esp_drv.h"

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static const char *TAG = "max98357_i2s";

#define OWO_I2S_CHUNK_SAMPLES 256u
#define OWO_BUILTIN_TONE_MS   120u

static i2s_chan_handle_t s_tx_chan = NULL;
static owo_audio_sequencer_t *s_seq = NULL;
static owo_biquad_hpf_t s_hpf;
static volatile bool s_playing = false;

static void configure_pin_low(int8_t pin) {
    if (pin == OWO_PIN_NC) {
        return;
    }
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << (uint32_t)pin,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    (void)gpio_config(&io);
    (void)gpio_set_level((gpio_num_t)pin, 0);
}

void max98357_i2s_sync_power_gpios(const owo_audio_sequencer_t *sequencer) {
    if (sequencer == NULL) {
        return;
    }
    if (OWO_PIN_AUDIO_PWR_EN != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_AUDIO_PWR_EN, sequencer->rail_en_gpio_high ? 1 : 0);
    }
    if (OWO_PIN_AUDIO_SD_MODE != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_AUDIO_SD_MODE, sequencer->sd_mode_gpio_high ? 1 : 0);
    }
}

owo_error_t max98357_i2s_init(owo_audio_sequencer_t *shared_sequencer) {
    if (shared_sequencer == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    s_seq = shared_sequencer;

    /* Boot safely with 3rd TPS2553DBVR soft-start LOW and MAX98357A SD_MODE LOW (0.6 uA). */
    configure_pin_low(OWO_PIN_AUDIO_PWR_EN);
    configure_pin_low(OWO_PIN_AUDIO_SD_MODE);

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
    ESP_LOGI(TAG, "MAX98357A I2S ready (300 Hz Butterworth HPF, 6 dB HW strap)");
    return OWO_OK;
}

static float builtin_clip_freq_hz(const char *clip_id) {
    if (strcmp(clip_id, "click_confirm") == 0) return 920.0f;
    if (strcmp(clip_id, "chime_soft") == 0) return 660.0f;
    if (strcmp(clip_id, "pulse_think") == 0) return 520.0f;
    if (strcmp(clip_id, "ding_happy") == 0) return 880.0f;
    if (strcmp(clip_id, "tone_alert") == 0) return 740.0f;
    return 440.0f;
}

owo_error_t max98357_i2s_play_clip(const char *clip_id, uint8_t volume_percent) {
    if (s_seq == NULL || s_tx_chan == NULL || clip_id == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    owo_error_t err = owo_audio_sequencer_begin_playback(s_seq);
    if (err != OWO_OK) {
        return err;
    }
    if (i2s_channel_enable(s_tx_chan) != ESP_OK) {
        (void)owo_audio_sequencer_end_playback(s_seq);
        max98357_i2s_sync_power_gpios(s_seq);
        return OWO_ERR_AUDIO_NOT_READY;
    }
    max98357_i2s_sync_power_gpios(s_seq);
    owo_biquad_hpf_reset(&s_hpf);
    s_playing = true;

    int16_t pcm[OWO_I2S_CHUNK_SAMPLES];
    size_t written = 0u;

    if (owo_foley_is_builtin_clip(clip_id)) {
        float freq_hz = builtin_clip_freq_hz(clip_id);
        size_t total_samples = (OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ * OWO_BUILTIN_TONE_MS) / 1000u;
        size_t produced = 0u;
        while (produced < total_samples && s_playing) {
            size_t n = total_samples - produced;
            if (n > OWO_I2S_CHUNK_SAMPLES) {
                n = OWO_I2S_CHUNK_SAMPLES;
            }
            for (size_t i = 0u; i < n; i++) {
                float t = (float)(produced + i) / (float)OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ;
                float env = expf(-18.0f * t);
                pcm[i] = (int16_t)(24000.0f * env * sinf(2.0f * (float)M_PI * freq_hz * t));
            }
            (void)owo_audio_process_pcm16_block(&s_hpf, pcm, n, volume_percent, false);
            (void)i2s_channel_write(s_tx_chan, pcm, n * sizeof(int16_t), &written, 200);
            produced += n;
        }
    } else {
        char path[96];
        err = storage_esp_drv_asset_path(clip_id, OWO_ASSET_KIND_FOLEY_WAV, path, sizeof(path));
        if (err == OWO_OK) {
            FILE *fp = fopen(path, "rb");
            if (fp == NULL) {
                err = OWO_ERR_NOT_FOUND;
            } else {
                uint8_t hdr_buf[128];
                size_t hdr_read = fread(hdr_buf, 1u, sizeof(hdr_buf), fp);
                owo_wav_info_t info;
                if (hdr_read >= 44u && owo_wav_parse_header(hdr_buf, hdr_read, &info) == OWO_OK) {
                    (void)fseek(fp, (long)info.pcm_data_offset, SEEK_SET);
                    (void)owo_biquad_hpf_init(&s_hpf, info.sample_rate_hz, OWO_AUDIO_HPF_CUTOFF_HZ);
                    size_t read_n = 0u;
                    while (s_playing && (read_n = fread(pcm, sizeof(int16_t), OWO_I2S_CHUNK_SAMPLES, fp)) > 0u) {
                        (void)owo_audio_process_pcm16_block(&s_hpf, pcm, read_n, volume_percent, false);
                        (void)i2s_channel_write(s_tx_chan, pcm, read_n * sizeof(int16_t), &written, 200);
                    }
                } else {
                    err = OWO_ERR_UNSUPPORTED_FORMAT;
                }
                fclose(fp);
            }
        }
    }

    max98357_i2s_stop();
    return err;
}

void max98357_i2s_stop(void) {
    s_playing = false;
    if (s_seq != NULL) {
        (void)owo_audio_sequencer_end_playback(s_seq);
        max98357_i2s_sync_power_gpios(s_seq);
    }
    if (s_tx_chan != NULL) {
        (void)i2s_channel_disable(s_tx_chan);
    }
}

bool max98357_i2s_is_active(void) {
    return s_playing;
}

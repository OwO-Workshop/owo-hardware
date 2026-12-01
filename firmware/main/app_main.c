#include <stdbool.h>
#include <stdint.h>

#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "max98357_i2s_drv.h"
#include "owo_pins.h"
#include "owo_protocol.h"
#include "rm690b0_qspi_drv.h"
#include "sk6812_rmt_drv.h"
#include "storage_esp_drv.h"
#include "usb_cdc_drv.h"

static const char *TAG = "owo_main";

static owo_protocol_engine_t s_engine;

static uint32_t rt_now_ms(void *ctx) {
    (void)ctx;
    return (uint32_t)(esp_timer_get_time() / 1000LL);
}

static bool rt_read_pad_docked(void *ctx) {
    (void)ctx;
    if (OWO_PIN_DOCK_DET_N == OWO_PIN_NC) {
        return false;
    }
    /* DRV5032FADBZR is active-LOW when OwO Pad magnet is docked. */
    return gpio_get_level((gpio_num_t)OWO_PIN_DOCK_DET_N) == 0;
}

static bool rt_is_audio_active(void *ctx) {
    (void)ctx;
    return max98357_i2s_is_active();
}

static owo_error_t rt_play_foley(void *ctx, const char *clip_id, uint8_t effective_volume) {
    (void)ctx;
    return max98357_i2s_play_clip(clip_id, effective_volume);
}

static void rt_stop_foley(void *ctx) {
    (void)ctx;
    max98357_i2s_stop();
}

static owo_error_t rt_push_pixels(
    void *ctx,
    const owo_pixel_push_header_t *header,
    const owo_rm690b0_window_t *window,
    const uint8_t *pixel_data,
    size_t pixel_len) {
    (void)ctx;
    return rm690b0_qspi_push_window(header, window, pixel_data, pixel_len);
}

static void rt_apply_brightness(void *ctx, uint8_t brightness) {
    (void)ctx;
    (void)rm690b0_qspi_set_brightness(brightness);
}

static void rt_apply_rgb(void *ctx, const owo_rgb_frame_t *frame) {
    (void)ctx;
    (void)sk6812_rmt_write_frame(frame, s_engine.config.rgb.cap_ma);
}

static void init_dock_sense_gpio(void) {
    if (OWO_PIN_DOCK_DET_N == OWO_PIN_NC) {
        return;
    }
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << (uint32_t)OWO_PIN_DOCK_DET_N,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    (void)gpio_config(&io);
}

void app_main(void) {
    ESP_LOGI(TAG, "OwO Terminal %s (%s) booting", OWO_FIRMWARE_VERSION_STR, OWO_BOARD_NAME);

    owo_board_pins_t active_pins = owo_board_pins_active();
    if (!owo_board_pins_validate(&active_pins)) {
        ESP_LOGE(TAG, "Board pinout safety check failed");
        return;
    }

    init_dock_sense_gpio();

    owo_device_config_t loaded_cfg;
    if (storage_esp_drv_init(&loaded_cfg) != OWO_OK) {
        ESP_LOGE(TAG, "Storage init failed; falling back to stock defaults");
        owo_config_set_stock_defaults(&loaded_cfg);
    }

    owo_storage_port_t storage_port = storage_esp_drv_port(max98357_i2s_stop);
    owo_runtime_port_t runtime_port = {
        .ctx = NULL,
        .play_foley = rt_play_foley,
        .stop_foley = rt_stop_foley,
        .push_pixels = rt_push_pixels,
        .apply_amoled_brightness = rt_apply_brightness,
        .apply_rgb_frame = rt_apply_rgb,
        .read_pad_docked = rt_read_pad_docked,
        .is_audio_active = rt_is_audio_active,
        .now_ms = rt_now_ms,
    };

    const bool has_soft_start = (OWO_PIN_AUDIO_PWR_EN != OWO_PIN_NC);
    owo_protocol_engine_init(&s_engine, has_soft_start, &storage_port, &runtime_port);
    s_engine.config = loaded_cfg;
    owo_avatar_sm_init(&s_engine.avatar_sm, loaded_cfg.default_avatar);

    if (rm690b0_qspi_init(loaded_cfg.amoled_brightness) != OWO_OK) {
        ESP_LOGE(TAG, "RM690B0 display init failed");
    }
    if (sk6812_rmt_init() != OWO_OK) {
        ESP_LOGE(TAG, "SK6812MINI-E RMT init failed");
    }
    if (max98357_i2s_init(&s_engine.audio_seq) != OWO_OK) {
        ESP_LOGE(TAG, "MAX98357A I2S init failed");
    }
    if (usb_cdc_drv_init() != OWO_OK) {
        ESP_LOGE(TAG, "USB CDC init failed");
    }

    static uint8_t rx_buf[512];
    static uint8_t wire_tx_buf[OWO_PROTOCOL_MAX_COBS_BYTES + 1u];
    bool was_connected = false;
    bool audio_enum_notified = false;

    while (true) {
        uint32_t now_ms = rt_now_ms(NULL);

        /* Enable 3rd TPS2553DBVR audio soft-start strictly post-USB enumeration (ADR-0011). */
        if (!audio_enum_notified && usb_cdc_drv_is_enumerated()) {
            audio_enum_notified = true;
            (void)owo_audio_sequencer_on_usb_enumerated(&s_engine.audio_seq, now_ms);
            max98357_i2s_sync_power_gpios(&s_engine.audio_seq);
        }
        (void)owo_audio_sequencer_tick(&s_engine.audio_seq, now_ms);
        max98357_i2s_sync_power_gpios(&s_engine.audio_seq);

        owo_avatar_sm_tick(&s_engine.avatar_sm, now_ms);

        bool connected = usb_cdc_drv_is_connected();
        if (was_connected && !connected) {
            owo_protocol_on_disconnect(&s_engine);
        }
        was_connected = connected;

        size_t rx_len = usb_cdc_drv_read(rx_buf, sizeof(rx_buf));
        for (size_t i = 0u; i < rx_len; i++) {
            size_t tx_len = 0u;
            bool has_resp = false;
            if (owo_protocol_feed_byte(
                    &s_engine,
                    rx_buf[i],
                    wire_tx_buf,
                    sizeof(wire_tx_buf),
                    &tx_len,
                    &has_resp) == OWO_OK &&
                has_resp) {
                (void)usb_cdc_drv_write_flush(wire_tx_buf, tx_len);
            }
        }

        if (connected) {
            size_t evt_len = 0u;
            bool emitted = false;
            if (owo_protocol_maybe_emit_telemetry(
                    &s_engine,
                    now_ms,
                    wire_tx_buf,
                    sizeof(wire_tx_buf),
                    &evt_len,
                    &emitted) == OWO_OK &&
                emitted) {
                (void)usb_cdc_drv_write_flush(wire_tx_buf, evt_len);
            }
        }

        vTaskDelay(pdMS_TO_TICKS(5));
    }
}

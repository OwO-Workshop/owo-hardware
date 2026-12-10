#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "soc/rtc_cntl_reg.h"
#include "soc/soc.h"

#include "max98357_i2s_drv.h"
#include "owo_pins.h"
#include "owo_pogo_dock.h"
#include "owo_protocol.h"
#include "pogo_dock_drv.h"
#include "rm690b0_qspi_drv.h"
#include "sk6812_rmt_drv.h"
#include "storage_esp_drv.h"
#include "usb_cdc_drv.h"

static const char *TAG = "owo_main";

#define OWO_MAIN_LOOP_TICK_MS       5u
#define OWO_RGB_ANIM_PERIOD_MS      33u /* ~30 Hz smooth breathe/pulse */
#define OWO_WIPE_REBOOT_FLUSH_MS    50u

static owo_protocol_engine_t s_engine;
static owo_pogo_dock_state_t s_pogo_dock;

static uint32_t rt_now_ms(void *ctx) {
    (void)ctx;
    return (uint32_t)(esp_timer_get_time() / 1000LL);
}

static bool rt_read_pad_docked(void *ctx) {
    (void)ctx;
    return owo_pogo_dock_is_pad_docked(&s_pogo_dock);
}

static bool rt_is_audio_active(void *ctx) {
    (void)ctx;
    return max98357_i2s_is_active();
}

static bool rt_is_audio_ready(void *ctx) {
    (void)ctx;
    return max98357_i2s_is_rail_ready();
}

static owo_error_t rt_play_foley(void *ctx, const char *clip_id, uint8_t effective_volume) {
    (void)ctx;
    return max98357_i2s_play_clip(clip_id, effective_volume);
}

static void rt_stop_foley(void *ctx) {
    (void)ctx;
    (void)max98357_i2s_stop();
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

static owo_error_t rt_render_display(
    void *ctx,
    const owo_avatar_sm_t *avatar_sm,
    const owo_status_card_t *status_card) {
    (void)ctx;
    return rm690b0_qspi_render_scene(avatar_sm, status_card);
}

static void rt_apply_brightness(void *ctx, uint8_t brightness) {
    (void)ctx;
    owo_error_t err = rm690b0_qspi_set_brightness(brightness);
    if (err != OWO_OK) {
        ESP_LOGW(TAG, "Apply AMOLED brightness failed: %s", owo_error_name(err));
    }
}

static void rt_apply_rgb(void *ctx, const owo_rgb_frame_t *frame) {
    (void)ctx;
    owo_error_t err = sk6812_rmt_write_frame(frame, s_engine.config.rgb.cap_ma);
    if (err != OWO_OK) {
        ESP_LOGW(TAG, "Apply RGB frame failed: %s", owo_error_name(err));
    }
}

static void rt_enter_bootloader(void *ctx) {
    (void)ctx;
    REG_SET_BIT(RTC_CNTL_OPTION1_REG, RTC_CNTL_FORCE_DOWNLOAD_BOOT);
    esp_restart();
}

void app_main(void) {
    ESP_LOGI(TAG, "OwO Terminal %s (%s) booting", OWO_FIRMWARE_VERSION_STR, OWO_BOARD_NAME);

    owo_board_pins_t active_pins = owo_board_pins_active();
    if (!owo_board_pins_validate(&active_pins)) {
        ESP_LOGE(TAG, "Board pinout safety check failed; halting deterministically");
        abort();
    }

    if (pogo_dock_drv_init(&s_pogo_dock) != OWO_OK) {
        ESP_LOGE(TAG, "ADR-0012 pogo dock init failed; Port 4 5V held OFF");
    }

    owo_device_config_t loaded_cfg;
    if (storage_esp_drv_init(&loaded_cfg) != OWO_OK) {
        ESP_LOGE(TAG, "Storage init failed; falling back to stock defaults");
        owo_config_set_stock_defaults(&loaded_cfg);
    }

    /* Initialize display and RGB hardware BEFORE pushing initial loaded config. */
    bool display_ready = (rm690b0_qspi_init(loaded_cfg.amoled_brightness) == OWO_OK);
    if (!display_ready) {
        ESP_LOGE(TAG, "RM690B0 display init failed");
    }
    if (sk6812_rmt_init() != OWO_OK) {
        ESP_LOGE(TAG, "SK6812MINI-E RMT init failed");
    }

    owo_storage_port_t storage_port = storage_esp_drv_port(max98357_i2s_stop);
    owo_runtime_port_t runtime_port = {
        .ctx = NULL,
        .play_foley = rt_play_foley,
        .stop_foley = rt_stop_foley,
        .push_pixels = rt_push_pixels,
        .render_display = rt_render_display,
        .apply_amoled_brightness = rt_apply_brightness,
        .apply_rgb_frame = rt_apply_rgb,
        .read_pad_docked = rt_read_pad_docked,
        .is_audio_active = rt_is_audio_active,
        .is_audio_ready = rt_is_audio_ready,
        .now_ms = rt_now_ms,
        .enter_bootloader = rt_enter_bootloader,
    };

    const bool has_soft_start = (OWO_PIN_AUDIO_PWR_EN != OWO_PIN_NC);
    owo_protocol_engine_init(&s_engine, has_soft_start, &storage_port, &runtime_port);
    s_engine.config = loaded_cfg;
    owo_avatar_sm_init(&s_engine.avatar_sm, loaded_cfg.default_avatar);
    if (display_ready && owo_protocol_flush_display(&s_engine) != OWO_OK) {
        ESP_LOGW(TAG, "Initial AMOLED scene render failed");
    }
    if (owo_protocol_refresh_rgb(&s_engine, rt_now_ms(NULL)) != OWO_OK) {
        ESP_LOGW(TAG, "Initial RGB refresh failed");
    }

    bool audio_ready = (max98357_i2s_init(&s_engine.audio_seq) == OWO_OK);
    if (!audio_ready) {
        ESP_LOGE(TAG, "MAX98357A I2S init failed");
    }
    if (usb_cdc_drv_init() != OWO_OK) {
        ESP_LOGE(TAG, "USB CDC init failed");
    }

    static uint8_t rx_buf[512];
    static uint8_t wire_tx_buf[OWO_PROTOCOL_MAX_COBS_BYTES + 1u];
    bool was_connected = false;
    bool audio_enum_notified = false;
    bool pogo_poll_error_logged = false;
    bool display_err_logged = false;
    bool audio_tick_err_logged = false;
    uint32_t last_rgb_tick_ms = rt_now_ms(NULL);

    while (true) {
        uint32_t now_ms = rt_now_ms(NULL);

        bool dock_transitioned = false;
        if (pogo_dock_drv_poll(&s_pogo_dock, now_ms, &dock_transitioned) != OWO_OK) {
            if (!pogo_poll_error_logged) {
                /* Edge-log once to avoid saturating 115200-baud UART0 at 200 Hz. */
                ESP_LOGW(TAG, "Pogo dock poll failed; Port 4 5V held OFF");
                pogo_poll_error_logged = true;
            }
        } else if (pogo_poll_error_logged) {
            ESP_LOGI(TAG, "Pogo dock poll recovered");
            pogo_poll_error_logged = false;
        }
        if (dock_transitioned) {
            owo_protocol_request_immediate_telemetry(&s_engine);
        }

        /* Enable 3rd TPS2553DBVR audio soft-start strictly post-USB enumeration (ADR-0011). */
        if (audio_ready) {
            if (!audio_enum_notified && usb_cdc_drv_is_enumerated()) {
                audio_enum_notified = true;
                owo_error_t err = max98357_i2s_on_usb_enumerated(now_ms);
                if (err != OWO_OK) {
                    ESP_LOGW(TAG, "Audio soft-start start failed: %s", owo_error_name(err));
                }
            }
            if (max98357_i2s_tick(now_ms) != OWO_OK) {
                if (!audio_tick_err_logged) {
                    ESP_LOGW(TAG, "Audio sequencer tick failed");
                    audio_tick_err_logged = true;
                }
            } else {
                audio_tick_err_logged = false;
            }
        }

        bool avatar_changed = owo_avatar_sm_tick(&s_engine.avatar_sm, now_ms);
        if (avatar_changed) {
            owo_protocol_mark_display_dirty(&s_engine);
        }
        bool animated_rgb = (s_engine.config.rgb.mode == OWO_RGB_MODE_BREATHE ||
                             s_engine.config.rgb.mode == OWO_RGB_MODE_PULSE);
        if (avatar_changed || (animated_rgb && (uint32_t)(now_ms - last_rgb_tick_ms) >= OWO_RGB_ANIM_PERIOD_MS)) {
            last_rgb_tick_ms = now_ms;
            if (owo_protocol_refresh_rgb(&s_engine, now_ms) != OWO_OK) {
                ESP_LOGW(TAG, "Periodic RGB refresh failed");
            }
        }

        bool connected = usb_cdc_drv_is_connected();
        if (was_connected && !connected) {
            owo_protocol_on_disconnect(&s_engine);
        }
        was_connected = connected;
        owo_protocol_tick_upload_timeout(&s_engine, now_ms);

        size_t rx_len = usb_cdc_drv_read(rx_buf, sizeof(rx_buf));
        for (size_t i = 0u; i < rx_len; i++) {
            size_t tx_len = 0u;
            bool has_resp = false;
            owo_error_t feed_err = owo_protocol_feed_byte(
                &s_engine, rx_buf[i], wire_tx_buf, sizeof(wire_tx_buf), &tx_len, &has_resp);
            if (feed_err != OWO_OK) {
                ESP_LOGW(TAG, "Protocol feed error: %s", owo_error_name(feed_err));
            } else if (has_resp) {
                owo_error_t tx_err = usb_cdc_drv_write_flush(wire_tx_buf, tx_len);
                if (tx_err != OWO_OK) {
                    ESP_LOGW(TAG, "USB CDC response write failed: %s", owo_error_name(tx_err));
                }
                if (s_engine.reboot_pending) {
                    /* Reboot strictly AFTER ACK flush (docs/PROTOCOL.md §5.8). */
                    vTaskDelay(pdMS_TO_TICKS(OWO_WIPE_REBOOT_FLUSH_MS));
                    pogo_dock_drv_force_power_off(&s_pogo_dock);
                    (void)rm690b0_qspi_power_off();
                    esp_restart();
                }
                if (s_engine.bootloader_pending) {
                    /* Enter ESP32-S3 ROM download boot strictly AFTER ACK flush. */
                    vTaskDelay(pdMS_TO_TICKS(OWO_WIPE_REBOOT_FLUSH_MS));
                    pogo_dock_drv_force_power_off(&s_pogo_dock);
                    (void)rm690b0_qspi_power_off();
                    (void)owo_protocol_execute_pending_bootloader(&s_engine);
                }
            }
        }

        if (display_ready && s_engine.display_dirty) {
            owo_error_t disp_err = owo_protocol_flush_display(&s_engine);
            if (disp_err != OWO_OK) {
                if (!display_err_logged) {
                    ESP_LOGW(TAG, "AMOLED scene render failed: %s", owo_error_name(disp_err));
                    display_err_logged = true;
                }
            } else {
                display_err_logged = false;
            }
        }

        /* Emit telemetry whenever explicitly subscribed (tolerant of WebSerial DTR quirks). */
        if (s_engine.telemetry_enabled) {
            size_t evt_len = 0u;
            bool emitted = false;
            owo_error_t tel_err = owo_protocol_maybe_emit_telemetry(
                &s_engine, now_ms, wire_tx_buf, sizeof(wire_tx_buf), &evt_len, &emitted);
            if (tel_err != OWO_OK) {
                ESP_LOGW(TAG, "Telemetry build error: %s", owo_error_name(tel_err));
            } else if (emitted) {
                owo_error_t tx_err = usb_cdc_drv_write_flush(wire_tx_buf, evt_len);
                if (tx_err != OWO_OK) {
                    ESP_LOGW(TAG, "USB CDC telemetry write failed: %s", owo_error_name(tx_err));
                }
            }
        }

        vTaskDelay(pdMS_TO_TICKS(OWO_MAIN_LOOP_TICK_MS));
    }
}

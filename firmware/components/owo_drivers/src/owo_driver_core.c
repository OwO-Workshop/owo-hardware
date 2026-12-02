#include "owo_driver_core.h"

#include <stddef.h>
#include <string.h>

#include "owo_cobs_crc.h"

#define OWO_USB_CDC_RETRY_DELAY_MS 5u

/* --- NVS binary config record (storage_esp_drv) --- */

void owo_storage_encode_nvs_record(
    const owo_device_config_t *config,
    owo_nvs_config_record_t *record_out) {
    if (config == NULL || record_out == NULL) {
        return;
    }
    memset(record_out, 0, sizeof(*record_out));
    record_out->magic = OWO_CFG_RECORD_MAGIC;
    record_out->version = OWO_CFG_RECORD_VERSION;
    record_out->amoled_brightness = config->amoled_brightness;
    record_out->audio_volume = config->audio_volume;
    record_out->audio_muted = config->audio_muted ? 1u : 0u;
    record_out->rgb_mode = (uint8_t)config->rgb.mode;
    record_out->rgb_r = config->rgb.color.r;
    record_out->rgb_g = config->rgb.color.g;
    record_out->rgb_b = config->rgb.color.b;
    record_out->rgb_brightness = config->rgb.brightness_percent;
    record_out->rgb_speed = config->rgb.speed_percent;
    record_out->default_avatar = (uint8_t)config->default_avatar;
    record_out->wifi_enabled = config->wifi_enabled ? 1u : 0u;
    record_out->wifi_configured = config->wifi_configured ? 1u : 0u;
    record_out->rgb_cap_ma = config->rgb.cap_ma;
    record_out->crc16 = owo_crc16_ccitt_false(
        (const uint8_t *)record_out + offsetof(owo_nvs_config_record_t, amoled_brightness),
        sizeof(*record_out) - offsetof(owo_nvs_config_record_t, amoled_brightness));
}

bool owo_storage_decode_nvs_record(
    const owo_nvs_config_record_t *record,
    owo_device_config_t *config_out) {
    if (record == NULL || config_out == NULL) {
        return false;
    }
    if (record->magic != OWO_CFG_RECORD_MAGIC || record->version != OWO_CFG_RECORD_VERSION) {
        return false;
    }
    uint16_t expected_crc = owo_crc16_ccitt_false(
        (const uint8_t *)record + offsetof(owo_nvs_config_record_t, amoled_brightness),
        sizeof(*record) - offsetof(owo_nvs_config_record_t, amoled_brightness));
    if (record->crc16 != expected_crc) {
        return false;
    }

    owo_device_config_t cfg;
    owo_config_set_stock_defaults(&cfg);
    cfg.amoled_brightness = record->amoled_brightness;
    cfg.audio_volume = record->audio_volume;
    cfg.audio_muted = (record->audio_muted != 0u);
    cfg.rgb.mode = (owo_rgb_mode_t)record->rgb_mode;
    cfg.rgb.color.r = record->rgb_r;
    cfg.rgb.color.g = record->rgb_g;
    cfg.rgb.color.b = record->rgb_b;
    cfg.rgb.brightness_percent = record->rgb_brightness;
    cfg.rgb.speed_percent = record->rgb_speed;
    cfg.rgb.cap_ma = record->rgb_cap_ma;
    cfg.default_avatar = (owo_avatar_state_t)record->default_avatar;
    cfg.wifi_enabled = (record->wifi_enabled != 0u);
    cfg.wifi_configured = (record->wifi_configured != 0u);
    if (owo_config_validate(&cfg) != OWO_OK) {
        return false;
    }
    *config_out = cfg;
    return true;
}

/* --- RM690B0 QSPI display helpers (rm690b0_qspi_drv) --- */

/* RM690B0 init sequence (BV6804 SWIRE 0x5A/0x5B intentionally omitted per ADR-0011). */
static const owo_rm690b0_init_cmd_t k_rm690b0_init_cmds[] = {
    {OWO_RM690B0_DCS_CMD_PAGE, 0x20u, 1u},
    {0x26u,                    0x0Au, 1u},
    {0x24u,                    0x80u, 1u},
    {OWO_RM690B0_DCS_CMD_PAGE, 0x00u, 1u},
    {OWO_RM690B0_DCS_MADCTL,   0x30u, 1u},
    {OWO_RM690B0_DCS_COLMOD,   0x55u, 1u},
    {OWO_RM690B0_DCS_TEON,     0x00u, 1u},
    {OWO_RM690B0_DCS_WRDISBV,  0x00u, 1u},
    {OWO_RM690B0_DCS_SLPOUT,   0x00u, 0u},
};

const owo_rm690b0_init_cmd_t *owo_rm690b0_init_sequence(size_t *count_out) {
    if (count_out != NULL) {
        *count_out = sizeof(k_rm690b0_init_cmds) / sizeof(k_rm690b0_init_cmds[0]);
    }
    return k_rm690b0_init_cmds;
}

owo_error_t owo_rm690b0_encode_caset_raset(
    const owo_rm690b0_window_t *window,
    uint8_t caset_out[4],
    uint8_t raset_out[4]) {
    if (window == NULL || caset_out == NULL || raset_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (window->col_start > window->col_end || window->row_start > window->row_end) {
        return OWO_ERR_BOUNDS;
    }
    caset_out[0] = (uint8_t)(window->col_start >> 8u);
    caset_out[1] = (uint8_t)(window->col_start & 0xFFu);
    caset_out[2] = (uint8_t)(window->col_end >> 8u);
    caset_out[3] = (uint8_t)(window->col_end & 0xFFu);

    raset_out[0] = (uint8_t)(window->row_start >> 8u);
    raset_out[1] = (uint8_t)(window->row_start & 0xFFu);
    raset_out[2] = (uint8_t)(window->row_end >> 8u);
    raset_out[3] = (uint8_t)(window->row_end & 0xFFu);
    return OWO_OK;
}

owo_error_t owo_rm690b0_prepare_window_payload(
    const owo_pixel_push_header_t *header,
    const uint8_t *pixel_data,
    size_t pixel_len,
    uint8_t *dma_buf,
    size_t dma_cap,
    size_t *decoded_bytes_out) {
    if (header == NULL || pixel_data == NULL || pixel_len == 0u ||
        dma_buf == NULL || decoded_bytes_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (header->w == 0u || header->h == 0u) {
        return OWO_ERR_BOUNDS;
    }
    size_t expected_pixels = (size_t)header->w * (size_t)header->h;
    size_t decoded_bytes = expected_pixels * 2u;
    if (decoded_bytes > dma_cap) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }

    if (header->encoding == OWO_PIXEL_ENC_RGB565_RAW) {
        if (pixel_len != decoded_bytes) {
            return OWO_ERR_FRAMING;
        }
        memcpy(dma_buf, pixel_data, decoded_bytes);
    } else if (header->encoding == OWO_PIXEL_ENC_RGB565_RLE) {
        owo_error_t rle_err = owo_rgb565_rle_decode(
            pixel_data, pixel_len, expected_pixels, dma_buf, dma_cap);
        if (rle_err != OWO_OK) {
            return rle_err;
        }
    } else {
        return OWO_ERR_UNSUPPORTED_FORMAT;
    }

    *decoded_bytes_out = decoded_bytes;
    return OWO_OK;
}

void owo_tca9554_compute_reset_regs(
    uint8_t cfg_in,
    uint8_t out_in,
    uint8_t *cfg_out,
    uint8_t *out_low_out,
    uint8_t *out_high_out) {
    if (cfg_out != NULL) {
        *cfg_out = (uint8_t)(cfg_in & (uint8_t)~OWO_TCA9554_EXIO0_MASK);
    }
    if (out_low_out != NULL) {
        *out_low_out = (uint8_t)(out_in & (uint8_t)~OWO_TCA9554_EXIO0_MASK);
    }
    if (out_high_out != NULL) {
        *out_high_out = (uint8_t)(out_in | OWO_TCA9554_EXIO0_MASK);
    }
}

/* --- SK6812MINI-E RMT helpers (sk6812_rmt_drv) --- */

owo_error_t owo_sk6812_encode_grb_frame(
    const owo_rgb_frame_t *frame,
    uint16_t cap_ma,
    uint8_t grb_out[OWO_RGB_LED_COUNT * 3u]) {
    if (frame == NULL || grb_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    /* Defense-in-depth: re-enforce hard <=200 mA current cap immediately before RMT DMA. */
    owo_rgb_color_t safe_leds[OWO_RGB_LED_COUNT];
    memcpy(safe_leds, frame->leds, sizeof(safe_leds));
    owo_error_t err = owo_rgb_apply_current_cap(safe_leds, OWO_RGB_LED_COUNT, cap_ma, NULL, NULL);
    if (err != OWO_OK) {
        return err;
    }
    /* SK6812MINI-E wire byte order is G-R-B. */
    for (size_t i = 0u; i < OWO_RGB_LED_COUNT; i++) {
        grb_out[i * 3u + 0u] = safe_leds[i].g;
        grb_out[i * 3u + 1u] = safe_leds[i].r;
        grb_out[i * 3u + 2u] = safe_leds[i].b;
    }
    return OWO_OK;
}

/* --- USB CDC-ACM write/flush retry helper (usb_cdc_drv) --- */

owo_error_t owo_usb_cdc_write_all(
    const uint8_t *data,
    size_t len,
    const owo_usb_cdc_tx_ops_t *ops) {
    if (data == NULL || len == 0u || ops == NULL ||
        ops->write_queue == NULL || ops->write_flush == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    size_t offset = 0u;
    for (unsigned attempt = 0u; offset < len && attempt < OWO_USB_CDC_WRITE_RETRIES; attempt++) {
        size_t queued = ops->write_queue(ops->ctx, data + offset, len - offset);
        if (queued > len - offset) {
            return OWO_ERR_OVERFLOW;
        }
        offset += queued;
        if (!ops->write_flush(ops->ctx)) {
            return OWO_ERR_STORAGE;
        }
        if (offset < len && ops->delay_ms != NULL) {
            ops->delay_ms(ops->ctx, OWO_USB_CDC_RETRY_DELAY_MS);
        }
    }
    return (offset == len) ? OWO_OK : OWO_ERR_OVERFLOW;
}

#ifndef OWO_DRIVER_CORE_H
#define OWO_DRIVER_CORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_display_core.h"
#include "owo_error.h"
#include "owo_rgb_budget.h"
#include "owo_state.h"

#ifdef __cplusplus
extern "C" {
#endif

/* --- NVS binary config record (storage_esp_drv) --- */

#define OWO_CFG_RECORD_MAGIC   0x4F574F31u /* "OWO1" */
#define OWO_CFG_RECORD_VERSION 1u

/** Fixed-width versioned + CRC16-protected NVS config record (immune to struct ABI drift). */
typedef struct {
    uint32_t magic;
    uint16_t version;
    uint16_t crc16;
    uint8_t amoled_brightness;
    uint8_t audio_volume;
    uint8_t audio_muted;
    uint8_t rgb_mode;
    uint8_t rgb_r;
    uint8_t rgb_g;
    uint8_t rgb_b;
    uint8_t rgb_brightness;
    uint8_t rgb_speed;
    uint8_t default_avatar;
    uint8_t wifi_enabled;
    uint8_t wifi_configured;
    uint16_t rgb_cap_ma;
    uint16_t reserved;
} owo_nvs_config_record_t;

/** Encodes a validated config into a versioned + CRC16-protected NVS binary record. */
void owo_storage_encode_nvs_record(
    const owo_device_config_t *config,
    owo_nvs_config_record_t *record_out);

/** Decodes and verifies magic, version, CRC16, and value bounds of a stored NVS record. */
bool owo_storage_decode_nvs_record(
    const owo_nvs_config_record_t *record,
    owo_device_config_t *config_out);

/* --- RM690B0 QSPI display helpers (rm690b0_qspi_drv) --- */

#define OWO_RM690B0_DCS_SLPIN    0x10u
#define OWO_RM690B0_DCS_SLPOUT   0x11u
#define OWO_RM690B0_DCS_DISPOFF  0x28u
#define OWO_RM690B0_DCS_DISPON   0x29u
#define OWO_RM690B0_DCS_CASET    0x2Au
#define OWO_RM690B0_DCS_RASET    0x2Bu
#define OWO_RM690B0_DCS_TEON     0x35u
#define OWO_RM690B0_DCS_MADCTL   0x36u
#define OWO_RM690B0_DCS_COLMOD   0x3Au
#define OWO_RM690B0_DCS_WRDISBV  0x51u
#define OWO_RM690B0_DCS_CMD_PAGE 0xFEu

#define OWO_TCA9554_EXIO0_MASK   0x01u

/** One RM690B0 MIPI DCS initialization command entry. */
typedef struct {
    uint8_t cmd;
    uint8_t param;
    uint8_t param_len;
} owo_rm690b0_init_cmd_t;

/** Returns the locked ADR-0011 RM690B0 init command table (BV6804 0x5A/0x5B omitted). */
const owo_rm690b0_init_cmd_t *owo_rm690b0_init_sequence(size_t *count_out);

/** Encodes inclusive RM690B0 GRAM coordinates into 4-byte big-endian CASET and RASET payloads. */
owo_error_t owo_rm690b0_encode_caset_raset(
    const owo_rm690b0_window_t *window,
    uint8_t caset_out[4],
    uint8_t raset_out[4]);

/**
 * Validates and prepares a window's RGB565_RAW or RGB565_RLE payload into `dma_buf`
 * (bounded by `dma_cap`), writing exact output byte length to `*decoded_bytes_out`.
 */
owo_error_t owo_rm690b0_prepare_window_payload(
    const owo_pixel_push_header_t *header,
    const uint8_t *pixel_data,
    size_t pixel_len,
    uint8_t *dma_buf,
    size_t dma_cap,
    size_t *decoded_bytes_out);

/**
 * Computes read-modify-write TCA9554 register values to pulse EXIO0 LOW->HIGH
 * on Waveshare 2.41 Dev while leaving EXIO1..7 untouched.
 */
void owo_tca9554_compute_reset_regs(
    uint8_t cfg_in,
    uint8_t out_in,
    uint8_t *cfg_out,
    uint8_t *out_low_out,
    uint8_t *out_high_out);

/* --- SK6812MINI-E RMT helpers (sk6812_rmt_drv) --- */

/* 10 MHz RMT resolution => 100 ns/tick matching SK6812MINI-E timings:
 * T0H=0.3us (3), T0L=0.9us (9), T1H=0.6us (6), T1L=0.6us (6), RESET >= 80us (850 ticks). */
#define OWO_SK6812_RMT_RESOLUTION_HZ 10000000u
#define OWO_SK6812_T0H_TICKS         3u
#define OWO_SK6812_T0L_TICKS         9u
#define OWO_SK6812_T1H_TICKS         6u
#define OWO_SK6812_T1L_TICKS         6u
#define OWO_SK6812_RESET_TICKS       850u

/**
 * Re-applies the hard <=200 mA safety current cap (defense-in-depth) and packs
 * the 6 SK6812MINI-E LEDs into G-R-B wire byte order.
 */
owo_error_t owo_sk6812_encode_grb_frame(
    const owo_rgb_frame_t *frame,
    uint16_t cap_ma,
    uint8_t grb_out[OWO_RGB_LED_COUNT * 3u]);

/* --- USB CDC-ACM write/flush retry helper (usb_cdc_drv) --- */

#define OWO_USB_CDC_WRITE_RETRIES 20u

typedef struct {
    void *ctx;
    size_t (*write_queue)(void *ctx, const uint8_t *data, size_t len);
    bool (*write_flush)(void *ctx);
    void (*delay_ms)(void *ctx, uint32_t ms);
} owo_usb_cdc_tx_ops_t;

/** Queues and flushes `data[0..len)` across up to OWO_USB_CDC_WRITE_RETRIES attempts. */
owo_error_t owo_usb_cdc_write_all(
    const uint8_t *data,
    size_t len,
    const owo_usb_cdc_tx_ops_t *ops);

#ifdef __cplusplus
}
#endif

#endif /* OWO_DRIVER_CORE_H */

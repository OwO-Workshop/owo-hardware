#include "sk6812_rmt_drv.h"

#include "driver/rmt_encoder.h"
#include "driver/rmt_tx.h"
#include "esp_log.h"

#include "owo_driver_core.h"
#include "owo_pins.h"

static const char *TAG = "sk6812_rmt";

#define SK6812_TX_WAIT_MS 50

static rmt_channel_handle_t s_rmt_chan = NULL;
static rmt_encoder_handle_t s_bytes_enc = NULL;
static rmt_encoder_handle_t s_copy_enc = NULL;
/* Driver-owned static buffer prevents async RMT ISR stack use-after-return. */
static uint8_t s_grb_buf[OWO_RGB_LED_COUNT * 3u];
static const rmt_symbol_word_t s_reset_symbol = {
    .level0 = 0,
    .duration0 = OWO_SK6812_RESET_TICKS / 2u,
    .level1 = 0,
    .duration1 = OWO_SK6812_RESET_TICKS / 2u,
};

static void cleanup_rmt_handles(void) {
    if (s_copy_enc != NULL) {
        (void)rmt_del_encoder(s_copy_enc);
        s_copy_enc = NULL;
    }
    if (s_bytes_enc != NULL) {
        (void)rmt_del_encoder(s_bytes_enc);
        s_bytes_enc = NULL;
    }
    if (s_rmt_chan != NULL) {
        (void)rmt_del_channel(s_rmt_chan);
        s_rmt_chan = NULL;
    }
}

owo_error_t sk6812_rmt_init(void) {
    rmt_tx_channel_config_t tx_cfg = {
        .gpio_num = (gpio_num_t)OWO_PIN_RGB_DATA,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = OWO_SK6812_RMT_RESOLUTION_HZ,
        .mem_block_symbols = 64,
        .trans_queue_depth = 4,
    };
    if (rmt_new_tx_channel(&tx_cfg, &s_rmt_chan) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }

    rmt_bytes_encoder_config_t enc_cfg = {
        .bit0 = {
            .level0 = 1,
            .duration0 = OWO_SK6812_T0H_TICKS,
            .level1 = 0,
            .duration1 = OWO_SK6812_T0L_TICKS,
        },
        .bit1 = {
            .level0 = 1,
            .duration0 = OWO_SK6812_T1H_TICKS,
            .level1 = 0,
            .duration1 = OWO_SK6812_T1L_TICKS,
        },
        .flags.msb_first = 1,
    };
    if (rmt_new_bytes_encoder(&enc_cfg, &s_bytes_enc) != ESP_OK) {
        cleanup_rmt_handles();
        return OWO_ERR_STORAGE;
    }

    rmt_copy_encoder_config_t copy_cfg = {0};
    if (rmt_new_copy_encoder(&copy_cfg, &s_copy_enc) != ESP_OK) {
        cleanup_rmt_handles();
        return OWO_ERR_STORAGE;
    }

    if (rmt_enable(s_rmt_chan) != ESP_OK) {
        cleanup_rmt_handles();
        return OWO_ERR_STORAGE;
    }
    ESP_LOGI(TAG, "SK6812MINI-E RMT initialized on GPIO%d", OWO_PIN_RGB_DATA);
    return OWO_OK;
}

owo_error_t sk6812_rmt_write_frame(const owo_rgb_frame_t *frame, uint16_t cap_ma) {
    if (frame == NULL || s_rmt_chan == NULL || s_bytes_enc == NULL || s_copy_enc == NULL) {
        return OWO_ERR_INVALID_ARG;
    }

    /* Wait for any prior RMT DMA before mutating static s_grb_buf (ESP-IDF v5 takes ms). */
    if (rmt_tx_wait_all_done(s_rmt_chan, SK6812_TX_WAIT_MS) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }

    owo_error_t err = owo_sk6812_encode_grb_frame(frame, cap_ma, s_grb_buf);
    if (err != OWO_OK) {
        return err;
    }

    rmt_transmit_config_t tx_cfg = {
        .loop_count = 0,
        .flags.eot_level = 0,
    };
    if (rmt_transmit(s_rmt_chan, s_bytes_enc, s_grb_buf, sizeof(s_grb_buf), &tx_cfg) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    /* Emit >=85 us LOW reset latch symbol so back-to-back updates never merge. */
    if (rmt_transmit(s_rmt_chan, s_copy_enc, &s_reset_symbol, sizeof(s_reset_symbol), &tx_cfg) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    if (rmt_tx_wait_all_done(s_rmt_chan, SK6812_TX_WAIT_MS) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

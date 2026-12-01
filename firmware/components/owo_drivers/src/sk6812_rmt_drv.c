#include "sk6812_rmt_drv.h"

#include <string.h>

#include "driver/rmt_encoder.h"
#include "driver/rmt_tx.h"
#include "esp_log.h"

#include "owo_pins.h"

static const char *TAG = "sk6812_rmt";

/* 10 MHz RMT resolution => 100 ns per tick matching SK6812MINI-E timings (T0H=0.3us, T0L=0.9us, T1H=0.6us, T1L=0.6us). */
#define SK6812_RMT_RESOLUTION_HZ 10000000u

static rmt_channel_handle_t s_rmt_chan = NULL;
static rmt_encoder_handle_t s_bytes_enc = NULL;

owo_error_t sk6812_rmt_init(void) {
    rmt_tx_channel_config_t tx_cfg = {
        .gpio_num = (gpio_num_t)OWO_PIN_RGB_DATA,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = SK6812_RMT_RESOLUTION_HZ,
        .mem_block_symbols = 64,
        .trans_queue_depth = 4,
    };
    if (rmt_new_tx_channel(&tx_cfg, &s_rmt_chan) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }

    rmt_bytes_encoder_config_t enc_cfg = {
        .bit0 = {
            .level0 = 1,
            .duration0 = 3, /* 0.3 us */
            .level1 = 0,
            .duration1 = 9, /* 0.9 us */
        },
        .bit1 = {
            .level0 = 1,
            .duration0 = 6, /* 0.6 us */
            .level1 = 0,
            .duration1 = 6, /* 0.6 us */
        },
        .flags.msb_first = 1,
    };
    if (rmt_new_bytes_encoder(&enc_cfg, &s_bytes_enc) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    if (rmt_enable(s_rmt_chan) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    ESP_LOGI(TAG, "SK6812MINI-E RMT initialized on GPIO%d", OWO_PIN_RGB_DATA);
    return OWO_OK;
}

owo_error_t sk6812_rmt_write_frame(const owo_rgb_frame_t *frame, uint16_t cap_ma) {
    if (frame == NULL || s_rmt_chan == NULL || s_bytes_enc == NULL) {
        return OWO_ERR_INVALID_ARG;
    }

    /* Defense-in-depth: re-enforce hard <=200 mA current cap right before RMT DMA. */
    owo_rgb_color_t safe_leds[OWO_RGB_LED_COUNT];
    memcpy(safe_leds, frame->leds, sizeof(safe_leds));
    owo_error_t err = owo_rgb_apply_current_cap(safe_leds, OWO_RGB_LED_COUNT, cap_ma, NULL, NULL);
    if (err != OWO_OK) {
        return err;
    }

    /* SK6812MINI-E wire byte order is G-R-B. */
    uint8_t grb[OWO_RGB_LED_COUNT * 3u];
    for (size_t i = 0u; i < OWO_RGB_LED_COUNT; i++) {
        grb[i * 3u + 0u] = safe_leds[i].g;
        grb[i * 3u + 1u] = safe_leds[i].r;
        grb[i * 3u + 2u] = safe_leds[i].b;
    }

    rmt_transmit_config_t tx_cfg = {
        .loop_count = 0,
        .flags.eot_level = 0,
    };
    if (rmt_transmit(s_rmt_chan, s_bytes_enc, grb, sizeof(grb), &tx_cfg) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

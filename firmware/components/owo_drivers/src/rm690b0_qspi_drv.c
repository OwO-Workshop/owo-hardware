#include "rm690b0_qspi_drv.h"

#include <string.h>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/spi_master.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

#include "owo_pins.h"

static const char *TAG = "rm690b0_qspi";

/* RM690B0 QSPI command opcodes (1-line cmd + 24-bit addr, 1-line or 4-line data). */
#define RM690B0_OPCODE_WRITE_CMD  0x02u
#define RM690B0_OPCODE_WRITE_QUAD 0x32u

#define RM690B0_DMA_STRIP_LINES 45u
#define RM690B0_DMA_STRIP_BYTES (OWO_DISPLAY_WIDTH * RM690B0_DMA_STRIP_LINES * 2u)

#ifndef CONFIG_OWO_QSPI_CLOCK_MHZ
#define CONFIG_OWO_QSPI_CLOCK_MHZ 40
#endif

static spi_device_handle_t s_spi_dev = NULL;
static SemaphoreHandle_t s_te_sem = NULL;
static uint16_t *s_dma_strip = NULL;

static void IRAM_ATTR te_gpio_isr_handler(void *arg) {
    (void)arg;
    BaseType_t woken = pdFALSE;
    if (s_te_sem != NULL) {
        xSemaphoreGiveFromISR(s_te_sem, &woken);
        if (woken == pdTRUE) {
            portYIELD_FROM_ISR();
        }
    }
}

static owo_error_t qspi_write_cmd(uint8_t dcs_cmd, const uint8_t *params, size_t param_len) {
    if (s_spi_dev == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    spi_transaction_t tx;
    memset(&tx, 0, sizeof(tx));
    tx.flags = SPI_TRANS_MULTILINE_CMD;
    tx.cmd = RM690B0_OPCODE_WRITE_CMD;
    tx.addr = ((uint32_t)dcs_cmd) << 8u;
    tx.length = param_len * 8u;
    tx.tx_buffer = params;
    esp_err_t err = spi_device_polling_transmit(s_spi_dev, &tx);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "QSPI cmd 0x%02X failed: %s", dcs_cmd, esp_err_to_name(err));
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

static owo_error_t qspi_set_window(const owo_rm690b0_window_t *win) {
    uint8_t caset[4] = {
        (uint8_t)(win->col_start >> 8u),
        (uint8_t)(win->col_start & 0xFFu),
        (uint8_t)(win->col_end >> 8u),
        (uint8_t)(win->col_end & 0xFFu),
    };
    uint8_t raset[4] = {
        (uint8_t)(win->row_start >> 8u),
        (uint8_t)(win->row_start & 0xFFu),
        (uint8_t)(win->row_end >> 8u),
        (uint8_t)(win->row_end & 0xFFu),
    };
    owo_error_t err = qspi_write_cmd(0x2Au, caset, sizeof(caset));
    if (err != OWO_OK) {
        return err;
    }
    return qspi_write_cmd(0x2Bu, raset, sizeof(raset));
}

static owo_error_t qspi_write_pixels_quad(const uint8_t *pixel_data, size_t byte_len) {
    if (s_spi_dev == NULL || pixel_data == NULL || byte_len == 0u) {
        return OWO_ERR_INVALID_ARG;
    }
    spi_transaction_t tx;
    memset(&tx, 0, sizeof(tx));
    tx.flags = SPI_TRANS_MODE_QIO;
    tx.cmd = RM690B0_OPCODE_WRITE_QUAD;
    tx.addr = 0x002C00u; /* RAMWR (0x2C) */
    tx.length = byte_len * 8u;
    tx.tx_buffer = pixel_data;
    esp_err_t err = spi_device_transmit(s_spi_dev, &tx);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "QSPI pixel DMA failed: %s", esp_err_to_name(err));
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

#if defined(CONFIG_OWO_BOARD_WAVESHARE_241)
static owo_error_t waveshare_tca9554_reset_pulse(void) {
    /* Waveshare 2.41 V2 routes OLED_RESET to TCA9554 EXIO0 (I2C addr 0x20). */
    i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = OWO_PIN_I2C_SDA,
        .scl_io_num = OWO_PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true,
    };
    i2c_master_bus_handle_t bus = NULL;
    if (i2c_new_master_bus(&bus_cfg, &bus) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    i2c_device_config_t dev_cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = 0x20,
        .scl_speed_hz = 400000,
    };
    i2c_master_dev_handle_t dev = NULL;
    esp_err_t err = i2c_master_bus_add_device(bus, &dev_cfg, &dev);
    if (err == ESP_OK) {
        uint8_t cfg_out[2] = {0x03u, 0xFEu}; /* EXIO0 output */
        uint8_t low_cmd[2] = {0x01u, 0x00u};
        uint8_t high_cmd[2] = {0x01u, 0x01u};
        (void)i2c_master_transmit(dev, cfg_out, sizeof(cfg_out), 100);
        (void)i2c_master_transmit(dev, low_cmd, sizeof(low_cmd), 100);
        vTaskDelay(pdMS_TO_TICKS(15));
        (void)i2c_master_transmit(dev, high_cmd, sizeof(high_cmd), 100);
        vTaskDelay(pdMS_TO_TICKS(25));
        (void)i2c_master_bus_rm_device(dev);
    }
    (void)i2c_del_master_bus(bus);
    return (err == ESP_OK) ? OWO_OK : OWO_ERR_STORAGE;
}
#endif

static void configure_output_low(int8_t pin) {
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

owo_error_t rm690b0_qspi_init(uint8_t initial_brightness) {
    /* RM690B0 Sec 8.4 Power-On: keep rails and reset LOW before enabling VDDIO/VCI. */
    configure_output_low(OWO_PIN_DISP_VDD_EN);
    configure_output_low(OWO_PIN_DISP_EL_EN);
    configure_output_low(OWO_PIN_DISP_RST);

    if (OWO_PIN_DISP_VDD_EN != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_VDD_EN, 1);
        vTaskDelay(pdMS_TO_TICKS(15));
    }

#if defined(CONFIG_OWO_BOARD_WAVESHARE_241)
    owo_error_t rst_err = waveshare_tca9554_reset_pulse();
    if (rst_err != OWO_OK) {
        ESP_LOGE(TAG, "Waveshare TCA9554 reset failed");
        return rst_err;
    }
#else
    if (OWO_PIN_DISP_RST != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_RST, 0);
        vTaskDelay(pdMS_TO_TICKS(15));
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_RST, 1);
        vTaskDelay(pdMS_TO_TICKS(25));
    }
#endif

    spi_bus_config_t bus_cfg = {
        .sclk_io_num = OWO_PIN_DISP_CLK,
        .data0_io_num = OWO_PIN_DISP_D0,
        .data1_io_num = OWO_PIN_DISP_D1,
        .data2_io_num = OWO_PIN_DISP_D2,
        .data3_io_num = OWO_PIN_DISP_D3,
        .max_transfer_sz = (int)RM690B0_DMA_STRIP_BYTES,
        .flags = SPICOMMON_BUSFLAG_MASTER | SPICOMMON_BUSFLAG_QUAD,
    };
    if (spi_bus_initialize(SPI2_HOST, &bus_cfg, SPI_DMA_CH_AUTO) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }

    spi_device_interface_config_t dev_cfg = {
        .command_bits = 8,
        .address_bits = 24,
        .mode = 0,
        .clock_speed_hz = CONFIG_OWO_QSPI_CLOCK_MHZ * 1000 * 1000,
        .spics_io_num = OWO_PIN_DISP_CS,
        .queue_size = 4,
        .flags = SPI_DEVICE_HALFDUPLEX,
    };
    if (spi_bus_add_device(SPI2_HOST, &dev_cfg, &s_spi_dev) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }

    /* RM690B0 init sequence (BV6804 SWIRE 0x5A/0x5B intentionally omitted per ADR-0011). */
    static const uint8_t p_fe20[] = {0x20u};
    static const uint8_t p_260a[] = {0x0Au};
    static const uint8_t p_2480[] = {0x80u};
    static const uint8_t p_fe00[] = {0x00u};
    static const uint8_t p_3630[] = {0x30u}; /* 600x450 landscape */
    static const uint8_t p_3a55[] = {0x55u}; /* 16-bit RGB565 */
    static const uint8_t p_3500[] = {0x00u}; /* TE VSYNC enabled */
    static const uint8_t p_5100[] = {0x00u}; /* Initial dark during EL ramp */

    if (qspi_write_cmd(0xFEu, p_fe20, 1u) != OWO_OK ||
        qspi_write_cmd(0x26u, p_260a, 1u) != OWO_OK ||
        qspi_write_cmd(0x24u, p_2480, 1u) != OWO_OK ||
        qspi_write_cmd(0xFEu, p_fe00, 1u) != OWO_OK ||
        qspi_write_cmd(0x36u, p_3630, 1u) != OWO_OK ||
        qspi_write_cmd(0x3Au, p_3a55, 1u) != OWO_OK ||
        qspi_write_cmd(0x35u, p_3500, 1u) != OWO_OK ||
        qspi_write_cmd(0x51u, p_5100, 1u) != OWO_OK ||
        qspi_write_cmd(0x11u, NULL, 0u) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }

    /* Enable bipolar +-3.6V LM27762DSSR rails after SLPOUT and settle >=80 ms. */
    if (OWO_PIN_DISP_EL_EN != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_EL_EN, 1);
    }
    vTaskDelay(pdMS_TO_TICKS(85));

    s_dma_strip = heap_caps_calloc(1u, RM690B0_DMA_STRIP_BYTES, MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL);
    if (s_dma_strip == NULL) {
        return OWO_ERR_OVERFLOW;
    }

    /* Flush true-black GRAM before turning emission ON. */
    for (uint16_t y = 0u; y < OWO_DISPLAY_HEIGHT; y = (uint16_t)(y + RM690B0_DMA_STRIP_LINES)) {
        owo_rect_t strip = {0u, y, OWO_DISPLAY_WIDTH, RM690B0_DMA_STRIP_LINES};
        owo_rm690b0_window_t win;
        if (owo_rm690b0_align_window(strip, &win) == OWO_OK) {
            (void)qspi_set_window(&win);
            (void)qspi_write_pixels_quad((const uint8_t *)s_dma_strip, RM690B0_DMA_STRIP_BYTES);
        }
    }

    if (qspi_write_cmd(0x29u, NULL, 0u) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }
    (void)rm690b0_qspi_set_brightness(initial_brightness);

    if (OWO_PIN_DISP_TE != OWO_PIN_NC) {
        s_te_sem = xSemaphoreCreateBinary();
        gpio_config_t te_io = {
            .pin_bit_mask = 1ULL << (uint32_t)OWO_PIN_DISP_TE,
            .mode = GPIO_MODE_INPUT,
            .pull_up_en = GPIO_PULLUP_DISABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type = GPIO_INTR_POSEDGE,
        };
        (void)gpio_config(&te_io);
        (void)gpio_install_isr_service(0);
        (void)gpio_isr_handler_add((gpio_num_t)OWO_PIN_DISP_TE, te_gpio_isr_handler, NULL);
    }

    ESP_LOGI(TAG, "RM690B0 initialized (%s, %d MHz QSPI)", OWO_BOARD_NAME, CONFIG_OWO_QSPI_CLOCK_MHZ);
    return OWO_OK;
}

owo_error_t rm690b0_qspi_set_brightness(uint8_t brightness) {
    return qspi_write_cmd(0x51u, &brightness, 1u);
}

owo_error_t rm690b0_qspi_push_window(
    const owo_pixel_push_header_t *header,
    const owo_rm690b0_window_t *window,
    const uint8_t *pixel_data,
    size_t pixel_len) {
    if (header == NULL || window == NULL || pixel_data == NULL || pixel_len == 0u) {
        return OWO_ERR_INVALID_ARG;
    }
    if (header->encoding != OWO_PIXEL_ENC_RGB565_RAW) {
        return OWO_ERR_UNSUPPORTED_FORMAT;
    }
    if ((header->flags & 0x01u) != 0u && s_te_sem != NULL) {
        (void)xSemaphoreTake(s_te_sem, pdMS_TO_TICKS(20));
    }
    owo_error_t err = qspi_set_window(window);
    if (err != OWO_OK) {
        return err;
    }
    return qspi_write_pixels_quad(pixel_data, pixel_len);
}

owo_error_t rm690b0_qspi_power_off(void) {
    (void)qspi_write_cmd(0x28u, NULL, 0u); /* DISPOFF */
    (void)qspi_write_cmd(0x10u, NULL, 0u); /* SLPIN */
    if (OWO_PIN_DISP_EL_EN != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_EL_EN, 0);
        vTaskDelay(pdMS_TO_TICKS(85)); /* Active discharge >5 frames @ 60 Hz */
    }
    if (OWO_PIN_DISP_RST != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_RST, 0);
    }
    if (OWO_PIN_DISP_VDD_EN != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_VDD_EN, 0);
    }
    return OWO_OK;
}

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

#include "owo_gpio_util.h"
#include "owo_pins.h"

static const char *TAG = "rm690b0_qspi";

/* RM690B0 QSPI opcodes & MIPI DCS register constants (PROG-051). */
#define RM690B0_OPCODE_WRITE_CMD    0x02u
#define RM690B0_OPCODE_WRITE_QUAD   0x32u
#define RM690B0_ADDR_RAMWR          0x002C00u
#define RM690B0_DCS_SLPIN           0x10u
#define RM690B0_DCS_SLPOUT          0x11u
#define RM690B0_DCS_DISPOFF         0x28u
#define RM690B0_DCS_DISPON          0x29u
#define RM690B0_DCS_CASET           0x2Au
#define RM690B0_DCS_RASET           0x2Bu
#define RM690B0_DCS_TEON            0x35u
#define RM690B0_DCS_MADCTL          0x36u
#define RM690B0_DCS_COLMOD          0x3Au
#define RM690B0_DCS_WRDISBV         0x51u
#define RM690B0_DCS_CMD_PAGE        0xFEu

/* Sec 8.4 timing constants (ms). */
#define RM690B0_VDD_SETTLE_MS       15u
#define RM690B0_RST_LOW_MS          15u
#define RM690B0_RST_POST_MS         25u
#define RM690B0_EL_SETTLE_MS        85u
#define RM690B0_TE_WAIT_TIMEOUT_MS  20u

/* Waveshare V2 TCA9554 I2C expander registers. */
#define TCA9554_I2C_ADDR            0x20u
#define TCA9554_REG_OUTPUT          0x01u
#define TCA9554_REG_CONFIG          0x03u
#define TCA9554_EXIO0_MASK          0x01u
#define TCA9554_I2C_TIMEOUT_MS      100

/* Even divisor of OWO_DISPLAY_HEIGHT (450 / 30 = 15 strips) satisfying 2-px alignment. */
#define RM690B0_DMA_STRIP_LINES     30u
#define RM690B0_DMA_STRIP_BYTES     (OWO_DISPLAY_WIDTH * RM690B0_DMA_STRIP_LINES * 2u)

_Static_assert(
    (RM690B0_DMA_STRIP_LINES % 2u) == 0u && (OWO_DISPLAY_HEIGHT % RM690B0_DMA_STRIP_LINES) == 0u,
    "RM690B0 DMA strip height must be even and evenly divide OWO_DISPLAY_HEIGHT");

#ifndef CONFIG_OWO_QSPI_CLOCK_MHZ
#define CONFIG_OWO_QSPI_CLOCK_MHZ 40
#endif

static spi_device_handle_t s_spi_dev = NULL;
static SemaphoreHandle_t s_te_sem = NULL;
static uint8_t *s_dma_strip = NULL;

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
    /* RM690B0 opcode 0x02 is strictly 1-1-1 single-line command/addr/params. */
    tx.flags = 0;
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
    owo_error_t err = qspi_write_cmd(RM690B0_DCS_CASET, caset, sizeof(caset));
    if (err != OWO_OK) {
        return err;
    }
    return qspi_write_cmd(RM690B0_DCS_RASET, raset, sizeof(raset));
}

static owo_error_t qspi_write_pixels_quad_dma(const uint8_t *dma_buf, size_t byte_len) {
    if (s_spi_dev == NULL || dma_buf == NULL || byte_len == 0u || byte_len > RM690B0_DMA_STRIP_BYTES) {
        return OWO_ERR_INVALID_ARG;
    }
    spi_transaction_t tx;
    memset(&tx, 0, sizeof(tx));
    tx.flags = SPI_TRANS_MODE_QIO;
    tx.cmd = RM690B0_OPCODE_WRITE_QUAD;
    tx.addr = RM690B0_ADDR_RAMWR;
    tx.length = byte_len * 8u;
    tx.tx_buffer = dma_buf;
    esp_err_t err = spi_device_transmit(s_spi_dev, &tx);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "QSPI pixel DMA failed: %s", esp_err_to_name(err));
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

static owo_error_t hold_qspi_pins_low(void) {
    const int8_t pins[] = {
        OWO_PIN_DISP_CS, OWO_PIN_DISP_CLK,
        OWO_PIN_DISP_D0, OWO_PIN_DISP_D1, OWO_PIN_DISP_D2, OWO_PIN_DISP_D3,
    };
    for (size_t i = 0u; i < sizeof(pins) / sizeof(pins[0]); i++) {
        owo_error_t err = owo_gpio_init_output_low(pins[i]);
        if (err != OWO_OK) {
            return err;
        }
    }
    return OWO_OK;
}

#if defined(CONFIG_OWO_BOARD_WAVESHARE_241)
static owo_error_t tca9554_read_reg(i2c_master_dev_handle_t dev, uint8_t reg, uint8_t *val_out) {
    if (i2c_master_transmit_receive(dev, &reg, 1u, val_out, 1u, TCA9554_I2C_TIMEOUT_MS) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

static owo_error_t tca9554_write_reg(i2c_master_dev_handle_t dev, uint8_t reg, uint8_t val) {
    uint8_t buf[2] = {reg, val};
    if (i2c_master_transmit(dev, buf, sizeof(buf), TCA9554_I2C_TIMEOUT_MS) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

static owo_error_t waveshare_tca9554_reset_pulse(void) {
    /* Read-modify-write EXIO0 only so other Waveshare V2 expander outputs stay intact. */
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
        .device_address = TCA9554_I2C_ADDR,
        .scl_speed_hz = 400000,
    };
    i2c_master_dev_handle_t dev = NULL;
    owo_error_t res = OWO_OK;
    if (i2c_master_bus_add_device(bus, &dev_cfg, &dev) != ESP_OK) {
        res = OWO_ERR_STORAGE;
    } else {
        uint8_t cfg_val = 0xFFu;
        uint8_t out_val = 0xFFu;
        if (tca9554_read_reg(dev, TCA9554_REG_CONFIG, &cfg_val) != OWO_OK ||
            tca9554_read_reg(dev, TCA9554_REG_OUTPUT, &out_val) != OWO_OK ||
            tca9554_write_reg(dev, TCA9554_REG_CONFIG, (uint8_t)(cfg_val & (uint8_t)~TCA9554_EXIO0_MASK)) != OWO_OK ||
            tca9554_write_reg(dev, TCA9554_REG_OUTPUT, (uint8_t)(out_val & (uint8_t)~TCA9554_EXIO0_MASK)) != OWO_OK) {
            res = OWO_ERR_STORAGE;
        } else {
            vTaskDelay(pdMS_TO_TICKS(RM690B0_RST_LOW_MS));
            if (tca9554_write_reg(dev, TCA9554_REG_OUTPUT, (uint8_t)(out_val | TCA9554_EXIO0_MASK)) != OWO_OK) {
                res = OWO_ERR_STORAGE;
            } else {
                vTaskDelay(pdMS_TO_TICKS(RM690B0_RST_POST_MS));
            }
        }
        (void)i2c_master_bus_rm_device(dev);
    }
    (void)i2c_del_master_bus(bus);
    return res;
}
#endif

owo_error_t rm690b0_qspi_init(uint8_t initial_brightness) {
    /* RM690B0 Sec 8.4 Power-On: hold QSPI lines, rails, and RST strictly LOW before VDD_EN. */
    if (hold_qspi_pins_low() != OWO_OK ||
        owo_gpio_init_output_low(OWO_PIN_DISP_VDD_EN) != OWO_OK ||
        owo_gpio_init_output_low(OWO_PIN_DISP_EL_EN) != OWO_OK ||
        owo_gpio_init_output_low(OWO_PIN_DISP_RST) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }

    if (OWO_PIN_DISP_VDD_EN != OWO_PIN_NC) {
        if (gpio_set_level((gpio_num_t)OWO_PIN_DISP_VDD_EN, 1) != ESP_OK) {
            return OWO_ERR_STORAGE;
        }
        vTaskDelay(pdMS_TO_TICKS(RM690B0_VDD_SETTLE_MS));
    }

#if defined(CONFIG_OWO_BOARD_WAVESHARE_241)
    owo_error_t rst_err = waveshare_tca9554_reset_pulse();
    if (rst_err != OWO_OK) {
        ESP_LOGE(TAG, "Waveshare TCA9554 reset failed");
        return rst_err;
    }
#else
    if (OWO_PIN_DISP_RST != OWO_PIN_NC) {
        if (gpio_set_level((gpio_num_t)OWO_PIN_DISP_RST, 0) != ESP_OK) return OWO_ERR_STORAGE;
        vTaskDelay(pdMS_TO_TICKS(RM690B0_RST_LOW_MS));
        if (gpio_set_level((gpio_num_t)OWO_PIN_DISP_RST, 1) != ESP_OK) return OWO_ERR_STORAGE;
        vTaskDelay(pdMS_TO_TICKS(RM690B0_RST_POST_MS));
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

    /* RM690B0 init sequence (BV6804 SWIRE 0x5A/0x5B omitted per ADR-0011). */
    static const uint8_t p_fe20[] = {0x20u};
    static const uint8_t p_260a[] = {0x0Au};
    static const uint8_t p_2480[] = {0x80u};
    static const uint8_t p_fe00[] = {0x00u};
    static const uint8_t p_3630[] = {0x30u};
    static const uint8_t p_3a55[] = {0x55u};
    static const uint8_t p_3500[] = {0x00u};
    static const uint8_t p_5100[] = {0x00u};

    if (qspi_write_cmd(RM690B0_DCS_CMD_PAGE, p_fe20, 1u) != OWO_OK ||
        qspi_write_cmd(0x26u, p_260a, 1u) != OWO_OK ||
        qspi_write_cmd(0x24u, p_2480, 1u) != OWO_OK ||
        qspi_write_cmd(RM690B0_DCS_CMD_PAGE, p_fe00, 1u) != OWO_OK ||
        qspi_write_cmd(RM690B0_DCS_MADCTL, p_3630, 1u) != OWO_OK ||
        qspi_write_cmd(RM690B0_DCS_COLMOD, p_3a55, 1u) != OWO_OK ||
        qspi_write_cmd(RM690B0_DCS_TEON, p_3500, 1u) != OWO_OK ||
        qspi_write_cmd(RM690B0_DCS_WRDISBV, p_5100, 1u) != OWO_OK ||
        qspi_write_cmd(RM690B0_DCS_SLPOUT, NULL, 0u) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }

    if (OWO_PIN_DISP_EL_EN != OWO_PIN_NC) {
        if (gpio_set_level((gpio_num_t)OWO_PIN_DISP_EL_EN, 1) != ESP_OK) {
            return OWO_ERR_STORAGE;
        }
    }
    vTaskDelay(pdMS_TO_TICKS(RM690B0_EL_SETTLE_MS));

    s_dma_strip = heap_caps_calloc(1u, RM690B0_DMA_STRIP_BYTES, MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL);
    if (s_dma_strip == NULL) {
        return OWO_ERR_OVERFLOW;
    }

    /* Flush true-black GRAM in even 30-line strips before DISPON. */
    for (uint16_t y = 0u; y < OWO_DISPLAY_HEIGHT; y = (uint16_t)(y + RM690B0_DMA_STRIP_LINES)) {
        owo_rect_t strip = {0u, y, OWO_DISPLAY_WIDTH, RM690B0_DMA_STRIP_LINES};
        owo_rm690b0_window_t win;
        owo_error_t err = owo_rm690b0_align_window(strip, &win);
        if (err != OWO_OK) return err;
        err = qspi_set_window(&win);
        if (err != OWO_OK) return err;
        err = qspi_write_pixels_quad_dma(s_dma_strip, RM690B0_DMA_STRIP_BYTES);
        if (err != OWO_OK) return err;
    }

    if (qspi_write_cmd(RM690B0_DCS_DISPON, NULL, 0u) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }
    if (rm690b0_qspi_set_brightness(initial_brightness) != OWO_OK) {
        return OWO_ERR_STORAGE;
    }

    if (OWO_PIN_DISP_TE != OWO_PIN_NC) {
        s_te_sem = xSemaphoreCreateBinary();
        if (s_te_sem == NULL) {
            return OWO_ERR_OVERFLOW;
        }
        gpio_config_t te_io = {
            .pin_bit_mask = 1ULL << (uint32_t)OWO_PIN_DISP_TE,
            .mode = GPIO_MODE_INPUT,
            .pull_up_en = GPIO_PULLUP_DISABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type = GPIO_INTR_POSEDGE,
        };
        if (gpio_config(&te_io) != ESP_OK) {
            return OWO_ERR_STORAGE;
        }
        esp_err_t isr_err = gpio_install_isr_service(0);
        if (isr_err != ESP_OK && isr_err != ESP_ERR_INVALID_STATE) {
            return OWO_ERR_STORAGE;
        }
        if (gpio_isr_handler_add((gpio_num_t)OWO_PIN_DISP_TE, te_gpio_isr_handler, NULL) != ESP_OK) {
            return OWO_ERR_STORAGE;
        }
    }

    ESP_LOGI(TAG, "RM690B0 initialized (%s, %d MHz QSPI)", OWO_BOARD_NAME, CONFIG_OWO_QSPI_CLOCK_MHZ);
    return OWO_OK;
}

owo_error_t rm690b0_qspi_set_brightness(uint8_t brightness) {
    return qspi_write_cmd(RM690B0_DCS_WRDISBV, &brightness, 1u);
}

owo_error_t rm690b0_qspi_push_window(
    const owo_pixel_push_header_t *header,
    const owo_rm690b0_window_t *window,
    const uint8_t *pixel_data,
    size_t pixel_len) {
    if (header == NULL || window == NULL || pixel_data == NULL || pixel_len == 0u || s_dma_strip == NULL) {
        return OWO_ERR_INVALID_ARG;
    }

    size_t expected_pixels = (size_t)header->w * (size_t)header->h;
    size_t decoded_bytes = expected_pixels * 2u;
    if (decoded_bytes > RM690B0_DMA_STRIP_BYTES) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }

    if (header->encoding == OWO_PIXEL_ENC_RGB565_RAW) {
        if (pixel_len != decoded_bytes) {
            return OWO_ERR_FRAMING;
        }
        memcpy(s_dma_strip, pixel_data, decoded_bytes);
    } else if (header->encoding == OWO_PIXEL_ENC_RGB565_RLE) {
        owo_error_t rle_err = owo_rgb565_rle_decode(
            pixel_data, pixel_len, expected_pixels, s_dma_strip, RM690B0_DMA_STRIP_BYTES);
        if (rle_err != OWO_OK) {
            return rle_err;
        }
    } else {
        return OWO_ERR_UNSUPPORTED_FORMAT;
    }

    if ((header->flags & 0x01u) != 0u && s_te_sem != NULL) {
        /* Drain any stale VSYNC edge so we synchronize cleanly to the NEXT rising TE pulse. */
        (void)xSemaphoreTake(s_te_sem, 0);
        (void)xSemaphoreTake(s_te_sem, pdMS_TO_TICKS(RM690B0_TE_WAIT_TIMEOUT_MS));
    }

    owo_error_t err = qspi_set_window(window);
    if (err != OWO_OK) {
        return err;
    }
    return qspi_write_pixels_quad_dma(s_dma_strip, decoded_bytes);
}

owo_error_t rm690b0_qspi_power_off(void) {
    owo_error_t first_err = OWO_OK;
    if (s_spi_dev != NULL) {
        owo_error_t e1 = qspi_write_cmd(RM690B0_DCS_DISPOFF, NULL, 0u);
        owo_error_t e2 = qspi_write_cmd(RM690B0_DCS_SLPIN, NULL, 0u);
        if (e1 != OWO_OK) first_err = e1;
        else if (e2 != OWO_OK) first_err = e2;
    }
    if (OWO_PIN_DISP_EL_EN != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_EL_EN, 0);
        vTaskDelay(pdMS_TO_TICKS(RM690B0_EL_SETTLE_MS));
    }
    if (s_spi_dev != NULL) {
        (void)spi_bus_remove_device(s_spi_dev);
        s_spi_dev = NULL;
        (void)spi_bus_free(SPI2_HOST);
    }
    /* Drive QSPI lines and RST LOW before dropping VDD_EN to prevent back-powering ESD diodes. */
    (void)hold_qspi_pins_low();
    if (OWO_PIN_DISP_RST != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_RST, 0);
    }
    if (OWO_PIN_DISP_VDD_EN != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_VDD_EN, 0);
    }
    return first_err;
}

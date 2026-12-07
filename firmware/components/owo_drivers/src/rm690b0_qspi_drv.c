#include "rm690b0_qspi_drv.h"

#include <string.h>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/spi_master.h"
#include "esp_err.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

#include "owo_driver_core.h"
#include "owo_gpio_util.h"
#include "owo_pins.h"

static const char *TAG = "rm690b0_qspi";

/* RM690B0 QSPI transport opcodes (PROG-051). */
#define RM690B0_OPCODE_WRITE_CMD    0x02u
#define RM690B0_OPCODE_WRITE_QUAD   0x32u
#define RM690B0_ADDR_RAMWR          0x002C00u

/* Sec 8.4 timing constants (ms). */
#define RM690B0_VDD_SETTLE_MS       15u
#define RM690B0_RST_LOW_MS          15u
#define RM690B0_RST_POST_MS         25u
#define RM690B0_EL_SETTLE_MS        120u
#define RM690B0_TE_WAIT_TIMEOUT_MS  20u

_Static_assert(
    RM690B0_EL_SETTLE_MS >= 120u,
    "RM690B0 Sec 8.4 requires >= 120 ms EL power-on/off settle time");

/* Waveshare V2 TCA9554 I2C expander registers. */
#define TCA9554_I2C_ADDR            0x20u
#define TCA9554_REG_OUTPUT          0x01u
#define TCA9554_REG_CONFIG          0x03u
#define TCA9554_EXIO0_MASK          0x01u
#define TCA9554_I2C_TIMEOUT_MS      100

/* Even divisor of OWO_DISPLAY_HEIGHT (450 / 18 = 25 strips) satisfying 2-px alignment and ESP32-S3 SPI2 DMA ceiling. */
#define RM690B0_DMA_STRIP_LINES     OWO_DISPLAY_STRIP_LINES_DEFAULT
#define RM690B0_DMA_STRIP_BYTES     OWO_DISPLAY_STRIP_BYTES_DEFAULT

_Static_assert(
    (RM690B0_DMA_STRIP_LINES % 2u) == 0u && (OWO_DISPLAY_HEIGHT % RM690B0_DMA_STRIP_LINES) == 0u,
    "RM690B0 DMA strip height must be even and evenly divide OWO_DISPLAY_HEIGHT");
_Static_assert(
    RM690B0_DMA_STRIP_BYTES <= 32768u,
    "ESP32-S3 SPI2 DMA ceiling is 32,768 B (18-bit SPI_MS_DATA_BITLEN)");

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
    uint8_t caset[4];
    uint8_t raset[4];
    owo_error_t err = owo_rm690b0_encode_caset_raset(win, caset, raset);
    if (err != OWO_OK) {
        return err;
    }
    err = qspi_write_cmd(OWO_RM690B0_DCS_CASET, caset, sizeof(caset));
    if (err != OWO_OK) {
        return err;
    }
    return qspi_write_cmd(OWO_RM690B0_DCS_RASET, raset, sizeof(raset));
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

static void qspi_wait_te_vsync(void) {
    if (s_te_sem != NULL) {
        /* Drain any stale VSYNC edge so we synchronize cleanly to the NEXT rising TE pulse. */
        (void)xSemaphoreTake(s_te_sem, 0);
        (void)xSemaphoreTake(s_te_sem, pdMS_TO_TICKS(RM690B0_TE_WAIT_TIMEOUT_MS));
    }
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
            tca9554_read_reg(dev, TCA9554_REG_OUTPUT, &out_val) != OWO_OK) {
            res = OWO_ERR_STORAGE;
        } else {
            uint8_t next_cfg = (uint8_t)(cfg_val & (uint8_t)~TCA9554_EXIO0_MASK);
            uint8_t out_low = (uint8_t)(out_val & (uint8_t)~TCA9554_EXIO0_MASK);
            uint8_t out_high = (uint8_t)(out_val | TCA9554_EXIO0_MASK);
            /* Preset OUTPUT LOW before enabling output driver to prevent a HIGH glitch on EXIO0. */
            if (tca9554_write_reg(dev, TCA9554_REG_OUTPUT, out_low) != OWO_OK ||
                tca9554_write_reg(dev, TCA9554_REG_CONFIG, next_cfg) != OWO_OK) {
                res = OWO_ERR_STORAGE;
            } else {
                vTaskDelay(pdMS_TO_TICKS(RM690B0_RST_LOW_MS));
                if (tca9554_write_reg(dev, TCA9554_REG_OUTPUT, out_high) != OWO_OK) {
                    res = OWO_ERR_STORAGE;
                } else {
                    vTaskDelay(pdMS_TO_TICKS(RM690B0_RST_POST_MS));
                }
            }
        }
        (void)i2c_master_bus_rm_device(dev);
    }
    (void)i2c_del_master_bus(bus);
    return res;
}
#endif

static void cleanup_partial_init(void) {
    if (s_te_sem != NULL) {
        vSemaphoreDelete(s_te_sem);
        s_te_sem = NULL;
    }
    if (s_dma_strip != NULL) {
        heap_caps_free(s_dma_strip);
        s_dma_strip = NULL;
    }
    if (s_spi_dev != NULL) {
        (void)spi_bus_remove_device(s_spi_dev);
        s_spi_dev = NULL;
        (void)spi_bus_free(SPI2_HOST);
    }
}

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
        .data4_io_num = -1,
        .data5_io_num = -1,
        .data6_io_num = -1,
        .data7_io_num = -1,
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
        (void)spi_bus_free(SPI2_HOST);
        return OWO_ERR_STORAGE;
    }

    size_t cmd_count = 0u;
    const owo_rm690b0_init_cmd_t *cmds = owo_rm690b0_init_sequence(&cmd_count);
    for (size_t i = 0u; i < cmd_count; i++) {
        const uint8_t *p = (cmds[i].param_len > 0u) ? &cmds[i].param : NULL;
        if (qspi_write_cmd(cmds[i].cmd, p, cmds[i].param_len) != OWO_OK) {
            cleanup_partial_init();
            return OWO_ERR_STORAGE;
        }
    }

    if (OWO_PIN_DISP_EL_EN != OWO_PIN_NC) {
        if (gpio_set_level((gpio_num_t)OWO_PIN_DISP_EL_EN, 1) != ESP_OK) {
            cleanup_partial_init();
            return OWO_ERR_STORAGE;
        }
    }
    vTaskDelay(pdMS_TO_TICKS(RM690B0_EL_SETTLE_MS));

    s_dma_strip = heap_caps_calloc(1u, RM690B0_DMA_STRIP_BYTES, MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL);
    if (s_dma_strip == NULL) {
        cleanup_partial_init();
        return OWO_ERR_OVERFLOW;
    }

    /* Flush true-black GRAM in even 18-line strips before DISPON. */
    for (uint16_t y = 0u; y < OWO_DISPLAY_HEIGHT; y = (uint16_t)(y + RM690B0_DMA_STRIP_LINES)) {
        owo_rect_t strip = {0u, y, OWO_DISPLAY_WIDTH, RM690B0_DMA_STRIP_LINES};
        owo_rm690b0_window_t win;
        owo_error_t err = owo_rm690b0_align_window(strip, &win);
        if (err != OWO_OK ||
            (err = qspi_set_window(&win)) != OWO_OK ||
            (err = qspi_write_pixels_quad_dma(s_dma_strip, RM690B0_DMA_STRIP_BYTES)) != OWO_OK) {
            cleanup_partial_init();
            return err;
        }
    }

    if (qspi_write_cmd(OWO_RM690B0_DCS_DISPON, NULL, 0u) != OWO_OK ||
        rm690b0_qspi_set_brightness(initial_brightness) != OWO_OK) {
        cleanup_partial_init();
        return OWO_ERR_STORAGE;
    }

    if (OWO_PIN_DISP_TE != OWO_PIN_NC) {
        s_te_sem = xSemaphoreCreateBinary();
        if (s_te_sem == NULL) {
            cleanup_partial_init();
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
            cleanup_partial_init();
            return OWO_ERR_STORAGE;
        }
        esp_err_t isr_err = gpio_install_isr_service(0);
        if (isr_err != ESP_OK && isr_err != ESP_ERR_INVALID_STATE) {
            cleanup_partial_init();
            return OWO_ERR_STORAGE;
        }
        if (gpio_isr_handler_add((gpio_num_t)OWO_PIN_DISP_TE, te_gpio_isr_handler, NULL) != ESP_OK) {
            cleanup_partial_init();
            return OWO_ERR_STORAGE;
        }
    }

    ESP_LOGI(TAG, "RM690B0 initialized (%s, %d MHz QSPI)", OWO_BOARD_NAME, CONFIG_OWO_QSPI_CLOCK_MHZ);
    return OWO_OK;
}

owo_error_t rm690b0_qspi_set_brightness(uint8_t brightness) {
    return qspi_write_cmd(OWO_RM690B0_DCS_WRDISBV, &brightness, 1u);
}

static owo_error_t qspi_push_strip_no_te(
    void *ctx,
    const owo_pixel_push_header_t *header,
    const owo_rm690b0_window_t *window,
    const uint8_t *pixel_data,
    size_t pixel_len) {
    (void)ctx;
    (void)header;
    if (window == NULL || pixel_data == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    owo_error_t err = qspi_set_window(window);
    if (err != OWO_OK) {
        return err;
    }
    return qspi_write_pixels_quad_dma(pixel_data, pixel_len);
}

owo_error_t rm690b0_qspi_push_window(
    const owo_pixel_push_header_t *header,
    const owo_rm690b0_window_t *window,
    const uint8_t *pixel_data,
    size_t pixel_len) {
    if (window == NULL || s_dma_strip == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    size_t decoded_bytes = 0u;
    owo_error_t prep_err = owo_rm690b0_prepare_window_payload(
        header, pixel_data, pixel_len, s_dma_strip, RM690B0_DMA_STRIP_BYTES, &decoded_bytes);
    if (prep_err != OWO_OK) {
        return prep_err;
    }
    if ((header->flags & OWO_PIXEL_FLAG_FLUSH) != 0u) {
        qspi_wait_te_vsync();
    }
    return qspi_push_strip_no_te(NULL, header, window, s_dma_strip, decoded_bytes);
}

owo_error_t rm690b0_qspi_render_scene(
    const owo_avatar_sm_t *avatar_sm,
    const owo_status_card_t *status_card) {
    if (s_dma_strip == NULL || s_spi_dev == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    /* Synchronize to TE VSYNC once BEFORE strip 0 so all 25 strips land tear-free. */
    qspi_wait_te_vsync();
    return owo_display_composite_scene(
        avatar_sm,
        status_card,
        s_dma_strip,
        RM690B0_DMA_STRIP_BYTES,
        RM690B0_DMA_STRIP_LINES,
        qspi_push_strip_no_te,
        NULL);
}

owo_error_t rm690b0_qspi_power_off(void) {
    owo_error_t first_err = OWO_OK;
    if (s_spi_dev != NULL) {
        owo_error_t e1 = qspi_write_cmd(OWO_RM690B0_DCS_DISPOFF, NULL, 0u);
        owo_error_t e2 = qspi_write_cmd(OWO_RM690B0_DCS_SLPIN, NULL, 0u);
        if (e1 != OWO_OK) first_err = e1;
        else if (e2 != OWO_OK) first_err = e2;
    }
    if (OWO_PIN_DISP_EL_EN != OWO_PIN_NC) {
        (void)gpio_set_level((gpio_num_t)OWO_PIN_DISP_EL_EN, 0);
        vTaskDelay(pdMS_TO_TICKS(RM690B0_EL_SETTLE_MS));
    }
    cleanup_partial_init();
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

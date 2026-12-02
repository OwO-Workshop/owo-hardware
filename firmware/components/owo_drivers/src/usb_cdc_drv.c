#include "usb_cdc_drv.h"

#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "tinyusb.h"
#include "tusb.h"
#include "tusb_cdc_acm.h"

#include "owo_driver_core.h"

static const char *TAG = "usb_cdc";

#define OWO_USB_CDC_BUF_SIZE     4608u
#define OWO_USB_CDC_FLUSH_TMO_MS 100u

static volatile bool s_dtr_connected = false;

static void cdc_line_state_changed_cb(int itf, cdcacm_event_t *event) {
    (void)itf;
    s_dtr_connected = event->line_state_changed_data.dtr;
}

static size_t esp_cdc_write_queue(void *ctx, const uint8_t *data, size_t len) {
    (void)ctx;
    return tinyusb_cdcacm_write_queue(TINYUSB_CDC_ACM_0, data, len);
}

static bool esp_cdc_write_flush(void *ctx) {
    (void)ctx;
    return tinyusb_cdcacm_write_flush(TINYUSB_CDC_ACM_0, pdMS_TO_TICKS(OWO_USB_CDC_FLUSH_TMO_MS)) == ESP_OK;
}

static void esp_cdc_delay_ms(void *ctx, uint32_t ms) {
    (void)ctx;
    vTaskDelay(pdMS_TO_TICKS(ms));
}

owo_error_t usb_cdc_drv_init(void) {
    const tinyusb_config_t tusb_cfg = {
        .external_phy = false,
    };
    if (tinyusb_driver_install(&tusb_cfg) != ESP_OK) {
        ESP_LOGE(TAG, "tinyusb_driver_install failed");
        return OWO_ERR_STORAGE;
    }

    tinyusb_config_cdcacm_t acm_cfg = {
        .usb_dev = TINYUSB_USBDEV_0,
        .cdc_port = TINYUSB_CDC_ACM_0,
        .rx_unread_buf_sz = OWO_USB_CDC_BUF_SIZE,
        .callback_rx = NULL,
        .callback_line_state_changed = cdc_line_state_changed_cb,
    };
    if (tusb_cdc_acm_init(&acm_cfg) != ESP_OK) {
        ESP_LOGE(TAG, "tusb_cdc_acm_init failed");
        return OWO_ERR_STORAGE;
    }

    ESP_LOGI(TAG, "Native USB CDC-ACM (Port 2) initialized; awaiting host enumeration");
    return OWO_OK;
}

bool usb_cdc_drv_is_enumerated(void) {
    /* Strictly tracks real TinyUSB host mount so 3rd TPS2553 soft-start stays post-enumeration (ADR-0011). */
    return tud_mounted();
}

bool usb_cdc_drv_is_connected(void) {
    return s_dtr_connected;
}

size_t usb_cdc_drv_read(uint8_t *buf, size_t max_len) {
    if (buf == NULL || max_len == 0u) {
        return 0u;
    }
    size_t rx_size = 0u;
    if (tinyusb_cdcacm_read(TINYUSB_CDC_ACM_0, buf, max_len, &rx_size) != ESP_OK) {
        return 0u;
    }
    return rx_size;
}

owo_error_t usb_cdc_drv_write_flush(const uint8_t *data, size_t len) {
    owo_usb_cdc_tx_ops_t ops = {
        .ctx = NULL,
        .write_queue = esp_cdc_write_queue,
        .write_flush = esp_cdc_write_flush,
        .delay_ms = esp_cdc_delay_ms,
    };
    return owo_usb_cdc_write_all(data, len, &ops);
}

#ifndef USB_CDC_DRV_H
#define USB_CDC_DRV_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Initializes ESP32-S3 native USB CDC-ACM (Hub Port 2) for Open Wire Protocol / WebSerial. */
owo_error_t usb_cdc_drv_init(void);

/** Returns true once USB host has enumerated Port 2 CDC. */
bool usb_cdc_drv_is_enumerated(void);

/** Returns true while host terminal / WebSerial DTR is connected. */
bool usb_cdc_drv_is_connected(void);

/** Non-blocking read of available CDC RX bytes; returns number of bytes read. */
size_t usb_cdc_drv_read(uint8_t *buf, size_t max_len);

/** Writes a complete COBS+0x00 wire frame and flushes CDC TX FIFO. */
owo_error_t usb_cdc_drv_write_flush(const uint8_t *data, size_t len);

#ifdef __cplusplus
}
#endif

#endif /* USB_CDC_DRV_H */

#ifndef RM690B0_QSPI_DRV_H
#define RM690B0_QSPI_DRV_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_display_core.h"
#include "owo_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Initializes SPI2 QSPI bus (40 MHz default), executes RM690B0 Sec 8.4 power-on sequence
 * (or TCA9554 EXIO0 reset on Waveshare 2.41 Dev), clears GRAM to true black in even 18-line
 * strips, enables TE rising-edge interrupt, and allocates the internal SRAM DMA staging strip.
 */
owo_error_t rm690b0_qspi_init(uint8_t initial_brightness);

/** Sets AMOLED native brightness via MIPI DCS 0x51 (WRDISBV, 0..255). */
owo_error_t rm690b0_qspi_set_brightness(uint8_t brightness);

/** Pushes an already-validated 2-px aligned window + RGB565 pixel payload over QSPI DMA. */
owo_error_t rm690b0_qspi_push_window(
    const owo_pixel_push_header_t *header,
    const owo_rm690b0_window_t *window,
    const uint8_t *pixel_data,
    size_t pixel_len);

/**
 * Composites and pushes the active Avatar State / Status Card scene across the full 600x450
 * AMOLED using the driver's 18-line internal DMA strip buffer and TE VSYNC flush on the final strip.
 */
owo_error_t rm690b0_qspi_render_scene(
    const owo_avatar_sm_t *avatar_sm,
    const owo_status_card_t *status_card);

/** Executes clean RM690B0 Sec 8.4 power-off sequence (DISPOFF -> SLPIN -> EL_EN LOW -> 120ms -> VDD_EN LOW). */
owo_error_t rm690b0_qspi_power_off(void);

#ifdef __cplusplus
}
#endif

#endif /* RM690B0_QSPI_DRV_H */

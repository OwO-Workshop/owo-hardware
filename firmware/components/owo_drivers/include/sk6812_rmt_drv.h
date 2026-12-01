#ifndef SK6812_RMT_DRV_H
#define SK6812_RMT_DRV_H

#include "owo_error.h"
#include "owo_rgb_budget.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Initializes ESP32-S3 RMT TX channel on OWO_PIN_RGB_DATA driving 6x SK6812MINI-E via SN74LV1T34DBVR. */
owo_error_t sk6812_rmt_init(void);

/**
 * Transmits a 6-LED RGB frame (GRB byte order for SK6812MINI-E).
 * Re-applies hard <=200 mA safety cap immediately before DMA transmit as defense-in-depth.
 */
owo_error_t sk6812_rmt_write_frame(const owo_rgb_frame_t *frame, uint16_t cap_ma);

#ifdef __cplusplus
}
#endif

#endif /* SK6812_RMT_DRV_H */

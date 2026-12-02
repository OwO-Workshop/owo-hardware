#ifndef MAX98357_I2S_DRV_H
#define MAX98357_I2S_DRV_H

#include <stdbool.h>
#include <stdint.h>

#include "owo_audio_dsp.h"
#include "owo_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Configures AUDIO_PWR_EN (3rd TI TPS2553DBVR soft-start, LOW at boot),
 * AUDIO_SD_MODE (LOW = 0.6 uA shutdown), I2S0 TX peripheral, 300 Hz Butterworth HPF,
 * and mutex-guarded non-blocking playback task.
 */
owo_error_t max98357_i2s_init(owo_audio_sequencer_t *shared_sequencer);

/** Drives hardware GPIO outputs to match the pure sequencer state (call under sequencer lock). */
void max98357_i2s_sync_power_gpios(const owo_audio_sequencer_t *sequencer);

/** Thread-safe notification that USB enumeration completed, starting TPS2553 soft-start. */
owo_error_t max98357_i2s_on_usb_enumerated(uint32_t now_ms);

/** Thread-safe periodic tick advancing TPS2553 soft-start settle timer and syncing GPIOs. */
owo_error_t max98357_i2s_tick(uint32_t now_ms);

/** Thread-safe query returning true iff the audio rail has settled and is ready to play. */
bool max98357_i2s_is_rail_ready(void);

/** Queues non-blocking playback of a built-in Foley cue or uploaded SPIFFS .wav through the 300 Hz HPF pipeline. */
owo_error_t max98357_i2s_play_clip(const char *clip_id, uint8_t volume_percent);

/**
 * Stops playback, pulls MAX98357A SD_MODE LOW, and waits synchronously until the playback
 * task has closed its SPIFFS FILE* and disabled I2S (safe to follow with esp_spiffs_format).
 */
void max98357_i2s_stop(void);

/** Thread-safe query returning true while an audio burst is actively streaming over I2S DMA. */
bool max98357_i2s_is_active(void);

#ifdef __cplusplus
}
#endif

#endif /* MAX98357_I2S_DRV_H */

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
 * AUDIO_SD_MODE (LOW = 0.6 uA shutdown), I2S0 TX peripheral, and 300 Hz Butterworth HPF.
 */
owo_error_t max98357_i2s_init(owo_audio_sequencer_t *shared_sequencer);

/** Drives hardware GPIO outputs to match the pure sequencer state (call after sequencer tick/events). */
void max98357_i2s_sync_power_gpios(const owo_audio_sequencer_t *sequencer);

/** Queues non-blocking playback of a built-in Foley cue or uploaded SPIFFS .wav through the 300 Hz HPF pipeline. */
owo_error_t max98357_i2s_play_clip(const char *clip_id, uint8_t volume_percent);

/** Immediately stops playback and pulls MAX98357A SD_MODE LOW. */
void max98357_i2s_stop(void);

/** Returns true while an audio burst is actively streaming over I2S DMA. */
bool max98357_i2s_is_active(void);

#ifdef __cplusplus
}
#endif

#endif /* MAX98357_I2S_DRV_H */

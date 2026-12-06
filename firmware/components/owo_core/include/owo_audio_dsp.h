#ifndef OWO_AUDIO_DSP_H
#define OWO_AUDIO_DSP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Locked ADR-0011 V3 high-pass cutoff matching Same Sky CES-693118-34L200 F0 = 300 Hz. */
#define OWO_AUDIO_HPF_CUTOFF_HZ 300.0f

/** Default native DSP sample rate in Hz (MAX98357A nominal Music Mode LRCLK rate). */
#define OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ 48000u

/** Hardware gain strap on MAX98357AETE+T (0 ohm R_GAIN -> 6 dB = 1.61 W, 0% clip into 4 ohm). */
#define OWO_AUDIO_HW_GAIN_DB 6u

/** Minimum settling delay after enabling 3rd TI TPS2553DBVR soft-start load switch (ms). */
#define OWO_AUDIO_SOFT_START_SETTLE_MS 20u

/** Maximum master volume percent. */
#define OWO_AUDIO_VOLUME_MAX 100u

/** Default gift-ready master volume percent. */
#define OWO_AUDIO_VOLUME_DEFAULT 70u

/** Soft-clip limiter threshold (linear full-scale fraction, ~-1.0 dBFS ceiling for 0% hard clip). */
#define OWO_AUDIO_LIMITER_THRESHOLD 0.89125f

/** Maximum uploaded asset / Foley WAV file size in bytes (256 KiB). */
#define OWO_AUDIO_MAX_WAV_BYTES (256u * 1024u)

/** Maximum WAV header prefix bytes inspected during upload and playback (matches upload chunk max). */
#define OWO_AUDIO_WAV_HEADER_MAX_BYTES 2048u

/** 2nd-order Direct Form II Transposed biquad filter state (pure float math). */
typedef struct {
    float b0;
    float b1;
    float b2;
    float a1;
    float a2;
    float z1;
    float z2;
} owo_biquad_hpf_t;

/** Audio power sequencing states for 3rd TPS2553DBVR + MAX98357AETE+T SD_MODE. */
typedef enum {
    OWO_AUDIO_PWR_OFF = 0,
    OWO_AUDIO_PWR_SOFT_STARTING = 1,
    OWO_AUDIO_PWR_READY_MUTED = 2,
    OWO_AUDIO_PWR_ACTIVE = 3,
    OWO_AUDIO_PWR_FAULT = 4,
} owo_audio_power_state_t;

/** Pure state machine enforcing TPS2553DBVR soft-start BEFORE MAX98357A I2S/SD_MODE enable. */
typedef struct {
    owo_audio_power_state_t state;
    bool has_soft_start_switch;
    uint32_t soft_start_begin_ms;
    bool rail_en_gpio_high;
    bool sd_mode_gpio_high;
    bool i2s_clock_enabled;
} owo_audio_sequencer_t;

/** Parsed RIFF/WAVE PCM metadata. */
typedef struct {
    uint32_t sample_rate_hz;
    uint16_t num_channels;
    uint16_t bits_per_sample;
    uint32_t pcm_data_offset;
    uint32_t pcm_data_bytes;
} owo_wav_info_t;

/**
 * Designs a 2nd-order Butterworth high-pass biquad (Q = 1/sqrt(2)) at `cutoff_hz`.
 * Rejects NaN, invalid sample rates, or cutoff >= 0.45 * sample_rate with OWO_ERR_INVALID_ARG.
 */
owo_error_t owo_biquad_hpf_init(
    owo_biquad_hpf_t *filter,
    uint32_t sample_rate_hz,
    float cutoff_hz);

/** Resets biquad delay registers to zero without altering coefficients. */
void owo_biquad_hpf_reset(owo_biquad_hpf_t *filter);

/** Processes one normalized float sample through the 300 Hz HPF biquad. */
float owo_biquad_hpf_process_sample(owo_biquad_hpf_t *filter, float input_sample);

/**
 * Smoothly limits a normalized sample so output stays strictly within [-1.0, +1.0]
 * with soft saturation above OWO_AUDIO_LIMITER_THRESHOLD (0% harsh digital clipping).
 */
float owo_audio_soft_limit(float sample);

/**
 * Processes an int16 PCM mono block in-place through:
 * 1) mute / volume scaling (0..100),
 * 2) mandatory 300 Hz 2nd-order Butterworth HPF,
 * 3) soft-clip headroom limiter.
 */
owo_error_t owo_audio_process_pcm16_block(
    owo_biquad_hpf_t *filter,
    int16_t *samples,
    size_t sample_count,
    uint8_t volume_percent,
    bool muted);

/**
 * Validates a RIFF/WAVE header prefix (`header_buf[0..header_buf_len)`) against the full file
 * length `total_file_bytes` (which may exceed `header_buf_len` for streaming file/chunk reads).
 * Enforces uncompressed PCM (format 1), mono (1 ch), 16-bit, MAX98357A-supported sample rate
 * (16000, 32000, 44100, or 48000 Hz), and complete data chunk within `total_file_bytes`.
 */
owo_error_t owo_wav_parse_header(
    const uint8_t *header_buf,
    size_t header_buf_len,
    size_t total_file_bytes,
    owo_wav_info_t *info_out);

/** Initializes the 3rd TPS2553DBVR + MAX98357A sequencer safely with all outputs LOW. */
void owo_audio_sequencer_init(owo_audio_sequencer_t *seq, bool has_soft_start_switch);

/** Notifies sequencer that USB enumeration completed, beginning TPS2553 soft-start. */
owo_error_t owo_audio_sequencer_on_usb_enumerated(
    owo_audio_sequencer_t *seq,
    uint32_t now_ms);

/** Advances soft-start timer; transitions SOFT_STARTING -> READY_MUTED after settle window. */
owo_error_t owo_audio_sequencer_tick(owo_audio_sequencer_t *seq, uint32_t now_ms);

/** Requests active I2S + SD_MODE playback; fails with OWO_ERR_AUDIO_NOT_READY if rail unsettled. */
owo_error_t owo_audio_sequencer_begin_playback(owo_audio_sequencer_t *seq);

/** Mutes SD_MODE LOW (0.6 uA shutdown) and stops I2S clocks while keeping rail ready. */
owo_error_t owo_audio_sequencer_end_playback(owo_audio_sequencer_t *seq);

/** Records a TPS2553 over-current fault, immediately dropping SD_MODE, I2S, and rail enable. */
void owo_audio_sequencer_on_fault(owo_audio_sequencer_t *seq);

/** Returns true iff audio rail has settled and is ready to play (muted or active). */
bool owo_audio_sequencer_is_ready(const owo_audio_sequencer_t *seq);

#ifdef __cplusplus
}
#endif

#endif /* OWO_AUDIO_DSP_H */

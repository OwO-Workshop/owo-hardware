#include "owo_audio_dsp.h"

#include <math.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

/* Butterworth Q = 1 / sqrt(2) for maximally flat 2nd-order passband. */
#define OWO_BUTTERWORTH_Q 0.70710678118654752440

#define OWO_WAV_MIN_HEADER_BYTES 44u
#define OWO_WAV_FORMAT_PCM 1u

static uint16_t read_u16_le(const uint8_t *p) {
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8u));
}

static uint32_t read_u32_le(const uint8_t *p) {
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8u) |
           ((uint32_t)p[2] << 16u) |
           ((uint32_t)p[3] << 24u);
}

static bool owo_wav_sample_rate_supported(uint32_t rate_hz) {
    return rate_hz == 16000u ||
           rate_hz == 22050u ||
           rate_hz == 24000u ||
           rate_hz == 44100u ||
           rate_hz == 48000u;
}

owo_error_t owo_biquad_hpf_init(
    owo_biquad_hpf_t *filter,
    uint32_t sample_rate_hz,
    float cutoff_hz) {
    if (filter == NULL || sample_rate_hz == 0u || cutoff_hz <= 0.0f) {
        return OWO_ERR_INVALID_ARG;
    }
    /* Keep cutoff safely below Nyquist/2 for numerical stability and accurate frequency response. */
    if ((double)cutoff_hz >= 0.45 * (double)sample_rate_hz) {
        return OWO_ERR_INVALID_ARG;
    }

    const double omega = 2.0 * M_PI * (double)cutoff_hz / (double)sample_rate_hz;
    const double cos_w = cos(omega);
    const double sin_w = sin(omega);
    const double alpha = sin_w / (2.0 * OWO_BUTTERWORTH_Q);

    const double b0 = (1.0 + cos_w) * 0.5;
    const double b1 = -(1.0 + cos_w);
    const double b2 = (1.0 + cos_w) * 0.5;
    const double a0 = 1.0 + alpha;
    const double a1 = -2.0 * cos_w;
    const double a2 = 1.0 - alpha;

    filter->b0 = (float)(b0 / a0);
    filter->b1 = (float)(b1 / a0);
    filter->b2 = (float)(b2 / a0);
    filter->a1 = (float)(a1 / a0);
    filter->a2 = (float)(a2 / a0);
    filter->z1 = 0.0f;
    filter->z2 = 0.0f;
    filter->sample_rate_hz = sample_rate_hz;
    filter->cutoff_hz = cutoff_hz;
    return OWO_OK;
}

void owo_biquad_hpf_reset(owo_biquad_hpf_t *filter) {
    if (filter == NULL) {
        return;
    }
    filter->z1 = 0.0f;
    filter->z2 = 0.0f;
}

float owo_biquad_hpf_process_sample(owo_biquad_hpf_t *filter, float input_sample) {
    if (filter == NULL) {
        return 0.0f;
    }
    /* Direct Form II Transposed for minimal rounding error at low fc/fs ratios. */
    float output = filter->b0 * input_sample + filter->z1;
    filter->z1 = filter->b1 * input_sample - filter->a1 * output + filter->z2;
    filter->z2 = filter->b2 * input_sample - filter->a2 * output;
    return output;
}

float owo_audio_soft_limit(float sample) {
    const float threshold = OWO_AUDIO_LIMITER_THRESHOLD;
    const float headroom = 1.0f - threshold;
    float abs_val = fabsf(sample);
    if (abs_val <= threshold) {
        return sample;
    }
    /* Smooth hyperbolic soft-knee saturating asymptotically toward +/-1.0 (0% hard clip). */
    float excess = (abs_val - threshold) / headroom;
    float limited = threshold + headroom * tanhf(excess);
    return (sample < 0.0f) ? -limited : limited;
}

owo_error_t owo_audio_process_pcm16_block(
    owo_biquad_hpf_t *filter,
    int16_t *samples,
    size_t sample_count,
    uint8_t volume_percent,
    bool muted) {
    if (filter == NULL || (samples == NULL && sample_count > 0u)) {
        return OWO_ERR_INVALID_ARG;
    }
    if (volume_percent > OWO_AUDIO_VOLUME_MAX) {
        return OWO_ERR_INVALID_ARG;
    }
    if (muted || volume_percent == 0u) {
        if (sample_count > 0u) {
            memset(samples, 0, sample_count * sizeof(int16_t));
        }
        return OWO_OK;
    }

    const float gain = (float)volume_percent / (float)OWO_AUDIO_VOLUME_MAX;
    const float inv_scale = 1.0f / 32768.0f;

    for (size_t i = 0u; i < sample_count; i++) {
        float x = (float)samples[i] * inv_scale * gain;
        float hp = owo_biquad_hpf_process_sample(filter, x);
        float limited = owo_audio_soft_limit(hp);
        /* Clamping to int16 bounds after soft limiter is intentional saturation. */
        float scaled = limited * 32767.0f;
        if (scaled > 32767.0f) {
            samples[i] = 32767;
        } else if (scaled < -32768.0f) {
            samples[i] = -32768;
        } else {
            samples[i] = (int16_t)lrintf(scaled);
        }
    }
    return OWO_OK;
}

owo_error_t owo_wav_parse_header(
    const uint8_t *buffer,
    size_t buffer_length,
    owo_wav_info_t *info_out) {
    if (buffer == NULL || info_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (buffer_length < OWO_WAV_MIN_HEADER_BYTES || buffer_length > OWO_AUDIO_MAX_WAV_BYTES) {
        return OWO_ERR_FRAMING;
    }
    if (memcmp(buffer, "RIFF", 4) != 0 || memcmp(buffer + 8, "WAVE", 4) != 0) {
        return OWO_ERR_UNSUPPORTED_FORMAT;
    }

    bool found_fmt = false;
    bool found_data = false;
    owo_wav_info_t info;
    memset(&info, 0, sizeof(info));

    size_t offset = 12u;
    while (offset + 8u <= buffer_length) {
        const uint8_t *chunk = buffer + offset;
        uint32_t chunk_size = read_u32_le(chunk + 4);
        size_t data_pos = offset + 8u;
        if (chunk_size > buffer_length - data_pos) {
            return OWO_ERR_FRAMING;
        }

        if (memcmp(chunk, "fmt ", 4) == 0) {
            if (chunk_size < 16u) {
                return OWO_ERR_FRAMING;
            }
            uint16_t audio_format = read_u16_le(buffer + data_pos + 0u);
            uint16_t channels = read_u16_le(buffer + data_pos + 2u);
            uint32_t sample_rate = read_u32_le(buffer + data_pos + 4u);
            uint16_t bits_per_sample = read_u16_le(buffer + data_pos + 14u);
            if (audio_format != OWO_WAV_FORMAT_PCM ||
                channels != 1u ||
                bits_per_sample != 16u ||
                !owo_wav_sample_rate_supported(sample_rate)) {
                return OWO_ERR_UNSUPPORTED_FORMAT;
            }
            info.sample_rate_hz = sample_rate;
            info.num_channels = channels;
            info.bits_per_sample = bits_per_sample;
            found_fmt = true;
        } else if (memcmp(chunk, "data", 4) == 0) {
            if (chunk_size == 0u || (chunk_size % 2u) != 0u) {
                return OWO_ERR_FRAMING;
            }
            info.pcm_data_offset = (uint32_t)data_pos;
            info.pcm_data_bytes = chunk_size;
            found_data = true;
            break;
        }

        size_t padded_size = (size_t)chunk_size + ((size_t)chunk_size & 1u);
        if (padded_size > buffer_length - data_pos) {
            break;
        }
        offset = data_pos + padded_size;
    }

    if (!found_fmt || !found_data) {
        return OWO_ERR_FRAMING;
    }
    *info_out = info;
    return OWO_OK;
}

void owo_audio_sequencer_init(owo_audio_sequencer_t *seq, bool has_soft_start_switch) {
    if (seq == NULL) {
        return;
    }
    memset(seq, 0, sizeof(*seq));
    seq->state = OWO_AUDIO_PWR_OFF;
    seq->has_soft_start_switch = has_soft_start_switch;
    seq->usb_enumerated = false;
    seq->rail_en_gpio_high = false;
    seq->sd_mode_gpio_high = false;
    seq->i2s_clock_enabled = false;
}

owo_error_t owo_audio_sequencer_on_usb_enumerated(
    owo_audio_sequencer_t *seq,
    uint32_t now_ms) {
    if (seq == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (seq->state == OWO_AUDIO_PWR_FAULT) {
        return OWO_ERR_AUDIO_NOT_READY;
    }
    seq->usb_enumerated = true;
    if (!seq->has_soft_start_switch) {
        seq->state = OWO_AUDIO_PWR_READY_MUTED;
        seq->rail_en_gpio_high = false;
        seq->sd_mode_gpio_high = false;
        seq->i2s_clock_enabled = false;
        return OWO_OK;
    }
    if (seq->state == OWO_AUDIO_PWR_OFF) {
        seq->state = OWO_AUDIO_PWR_SOFT_STARTING;
        seq->soft_start_begin_ms = now_ms;
        seq->rail_en_gpio_high = true;
        seq->sd_mode_gpio_high = false;
        seq->i2s_clock_enabled = false;
    }
    return OWO_OK;
}

owo_error_t owo_audio_sequencer_tick(owo_audio_sequencer_t *seq, uint32_t now_ms) {
    if (seq == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (seq->state == OWO_AUDIO_PWR_SOFT_STARTING) {
        uint32_t elapsed = now_ms - seq->soft_start_begin_ms;
        if (elapsed >= OWO_AUDIO_SOFT_START_SETTLE_MS) {
            seq->state = OWO_AUDIO_PWR_READY_MUTED;
            seq->sd_mode_gpio_high = false;
            seq->i2s_clock_enabled = false;
        }
    }
    return OWO_OK;
}

owo_error_t owo_audio_sequencer_begin_playback(owo_audio_sequencer_t *seq) {
    if (seq == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (seq->state != OWO_AUDIO_PWR_READY_MUTED && seq->state != OWO_AUDIO_PWR_ACTIVE) {
        return OWO_ERR_AUDIO_NOT_READY;
    }
    seq->state = OWO_AUDIO_PWR_ACTIVE;
    seq->i2s_clock_enabled = true;
    seq->sd_mode_gpio_high = true;
    return OWO_OK;
}

owo_error_t owo_audio_sequencer_end_playback(owo_audio_sequencer_t *seq) {
    if (seq == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (seq->state == OWO_AUDIO_PWR_ACTIVE) {
        seq->state = OWO_AUDIO_PWR_READY_MUTED;
    }
    seq->sd_mode_gpio_high = false;
    seq->i2s_clock_enabled = false;
    return OWO_OK;
}

void owo_audio_sequencer_on_fault(owo_audio_sequencer_t *seq) {
    if (seq == NULL) {
        return;
    }
    seq->state = OWO_AUDIO_PWR_FAULT;
    seq->sd_mode_gpio_high = false;
    seq->i2s_clock_enabled = false;
    seq->rail_en_gpio_high = false;
}

bool owo_audio_sequencer_is_ready(const owo_audio_sequencer_t *seq) {
    if (seq == NULL) {
        return false;
    }
    return seq->state == OWO_AUDIO_PWR_READY_MUTED || seq->state == OWO_AUDIO_PWR_ACTIVE;
}

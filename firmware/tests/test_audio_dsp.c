#include "test_framework.h"
#include "owo_audio_dsp.h"

#include <math.h>
#include <stdlib.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static double measure_hpf_steady_state_rms_db(uint32_t sample_rate_hz, double freq_hz) {
    owo_biquad_hpf_t filter;
    if (owo_biquad_hpf_init(&filter, sample_rate_hz, OWO_AUDIO_HPF_CUTOFF_HZ) != OWO_OK) {
        return 999.0;
    }

    const size_t warmup = sample_rate_hz / 4u;
    const size_t measure = sample_rate_hz / 4u;
    double in_sq = 0.0;
    double out_sq = 0.0;
    for (size_t n = 0; n < warmup + measure; n++) {
        float x = (float)(0.5 * sin(2.0 * M_PI * freq_hz * (double)n / (double)sample_rate_hz));
        float y = owo_biquad_hpf_process_sample(&filter, x);
        if (n >= warmup) {
            in_sq += (double)x * (double)x;
            out_sq += (double)y * (double)y;
        }
    }
    double ratio = sqrt(out_sq / in_sq);
    return 20.0 * log10(ratio + 1e-12);
}

static bool test_hpf_300hz_attenuates_100hz_and_passes_1khz(void) {
    /* 2nd-order Butterworth HPF at fc = 300 Hz:
     * At 100 Hz (fc/3): theoretical gain = -10*log10(1 + 3^4) = -19.14 dB.
     * At 300 Hz (fc):   theoretical gain = -3.01 dB.
     * At 1000 Hz:       theoretical gain = -0.035 dB (unity passband).
     */
    double gain_100hz_db = measure_hpf_steady_state_rms_db(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 100.0);
    double gain_300hz_db = measure_hpf_steady_state_rms_db(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 300.0);
    double gain_1khz_db = measure_hpf_steady_state_rms_db(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 1000.0);

    OWO_ASSERT(gain_100hz_db < -17.0);
    OWO_ASSERT(gain_100hz_db > -21.5);
    OWO_ASSERT(gain_300hz_db < -2.5);
    OWO_ASSERT(gain_300hz_db > -3.6);
    OWO_ASSERT(gain_1khz_db > -0.5);
    OWO_ASSERT(gain_1khz_db < 0.2);

    /* Invalid parameters rejected. */
    owo_biquad_hpf_t bad;
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_biquad_hpf_init(&bad, 0u, 300.0f));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_biquad_hpf_init(&bad, 24000u, 0.0f));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_biquad_hpf_init(&bad, 24000u, 12000.0f));
    return true;
}

static bool test_soft_limiter_and_pcm_block_mute_and_volume(void) {
    /* Soft limiter strictly bounds extreme inputs inside [-1.0, +1.0] without harsh overflow. */
    OWO_ASSERT(owo_audio_soft_limit(5.0f) <= 1.0f);
    OWO_ASSERT(owo_audio_soft_limit(5.0f) > OWO_AUDIO_LIMITER_THRESHOLD);
    OWO_ASSERT(owo_audio_soft_limit(-5.0f) >= -1.0f);
    OWO_ASSERT(owo_audio_soft_limit(-5.0f) < -OWO_AUDIO_LIMITER_THRESHOLD);
    OWO_ASSERT(fabsf(owo_audio_soft_limit(0.5f) - 0.5f) < 1e-6f);

    owo_biquad_hpf_t filter;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_biquad_hpf_init(&filter, 24000u, OWO_AUDIO_HPF_CUTOFF_HZ));

    /* Muted block zeroes all samples cleanly. */
    int16_t pcm[16];
    for (size_t i = 0; i < 16; i++) {
        pcm[i] = 20000;
    }
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_process_pcm16_block(&filter, pcm, 16u, 80u, true));
    for (size_t i = 0; i < 16; i++) {
        OWO_ASSERT_EQ_INT(0, pcm[i]);
    }

    /* Volume > 100 rejected cleanly. */
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_audio_process_pcm16_block(&filter, pcm, 16u, 101u, false));
    return true;
}

static bool test_wav_header_validation(void) {
    /* Minimal valid 44-byte header + 8 bytes PCM (24 kHz, mono, 16-bit). */
    uint8_t wav[52];
    memset(wav, 0, sizeof(wav));
    memcpy(wav + 0, "RIFF", 4);
    wav[4] = 44; /* file size - 8 */
    memcpy(wav + 8, "WAVE", 4);
    memcpy(wav + 12, "fmt ", 4);
    wav[16] = 16; /* fmt chunk size */
    wav[20] = 1;  /* PCM */
    wav[22] = 1;  /* mono */
    /* sample rate 24000 = 0x00005DC0 little-endian */
    wav[24] = 0xC0;
    wav[25] = 0x5D;
    /* byte rate = 48000 = 0x0000BB80 */
    wav[28] = 0x80;
    wav[29] = 0xBB;
    wav[32] = 2;  /* block align */
    wav[34] = 16; /* bits per sample */
    memcpy(wav + 36, "data", 4);
    wav[40] = 8;  /* 8 bytes PCM */

    owo_wav_info_t info;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_wav_parse_header(wav, sizeof(wav), &info));
    OWO_ASSERT_EQ_INT(24000u, info.sample_rate_hz);
    OWO_ASSERT_EQ_INT(1u, info.num_channels);
    OWO_ASSERT_EQ_INT(16u, info.bits_per_sample);
    OWO_ASSERT_EQ_INT(44u, info.pcm_data_offset);
    OWO_ASSERT_EQ_INT(8u, info.pcm_data_bytes);

    /* Stereo WAV rejected with OWO_ERR_UNSUPPORTED_FORMAT. */
    wav[22] = 2;
    OWO_ASSERT_EQ_INT(OWO_ERR_UNSUPPORTED_FORMAT, owo_wav_parse_header(wav, sizeof(wav), &info));
    wav[22] = 1;

    /* Truncated data chunk rejected with OWO_ERR_FRAMING. */
    wav[40] = 32;
    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_wav_parse_header(wav, sizeof(wav), &info));
    return true;
}

static bool test_tps2553_soft_start_sequencing_before_max98357a(void) {
    owo_audio_sequencer_t seq;
    owo_audio_sequencer_init(&seq, true);

    /* At boot: rail OFF, SD_MODE OFF, I2S OFF; playback must be rejected. */
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_OFF, seq.state);
    OWO_ASSERT(!seq.rail_en_gpio_high);
    OWO_ASSERT(!seq.sd_mode_gpio_high);
    OWO_ASSERT(!seq.i2s_clock_enabled);
    OWO_ASSERT_EQ_INT(OWO_ERR_AUDIO_NOT_READY, owo_audio_sequencer_begin_playback(&seq));

    /* Post-USB enumeration: TPS2553 EN goes HIGH, still SOFT_STARTING -> playback still blocked! */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_on_usb_enumerated(&seq, 100u));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_SOFT_STARTING, seq.state);
    OWO_ASSERT(seq.rail_en_gpio_high);
    OWO_ASSERT(!seq.sd_mode_gpio_high);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_tick(&seq, 119u));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_SOFT_STARTING, seq.state);
    OWO_ASSERT_EQ_INT(OWO_ERR_AUDIO_NOT_READY, owo_audio_sequencer_begin_playback(&seq));

    /* After settle window (>=20 ms): READY_MUTED, SD_MODE still LOW (0.6 uA idle). */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_tick(&seq, 120u));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_READY_MUTED, seq.state);
    OWO_ASSERT(owo_audio_sequencer_is_ready(&seq));
    OWO_ASSERT(!seq.sd_mode_gpio_high);

    /* Begin playback -> I2S + SD_MODE HIGH; End playback -> muted back to READY_MUTED. */
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_begin_playback(&seq));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_ACTIVE, seq.state);
    OWO_ASSERT(seq.sd_mode_gpio_high);
    OWO_ASSERT(seq.i2s_clock_enabled);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_end_playback(&seq));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_READY_MUTED, seq.state);
    OWO_ASSERT(!seq.sd_mode_gpio_high);
    OWO_ASSERT(!seq.i2s_clock_enabled);

    /* Fault kills rail, SD_MODE, and I2S immediately. */
    owo_audio_sequencer_on_fault(&seq);
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_FAULT, seq.state);
    OWO_ASSERT(!seq.rail_en_gpio_high);
    OWO_ASSERT(!seq.sd_mode_gpio_high);
    OWO_ASSERT(!owo_audio_sequencer_is_ready(&seq));
    OWO_ASSERT_EQ_INT(OWO_ERR_AUDIO_NOT_READY, owo_audio_sequencer_begin_playback(&seq));
    return true;
}

void run_audio_dsp_tests(void) {
    OWO_RUN_TEST(test_hpf_300hz_attenuates_100hz_and_passes_1khz);
    OWO_RUN_TEST(test_soft_limiter_and_pcm_block_mute_and_volume);
    OWO_RUN_TEST(test_wav_header_validation);
    OWO_RUN_TEST(test_tps2553_soft_start_sequencing_before_max98357a);
}

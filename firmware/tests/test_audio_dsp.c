#include "test_framework.h"
#include "owo_audio_dsp.h"

#include <math.h>

#define TEST_PI 3.14159265358979323846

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
        float x = (float)(0.5 * sin(2.0 * TEST_PI * freq_hz * (double)n / (double)sample_rate_hz));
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
    double gain_100hz_db = measure_hpf_steady_state_rms_db(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 100.0);
    double gain_300hz_db = measure_hpf_steady_state_rms_db(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 300.0);
    double gain_1khz_db = measure_hpf_steady_state_rms_db(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 1000.0);

    OWO_ASSERT(gain_100hz_db < -17.0);
    OWO_ASSERT(gain_100hz_db > -21.5);
    OWO_ASSERT(gain_300hz_db < -2.5);
    OWO_ASSERT(gain_300hz_db > -3.6);
    OWO_ASSERT(gain_1khz_db > -0.5);
    OWO_ASSERT(gain_1khz_db < 0.2);

    owo_biquad_hpf_t bad;
    OWO_ASSERT_EQ_INT(48000u, OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ);
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_biquad_hpf_init(&bad, 0u, 300.0f));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_biquad_hpf_init(&bad, OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 0.0f));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_biquad_hpf_init(&bad, OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 24000.0f));
    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_biquad_hpf_init(&bad, OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, NAN));
    return true;
}

static bool test_soft_limiter_and_unmuted_pcm16_block_processing(void) {
    OWO_ASSERT(owo_audio_soft_limit(5.0f) <= 1.0f);
    OWO_ASSERT(owo_audio_soft_limit(5.0f) > OWO_AUDIO_LIMITER_THRESHOLD);
    OWO_ASSERT(owo_audio_soft_limit(-5.0f) >= -1.0f);
    OWO_ASSERT(owo_audio_soft_limit(-5.0f) < -OWO_AUDIO_LIMITER_THRESHOLD);
    OWO_ASSERT(fabsf(owo_audio_soft_limit(0.5f) - 0.5f) < 1e-6f);

    owo_biquad_hpf_t filter;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_biquad_hpf_init(&filter, OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, OWO_AUDIO_HPF_CUTOFF_HZ));

    /* Unmuted 100 Hz PCM16 block must be heavily attenuated vs 1 kHz PCM16 block. */
    int16_t pcm_100[4800];
    int16_t pcm_1k[4800];
    for (size_t i = 0u; i < 4800u; i++) {
        pcm_100[i] = (int16_t)(24000.0 * sin(2.0 * TEST_PI * 100.0 * (double)i / (double)OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ));
        pcm_1k[i] = (int16_t)(24000.0 * sin(2.0 * TEST_PI * 1000.0 * (double)i / (double)OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ));
    }
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_process_pcm16_block(&filter, pcm_100, 4800u, 100u, false));
    owo_biquad_hpf_reset(&filter);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_process_pcm16_block(&filter, pcm_1k, 4800u, 100u, false));

    double sq_100 = 0.0, sq_1k = 0.0;
    for (size_t i = 2400u; i < 4800u; i++) {
        sq_100 += (double)pcm_100[i] * (double)pcm_100[i];
        sq_1k += (double)pcm_1k[i] * (double)pcm_1k[i];
    }
    double diff_db = 10.0 * log10((sq_100 + 1.0) / (sq_1k + 1.0));
    OWO_ASSERT(diff_db < -17.0);

    /* Muted block zeroes all samples cleanly. */
    int16_t pcm[16];
    for (size_t i = 0; i < 16; i++) pcm[i] = 20000;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_process_pcm16_block(&filter, pcm, 16u, 80u, true));
    for (size_t i = 0; i < 16; i++) OWO_ASSERT_EQ_INT(0, pcm[i]);

    OWO_ASSERT_EQ_INT(OWO_ERR_INVALID_ARG, owo_audio_process_pcm16_block(&filter, pcm, 16u, 101u, false));
    return true;
}

static bool test_wav_header_validation_in_memory_and_streaming(void) {
    uint8_t wav[52];
    memset(wav, 0, sizeof(wav));
    memcpy(wav + 0, "RIFF", 4);
    wav[4] = 44;
    memcpy(wav + 8, "WAVE", 4);
    memcpy(wav + 12, "fmt ", 4);
    wav[16] = 16;
    wav[20] = 1;
    wav[22] = 1;
    wav[24] = 0x80; wav[25] = 0xBB; /* 48000 Hz */
    wav[28] = 0x00; wav[29] = 0x77; wav[30] = 0x01;
    wav[32] = 2;
    wav[34] = 16;
    memcpy(wav + 36, "data", 4);
    wav[40] = 8;

    owo_wav_info_t info;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_wav_parse_header(wav, sizeof(wav), sizeof(wav), &info));
    OWO_ASSERT_EQ_INT(48000u, info.sample_rate_hz);
    OWO_ASSERT_EQ_INT(44u, info.pcm_data_offset);
    OWO_ASSERT_EQ_INT(8u, info.pcm_data_bytes);

    /* All MAX98357A-supported sample rates must be accepted. */
    const uint32_t supported_rates[] = {16000u, 32000u, 44100u, 48000u};
    for (size_t i = 0u; i < sizeof(supported_rates) / sizeof(supported_rates[0]); i++) {
        uint32_t rate = supported_rates[i];
        uint32_t byte_rate = rate * 2u;
        wav[24] = (uint8_t)(rate & 0xFFu);
        wav[25] = (uint8_t)((rate >> 8u) & 0xFFu);
        wav[26] = (uint8_t)((rate >> 16u) & 0xFFu);
        wav[27] = (uint8_t)((rate >> 24u) & 0xFFu);
        wav[28] = (uint8_t)(byte_rate & 0xFFu);
        wav[29] = (uint8_t)((byte_rate >> 8u) & 0xFFu);
        wav[30] = (uint8_t)((byte_rate >> 16u) & 0xFFu);
        wav[31] = (uint8_t)((byte_rate >> 24u) & 0xFFu);
        OWO_ASSERT_EQ_INT(OWO_OK, owo_wav_parse_header(wav, sizeof(wav), sizeof(wav), &info));
        OWO_ASSERT_EQ_INT(rate, info.sample_rate_hz);
    }

    /* MAX98357A-unsupported LRCLK rates (22050 Hz, 24000 Hz) must be rejected. */
    const uint32_t unsupported_rates[] = {22050u, 24000u};
    for (size_t i = 0u; i < sizeof(unsupported_rates) / sizeof(unsupported_rates[0]); i++) {
        uint32_t rate = unsupported_rates[i];
        uint32_t byte_rate = rate * 2u;
        wav[24] = (uint8_t)(rate & 0xFFu);
        wav[25] = (uint8_t)((rate >> 8u) & 0xFFu);
        wav[26] = (uint8_t)((rate >> 16u) & 0xFFu);
        wav[27] = (uint8_t)((rate >> 24u) & 0xFFu);
        wav[28] = (uint8_t)(byte_rate & 0xFFu);
        wav[29] = (uint8_t)((byte_rate >> 8u) & 0xFFu);
        wav[30] = (uint8_t)((byte_rate >> 16u) & 0xFFu);
        wav[31] = (uint8_t)((byte_rate >> 24u) & 0xFFu);
        OWO_ASSERT_EQ_INT(OWO_ERR_UNSUPPORTED_FORMAT, owo_wav_parse_header(wav, sizeof(wav), sizeof(wav), &info));
    }

    /* Restore 48000 Hz for remaining streaming / format checks. */
    wav[24] = 0x80; wav[25] = 0xBB; wav[26] = 0; wav[27] = 0;
    wav[28] = 0x00; wav[29] = 0x77; wav[30] = 0x01; wav[31] = 0;

    /* Streaming header check: 48000-byte PCM WAV validated from only its first 52 bytes + file size. */
    uint32_t big_pcm = 48000u;
    wav[40] = (uint8_t)(big_pcm & 0xFFu);
    wav[41] = (uint8_t)((big_pcm >> 8u) & 0xFFu);
    wav[42] = (uint8_t)((big_pcm >> 16u) & 0xFFu);
    wav[43] = (uint8_t)((big_pcm >> 24u) & 0xFFu);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_wav_parse_header(wav, sizeof(wav), 44u + big_pcm, &info));
    OWO_ASSERT_EQ_INT(big_pcm, info.pcm_data_bytes);

    /* Truncated file rejected with OWO_ERR_FRAMING. */
    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_wav_parse_header(wav, sizeof(wav), 44u + big_pcm - 2u, &info));

    /* Stereo WAV rejected with OWO_ERR_UNSUPPORTED_FORMAT. */
    wav[22] = 2;
    OWO_ASSERT_EQ_INT(OWO_ERR_UNSUPPORTED_FORMAT, owo_wav_parse_header(wav, sizeof(wav), 44u + big_pcm, &info));
    return true;
}

static bool test_tps2553_soft_start_sequencing_both_board_modes(void) {
    /* Terminal V3 mode: has 3rd TPS2553DBVR soft-start load switch. */
    owo_audio_sequencer_t seq;
    owo_audio_sequencer_init(&seq, true);

    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_OFF, seq.state);
    OWO_ASSERT(!seq.rail_en_gpio_high);
    OWO_ASSERT(!seq.sd_mode_gpio_high);
    OWO_ASSERT_EQ_INT(OWO_ERR_AUDIO_NOT_READY, owo_audio_sequencer_begin_playback(&seq));

    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_on_usb_enumerated(&seq, 100u));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_SOFT_STARTING, seq.state);
    OWO_ASSERT(seq.rail_en_gpio_high);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_tick(&seq, 119u));
    OWO_ASSERT_EQ_INT(OWO_ERR_AUDIO_NOT_READY, owo_audio_sequencer_begin_playback(&seq));

    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_tick(&seq, 120u));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_READY_MUTED, seq.state);
    OWO_ASSERT(owo_audio_sequencer_is_ready(&seq));
    OWO_ASSERT(!seq.sd_mode_gpio_high);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_begin_playback(&seq));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_ACTIVE, seq.state);
    OWO_ASSERT(seq.sd_mode_gpio_high && seq.i2s_clock_enabled);

    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_end_playback(&seq));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_READY_MUTED, seq.state);
    OWO_ASSERT(!seq.sd_mode_gpio_high && !seq.i2s_clock_enabled);

    owo_audio_sequencer_on_fault(&seq);
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_FAULT, seq.state);
    OWO_ASSERT(!seq.rail_en_gpio_high);
    OWO_ASSERT_EQ_INT(OWO_ERR_AUDIO_NOT_READY, owo_audio_sequencer_begin_playback(&seq));

    /* Waveshare dev breakout mode: has_soft_start_switch = false transitions directly to READY_MUTED. */
    owo_audio_sequencer_t dev_seq;
    owo_audio_sequencer_init(&dev_seq, false);
    OWO_ASSERT_EQ_INT(OWO_ERR_AUDIO_NOT_READY, owo_audio_sequencer_begin_playback(&dev_seq));
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_on_usb_enumerated(&dev_seq, 50u));
    OWO_ASSERT_EQ_INT(OWO_AUDIO_PWR_READY_MUTED, dev_seq.state);
    OWO_ASSERT(!dev_seq.rail_en_gpio_high);
    OWO_ASSERT_EQ_INT(OWO_OK, owo_audio_sequencer_begin_playback(&dev_seq));
    return true;
}

void run_audio_dsp_tests(void) {
    OWO_RUN_TEST(test_hpf_300hz_attenuates_100hz_and_passes_1khz);
    OWO_RUN_TEST(test_soft_limiter_and_unmuted_pcm16_block_processing);
    OWO_RUN_TEST(test_wav_header_validation_in_memory_and_streaming);
    OWO_RUN_TEST(test_tps2553_soft_start_sequencing_both_board_modes);
}

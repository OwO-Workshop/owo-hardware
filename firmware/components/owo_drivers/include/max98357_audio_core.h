#ifndef MAX98357_AUDIO_CORE_H
#define MAX98357_AUDIO_CORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_audio_dsp.h"
#include "owo_display_core.h"
#include "owo_error.h"

#ifdef __cplusplus
extern "C" {
#endif

#define OWO_AUDIO_I2S_CHUNK_SAMPLES  256u
#define OWO_AUDIO_BUILTIN_TONE_MS    120u
#define OWO_AUDIO_STOP_WAIT_MAX_MS   1000u
#define OWO_AUDIO_STOP_POLL_MS       25u

typedef struct {
    char clip_id[OWO_ASSET_ID_MAX + 1u];
    uint8_t volume_percent;
} owo_audio_play_req_t;

/**
 * Injected OS synchronization, I2S hardware, and file-I/O seams for the MAX98357A controller.
 * Implemented by FreeRTOS + ESP-IDF I2S in max98357_i2s_drv.c and by pthread/mock harnesses in host tests.
 */
typedef struct {
    void *ctx;
    void (*mutex_lock)(void *ctx);
    void (*mutex_unlock)(void *ctx);
    void (*wake_give)(void *ctx);
    bool (*wake_take)(void *ctx);
    void (*idle_give)(void *ctx);
    bool (*idle_take_timeout)(void *ctx, uint32_t timeout_ms);
    void (*sync_power_gpios)(void *ctx, const owo_audio_sequencer_t *sequencer);
    owo_error_t (*i2s_reconfig_clock)(void *ctx, uint32_t target_rate_hz);
    owo_error_t (*i2s_enable)(void *ctx);
    owo_error_t (*i2s_write)(void *ctx, const int16_t *pcm, size_t sample_count);
    void (*i2s_disable)(void *ctx);
    owo_error_t (*resolve_wav_path)(void *ctx, const char *clip_id, char *path_out, size_t path_cap);
    void *(*file_open_read)(void *ctx, const char *path, size_t *file_size_out);
    size_t (*file_read)(void *ctx, void *handle, void *buf, size_t byte_len);
    bool (*file_seek)(void *ctx, void *handle, size_t offset);
    void (*file_close)(void *ctx, void *handle);
    void (*log_warn)(void *ctx, const char *msg);
} owo_audio_driver_ops_t;

/**
 * Thread-safe MAX98357A audio playback controller state.
 * Owns `wav_hdr_buf[OWO_AUDIO_WAV_HEADER_MAX_BYTES]` in struct storage (BSS on target)
 * so 2,048-byte WAV headers never overflow the FreeRTOS audio task stack.
 */
typedef struct {
    owo_audio_sequencer_t *sequencer;
    owo_audio_driver_ops_t ops;
    owo_biquad_hpf_t hpf;
    uint32_t active_rate_hz;
    bool initialized;
    bool has_pending_req;
    owo_audio_play_req_t pending_req;
    bool task_busy;
    bool playing;
    bool abort_requested;
    uint8_t wav_hdr_buf[OWO_AUDIO_WAV_HEADER_MAX_BYTES];
    int16_t pcm_buf[OWO_AUDIO_I2S_CHUNK_SAMPLES];
} owo_audio_ctrl_t;

/** Returns the fundamental synthesis frequency (Hz) for a built-in stock Foley clip. */
float owo_audio_builtin_clip_freq_hz(const char *clip_id);

/** Initializes the controller and its 300 Hz Butterworth HPF at the default 24 kHz rate. */
owo_error_t owo_audio_ctrl_init(
    owo_audio_ctrl_t *ctrl,
    owo_audio_sequencer_t *shared_sequencer,
    const owo_audio_driver_ops_t *ops);

/** Thread-safe wrapper advancing TPS2553 soft-start on USB enumeration and syncing GPIOs. */
owo_error_t owo_audio_ctrl_on_usb_enumerated(owo_audio_ctrl_t *ctrl, uint32_t now_ms);

/** Thread-safe wrapper ticking TPS2553 soft-start timer and syncing GPIOs. */
owo_error_t owo_audio_ctrl_tick(owo_audio_ctrl_t *ctrl, uint32_t now_ms);

/** Thread-safe readiness query for the shared audio sequencer. */
bool owo_audio_ctrl_is_rail_ready(owo_audio_ctrl_t *ctrl);

/** Thread-safe query returning true while PCM audio is actively streaming. */
bool owo_audio_ctrl_is_active(owo_audio_ctrl_t *ctrl);

/** Thread-safe non-blocking request to play a built-in or uploaded Foley clip (preempting any active clip). */
owo_error_t owo_audio_ctrl_play_clip(
    owo_audio_ctrl_t *ctrl,
    const char *clip_id,
    uint8_t volume_percent);

/**
 * Cancels any pending clip, signals abort to any in-flight clip, and waits synchronously
 * (up to `max_wait_ms`) until the audio worker has closed its WAV FILE*, disabled I2S,
 * muted SD_MODE LOW, and cleared `task_busy`. Returns true if worker reached idle before timeout.
 */
bool owo_audio_ctrl_stop_sync(owo_audio_ctrl_t *ctrl, uint32_t max_wait_ms);

/**
 * Drains and executes all currently pending play requests on the audio worker thread.
 * Called by `audio_playback_task` after each `wake_take()` wakeup.
 */
void owo_audio_ctrl_process_pending(owo_audio_ctrl_t *ctrl);

#ifdef __cplusplus
}
#endif

#endif /* MAX98357_AUDIO_CORE_H */

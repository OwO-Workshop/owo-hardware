#ifndef MAX98357_AUDIO_CORE_H
#define MAX98357_AUDIO_CORE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_audio_dsp.h"
#include "owo_display_core.h"
#include "owo_error.h"
#include "storage_fs_core.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Samples per I2S DMA write chunk (~10.7 ms at 24 kHz). */
#define OWO_AUDIO_I2S_CHUNK_SAMPLES  256u
/** Duration (ms) of synthesized built-in Foley feedback tones. */
#define OWO_AUDIO_BUILTIN_TONE_MS    120u
/** Maximum synchronous wait (ms) for audio worker to close FILE* and disable I2S on stop(). */
#define OWO_AUDIO_STOP_WAIT_MAX_MS   1000u
/** Poll slice (ms) while waiting on idle semaphore inside stop_sync(). */
#define OWO_AUDIO_STOP_POLL_MS       25u

typedef struct {
    char clip_id[OWO_ASSET_ID_MAX + 1u];
    uint8_t volume_percent;
} owo_audio_play_req_t;

/**
 * Injected OS synchronization and I2S hardware seams for the MAX98357A controller.
 * File I/O uses standard ISO C11 `<stdio.h>` against `assets_dir` on both ESP-IDF SPIFFS and host.
 */
typedef struct {
    void *ctx;
    void (*mutex_lock)(void *ctx);
    void (*mutex_unlock)(void *ctx);
    void (*wake_give)(void *ctx);
    void (*idle_give)(void *ctx);
    bool (*idle_take_timeout)(void *ctx, uint32_t timeout_ms);
    void (*sync_power_gpios)(void *ctx, const owo_audio_sequencer_t *sequencer);
    owo_error_t (*i2s_reconfig_clock)(void *ctx, uint32_t target_rate_hz);
    owo_error_t (*i2s_enable)(void *ctx);
    owo_error_t (*i2s_write)(void *ctx, const int16_t *pcm, size_t sample_count);
    void (*i2s_disable)(void *ctx);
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
    char assets_dir[OWO_STORAGE_PATH_CAP];
    owo_biquad_hpf_t hpf;
    uint32_t active_rate_hz;
    bool initialized;
    bool has_pending_req;
    owo_audio_play_req_t pending_req;
    bool task_busy;
    bool playing;
    bool wav_file_open;
    bool abort_requested;
    uint8_t wav_hdr_buf[OWO_AUDIO_WAV_HEADER_MAX_BYTES];
    int16_t pcm_buf[OWO_AUDIO_I2S_CHUNK_SAMPLES];
} owo_audio_ctrl_t;

/** Returns the fundamental synthesis frequency (Hz) for a built-in stock Foley clip. */
float owo_audio_builtin_clip_freq_hz(const char *clip_id);

/** Initializes the controller, `assets_dir` mount path, and 300 Hz Butterworth HPF at 24 kHz. */
owo_error_t owo_audio_ctrl_init(
    owo_audio_ctrl_t *ctrl,
    owo_audio_sequencer_t *shared_sequencer,
    const char *assets_dir,
    const owo_audio_driver_ops_t *ops);

/** Marks the controller uninitialized (e.g. if FreeRTOS worker task creation fails). */
void owo_audio_ctrl_reset(owo_audio_ctrl_t *ctrl);

/** Thread-safe wrapper advancing TPS2553 soft-start on USB enumeration and syncing GPIOs. */
owo_error_t owo_audio_ctrl_on_usb_enumerated(owo_audio_ctrl_t *ctrl, uint32_t now_ms);

/** Thread-safe wrapper ticking TPS2553 soft-start timer and syncing GPIOs. */
owo_error_t owo_audio_ctrl_tick(owo_audio_ctrl_t *ctrl, uint32_t now_ms);

/** Thread-safe readiness query for the shared audio sequencer. */
bool owo_audio_ctrl_is_rail_ready(owo_audio_ctrl_t *ctrl);

/** Thread-safe query returning true while PCM audio is actively streaming. */
bool owo_audio_ctrl_is_active(owo_audio_ctrl_t *ctrl);

/** Thread-safe query returning true while the worker holds an open WAV FILE* handle. */
bool owo_audio_ctrl_is_file_open(owo_audio_ctrl_t *ctrl);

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
 * Called by `audio_playback_task` after each wakeup semaphore signal.
 */
void owo_audio_ctrl_process_pending(owo_audio_ctrl_t *ctrl);

#ifdef __cplusplus
}
#endif

#endif /* MAX98357_AUDIO_CORE_H */

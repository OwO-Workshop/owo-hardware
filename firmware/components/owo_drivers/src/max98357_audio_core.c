#include "max98357_audio_core.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

#include "owo_state.h"

#define OWO_AUDIO_PI_F               3.14159265358979323846f
#define OWO_AUDIO_MIN_WAV_SIZE       44u
#define OWO_AUDIO_TONE_DECAY_RATE    18.0f
#define OWO_AUDIO_TONE_PEAK_AMPLITUDE 24000.0f

static void ctrl_lock(owo_audio_ctrl_t *ctrl) {
    if (ctrl->ops.mutex_lock != NULL) {
        ctrl->ops.mutex_lock(ctrl->ops.ctx);
    }
}

static void ctrl_unlock(owo_audio_ctrl_t *ctrl) {
    if (ctrl->ops.mutex_unlock != NULL) {
        ctrl->ops.mutex_unlock(ctrl->ops.ctx);
    }
}

static void ctrl_log_warn(owo_audio_ctrl_t *ctrl, const char *msg) {
    if (ctrl->ops.log_warn != NULL) {
        ctrl->ops.log_warn(ctrl->ops.ctx, msg);
    }
}

static void ctrl_sync_gpios_locked(owo_audio_ctrl_t *ctrl) {
    if (ctrl->ops.sync_power_gpios != NULL && ctrl->sequencer != NULL) {
        ctrl->ops.sync_power_gpios(ctrl->ops.ctx, ctrl->sequencer);
    }
}

static bool ctrl_is_abort_requested(owo_audio_ctrl_t *ctrl) {
    ctrl_lock(ctrl);
    bool aborted = ctrl->abort_requested;
    ctrl_unlock(ctrl);
    return aborted;
}

float owo_audio_builtin_clip_freq_hz(const char *clip_id) {
    if (clip_id == NULL) return 440.0f;
    if (strcmp(clip_id, "click_confirm") == 0) return 920.0f;
    if (strcmp(clip_id, "chime_soft") == 0) return 660.0f;
    if (strcmp(clip_id, "pulse_think") == 0) return 520.0f;
    if (strcmp(clip_id, "ding_happy") == 0) return 880.0f;
    if (strcmp(clip_id, "tone_alert") == 0) return 740.0f;
    if (strcmp(clip_id, "whoosh_sleep") == 0) return 380.0f;
    return 440.0f;
}

static owo_error_t ensure_sample_rate(owo_audio_ctrl_t *ctrl, uint32_t target_rate_hz) {
    if (target_rate_hz != ctrl->active_rate_hz) {
        if (ctrl->ops.i2s_reconfig_clock != NULL) {
            owo_error_t err = ctrl->ops.i2s_reconfig_clock(ctrl->ops.ctx, target_rate_hz);
            if (err != OWO_OK) {
                ctrl_log_warn(ctrl, "Failed to reconfigure I2S sample rate");
                return err;
            }
        }
        ctrl->active_rate_hz = target_rate_hz;
    }
    /* Always re-initialize 300 Hz HPF for the active sample rate (protects CES-693118 F0=300Hz). */
    return owo_biquad_hpf_init(&ctrl->hpf, target_rate_hz, OWO_AUDIO_HPF_CUTOFF_HZ);
}

static void finish_playback(owo_audio_ctrl_t *ctrl, bool disable_i2s) {
    ctrl_lock(ctrl);
    ctrl->playing = false;
    if (ctrl->sequencer != NULL) {
        (void)owo_audio_sequencer_end_playback(ctrl->sequencer);
        ctrl_sync_gpios_locked(ctrl);
    }
    ctrl_unlock(ctrl);

    if (disable_i2s && ctrl->ops.i2s_disable != NULL) {
        ctrl->ops.i2s_disable(ctrl->ops.ctx);
    }
}

/* Starts I2S clocks BEFORE asserting MAX98357A SD_MODE HIGH for pop-free bring-up. */
static bool begin_audio_stream(owo_audio_ctrl_t *ctrl) {
    ctrl_lock(ctrl);
    bool can_start = (!ctrl->abort_requested &&
                      ctrl->sequencer != NULL &&
                      owo_audio_sequencer_is_ready(ctrl->sequencer));
    ctrl_unlock(ctrl);
    if (!can_start) {
        return false;
    }

    if (ctrl->ops.i2s_enable != NULL && ctrl->ops.i2s_enable(ctrl->ops.ctx) != OWO_OK) {
        return false;
    }

    ctrl_lock(ctrl);
    bool began = (!ctrl->abort_requested &&
                  owo_audio_sequencer_begin_playback(ctrl->sequencer) == OWO_OK);
    if (began) {
        ctrl_sync_gpios_locked(ctrl);
        ctrl->playing = true;
    }
    ctrl_unlock(ctrl);

    if (!began && ctrl->ops.i2s_disable != NULL) {
        ctrl->ops.i2s_disable(ctrl->ops.ctx);
    }
    return began;
}

static void play_builtin_clip(owo_audio_ctrl_t *ctrl, const owo_audio_play_req_t *req) {
    if (ensure_sample_rate(ctrl, OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ) != OWO_OK) {
        return;
    }
    if (!begin_audio_stream(ctrl)) {
        return;
    }

    float freq_hz = owo_audio_builtin_clip_freq_hz(req->clip_id);
    size_t total_samples = (OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ * OWO_AUDIO_BUILTIN_TONE_MS) / 1000u;
    size_t produced = 0u;
    while (produced < total_samples && !ctrl_is_abort_requested(ctrl)) {
        size_t n = total_samples - produced;
        if (n > OWO_AUDIO_I2S_CHUNK_SAMPLES) {
            n = OWO_AUDIO_I2S_CHUNK_SAMPLES;
        }
        for (size_t i = 0u; i < n; i++) {
            float t = (float)(produced + i) / (float)OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ;
            float env = expf(-OWO_AUDIO_TONE_DECAY_RATE * t);
            ctrl->pcm_buf[i] = (int16_t)(OWO_AUDIO_TONE_PEAK_AMPLITUDE * env *
                                         sinf(2.0f * OWO_AUDIO_PI_F * freq_hz * t));
        }
        if (owo_audio_process_pcm16_block(&ctrl->hpf, ctrl->pcm_buf, n, req->volume_percent, false) != OWO_OK) {
            break;
        }
        if (ctrl->ops.i2s_write != NULL &&
            ctrl->ops.i2s_write(ctrl->ops.ctx, ctrl->pcm_buf, n) != OWO_OK) {
            ctrl_log_warn(ctrl, "I2S write error during builtin clip");
            break;
        }
        produced += n;
    }
    finish_playback(ctrl, true);
}

static void close_wav_file(owo_audio_ctrl_t *ctrl, FILE *fp) {
    (void)fclose(fp);
    ctrl_lock(ctrl);
    ctrl->wav_file_open = false;
    ctrl_unlock(ctrl);
}

static void play_wav_clip(owo_audio_ctrl_t *ctrl, const owo_audio_play_req_t *req) {
    char path[OWO_STORAGE_PATH_CAP];
    if (owo_storage_build_asset_path(
            ctrl->assets_dir, req->clip_id, OWO_ASSET_KIND_FOLEY_WAV, path, sizeof(path)) != OWO_OK) {
        ctrl_log_warn(ctrl, "Failed to resolve uploaded WAV path");
        return;
    }

    FILE *fp = fopen(path, "rb");
    if (fp == NULL) {
        ctrl_log_warn(ctrl, "Uploaded WAV missing or unreadable");
        return;
    }
    ctrl_lock(ctrl);
    ctrl->wav_file_open = true;
    ctrl_unlock(ctrl);

    if (fseek(fp, 0L, SEEK_END) != 0) {
        ctrl_log_warn(ctrl, "Uploaded WAV size seek failed");
        close_wav_file(ctrl, fp);
        return;
    }
    long file_size = ftell(fp);
    if (file_size < 0L || fseek(fp, 0L, SEEK_SET) != 0) {
        ctrl_log_warn(ctrl, "Uploaded WAV size or rewind failed");
        close_wav_file(ctrl, fp);
        return;
    }
    if (file_size < (long)OWO_AUDIO_MIN_WAV_SIZE) {
        ctrl_log_warn(ctrl, "Uploaded WAV smaller than 44 bytes");
        close_wav_file(ctrl, fp);
        return;
    }

    /* Read up to OWO_AUDIO_WAV_HEADER_MAX_BYTES (2048 B) into struct-owned buffer (Finding #4). */
    size_t hdr_read = fread(ctrl->wav_hdr_buf, 1u, sizeof(ctrl->wav_hdr_buf), fp);
    owo_wav_info_t info;
    if (owo_wav_parse_header(ctrl->wav_hdr_buf, hdr_read, (size_t)file_size, &info) != OWO_OK) {
        ctrl_log_warn(ctrl, "Uploaded WAV header parse failed");
        close_wav_file(ctrl, fp);
        return;
    }
    if (fseek(fp, (long)info.pcm_data_offset, SEEK_SET) != 0 ||
        ensure_sample_rate(ctrl, info.sample_rate_hz) != OWO_OK) {
        ctrl_log_warn(ctrl, "Failed seeking WAV PCM data or setting I2S clock");
        close_wav_file(ctrl, fp);
        return;
    }
    if (!begin_audio_stream(ctrl)) {
        close_wav_file(ctrl, fp);
        return;
    }

    /* Bound PCM reads strictly to info.pcm_data_bytes so trailing WAV chunks are never played. */
    size_t bytes_left = (size_t)info.pcm_data_bytes;
    while (bytes_left >= sizeof(int16_t) && !ctrl_is_abort_requested(ctrl)) {
        size_t max_samples = bytes_left / sizeof(int16_t);
        if (max_samples > OWO_AUDIO_I2S_CHUNK_SAMPLES) {
            max_samples = OWO_AUDIO_I2S_CHUNK_SAMPLES;
        }
        size_t read_samples = fread(ctrl->pcm_buf, sizeof(int16_t), max_samples, fp);
        if (read_samples == 0u) {
            break;
        }
        if (owo_audio_process_pcm16_block(&ctrl->hpf, ctrl->pcm_buf, read_samples, req->volume_percent, false) != OWO_OK) {
            break;
        }
        if (ctrl->ops.i2s_write != NULL &&
            ctrl->ops.i2s_write(ctrl->ops.ctx, ctrl->pcm_buf, read_samples) != OWO_OK) {
            ctrl_log_warn(ctrl, "I2S write error during WAV playback");
            break;
        }
        bytes_left -= read_samples * sizeof(int16_t);
    }

    /* Close FILE* BEFORE finish_playback/idle signal so SPIFFS format never races an open handle. */
    close_wav_file(ctrl, fp);
    finish_playback(ctrl, true);
}

static bool stop_request_and_check_busy(owo_audio_ctrl_t *ctrl) {
    ctrl_lock(ctrl);
    ctrl->has_pending_req = false;
    ctrl->abort_requested = true;
    bool busy = ctrl->task_busy;
    if (!busy && ctrl->sequencer != NULL) {
        (void)owo_audio_sequencer_end_playback(ctrl->sequencer);
        ctrl_sync_gpios_locked(ctrl);
    }
    ctrl_unlock(ctrl);
    return busy;
}

owo_error_t owo_audio_ctrl_init(
    owo_audio_ctrl_t *ctrl,
    owo_audio_sequencer_t *shared_sequencer,
    const char *assets_dir,
    const owo_audio_driver_ops_t *ops) {
    if (ctrl == NULL || shared_sequencer == NULL || assets_dir == NULL ||
        assets_dir[0] == '\0' || ops == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    size_t dir_len = strlen(assets_dir);
    if (dir_len >= sizeof(ctrl->assets_dir)) {
        return OWO_ERR_OVERFLOW;
    }
    memset(ctrl, 0, sizeof(*ctrl));
    ctrl->sequencer = shared_sequencer;
    ctrl->ops = *ops;
    memcpy(ctrl->assets_dir, assets_dir, dir_len + 1u);
    ctrl->active_rate_hz = OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ;
    owo_error_t err = owo_biquad_hpf_init(
        &ctrl->hpf, OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, OWO_AUDIO_HPF_CUTOFF_HZ);
    if (err != OWO_OK) {
        return err;
    }
    ctrl->initialized = true;
    return OWO_OK;
}

void owo_audio_ctrl_reset(owo_audio_ctrl_t *ctrl) {
    if (ctrl == NULL) {
        return;
    }
    memset(ctrl, 0, sizeof(*ctrl));
}

owo_error_t owo_audio_ctrl_on_usb_enumerated(owo_audio_ctrl_t *ctrl, uint32_t now_ms) {
    if (ctrl == NULL || !ctrl->initialized || ctrl->sequencer == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    ctrl_lock(ctrl);
    owo_error_t err = owo_audio_sequencer_on_usb_enumerated(ctrl->sequencer, now_ms);
    ctrl_sync_gpios_locked(ctrl);
    ctrl_unlock(ctrl);
    return err;
}

owo_error_t owo_audio_ctrl_tick(owo_audio_ctrl_t *ctrl, uint32_t now_ms) {
    if (ctrl == NULL || !ctrl->initialized || ctrl->sequencer == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    ctrl_lock(ctrl);
    owo_error_t err = owo_audio_sequencer_tick(ctrl->sequencer, now_ms);
    if (err == OWO_OK) {
        ctrl_sync_gpios_locked(ctrl);
    }
    ctrl_unlock(ctrl);
    return err;
}

bool owo_audio_ctrl_is_rail_ready(owo_audio_ctrl_t *ctrl) {
    if (ctrl == NULL || !ctrl->initialized || ctrl->sequencer == NULL) {
        return false;
    }
    ctrl_lock(ctrl);
    bool ready = owo_audio_sequencer_is_ready(ctrl->sequencer);
    ctrl_unlock(ctrl);
    return ready;
}

bool owo_audio_ctrl_is_active(owo_audio_ctrl_t *ctrl) {
    if (ctrl == NULL || !ctrl->initialized) {
        return false;
    }
    ctrl_lock(ctrl);
    bool active = ctrl->playing;
    ctrl_unlock(ctrl);
    return active;
}

bool owo_audio_ctrl_is_file_open(owo_audio_ctrl_t *ctrl) {
    if (ctrl == NULL || !ctrl->initialized) {
        return false;
    }
    ctrl_lock(ctrl);
    bool open = ctrl->wav_file_open;
    ctrl_unlock(ctrl);
    return open;
}

owo_error_t owo_audio_ctrl_play_clip(
    owo_audio_ctrl_t *ctrl,
    const char *clip_id,
    uint8_t volume_percent) {
    if (ctrl == NULL || !ctrl->initialized || ctrl->sequencer == NULL || clip_id == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (!owo_asset_id_is_valid(clip_id) || volume_percent > OWO_AUDIO_VOLUME_MAX) {
        return OWO_ERR_INVALID_ARG;
    }

    ctrl_lock(ctrl);
    if (!owo_audio_sequencer_is_ready(ctrl->sequencer)) {
        ctrl_unlock(ctrl);
        return OWO_ERR_AUDIO_NOT_READY;
    }
    memset(&ctrl->pending_req, 0, sizeof(ctrl->pending_req));
    size_t len = strlen(clip_id);
    memcpy(ctrl->pending_req.clip_id, clip_id, len + 1u);
    ctrl->pending_req.volume_percent = volume_percent;
    ctrl->has_pending_req = true;
    if (ctrl->task_busy) {
        ctrl->abort_requested = true;
    }
    ctrl_unlock(ctrl);

    if (ctrl->ops.wake_give != NULL) {
        ctrl->ops.wake_give(ctrl->ops.ctx);
    }
    return OWO_OK;
}

bool owo_audio_ctrl_stop_sync(owo_audio_ctrl_t *ctrl, uint32_t max_wait_ms) {
    if (ctrl == NULL || !ctrl->initialized) {
        return true;
    }

    bool need_wait = stop_request_and_check_busy(ctrl);
    uint32_t waited_ms = 0u;
    while (need_wait && waited_ms < max_wait_ms) {
        uint32_t slice_ms = max_wait_ms - waited_ms;
        if (slice_ms > OWO_AUDIO_STOP_POLL_MS) {
            slice_ms = OWO_AUDIO_STOP_POLL_MS;
        }
        bool signaled = (ctrl->ops.idle_take_timeout != NULL)
                            ? ctrl->ops.idle_take_timeout(ctrl->ops.ctx, slice_ms)
                            : false;
        if (!signaled) {
            waited_ms += slice_ms;
        }
        need_wait = stop_request_and_check_busy(ctrl);
    }

    if (need_wait) {
        ctrl_log_warn(ctrl, "Timed out waiting for audio playback task to stop");
    }
    return !need_wait;
}

void owo_audio_ctrl_process_pending(owo_audio_ctrl_t *ctrl) {
    if (ctrl == NULL || !ctrl->initialized) {
        return;
    }
    for (;;) {
        owo_audio_play_req_t req;
        bool have_req = false;

        ctrl_lock(ctrl);
        if (ctrl->has_pending_req) {
            req = ctrl->pending_req;
            ctrl->has_pending_req = false;
            ctrl->task_busy = true;
            ctrl->abort_requested = false;
            have_req = true;
        }
        ctrl_unlock(ctrl);

        if (!have_req) {
            break;
        }

        if (owo_foley_is_builtin_clip(req.clip_id)) {
            play_builtin_clip(ctrl, &req);
        } else {
            play_wav_clip(ctrl, &req);
        }

        ctrl_lock(ctrl);
        ctrl->task_busy = false;
        ctrl->playing = false;
        ctrl_unlock(ctrl);

        if (ctrl->ops.idle_give != NULL) {
            ctrl->ops.idle_give(ctrl->ops.ctx);
        }
    }
}

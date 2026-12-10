#ifndef OWO_PROTOCOL_H
#define OWO_PROTOCOL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_audio_dsp.h"
#include "owo_cobs_crc.h"
#include "owo_display_core.h"
#include "owo_error.h"
#include "owo_rgb_budget.h"
#include "owo_state.h"

#ifdef __cplusplus
extern "C" {
#endif

#define OWO_FIRMWARE_VERSION_STR "0.2.0"
#define OWO_TELEMETRY_MIN_RATE_HZ 1u
#define OWO_TELEMETRY_MAX_RATE_HZ 30u
#define OWO_TELEMETRY_DEFAULT_RATE_HZ 25u

#define OWO_JSON_MAX_RESP_BYTES 2048u
#define OWO_UPLOAD_MAX_CHUNK_RAW_BYTES 2048u
#define OWO_UPLOAD_MAX_B64_CHARS 2800u
/** Idle timeout (ms) after which an unfinished multi-chunk upload .tmp file is aborted and unlinked. */
#define OWO_UPLOAD_SESSION_TIMEOUT_MS 30000u

_Static_assert(
    OWO_UPLOAD_MAX_CHUNK_RAW_BYTES == OWO_AUDIO_WAV_HEADER_MAX_BYTES,
    "Upload chunk max and audio WAV header read limit must match");

/** Tracks an active multi-chunk asset upload to enforce contiguous offsets and .tmp cleanup. */
typedef struct {
    bool active;
    char asset_id[OWO_ASSET_ID_MAX + 1u];
    owo_asset_kind_t kind;
    uint32_t total_size;
    uint32_t expected_offset;
    uint32_t last_chunk_ms;
} owo_upload_session_t;

/** Hardware edge callbacks invoked by the pure protocol dispatcher (PROG-035). */
typedef struct {
    void *ctx;
    owo_error_t (*play_foley)(void *ctx, const char *clip_id, uint8_t effective_volume);
    void (*stop_foley)(void *ctx);
    owo_error_t (*push_pixels)(
        void *ctx,
        const owo_pixel_push_header_t *header,
        const owo_rm690b0_window_t *window,
        const uint8_t *pixel_data,
        size_t pixel_len);
    owo_error_t (*render_display)(
        void *ctx,
        const owo_avatar_sm_t *avatar_sm,
        const owo_status_card_t *status_card);
    void (*apply_amoled_brightness)(void *ctx, uint8_t brightness);
    void (*apply_rgb_frame)(void *ctx, const owo_rgb_frame_t *frame);
    bool (*read_pad_docked)(void *ctx);
    bool (*is_audio_active)(void *ctx);
    bool (*is_audio_ready)(void *ctx);
    uint32_t (*now_ms)(void *ctx);
    void (*enter_bootloader)(void *ctx);
} owo_runtime_port_t;

/** Pure OwO Terminal runtime + Wire Protocol dispatcher state (zero heap, minimal stack). */
typedef struct {
    owo_device_config_t config;
    owo_avatar_sm_t avatar_sm;
    owo_status_card_t status_card;
    owo_audio_sequencer_t audio_seq;
    owo_rgb_frame_t last_rgb_frame;
    bool display_dirty;
    owo_upload_session_t upload_session;
    bool telemetry_enabled;
    uint8_t telemetry_rate_hz;
    bool telemetry_has_emitted;
    uint32_t last_telemetry_ms;
    bool reboot_pending;
    bool bootloader_pending;
    owo_storage_port_t storage;
    owo_runtime_port_t runtime;

    /* Streaming RX accumulator and engine-owned scratch buffers (prevents FreeRTOS stack overflow). */
    uint8_t rx_cobs_buf[OWO_PROTOCOL_MAX_COBS_BYTES];
    size_t rx_cobs_len;
    bool rx_overflowed;
    uint8_t rx_raw_buf[OWO_PROTOCOL_MAX_RAW_FRAME_BYTES];
    char resp_json_buf[OWO_JSON_MAX_RESP_BYTES];
    char upload_b64_buf[OWO_UPLOAD_MAX_B64_CHARS];
    uint8_t upload_raw_buf[OWO_UPLOAD_MAX_CHUNK_RAW_BYTES];
} owo_protocol_engine_t;

/** Initializes the protocol engine with stock defaults and injected hardware/storage seams. */
void owo_protocol_engine_init(
    owo_protocol_engine_t *engine,
    bool has_audio_soft_start_switch,
    const owo_storage_port_t *storage,
    const owo_runtime_port_t *runtime);

/** Renders current RGB frame (enforcing <=cap_ma) and pushes it to runtime.apply_rgb_frame. */
owo_error_t owo_protocol_refresh_rgb(owo_protocol_engine_t *engine, uint32_t now_ms);

/** Marks the AMOLED display scene dirty so the next flush redraws avatar/status card. */
void owo_protocol_mark_display_dirty(owo_protocol_engine_t *engine);

/**
 * If `display_dirty` is set, invokes `runtime.render_display` (or clears dirty when no callback
 * is wired) and clears `display_dirty` on OWO_OK.
 */
owo_error_t owo_protocol_flush_display(owo_protocol_engine_t *engine);

/** Aborts and cleans up an in-progress asset upload if idle longer than OWO_UPLOAD_SESSION_TIMEOUT_MS. */
void owo_protocol_tick_upload_timeout(owo_protocol_engine_t *engine, uint32_t now_ms);

/**
 * Processes one complete COBS-encoded frame (WITHOUT trailing 0x00 delimiter) and writes
 * the complete wire response (COBS + trailing 0x00 delimiter) into `wire_resp_out`.
 */
owo_error_t owo_protocol_handle_cobs_frame(
    owo_protocol_engine_t *engine,
    const uint8_t *cobs_frame,
    size_t cobs_length,
    uint8_t *wire_resp_out,
    size_t wire_resp_capacity,
    size_t *wire_resp_length_out);

/**
 * Feeds one raw byte from USB CDC into the framing accumulator.
 * When a delimiter completes a non-empty frame, dispatches it and sets `*has_response_out = true`
 * iff packing the wire response succeeded.
 */
owo_error_t owo_protocol_feed_byte(
    owo_protocol_engine_t *engine,
    uint8_t byte_in,
    uint8_t *wire_resp_out,
    size_t wire_resp_capacity,
    size_t *wire_resp_length_out,
    bool *has_response_out);

/**
 * Builds an encoded `telemetry.state` event frame (`frame_type = 0x04`, `seq = 0`) if
 * telemetry is subscribed and the configured interval has elapsed.
 */
owo_error_t owo_protocol_maybe_emit_telemetry(
    owo_protocol_engine_t *engine,
    uint32_t now_ms,
    uint8_t *wire_event_out,
    size_t wire_event_capacity,
    size_t *wire_event_length_out,
    bool *emitted_out);

/**
 * Requests an immediate `telemetry.state` emission on the next `owo_protocol_maybe_emit_telemetry`
 * call (e.g. on ADR-0012 dock/undock transition), bypassing the periodic throttle while subscribed.
 */
void owo_protocol_request_immediate_telemetry(owo_protocol_engine_t *engine);

/** Resets streaming RX accumulator and unsubscribes telemetry (e.g. on USB CDC disconnect). */
void owo_protocol_on_disconnect(owo_protocol_engine_t *engine);

/**
 * Executes a pending `system.bootloader` request by clearing `bootloader_pending` and invoking
 * `runtime.enter_bootloader` (if wired). Call strictly after flushing the USB CDC ACK frame.
 * Returns true if a bootloader entry was pending and consumed.
 */
bool owo_protocol_execute_pending_bootloader(owo_protocol_engine_t *engine);

#ifdef __cplusplus
}
#endif

#endif /* OWO_PROTOCOL_H */

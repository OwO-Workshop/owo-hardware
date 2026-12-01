#ifndef OWO_COBS_CRC_H
#define OWO_COBS_CRC_H

#include <stddef.h>
#include <stdint.h>

#include "owo_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/** Wire Protocol v1 version byte. */
#define OWO_PROTOCOL_VERSION_V1 0x01u

/** Maximum unencoded raw frame size in bytes (header + payload + CRC16). */
#define OWO_PROTOCOL_MAX_RAW_FRAME_BYTES 4096u

/** Raw frame header length: version(1) + frame_type(1) + seq(2). */
#define OWO_PROTOCOL_HEADER_BYTES 4u

/** Raw frame trailer length: CRC-16/CCITT-FALSE (2 bytes, big-endian). */
#define OWO_PROTOCOL_CRC_BYTES 2u

/** Minimum valid raw frame length (empty payload). */
#define OWO_PROTOCOL_MIN_RAW_FRAME_BYTES (OWO_PROTOCOL_HEADER_BYTES + OWO_PROTOCOL_CRC_BYTES)

/** Maximum payload size inside a single frame. */
#define OWO_PROTOCOL_MAX_PAYLOAD_BYTES \
    (OWO_PROTOCOL_MAX_RAW_FRAME_BYTES - OWO_PROTOCOL_MIN_RAW_FRAME_BYTES)

/** Maximum COBS-encoded byte count for a max raw frame (canonical: N + ceil(N / 254) = 4113). */
#define OWO_PROTOCOL_MAX_COBS_BYTES \
    (OWO_PROTOCOL_MAX_RAW_FRAME_BYTES + ((OWO_PROTOCOL_MAX_RAW_FRAME_BYTES + 253u) / 254u))

/** Packet delimiter byte on the USB CDC wire. */
#define OWO_PROTOCOL_FRAME_DELIMITER 0x00u

typedef enum {
    OWO_FRAME_COMMAND = 0x01u,
    OWO_FRAME_BINARY_PIXEL = 0x02u,
    OWO_FRAME_RESPONSE = 0x03u,
    OWO_FRAME_EVENT = 0x04u,
} owo_frame_type_t;

typedef struct {
    uint8_t version;
    uint8_t frame_type;
    uint16_t sequence_id;
    const uint8_t *payload;
    size_t payload_length;
} owo_frame_view_t;

/** Computes CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection, xorout 0x0000). */
uint16_t owo_crc16_ccitt_false(const uint8_t *data, size_t length);

/**
 * Encodes `input` using COBS (does NOT append the trailing 0x00 delimiter).
 * Returns OWO_OK on success and writes encoded length to `*out_length`.
 */
owo_error_t owo_cobs_encode(
    const uint8_t *input,
    size_t input_length,
    uint8_t *output,
    size_t output_capacity,
    size_t *out_length);

/**
 * Decodes a COBS buffer (without trailing 0x00 delimiter) into `output`.
 * Rejects embedded 0x00 bytes and truncated runs with OWO_ERR_FRAMING.
 */
owo_error_t owo_cobs_decode(
    const uint8_t *input,
    size_t input_length,
    uint8_t *output,
    size_t output_capacity,
    size_t *out_length);

/**
 * Packs a Wire Protocol frame (header + payload + CRC16), COBS-encodes it,
 * and appends the trailing 0x00 delimiter byte.
 */
owo_error_t owo_frame_pack_wire(
    uint8_t frame_type,
    uint16_t sequence_id,
    const uint8_t *payload,
    size_t payload_length,
    uint8_t *wire_out,
    size_t wire_capacity,
    size_t *wire_length_out);

/**
 * Unpacks a single COBS-encoded wire frame (WITHOUT the trailing 0x00 delimiter)
 * into `scratch_raw`, verifies CRC-16/CCITT-FALSE, version, and frame_type,
 * and populates `*frame_out` pointing into `scratch_raw`.
 */
owo_error_t owo_frame_unpack_wire(
    const uint8_t *cobs_in,
    size_t cobs_length,
    uint8_t *scratch_raw,
    size_t scratch_capacity,
    owo_frame_view_t *frame_out);

#ifdef __cplusplus
}
#endif

#endif /* OWO_COBS_CRC_H */

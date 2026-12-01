#include "owo_cobs_crc.h"

#include <stdbool.h>
#include <string.h>

#define OWO_CRC16_POLY 0x1021u
#define OWO_CRC16_INIT 0xFFFFu

uint16_t owo_crc16_ccitt_false(const uint8_t *data, size_t length) {
    uint16_t crc = OWO_CRC16_INIT;
    if (data == NULL || length == 0u) {
        return crc;
    }
    for (size_t i = 0; i < length; i++) {
        crc ^= (uint16_t)((uint16_t)data[i] << 8u);
        for (int bit = 0; bit < 8; bit++) {
            if ((crc & 0x8000u) != 0u) {
                crc = (uint16_t)((crc << 1u) ^ OWO_CRC16_POLY);
            } else {
                crc = (uint16_t)(crc << 1u);
            }
        }
    }
    return crc;
}

owo_error_t owo_cobs_encode(
    const uint8_t *input,
    size_t input_length,
    uint8_t *output,
    size_t output_capacity,
    size_t *out_length) {
    if (output == NULL || out_length == NULL || (input == NULL && input_length > 0u)) {
        return OWO_ERR_INVALID_ARG;
    }
    if (output_capacity == 0u) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }

    size_t read_idx = 0u;
    size_t write_idx = 1u;
    size_t code_idx = 0u;
    uint8_t code = 1u;

    while (read_idx < input_length) {
        if (input[read_idx] == 0x00u) {
            output[code_idx] = code;
            code = 1u;
            code_idx = write_idx;
            if (write_idx >= output_capacity) {
                return OWO_ERR_PAYLOAD_TOO_LARGE;
            }
            write_idx++;
            read_idx++;
        } else {
            if (write_idx >= output_capacity) {
                return OWO_ERR_PAYLOAD_TOO_LARGE;
            }
            output[write_idx++] = input[read_idx++];
            code++;
            if (code == 0xFFu) {
                output[code_idx] = code;
                code = 1u;
                code_idx = write_idx;
                if (read_idx < input_length) {
                    if (write_idx >= output_capacity) {
                        return OWO_ERR_PAYLOAD_TOO_LARGE;
                    }
                    write_idx++;
                }
            }
        }
    }

    if (code_idx >= output_capacity) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }
    output[code_idx] = code;
    *out_length = (code_idx == write_idx) ? (write_idx + 1u) : write_idx;
    return OWO_OK;
}

owo_error_t owo_cobs_decode(
    const uint8_t *input,
    size_t input_length,
    uint8_t *output,
    size_t output_capacity,
    size_t *out_length) {
    if (input == NULL || output == NULL || out_length == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (input_length == 0u) {
        return OWO_ERR_FRAMING;
    }

    size_t read_idx = 0u;
    size_t write_idx = 0u;

    while (read_idx < input_length) {
        uint8_t code = input[read_idx++];
        if (code == 0x00u) {
            return OWO_ERR_FRAMING;
        }
        size_t copy_count = (size_t)(code - 1u);
        if (read_idx + copy_count > input_length) {
            return OWO_ERR_FRAMING;
        }
        if (write_idx + copy_count > output_capacity) {
            return OWO_ERR_PAYLOAD_TOO_LARGE;
        }
        for (size_t i = 0u; i < copy_count; i++) {
            uint8_t byte_val = input[read_idx++];
            if (byte_val == 0x00u) {
                return OWO_ERR_FRAMING;
            }
            output[write_idx++] = byte_val;
        }
        if (code < 0xFFu && read_idx < input_length) {
            if (write_idx >= output_capacity) {
                return OWO_ERR_PAYLOAD_TOO_LARGE;
            }
            output[write_idx++] = 0x00u;
        }
    }

    *out_length = write_idx;
    return OWO_OK;
}

static bool owo_frame_type_is_valid(uint8_t frame_type) {
    return frame_type == OWO_FRAME_COMMAND ||
           frame_type == OWO_FRAME_BINARY_PIXEL ||
           frame_type == OWO_FRAME_RESPONSE ||
           frame_type == OWO_FRAME_EVENT;
}

owo_error_t owo_frame_pack_wire(
    uint8_t frame_type,
    uint16_t sequence_id,
    const uint8_t *payload,
    size_t payload_length,
    uint8_t *wire_out,
    size_t wire_capacity,
    size_t *wire_length_out) {
    if (wire_out == NULL || wire_length_out == NULL || (payload == NULL && payload_length > 0u)) {
        return OWO_ERR_INVALID_ARG;
    }
    if (!owo_frame_type_is_valid(frame_type)) {
        return OWO_ERR_FRAMING;
    }
    if (payload_length > OWO_PROTOCOL_MAX_PAYLOAD_BYTES) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }
    if (wire_capacity < 2u) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }

    uint8_t raw[OWO_PROTOCOL_MAX_RAW_FRAME_BYTES];
    raw[0] = OWO_PROTOCOL_VERSION_V1;
    raw[1] = frame_type;
    raw[2] = (uint8_t)((sequence_id >> 8u) & 0xFFu);
    raw[3] = (uint8_t)(sequence_id & 0xFFu);
    if (payload_length > 0u) {
        memcpy(raw + OWO_PROTOCOL_HEADER_BYTES, payload, payload_length);
    }

    size_t body_len = OWO_PROTOCOL_HEADER_BYTES + payload_length;
    uint16_t crc = owo_crc16_ccitt_false(raw, body_len);
    raw[body_len] = (uint8_t)((crc >> 8u) & 0xFFu);
    raw[body_len + 1u] = (uint8_t)(crc & 0xFFu);
    size_t raw_len = body_len + OWO_PROTOCOL_CRC_BYTES;

    size_t encoded_len = 0u;
    owo_error_t err = owo_cobs_encode(raw, raw_len, wire_out, wire_capacity - 1u, &encoded_len);
    if (err != OWO_OK) {
        return err;
    }

    wire_out[encoded_len] = OWO_PROTOCOL_FRAME_DELIMITER;
    *wire_length_out = encoded_len + 1u;
    return OWO_OK;
}

owo_error_t owo_frame_unpack_wire(
    const uint8_t *cobs_in,
    size_t cobs_length,
    uint8_t *scratch_raw,
    size_t scratch_capacity,
    owo_frame_view_t *frame_out) {
    if (cobs_in == NULL || scratch_raw == NULL || frame_out == NULL) {
        return OWO_ERR_INVALID_ARG;
    }
    if (cobs_length == 0u) {
        return OWO_ERR_FRAMING;
    }
    if (cobs_length > OWO_PROTOCOL_MAX_COBS_BYTES) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }

    size_t raw_len = 0u;
    owo_error_t err = owo_cobs_decode(cobs_in, cobs_length, scratch_raw, scratch_capacity, &raw_len);
    if (err != OWO_OK) {
        return err;
    }
    if (raw_len < OWO_PROTOCOL_MIN_RAW_FRAME_BYTES) {
        return OWO_ERR_FRAMING;
    }
    if (raw_len > OWO_PROTOCOL_MAX_RAW_FRAME_BYTES) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }

    size_t crc_offset = raw_len - OWO_PROTOCOL_CRC_BYTES;
    uint16_t expected_crc = owo_crc16_ccitt_false(scratch_raw, crc_offset);
    uint16_t received_crc =
        (uint16_t)(((uint16_t)scratch_raw[crc_offset] << 8u) | (uint16_t)scratch_raw[crc_offset + 1u]);
    if (expected_crc != received_crc) {
        return OWO_ERR_CRC;
    }

    uint8_t version = scratch_raw[0];
    if (version != OWO_PROTOCOL_VERSION_V1) {
        return OWO_ERR_UNSUPPORTED_VERSION;
    }

    uint8_t frame_type = scratch_raw[1];
    if (!owo_frame_type_is_valid(frame_type)) {
        return OWO_ERR_FRAMING;
    }

    frame_out->version = version;
    frame_out->frame_type = frame_type;
    frame_out->sequence_id =
        (uint16_t)(((uint16_t)scratch_raw[2] << 8u) | (uint16_t)scratch_raw[3]);
    frame_out->payload = scratch_raw + OWO_PROTOCOL_HEADER_BYTES;
    frame_out->payload_length = crc_offset - OWO_PROTOCOL_HEADER_BYTES;
    return OWO_OK;
}

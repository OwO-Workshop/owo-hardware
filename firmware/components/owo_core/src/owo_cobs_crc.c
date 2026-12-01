#include "owo_cobs_crc.h"

#include <stdbool.h>
#include <string.h>

#define OWO_CRC16_POLY 0x1021u
#define OWO_CRC16_INIT 0xFFFFu

static uint16_t crc16_update(uint16_t crc, const uint8_t *data, size_t length) {
    if (data == NULL || length == 0u) {
        return crc;
    }
    for (size_t i = 0u; i < length; i++) {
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

uint16_t owo_crc16_ccitt_false(const uint8_t *data, size_t length) {
    return crc16_update(OWO_CRC16_INIT, data, length);
}

typedef struct {
    uint8_t *out;
    size_t cap;
    size_t write_idx;
    size_t code_idx;
    uint8_t code;
} cobs_stream_t;

static owo_error_t cobs_stream_init(cobs_stream_t *st, uint8_t *out, size_t cap) {
    if (out == NULL || cap == 0u) {
        return OWO_ERR_PAYLOAD_TOO_LARGE;
    }
    st->out = out;
    st->cap = cap;
    st->code_idx = 0u;
    st->write_idx = 1u;
    st->code = 1u;
    return OWO_OK;
}

static owo_error_t cobs_stream_feed(cobs_stream_t *st, const uint8_t *data, size_t len, bool more_follows) {
    for (size_t i = 0u; i < len; i++) {
        uint8_t b = data[i];
        bool has_next = (i + 1u < len) || more_follows;
        if (b == 0x00u) {
            st->out[st->code_idx] = st->code;
            st->code = 1u;
            if (st->write_idx >= st->cap) {
                return OWO_ERR_PAYLOAD_TOO_LARGE;
            }
            st->code_idx = st->write_idx++;
        } else {
            if (st->write_idx >= st->cap) {
                return OWO_ERR_PAYLOAD_TOO_LARGE;
            }
            st->out[st->write_idx++] = b;
            st->code++;
            if (st->code == 0xFFu) {
                st->out[st->code_idx] = st->code;
                st->code = 1u;
                st->code_idx = st->write_idx;
                if (has_next) {
                    if (st->write_idx >= st->cap) {
                        return OWO_ERR_PAYLOAD_TOO_LARGE;
                    }
                    st->write_idx++;
                }
            }
        }
    }
    return OWO_OK;
}

static owo_error_t cobs_stream_finish(cobs_stream_t *st, size_t *out_length) {
    /* Canonical COBS: when an exact 254-byte non-zero block finished at end-of-input,
     * code_idx == write_idx and no trailing 0x01 code byte is emitted. */
    if (st->code_idx < st->write_idx) {
        if (st->code_idx >= st->cap) {
            return OWO_ERR_PAYLOAD_TOO_LARGE;
        }
        st->out[st->code_idx] = st->code;
    }
    *out_length = st->write_idx;
    return OWO_OK;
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
    if (input_length == 0u) {
        output[0] = 0x01u;
        *out_length = 1u;
        return OWO_OK;
    }

    cobs_stream_t st;
    owo_error_t err = cobs_stream_init(&st, output, output_capacity);
    if (err != OWO_OK) {
        return err;
    }
    err = cobs_stream_feed(&st, input, input_length, false);
    if (err != OWO_OK) {
        return err;
    }
    return cobs_stream_finish(&st, out_length);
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

    /* Stream-encode header + payload + CRC directly into wire_out (zero 4 KiB stack buffer). */
    uint8_t header[OWO_PROTOCOL_HEADER_BYTES] = {
        OWO_PROTOCOL_VERSION_V1,
        frame_type,
        (uint8_t)((sequence_id >> 8u) & 0xFFu),
        (uint8_t)(sequence_id & 0xFFu),
    };
    uint16_t crc = crc16_update(OWO_CRC16_INIT, header, sizeof(header));
    crc = crc16_update(crc, payload, payload_length);
    uint8_t crc_bytes[OWO_PROTOCOL_CRC_BYTES] = {
        (uint8_t)((crc >> 8u) & 0xFFu),
        (uint8_t)(crc & 0xFFu),
    };

    cobs_stream_t st;
    owo_error_t err = cobs_stream_init(&st, wire_out, wire_capacity - 1u);
    if (err != OWO_OK) {
        return err;
    }
    err = cobs_stream_feed(&st, header, sizeof(header), true);
    if (err != OWO_OK) {
        return err;
    }
    if (payload_length > 0u) {
        err = cobs_stream_feed(&st, payload, payload_length, true);
        if (err != OWO_OK) {
            return err;
        }
    }
    err = cobs_stream_feed(&st, crc_bytes, sizeof(crc_bytes), false);
    if (err != OWO_OK) {
        return err;
    }

    size_t encoded_len = 0u;
    err = cobs_stream_finish(&st, &encoded_len);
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

#include "test_framework.h"
#include "owo_cobs_crc.h"

static bool test_crc16_ccitt_false_standard_vector(void) {
    const uint8_t msg[] = "123456789";
    uint16_t crc = owo_crc16_ccitt_false(msg, 9u);
    OWO_ASSERT_EQ_INT(0x29B1u, crc);
    OWO_ASSERT_EQ_INT(0xFFFFu, owo_crc16_ccitt_false(msg, 0u));
    return true;
}

static bool test_cobs_roundtrip_zeros_and_canonical_254_block(void) {
    /* Exact 254 non-zero bytes must encode to canonical 255 bytes (0xFF + 254 bytes, no trailing 0x01). */
    uint8_t block254[254];
    for (size_t i = 0u; i < sizeof(block254); i++) {
        block254[i] = (uint8_t)((i % 250u) + 1u);
    }
    uint8_t enc254[255];
    size_t enc254_len = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_cobs_encode(block254, sizeof(block254), enc254, sizeof(enc254), &enc254_len));
    OWO_ASSERT_EQ_INT(255u, enc254_len);
    OWO_ASSERT_EQ_INT(0xFFu, enc254[0]);

    uint8_t dec254[254];
    size_t dec254_len = 0u;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_cobs_decode(enc254, enc254_len, dec254, sizeof(dec254), &dec254_len));
    OWO_ASSERT_EQ_INT(254u, dec254_len);
    OWO_ASSERT(memcmp(block254, dec254, sizeof(block254)) == 0);

    /* Mixed zeros and long runs. */
    uint8_t input[300];
    for (size_t i = 0; i < sizeof(input); i++) {
        input[i] = (i % 70u == 0u) ? 0x00u : (uint8_t)((i % 250u) + 1u);
    }
    uint8_t encoded[320];
    size_t enc_len = 0;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_cobs_encode(input, sizeof(input), encoded, sizeof(encoded), &enc_len));
    for (size_t i = 0; i < enc_len; i++) {
        OWO_ASSERT(encoded[i] != 0x00u);
    }
    uint8_t decoded[300];
    size_t dec_len = 0;
    OWO_ASSERT_EQ_INT(OWO_OK, owo_cobs_decode(encoded, enc_len, decoded, sizeof(decoded), &dec_len));
    OWO_ASSERT_EQ_INT(sizeof(input), dec_len);
    OWO_ASSERT(memcmp(input, decoded, sizeof(input)) == 0);
    return true;
}

static bool test_cobs_rejects_malformed_and_overflow_inputs(void) {
    uint8_t out[32];
    size_t out_len = 0;

    const uint8_t bad_zero[] = {0x03, 0x11, 0x00, 0x22};
    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_cobs_decode(bad_zero, sizeof(bad_zero), out, sizeof(out), &out_len));

    const uint8_t truncated[] = {0x06, 0x11, 0x22};
    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_cobs_decode(truncated, sizeof(truncated), out, sizeof(out), &out_len));

    const uint8_t valid_in[] = {0x01, 0x02, 0x03, 0x04};
    uint8_t tiny[2];
    OWO_ASSERT_EQ_INT(OWO_ERR_PAYLOAD_TOO_LARGE, owo_cobs_encode(valid_in, sizeof(valid_in), tiny, sizeof(tiny), &out_len));
    return true;
}

static bool test_frame_pack_unpack_and_corruption_detection(void) {
    const char *json = "{\"cmd\":\"hello\"}";
    uint8_t wire[128];
    size_t wire_len = 0;
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_frame_pack_wire(
            OWO_FRAME_COMMAND,
            0x1234u,
            (const uint8_t *)json,
            strlen(json),
            wire,
            sizeof(wire),
            &wire_len));
    OWO_ASSERT(wire_len > 6u);
    OWO_ASSERT_EQ_INT(OWO_PROTOCOL_FRAME_DELIMITER, wire[wire_len - 1u]);

    uint8_t raw[128];
    owo_frame_view_t view;
    OWO_ASSERT_EQ_INT(
        OWO_OK,
        owo_frame_unpack_wire(wire, wire_len - 1u, raw, sizeof(raw), &view));
    OWO_ASSERT_EQ_INT(OWO_PROTOCOL_VERSION_V1, view.version);
    OWO_ASSERT_EQ_INT(OWO_FRAME_COMMAND, view.frame_type);
    OWO_ASSERT_EQ_INT(0x1234u, view.sequence_id);
    OWO_ASSERT_EQ_INT(strlen(json), view.payload_length);
    OWO_ASSERT(memcmp(view.payload, json, strlen(json)) == 0);

    wire[5] ^= 0x01u;
    OWO_ASSERT_EQ_INT(
        OWO_ERR_CRC,
        owo_frame_unpack_wire(wire, wire_len - 1u, raw, sizeof(raw), &view));

    wire[5] ^= 0x01u;
    OWO_ASSERT_EQ_INT(OWO_ERR_FRAMING, owo_frame_unpack_wire(wire, 3u, raw, sizeof(raw), &view));
    return true;
}

void run_cobs_crc_tests(void) {
    OWO_RUN_TEST(test_crc16_ccitt_false_standard_vector);
    OWO_RUN_TEST(test_cobs_roundtrip_zeros_and_canonical_254_block);
    OWO_RUN_TEST(test_cobs_rejects_malformed_and_overflow_inputs);
    OWO_RUN_TEST(test_frame_pack_unpack_and_corruption_detection);
}

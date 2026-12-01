#ifndef OWO_ERROR_H
#define OWO_ERROR_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Permanent numeric Wire Protocol and firmware domain error codes (PROG-069).
 * Values are part of docs/PROTOCOL.md v1 and MUST NOT be renumbered.
 */
typedef enum {
    OWO_OK = 0,
    OWO_ERR_INVALID_ARG = 1,
    OWO_ERR_FRAMING = 2,
    OWO_ERR_CRC = 3,
    OWO_ERR_UNSUPPORTED_VERSION = 4,
    OWO_ERR_UNKNOWN_COMMAND = 5,
    OWO_ERR_PAYLOAD_TOO_LARGE = 6,
    OWO_ERR_BOUNDS = 7,
    OWO_ERR_CONFIRMATION_REQUIRED = 8,
    OWO_ERR_AUDIO_NOT_READY = 9,
    OWO_ERR_STORAGE = 10,
    OWO_ERR_NOT_FOUND = 11,
    OWO_ERR_UNSUPPORTED_FORMAT = 12,
    OWO_ERR_OVERFLOW = 13,
} owo_error_t;

/**
 * Returns the canonical Wire Protocol string name for an error code
 * (e.g. "OK", "ERR_CRC", "ERR_CONFIRMATION_REQUIRED").
 */
const char *owo_error_name(owo_error_t error_code);

#ifdef __cplusplus
}
#endif

#endif /* OWO_ERROR_H */

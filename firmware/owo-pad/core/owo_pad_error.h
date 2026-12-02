#ifndef OWO_PAD_ERROR_H
#define OWO_PAD_ERROR_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * Permanent numeric domain error codes for OwO Pad core firmware modules (PROG-069).
 * Explicit values keep host tests and firmware diagnostics stable across refactors.
 */
typedef enum {
    OWO_PAD_OK = 0,
    OWO_PAD_ERR_INVALID_ARGUMENT = 1,
    OWO_PAD_ERR_OUT_OF_BOUNDS = 2,
    OWO_PAD_ERR_ARITHMETIC_OVERFLOW = 3,
    OWO_PAD_ERR_PIN_CONFLICT = 4,
    /* Codes 5 and 6 retired when unused HID parser code was removed (PROG-069). */
    OWO_PAD_ERR_INVALID_STATE = 7,
} owo_pad_error_t;

#ifdef __cplusplus
}
#endif

#endif /* OWO_PAD_ERROR_H */

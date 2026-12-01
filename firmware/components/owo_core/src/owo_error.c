#include "owo_error.h"

const char *owo_error_name(owo_error_t error_code) {
    switch (error_code) {
        case OWO_OK:
            return "OK";
        case OWO_ERR_INVALID_ARG:
            return "ERR_INVALID_ARG";
        case OWO_ERR_FRAMING:
            return "ERR_FRAMING";
        case OWO_ERR_CRC:
            return "ERR_CRC";
        case OWO_ERR_UNSUPPORTED_VERSION:
            return "ERR_UNSUPPORTED_VERSION";
        case OWO_ERR_UNKNOWN_COMMAND:
            return "ERR_UNKNOWN_COMMAND";
        case OWO_ERR_PAYLOAD_TOO_LARGE:
            return "ERR_PAYLOAD_TOO_LARGE";
        case OWO_ERR_BOUNDS:
            return "ERR_BOUNDS";
        case OWO_ERR_CONFIRMATION_REQUIRED:
            return "ERR_CONFIRMATION_REQUIRED";
        case OWO_ERR_AUDIO_NOT_READY:
            return "ERR_AUDIO_NOT_READY";
        case OWO_ERR_STORAGE:
            return "ERR_STORAGE";
        case OWO_ERR_NOT_FOUND:
            return "ERR_NOT_FOUND";
        case OWO_ERR_UNSUPPORTED_FORMAT:
            return "ERR_UNSUPPORTED_FORMAT";
        case OWO_ERR_OVERFLOW:
            return "ERR_OVERFLOW";
    }
    return "ERR_UNKNOWN";
}

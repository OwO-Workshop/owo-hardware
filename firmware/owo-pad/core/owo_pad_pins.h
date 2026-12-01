#ifndef OWO_PAD_PINS_H
#define OWO_PAD_PINS_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "owo_pad_error.h"

#ifdef __cplusplus
extern "C" {
#endif

/** RP2040 exposes 30 general-purpose user IO pins: GP0 through GP29. */
#define OWO_PAD_RP2040_MAX_GPIO 29u

/** Locked ADR-0011 / 03-owo-pad-schematic-and-pinout.md RP2040 direct-pin assignments. */
#define OWO_PAD_PIN_KEY_LEFT_GPIO 2u          /* SW1 (Left, X = -19.05 mm) -> GP2 (Pin 4) */
#define OWO_PAD_PIN_KEY_MIDDLE_GPIO 3u        /* SW2 (Mid,  X =   0.00 mm) -> GP3 (Pin 5) */
#define OWO_PAD_PIN_KEY_RIGHT_GPIO 4u         /* SW3 (Right,X = +19.05 mm) -> GP4 (Pin 6) */
#define OWO_PAD_PIN_RGB_DATA_GPIO 16u         /* SN74LV1T34DBVR level shifter A -> GP16 (Pin 27) */
#define OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO 29u /* TPS2116DRLR ST (10k PU to 3V3_SYS) -> GP29 (Pin 41) */

/** Total active RP2040 GPIOs assigned on OwO Pad Rev A. */
#define OWO_PAD_ASSIGNED_GPIO_COUNT 5u

_Static_assert(OWO_PAD_PIN_KEY_LEFT_GPIO <= OWO_PAD_RP2040_MAX_GPIO, "KEY_LEFT GPIO out of RP2040 range");
_Static_assert(OWO_PAD_PIN_KEY_MIDDLE_GPIO <= OWO_PAD_RP2040_MAX_GPIO, "KEY_MIDDLE GPIO out of RP2040 range");
_Static_assert(OWO_PAD_PIN_KEY_RIGHT_GPIO <= OWO_PAD_RP2040_MAX_GPIO, "KEY_RIGHT GPIO out of RP2040 range");
_Static_assert(OWO_PAD_PIN_RGB_DATA_GPIO <= OWO_PAD_RP2040_MAX_GPIO, "RGB_DATA GPIO out of RP2040 range");
_Static_assert(OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO <= OWO_PAD_RP2040_MAX_GPIO, "USB_SRC_DET GPIO out of RP2040 range");

_Static_assert(
    OWO_PAD_PIN_KEY_LEFT_GPIO != OWO_PAD_PIN_KEY_MIDDLE_GPIO &&
    OWO_PAD_PIN_KEY_LEFT_GPIO != OWO_PAD_PIN_KEY_RIGHT_GPIO &&
    OWO_PAD_PIN_KEY_LEFT_GPIO != OWO_PAD_PIN_RGB_DATA_GPIO &&
    OWO_PAD_PIN_KEY_LEFT_GPIO != OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO &&
    OWO_PAD_PIN_KEY_MIDDLE_GPIO != OWO_PAD_PIN_KEY_RIGHT_GPIO &&
    OWO_PAD_PIN_KEY_MIDDLE_GPIO != OWO_PAD_PIN_RGB_DATA_GPIO &&
    OWO_PAD_PIN_KEY_MIDDLE_GPIO != OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO &&
    OWO_PAD_PIN_KEY_RIGHT_GPIO != OWO_PAD_PIN_RGB_DATA_GPIO &&
    OWO_PAD_PIN_KEY_RIGHT_GPIO != OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO &&
    OWO_PAD_PIN_RGB_DATA_GPIO != OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO,
    "OwO Pad RP2040 GPIO assignments must be pairwise distinct");

typedef struct {
    uint8_t key_left_gpio;
    uint8_t key_middle_gpio;
    uint8_t key_right_gpio;
    uint8_t rgb_data_gpio;
    uint8_t usb_source_detect_gpio;
} owo_pad_pinout_t;

/** Returns the locked ADR-0011 OwO Pad RP2040 pinout. */
static inline owo_pad_pinout_t owo_pad_pinout_default(void) {
    owo_pad_pinout_t pinout = {
        .key_left_gpio = OWO_PAD_PIN_KEY_LEFT_GPIO,
        .key_middle_gpio = OWO_PAD_PIN_KEY_MIDDLE_GPIO,
        .key_right_gpio = OWO_PAD_PIN_KEY_RIGHT_GPIO,
        .rgb_data_gpio = OWO_PAD_PIN_RGB_DATA_GPIO,
        .usb_source_detect_gpio = OWO_PAD_PIN_USB_SOURCE_DETECT_GPIO,
    };
    return pinout;
}

/**
 * Validates that every pin in `pinout` is within RP2040 GP0..GP29 and pairwise unique.
 * Returns OWO_PAD_OK on success, OWO_PAD_ERR_INVALID_ARGUMENT on NULL,
 * OWO_PAD_ERR_OUT_OF_BOUNDS on invalid GPIO, or OWO_PAD_ERR_PIN_CONFLICT on duplicate pins.
 */
static inline owo_pad_error_t owo_pad_pinout_validate(const owo_pad_pinout_t *pinout) {
    if (pinout == NULL) {
        return OWO_PAD_ERR_INVALID_ARGUMENT;
    }

    const uint8_t pins[OWO_PAD_ASSIGNED_GPIO_COUNT] = {
        pinout->key_left_gpio,
        pinout->key_middle_gpio,
        pinout->key_right_gpio,
        pinout->rgb_data_gpio,
        pinout->usb_source_detect_gpio,
    };

    for (size_t i = 0u; i < OWO_PAD_ASSIGNED_GPIO_COUNT; i++) {
        if (pins[i] > OWO_PAD_RP2040_MAX_GPIO) {
            return OWO_PAD_ERR_OUT_OF_BOUNDS;
        }
        for (size_t j = i + 1u; j < OWO_PAD_ASSIGNED_GPIO_COUNT; j++) {
            if (pins[i] == pins[j]) {
                return OWO_PAD_ERR_PIN_CONFLICT;
            }
        }
    }

    return OWO_PAD_OK;
}

#ifdef __cplusplus
}
#endif

#endif /* OWO_PAD_PINS_H */

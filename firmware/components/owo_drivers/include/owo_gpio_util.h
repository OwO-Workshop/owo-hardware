#ifndef OWO_GPIO_UTIL_H
#define OWO_GPIO_UTIL_H

#include <stdint.h>

#include "driver/gpio.h"
#include "owo_error.h"
#include "owo_pins.h"

/** Configures a valid GPIO pin as a LOW output; no-op for OWO_PIN_NC (RULE-027, RULE-025). */
static inline owo_error_t owo_gpio_init_output_low(int8_t pin) {
    if (pin == OWO_PIN_NC) {
        return OWO_OK;
    }
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << (uint32_t)pin,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    if (gpio_config(&io) != ESP_OK || gpio_set_level((gpio_num_t)pin, 0) != ESP_OK) {
        return OWO_ERR_STORAGE;
    }
    return OWO_OK;
}

#endif /* OWO_GPIO_UTIL_H */

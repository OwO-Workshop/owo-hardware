#ifndef OWO_PAD_QMK_STUB_QUANTUM_H
#define OWO_PAD_QMK_STUB_QUANTUM_H

#include <stdbool.h>
#include <stdint.h>

/* Locked RP2040 GPIO constants matching QMK's ChibiOS RP2040 platform headers. */
#define GP2 2u
#define GP3 3u
#define GP4 4u
#define GP16 16u
#define GP29 29u

#define RGB_MATRIX_ENABLE 1

#include "config.h"

typedef uint8_t pin_t;

void setPinInput(pin_t pin);
uint8_t readPin(pin_t pin);
uint32_t timer_read32(void);
void clear_keyboard(void);

uint8_t rgb_matrix_get_hue(void);
uint8_t rgb_matrix_get_sat(void);
uint8_t rgb_matrix_get_val(void);
void rgb_matrix_sethsv_noeeprom(uint8_t hue, uint8_t sat, uint8_t val);

void keyboard_post_init_kb(void);
void keyboard_post_init_user(void);
void housekeeping_task_kb(void);
void housekeeping_task_user(void);

#endif /* OWO_PAD_QMK_STUB_QUANTUM_H */

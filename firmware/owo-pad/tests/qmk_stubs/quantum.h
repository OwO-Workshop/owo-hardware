#ifndef OWO_PAD_QMK_STUB_QUANTUM_H
#define OWO_PAD_QMK_STUB_QUANTUM_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Locked RP2040 USB_SRC_DET GPIO constant matching QMK's ChibiOS RP2040 header. */
#define GP29 29u

#define RGB_MATRIX_ENABLE 1

/* Minimal QMK keymap stubs so keyboards/owo_pad/keymaps/vial/keymap.c compiles cleanly on host. */
#define MATRIX_ROWS 1u
#define MATRIX_COLS 3u
#define PROGMEM
#define LAYOUT_1x3(k0, k1, k2) { { (k0), (k1), (k2) } }
#define LT(layer, kc) ((uint16_t)(0x4000u | (((uint16_t)(layer) & 0x0Fu) << 8u) | ((uint16_t)(kc) & 0xFFu)))

#define KC_NO   0x0000u
#define KC_TRNS 0x0001u
#define KC_ENT  0x0028u
#define KC_ESC  0x0029u
#define KC_F13  0x0068u
#define KC_F16  0x006Bu
#define KC_F17  0x006Cu
#define KC_F18  0x006Du
#define KC_MUTE 0x00A8u
#define KC_MPLY 0x00AEu
#define KC_RCTL 0x00E4u
#define RGB_MOD 0x7843u
#define RGB_VAI 0x7849u
#define QK_BOOT 0x7C00u
#define EE_CLR  0x7C03u

#include "config.h"

typedef uint8_t pin_t;

typedef struct {
    struct {
        bool pressed;
    } event;
    struct {
        uint8_t count;
    } tap;
} keyrecord_t;

void setPinInput(pin_t pin);
uint8_t readPin(pin_t pin);
uint32_t timer_read32(void);
void clear_keyboard(void);

uint8_t rgb_matrix_get_hue(void);
uint8_t rgb_matrix_get_sat(void);
uint8_t rgb_matrix_get_val(void);
void rgb_matrix_sethsv_noeeprom(uint8_t hue, uint8_t sat, uint8_t val);
void rgb_matrix_step(void);

void keyboard_post_init_kb(void);
void keyboard_post_init_user(void);
void housekeeping_task_kb(void);
void housekeeping_task_user(void);
bool process_record_user(uint16_t keycode, keyrecord_t *record);

extern const uint16_t PROGMEM keymaps[DYNAMIC_KEYMAP_LAYER_COUNT][MATRIX_ROWS][MATRIX_COLS];

#endif /* OWO_PAD_QMK_STUB_QUANTUM_H */

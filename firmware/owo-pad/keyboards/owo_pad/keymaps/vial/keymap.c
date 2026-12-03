#include QMK_KEYBOARD_H

enum owo_pad_layers {
    LAYER_BASE = 0,
    LAYER_MACROS = 1,
    LAYER_RGB = 2,
    LAYER_UTILITY = 3,
};

/*
 * Default 4-layer "Talk / Hop / Confirm" layout (100% Vial WebHID remappable).
 * Every active key on all 4 layers is physically reachable on 3-key hardware:
 *   Layer 0 (Base):    Left   = KC_RCTL (unwrapped Talk modifier, zero LT() delay)
 *                      Middle = LT(LAYER_MACROS, KC_F13) (Tap = Hop, Hold = Layer 1)
 *                      Right  = LT(LAYER_RGB, KC_ENT)    (Tap = Confirm, Hold = Layer 2)
 *   Layer 1 (Macros):  Macro 1 (F16), [Held], Macro 2 (F17)
 *   Layer 2 (RGB):     Macro 3 (F18), Tap = Next RGB effect / Hold = Layer 3, [Held]
 *   Layer 3 (Utility): QK_BOOT (UF2 Bootloader), [Held], EE_CLR (Factory EEPROM Reset;
 *                      Hold Right -> Hold Middle -> Release Right -> Tap Right)
 */
const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [LAYER_BASE] = LAYOUT_1x3(
        KC_RCTL,
        LT(LAYER_MACROS, KC_F13),
        LT(LAYER_RGB, KC_ENT)
    ),
    [LAYER_MACROS] = LAYOUT_1x3(
        KC_F16,
        KC_TRNS,
        KC_F17
    ),
    [LAYER_RGB] = LAYOUT_1x3(
        KC_F18,
        LT(LAYER_UTILITY, KC_NO),
        KC_TRNS
    ),
    [LAYER_UTILITY] = LAYOUT_1x3(
        QK_BOOT,
        KC_TRNS,
        EE_CLR
    ),
};

/*
 * QMK's LT() only carries an 8-bit basic tap keycode, so we intercept taps on
 * LT(LAYER_UTILITY, KC_NO) here to step RGB Matrix effects while preserving hold-to-Utility.
 */
bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    if (record == NULL) {
        return true;
    }
    if (keycode == LT(LAYER_UTILITY, KC_NO) && record->tap.count > 0) {
        if (record->event.pressed) {
#ifdef RGB_MATRIX_ENABLE
            rgb_matrix_step();
#endif
        }
        return false;
    }
    return true;
}

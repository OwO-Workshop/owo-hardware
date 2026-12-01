#include QMK_KEYBOARD_H

enum owo_pad_layers {
    LAYER_BASE = 0,
    LAYER_MEDIA = 1,
    LAYER_RGB = 2,
    LAYER_UTILITY = 3,
};

/*
 * Default 4-layer AI companion / coding workflow layout (100% Vial WebHID remappable):
 *   Layer 0 (Base):    Tap Left = F13 (Voice/Dictation) / Hold = Layer 1
 *                      Middle   = Enter (Accept / Approve)
 *                      Tap Right = Esc (Interrupt / Clear) / Hold = Layer 2
 *   Layer 1 (Media):   [Held], Play/Pause, Mute
 *   Layer 2 (RGB):     Next RGB Effect, Brightness Up (capped <= 148.2 mA), [Held]
 *   Layer 3 (Utility): Hold Left + Right together -> RGB Toggle, QK_BOOT (UF2), EE_CLR
 */
const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [LAYER_BASE] = LAYOUT_1x3(
        LT(LAYER_MEDIA, KC_F13),
        KC_ENT,
        LT(LAYER_RGB, KC_ESC)
    ),
    [LAYER_MEDIA] = LAYOUT_1x3(
        KC_TRNS,
        KC_MPLY,
        KC_MUTE
    ),
    [LAYER_RGB] = LAYOUT_1x3(
        RGB_MOD,
        RGB_VAI,
        KC_TRNS
    ),
    [LAYER_UTILITY] = LAYOUT_1x3(
        RGB_TOG,
        QK_BOOT,
        EE_CLR
    ),
};

layer_state_t layer_state_set_user(layer_state_t state) {
    return update_tri_layer_state(state, LAYER_MEDIA, LAYER_RGB, LAYER_UTILITY);
}

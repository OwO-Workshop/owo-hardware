#include QMK_KEYBOARD_H

enum owo_pad_layers {
    LAYER_BASE = 0,
    LAYER_MEDIA = 1,
    LAYER_RGB = 2,
    LAYER_UTILITY = 3,
};

/*
 * Default 4-layer AI companion / coding workflow layout (100% Vial WebHID remappable).
 * Every active key on all 4 layers is physically reachable on 3-key hardware:
 *   Layer 0 (Base):    Tap Left   = F13 (Voice/Dictation) / Hold = Layer 1 (Media)
 *                      Tap Middle = Enter (Accept/Approve) / Hold = Layer 3 (Utility)
 *                      Tap Right  = Esc (Interrupt/Clear)  / Hold = Layer 2 (RGB)
 *   Layer 1 (Media):   [Held], Play/Pause, Mute
 *   Layer 2 (RGB):     Next RGB Effect, Brightness Up (capped <= 148.2 mA), [Held]
 *   Layer 3 (Utility): QK_BOOT (UF2 Bootloader), [Held], EE_CLR (Factory EEPROM Reset)
 */
const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [LAYER_BASE] = LAYOUT_1x3(
        LT(LAYER_MEDIA, KC_F13),
        LT(LAYER_UTILITY, KC_ENT),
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
        QK_BOOT,
        KC_TRNS,
        EE_CLR
    ),
};

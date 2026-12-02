# OwO Pad RP2040 QMK Keyboard Rules (ADR-0011)
# MCU, BOOTLOADER, BOOTMAGIC, EXTRAKEY, NKRO, RGB_MATRIX, and WS2812 driver live in
# keyboard.json as the single data-driven source of truth (RULE-027).
# VIA / Vial / VialRGB flags live strictly in keymaps/vial/rules.mk so non-Vial
# keymaps build cleanly without requiring vial.json.

COMBO_ENABLE = yes
TAP_DANCE_ENABLE = yes

# Link all shared pure C11 core modules directly into QMK (RULE-027).
# Use immediate expansion (:=) so MAKEFILE_LIST resolves to this rules.mk before
# QMK includes downstream makefiles. Override OWO_PAD_CORE_DIR if keyboards/owo_pad
# is copied rather than symlinked.
ifndef OWO_PAD_CORE_DIR
OWO_PAD_CORE_DIR := $(realpath $(dir $(lastword $(MAKEFILE_LIST))))/../../core
endif
EXTRAINCDIRS += $(OWO_PAD_CORE_DIR)
VPATH += $(OWO_PAD_CORE_DIR)
SRC += owo_pad_rgb_budget.c owo_pad_usb_source.c

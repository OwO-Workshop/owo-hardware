# OwO Pad RP2040 QMK / Vial Keyboard Rules (ADR-0011)
MCU = RP2040
BOOTLOADER = rp2040

# Direct-pin 1x3 matrix (zero 1N4148 diodes; pins declared in keyboard.json / config.h)
BOOTMAGIC_ENABLE = yes
EXTRAKEY_ENABLE = yes
NKRO_ENABLE = yes
EEPROM_ENABLE = yes

# VIA + Vial dynamic keymaps, macros, tap-dance, combos & VialRGB over WebHID
VIA_ENABLE = yes
VIAL_ENABLE = yes
VIALRGB_ENABLE = yes
DYNAMIC_KEYMAP_ENABLE = yes
COMBO_ENABLE = yes
TAP_DANCE_ENABLE = yes

# Hardware RP2040 PIO WS2812/SK6812 driver (jitter-free, zero CPU bit-banging)
RGB_MATRIX_ENABLE = yes
RGB_MATRIX_DRIVER = ws2812
WS2812_DRIVER = vendor

# Link shared pure C11 core modules directly (RULE-027: single source of truth)
OWO_PAD_CORE_DIR ?= $(realpath $(dir $(lastword $(MAKEFILE_LIST))))/../../core
OPT_DEFS += -I$(OWO_PAD_CORE_DIR)
VPATH += $(OWO_PAD_CORE_DIR)
SRC += owo_pad_usb_source.c owo_pad_rgb_budget.c

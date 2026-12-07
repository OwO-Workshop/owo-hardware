#pragma once

/* Unique 8-byte Vial keyboard UID ("OwOPad01") for WebHID identification. */
#define VIAL_KEYBOARD_UID {0x4F, 0x77, 0x4F, 0x50, 0x61, 0x64, 0x30, 0x31}

/* Hold Left (0,0) + Right (0,2) keys to unlock Vial security actions. */
#define VIAL_UNLOCK_COMBO_ROWS { 0, 0 }
#define VIAL_UNLOCK_COMBO_COLS { 0, 2 }

/* Tap-dance and combo slot budgets inside 2 MB W25Q16JVSSIQ / GD25Q16ESIGR QSPI flash. */
#define VIAL_TAP_DANCE_ENTRIES 8
#define VIAL_COMBO_ENTRIES 8

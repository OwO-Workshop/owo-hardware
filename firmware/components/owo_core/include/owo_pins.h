#ifndef OWO_PINS_H
#define OWO_PINS_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/** Sentinel value for an unconnected or board-absent GPIO signal. */
#define OWO_PIN_NC (-1)

/**
 * ESP32-S3-WROOM-1-N16R8 forbidden Octal PSRAM GPIO range (ADR-0011).
 * GPIO35, GPIO36, and GPIO37 are internally wired to Octal PSRAM SPIIO6/7/DQS
 * and MUST remain strictly NC on every board configuration.
 */
#define OWO_OCTAL_PSRAM_PIN_MIN 35
#define OWO_OCTAL_PSRAM_PIN_MAX 37

/** Internal SPI flash/PSRAM pins on ESP32-S3-WROOM-1 (GPIO26..34). */
#define OWO_INTERNAL_FLASH_PIN_MIN 26
#define OWO_INTERNAL_FLASH_PIN_MAX 34

/** Compile-time predicate: true iff pin is either NC or outside forbidden PSRAM/flash & strapping ranges. */
#define OWO_PIN_IS_NOT_OCTAL_PSRAM(pin) \
    ((pin) == OWO_PIN_NC || ((pin) < OWO_OCTAL_PSRAM_PIN_MIN || (pin) > OWO_OCTAL_PSRAM_PIN_MAX))

#define OWO_PIN_IS_NOT_INTERNAL_FLASH(pin) \
    ((pin) == OWO_PIN_NC || ((pin) < OWO_INTERNAL_FLASH_PIN_MIN || (pin) > OWO_INTERNAL_FLASH_PIN_MAX))

#define OWO_PIN_IS_NOT_STRAPPING(pin) \
    ((pin) == OWO_PIN_NC || ((pin) != 0 && (pin) != 3 && (pin) != 45 && (pin) != 46))

#define OWO_PIN_IS_SAFE_GPIO(pin) \
    ((pin) == OWO_PIN_NC || \
     ((pin) >= 1 && (pin) <= 48 && \
      OWO_PIN_IS_NOT_OCTAL_PSRAM(pin) && \
      OWO_PIN_IS_NOT_INTERNAL_FLASH(pin) && \
      OWO_PIN_IS_NOT_STRAPPING(pin)))

#if defined(CONFIG_OWO_BOARD_WAVESHARE_241) && defined(CONFIG_OWO_BOARD_TERMINAL_V3)
#error "Select exactly one board target: CONFIG_OWO_BOARD_WAVESHARE_241 or CONFIG_OWO_BOARD_TERMINAL_V3"
#endif

/* Default to production OwO Terminal S1-Audio V3 when neither Kconfig macro is defined. */
#if !defined(CONFIG_OWO_BOARD_WAVESHARE_241) && !defined(CONFIG_OWO_BOARD_TERMINAL_V3)
#define CONFIG_OWO_BOARD_TERMINAL_V3 1
#endif

#if defined(CONFIG_OWO_BOARD_WAVESHARE_241)

#define OWO_BOARD_NAME "Waveshare-241-Dev"
#define OWO_HW_REV_STR "S1-Audio V3"

/* Waveshare ESP32-S3-Touch-AMOLED-2.41 V2 QSPI pins (GPIO Matrix; touch FT6336 disabled). */
#define OWO_PIN_DISP_CS      9
#define OWO_PIN_DISP_CLK     10
#define OWO_PIN_DISP_D0      11
#define OWO_PIN_DISP_D1      12
#define OWO_PIN_DISP_D2      13
#define OWO_PIN_DISP_D3      14
#define OWO_PIN_DISP_RST     OWO_PIN_NC /* Driven via onboard TCA9554 EXIO0 over I2C */
#define OWO_PIN_DISP_TE      21
#define OWO_PIN_DISP_VDD_EN  OWO_PIN_NC /* Hardwired 3V3 on Waveshare V2 */
#define OWO_PIN_DISP_EL_EN   OWO_PIN_NC /* On-FPC boost on Waveshare V2 */
#define OWO_PIN_I2C_SDA      47         /* TCA9554 I2C expander SDA */
#define OWO_PIN_I2C_SCL      48         /* TCA9554 I2C expander SCL */

/* Ambient RGB (6x SK6812MINI-E via SN74LV1T34 on J8 expansion header). */
#define OWO_PIN_RGB_DATA     38

/* 5-pin resistive Pogo Dock & USB-C host CC1/CC2 ADC sensing absent on Waveshare dev board. */
#define OWO_PIN_POGO_DOCK_ID_ADC               OWO_PIN_NC
#define OWO_PIN_POGO_DOCK_POWER_ENABLE         OWO_PIN_NC
#define OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N  OWO_PIN_NC
#define OWO_PIN_USB_HOST_CC1_ADC               OWO_PIN_NC
#define OWO_PIN_USB_HOST_CC2_ADC               OWO_PIN_NC

/* External MAX98357A breakout wired to J8 expansion header (strictly avoiding GPIO35-37). */
#define OWO_PIN_AUDIO_BCLK   39
#define OWO_PIN_AUDIO_LRCLK  40
#define OWO_PIN_AUDIO_DIN    41
#define OWO_PIN_AUDIO_SD_MODE 42
#define OWO_PIN_AUDIO_PWR_EN OWO_PIN_NC /* No 3rd TPS2553 on bare breakout; soft-start SM handles NC */

#else /* CONFIG_OWO_BOARD_TERMINAL_V3 */

#define OWO_BOARD_NAME "OwO-Terminal-S1-Audio-V3"
#define OWO_HW_REV_STR "S1-Audio V3"

/* OwO Terminal S1-Audio V3 native SPI2 (FSPI) IO MUX pins (docs/mfg-prep/02 + ADR-0011). */
#define OWO_PIN_DISP_CS      10
#define OWO_PIN_DISP_CLK     12
#define OWO_PIN_DISP_D0      11
#define OWO_PIN_DISP_D1      13
#define OWO_PIN_DISP_D2      14
#define OWO_PIN_DISP_D3      9
#define OWO_PIN_DISP_RST     8
#define OWO_PIN_DISP_TE      21
#define OWO_PIN_DISP_VDD_EN  17
#define OWO_PIN_DISP_EL_EN   18
#define OWO_PIN_I2C_SDA      OWO_PIN_NC
#define OWO_PIN_I2C_SCL      OWO_PIN_NC

/* Ambient RGB (6x SK6812MINI-E via SN74LV1T34DBVR). */
#define OWO_PIN_RGB_DATA     4

/* 5-Pin Resistive POGO_DOCK_ID Magnetic Pogo Dock & Port 4 TPS2553DBVR control (ADR-0012). */
#define OWO_PIN_POGO_DOCK_ID_ADC               5 /* ADC1_CH4: 10 kOhm / 10 kOhm divider + 100 nF RC */
#define OWO_PIN_POGO_DOCK_POWER_ENABLE         1 /* Active-HIGH into Port 4 TPS2553DBVR EN (10 kOhm PD) */
#define OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N  2 /* Active-LOW Port 4 TPS2553DBVR FAULT# (10 kOhm PU) */

/* Upstream USB-C host CC1/CC2 Rp voltage sensing via 10 kOhm series resistors R57/R58 (issue #193). */
#define OWO_PIN_USB_HOST_CC1_ADC               6 /* ADC1_CH5: 0.41V=500mA, 0.92V=1.5A, 1.68V=3.0A */
#define OWO_PIN_USB_HOST_CC2_ADC               7 /* ADC1_CH6: flipped-plug CC2 counterpart */

/* Rear Audio (MAX98357AETE+T + 3rd TI TPS2553DBVR soft-start, ADR-0011 V3; BCLK/LRCLK on GPIO47/48 per #193). */
#define OWO_PIN_AUDIO_BCLK    47
#define OWO_PIN_AUDIO_LRCLK   48
#define OWO_PIN_AUDIO_DIN     15
#define OWO_PIN_AUDIO_SD_MODE 16
#define OWO_PIN_AUDIO_PWR_EN  38

#endif /* Board selection */

/* Shared ESP32-S3 native USB CDC (Port 2) & UART0 (CP2102N Port 3) pins. */
#define OWO_PIN_USB_DN       19
#define OWO_PIN_USB_DP       20
#define OWO_PIN_UART0_TX     43
#define OWO_PIN_UART0_RX     44

/* Compile-time safety assertions (PROG-068): GPIO35-37 MUST stay strictly NC. */
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_CS), "DISP_CS violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_CLK), "DISP_CLK violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_D0), "DISP_D0 violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_D1), "DISP_D1 violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_D2), "DISP_D2 violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_D3), "DISP_D3 violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_RST), "DISP_RST violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_TE), "DISP_TE violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_VDD_EN), "DISP_VDD_EN violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_DISP_EL_EN), "DISP_EL_EN violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_I2C_SDA), "I2C_SDA violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_I2C_SCL), "I2C_SCL violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_RGB_DATA), "RGB_DATA violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_POGO_DOCK_ID_ADC), "POGO_DOCK_ID_ADC violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_POGO_DOCK_POWER_ENABLE), "POGO_DOCK_POWER_ENABLE violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N), "POGO_DOCK_PORT4_OVERCURRENT_N violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_USB_HOST_CC1_ADC), "USB_HOST_CC1_ADC violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_USB_HOST_CC2_ADC), "USB_HOST_CC2_ADC violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_AUDIO_BCLK), "AUDIO_BCLK violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_AUDIO_LRCLK), "AUDIO_LRCLK violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_AUDIO_DIN), "AUDIO_DIN violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_AUDIO_SD_MODE), "AUDIO_SD_MODE violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_AUDIO_PWR_EN), "AUDIO_PWR_EN violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_USB_DN), "USB_DN violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_USB_DP), "USB_DP violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_UART0_TX), "UART0_TX violates ESP32-S3-N16R8 pin safety");
_Static_assert(OWO_PIN_IS_SAFE_GPIO(OWO_PIN_UART0_RX), "UART0_RX violates ESP32-S3-N16R8 pin safety");

#if defined(CONFIG_OWO_BOARD_TERMINAL_V3)
_Static_assert(OWO_PIN_POGO_DOCK_POWER_ENABLE == 1, "ADR-0012 locks POGO_DOCK_POWER_ENABLE to GPIO1");
_Static_assert(OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N == 2, "ADR-0012 locks POGO_DOCK_PORT4_OVERCURRENT_N to GPIO2");
_Static_assert(OWO_PIN_POGO_DOCK_ID_ADC == 5, "ADR-0012 locks POGO_DOCK_ID_ADC to GPIO5 (ADC1_CH4)");
_Static_assert(OWO_PIN_USB_HOST_CC1_ADC == 6, "Issue #193 locks USB_HOST_CC1_ADC to GPIO6 (ADC1_CH5)");
_Static_assert(OWO_PIN_USB_HOST_CC2_ADC == 7, "Issue #193 locks USB_HOST_CC2_ADC to GPIO7 (ADC1_CH6)");
_Static_assert(OWO_PIN_AUDIO_BCLK == 47, "Issue #193 moves AUDIO_BCLK to GPIO47");
_Static_assert(OWO_PIN_AUDIO_LRCLK == 48, "Issue #193 moves AUDIO_LRCLK to GPIO48");
#endif

/** Runtime snapshot of the compiled board pinout for validation tests. */
typedef struct {
    int8_t disp_cs;
    int8_t disp_clk;
    int8_t disp_d0;
    int8_t disp_d1;
    int8_t disp_d2;
    int8_t disp_d3;
    int8_t disp_rst;
    int8_t disp_te;
    int8_t disp_vdd_en;
    int8_t disp_el_en;
    int8_t i2c_sda;
    int8_t i2c_scl;
    int8_t rgb_data;
    int8_t pogo_dock_id_adc;
    int8_t pogo_dock_power_enable;
    int8_t pogo_dock_port4_overcurrent_n;
    int8_t usb_host_cc1_adc;
    int8_t usb_host_cc2_adc;
    int8_t audio_bclk;
    int8_t audio_lrclk;
    int8_t audio_din;
    int8_t audio_sd_mode;
    int8_t audio_pwr_en;
    int8_t usb_dn;
    int8_t usb_dp;
    int8_t uart0_tx;
    int8_t uart0_rx;
} owo_board_pins_t;

/** Returns the active board's pinout struct. */
static inline owo_board_pins_t owo_board_pins_active(void) {
    owo_board_pins_t pins = {
        .disp_cs = OWO_PIN_DISP_CS,
        .disp_clk = OWO_PIN_DISP_CLK,
        .disp_d0 = OWO_PIN_DISP_D0,
        .disp_d1 = OWO_PIN_DISP_D1,
        .disp_d2 = OWO_PIN_DISP_D2,
        .disp_d3 = OWO_PIN_DISP_D3,
        .disp_rst = OWO_PIN_DISP_RST,
        .disp_te = OWO_PIN_DISP_TE,
        .disp_vdd_en = OWO_PIN_DISP_VDD_EN,
        .disp_el_en = OWO_PIN_DISP_EL_EN,
        .i2c_sda = OWO_PIN_I2C_SDA,
        .i2c_scl = OWO_PIN_I2C_SCL,
        .rgb_data = OWO_PIN_RGB_DATA,
        .pogo_dock_id_adc = OWO_PIN_POGO_DOCK_ID_ADC,
        .pogo_dock_power_enable = OWO_PIN_POGO_DOCK_POWER_ENABLE,
        .pogo_dock_port4_overcurrent_n = OWO_PIN_POGO_DOCK_PORT4_OVERCURRENT_N,
        .usb_host_cc1_adc = OWO_PIN_USB_HOST_CC1_ADC,
        .usb_host_cc2_adc = OWO_PIN_USB_HOST_CC2_ADC,
        .audio_bclk = OWO_PIN_AUDIO_BCLK,
        .audio_lrclk = OWO_PIN_AUDIO_LRCLK,
        .audio_din = OWO_PIN_AUDIO_DIN,
        .audio_sd_mode = OWO_PIN_AUDIO_SD_MODE,
        .audio_pwr_en = OWO_PIN_AUDIO_PWR_EN,
        .usb_dn = OWO_PIN_USB_DN,
        .usb_dp = OWO_PIN_USB_DP,
        .uart0_tx = OWO_PIN_UART0_TX,
        .uart0_rx = OWO_PIN_UART0_RX,
    };
    return pins;
}

/** Validates that a pinout has no duplicate active pins and never touches GPIO35-37, flash, or strapping pins. */
static inline bool owo_board_pins_validate(const owo_board_pins_t *pins) {
    if (pins == 0) {
        return false;
    }
    const int8_t all_pins[] = {
        pins->disp_cs, pins->disp_clk, pins->disp_d0, pins->disp_d1,
        pins->disp_d2, pins->disp_d3, pins->disp_rst, pins->disp_te,
        pins->disp_vdd_en, pins->disp_el_en, pins->i2c_sda, pins->i2c_scl,
        pins->rgb_data, pins->pogo_dock_id_adc, pins->pogo_dock_power_enable,
        pins->pogo_dock_port4_overcurrent_n, pins->usb_host_cc1_adc,
        pins->usb_host_cc2_adc, pins->audio_bclk, pins->audio_lrclk,
        pins->audio_din, pins->audio_sd_mode, pins->audio_pwr_en,
        pins->usb_dn, pins->usb_dp, pins->uart0_tx, pins->uart0_rx,
    };
    const int pin_count = (int)(sizeof(all_pins) / sizeof(all_pins[0]));
    for (int i = 0; i < pin_count; i++) {
        const int8_t p = all_pins[i];
        if (!OWO_PIN_IS_SAFE_GPIO(p)) {
            return false;
        }
        if (p == OWO_PIN_NC) {
            continue;
        }
        for (int j = i + 1; j < pin_count; j++) {
            if (all_pins[j] == p) {
                return false;
            }
        }
    }
    return true;
}

#ifdef __cplusplus
}
#endif

#endif /* OWO_PINS_H */

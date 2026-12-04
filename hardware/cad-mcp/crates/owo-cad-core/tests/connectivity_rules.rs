//! TDD integration tests covering positive and negative cases for all 11 `connectivity-tests.toml` rule families.

mod common;

use std::collections::{BTreeMap, BTreeSet};
use std::error::Error;
use std::path::PathBuf;

use owo_cad_core::connectivity::{
    evaluate_connectivity_design, evaluate_connectivity_with_base_dir, parse_connectivity_suite,
};
use owo_cad_core::ir::{ComponentInstance, CopperLayer, OWO_CUSTOM_LIBRARY_NAME};
use owo_cad_core::units::PointMm;

type TestResult = Result<(), Box<dyn Error>>;

fn fixtures_dir() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("tests")
        .join("fixtures")
}

#[test]
fn all_11_connectivity_rule_kinds_pass_on_compliant_design() -> TestResult {
    let design = common::build_compliant_design();
    let netlist = design.to_netlist_snapshot()?;

    let toml_spec = r#"
schema_version = 1
board = "OwO-Synthetic-Board"

[[rules]]
id = "r01_pin_assert_exact"
kind = "pin_assert"
description = "MCU pin 3 drives DISPLAY_QSPI_CLOCK"
refdes = "U1"
pin = "3"
expected_net = "DISPLAY_QSPI_CLOCK"

[[rules]]
id = "r01b_pin_assert_same_net"
kind = "pin_assert"
description = "USB connector pin 3 and ESD pin 1 share host D+ net"
same_net = [
  { refdes = "J1", pin = "3" },
  { refdes = "U2", pin = "1" }
]

[[rules]]
id = "r02_series_chain_qspi"
kind = "series_chain"
description = "QSPI clock passes through 33R series damping resistor R1"
start_net = "DISPLAY_QSPI_CLOCK"
end_net = "DISPLAY_QSPI_CLOCK_DAMPED"
steps = [
  { refdes = "R1", deviceset = "RESISTOR_0603_33R", value = "33R" }
]

[[rules]]
id = "r03_no_connect_gpio35_37"
kind = "no_connect"
description = "ESP32-S3 OPI PSRAM pins GPIO35-37 strictly NC"
refdes = "U1"
pins = ["7", "8", "9"]
require_explicit_marker = true

[[rules]]
id = "r04_forbidden_hall_sensor"
kind = "forbidden"
description = "Zero Hall sensor per ADR-0012"
mpns = ["DRV5032FADBZR"]
devicesets = ["TI_DRV5032_HALL_SENSOR"]
nets = ["LEGACY_HALL_DETECT_N"]

[[rules]]
id = "r05_net_rule_dangling_and_pullup"
kind = "net_rule"
description = "Display CS has >=2 fanout and 10k pull-up to SYSTEM_3V3"
net = "DISPLAY_QSPI_CHIP_SELECT_N"
min_fanout = 2
max_fanout = 4
forbid_dangling = true
required_pull_to_net = "SYSTEM_3V3"
pull_resistor_ohms = 10000.0

[[rules]]
id = "r06_power_rail_vbus_ceiling"
kind = "power_rail"
description = "Unswitched VBUS capacitance <= 10 uF with bulk+HF decoupling and connected power pins"
net = "USB_HOST_5V_VBUS"
ground_net = "GND"
max_capacitance_uf = 10.0
require_local_bulk_and_hf = true
forbid_floating_power_pins = true
required_connected_pins = [{ refdes = "U1", pin = "5" }]

[[rules]]
id = "r07_two_terminal_pogo_id"
kind = "two_terminal"
description = "POGO_DOCK_ID 10k resistor to GND"
net_a = "POGO_DOCK_ID_ADC"
net_b = "GND"
expected_deviceset = "RESISTOR_0603_10K"
expected_ohms = 10000.0
min_count = 1

[[rules]]
id = "r08_voltage_divider_pogo_id"
kind = "voltage_divider"
description = "ADR-0012 10k/10k resistive divider inside 1.35-1.95V window"
top_net = "SYSTEM_3V3"
tap_net = "POGO_DOCK_ID_ADC"
bottom_net = "GND"
input_voltage_v = 3.3
input_tolerance_pct = 2.0
resistor_tolerance_pct = 1.0
min_v = 1.35
max_v = 1.95

[[rules]]
id = "r08b_voltage_divider_pr1_no_cap"
kind = "voltage_divider"
description = "330k/100k priority divider with zero tap capacitor"
top_net = "USB_HOST_5V_VBUS"
tap_net = "POWER_MUX_PRIORITY_TAP"
bottom_net = "GND"
input_voltage_v = 5.0
resistor_tolerance_pct = 1.0
min_v = 1.05
max_v = 1.25
forbid_cap_on_tap = true

[[rules]]
id = "r09_diff_pair_usb_host"
kind = "diff_pair"
description = "USB host D+/D- unbroken through USBLC6 ESD array U2 with zero stubs"
source_pos = { refdes = "J1", pin = "3" }
source_neg = { refdes = "J1", pin = "4" }
target_pos = { refdes = "U1", pin = "10" }
target_neg = { refdes = "U1", pin = "11" }
allowed_series_refdes = ["U2"]
forbid_single_ended_stubs = true

[[rules]]
id = "r10_firmware_c_header"
kind = "firmware_pin_lock"
description = "ESP32-S3 C header macro pin parity"
format = "c_header"
source_path = "sample_pins.h"
mcu_refdes = "U1"
pin_prefix = "GPIO"
[rules.expected_macro_nets]
OWO_PIN_DISPLAY_QSPI_CLK = "DISPLAY_QSPI_CLOCK"
OWO_PIN_DISPLAY_QSPI_CS = "DISPLAY_QSPI_CHIP_SELECT_N"
OWO_PIN_AUDIO_AMP_EN = "AUDIO_AMPLIFIER_ENABLE"
OWO_PIN_POGO_DOCK_ID_ADC = "POGO_DOCK_ID_ADC"

[[rules]]
id = "r10b_firmware_qmk_json"
kind = "firmware_pin_lock"
description = "QMK keyboard.json pin parity"
format = "qmk_keyboard_json"
source_path = "sample_keyboard.json"
mcu_refdes = "U1"
pin_prefix = ""
[rules.expected_macro_nets]
"matrix_pins.direct[0][0]" = "KEY_SWITCH_LEFT_INPUT"
"matrix_pins.direct[0][1]" = "KEY_SWITCH_MIDDLE_INPUT"
"matrix_pins.direct[0][2]" = "KEY_SWITCH_RIGHT_INPUT"
"ws2812.pin" = "AMBIENT_RGB_DATA_LINE"

[[rules]]
id = "r11_bom_consolidation"
kind = "bom_consolidation"
description = "Passive R/C/L ceilings and 100% OwO-Custom-Parts purity"
max_resistor_skus = 14
max_capacitor_skus = 8
max_inductor_skus = 1
max_total_passive_skus = 23
required_library = "OwO-Custom-Parts"
"#;

    let suite = parse_connectivity_suite(toml_spec)?;
    let report = evaluate_connectivity_with_base_dir(&suite, &netlist, Some(&fixtures_dir()))?;
    assert!(
        report.passed,
        "expected all 11 rule families to pass; failures: {:?}",
        report
            .results
            .iter()
            .filter(|r| !r.passed)
            .collect::<Vec<_>>()
    );
    assert_eq!(report.total_rules, 14);
    assert_eq!(report.failed_rules, 0);
    Ok(())
}

#[test]
fn negative_pin_assert_series_chain_no_connect_and_forbidden() -> TestResult {
    let mut design = common::build_compliant_design();
    // Break NC rule: wire pin 7 to GND and remove NC marker
    if let Some(u1) = design.components.get_mut("U1") {
        u1.no_connect_pins.remove("7");
        u1.pin_nets.insert("7".to_owned(), "GND".to_owned());
    }
    // Inject forbidden Hall sensor MPN
    design.components.insert(
        "U99".to_owned(),
        ComponentInstance {
            refdes: "U99".to_owned(),
            library: OWO_CUSTOM_LIBRARY_NAME.to_owned(),
            symbol_name: "TI_DRV5032_HALL_SENSOR".to_owned(),
            footprint_library: OWO_CUSTOM_LIBRARY_NAME.to_owned(),
            footprint_name: "SMD_0603_METRIC_1608".to_owned(),
            value: "DRV5032FADBZR".to_owned(),
            mpn: Some("DRV5032FADBZR".to_owned()),
            manufacturer: Some("TI".to_owned()),
            dnp: false,
            in_bom: true,
            on_board: true,
            sch_position: PointMm::new(10.0, 10.0),
            sch_angle_deg: 0.0,
            pcb_position: PointMm::new(60.0, 10.0),
            pcb_angle_deg: 0.0,
            pcb_layer: CopperLayer::FrontCu,
            pin_nets: BTreeMap::new(),
            no_connect_pins: BTreeSet::new(),
            properties: BTreeMap::new(),
        },
    );

    let toml_spec = r#"
board = "Negative-Set-A"

[[rules]]
id = "fail_pin_assert"
kind = "pin_assert"
refdes = "U1"
pin = "3"
expected_net = "WRONG_NET_NAME"

[[rules]]
id = "fail_series_chain"
kind = "series_chain"
start_net = "DISPLAY_QSPI_CLOCK"
end_net = "NONEXISTENT_END_NET"
steps = [{ refdes = "R1" }]

[[rules]]
id = "fail_no_connect"
kind = "no_connect"
refdes = "U1"
pins = ["7", "8", "9"]
require_explicit_marker = true

[[rules]]
id = "fail_forbidden"
kind = "forbidden"
mpns = ["DRV5032FADBZR"]
"#;
    let suite = parse_connectivity_suite(toml_spec)?;
    let report = evaluate_connectivity_design(&suite, &design)?;
    assert!(!report.passed);
    assert_eq!(report.failed_rules, 4);
    Ok(())
}

#[test]
fn negative_net_rule_power_rail_two_terminal_and_voltage_divider() -> TestResult {
    let mut design = common::build_compliant_design();
    // Push unswitched VBUS over 10.0 uF by adding a 10 uF cap -> 14.8 uF total
    let mut cap_pins = BTreeMap::new();
    cap_pins.insert("1".to_owned(), "USB_HOST_5V_VBUS".to_owned());
    cap_pins.insert("2".to_owned(), "GND".to_owned());
    design.components.insert(
        "C99".to_owned(),
        ComponentInstance {
            refdes: "C99".to_owned(),
            library: OWO_CUSTOM_LIBRARY_NAME.to_owned(),
            symbol_name: "CAPACITOR_0603_10UF".to_owned(),
            footprint_library: OWO_CUSTOM_LIBRARY_NAME.to_owned(),
            footprint_name: "SMD_0603_METRIC_1608".to_owned(),
            value: "10uF".to_owned(),
            mpn: Some("GRM188R61A106ME69D".to_owned()),
            manufacturer: Some("Murata".to_owned()),
            dnp: false,
            in_bom: true,
            on_board: true,
            sch_position: PointMm::new(15.0, 15.0),
            sch_angle_deg: 0.0,
            pcb_position: PointMm::new(55.0, 15.0),
            pcb_angle_deg: 0.0,
            pcb_layer: CopperLayer::FrontCu,
            pin_nets: cap_pins,
            no_connect_pins: BTreeSet::new(),
            properties: BTreeMap::new(),
        },
    );

    // Add illegal capacitor on POWER_MUX_PRIORITY_TAP (forbid_cap_on_tap regression)
    let mut illegal_tap_cap = BTreeMap::new();
    illegal_tap_cap.insert("1".to_owned(), "POWER_MUX_PRIORITY_TAP".to_owned());
    illegal_tap_cap.insert("2".to_owned(), "GND".to_owned());
    design.components.insert(
        "C100".to_owned(),
        ComponentInstance {
            refdes: "C100".to_owned(),
            library: OWO_CUSTOM_LIBRARY_NAME.to_owned(),
            symbol_name: "CAPACITOR_0603_100NF".to_owned(),
            footprint_library: OWO_CUSTOM_LIBRARY_NAME.to_owned(),
            footprint_name: "SMD_0603_METRIC_1608".to_owned(),
            value: "100nF".to_owned(),
            mpn: Some("GRM188R71E104KA01D".to_owned()),
            manufacturer: Some("Murata".to_owned()),
            dnp: false,
            in_bom: true,
            on_board: true,
            sch_position: PointMm::new(16.0, 16.0),
            sch_angle_deg: 0.0,
            pcb_position: PointMm::new(56.0, 16.0),
            pcb_angle_deg: 0.0,
            pcb_layer: CopperLayer::FrontCu,
            pin_nets: illegal_tap_cap,
            no_connect_pins: BTreeSet::new(),
            properties: BTreeMap::new(),
        },
    );

    // Add dangling single-pin net
    if let Some(u1) = design.components.get_mut("U1") {
        u1.pin_nets
            .insert("99".to_owned(), "DANGLING_SINGLE_PIN_NET".to_owned());
    }

    let toml_spec = r#"
board = "Negative-Set-B"

[[rules]]
id = "fail_dangling_net"
kind = "net_rule"
all_nets = true
forbid_dangling = true

[[rules]]
id = "fail_vbus_over_10uf"
kind = "power_rail"
net = "USB_HOST_5V_VBUS"
ground_net = "GND"
max_capacitance_uf = 10.0

[[rules]]
id = "fail_two_terminal_wrong_value"
kind = "two_terminal"
net_a = "POGO_DOCK_ID_ADC"
net_b = "GND"
expected_ohms = 4700.0

[[rules]]
id = "fail_divider_tap_cap"
kind = "voltage_divider"
top_net = "USB_HOST_5V_VBUS"
tap_net = "POWER_MUX_PRIORITY_TAP"
bottom_net = "GND"
input_voltage_v = 5.0
min_v = 1.05
max_v = 1.25
forbid_cap_on_tap = true
"#;
    let suite = parse_connectivity_suite(toml_spec)?;
    let report = evaluate_connectivity_design(&suite, &design)?;
    assert!(!report.passed);
    assert_eq!(report.failed_rules, 4);
    Ok(())
}

#[test]
fn negative_diff_pair_firmware_lock_and_bom_consolidation() -> TestResult {
    let mut design = common::build_compliant_design();

    // Introduce single-ended stub on MCU_USB_D_POSITIVE
    if let Some(r1) = design.components.get_mut("R12") {
        r1.pin_nets
            .insert("2".to_owned(), "MCU_USB_D_POSITIVE".to_owned());
    }
    // Introduce foreign library component (GPLIB_*)
    if let Some(r8) = design.components.get_mut("R8") {
        r8.library = "GPLIB_GENERIC".to_owned();
    }

    let toml_spec = r##"
board = "Negative-Set-C"

[[rules]]
id = "fail_diff_pair_stub"
kind = "diff_pair"
source_pos = { refdes = "J1", pin = "3" }
source_neg = { refdes = "J1", pin = "4" }
target_pos = { refdes = "U1", pin = "10" }
target_neg = { refdes = "U1", pin = "11" }
allowed_series_refdes = ["U2"]
forbid_single_ended_stubs = true

[[rules]]
id = "fail_firmware_mismatch"
kind = "firmware_pin_lock"
format = "c_header"
source_text = "#define OWO_PIN_DISPLAY_QSPI_CLK 10\n"
mcu_refdes = "U1"
pin_prefix = "GPIO"
[rules.expected_macro_nets]
OWO_PIN_DISPLAY_QSPI_CLK = "DISPLAY_QSPI_CLOCK"

[[rules]]
id = "fail_bom_purity_and_sku"
kind = "bom_consolidation"
max_resistor_skus = 2
required_library = "OwO-Custom-Parts"
"##;
    let suite = parse_connectivity_suite(toml_spec)?;
    let report = evaluate_connectivity_design(&suite, &design)?;
    assert!(!report.passed);
    assert_eq!(report.failed_rules, 3);
    Ok(())
}

#[test]
fn voltage_divider_catches_worst_case_tolerance_overflow_and_firmware_rejects_traversal()
-> TestResult {
    let design = common::build_compliant_design();

    // Nominal 10k/10k on 3.3V = 1.65V (inside 1.60..1.70V), but with 5% resistors worst-case is [1.493V, 1.815V] -> MUST fail!
    let tight_divider_toml = r#"
board = "Tolerance-Boundary"

[[rules]]
id = "divider_worst_case_breach"
kind = "voltage_divider"
top_net = "SYSTEM_3V3"
tap_net = "POGO_DOCK_ID_ADC"
bottom_net = "GND"
input_voltage_v = 3.3
resistor_tolerance_pct = 5.0
min_v = 1.60
max_v = 1.70
"#;
    let suite = parse_connectivity_suite(tight_divider_toml)?;
    let report = evaluate_connectivity_design(&suite, &design)?;
    assert!(!report.passed);
    assert_eq!(report.failed_rules, 1);

    // Path traversal in firmware_pin_lock source_path must fail closed with InvalidConnectivityRule
    let traversal_toml = r#"
board = "Traversal-Reject"

[[rules]]
id = "bad_path"
kind = "firmware_pin_lock"
format = "c_header"
source_path = "../../etc/passwd"
mcu_refdes = "U1"
[rules.expected_macro_nets]
FOO = "BAR"
"#;
    let bad_suite = parse_connectivity_suite(traversal_toml)?;
    let err = evaluate_connectivity_design(&bad_suite, &design).err();
    assert!(matches!(
        err,
        Some(owo_cad_core::error::CadCoreError::InvalidConnectivityRule { .. })
    ));
    Ok(())
}

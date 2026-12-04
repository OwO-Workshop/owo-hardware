//! TDD integration tests covering positive and negative cases for all 7 OwO linter rules.

mod common;

use std::collections::BTreeMap;
use std::error::Error;

use owo_cad_core::ir::{
    ComponentInstance, CopperLayer, CopperZone, LibraryTableEntry, NetDef, OWO_CUSTOM_LIBRARY_NAME,
    TrackSegment, ViaDef,
};
use owo_cad_core::linter::{LintConfig, LintReport, OwORule, lint_design};
use owo_cad_core::units::{PointMm, RectMm};

type TestResult = Result<(), Box<dyn Error>>;

#[test]
fn compliant_design_passes_all_7_owo_linter_rules_and_serializes_to_json() -> TestResult {
    let design = common::build_compliant_design();
    let mut config = LintConfig::owo_defaults();
    config
        .required_decoupled_rails
        .insert("SYSTEM_3V3".to_owned());

    let report = lint_design(&design, &config);
    assert!(
        report.passed,
        "expected compliant design to pass all 7 lint rules, got findings: {:?}",
        report.findings
    );
    assert_eq!(report.error_count, 0);
    // Verify JSON round-trip stability
    let json = serde_json::to_string_pretty(&report)?;
    let decoded: LintReport = serde_json::from_str(&json)?;
    assert_eq!(report, decoded);
    Ok(())
}

#[test]
fn rule_1_rejects_vbus_over_10uf_and_missing_rail_decoupling() -> TestResult {
    let mut design = common::build_compliant_design();
    // Add extra 10 uF on USB_HOST_5V_VBUS -> 14.8 uF > 10.0 uF ceiling
    let mut pins = BTreeMap::new();
    pins.insert("1".to_owned(), "USB_HOST_5V_VBUS".to_owned());
    pins.insert("2".to_owned(), "GND".to_owned());
    design.components.insert(
        "C50".to_owned(),
        ComponentInstance {
            refdes: "C50".to_owned(),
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
            sch_position: PointMm::new(20.0, 20.0),
            sch_angle_deg: 0.0,
            pcb_position: PointMm::new(52.0, 20.0),
            pcb_angle_deg: 0.0,
            pcb_layer: CopperLayer::FrontCu,
            pin_nets: pins,
            no_connect_pins: Default::default(),
            properties: BTreeMap::new(),
        },
    );
    // Remove HF bypass cap from SYSTEM_3V3
    design.components.remove("C4");

    let mut config = LintConfig::owo_defaults();
    config
        .required_decoupled_rails
        .insert("SYSTEM_3V3".to_owned());

    let report = lint_design(&design, &config);
    assert!(!report.passed);
    let rule1_findings: Vec<_> = report
        .findings
        .iter()
        .filter(|f| f.rule == OwORule::Rule1DecouplingAndVbus)
        .collect();
    assert!(rule1_findings.len() >= 2);
    Ok(())
}

#[test]
fn rule_2_rejects_degenerate_duplicate_and_gratuitous_meander_tracks() -> TestResult {
    let mut design = common::build_compliant_design();
    // Zero-length degenerate segment
    design.tracks.push(TrackSegment {
        start: PointMm::new(20.0, 10.0),
        end: PointMm::new(20.0, 10.0),
        width_mm: 0.15,
        layer: CopperLayer::FrontCu,
        net: "DISPLAY_QSPI_CLOCK".to_owned(),
    });
    // Exact duplicate segment
    let dup = TrackSegment {
        start: PointMm::new(22.0, 10.0),
        end: PointMm::new(26.0, 10.0),
        width_mm: 0.15,
        layer: CopperLayer::FrontCu,
        net: "DISPLAY_QSPI_CLOCK".to_owned(),
    };
    design.tracks.push(dup.clone());
    design.tracks.push(dup);

    let report = lint_design(&design, &LintConfig::owo_defaults());
    assert!(!report.passed);
    assert!(
        report
            .findings
            .iter()
            .any(|f| f.rule == OwORule::Rule2StraightRouting)
    );
    Ok(())
}

#[test]
fn rule_3_enforces_130_degree_minimum_corner_boundary_and_t_junctions() -> TestResult {
    let config = LintConfig::owo_defaults();

    // Helper: create a two-segment corner at (30, 30) with interior angle `angle_deg`
    let lint_corner_angle = |angle_deg: f64| -> LintReport {
        let mut design = common::build_compliant_design();
        design.tracks.clear();
        design.arcs.clear();
        // First ray: from (30, 30) to (25, 30) -> direction (-1, 0) (180 deg)
        // Second ray: from (30, 30) along angle `180 - angle_deg`
        let rad = (180.0 - angle_deg).to_radians();
        let end = PointMm::new(30.0 + 5.0 * rad.cos(), 30.0 + 5.0 * rad.sin());
        design.tracks.push(TrackSegment {
            start: PointMm::new(25.0, 30.0),
            end: PointMm::new(30.0, 30.0),
            width_mm: 0.15,
            layer: CopperLayer::FrontCu,
            net: "DISPLAY_QSPI_CLOCK".to_owned(),
        });
        design.tracks.push(TrackSegment {
            start: PointMm::new(30.0, 30.0),
            end,
            width_mm: 0.15,
            layer: CopperLayer::FrontCu,
            net: "DISPLAY_QSPI_CLOCK".to_owned(),
        });
        lint_design(&design, &config)
    };

    // Strict boundary tests required by #80:
    // 90 deg = fail, 89 deg = fail, 129 deg = fail, 135 deg = pass, 180 deg = pass
    for failing_angle in [45.0, 89.0, 90.0, 129.0, 129.9] {
        let report = lint_corner_angle(failing_angle);
        assert!(
            !report.passed
                && report
                    .findings
                    .iter()
                    .any(|f| f.rule == OwORule::Rule3ZeroNinetyDegreeBends),
            "expected corner angle {failing_angle} deg to fail Rule 3"
        );
    }

    for passing_angle in [130.0, 135.0, 180.0] {
        let report = lint_corner_angle(passing_angle);
        assert!(
            report.passed,
            "expected corner angle {passing_angle} deg to pass Rule 3, got {:?}",
            report.findings
        );
    }

    // Unchamfered 90-degree T-junction (endpoint landing on segment interior) MUST fail
    let mut t_design = common::build_compliant_design();
    t_design.tracks.clear();
    t_design.tracks.push(TrackSegment {
        start: PointMm::new(20.0, 30.0),
        end: PointMm::new(40.0, 30.0),
        width_mm: 0.15,
        layer: CopperLayer::FrontCu,
        net: "DISPLAY_QSPI_CLOCK".to_owned(),
    });
    t_design.tracks.push(TrackSegment {
        start: PointMm::new(30.0, 30.0),
        end: PointMm::new(30.0, 35.0),
        width_mm: 0.15,
        layer: CopperLayer::FrontCu,
        net: "DISPLAY_QSPI_CLOCK".to_owned(),
    });
    let t_report = lint_design(&t_design, &config);
    assert!(
        !t_report.passed
            && t_report
                .findings
                .iter()
                .any(|f| f.rule == OwORule::Rule3ZeroNinetyDegreeBends),
        "expected unchamfered 90-degree T-junction to fail Rule 3"
    );
    Ok(())
}

#[test]
fn rule_4_rejects_l2_gnd_slot_and_rf_keepout_intrusions() -> TestResult {
    let config = LintConfig::owo_defaults();

    // Case A: Signal track cutting In1.Cu (L2 GND slot)
    let mut l2_slot = common::build_compliant_design();
    l2_slot.tracks.push(TrackSegment {
        start: PointMm::new(20.0, 20.0),
        end: PointMm::new(35.0, 20.0),
        width_mm: 0.15,
        layer: CopperLayer::Inner1Cu,
        net: "DISPLAY_QSPI_CLOCK".to_owned(),
    });
    let r_slot = lint_design(&l2_slot, &config);
    assert!(
        !r_slot.passed
            && r_slot
                .findings
                .iter()
                .any(|f| f.rule == OwORule::Rule4StackupPlanesAndKeepouts)
    );

    // Case B: Track crossing inside -X RF keepout [0..9.5, 10.5..33.5]
    let mut rf_track = common::build_compliant_design();
    rf_track.tracks.push(TrackSegment {
        start: PointMm::new(4.0, 15.0),
        end: PointMm::new(12.0, 15.0),
        width_mm: 0.15,
        layer: CopperLayer::FrontCu,
        net: "DISPLAY_QSPI_CLOCK".to_owned(),
    });
    let r_track = lint_design(&rf_track, &config);
    assert!(
        !r_track.passed
            && r_track
                .findings
                .iter()
                .any(|f| f.rule == OwORule::Rule4StackupPlanesAndKeepouts)
    );

    // Case C: Via placed inside RF keepout
    let mut rf_via = common::build_compliant_design();
    rf_via.vias.push(ViaDef {
        at: PointMm::new(5.0, 20.0),
        size_mm: 0.55,
        drill_mm: 0.30,
        layers: (CopperLayer::FrontCu, CopperLayer::BackCu),
        net: "GND".to_owned(),
    });
    let r_via = lint_design(&rf_via, &config);
    assert!(
        !r_via.passed
            && r_via
                .findings
                .iter()
                .any(|f| f.rule == OwORule::Rule4StackupPlanesAndKeepouts)
    );

    // Case D: Copper pour overlapping RF keepout
    let mut rf_zone = common::build_compliant_design();
    rf_zone.zones.push(CopperZone {
        name: Some("BAD_POUR".to_owned()),
        net: "SYSTEM_3V3".to_owned(),
        layer: CopperLayer::Inner2Cu,
        priority: 1,
        clearance_mm: 0.2,
        min_thickness_mm: 0.1,
        polygon: RectMm::new(0.5, 12.0, 15.0, 30.0).to_polygon(),
        filled_polygons: Vec::new(),
    });
    let r_zone = lint_design(&rf_zone, &config);
    assert!(
        !r_zone.passed
            && r_zone
                .findings
                .iter()
                .any(|f| f.rule == OwORule::Rule4StackupPlanesAndKeepouts)
    );
    Ok(())
}

#[test]
fn rule_5_rejects_cryptic_net_names_like_amp_en() -> TestResult {
    let mut design = common::build_compliant_design();
    design.nets.insert(
        "AMP_EN".to_owned(),
        NetDef {
            name: "AMP_EN".to_owned(),
            net_class: None,
            is_power: false,
        },
    );
    let report = lint_design(&design, &LintConfig::owo_defaults());
    assert!(!report.passed);
    assert!(
        report
            .findings
            .iter()
            .any(|f| f.rule == OwORule::Rule5VerboseNaming && f.message.contains("AMP_EN"))
    );
    Ok(())
}

#[test]
fn rule_6_rejects_gplib_and_non_kiprjmod_library_tables() -> TestResult {
    let mut design = common::build_compliant_design();
    if let Some(r1) = design.components.get_mut("R1") {
        r1.library = "GPLIB_RESISTORS".to_owned();
    }
    design.sym_lib_table.push(LibraryTableEntry {
        name: "GPLIB_RESISTORS".to_owned(),
        lib_type: "KiCad".to_owned(),
        uri: "/opt/vendor/gplib.kicad_sym".to_owned(),
        options: String::new(),
        description: "Foreign library".to_owned(),
    });
    let report = lint_design(&design, &LintConfig::owo_defaults());
    assert!(!report.passed);
    let rule6_count = report
        .findings
        .iter()
        .filter(|f| f.rule == OwORule::Rule6CustomLibraryPurity)
        .count();
    assert!(rule6_count >= 2);
    Ok(())
}

#[test]
fn rule_7_rejects_passive_bom_sku_overflow() -> TestResult {
    let design = common::build_compliant_design();
    let mut config = LintConfig::owo_defaults();
    config.max_resistor_skus = 2; // compliant design uses 4 unique resistor SKUs (33R, 10K, 100K, 330K)

    let report = lint_design(&design, &config);
    assert!(!report.passed);
    assert!(
        report
            .findings
            .iter()
            .any(|f| f.rule == OwORule::Rule7BomConsolidation)
    );
    Ok(())
}

#[test]
fn rule_2_and_rule_4_edge_cases_meander_pad_keepout_and_finish() -> TestResult {
    let config = LintConfig::owo_defaults();

    // Gratuitous meander on a 4-segment unbranched chain (direct span 2 mm, routed length 22 mm -> ratio 11 > 4)
    let mut meander = common::build_compliant_design();
    meander.tracks.clear();
    let pts = [
        PointMm::new(20.0, 10.0),
        PointMm::new(20.0, 20.0),
        PointMm::new(21.0, 21.0),
        PointMm::new(22.0, 20.0),
        PointMm::new(22.0, 10.0),
    ];
    for pair in pts.windows(2) {
        meander.tracks.push(TrackSegment {
            start: pair[0],
            end: pair[1],
            width_mm: 0.15,
            layer: CopperLayer::FrontCu,
            net: "DISPLAY_QSPI_CLOCK".to_owned(),
        });
    }
    let m_report = lint_design(&meander, &config);
    assert!(
        m_report
            .findings
            .iter()
            .any(|f| f.code == "RULE2_EXCESSIVE_MEANDER")
    );

    // Pad placed inside RF keepout + green HASL finish + missing L2 GND plane
    let mut bad_board = common::build_compliant_design();
    if let Some(r1) = bad_board.components.get_mut("R1") {
        r1.pcb_position = PointMm::new(5.0, 20.0);
    }
    bad_board.board_finish.solder_mask_color = "Green".to_owned();
    bad_board.board_finish.copper_finish = "HASL".to_owned();
    bad_board.zones.clear();

    let b_report = lint_design(&bad_board, &config);
    assert!(
        b_report
            .findings
            .iter()
            .any(|f| f.code == "RULE4_KEEPOUT_PAD_INTRUSION")
    );
    assert!(
        b_report
            .findings
            .iter()
            .any(|f| f.code == "RULE4_FINISH_OR_STACKUP")
    );
    assert!(
        b_report
            .findings
            .iter()
            .any(|f| f.code == "RULE4_MISSING_L2_GND_PLANE")
    );
    Ok(())
}

//! TDD integration tests for KiCad 10 S-expression AST, UUIDv5, shared `DesignIr` emission, and round-trip parsing.

mod common;

use std::error::Error;

use owo_cad_core::emit::{
    emit_fp_lib_table, emit_kicad_dru, emit_kicad_mod, emit_kicad_pcb, emit_kicad_pro,
    emit_kicad_sch, emit_kicad_sym_lib, emit_project_bundle, emit_sym_lib_table,
};
use owo_cad_core::error::CadCoreError;
use owo_cad_core::ir::{
    DesignIr, KICAD_MOD_VERSION, KICAD_PCB_VERSION, KICAD_SCH_VERSION, KICAD_SYM_VERSION,
    LibraryTableEntry, OWO_CUSTOM_LIBRARY_NAME, parse_kicad_netlist, parse_kicad_pcb,
    parse_kicad_sch, parse_lib_table,
};
use owo_cad_core::sexpr::{
    Sexpr, format_sexpr, format_sexpr_stream, parse_sexpr, parse_sexpr_stream,
};
use owo_cad_core::uuid5::{NAMESPACE_DNS, NAMESPACE_URL, owo_kicad_uuid, uuid_v5};

type TestResult = Result<(), Box<dyn Error>>;

#[test]
fn uuid_v5_matches_rfc_4122_and_is_deterministic() -> TestResult {
    // RFC 4122 / Python uuid.uuid5(uuid.NAMESPACE_DNS, "python.org") = 886313e1-3b8a-5372-9b90-0c9aee199e5d
    assert_eq!(
        uuid_v5(&NAMESPACE_DNS, "python.org"),
        "886313e1-3b8a-5372-9b90-0c9aee199e5d"
    );
    let first = uuid_v5(&NAMESPACE_URL, "owo-hardware:kicad10:root");
    let second = owo_kicad_uuid("root");
    assert_eq!(first, second);
    assert_eq!(first.len(), 36);
    // Version nibble must be '5' and variant nibble in {8, 9, a, b}
    assert_eq!(first.as_bytes().get(14).copied(), Some(b'5'));
    let variant = first.as_bytes().get(19).copied();
    assert!(matches!(
        variant,
        Some(b'8') | Some(b'9') | Some(b'a') | Some(b'b')
    ));
    Ok(())
}

#[test]
fn sexpr_parse_format_round_trip_is_byte_identical() -> TestResult {
    let input = r#"(kicad_sch
	(version 20250114)
	(generator "owo-cad-core")
	(property "Description" "Line1 \"quoted\" \\ backslash")
	(pts
		(xy 0 0)
		(xy 12.5 -4.25)
	)
)
"#;
    let ast_first = parse_sexpr(input)?;
    let formatted_first = format_sexpr(&ast_first);
    let ast_second = parse_sexpr(&formatted_first)?;
    let formatted_second = format_sexpr(&ast_second);

    assert!(ast_first.eq_ignoring_spans(&ast_second));
    assert_eq!(formatted_first, formatted_second);
    assert_eq!(ast_first.head(), Some("kicad_sch"));
    assert_eq!(ast_first.child_str("version"), Some("20250114"));
    Ok(())
}

#[test]
fn sexpr_stream_parses_kicad_dru_with_comments_and_reports_span_errors() -> TestResult {
    let dru = r#"
(version 1)
# PCBWay matte-black mask dam rule
(rule "PCBWay_Min_Track_Width"
	(constraint track_width (min 0.10mm))
)
"#;
    let forms = parse_sexpr_stream(dru)?;
    assert_eq!(forms.len(), 2);
    assert_eq!(forms[0].head(), Some("version"));
    assert_eq!(forms[1].head(), Some("rule"));
    let formatted = format_sexpr_stream(&forms);
    let reparsed = parse_sexpr_stream(&formatted)?;
    assert_eq!(forms.len(), reparsed.len());
    assert!(forms[1].eq_ignoring_spans(&reparsed[1]));

    let bad = "(kicad_pcb\n\t(version 20260206\n";
    let err = parse_sexpr(bad).err();
    match err {
        Some(CadCoreError::SexprParse { line, column, .. }) => {
            assert!(line >= 1);
            assert!(column >= 1);
        }
        other => return Err(format!("expected SexprParse error, got {other:?}").into()),
    }

    let trailing = "(a) (b)";
    assert!(matches!(
        parse_sexpr(trailing),
        Err(CadCoreError::SexprParse { .. })
    ));
    Ok(())
}

#[test]
fn shared_design_ir_emits_matched_kicad10_files_with_identical_uuid_paths() -> TestResult {
    let design = common::build_compliant_design();
    let bundle_a = emit_project_bundle(&design)?;
    let bundle_b = emit_project_bundle(&design)?;

    // Byte-for-byte deterministic regeneration
    assert_eq!(bundle_a, bundle_b);

    // Check exact KiCad 10 file version headers
    let sch_ast = parse_sexpr(&bundle_a.sch)?;
    assert_eq!(sch_ast.head(), Some("kicad_sch"));
    assert_eq!(
        sch_ast.child_str("version"),
        Some(KICAD_SCH_VERSION.to_string().as_str())
    );

    let pcb_ast = parse_sexpr(&bundle_a.pcb)?;
    assert_eq!(pcb_ast.head(), Some("kicad_pcb"));
    assert_eq!(
        pcb_ast.child_str("version"),
        Some(KICAD_PCB_VERSION.to_string().as_str())
    );

    let sym_ast = parse_sexpr(&bundle_a.sym_lib)?;
    assert_eq!(sym_ast.head(), Some("kicad_symbol_lib"));
    assert_eq!(
        sym_ast.child_str("version"),
        Some(KICAD_SYM_VERSION.to_string().as_str())
    );

    let Some(fp_0603) = bundle_a.footprints.get("SMD_0603_METRIC_1608") else {
        return Err("missing emitted SMD_0603_METRIC_1608 .kicad_mod".into());
    };
    let mod_ast = parse_sexpr(fp_0603)?;
    assert_eq!(mod_ast.head(), Some("footprint"));
    assert_eq!(
        mod_ast.child_str("version"),
        Some(KICAD_MOD_VERSION.to_string().as_str())
    );

    // Verify 1:1 UUIDv5 path parity between parsed .kicad_sch and .kicad_pcb
    let parsed_sch = parse_kicad_sch(&bundle_a.sch)?;
    let parsed_pcb = parse_kicad_pcb(&bundle_a.pcb)?;

    assert_eq!(parsed_sch.version, KICAD_SCH_VERSION);
    assert_eq!(parsed_pcb.version, KICAD_PCB_VERSION);
    assert_eq!(parsed_sch.components.len(), design.components.len());
    assert_eq!(parsed_pcb.footprints.len(), design.components.len());

    for (refdes, sch_comp) in &parsed_sch.components {
        let Some(pcb_fp) = parsed_pcb.footprints.get(refdes) else {
            return Err(format!("missing PCB footprint for schematic component {refdes}").into());
        };
        let expected_path = design.component_instance_path(refdes);
        assert_eq!(sch_comp.instance_path, expected_path);
        assert_eq!(pcb_fp.path.as_deref(), Some(expected_path.as_str()));
        assert_eq!(sch_comp.library, OWO_CUSTOM_LIBRARY_NAME);
        assert_eq!(pcb_fp.library, OWO_CUSTOM_LIBRARY_NAME);
    }

    // Verify .kicad_pro JSON + .kicad_dru PCBWay rules
    let pro_json: serde_json::Value = serde_json::from_str(&bundle_a.pro)?;
    assert_eq!(
        pro_json["board"]["design_settings"]["rules"]["min_clearance"],
        serde_json::json!(0.10)
    );
    assert!(bundle_a.dru.contains("0.10mm"));
    assert!(bundle_a.dru.contains("0.30mm"));
    assert!(bundle_a.dru.contains("0.127mm"));
    assert!(bundle_a.dru.contains("ESP32_ANTENNA_KEEPOUT"));

    // Verify ${KIPRJMOD} library tables round-trip cleanly
    assert!(bundle_a.sym_lib_table.contains("${KIPRJMOD}"));
    assert!(bundle_a.fp_lib_table.contains("${KIPRJMOD}"));
    let parsed_sym_tbl = parse_lib_table(&bundle_a.sym_lib_table)?;
    let parsed_fp_tbl = parse_lib_table(&bundle_a.fp_lib_table)?;
    assert_eq!(parsed_sym_tbl.len(), 1);
    assert_eq!(parsed_fp_tbl.len(), 1);
    assert_eq!(parsed_sym_tbl[0].name, OWO_CUSTOM_LIBRARY_NAME);
    assert_eq!(parsed_fp_tbl[0].name, OWO_CUSTOM_LIBRARY_NAME);

    // Individual emitters match bundle outputs byte-for-byte
    assert_eq!(emit_kicad_sch(&design)?, bundle_a.sch);
    assert_eq!(emit_kicad_pcb(&design)?, bundle_a.pcb);
    assert_eq!(emit_kicad_sym_lib(&design.symbols)?, bundle_a.sym_lib);
    assert_eq!(emit_kicad_pro(&design)?, bundle_a.pro);
    assert_eq!(emit_kicad_dru(&design), bundle_a.dru);
    if let Some(fp_def) = design
        .footprints
        .get("OwO-Custom-Parts:SMD_0603_METRIC_1608")
    {
        assert_eq!(emit_kicad_mod(fp_def)?, *fp_0603);
    }
    Ok(())
}

#[test]
fn round_trip_design_ir_from_emitted_kicad_files_preserves_connectivity_and_geometry() -> TestResult
{
    let original = common::build_compliant_design();
    let sch_text = emit_kicad_sch(&original)?;
    let pcb_text = emit_kicad_pcb(&original)?;

    let reconstructed = DesignIr::from_kicad_files(&sch_text, &pcb_text)?;

    assert_eq!(reconstructed.components.len(), original.components.len());
    assert_eq!(reconstructed.tracks.len(), original.tracks.len());
    assert_eq!(reconstructed.arcs.len(), original.arcs.len());
    assert_eq!(reconstructed.vias.len(), original.vias.len());
    assert_eq!(reconstructed.zones.len(), original.zones.len());
    assert_eq!(reconstructed.keepouts.len(), original.keepouts.len());

    let Some(u1) = reconstructed.components.get("U1") else {
        return Err("missing U1 in reconstructed DesignIr".into());
    };
    assert_eq!(
        u1.pin_nets.get("3").map(String::as_str),
        Some("DISPLAY_QSPI_CLOCK")
    );
    assert!(u1.no_connect_pins.contains("7"));
    assert!(u1.no_connect_pins.contains("8"));
    assert!(u1.no_connect_pins.contains("9"));
    assert_eq!(reconstructed.board_finish.solder_mask_color, "Black");
    assert_eq!(reconstructed.board_finish.copper_finish, "ENIG");
    Ok(())
}

#[test]
fn library_tables_reject_hardcoded_paths_violating_adr0002() -> TestResult {
    let bad_entries = vec![LibraryTableEntry {
        name: OWO_CUSTOM_LIBRARY_NAME.to_owned(),
        lib_type: "KiCad".to_owned(),
        uri: "/opt/local/OwO-Custom-Parts.kicad_sym".to_owned(),
        options: String::new(),
        description: "Hardcoded absolute path".to_owned(),
    }];
    assert!(matches!(
        emit_sym_lib_table(&bad_entries),
        Err(CadCoreError::InvalidLibraryUri { .. })
    ));
    assert!(matches!(
        emit_fp_lib_table(&bad_entries),
        Err(CadCoreError::InvalidLibraryUri { .. })
    ));
    Ok(())
}

#[test]
fn parses_kicad_exported_sexpr_netlist() -> TestResult {
    let net_doc = r#"(export (version "E")
	(components
		(comp (ref "R1") (value "10k") (footprint "OwO-Custom-Parts:SMD_0603_METRIC_1608")
			(libsource (lib "OwO-Custom-Parts") (part "RESISTOR_0603_10K"))
		)
		(comp (ref "U1") (value "ESP32-S3") (footprint "OwO-Custom-Parts:MCU_QFN_SYNTHETIC")
			(libsource (lib "OwO-Custom-Parts") (part "ESP32_S3_SYNTHETIC_MCU"))
		)
	)
	(nets
		(net (code "1") (name "SYSTEM_3V3")
			(node (ref "R1") (pin "1") (pinfunction "TERMINAL_1") (pintype "passive"))
			(node (ref "U1") (pin "1") (pinfunction "VDD_3V3") (pintype "power_in"))
		)
		(net (code "2") (name "GND")
			(node (ref "R1") (pin "2") (pinfunction "TERMINAL_2") (pintype "passive"))
			(node (ref "U1") (pin "2") (pinfunction "GND") (pintype "power_in"))
		)
	)
)
"#;
    let snapshot = parse_kicad_netlist(net_doc)?;
    assert_eq!(snapshot.components.len(), 2);
    assert_eq!(snapshot.nets.len(), 2);
    assert!(snapshot.nets.contains_key("SYSTEM_3V3"));
    assert!(snapshot.nets.contains_key("GND"));
    // Ensure Sexpr builder helper works as expected
    let tiny = Sexpr::list(vec![Sexpr::symbol("net"), Sexpr::string("GND")]);
    assert_eq!(format_sexpr(&tiny).trim(), "(net \"GND\")");
    Ok(())
}

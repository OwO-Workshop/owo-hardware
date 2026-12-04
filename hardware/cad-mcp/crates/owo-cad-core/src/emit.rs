//! Canonical deterministic KiCad 10 file emitters synthesized from a shared `DesignIr`.

use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};

use crate::error::{CadCoreError, CadCoreResult};
use crate::ir::{
    ComponentInstance, CopperLayer, CopperZone, DesignIr, FootprintDef, KICAD_MOD_VERSION,
    KICAD_PCB_VERSION, KICAD_SCH_VERSION, KICAD_SYM_VERSION, KeepoutZone, LibraryTableEntry,
    PadDef, SymbolDef, TrackArc, TrackSegment, ViaDef, transform_schematic_pin,
};
use crate::sexpr::{Sexpr, format_kicad_number, format_sexpr};
use crate::units::PointMm;
use crate::uuid5::{hierarchical_path, owo_kicad_uuid};

/// Complete set of deterministic KiCad 10 project files emitted from one `DesignIr`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct EmittedProjectBundle {
    /// Synthesized `.kicad_sch` content (`version 20250114`).
    pub sch: String,
    /// Synthesized `.kicad_pcb` content (`version 20260206`).
    pub pcb: String,
    /// Synthesized `.kicad_sym` library content (`version 20251024`).
    pub sym_lib: String,
    /// Synthesized `.kicad_mod` files (`version 20260206`) keyed by footprint name.
    pub footprints: BTreeMap<String, String>,
    /// Synthesized `.kicad_pro` JSON project settings.
    pub pro: String,
    /// Synthesized `.kicad_dru` custom PCBWay 4-layer design rules.
    pub dru: String,
    /// Synthesized `${KIPRJMOD}` `sym-lib-table`.
    pub sym_lib_table: String,
    /// Synthesized `${KIPRJMOD}` `fp-lib-table`.
    pub fp_lib_table: String,
}

/// Validates that a library URI uses `${KIPRJMOD}` and contains no hardcoded host paths (`ADR-0002`).
pub fn validate_project_local_uri(uri: &str) -> CadCoreResult<()> {
    let trimmed = uri.trim();
    if trimmed.is_empty() {
        return Err(CadCoreError::InvalidLibraryUri {
            uri: uri.to_owned(),
            reason: "library URI must not be empty".to_owned(),
        });
    }
    if !trimmed.starts_with("${KIPRJMOD}/") {
        return Err(CadCoreError::InvalidLibraryUri {
            uri: uri.to_owned(),
            reason: "library URI must begin with '${KIPRJMOD}/' per ADR-0002".to_owned(),
        });
    }
    if trimmed.contains('\\') || trimmed.contains('\0') {
        return Err(CadCoreError::InvalidLibraryUri {
            uri: uri.to_owned(),
            reason: "library URI contains illegal backslash or NUL character".to_owned(),
        });
    }
    Ok(())
}

/// Builds a KiCad schematic `(property "<name>" "<value>" ...)` S-expression.
fn sch_property(name: &str, value: &str, at: PointMm, hide: bool) -> Sexpr {
    let mut items = vec![
        Sexpr::symbol("property"),
        Sexpr::string(name),
        Sexpr::string(value),
        Sexpr::list(vec![
            Sexpr::symbol("at"),
            Sexpr::number(at.x),
            Sexpr::number(at.y),
            Sexpr::int(0),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("effects"),
            Sexpr::list(vec![
                Sexpr::symbol("font"),
                Sexpr::list(vec![
                    Sexpr::symbol("size"),
                    Sexpr::number(1.27),
                    Sexpr::number(1.27),
                ]),
            ]),
        ]),
    ];
    if hide {
        items.insert(
            4,
            Sexpr::list(vec![Sexpr::symbol("hide"), Sexpr::symbol("yes")]),
        );
    }
    Sexpr::list(items)
}

/// Builds a KiCad PCB footprint `(property "<name>" "<value>" ...)` S-expression.
fn pcb_property(
    name: &str,
    value: &str,
    at: PointMm,
    layer: &str,
    hide: bool,
    uuid: &str,
) -> Sexpr {
    let mut items = vec![
        Sexpr::symbol("property"),
        Sexpr::string(name),
        Sexpr::string(value),
        Sexpr::list(vec![
            Sexpr::symbol("at"),
            Sexpr::number(at.x),
            Sexpr::number(at.y),
            Sexpr::int(0),
        ]),
        Sexpr::list(vec![Sexpr::symbol("layer"), Sexpr::string(layer)]),
        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(uuid)]),
        Sexpr::list(vec![
            Sexpr::symbol("effects"),
            Sexpr::list(vec![
                Sexpr::symbol("font"),
                Sexpr::list(vec![
                    Sexpr::symbol("size"),
                    Sexpr::number(0.8),
                    Sexpr::number(0.8),
                ]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.12)]),
            ]),
        ]),
    ];
    if hide {
        items.insert(
            5,
            Sexpr::list(vec![Sexpr::symbol("hide"), Sexpr::symbol("yes")]),
        );
    }
    Sexpr::list(items)
}

/// Converts a `SymbolDef` into a KiCad 10 `(symbol "<id>" ...)` S-expression.
fn build_symbol_def_sexpr(symbol_id: &str, def: &SymbolDef) -> Sexpr {
    let mut items = vec![Sexpr::symbol("symbol"), Sexpr::string(symbol_id)];
    if def.is_power {
        items.push(Sexpr::list(vec![Sexpr::symbol("power")]));
    }
    items.push(Sexpr::list(vec![
        Sexpr::symbol("exclude_from_sim"),
        Sexpr::symbol("no"),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("in_bom"),
        Sexpr::symbol(if def.in_bom { "yes" } else { "no" }),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("on_board"),
        Sexpr::symbol(if def.on_board { "yes" } else { "no" }),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("in_pos_files"),
        Sexpr::symbol(if def.in_pos_files { "yes" } else { "no" }),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("duplicate_pin_numbers_are_jumpers"),
        Sexpr::symbol("no"),
    ]));

    items.push(sch_property(
        "Reference",
        &def.reference_prefix,
        PointMm::new(0.0, 2.54),
        false,
    ));
    items.push(sch_property(
        "Value",
        &def.default_value,
        PointMm::new(0.0, -2.54),
        false,
    ));
    items.push(sch_property(
        "Footprint",
        &def.footprint,
        PointMm::new(0.0, 0.0),
        true,
    ));
    items.push(sch_property(
        "Datasheet",
        &def.datasheet,
        PointMm::new(0.0, 0.0),
        true,
    ));
    items.push(sch_property(
        "Description",
        &def.description,
        PointMm::new(0.0, 0.0),
        true,
    ));
    if let Some(mpn) = &def.mpn {
        items.push(sch_property("MPN", mpn, PointMm::new(0.0, 0.0), true));
    }
    if let Some(mfr) = &def.manufacturer {
        items.push(sch_property(
            "MANUFACTURER",
            mfr,
            PointMm::new(0.0, 0.0),
            true,
        ));
    }

    let mut pin_sub_items = vec![
        Sexpr::symbol("symbol"),
        Sexpr::string(format!("{}_1_1", def.name)),
    ];
    for pin in def.pins.values() {
        pin_sub_items.push(Sexpr::list(vec![
            Sexpr::symbol("pin"),
            Sexpr::symbol(pin.direction.as_kicad_keyword()),
            Sexpr::symbol("line"),
            Sexpr::list(vec![
                Sexpr::symbol("at"),
                Sexpr::number(pin.at.x),
                Sexpr::number(pin.at.y),
                Sexpr::number(pin.angle_deg),
            ]),
            Sexpr::list(vec![Sexpr::symbol("length"), Sexpr::number(pin.length_mm)]),
            Sexpr::list(vec![
                Sexpr::symbol("name"),
                Sexpr::string(&pin.name),
                Sexpr::list(vec![
                    Sexpr::symbol("effects"),
                    Sexpr::list(vec![
                        Sexpr::symbol("font"),
                        Sexpr::list(vec![
                            Sexpr::symbol("size"),
                            Sexpr::number(1.27),
                            Sexpr::number(1.27),
                        ]),
                    ]),
                ]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("number"),
                Sexpr::string(&pin.number),
                Sexpr::list(vec![
                    Sexpr::symbol("effects"),
                    Sexpr::list(vec![
                        Sexpr::symbol("font"),
                        Sexpr::list(vec![
                            Sexpr::symbol("size"),
                            Sexpr::number(1.27),
                            Sexpr::number(1.27),
                        ]),
                    ]),
                ]),
            ]),
        ]));
    }
    items.push(Sexpr::list(pin_sub_items));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("embedded_fonts"),
        Sexpr::symbol("no"),
    ]));
    Sexpr::list(items)
}

/// Emits a deterministic KiCad 10 `.kicad_sch` (`version 20250114`) document from `design`.
pub fn emit_kicad_sch(design: &DesignIr) -> CadCoreResult<String> {
    design.validate()?;

    let mut root_items = vec![
        Sexpr::symbol("kicad_sch"),
        Sexpr::list(vec![
            Sexpr::symbol("version"),
            Sexpr::int(i64::from(KICAD_SCH_VERSION)),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("generator"),
            Sexpr::string("owo-cad-core"),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("generator_version"),
            Sexpr::string("10.0"),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("uuid"),
            Sexpr::string(&design.root_sheet_uuid),
        ]),
        Sexpr::list(vec![Sexpr::symbol("paper"), Sexpr::string("A3")]),
        Sexpr::list(vec![
            Sexpr::symbol("title_block"),
            Sexpr::list(vec![
                Sexpr::symbol("title"),
                Sexpr::string(&design.project_name),
            ]),
            Sexpr::list(vec![Sexpr::symbol("rev"), Sexpr::string(&design.revision)]),
            Sexpr::list(vec![
                Sexpr::symbol("company"),
                Sexpr::string(&design.company),
            ]),
        ]),
    ];

    // Collect embedded lib_symbols deterministically keyed by "<lib>:<sym>".
    let mut embedded: BTreeMap<String, &SymbolDef> = BTreeMap::new();
    for sym in design.symbols.values() {
        let lib_id = format!("{}:{}", sym.library, sym.name);
        embedded.insert(lib_id, sym);
    }
    let mut lib_sym_items = vec![Sexpr::symbol("lib_symbols")];
    for (lib_id, def) in &embedded {
        lib_sym_items.push(build_symbol_def_sexpr(lib_id, def));
    }
    root_items.push(Sexpr::list(lib_sym_items));

    let root_path = hierarchical_path(&[design.root_sheet_uuid.as_str()]);
    let mut wires = Vec::new();
    let mut labels = Vec::new();
    let mut no_connects = Vec::new();

    for comp in design.components.values() {
        let lib_id = format!("{}:{}", comp.library, comp.symbol_name);
        let fp_id = format!("{}:{}", comp.footprint_library, comp.footprint_name);
        let inst_uuid = design.component_uuid(&comp.refdes);
        let sym_def = design.symbol_for(comp);

        let mut sym_items = vec![
            Sexpr::symbol("symbol"),
            Sexpr::list(vec![Sexpr::symbol("lib_id"), Sexpr::string(&lib_id)]),
            Sexpr::list(vec![
                Sexpr::symbol("at"),
                Sexpr::number(comp.sch_position.x),
                Sexpr::number(comp.sch_position.y),
                Sexpr::number(comp.sch_angle_deg),
            ]),
            Sexpr::list(vec![Sexpr::symbol("unit"), Sexpr::int(1)]),
            Sexpr::list(vec![Sexpr::symbol("exclude_from_sim"), Sexpr::symbol("no")]),
            Sexpr::list(vec![
                Sexpr::symbol("in_bom"),
                Sexpr::symbol(if comp.in_bom { "yes" } else { "no" }),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("on_board"),
                Sexpr::symbol(if comp.on_board { "yes" } else { "no" }),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("dnp"),
                Sexpr::symbol(if comp.dnp { "yes" } else { "no" }),
            ]),
            Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&inst_uuid)]),
            sch_property("Reference", &comp.refdes, comp.sch_position, false),
            sch_property("Value", &comp.value, comp.sch_position, false),
            sch_property("Footprint", &fp_id, comp.sch_position, true),
            sch_property(
                "Datasheet",
                sym_def.map_or("", |d| d.datasheet.as_str()),
                comp.sch_position,
                true,
            ),
        ];
        if let Some(mpn) = &comp.mpn {
            sym_items.push(sch_property("MPN", mpn, comp.sch_position, true));
        }
        if let Some(mfr) = &comp.manufacturer {
            sym_items.push(sch_property("MANUFACTURER", mfr, comp.sch_position, true));
        }

        // Emit per-pin UUIDs and attach stub wires + global labels / no-connect markers.
        if let Some(def) = sym_def {
            for (pin_num, pin_def) in &def.pins {
                let pin_uuid = owo_kicad_uuid(&format!(
                    "{}:sch_pin:{}:{}",
                    design.project_name, comp.refdes, pin_num
                ));
                sym_items.push(Sexpr::list(vec![
                    Sexpr::symbol("pin"),
                    Sexpr::string(pin_num),
                    Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&pin_uuid)]),
                ]));

                let pin_world =
                    transform_schematic_pin(comp.sch_position, comp.sch_angle_deg, pin_def.at);
                if let Some(net_name) = comp.pin_nets.get(pin_num) {
                    // Extend stub wire outward away from the symbol body (opposite KiCad's inward pin orientation).
                    let outward_rad = (pin_def.angle_deg + comp.sch_angle_deg + 180.0).to_radians();
                    let stub_end = PointMm::new(
                        pin_world.x + 2.54 * outward_rad.cos(),
                        pin_world.y - 2.54 * outward_rad.sin(),
                    );
                    let wire_uuid = owo_kicad_uuid(&format!(
                        "{}:sch_wire:{}:{}",
                        design.project_name, comp.refdes, pin_num
                    ));
                    wires.push(Sexpr::list(vec![
                        Sexpr::symbol("wire"),
                        Sexpr::list(vec![
                            Sexpr::symbol("pts"),
                            Sexpr::list(vec![
                                Sexpr::symbol("xy"),
                                Sexpr::number(pin_world.x),
                                Sexpr::number(pin_world.y),
                            ]),
                            Sexpr::list(vec![
                                Sexpr::symbol("xy"),
                                Sexpr::number(stub_end.x),
                                Sexpr::number(stub_end.y),
                            ]),
                        ]),
                        Sexpr::list(vec![
                            Sexpr::symbol("stroke"),
                            Sexpr::list(vec![Sexpr::symbol("width"), Sexpr::int(0)]),
                            Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::symbol("default")]),
                        ]),
                        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&wire_uuid)]),
                    ]));
                    let lbl_uuid = owo_kicad_uuid(&format!(
                        "{}:sch_label:{}:{}",
                        design.project_name, comp.refdes, pin_num
                    ));
                    labels.push(Sexpr::list(vec![
                        Sexpr::symbol("global_label"),
                        Sexpr::string(net_name),
                        Sexpr::list(vec![Sexpr::symbol("shape"), Sexpr::symbol("bidirectional")]),
                        Sexpr::list(vec![
                            Sexpr::symbol("at"),
                            Sexpr::number(stub_end.x),
                            Sexpr::number(stub_end.y),
                            Sexpr::int(0),
                        ]),
                        Sexpr::list(vec![
                            Sexpr::symbol("effects"),
                            Sexpr::list(vec![
                                Sexpr::symbol("font"),
                                Sexpr::list(vec![
                                    Sexpr::symbol("size"),
                                    Sexpr::number(1.27),
                                    Sexpr::number(1.27),
                                ]),
                            ]),
                        ]),
                        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&lbl_uuid)]),
                    ]));
                } else if comp.no_connect_pins.contains(pin_num) {
                    let nc_uuid = owo_kicad_uuid(&format!(
                        "{}:sch_nc:{}:{}",
                        design.project_name, comp.refdes, pin_num
                    ));
                    no_connects.push(Sexpr::list(vec![
                        Sexpr::symbol("no_connect"),
                        Sexpr::list(vec![
                            Sexpr::symbol("at"),
                            Sexpr::number(pin_world.x),
                            Sexpr::number(pin_world.y),
                        ]),
                        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&nc_uuid)]),
                    ]));
                }
            }
        }

        sym_items.push(Sexpr::list(vec![
            Sexpr::symbol("instances"),
            Sexpr::list(vec![
                Sexpr::symbol("project"),
                Sexpr::string(&design.project_name),
                Sexpr::list(vec![
                    Sexpr::symbol("path"),
                    Sexpr::string(&root_path),
                    Sexpr::list(vec![
                        Sexpr::symbol("reference"),
                        Sexpr::string(&comp.refdes),
                    ]),
                    Sexpr::list(vec![Sexpr::symbol("unit"), Sexpr::int(1)]),
                ]),
            ]),
        ]));

        root_items.push(Sexpr::list(sym_items));
    }

    root_items.extend(wires);
    root_items.extend(labels);
    root_items.extend(no_connects);
    root_items.push(Sexpr::list(vec![
        Sexpr::symbol("sheet_instances"),
        Sexpr::list(vec![
            Sexpr::symbol("path"),
            Sexpr::string("/"),
            Sexpr::list(vec![Sexpr::symbol("page"), Sexpr::string("1")]),
        ]),
    ]));
    root_items.push(Sexpr::list(vec![
        Sexpr::symbol("embedded_fonts"),
        Sexpr::symbol("no"),
    ]));

    Ok(format_sexpr(&Sexpr::list(root_items)))
}

/// Builds a KiCad 10 `(pad ...)` S-expression with optional assigned net.
fn build_pad_sexpr(pad: &PadDef, net_name: Option<&str>, pad_uuid: &str) -> Sexpr {
    let mut items = vec![
        Sexpr::symbol("pad"),
        Sexpr::string(&pad.number),
        Sexpr::symbol(pad.kind.as_kicad_keyword()),
        Sexpr::symbol(pad.shape.as_kicad_keyword()),
        Sexpr::list(vec![
            Sexpr::symbol("at"),
            Sexpr::number(pad.at.x),
            Sexpr::number(pad.at.y),
            Sexpr::number(pad.angle_deg),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("size"),
            Sexpr::number(pad.size_x_mm),
            Sexpr::number(pad.size_y_mm),
        ]),
    ];
    if pad.shape == crate::ir::PadShape::RoundRect {
        items.push(Sexpr::list(vec![
            Sexpr::symbol("roundrect_rratio"),
            Sexpr::number(0.05),
        ]));
    }
    if let Some(drill) = pad.drill_mm {
        items.push(Sexpr::list(vec![
            Sexpr::symbol("drill"),
            Sexpr::number(drill),
        ]));
    }
    let mut layer_items = vec![Sexpr::symbol("layers")];
    for layer in &pad.layers {
        layer_items.push(Sexpr::string(layer));
    }
    items.push(Sexpr::list(layer_items));
    if let Some(net) = net_name {
        items.push(Sexpr::list(vec![Sexpr::symbol("net"), Sexpr::string(net)]));
    }
    items.push(Sexpr::list(vec![
        Sexpr::symbol("uuid"),
        Sexpr::string(pad_uuid),
    ]));
    Sexpr::list(items)
}

/// Builds a KiCad 10 `(footprint ...)` instance inside `.kicad_pcb`.
fn build_pcb_footprint(design: &DesignIr, comp: &ComponentInstance) -> Sexpr {
    let fp_id = format!("{}:{}", comp.footprint_library, comp.footprint_name);
    let inst_uuid = design.component_uuid(&comp.refdes);
    let inst_path = design.component_instance_path(&comp.refdes);
    let fp_def = design.footprint_for(comp);

    let ref_uuid = owo_kicad_uuid(&format!("{}:fp_ref:{}", design.project_name, comp.refdes));
    let val_uuid = owo_kicad_uuid(&format!("{}:fp_val:{}", design.project_name, comp.refdes));
    let silk_layer = if comp.pcb_layer == CopperLayer::BackCu {
        "B.SilkS"
    } else {
        "F.SilkS"
    };
    let fab_layer = if comp.pcb_layer == CopperLayer::BackCu {
        "B.Fab"
    } else {
        "F.Fab"
    };

    let mut items = vec![
        Sexpr::symbol("footprint"),
        Sexpr::string(&fp_id),
        Sexpr::list(vec![
            Sexpr::symbol("layer"),
            Sexpr::string(comp.pcb_layer.as_kicad_name()),
        ]),
        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&inst_uuid)]),
        Sexpr::list(vec![
            Sexpr::symbol("at"),
            Sexpr::number(comp.pcb_position.x),
            Sexpr::number(comp.pcb_position.y),
            Sexpr::number(comp.pcb_angle_deg),
        ]),
        Sexpr::list(vec![Sexpr::symbol("path"), Sexpr::string(&inst_path)]),
        pcb_property(
            "Reference",
            &comp.refdes,
            PointMm::new(0.0, -1.3),
            silk_layer,
            false,
            &ref_uuid,
        ),
        pcb_property(
            "Value",
            &comp.value,
            PointMm::new(0.0, 1.3),
            fab_layer,
            false,
            &val_uuid,
        ),
        Sexpr::list(vec![
            Sexpr::symbol("duplicate_pad_numbers_are_jumpers"),
            Sexpr::symbol("no"),
        ]),
    ];

    if let Some(def) = fp_def {
        for pad in def.pads.values() {
            let pad_uuid = owo_kicad_uuid(&format!(
                "{}:fp_pad:{}:{}",
                design.project_name, comp.refdes, pad.number
            ));
            let net = comp.pin_nets.get(&pad.number).map(String::as_str);
            items.push(build_pad_sexpr(pad, net, &pad_uuid));
        }
        if let Some(model_path) = &def.model_3d_path {
            items.push(Sexpr::list(vec![
                Sexpr::symbol("model"),
                Sexpr::string(model_path),
                Sexpr::list(vec![
                    Sexpr::symbol("offset"),
                    Sexpr::list(vec![
                        Sexpr::symbol("xyz"),
                        Sexpr::int(0),
                        Sexpr::int(0),
                        Sexpr::int(0),
                    ]),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("scale"),
                    Sexpr::list(vec![
                        Sexpr::symbol("xyz"),
                        Sexpr::int(1),
                        Sexpr::int(1),
                        Sexpr::int(1),
                    ]),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("rotate"),
                    Sexpr::list(vec![
                        Sexpr::symbol("xyz"),
                        Sexpr::int(0),
                        Sexpr::int(0),
                        Sexpr::int(0),
                    ]),
                ]),
            ]));
        }
    }

    items.push(Sexpr::list(vec![
        Sexpr::symbol("embedded_fonts"),
        Sexpr::symbol("no"),
    ]));
    Sexpr::list(items)
}

/// Builds a KiCad 10 `(pts (xy x y) ...)` list from polygon vertices.
fn build_pts_sexpr(polygon: &[PointMm]) -> Sexpr {
    let mut pts = vec![Sexpr::symbol("pts")];
    for pt in polygon {
        pts.push(Sexpr::list(vec![
            Sexpr::symbol("xy"),
            Sexpr::number(pt.x),
            Sexpr::number(pt.y),
        ]));
    }
    Sexpr::list(pts)
}

/// Builds a KiCad 10 4-layer stackup S-expression with Black & Gold finish metadata.
fn build_pcb_setup_sexpr(design: &DesignIr) -> Sexpr {
    let finish = &design.board_finish;
    Sexpr::list(vec![
        Sexpr::symbol("setup"),
        Sexpr::list(vec![
            Sexpr::symbol("stackup"),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("F.SilkS"),
                Sexpr::list(vec![
                    Sexpr::symbol("type"),
                    Sexpr::string("Top Silk Screen"),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("color"),
                    Sexpr::string(&finish.silkscreen_color),
                ]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("F.Paste"),
                Sexpr::list(vec![
                    Sexpr::symbol("type"),
                    Sexpr::string("Top Solder Paste"),
                ]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("F.Mask"),
                Sexpr::list(vec![
                    Sexpr::symbol("type"),
                    Sexpr::string("Top Solder Mask"),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("color"),
                    Sexpr::string(&finish.solder_mask_color),
                ]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.01)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("F.Cu"),
                Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::string("copper")]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.035)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("dielectric 1"),
                Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::string("prepreg")]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.2104)]),
                Sexpr::list(vec![Sexpr::symbol("material"), Sexpr::string("FR4")]),
                Sexpr::list(vec![Sexpr::symbol("epsilon_r"), Sexpr::number(4.5)]),
                Sexpr::list(vec![Sexpr::symbol("loss_tangent"), Sexpr::number(0.02)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("In1.Cu"),
                Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::string("copper")]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.0175)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("dielectric 2"),
                Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::string("core")]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(1.065)]),
                Sexpr::list(vec![Sexpr::symbol("material"), Sexpr::string("FR4")]),
                Sexpr::list(vec![Sexpr::symbol("epsilon_r"), Sexpr::number(4.5)]),
                Sexpr::list(vec![Sexpr::symbol("loss_tangent"), Sexpr::number(0.02)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("In2.Cu"),
                Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::string("copper")]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.0175)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("dielectric 3"),
                Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::string("prepreg")]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.2104)]),
                Sexpr::list(vec![Sexpr::symbol("material"), Sexpr::string("FR4")]),
                Sexpr::list(vec![Sexpr::symbol("epsilon_r"), Sexpr::number(4.5)]),
                Sexpr::list(vec![Sexpr::symbol("loss_tangent"), Sexpr::number(0.02)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("B.Cu"),
                Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::string("copper")]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.035)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("B.Mask"),
                Sexpr::list(vec![
                    Sexpr::symbol("type"),
                    Sexpr::string("Bottom Solder Mask"),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("color"),
                    Sexpr::string(&finish.solder_mask_color),
                ]),
                Sexpr::list(vec![Sexpr::symbol("thickness"), Sexpr::number(0.01)]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("B.Paste"),
                Sexpr::list(vec![
                    Sexpr::symbol("type"),
                    Sexpr::string("Bottom Solder Paste"),
                ]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string("B.SilkS"),
                Sexpr::list(vec![
                    Sexpr::symbol("type"),
                    Sexpr::string("Bottom Silk Screen"),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("color"),
                    Sexpr::string(&finish.silkscreen_color),
                ]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("copper_finish"),
                Sexpr::string(&finish.copper_finish),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("dielectric_constraints"),
                Sexpr::symbol("no"),
            ]),
        ]),
    ])
}

/// Emits a deterministic KiCad 10 `.kicad_pcb` (`version 20260206`) document from `design`.
pub fn emit_kicad_pcb(design: &DesignIr) -> CadCoreResult<String> {
    design.validate()?;

    let mut root_items = vec![
        Sexpr::symbol("kicad_pcb"),
        Sexpr::list(vec![
            Sexpr::symbol("version"),
            Sexpr::int(i64::from(KICAD_PCB_VERSION)),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("generator"),
            Sexpr::string("owo-cad-core"),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("generator_version"),
            Sexpr::string("10.0"),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("general"),
            Sexpr::list(vec![
                Sexpr::symbol("thickness"),
                Sexpr::number(design.board_finish.thickness_mm),
            ]),
            Sexpr::list(vec![Sexpr::symbol("legacy_teardrops"), Sexpr::symbol("no")]),
        ]),
        Sexpr::list(vec![Sexpr::symbol("paper"), Sexpr::string("A4")]),
        Sexpr::list(vec![
            Sexpr::symbol("layers"),
            Sexpr::list(vec![
                Sexpr::int(0),
                Sexpr::string("F.Cu"),
                Sexpr::symbol("signal"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(4),
                Sexpr::string("In1.Cu"),
                Sexpr::symbol("signal"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(6),
                Sexpr::string("In2.Cu"),
                Sexpr::symbol("signal"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(2),
                Sexpr::string("B.Cu"),
                Sexpr::symbol("signal"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(13),
                Sexpr::string("F.Paste"),
                Sexpr::symbol("user"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(15),
                Sexpr::string("B.Paste"),
                Sexpr::symbol("user"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(5),
                Sexpr::string("F.SilkS"),
                Sexpr::symbol("user"),
                Sexpr::string("F.Silkscreen"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(7),
                Sexpr::string("B.SilkS"),
                Sexpr::symbol("user"),
                Sexpr::string("B.Silkscreen"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(1),
                Sexpr::string("F.Mask"),
                Sexpr::symbol("user"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(3),
                Sexpr::string("B.Mask"),
                Sexpr::symbol("user"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(25),
                Sexpr::string("Edge.Cuts"),
                Sexpr::symbol("user"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(31),
                Sexpr::string("F.CrtYd"),
                Sexpr::symbol("user"),
                Sexpr::string("F.Courtyard"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(29),
                Sexpr::string("B.CrtYd"),
                Sexpr::symbol("user"),
                Sexpr::string("B.Courtyard"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(35),
                Sexpr::string("F.Fab"),
                Sexpr::symbol("user"),
            ]),
            Sexpr::list(vec![
                Sexpr::int(33),
                Sexpr::string("B.Fab"),
                Sexpr::symbol("user"),
            ]),
        ]),
        build_pcb_setup_sexpr(design),
    ];

    for comp in design.components.values() {
        if comp.on_board {
            root_items.push(build_pcb_footprint(design, comp));
        }
    }

    // Board outline on Edge.Cuts
    if design.board_outline.len() >= 2 {
        let count = design.board_outline.len();
        for idx in 0..count {
            let a = design.board_outline[idx];
            let b = design.board_outline[(idx + 1) % count];
            let uuid = owo_kicad_uuid(&format!("{}:edge:{idx}", design.project_name));
            root_items.push(Sexpr::list(vec![
                Sexpr::symbol("gr_line"),
                Sexpr::list(vec![
                    Sexpr::symbol("start"),
                    Sexpr::number(a.x),
                    Sexpr::number(a.y),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("end"),
                    Sexpr::number(b.x),
                    Sexpr::number(b.y),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("stroke"),
                    Sexpr::list(vec![Sexpr::symbol("width"), Sexpr::number(0.1)]),
                    Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::symbol("solid")]),
                ]),
                Sexpr::list(vec![Sexpr::symbol("layer"), Sexpr::string("Edge.Cuts")]),
                Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&uuid)]),
            ]));
        }
    }

    for (idx, seg) in design.tracks.iter().enumerate() {
        root_items.push(build_segment_sexpr(&design.project_name, idx, seg));
    }
    for (idx, arc) in design.arcs.iter().enumerate() {
        root_items.push(build_arc_sexpr(&design.project_name, idx, arc));
    }
    for (idx, via) in design.vias.iter().enumerate() {
        root_items.push(build_via_sexpr(&design.project_name, idx, via));
    }
    for (idx, zone) in design.zones.iter().enumerate() {
        root_items.push(build_copper_zone_sexpr(&design.project_name, idx, zone));
    }
    for (idx, keepout) in design.keepouts.iter().enumerate() {
        root_items.push(build_keepout_zone_sexpr(&design.project_name, idx, keepout));
    }

    root_items.push(Sexpr::list(vec![
        Sexpr::symbol("embedded_fonts"),
        Sexpr::symbol("no"),
    ]));

    Ok(format_sexpr(&Sexpr::list(root_items)))
}

fn build_segment_sexpr(project: &str, idx: usize, seg: &TrackSegment) -> Sexpr {
    let uuid = owo_kicad_uuid(&format!("{project}:segment:{idx}:{}", seg.net));
    Sexpr::list(vec![
        Sexpr::symbol("segment"),
        Sexpr::list(vec![
            Sexpr::symbol("start"),
            Sexpr::number(seg.start.x),
            Sexpr::number(seg.start.y),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("end"),
            Sexpr::number(seg.end.x),
            Sexpr::number(seg.end.y),
        ]),
        Sexpr::list(vec![Sexpr::symbol("width"), Sexpr::number(seg.width_mm)]),
        Sexpr::list(vec![
            Sexpr::symbol("layer"),
            Sexpr::string(seg.layer.as_kicad_name()),
        ]),
        Sexpr::list(vec![Sexpr::symbol("net"), Sexpr::string(&seg.net)]),
        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&uuid)]),
    ])
}

fn build_arc_sexpr(project: &str, idx: usize, arc: &TrackArc) -> Sexpr {
    let uuid = owo_kicad_uuid(&format!("{project}:arc:{idx}:{}", arc.net));
    Sexpr::list(vec![
        Sexpr::symbol("arc"),
        Sexpr::list(vec![
            Sexpr::symbol("start"),
            Sexpr::number(arc.start.x),
            Sexpr::number(arc.start.y),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("mid"),
            Sexpr::number(arc.mid.x),
            Sexpr::number(arc.mid.y),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("end"),
            Sexpr::number(arc.end.x),
            Sexpr::number(arc.end.y),
        ]),
        Sexpr::list(vec![Sexpr::symbol("width"), Sexpr::number(arc.width_mm)]),
        Sexpr::list(vec![
            Sexpr::symbol("layer"),
            Sexpr::string(arc.layer.as_kicad_name()),
        ]),
        Sexpr::list(vec![Sexpr::symbol("net"), Sexpr::string(&arc.net)]),
        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&uuid)]),
    ])
}

fn build_via_sexpr(project: &str, idx: usize, via: &ViaDef) -> Sexpr {
    let uuid = owo_kicad_uuid(&format!("{project}:via:{idx}:{}", via.net));
    Sexpr::list(vec![
        Sexpr::symbol("via"),
        Sexpr::list(vec![
            Sexpr::symbol("at"),
            Sexpr::number(via.at.x),
            Sexpr::number(via.at.y),
        ]),
        Sexpr::list(vec![Sexpr::symbol("size"), Sexpr::number(via.size_mm)]),
        Sexpr::list(vec![Sexpr::symbol("drill"), Sexpr::number(via.drill_mm)]),
        Sexpr::list(vec![
            Sexpr::symbol("layers"),
            Sexpr::string(via.layers.0.as_kicad_name()),
            Sexpr::string(via.layers.1.as_kicad_name()),
        ]),
        Sexpr::list(vec![Sexpr::symbol("net"), Sexpr::string(&via.net)]),
        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&uuid)]),
    ])
}

fn build_copper_zone_sexpr(project: &str, idx: usize, zone: &CopperZone) -> Sexpr {
    let uuid = owo_kicad_uuid(&format!("{project}:zone:{idx}:{}", zone.net));
    let mut items = vec![
        Sexpr::symbol("zone"),
        Sexpr::list(vec![Sexpr::symbol("net"), Sexpr::string(&zone.net)]),
        Sexpr::list(vec![
            Sexpr::symbol("layer"),
            Sexpr::string(zone.layer.as_kicad_name()),
        ]),
        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&uuid)]),
    ];
    if let Some(name) = &zone.name {
        items.push(Sexpr::list(vec![
            Sexpr::symbol("name"),
            Sexpr::string(name),
        ]));
    }
    items.push(Sexpr::list(vec![
        Sexpr::symbol("hatch"),
        Sexpr::symbol("edge"),
        Sexpr::number(0.5),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("priority"),
        Sexpr::int(i64::from(zone.priority)),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("connect_pads"),
        Sexpr::list(vec![
            Sexpr::symbol("clearance"),
            Sexpr::number(zone.clearance_mm),
        ]),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("min_thickness"),
        Sexpr::number(zone.min_thickness_mm),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("fill"),
        Sexpr::symbol("yes"),
        Sexpr::list(vec![Sexpr::symbol("thermal_gap"), Sexpr::number(0.25)]),
        Sexpr::list(vec![
            Sexpr::symbol("thermal_bridge_width"),
            Sexpr::number(0.25),
        ]),
        Sexpr::list(vec![Sexpr::symbol("island_removal_mode"), Sexpr::int(0)]),
    ]));
    items.push(Sexpr::list(vec![
        Sexpr::symbol("polygon"),
        build_pts_sexpr(&zone.polygon),
    ]));
    for filled in &zone.filled_polygons {
        items.push(Sexpr::list(vec![
            Sexpr::symbol("filled_polygon"),
            Sexpr::list(vec![
                Sexpr::symbol("layer"),
                Sexpr::string(zone.layer.as_kicad_name()),
            ]),
            build_pts_sexpr(filled),
        ]));
    }
    Sexpr::list(items)
}

fn build_keepout_zone_sexpr(project: &str, idx: usize, keepout: &KeepoutZone) -> Sexpr {
    let uuid = owo_kicad_uuid(&format!("{project}:keepout:{idx}:{}", keepout.name));
    let mut layer_items = vec![Sexpr::symbol("layers")];
    for layer in &keepout.layers {
        layer_items.push(Sexpr::string(layer.as_kicad_name()));
    }
    let allow_kw = |disallowed: bool| {
        if disallowed { "not_allowed" } else { "allowed" }
    };
    Sexpr::list(vec![
        Sexpr::symbol("zone"),
        Sexpr::list(layer_items),
        Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&uuid)]),
        Sexpr::list(vec![Sexpr::symbol("name"), Sexpr::string(&keepout.name)]),
        Sexpr::list(vec![
            Sexpr::symbol("hatch"),
            Sexpr::symbol("edge"),
            Sexpr::number(0.5),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("connect_pads"),
            Sexpr::list(vec![Sexpr::symbol("clearance"), Sexpr::int(0)]),
        ]),
        Sexpr::list(vec![Sexpr::symbol("min_thickness"), Sexpr::number(0.25)]),
        Sexpr::list(vec![
            Sexpr::symbol("keepout"),
            Sexpr::list(vec![
                Sexpr::symbol("tracks"),
                Sexpr::symbol(allow_kw(keepout.disallow_tracks)),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("vias"),
                Sexpr::symbol(allow_kw(keepout.disallow_vias)),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("pads"),
                Sexpr::symbol(allow_kw(keepout.disallow_pads)),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("copperpour"),
                Sexpr::symbol(allow_kw(keepout.disallow_copperpour)),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("footprints"),
                Sexpr::symbol(allow_kw(keepout.disallow_footprints)),
            ]),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("polygon"),
            build_pts_sexpr(&keepout.polygon),
        ]),
    ])
}

/// Emits a deterministic KiCad 10 `.kicad_sym` (`version 20251024`) symbol library.
pub fn emit_kicad_sym_lib(symbols: &BTreeMap<String, SymbolDef>) -> CadCoreResult<String> {
    let mut items = vec![
        Sexpr::symbol("kicad_symbol_lib"),
        Sexpr::list(vec![
            Sexpr::symbol("version"),
            Sexpr::int(i64::from(KICAD_SYM_VERSION)),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("generator"),
            Sexpr::string("owo-cad-core"),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("generator_version"),
            Sexpr::string("10.0"),
        ]),
    ];

    let mut by_name: BTreeMap<&str, &SymbolDef> = BTreeMap::new();
    for def in symbols.values() {
        by_name.insert(def.name.as_str(), def);
    }
    for (name, def) in by_name {
        items.push(build_symbol_def_sexpr(name, def));
    }
    items.push(Sexpr::list(vec![
        Sexpr::symbol("embedded_fonts"),
        Sexpr::symbol("no"),
    ]));
    Ok(format_sexpr(&Sexpr::list(items)))
}

/// Emits a deterministic KiCad 10 `.kicad_mod` (`version 20260206`) footprint file.
pub fn emit_kicad_mod(footprint: &FootprintDef) -> CadCoreResult<String> {
    if footprint.name.trim().is_empty() {
        return Err(CadCoreError::InvalidDesignIr {
            message: "footprint name must not be empty".to_owned(),
        });
    }
    if let Some(model_path) = &footprint.model_3d_path {
        validate_project_local_uri(model_path)?;
    }

    let ref_uuid = owo_kicad_uuid(&format!("mod:{}:ref", footprint.name));
    let val_uuid = owo_kicad_uuid(&format!("mod:{}:val", footprint.name));
    let mut items = vec![
        Sexpr::symbol("footprint"),
        Sexpr::string(&footprint.name),
        Sexpr::list(vec![
            Sexpr::symbol("version"),
            Sexpr::int(i64::from(KICAD_MOD_VERSION)),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("generator"),
            Sexpr::string("owo-cad-core"),
        ]),
        Sexpr::list(vec![
            Sexpr::symbol("generator_version"),
            Sexpr::string("10.0"),
        ]),
        Sexpr::list(vec![Sexpr::symbol("layer"), Sexpr::string("F.Cu")]),
        Sexpr::list(vec![
            Sexpr::symbol("descr"),
            Sexpr::string(&footprint.description),
        ]),
        pcb_property(
            "Reference",
            "REF**",
            PointMm::new(0.0, -1.3),
            "F.SilkS",
            false,
            &ref_uuid,
        ),
        pcb_property(
            "Value",
            &footprint.name,
            PointMm::new(0.0, 1.3),
            "F.Fab",
            false,
            &val_uuid,
        ),
        Sexpr::list(vec![
            Sexpr::symbol("duplicate_pad_numbers_are_jumpers"),
            Sexpr::symbol("no"),
        ]),
    ];

    if let Some(rect) = footprint.courtyard {
        let poly = rect.to_polygon();
        for idx in 0..poly.len() {
            let a = poly[idx];
            let b = poly[(idx + 1) % poly.len()];
            let line_uuid = owo_kicad_uuid(&format!("mod:{}:crtyd:{idx}", footprint.name));
            items.push(Sexpr::list(vec![
                Sexpr::symbol("fp_line"),
                Sexpr::list(vec![
                    Sexpr::symbol("start"),
                    Sexpr::number(a.x),
                    Sexpr::number(a.y),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("end"),
                    Sexpr::number(b.x),
                    Sexpr::number(b.y),
                ]),
                Sexpr::list(vec![
                    Sexpr::symbol("stroke"),
                    Sexpr::list(vec![Sexpr::symbol("width"), Sexpr::number(0.08)]),
                    Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::symbol("solid")]),
                ]),
                Sexpr::list(vec![Sexpr::symbol("layer"), Sexpr::string("F.CrtYd")]),
                Sexpr::list(vec![Sexpr::symbol("uuid"), Sexpr::string(&line_uuid)]),
            ]));
        }
    }

    for pad in footprint.pads.values() {
        let pad_uuid = owo_kicad_uuid(&format!("mod:{}:pad:{}", footprint.name, pad.number));
        items.push(build_pad_sexpr(pad, None, &pad_uuid));
    }

    if let Some(model_path) = &footprint.model_3d_path {
        items.push(Sexpr::list(vec![
            Sexpr::symbol("model"),
            Sexpr::string(model_path),
            Sexpr::list(vec![
                Sexpr::symbol("offset"),
                Sexpr::list(vec![
                    Sexpr::symbol("xyz"),
                    Sexpr::int(0),
                    Sexpr::int(0),
                    Sexpr::int(0),
                ]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("scale"),
                Sexpr::list(vec![
                    Sexpr::symbol("xyz"),
                    Sexpr::int(1),
                    Sexpr::int(1),
                    Sexpr::int(1),
                ]),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("rotate"),
                Sexpr::list(vec![
                    Sexpr::symbol("xyz"),
                    Sexpr::int(0),
                    Sexpr::int(0),
                    Sexpr::int(0),
                ]),
            ]),
        ]));
    }

    items.push(Sexpr::list(vec![
        Sexpr::symbol("embedded_fonts"),
        Sexpr::symbol("no"),
    ]));
    Ok(format_sexpr(&Sexpr::list(items)))
}

/// Emits a deterministic KiCad 10 `.kicad_pro` JSON project file.
pub fn emit_kicad_pro(design: &DesignIr) -> CadCoreResult<String> {
    design.validate()?;
    let drc = &design.drc_rules;
    let payload = serde_json::json!({
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.15,
                    "courtyard_line_width": 0.08,
                    "fab_line_width": 0.1,
                    "silk_line_width": 0.12,
                    "zones": {
                        "45_degree_only": true,
                        "min_clearance": 0.15
                    }
                },
                "diff_pair_dimensions": [
                    {
                        "gap": drc.diff_pair_gap_mm,
                        "via_gap": 0.25,
                        "width": drc.diff_pair_width_mm
                    }
                ],
                "rule_severities": {
                    "annular_width": "error",
                    "clearance": "error",
                    "copper_edge_clearance": "error",
                    "drill_out_of_range": "error",
                    "solder_mask_bridge": "error",
                    "track_angle": "error",
                    "track_width": "error",
                    "unconnected_items": "error"
                },
                "rules": {
                    "allow_blind_buried_vias": false,
                    "allow_microvias": false,
                    "min_clearance": drc.min_clearance_mm,
                    "min_copper_edge_clearance": drc.min_edge_clearance_mm,
                    "min_hole_clearance": 0.15,
                    "min_hole_to_hole": 0.25,
                    "min_solder_mask_bridge": drc.min_solder_mask_dam_mm,
                    "min_through_hole_diameter": drc.min_drill_mm,
                    "min_track_width": drc.min_track_width_mm,
                    "min_via_annular_width": drc.min_annular_ring_mm,
                    "min_via_diameter": drc.min_drill_mm + 2.0 * drc.min_annular_ring_mm
                }
            }
        },
        "meta": {
            "filename": format!("{}.kicad_pro", design.project_name),
            "version": 3
        },
        "schematic": {
            "meta": {
                "version": 1
            }
        }
    });
    let mut rendered =
        serde_json::to_string_pretty(&payload).map_err(|source| CadCoreError::Json {
            context: "serializing .kicad_pro".to_owned(),
            source,
        })?;
    rendered.push('\n');
    Ok(rendered)
}

/// Emits a deterministic KiCad 10 `.kicad_dru` custom PCBWay 4-layer DRC rule file.
#[must_use]
pub fn emit_kicad_dru(design: &DesignIr) -> String {
    let drc = &design.drc_rules;
    let track = format!("{:.2}", drc.min_track_width_mm);
    let clearance = format!("{:.2}", drc.min_clearance_mm);
    let drill = format!("{:.2}", drc.min_drill_mm);
    let annular = format!("{:.2}", drc.min_annular_ring_mm);
    let mask_dam = format!("{:.3}", drc.min_solder_mask_dam_mm);
    let edge = format!("{:.2}", drc.min_edge_clearance_mm);
    let diff_w = format_kicad_number(drc.diff_pair_width_mm);
    let diff_g = format_kicad_number(drc.diff_pair_gap_mm);

    let mut out = format!(
        "(version 1)\n\n\
# PCBWay 4-Layer Black & Gold Custom DRC Rules ({project})\n\
# Finish: Matte Black LPI solder mask (>= {mask_dam}mm dam) + ENIG 2U\" + White silkscreen\n\n\
(rule \"PCBWay_Min_Track_Width\"\n\
\t(constraint track_width (min {track}mm))\n\
)\n\n\
(rule \"PCBWay_Min_Copper_Clearance\"\n\
\t(constraint clearance (min {clearance}mm))\n\
)\n\n\
(rule \"PCBWay_Min_Drill_And_Annular_Ring\"\n\
\t(constraint hole_size (min {drill}mm))\n\
\t(constraint annular_width (min {annular}mm))\n\
)\n\n\
(rule \"PCBWay_Matte_Black_Solder_Mask_Dam\"\n\
\t(constraint solder_mask_min_width (min {mask_dam}mm))\n\
)\n\n\
(rule \"PCBWay_Board_Edge_Clearance\"\n\
\t(constraint edge_clearance (min {edge}mm))\n\
)\n\n\
(rule \"USB2_90Ohm_Diff_Pair_Target\"\n\
\t(condition \"A.NetClass == 'USB2_90OHM_DIFF'\")\n\
\t(constraint track_width (min 0.15mm) (opt {diff_w}mm) (max 0.30mm))\n\
\t(constraint diff_pair_gap (min 0.10mm) (opt {diff_g}mm) (max 0.30mm))\n\
)\n",
        project = design.project_name
    );

    for keepout in &design.keepouts {
        out.push_str(&format!(
            "\n(rule \"{name}_No_Copper\"\n\
\t(condition \"A.insideArea('{name}')\")\n\
\t(constraint disallow tracks vias pads copperpour)\n\
)\n",
            name = keepout.name
        ));
    }

    out
}

/// Shared formatter for `sym-lib-table` and `fp-lib-table` enforcing `${KIPRJMOD}` locality.
fn emit_lib_table_inner(root_tag: &str, entries: &[LibraryTableEntry]) -> CadCoreResult<String> {
    let mut sorted: Vec<&LibraryTableEntry> = entries.iter().collect();
    sorted.sort_by(|a, b| a.name.cmp(&b.name));

    let mut items = vec![
        Sexpr::symbol(root_tag),
        Sexpr::list(vec![Sexpr::symbol("version"), Sexpr::int(7)]),
    ];
    for entry in sorted {
        validate_project_local_uri(&entry.uri)?;
        items.push(Sexpr::list(vec![
            Sexpr::symbol("lib"),
            Sexpr::list(vec![Sexpr::symbol("name"), Sexpr::string(&entry.name)]),
            Sexpr::list(vec![Sexpr::symbol("type"), Sexpr::string(&entry.lib_type)]),
            Sexpr::list(vec![Sexpr::symbol("uri"), Sexpr::string(&entry.uri)]),
            Sexpr::list(vec![
                Sexpr::symbol("options"),
                Sexpr::string(&entry.options),
            ]),
            Sexpr::list(vec![
                Sexpr::symbol("descr"),
                Sexpr::string(&entry.description),
            ]),
        ]));
    }
    Ok(format_sexpr(&Sexpr::list(items)))
}

/// Emits a deterministic KiCad `sym-lib-table` after verifying `${KIPRJMOD}` URI locality.
pub fn emit_sym_lib_table(entries: &[LibraryTableEntry]) -> CadCoreResult<String> {
    emit_lib_table_inner("sym_lib_table", entries)
}

/// Emits a deterministic KiCad `fp-lib-table` after verifying `${KIPRJMOD}` URI locality.
pub fn emit_fp_lib_table(entries: &[LibraryTableEntry]) -> CadCoreResult<String> {
    emit_lib_table_inner("fp_lib_table", entries)
}

/// Emits the complete matched KiCad 10 project bundle from one shared `DesignIr`.
pub fn emit_project_bundle(design: &DesignIr) -> CadCoreResult<EmittedProjectBundle> {
    let sch = emit_kicad_sch(design)?;
    let pcb = emit_kicad_pcb(design)?;
    let sym_lib = emit_kicad_sym_lib(&design.symbols)?;
    let mut footprints = BTreeMap::new();
    for fp in design.footprints.values() {
        footprints.insert(fp.name.clone(), emit_kicad_mod(fp)?);
    }
    let pro = emit_kicad_pro(design)?;
    let dru = emit_kicad_dru(design);
    let sym_lib_table = emit_sym_lib_table(&design.sym_lib_table)?;
    let fp_lib_table = emit_fp_lib_table(&design.fp_lib_table)?;

    Ok(EmittedProjectBundle {
        sch,
        pcb,
        sym_lib,
        footprints,
        pro,
        dru,
        sym_lib_table,
        fp_lib_table,
    })
}

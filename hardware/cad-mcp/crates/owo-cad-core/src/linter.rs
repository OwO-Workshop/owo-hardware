//! OwO 7-Rule schematic & PCB linter producing deterministic JSON-serializable `LintReport`s.

use std::collections::{BTreeMap, BTreeSet};

use serde::{Deserialize, Serialize};

use crate::connectivity::{PassiveKind, classify_passive};
use crate::emit::validate_project_local_uri;
use crate::ir::{CopperLayer, DesignIr, OWO_CUSTOM_LIBRARY_NAME, TrackSegment};
use crate::units::{
    PointMm, interior_angle_deg, parse_capacitance_uf, point_in_polygon,
    point_to_segment_distance_mm, polygons_overlap, segment_intersects_polygon,
};

const VERTEX_MATCH_TOL_MM: f64 = 1e-4;

/// One of the seven mandatory OwO schematic and PCB layout guiding rules (`AGENTS.md` Rules 1–7).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum OwORule {
    /// Rule 1: Local bulk + HF decoupling and USB-IF `<= 10 uF` unswitched VBUS cap ceiling.
    Rule1DecouplingAndVbus,
    /// Rule 2: Straight, clean signal routing (no zero-length, duplicate, or excessive meanders).
    Rule2StraightRouting,
    /// Rule 3: Zero `90 deg` bends, unchamfered `90 deg` T-junctions, or `< 130 deg` trace corners.
    Rule3ZeroNinetyDegreeBends,
    /// Rule 4: 4-layer Black & Gold stackup, unbroken `In1.Cu` (`L2`) `GND` plane, zero copper in RF keepouts.
    Rule4StackupPlanesAndKeepouts,
    /// Rule 5: Verbose plain-English naming (`RULE-029`, zero banned cryptic shorthand).
    Rule5VerboseNaming,
    /// Rule 6: 100% `OwO-Custom-Parts` custom library purity and `${KIPRJMOD}` library tables.
    Rule6CustomLibraryPurity,
    /// Rule 7: Aggressive passive R/C/L BOM SKU consolidation.
    Rule7BomConsolidation,
}

impl OwORule {
    /// Returns the 1-based rule number (`1..=7`).
    #[must_use]
    pub const fn number(self) -> u8 {
        match self {
            Self::Rule1DecouplingAndVbus => 1,
            Self::Rule2StraightRouting => 2,
            Self::Rule3ZeroNinetyDegreeBends => 3,
            Self::Rule4StackupPlanesAndKeepouts => 4,
            Self::Rule5VerboseNaming => 5,
            Self::Rule6CustomLibraryPurity => 6,
            Self::Rule7BomConsolidation => 7,
        }
    }
}

/// Diagnostic severity for a lint finding.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum LintSeverity {
    /// Hard rule violation that fails the lint gate.
    Error,
    /// Advisory diagnostic that does not fail the lint gate.
    Warning,
}

/// Optional source location metadata attached to a `LintFinding`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, Default)]
pub struct LintLocation {
    /// Component reference designator, if applicable.
    pub component: Option<String>,
    /// Net name, if applicable.
    pub net: Option<String>,
    /// Copper layer, if applicable.
    pub layer: Option<CopperLayer>,
    /// Board/schematic coordinate in millimeters, if applicable.
    pub at: Option<PointMm>,
}

/// Single diagnostic finding produced by the OwO 7-Rule linter.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LintFinding {
    /// OwO guiding rule violated.
    pub rule: OwORule,
    /// Diagnostic severity.
    pub severity: LintSeverity,
    /// Stable machine-readable diagnostic code (for example `"RULE3_SHARP_TRACE_CORNER"`).
    pub code: String,
    /// Human-readable explanation of the violation.
    pub message: String,
    /// Optional location context.
    pub location: Option<LintLocation>,
}

/// Quantitative metrics recorded during a 7-Rule lint pass.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize, Default)]
pub struct LintMetrics {
    /// Minimum interior trace corner angle observed in degrees (if any corners exist).
    pub min_bend_angle_deg: Option<f64>,
    /// Maximum total unswitched VBUS capacitance observed in microfarads.
    pub max_unswitched_vbus_uf: f64,
    /// Unique passive resistor SKUs counted.
    pub unique_resistor_skus: usize,
    /// Unique passive capacitor SKUs counted.
    pub unique_capacitor_skus: usize,
    /// Unique passive inductor SKUs counted.
    pub unique_inductor_skus: usize,
}

/// Structured, JSON-serializable report returned by [`lint_design`].
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LintReport {
    /// Target project name.
    pub project_name: String,
    /// True when `error_count == 0`.
    pub passed: bool,
    /// Total `LintSeverity::Error` findings.
    pub error_count: usize,
    /// Total `LintSeverity::Warning` findings.
    pub warning_count: usize,
    /// Deterministic ordered list of findings.
    pub findings: Vec<LintFinding>,
    /// Quantitative summary metrics.
    pub metrics: LintMetrics,
}

/// Configurable thresholds for the OwO 7-Rule linter.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LintConfig {
    /// Reference ground net name (default `"GND"`).
    pub ground_net: String,
    /// Unswitched USB VBUS rail net names subject to the `<= 10 uF` USB-IF cap ceiling.
    pub unswitched_vbus_nets: BTreeSet<String>,
    /// Power rails required to have local bulk + HF decoupling capacitors to `ground_net`.
    pub required_decoupled_rails: BTreeSet<String>,
    /// Maximum allowed unswitched VBUS capacitance in microfarads (default `10.0`).
    pub max_vbus_capacitance_uf: f64,
    /// Minimum allowed interior corner angle in degrees (default `130.0`, rejecting `90 deg` and `< 130 deg`).
    pub min_bend_angle_deg: f64,
    /// Maximum allowed meander detour ratio (total track length / direct span) for simple two-endpoint runs.
    pub max_meander_ratio: f64,
    /// Banned cryptic shorthand net tokens (`RULE-029`).
    pub banned_net_tokens: BTreeSet<String>,
    /// Allowed short standard net names (such as `"GND"`).
    pub allowed_short_nets: BTreeSet<String>,
    /// Minimum character length for non-allowlisted net names (default `6`).
    pub min_net_name_len: usize,
    /// Required project-owned library name (`"OwO-Custom-Parts"`).
    pub required_library: String,
    /// Maximum unique passive resistor SKUs (default `14`).
    pub max_resistor_skus: usize,
    /// Maximum unique passive capacitor SKUs (default `8`).
    pub max_capacitor_skus: usize,
    /// Maximum unique passive inductor SKUs (default `1`).
    pub max_inductor_skus: usize,
    /// Maximum combined passive R/C/L SKUs (default `23`).
    pub max_total_passive_skus: usize,
}

impl LintConfig {
    /// Returns the locked OwO hardware family default lint thresholds (`ADR-0011`, `ADR-0012`, `AGENTS.md`).
    #[must_use]
    pub fn owo_defaults() -> Self {
        let banned_net_tokens = [
            "AMP_EN",
            "PDET",
            "OCS1",
            "OCS2",
            "OCS3",
            "OCS4",
            "LCD_CLK",
            "LCD_CS",
            "P4_SW",
            "SPK_P",
            "SPK_N",
            "RGB_DIN",
            "TP_IO0",
            "DOCK_DET_N",
            "VBUS_USBC",
            "VBUS_POGO",
            "5V_SYS",
            "3V3_SYS",
            "1V1_DVDD",
            "KEY1_L",
            "KEY2_M",
            "KEY3_R",
            "USB_SRC_DET",
            "PR1_DIV",
        ]
        .into_iter()
        .map(str::to_owned)
        .collect();

        let allowed_short_nets = ["GND"].into_iter().map(str::to_owned).collect();
        let unswitched_vbus_nets = ["USB_HOST_5V_VBUS"]
            .into_iter()
            .map(str::to_owned)
            .collect();

        Self {
            ground_net: "GND".to_owned(),
            unswitched_vbus_nets,
            required_decoupled_rails: BTreeSet::new(),
            max_vbus_capacitance_uf: 10.0,
            min_bend_angle_deg: 130.0,
            max_meander_ratio: 4.0,
            banned_net_tokens,
            allowed_short_nets,
            min_net_name_len: 6,
            required_library: OWO_CUSTOM_LIBRARY_NAME.to_owned(),
            max_resistor_skus: 14,
            max_capacitor_skus: 8,
            max_inductor_skus: 1,
            max_total_passive_skus: 23,
        }
    }
}

impl Default for LintConfig {
    fn default() -> Self {
        Self::owo_defaults()
    }
}

/// Runs all seven OwO schematic & PCB guiding rule checks on `design`.
#[must_use]
pub fn lint_design(design: &DesignIr, config: &LintConfig) -> LintReport {
    let mut findings = Vec::new();
    let mut metrics = LintMetrics::default();

    lint_rule_1_decoupling_and_vbus(design, config, &mut findings, &mut metrics);
    lint_rule_2_straight_routing(design, config, &mut findings);
    lint_rule_3_zero_ninety_degree_bends(design, config, &mut findings, &mut metrics);
    lint_rule_4_stackup_planes_and_keepouts(design, config, &mut findings);
    lint_rule_5_verbose_naming(design, config, &mut findings);
    lint_rule_6_library_purity(design, config, &mut findings);
    lint_rule_7_bom_consolidation(design, config, &mut findings, &mut metrics);

    let error_count = findings
        .iter()
        .filter(|f| f.severity == LintSeverity::Error)
        .count();
    let warning_count = findings
        .iter()
        .filter(|f| f.severity == LintSeverity::Warning)
        .count();

    LintReport {
        project_name: design.project_name.clone(),
        passed: error_count == 0,
        error_count,
        warning_count,
        findings,
        metrics,
    }
}

/// Returns capacitors bridging `rail` and `ground` along with their parsed microfarad values.
fn rail_capacitors_uf(design: &DesignIr, rail: &str, ground: &str) -> Vec<(String, f64)> {
    let mut caps = Vec::new();
    for (refdes, comp) in &design.components {
        if comp.dnp {
            continue;
        }
        if classify_passive(&comp.symbol_name, refdes) != Some(PassiveKind::Capacitor) {
            continue;
        }
        let nets: Vec<&str> = comp.pin_nets.values().map(String::as_str).collect();
        let has_rail = nets.contains(&rail);
        let has_ground = nets.contains(&ground);
        if has_rail
            && has_ground
            && let Some(uf) = parse_capacitance_uf(&comp.symbol_name)
                .or_else(|| parse_capacitance_uf(&comp.value))
        {
            caps.push((refdes.clone(), uf));
        }
    }
    caps
}

fn lint_rule_1_decoupling_and_vbus(
    design: &DesignIr,
    config: &LintConfig,
    findings: &mut Vec<LintFinding>,
    metrics: &mut LintMetrics,
) {
    for rail in &config.unswitched_vbus_nets {
        let caps = rail_capacitors_uf(design, rail, &config.ground_net);
        let total_uf: f64 = caps.iter().map(|(_, uf)| *uf).sum();
        if total_uf > metrics.max_unswitched_vbus_uf {
            metrics.max_unswitched_vbus_uf = total_uf;
        }
        if total_uf > config.max_vbus_capacitance_uf + 1e-6 {
            findings.push(LintFinding {
                rule: OwORule::Rule1DecouplingAndVbus,
                severity: LintSeverity::Error,
                code: "RULE1_VBUS_CAP_EXCEEDED".to_owned(),
                message: format!(
                    "unswitched VBUS rail '{rail}' capacitance {total_uf:.3} uF exceeds USB-IF {:.3} uF ceiling",
                    config.max_vbus_capacitance_uf
                ),
                location: Some(LintLocation {
                    net: Some(rail.clone()),
                    ..LintLocation::default()
                }),
            });
        }
    }

    for rail in &config.required_decoupled_rails {
        let caps = rail_capacitors_uf(design, rail, &config.ground_net);
        let has_bulk = caps.iter().any(|(_, uf)| *uf + 1e-9 >= 1.0);
        let has_hf = caps.iter().any(|(_, uf)| *uf <= 0.15 + 1e-9);
        if !has_bulk || !has_hf {
            findings.push(LintFinding {
                rule: OwORule::Rule1DecouplingAndVbus,
                severity: LintSeverity::Error,
                code: "RULE1_MISSING_DECOUPLING".to_owned(),
                message: format!(
                    "power rail '{rail}' requires both local bulk (>=1 uF, present={has_bulk}) and HF bypass (<=100 nF, present={has_hf}) capacitors to '{}'",
                    config.ground_net
                ),
                location: Some(LintLocation {
                    net: Some(rail.clone()),
                    ..LintLocation::default()
                }),
            });
        }
    }
}

fn canonical_segment_key(seg: &TrackSegment) -> (i64, i64, i64, i64) {
    let a = (
        (seg.start.x * 10_000.0).round() as i64,
        (seg.start.y * 10_000.0).round() as i64,
    );
    let b = (
        (seg.end.x * 10_000.0).round() as i64,
        (seg.end.y * 10_000.0).round() as i64,
    );
    if a <= b {
        (a.0, a.1, b.0, b.1)
    } else {
        (b.0, b.1, a.0, a.1)
    }
}

fn lint_rule_2_straight_routing(
    design: &DesignIr,
    config: &LintConfig,
    findings: &mut Vec<LintFinding>,
) {
    let mut grouped: BTreeMap<(CopperLayer, &str), Vec<&TrackSegment>> = BTreeMap::new();
    for seg in &design.tracks {
        if seg.start.distance_to(seg.end) < VERTEX_MATCH_TOL_MM {
            findings.push(LintFinding {
                rule: OwORule::Rule2StraightRouting,
                severity: LintSeverity::Error,
                code: "RULE2_DEGENERATE_TRACK".to_owned(),
                message: format!(
                    "zero-length track segment on net '{}' ({})",
                    seg.net,
                    seg.layer.as_kicad_name()
                ),
                location: Some(LintLocation {
                    net: Some(seg.net.clone()),
                    layer: Some(seg.layer),
                    at: Some(seg.start),
                    ..LintLocation::default()
                }),
            });
            continue;
        }
        grouped
            .entry((seg.layer, seg.net.as_str()))
            .or_default()
            .push(seg);
    }

    for ((layer, net), segments) in grouped {
        let mut seen = BTreeSet::new();
        for seg in &segments {
            let key = canonical_segment_key(seg);
            if !seen.insert(key) {
                findings.push(LintFinding {
                    rule: OwORule::Rule2StraightRouting,
                    severity: LintSeverity::Error,
                    code: "RULE2_DUPLICATE_TRACK".to_owned(),
                    message: format!(
                        "duplicate overlapping track segment on net '{net}' ({})",
                        layer.as_kicad_name()
                    ),
                    location: Some(LintLocation {
                        net: Some(net.to_owned()),
                        layer: Some(layer),
                        at: Some(seg.start),
                        ..LintLocation::default()
                    }),
                });
            }
        }

        // Check gratuitous meandering on simple unbranched chains (>= 4 segments, exactly 2 degree-1 endpoints).
        if segments.len() >= 4 {
            let mut vertex_degree: BTreeMap<(i64, i64), (PointMm, usize)> = BTreeMap::new();
            let mut total_len = 0.0;
            for seg in &segments {
                total_len += seg.start.distance_to(seg.end);
                for pt in [seg.start, seg.end] {
                    let q = (
                        (pt.x * 1_000.0).round() as i64,
                        (pt.y * 1_000.0).round() as i64,
                    );
                    vertex_degree
                        .entry(q)
                        .and_modify(|(_, deg)| *deg += 1)
                        .or_insert((pt, 1));
                }
            }
            let endpoints: Vec<PointMm> = vertex_degree
                .values()
                .filter(|(_, deg)| *deg == 1)
                .map(|(pt, _)| *pt)
                .collect();
            let max_deg = vertex_degree
                .values()
                .map(|(_, deg)| *deg)
                .max()
                .unwrap_or(0);
            if endpoints.len() == 2 && max_deg <= 2 {
                let direct = endpoints[0].distance_to(endpoints[1]);
                if direct >= 1.0 && (total_len / direct) > config.max_meander_ratio {
                    findings.push(LintFinding {
                        rule: OwORule::Rule2StraightRouting,
                        severity: LintSeverity::Error,
                        code: "RULE2_EXCESSIVE_MEANDER".to_owned(),
                        message: format!(
                            "gratuitous meander on net '{net}' ({}): length {total_len:.2} mm vs direct {direct:.2} mm (ratio {:.2} > {:.2})",
                            layer.as_kicad_name(),
                            total_len / direct,
                            config.max_meander_ratio
                        ),
                        location: Some(LintLocation {
                            net: Some(net.to_owned()),
                            layer: Some(layer),
                            at: Some(endpoints[0]),
                            ..LintLocation::default()
                        }),
                    });
                }
            }
        }
    }
}

fn record_min_angle(metrics: &mut LintMetrics, angle_deg: f64) {
    metrics.min_bend_angle_deg = Some(match metrics.min_bend_angle_deg {
        Some(existing) => existing.min(angle_deg),
        None => angle_deg,
    });
}

fn lint_rule_3_zero_ninety_degree_bends(
    design: &DesignIr,
    config: &LintConfig,
    findings: &mut Vec<LintFinding>,
    metrics: &mut LintMetrics,
) {
    let mut grouped: BTreeMap<(CopperLayer, &str), Vec<&TrackSegment>> = BTreeMap::new();
    for seg in &design.tracks {
        if seg.start.distance_to(seg.end) >= VERTEX_MATCH_TOL_MM {
            grouped
                .entry((seg.layer, seg.net.as_str()))
                .or_default()
                .push(seg);
        }
    }

    for ((layer, net), segments) in grouped {
        for i in 0..segments.len() {
            for j in (i + 1)..segments.len() {
                let a = segments[i];
                let b = segments[j];

                // Case A: shared endpoint corners.
                let shared_cases = [
                    (a.start, a.end, b.start, b.end),
                    (a.start, a.end, b.end, b.start),
                    (a.end, a.start, b.start, b.end),
                    (a.end, a.start, b.end, b.start),
                ];
                let mut matched_endpoint = false;
                for (va, other_a, vb, other_b) in shared_cases {
                    if va.approx_eq(vb, VERTEX_MATCH_TOL_MM) {
                        matched_endpoint = true;
                        if let Some(angle) = interior_angle_deg(va, other_a, other_b) {
                            record_min_angle(metrics, angle);
                            if angle < config.min_bend_angle_deg - 1e-3 {
                                findings.push(LintFinding {
                                    rule: OwORule::Rule3ZeroNinetyDegreeBends,
                                    severity: LintSeverity::Error,
                                    code: "RULE3_SHARP_TRACE_CORNER".to_owned(),
                                    message: format!(
                                        "illegal {:.1} deg trace corner on net '{net}' ({}) — minimum allowed interior angle is {:.1} deg",
                                        angle,
                                        layer.as_kicad_name(),
                                        config.min_bend_angle_deg
                                    ),
                                    location: Some(LintLocation {
                                        net: Some(net.to_owned()),
                                        layer: Some(layer),
                                        at: Some(va),
                                        ..LintLocation::default()
                                    }),
                                });
                            }
                        }
                    }
                }
                if matched_endpoint {
                    continue;
                }

                // Case B: unchamfered T-junction where an endpoint of one segment touches the strict interior of another.
                let t_checks = [
                    (a.start, a.end, b.start, b.end),
                    (a.end, a.start, b.start, b.end),
                    (b.start, b.end, a.start, a.end),
                    (b.end, b.start, a.start, a.end),
                ];
                for (pt, other_pt, seg_s, seg_e) in t_checks {
                    if !pt.approx_eq(seg_s, VERTEX_MATCH_TOL_MM)
                        && !pt.approx_eq(seg_e, VERTEX_MATCH_TOL_MM)
                        && point_to_segment_distance_mm(pt, seg_s, seg_e) <= VERTEX_MATCH_TOL_MM
                        && let (Some(ang1), Some(ang2)) = (
                            interior_angle_deg(pt, other_pt, seg_s),
                            interior_angle_deg(pt, other_pt, seg_e),
                        )
                    {
                        let min_ang = ang1.min(ang2);
                        record_min_angle(metrics, min_ang);
                        if min_ang < config.min_bend_angle_deg - 1e-3 {
                            findings.push(LintFinding {
                                rule: OwORule::Rule3ZeroNinetyDegreeBends,
                                severity: LintSeverity::Error,
                                code: "RULE3_UNCHAMFERED_T_JUNCTION".to_owned(),
                                message: format!(
                                    "unchamfered {:.1} deg T-junction on net '{net}' ({})",
                                    min_ang,
                                    layer.as_kicad_name()
                                ),
                                location: Some(LintLocation {
                                    net: Some(net.to_owned()),
                                    layer: Some(layer),
                                    at: Some(pt),
                                    ..LintLocation::default()
                                }),
                            });
                        }
                    }
                }
            }
        }
    }
}

/// Transforms a footprint-local pad coordinate into PCB board coordinates.
fn transform_pcb_pad(fp_origin: PointMm, fp_angle_deg: f64, pad_local: PointMm) -> PointMm {
    let rad = fp_angle_deg.to_radians();
    let cos = rad.cos();
    let sin = rad.sin();
    PointMm::new(
        fp_origin.x + pad_local.x * cos - pad_local.y * sin,
        fp_origin.y + pad_local.x * sin + pad_local.y * cos,
    )
}

fn lint_rule_4_stackup_planes_and_keepouts(
    design: &DesignIr,
    config: &LintConfig,
    findings: &mut Vec<LintFinding>,
) {
    let finish = &design.board_finish;
    if finish.layer_count != 4
        || !finish.solder_mask_color.eq_ignore_ascii_case("black")
        || !finish.silkscreen_color.eq_ignore_ascii_case("white")
        || !finish.copper_finish.eq_ignore_ascii_case("enig")
    {
        findings.push(LintFinding {
            rule: OwORule::Rule4StackupPlanesAndKeepouts,
            severity: LintSeverity::Error,
            code: "RULE4_FINISH_OR_STACKUP".to_owned(),
            message: format!(
                "board must be 4-layer Black & Gold (Black mask, White silkscreen, ENIG); got {}L mask='{}' silk='{}' finish='{}'",
                finish.layer_count,
                finish.solder_mask_color,
                finish.silkscreen_color,
                finish.copper_finish
            ),
            location: None,
        });
    }

    // L2 (In1.Cu) solid GND plane presence and zero non-GND copper slot intrusions.
    let has_l2_gnd = design.zones.iter().any(|z| {
        z.layer == CopperLayer::Inner1Cu && z.net == config.ground_net && z.polygon.len() >= 3
    });
    if !has_l2_gnd {
        findings.push(LintFinding {
            rule: OwORule::Rule4StackupPlanesAndKeepouts,
            severity: LintSeverity::Error,
            code: "RULE4_MISSING_L2_GND_PLANE".to_owned(),
            message: format!(
                "In1.Cu (L2) is missing a solid '{}' reference plane zone",
                config.ground_net
            ),
            location: Some(LintLocation {
                net: Some(config.ground_net.clone()),
                layer: Some(CopperLayer::Inner1Cu),
                ..LintLocation::default()
            }),
        });
    }

    for seg in &design.tracks {
        if seg.layer == CopperLayer::Inner1Cu && seg.net != config.ground_net {
            findings.push(LintFinding {
                rule: OwORule::Rule4StackupPlanesAndKeepouts,
                severity: LintSeverity::Error,
                code: "RULE4_L2_GND_PLANE_SLOT".to_owned(),
                message: format!(
                    "non-GND track on net '{}' splits the unbroken In1.Cu (L2) GND reference plane",
                    seg.net
                ),
                location: Some(LintLocation {
                    net: Some(seg.net.clone()),
                    layer: Some(CopperLayer::Inner1Cu),
                    at: Some(seg.start),
                    ..LintLocation::default()
                }),
            });
        }
    }
    for arc in &design.arcs {
        if arc.layer == CopperLayer::Inner1Cu && arc.net != config.ground_net {
            findings.push(LintFinding {
                rule: OwORule::Rule4StackupPlanesAndKeepouts,
                severity: LintSeverity::Error,
                code: "RULE4_L2_GND_PLANE_SLOT".to_owned(),
                message: format!(
                    "non-GND arc on net '{}' splits the unbroken In1.Cu (L2) GND reference plane",
                    arc.net
                ),
                location: Some(LintLocation {
                    net: Some(arc.net.clone()),
                    layer: Some(CopperLayer::Inner1Cu),
                    at: Some(arc.start),
                    ..LintLocation::default()
                }),
            });
        }
    }
    for zone in &design.zones {
        if zone.layer == CopperLayer::Inner1Cu && zone.net != config.ground_net {
            findings.push(LintFinding {
                rule: OwORule::Rule4StackupPlanesAndKeepouts,
                severity: LintSeverity::Error,
                code: "RULE4_L2_GND_PLANE_SLOT".to_owned(),
                message: format!(
                    "non-GND copper zone on net '{}' cuts the unbroken In1.Cu (L2) GND plane",
                    zone.net
                ),
                location: Some(LintLocation {
                    net: Some(zone.net.clone()),
                    layer: Some(CopperLayer::Inner1Cu),
                    ..LintLocation::default()
                }),
            });
        }
    }

    // Keepout zone copper intrusion checks (tracks, arcs, vias, copper pours, pads).
    for keepout in &design.keepouts {
        if keepout.polygon.len() < 3 {
            continue;
        }
        if keepout.disallow_tracks {
            for seg in &design.tracks {
                if keepout.layers.contains(&seg.layer)
                    && segment_intersects_polygon(seg.start, seg.end, &keepout.polygon)
                {
                    findings.push(LintFinding {
                        rule: OwORule::Rule4StackupPlanesAndKeepouts,
                        severity: LintSeverity::Error,
                        code: "RULE4_KEEPOUT_TRACK_INTRUSION".to_owned(),
                        message: format!(
                            "track on net '{}' ({}) intrudes into keepout '{}'",
                            seg.net,
                            seg.layer.as_kicad_name(),
                            keepout.name
                        ),
                        location: Some(LintLocation {
                            net: Some(seg.net.clone()),
                            layer: Some(seg.layer),
                            at: Some(seg.start),
                            ..LintLocation::default()
                        }),
                    });
                }
            }
            for arc in &design.arcs {
                if keepout.layers.contains(&arc.layer)
                    && (segment_intersects_polygon(arc.start, arc.mid, &keepout.polygon)
                        || segment_intersects_polygon(arc.mid, arc.end, &keepout.polygon))
                {
                    findings.push(LintFinding {
                        rule: OwORule::Rule4StackupPlanesAndKeepouts,
                        severity: LintSeverity::Error,
                        code: "RULE4_KEEPOUT_TRACK_INTRUSION".to_owned(),
                        message: format!(
                            "arc on net '{}' ({}) intrudes into keepout '{}'",
                            arc.net,
                            arc.layer.as_kicad_name(),
                            keepout.name
                        ),
                        location: Some(LintLocation {
                            net: Some(arc.net.clone()),
                            layer: Some(arc.layer),
                            at: Some(arc.mid),
                            ..LintLocation::default()
                        }),
                    });
                }
            }
        }

        if keepout.disallow_vias {
            for via in &design.vias {
                let touches_layer = keepout.layers.contains(&via.layers.0)
                    || keepout.layers.contains(&via.layers.1)
                    || (via.layers.0 == CopperLayer::FrontCu
                        && via.layers.1 == CopperLayer::BackCu);
                if touches_layer
                    && via_intersects_polygon(via.at, via.size_mm * 0.5, &keepout.polygon)
                {
                    findings.push(LintFinding {
                        rule: OwORule::Rule4StackupPlanesAndKeepouts,
                        severity: LintSeverity::Error,
                        code: "RULE4_KEEPOUT_VIA_INTRUSION".to_owned(),
                        message: format!(
                            "via on net '{}' at ({:.2}, {:.2}) intrudes into keepout '{}'",
                            via.net, via.at.x, via.at.y, keepout.name
                        ),
                        location: Some(LintLocation {
                            net: Some(via.net.clone()),
                            at: Some(via.at),
                            ..LintLocation::default()
                        }),
                    });
                }
            }
        }

        if keepout.disallow_copperpour {
            for zone in &design.zones {
                if !keepout.layers.contains(&zone.layer) {
                    continue;
                }
                let overlaps = if zone.filled_polygons.is_empty() {
                    polygons_overlap(&zone.polygon, &keepout.polygon)
                } else {
                    zone.filled_polygons
                        .iter()
                        .any(|poly| polygons_overlap(poly, &keepout.polygon))
                };
                if overlaps {
                    findings.push(LintFinding {
                        rule: OwORule::Rule4StackupPlanesAndKeepouts,
                        severity: LintSeverity::Error,
                        code: "RULE4_KEEPOUT_POUR_INTRUSION".to_owned(),
                        message: format!(
                            "copper zone on net '{}' ({}) intrudes into keepout '{}'",
                            zone.net,
                            zone.layer.as_kicad_name(),
                            keepout.name
                        ),
                        location: Some(LintLocation {
                            net: Some(zone.net.clone()),
                            layer: Some(zone.layer),
                            ..LintLocation::default()
                        }),
                    });
                }
            }
        }

        if keepout.disallow_pads {
            for comp in design.components.values() {
                if !comp.on_board || !keepout.layers.contains(&comp.pcb_layer) {
                    continue;
                }
                if let Some(fp) = design.footprint_for(comp) {
                    for pad in fp.pads.values() {
                        let world =
                            transform_pcb_pad(comp.pcb_position, comp.pcb_angle_deg, pad.at);
                        if point_in_polygon(world, &keepout.polygon) {
                            findings.push(LintFinding {
                                rule: OwORule::Rule4StackupPlanesAndKeepouts,
                                severity: LintSeverity::Error,
                                code: "RULE4_KEEPOUT_PAD_INTRUSION".to_owned(),
                                message: format!(
                                    "pad {}.{} ({}) intrudes into keepout '{}'",
                                    comp.refdes,
                                    pad.number,
                                    comp.pcb_layer.as_kicad_name(),
                                    keepout.name
                                ),
                                location: Some(LintLocation {
                                    component: Some(comp.refdes.clone()),
                                    layer: Some(comp.pcb_layer),
                                    at: Some(world),
                                    ..LintLocation::default()
                                }),
                            });
                        }
                    }
                }
            }
        }
    }
}

fn via_intersects_polygon(center: PointMm, radius_mm: f64, polygon: &[PointMm]) -> bool {
    if point_in_polygon(center, polygon) {
        return true;
    }
    for idx in 0..polygon.len() {
        let a = polygon[idx];
        let b = polygon[(idx + 1) % polygon.len()];
        if point_to_segment_distance_mm(center, a, b) <= radius_mm {
            return true;
        }
    }
    false
}

fn lint_rule_5_verbose_naming(
    design: &DesignIr,
    config: &LintConfig,
    findings: &mut Vec<LintFinding>,
) {
    let mut all_nets = BTreeSet::new();
    for name in design.nets.keys() {
        all_nets.insert(name.as_str());
    }
    for comp in design.components.values() {
        for net in comp.pin_nets.values() {
            all_nets.insert(net.as_str());
        }
    }
    for seg in &design.tracks {
        if !seg.net.is_empty() {
            all_nets.insert(seg.net.as_str());
        }
    }

    let banned_upper: BTreeSet<String> = config
        .banned_net_tokens
        .iter()
        .map(|s| s.to_ascii_uppercase())
        .collect();

    for net in all_nets {
        let upper = net.to_ascii_uppercase();
        if banned_upper.contains(&upper) {
            findings.push(LintFinding {
                rule: OwORule::Rule5VerboseNaming,
                severity: LintSeverity::Error,
                code: "RULE5_CRYPTIC_NET_NAME".to_owned(),
                message: format!(
                    "cryptic/banned net name '{net}' violates RULE-029 verbose plain-English naming"
                ),
                location: Some(LintLocation {
                    net: Some(net.to_owned()),
                    ..LintLocation::default()
                }),
            });
            continue;
        }
        if !config.allowed_short_nets.contains(net) && net.len() < config.min_net_name_len {
            findings.push(LintFinding {
                rule: OwORule::Rule5VerboseNaming,
                severity: LintSeverity::Error,
                code: "RULE5_TERSE_NET_NAME".to_owned(),
                message: format!(
                    "net name '{net}' (len={}) is shorter than minimum verbose length {}",
                    net.len(),
                    config.min_net_name_len
                ),
                location: Some(LintLocation {
                    net: Some(net.to_owned()),
                    ..LintLocation::default()
                }),
            });
        }
    }
}

fn lint_rule_6_library_purity(
    design: &DesignIr,
    config: &LintConfig,
    findings: &mut Vec<LintFinding>,
) {
    for comp in design.components.values() {
        if comp.library != config.required_library {
            findings.push(LintFinding {
                rule: OwORule::Rule6CustomLibraryPurity,
                severity: LintSeverity::Error,
                code: "RULE6_FOREIGN_SYMBOL_LIBRARY".to_owned(),
                message: format!(
                    "component '{}' references non-project symbol library '{}' (must be '{}')",
                    comp.refdes, comp.library, config.required_library
                ),
                location: Some(LintLocation {
                    component: Some(comp.refdes.clone()),
                    ..LintLocation::default()
                }),
            });
        }
        if comp.on_board && comp.footprint_library != config.required_library {
            findings.push(LintFinding {
                rule: OwORule::Rule6CustomLibraryPurity,
                severity: LintSeverity::Error,
                code: "RULE6_FOREIGN_FOOTPRINT_LIBRARY".to_owned(),
                message: format!(
                    "component '{}' references non-project footprint library '{}' (must be '{}')",
                    comp.refdes, comp.footprint_library, config.required_library
                ),
                location: Some(LintLocation {
                    component: Some(comp.refdes.clone()),
                    ..LintLocation::default()
                }),
            });
        }
    }

    for (table_kind, entries) in [
        ("sym-lib-table", design.sym_lib_table.as_slice()),
        ("fp-lib-table", design.fp_lib_table.as_slice()),
    ] {
        for entry in entries {
            if entry.name != config.required_library {
                findings.push(LintFinding {
                    rule: OwORule::Rule6CustomLibraryPurity,
                    severity: LintSeverity::Error,
                    code: "RULE6_FOREIGN_LIB_TABLE_ENTRY".to_owned(),
                    message: format!(
                        "{table_kind} declares foreign library '{}' (must only use '{}')",
                        entry.name, config.required_library
                    ),
                    location: None,
                });
            }
            if let Err(err) = validate_project_local_uri(&entry.uri) {
                findings.push(LintFinding {
                    rule: OwORule::Rule6CustomLibraryPurity,
                    severity: LintSeverity::Error,
                    code: "RULE6_NON_KIPRJMOD_URI".to_owned(),
                    message: format!("{table_kind} entry '{}': {err}", entry.name),
                    location: None,
                });
            }
        }
    }
}

fn lint_rule_7_bom_consolidation(
    design: &DesignIr,
    config: &LintConfig,
    findings: &mut Vec<LintFinding>,
    metrics: &mut LintMetrics,
) {
    let mut resistors = BTreeSet::new();
    let mut capacitors = BTreeSet::new();
    let mut inductors = BTreeSet::new();

    for comp in design.components.values() {
        if comp.dnp || !comp.in_bom {
            continue;
        }
        let sku = if comp.symbol_name.is_empty() {
            comp.value.as_str()
        } else {
            comp.symbol_name.as_str()
        };
        match classify_passive(&comp.symbol_name, &comp.refdes) {
            Some(PassiveKind::Resistor) => {
                resistors.insert(sku);
            }
            Some(PassiveKind::Capacitor) => {
                capacitors.insert(sku);
            }
            Some(PassiveKind::Inductor) => {
                inductors.insert(sku);
            }
            None => {}
        }
    }

    metrics.unique_resistor_skus = resistors.len();
    metrics.unique_capacitor_skus = capacitors.len();
    metrics.unique_inductor_skus = inductors.len();

    if resistors.len() > config.max_resistor_skus {
        findings.push(LintFinding {
            rule: OwORule::Rule7BomConsolidation,
            severity: LintSeverity::Error,
            code: "RULE7_RESISTOR_SKU_OVERFLOW".to_owned(),
            message: format!(
                "unique resistor SKUs ({}) exceed consolidated ceiling ({})",
                resistors.len(),
                config.max_resistor_skus
            ),
            location: None,
        });
    }
    if capacitors.len() > config.max_capacitor_skus {
        findings.push(LintFinding {
            rule: OwORule::Rule7BomConsolidation,
            severity: LintSeverity::Error,
            code: "RULE7_CAPACITOR_SKU_OVERFLOW".to_owned(),
            message: format!(
                "unique capacitor SKUs ({}) exceed consolidated ceiling ({})",
                capacitors.len(),
                config.max_capacitor_skus
            ),
            location: None,
        });
    }
    if inductors.len() > config.max_inductor_skus {
        findings.push(LintFinding {
            rule: OwORule::Rule7BomConsolidation,
            severity: LintSeverity::Error,
            code: "RULE7_INDUCTOR_SKU_OVERFLOW".to_owned(),
            message: format!(
                "unique inductor SKUs ({}) exceed consolidated ceiling ({})",
                inductors.len(),
                config.max_inductor_skus
            ),
            location: None,
        });
    }
    let total = resistors.len() + capacitors.len() + inductors.len();
    if total > config.max_total_passive_skus {
        findings.push(LintFinding {
            rule: OwORule::Rule7BomConsolidation,
            severity: LintSeverity::Error,
            code: "RULE7_TOTAL_PASSIVE_SKU_OVERFLOW".to_owned(),
            message: format!(
                "total passive R/C/L SKUs ({total}) exceed consolidated ceiling ({})",
                config.max_total_passive_skus
            ),
            location: None,
        });
    }
}

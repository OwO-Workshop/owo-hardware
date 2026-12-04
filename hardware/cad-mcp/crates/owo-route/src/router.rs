//! Pure-Rust 3-stage octilinear A* + PathFinder rip-up PCB router (`AGENTS.md` Rules 1–4).

use std::collections::{BTreeMap, BTreeSet};

use owo_cad_core::ir::{CopperLayer, CopperZone, DesignIr, PadKind, TrackSegment, ViaDef};
use owo_cad_core::linter::{LintConfig, LintReport, LintSeverity, lint_design};
use owo_cad_core::units::{PointMm, RectMm, interior_angle_deg, point_to_segment_distance_mm};

use crate::design_builder::build_design_ir;
use crate::diff_pair::{
    lengthen_polyline_with_45deg_trombone, route_diff_pair, segments_to_polyline,
};
use crate::error::{RouteError, RouteResult};
use crate::geom::{
    COINCIDENT_EPS_MM, clip_zone_rect_against_keepouts, polygon_bounds, polyline_length_mm,
    round_point_mm, segment_to_segment_distance_mm,
};
use crate::lockfile::{
    LOCKFILE_SCHEMA_VERSION, LayoutLockfile, LockedNetRoute, LockedPlacement, RoutingMetrics,
};
use crate::obstacles::{
    AStarRequest, BoardModel, CLEARANCE_SAFETY_EPS_MM, CommittedTrack, CommittedVia,
    CongestionField, HardObstacles, KICAD_MIN_HOLE_CLEARANCE_MM, KICAD_MIN_HOLE_TO_HOLE_MM,
    SegmentCheck, ViaCheck, collect_occupied_cells, octilinear_astar, octilinear_doglegs,
    polyline_to_segments,
};
use crate::sha256::sha256_hex;
use crate::spec::{
    DiffPairSpec, LayoutSpec, NetClassSpec, PCBWAY_MIN_CLEARANCE_MM, PCBWAY_MIN_DRILL_MM,
    PCBWAY_MIN_TRACK_WIDTH_MM, RoutingStage,
};

/// Margin in millimeters between clipped copper zone polygons and keepout boundaries.
const ZONE_KEEPOUT_MARGIN_MM: f64 = 0.25;
/// Extra safety inset in millimeters added to `edge_clearance_mm` for generated inner plane zones.
const ZONE_EDGE_EXTRA_INSET_MM: f64 = 0.20;
/// Corner-radius diagonal inset factor `1 - 1/sqrt(2)` (rounded up to `0.30`) for rectangular planes in rounded boards.
const ROUNDED_CORNER_INSET_FACTOR: f64 = 0.30;
/// Maximum search radius in millimeters when placing a Stage 1 return/power via beside an SMD pad.
const STAGE1_VIA_SEARCH_MAX_MM: f64 = 5.0;
/// Base PathFinder present-congestion multiplier on iteration 1.
const PATHFINDER_BASE_PRESENT_FACTOR: f64 = 0.65;
/// Per-iteration PathFinder present-congestion escalation factor.
const PATHFINDER_PRESENT_GROWTH: f64 = 1.40;
/// Per-conflict PathFinder historical penalty increment in grid pitches.
const PATHFINDER_HISTORY_STEP_PITCHES: f64 = 2.50;
/// Minimum allowed interior bend angle in degrees (`135 deg` minus floating-point epsilon).
const MIN_ALLOWED_BEND_DEG: f64 = 135.0 - 1e-2;
/// Default Stage 1 fallback trace width in millimeters when no explicit net class is declared for ground.
const DEFAULT_POWER_WIDTH_MM: f64 = 0.25;
/// Default Stage 1 fallback clearance in millimeters when no explicit net class is declared for ground.
const DEFAULT_POWER_CLEARANCE_MM: f64 = 0.15;
/// Default via outer diameter in millimeters when no explicit net class is declared for ground.
const DEFAULT_VIA_SIZE_MM: f64 = 0.60;

/// Complete output of a deterministic 3-stage routing run.
#[derive(Debug, Clone)]
pub struct RouteOutput {
    /// Deterministic `layout.lock.json` model.
    pub lockfile: LayoutLockfile,
    /// Complete 4-layer KiCad 10 `DesignIr` ready for emission and DRC.
    pub design: DesignIr,
    /// OwO 7-Rule lint report verifying `0` errors on the routed board.
    pub lint_report: LintReport,
    /// Net names whose Stage 1 or Stage 2 routes were replayed verbatim from an input lockfile.
    pub replayed_stage12_nets: BTreeSet<String>,
}

/// Resolved per-net routing parameters derived from `nets` and `net_classes`.
#[derive(Debug, Clone)]
struct NetParams {
    /// Net name.
    name: String,
    /// Effective routing stage (`1`, `2`, or `3`).
    stage: RoutingStage,
    /// Trace width in millimeters.
    width_mm: f64,
    /// Copper clearance in millimeters.
    clearance_mm: f64,
    /// Via outer diameter in millimeters.
    via_size_mm: f64,
    /// Via drill diameter in millimeters.
    via_drill_mm: f64,
    /// Allowed routing copper layers (never includes `In1.Cu`).
    allowed_layers: Vec<CopperLayer>,
}

/// Mutable Stage 3 route snapshot tracked across PathFinder rip-up iterations.
#[derive(Debug, Clone)]
struct Stage3NetState {
    /// Current routed segments for this Stage 3 net.
    segments: Vec<TrackSegment>,
    /// Current routed vias for this Stage 3 net.
    vias: Vec<ViaDef>,
    /// Grid cells `(layer_idx, cell)` currently occupied by this net.
    occupied_cells: BTreeSet<(usize, usize)>,
}

/// Parses `toml_text`, runs 3-stage octilinear routing with optional lockfile replay, and lints the board.
pub fn route_layout_toml(
    toml_text: &str,
    existing_lock: Option<&LayoutLockfile>,
) -> RouteResult<RouteOutput> {
    let spec = LayoutSpec::from_toml_str(toml_text)?;
    let digest = sha256_hex(toml_text.as_bytes());
    route_layout(&spec, &digest, existing_lock)
}

/// Routes a validated [`LayoutSpec`] through Stage 1 -> Stage 2 -> Stage 3 and verifies 7-Rule compliance.
pub fn route_layout(
    spec: &LayoutSpec,
    layout_toml_sha256: &str,
    existing_lock: Option<&LayoutLockfile>,
) -> RouteResult<RouteOutput> {
    spec.validate()?;

    if let Some(lock) = existing_lock
        && lock.schema_version != LOCKFILE_SCHEMA_VERSION
    {
        return Err(RouteError::LockfileInvalid {
            reason: format!(
                "unsupported lockfile schema_version {} (expected {LOCKFILE_SCHEMA_VERSION})",
                lock.schema_version
            ),
        });
    }

    // 1. Synthesize locked Stage 1 copper pour zones (`In1.Cu` GND + `In2.Cu` power/GND fill).
    let zones = build_stage1_zones(spec);
    let board = BoardModel::from_spec(spec, zones.clone());
    let net_params = resolve_net_params(spec);

    // Deterministic placement map for lockfile output and replay checks.
    let placements: BTreeMap<String, LockedPlacement> = spec
        .components
        .iter()
        .map(|comp| {
            (
                comp.refdes.clone(),
                LockedPlacement {
                    at: round_point_mm(comp.at),
                    angle_deg: comp.angle_deg,
                    layer: comp.layer,
                    footprint_name: comp.footprint_name.clone(),
                    locked: comp.locked,
                },
            )
        })
        .collect();

    let mut frozen_tracks: Vec<CommittedTrack> = Vec::new();
    let mut frozen_vias: Vec<CommittedVia> = Vec::new();
    let mut routes: BTreeMap<String, LockedNetRoute> = BTreeMap::new();
    let mut replayed_stage12_nets: BTreeSet<String> = BTreeSet::new();
    let mut diff_pair_skews_mm: BTreeMap<String, f64> = BTreeMap::new();
    let mut bus_skews_mm: BTreeMap<String, f64> = BTreeMap::new();

    // 2. Lockfile replay for unchanged Stage 1 and Stage 2 nets (preserves frozen copper verbatim).
    if let Some(lock) = existing_lock {
        replay_unchanged_stage12_routes(
            spec,
            &board,
            &net_params,
            &placements,
            lock,
            &mut frozen_tracks,
            &mut frozen_vias,
            &mut routes,
            &mut replayed_stage12_nets,
        );
    }

    // 3. Stage 1: Route remaining power/ground/decoupling nets and freeze Stage 1 copper.
    let stage1_nets: Vec<String> = net_params
        .values()
        .filter(|p| p.stage == RoutingStage::Stage1 && !routes.contains_key(&p.name))
        .map(|p| p.name.clone())
        .collect();
    for net_name in stage1_nets {
        let params = &net_params[&net_name];
        let (segments, vias) = route_stage1_net(&board, params, &frozen_tracks, &frozen_vias)?;
        commit_frozen_route(
            params,
            segments,
            vias,
            &mut frozen_tracks,
            &mut frozen_vias,
            &mut routes,
        );
    }

    // 4. Stage 2: Route coupled differential pairs, then remaining Stage 2 high-speed/bus nets, and freeze.
    let mut sorted_diff_pairs: Vec<&DiffPairSpec> = spec.diff_pairs.iter().collect();
    sorted_diff_pairs.sort_by(|a, b| a.name.cmp(&b.name));
    let mut diff_pair_nets: BTreeSet<String> = BTreeSet::new();

    for dp in sorted_diff_pairs {
        diff_pair_nets.insert(dp.pos_net.clone());
        diff_pair_nets.insert(dp.neg_net.clone());

        if routes.contains_key(&dp.pos_net) && routes.contains_key(&dp.neg_net) {
            let len_p = routes[&dp.pos_net].length_mm;
            let len_n = routes[&dp.neg_net].length_mm;
            diff_pair_skews_mm.insert(dp.name.clone(), (len_p - len_n).abs());
            continue;
        }

        let pos_params = &net_params[&dp.pos_net];
        let neg_params = &net_params[&dp.neg_net];
        let clearance = pos_params.clearance_mm.max(neg_params.clearance_mm);
        let dp_route = route_diff_pair(
            &board,
            dp,
            clearance,
            pos_params.via_size_mm,
            pos_params.via_drill_mm,
            &frozen_tracks,
            &frozen_vias,
        )?;
        diff_pair_skews_mm.insert(dp.name.clone(), dp_route.skew_mm);
        commit_frozen_route(
            pos_params,
            dp_route.pos_segments,
            Vec::new(),
            &mut frozen_tracks,
            &mut frozen_vias,
            &mut routes,
        );
        commit_frozen_route(
            neg_params,
            dp_route.neg_segments,
            Vec::new(),
            &mut frozen_tracks,
            &mut frozen_vias,
            &mut routes,
        );
    }

    // Route Stage 2 bus nets in declared order, then any remaining Stage 2 nets in sorted order.
    let mut stage2_order: Vec<String> = Vec::new();
    let mut stage2_seen: BTreeSet<String> = BTreeSet::new();
    for bus in &spec.buses {
        if bus.stage == RoutingStage::Stage2 {
            for net_name in &bus.nets {
                if !diff_pair_nets.contains(net_name)
                    && !routes.contains_key(net_name)
                    && stage2_seen.insert(net_name.clone())
                {
                    stage2_order.push(net_name.clone());
                }
            }
        }
    }
    for params in net_params.values() {
        if params.stage == RoutingStage::Stage2
            && !diff_pair_nets.contains(&params.name)
            && !routes.contains_key(&params.name)
            && stage2_seen.insert(params.name.clone())
        {
            stage2_order.push(params.name.clone());
        }
    }

    for net_name in stage2_order {
        let params = &net_params[&net_name];
        let (segments, vias) =
            route_multipin_net(&board, params, &frozen_tracks, &frozen_vias, None)?;
        commit_frozen_route(
            params,
            segments,
            vias,
            &mut frozen_tracks,
            &mut frozen_vias,
            &mut routes,
        );
    }

    // Optional Stage 2 bus skew tuning and measurement.
    for bus in &spec.buses {
        let mut member_lengths: Vec<(String, f64)> = Vec::new();
        for net_name in &bus.nets {
            if let Some(route) = routes.get(net_name) {
                member_lengths.push((net_name.clone(), route.length_mm));
            }
        }
        if member_lengths.len() >= 2 {
            let max_len = member_lengths
                .iter()
                .map(|(_, l)| *l)
                .fold(0.0_f64, f64::max);
            if let Some(max_skew) = bus.max_skew_mm {
                for (net_name, len) in &mut member_lengths {
                    if max_len - *len > max_skew
                        && !replayed_stage12_nets.contains(net_name)
                        && let Some(route) = routes.get_mut(net_name)
                        && route.vias.is_empty()
                        && let Some(first_seg) = route.segments.first()
                    {
                        let layer = first_seg.layer;
                        let width = first_seg.width_mm;
                        let params = &net_params[net_name];
                        let other_frozen: Vec<CommittedTrack> = frozen_tracks
                            .iter()
                            .filter(|t| t.segment.net != *net_name)
                            .cloned()
                            .collect();
                        let poly = segments_to_polyline(&route.segments);
                        let tuned = lengthen_polyline_with_45deg_trombone(
                            &board,
                            net_name,
                            layer,
                            width,
                            params.clearance_mm,
                            &poly,
                            max_len - *len,
                            None,
                            &other_frozen,
                            &frozen_vias,
                        );
                        let new_segs = polyline_to_segments(&tuned, width, layer, net_name);
                        let new_len = polyline_length_mm(&tuned);
                        if new_len > *len {
                            frozen_tracks.retain(|t| t.segment.net != *net_name);
                            for seg in &new_segs {
                                frozen_tracks
                                    .push(CommittedTrack::new(seg.clone(), params.clearance_mm));
                            }
                            route.segments = new_segs;
                            route.length_mm = new_len;
                            *len = new_len;
                        }
                    }
                }
            }
            let min_l = member_lengths
                .iter()
                .map(|(_, l)| *l)
                .fold(f64::INFINITY, f64::min);
            let max_l = member_lengths
                .iter()
                .map(|(_, l)| *l)
                .fold(0.0_f64, f64::max);
            bus_skews_mm.insert(bus.name.clone(), (max_l - min_l).max(0.0));
        }
    }

    // 5. Stage 3: Deterministic negotiated-congestion PathFinder rip-up and reroute.
    let stage3_nets: Vec<&NetParams> = net_params
        .values()
        .filter(|p| p.stage == RoutingStage::Stage3 && board.pads_for_net(&p.name).len() >= 2)
        .collect();

    let (stage3_routes, pathfinder_iterations) = run_stage3_pathfinder(
        &board,
        &stage3_nets,
        &frozen_tracks,
        &frozen_vias,
        spec.board.max_pathfinder_iterations,
    )?;

    for (net_name, state) in stage3_routes {
        let params = &net_params[&net_name];
        let (merged_segs, pruned_vias) =
            post_route_cleanup(&board, &net_name, state.segments, state.vias);
        let length_mm = total_segments_length(&merged_segs);
        routes.insert(
            net_name,
            LockedNetRoute {
                stage: params.stage,
                segments: merged_segs,
                vias: pruned_vias,
                length_mm,
            },
        );
    }

    // 6. Flatten all routed copper in canonical deterministic net order and verify angle invariant.
    let mut all_tracks = Vec::new();
    let mut all_vias = Vec::new();
    let mut stage1_segments = 0_usize;
    let mut stage2_segments = 0_usize;
    let mut stage3_segments = 0_usize;
    let mut total_track_length_mm = 0.0_f64;

    for route in routes.values() {
        match route.stage {
            RoutingStage::Stage1 => stage1_segments += route.segments.len(),
            RoutingStage::Stage2 => stage2_segments += route.segments.len(),
            RoutingStage::Stage3 => stage3_segments += route.segments.len(),
        }
        total_track_length_mm += route.length_mm;
        all_tracks.extend(route.segments.iter().cloned());
        all_vias.extend(route.vias.iter().cloned());
    }

    let min_bend_angle_deg = compute_board_min_bend_angle_deg(&all_tracks);
    if let Some(min_ang) = min_bend_angle_deg
        && min_ang < MIN_ALLOWED_BEND_DEG
    {
        return Err(RouteError::Unroutable {
            net: "<angle-invariant>".to_owned(),
            stage: RoutingStage::Stage3,
            reason: format!(
                "internal angle invariant violated: min_bend_angle_deg = {min_ang:.2} < 135.0"
            ),
        });
    }

    // 7. Synthesize KiCad 10 DesignIr and fail-closed on OwO 7-Rule lint errors.
    let design = build_design_ir(spec, zones.clone(), all_tracks, all_vias)?;
    let lint_report = lint_design(&design, &LintConfig::owo_defaults());
    if !lint_report.passed {
        let summary = lint_report
            .findings
            .iter()
            .filter(|f| f.severity == LintSeverity::Error)
            .map(|f| format!("{}: {}", f.code, f.message))
            .collect::<Vec<_>>()
            .join("; ");
        return Err(RouteError::LintFailed {
            error_count: lint_report.error_count,
            summary,
        });
    }

    let max_diff_pair_skew_mm =
        round_metric_6(diff_pair_skews_mm.values().copied().fold(0.0_f64, f64::max));
    let diff_pair_skews_mm = diff_pair_skews_mm
        .into_iter()
        .map(|(k, v)| (k, round_metric_6(v)))
        .collect();
    let bus_skews_mm = bus_skews_mm
        .into_iter()
        .map(|(k, v)| (k, round_metric_6(v)))
        .collect();
    let min_bend_angle_deg = min_bend_angle_deg.map(round_metric_6);
    let total_track_length_mm = round_metric_6(total_track_length_mm);

    let metrics = RoutingMetrics {
        min_bend_angle_deg,
        max_diff_pair_skew_mm,
        diff_pair_skews_mm,
        bus_skews_mm,
        iterations: pathfinder_iterations,
        stage1_segments,
        stage2_segments,
        stage3_segments,
        total_vias: design.vias.len(),
        total_track_length_mm,
    };

    let lockfile = LayoutLockfile {
        schema_version: LOCKFILE_SCHEMA_VERSION,
        project_name: spec.board.project_name.clone(),
        layout_toml_sha256: layout_toml_sha256.to_owned(),
        placements,
        routes,
        zones,
        metrics,
    };

    Ok(RouteOutput {
        lockfile,
        design,
        lint_report,
        replayed_stage12_nets,
    })
}

/// Builds sorted Stage 1 copper pour zones (`In1.Cu` solid `GND` plane + `In2.Cu` power/GND fill), clipped outside keepouts.
fn build_stage1_zones(spec: &LayoutSpec) -> Vec<CopperZone> {
    let board_poly = spec.board.outline_polygon();
    let bounds = polygon_bounds(&board_poly)
        .unwrap_or_else(|| RectMm::new(0.0, 0.0, spec.board.width_mm, spec.board.height_mm));
    let inset = (spec.board.edge_clearance_mm + ZONE_EDGE_EXTRA_INSET_MM).max(
        spec.board.corner_radius_mm * ROUNDED_CORNER_INSET_FACTOR
            + spec.board.edge_clearance_mm
            + ZONE_EDGE_EXTRA_INSET_MM,
    );
    let inner_rect = RectMm::new(
        bounds.x_min + inset,
        bounds.y_min + inset,
        bounds.x_max - inset,
        bounds.y_max - inset,
    );

    let keepouts_on = |layer: CopperLayer| -> Vec<Vec<PointMm>> {
        spec.keepouts
            .iter()
            .filter(|ko| ko.disallow_copperpour && ko.effective_layers().contains(&layer))
            .filter_map(|ko| ko.resolved_polygon())
            .collect()
    };

    let mut zones = Vec::new();

    // 1. Unbroken `In1.Cu` (`L2`) solid GND reference plane clipped strictly outside all keepouts.
    let in1_keepouts = keepouts_on(CopperLayer::Inner1Cu);
    let in1_polys =
        clip_zone_rect_against_keepouts(inner_rect, &in1_keepouts, ZONE_KEEPOUT_MARGIN_MM);
    for (idx, poly) in in1_polys.into_iter().enumerate() {
        let name = if idx == 0 {
            "L2_GND_REFERENCE_PLANE".to_owned()
        } else {
            format!("L2_GND_REFERENCE_PLANE_{}", idx + 1)
        };
        zones.push(CopperZone {
            name: Some(name),
            net: spec.stackup.ground_net.clone(),
            layer: CopperLayer::Inner1Cu,
            priority: 0,
            clearance_mm: 0.20,
            min_thickness_mm: 0.15,
            polygon: poly,
            filled_polygons: Vec::new(),
        });
    }

    // 2. Declared `In2.Cu` power zones clipped to board interior and outside keepouts.
    let mut sorted_pzs = spec.stackup.power_zones.clone();
    sorted_pzs.sort_by(|a, b| {
        a.layer
            .cmp(&b.layer)
            .then_with(|| b.priority.cmp(&a.priority))
            .then_with(|| a.net.cmp(&b.net))
            .then_with(|| a.name.cmp(&b.name))
    });
    for pz in sorted_pzs {
        let ko_polys = keepouts_on(pz.layer);
        let clipped_polys = if let Some(rect) = pz.rect {
            let clamped = RectMm::new(
                rect.x_min.max(inner_rect.x_min),
                rect.y_min.max(inner_rect.y_min),
                rect.x_max.min(inner_rect.x_max),
                rect.y_max.min(inner_rect.y_max),
            );
            if clamped.x_max > clamped.x_min + 0.5 && clamped.y_max > clamped.y_min + 0.5 {
                clip_zone_rect_against_keepouts(clamped, &ko_polys, ZONE_KEEPOUT_MARGIN_MM)
            } else {
                Vec::new()
            }
        } else if let Some(poly) = pz.polygon {
            vec![poly]
        } else {
            Vec::new()
        };

        for (idx, poly) in clipped_polys.into_iter().enumerate() {
            let name = if idx == 0 {
                pz.name.clone()
            } else {
                format!("{}_{}", pz.name, idx + 1)
            };
            zones.push(CopperZone {
                name: Some(name),
                net: pz.net.clone(),
                layer: pz.layer,
                priority: pz.priority.max(1),
                clearance_mm: pz.clearance_mm,
                min_thickness_mm: pz.min_thickness_mm,
                polygon: poly,
                filled_polygons: Vec::new(),
            });
        }
    }

    // 3. Optional low-priority `In2.Cu` GND fill outside declared power zones and keepouts.
    if spec.stackup.in2_ground_fill {
        let in2_keepouts = keepouts_on(CopperLayer::Inner2Cu);
        let in2_polys =
            clip_zone_rect_against_keepouts(inner_rect, &in2_keepouts, ZONE_KEEPOUT_MARGIN_MM);
        for (idx, poly) in in2_polys.into_iter().enumerate() {
            let name = if idx == 0 {
                "L3_GND_COMPLEMENT_FILL".to_owned()
            } else {
                format!("L3_GND_COMPLEMENT_FILL_{}", idx + 1)
            };
            zones.push(CopperZone {
                name: Some(name),
                net: spec.stackup.ground_net.clone(),
                layer: CopperLayer::Inner2Cu,
                priority: 0,
                clearance_mm: 0.20,
                min_thickness_mm: 0.15,
                polygon: poly,
                filled_polygons: Vec::new(),
            });
        }
    }

    zones.sort_by(|a, b| {
        a.layer
            .cmp(&b.layer)
            .then_with(|| b.priority.cmp(&a.priority))
            .then_with(|| a.net.cmp(&b.net))
            .then_with(|| a.name.cmp(&b.name))
    });
    zones
}

/// Resolves effective stage, width, clearance, via dimensions, and allowed layers for every declared net.
fn resolve_net_params(spec: &LayoutSpec) -> BTreeMap<String, NetParams> {
    let classes: BTreeMap<String, &NetClassSpec> = spec.net_class_map();
    let diff_pair_nets: BTreeMap<String, &DiffPairSpec> = spec
        .diff_pairs
        .iter()
        .flat_map(|dp| [(dp.pos_net.clone(), dp), (dp.neg_net.clone(), dp)])
        .collect();
    let bus_stages: BTreeMap<String, RoutingStage> = spec
        .buses
        .iter()
        .flat_map(|b| b.nets.iter().map(|n| (n.clone(), b.stage)))
        .collect();

    let mut params = BTreeMap::new();
    for net in &spec.nets {
        let nc = classes.get(&net.net_class).copied();
        let stage = if diff_pair_nets.contains_key(&net.name) {
            RoutingStage::Stage2
        } else if let Some(override_stage) = net.stage {
            override_stage
        } else if let Some(&bus_stage) = bus_stages.get(&net.name) {
            bus_stage
        } else if net.is_power || net.name == spec.stackup.ground_net {
            RoutingStage::Stage1
        } else {
            nc.map_or(RoutingStage::Stage3, |c| c.stage)
        };

        let width_mm = if let Some(dp) = diff_pair_nets.get(&net.name) {
            dp.width_mm
        } else {
            nc.map_or(PCBWAY_MIN_TRACK_WIDTH_MM, |c| c.width_mm)
        };
        let clearance_mm = nc.map_or(PCBWAY_MIN_CLEARANCE_MM, |c| c.clearance_mm);
        let via_size_mm = nc.map_or(DEFAULT_VIA_SIZE_MM, |c| c.via_size_mm);
        let via_drill_mm = nc.map_or(PCBWAY_MIN_DRILL_MM, |c| c.via_drill_mm);
        let allowed_layers = if let Some(dp) = diff_pair_nets.get(&net.name) {
            vec![dp.layer]
        } else {
            nc.map_or_else(
                || vec![CopperLayer::FrontCu, CopperLayer::BackCu],
                |c| c.allowed_layers.clone(),
            )
        };

        params.insert(
            net.name.clone(),
            NetParams {
                name: net.name.clone(),
                stage,
                width_mm,
                clearance_mm,
                via_size_mm,
                via_drill_mm,
                allowed_layers,
            },
        );
    }

    params
        .entry(spec.stackup.ground_net.clone())
        .or_insert_with(|| NetParams {
            name: spec.stackup.ground_net.clone(),
            stage: RoutingStage::Stage1,
            width_mm: DEFAULT_POWER_WIDTH_MM,
            clearance_mm: DEFAULT_POWER_CLEARANCE_MM,
            via_size_mm: DEFAULT_VIA_SIZE_MM,
            via_drill_mm: PCBWAY_MIN_DRILL_MM,
            allowed_layers: vec![CopperLayer::FrontCu, CopperLayer::BackCu],
        });

    params
}

/// Replays unchanged Stage 1 and Stage 2 routes verbatim from `existing_lock` after verifying geometry and placements.
#[allow(clippy::too_many_arguments)]
fn replay_unchanged_stage12_routes(
    spec: &LayoutSpec,
    board: &BoardModel,
    net_params: &BTreeMap<String, NetParams>,
    current_placements: &BTreeMap<String, LockedPlacement>,
    existing_lock: &LayoutLockfile,
    frozen_tracks: &mut Vec<CommittedTrack>,
    frozen_vias: &mut Vec<CommittedVia>,
    routes: &mut BTreeMap<String, LockedNetRoute>,
    replayed_stage12_nets: &mut BTreeSet<String>,
) {
    // Helper checking whether a single Stage 1/2 net's owning placements are unchanged and copper still clears obstacles.
    let can_replay_net = |net_name: &str,
                          locked_route: &LockedNetRoute,
                          cur_tracks: &[CommittedTrack],
                          cur_vias: &[CommittedVia]|
     -> bool {
        let Some(params) = net_params.get(net_name) else {
            return false;
        };
        if params.stage != locked_route.stage
            || !matches!(
                locked_route.stage,
                RoutingStage::Stage1 | RoutingStage::Stage2
            )
        {
            return false;
        }
        // Check every component touching this net still matches its locked placement.
        let pads = board.pads_for_net(net_name);
        for pad in &pads {
            let cur = current_placements.get(&pad.refdes);
            let old = existing_lock.placements.get(&pad.refdes);
            if cur.is_none() || cur != old {
                return false;
            }
        }
        // Verify every replayed segment and via clears current board/keepout/pad/frozen obstacles.
        let hard = HardObstacles {
            tracks: cur_tracks,
            vias: cur_vias,
        };
        for seg in &locked_route.segments {
            if !board.segment_clears_hard_obstacles(
                SegmentCheck {
                    net: net_name,
                    layer: seg.layer,
                    start: seg.start,
                    end: seg.end,
                    width_mm: seg.width_mm,
                    clearance_mm: params.clearance_mm,
                },
                hard,
            ) {
                return false;
            }
        }
        for via in &locked_route.vias {
            if !board.via_clears_hard_obstacles(
                ViaCheck {
                    net: net_name,
                    at: via.at,
                    size_mm: via.size_mm,
                    drill_mm: via.drill_mm,
                    clearance_mm: params.clearance_mm,
                },
                hard,
            ) {
                return false;
            }
        }
        true
    };

    // Group diff-pair partners with their spec so both legs replay together with exact intra-pair gap checks.
    let mut pair_partner: BTreeMap<&str, (&str, &DiffPairSpec)> = BTreeMap::new();
    for dp in &spec.diff_pairs {
        pair_partner.insert(dp.pos_net.as_str(), (dp.neg_net.as_str(), dp));
        pair_partner.insert(dp.neg_net.as_str(), (dp.pos_net.as_str(), dp));
    }

    // Replay Stage 1 first, then Stage 2, preserving strict stage hierarchy.
    for target_stage in [RoutingStage::Stage1, RoutingStage::Stage2] {
        for (net_name, locked_route) in &existing_lock.routes {
            if locked_route.stage != target_stage || routes.contains_key(net_name) {
                continue;
            }
            if let Some(&(partner, dp_spec)) = pair_partner.get(net_name.as_str()) {
                let Some(partner_route) = existing_lock.routes.get(partner) else {
                    continue;
                };
                if !can_replay_net(net_name, locked_route, frozen_tracks, frozen_vias)
                    || !can_replay_net(partner, partner_route, frozen_tracks, frozen_vias)
                {
                    continue;
                }
                let min_pair_center_sep = dp_spec.width_mm + dp_spec.gap_mm - 0.005;
                let pair_clear = locked_route.segments.iter().all(|sa| {
                    partner_route.segments.iter().all(|sb| {
                        sa.layer != sb.layer
                            || segment_to_segment_distance_mm(sa.start, sa.end, sb.start, sb.end)
                                >= min_pair_center_sep
                    })
                });
                if pair_clear {
                    let p1 = &net_params[net_name];
                    commit_frozen_route(
                        p1,
                        locked_route.segments.clone(),
                        locked_route.vias.clone(),
                        frozen_tracks,
                        frozen_vias,
                        routes,
                    );
                    let p2 = &net_params[partner];
                    commit_frozen_route(
                        p2,
                        partner_route.segments.clone(),
                        partner_route.vias.clone(),
                        frozen_tracks,
                        frozen_vias,
                        routes,
                    );
                    replayed_stage12_nets.insert(net_name.clone());
                    replayed_stage12_nets.insert(partner.to_owned());
                }
            } else if can_replay_net(net_name, locked_route, frozen_tracks, frozen_vias) {
                let params = &net_params[net_name];
                commit_frozen_route(
                    params,
                    locked_route.segments.clone(),
                    locked_route.vias.clone(),
                    frozen_tracks,
                    frozen_vias,
                    routes,
                );
                replayed_stage12_nets.insert(net_name.clone());
            }
        }
    }
}

/// Commits a Stage 1 or Stage 2 net into the immutable frozen copper vectors and lockfile routes map.
fn commit_frozen_route(
    params: &NetParams,
    segments: Vec<TrackSegment>,
    vias: Vec<ViaDef>,
    frozen_tracks: &mut Vec<CommittedTrack>,
    frozen_vias: &mut Vec<CommittedVia>,
    routes: &mut BTreeMap<String, LockedNetRoute>,
) {
    for seg in &segments {
        frozen_tracks.push(CommittedTrack::new(seg.clone(), params.clearance_mm));
    }
    for via in &vias {
        frozen_vias.push(CommittedVia {
            via: via.clone(),
            clearance_mm: params.clearance_mm,
        });
    }
    let length_mm = total_segments_length(&segments);
    routes.insert(
        params.name.clone(),
        LockedNetRoute {
            stage: params.stage,
            segments,
            vias,
            length_mm,
        },
    );
}

/// Routes a Stage 1 net (plane return/power vias for zone-backed SMD pads, or direct decoupling tracks).
fn route_stage1_net(
    board: &BoardModel,
    params: &NetParams,
    frozen_tracks: &[CommittedTrack],
    frozen_vias: &[CommittedVia],
) -> RouteResult<(Vec<TrackSegment>, Vec<ViaDef>)> {
    let pads = board.pads_for_net(&params.name);
    if pads.len() < 2 {
        return Ok((Vec::new(), Vec::new()));
    }

    let has_plane_zone = board.zones.iter().any(|z| z.net == params.name);
    let zones_connected = has_plane_zone && board.net_zones_connected(&params.name);

    if !zones_connected {
        return route_multipin_net(board, params, frozen_tracks, frozen_vias, None);
    }

    let mut local_tracks: Vec<CommittedTrack> = frozen_tracks.to_vec();
    let mut local_vias: Vec<CommittedVia> = frozen_vias.to_vec();
    let mut out_segments: Vec<TrackSegment> = Vec::new();
    let mut out_vias: Vec<ViaDef> = Vec::new();
    let mut uncovered_pad_indices: Vec<usize> = Vec::new();
    let mut covered_anchors: Vec<(PointMm, Vec<CopperLayer>)> = Vec::new();

    let zone_margin = params.via_size_mm * 0.5 + 0.15;

    for (idx, pad) in pads.iter().enumerate() {
        // Plated through-hole pad strictly inside a zone of this net connects directly to the plane.
        if pad.kind == PadKind::ThruHole
            && board.point_inside_net_zone(&params.name, pad.center, 0.25)
        {
            covered_anchors.push((pad.center, pad.connectable_layers()));
            continue;
        }

        // For an SMD pad, search nearby concentric grid points for a clean return/power via inside the zone.
        if let Some((stub_segs, via)) =
            find_stage1_plane_via_stub(board, pad, params, zone_margin, &local_tracks, &local_vias)
        {
            for seg in &stub_segs {
                local_tracks.push(CommittedTrack::new(seg.clone(), params.clearance_mm));
            }
            local_vias.push(CommittedVia {
                via: via.clone(),
                clearance_mm: params.clearance_mm,
            });
            covered_anchors.push((via.at, vec![CopperLayer::FrontCu, CopperLayer::BackCu]));
            out_segments.extend(stub_segs);
            out_vias.push(via);
        } else {
            uncovered_pad_indices.push(idx);
        }
    }

    // Route any pad that could not drop a local plane via directly to the nearest plane anchor or pad.
    for pad_idx in uncovered_pad_indices {
        let pad = pads[pad_idx];
        let target = covered_anchors
            .iter()
            .min_by(|a, b| {
                pad.center
                    .distance_to(a.0)
                    .total_cmp(&pad.center.distance_to(b.0))
            })
            .cloned();
        let Some((goal_pt, goal_layers)) = target else {
            return route_multipin_net(board, params, frozen_tracks, frozen_vias, None);
        };
        let req = AStarRequest {
            net: &params.name,
            width_mm: params.width_mm,
            clearance_mm: params.clearance_mm,
            via_size_mm: params.via_size_mm,
            via_drill_mm: params.via_drill_mm,
            allowed_layers: &params.allowed_layers,
            start: pad.center,
            start_layers: &pad.connectable_layers(),
            start_forced_dir: None,
            goal: goal_pt,
            goal_layers: &goal_layers,
            goal_forced_dir: None,
            start_incident_neighbors: BTreeMap::new(),
            goal_incident_neighbors: BTreeMap::new(),
            same_net_tracks: &out_segments,
        };
        let path =
            octilinear_astar(board, &req, &local_tracks, &local_vias, None).ok_or_else(|| {
                RouteError::Unroutable {
                    net: params.name.clone(),
                    stage: RoutingStage::Stage1,
                    reason: format!(
                        "could not connect Stage 1 pad `{}.{}` to plane anchor",
                        pad.refdes, pad.number
                    ),
                }
            })?;
        for seg in &path.segments {
            local_tracks.push(CommittedTrack::new(seg.clone(), params.clearance_mm));
        }
        for via in &path.vias {
            local_vias.push(CommittedVia {
                via: via.clone(),
                clearance_mm: params.clearance_mm,
            });
        }
        covered_anchors.push((pad.center, pad.connectable_layers()));
        out_segments.extend(path.segments);
        out_vias.extend(path.vias);
    }

    Ok((out_segments, out_vias))
}

/// Finds the shortest clean Stage 1 octilinear stub + through-via from an SMD pad into its plane zone.
fn find_stage1_plane_via_stub(
    board: &BoardModel,
    pad: &crate::obstacles::WorldPad,
    params: &NetParams,
    zone_margin_mm: f64,
    hard_tracks: &[CommittedTrack],
    hard_vias: &[CommittedVia],
) -> Option<(Vec<TrackSegment>, ViaDef)> {
    let layer = pad.comp_layer;
    let (cx, cy) = board.world_to_nearest_grid(pad.center);
    let max_steps = (STAGE1_VIA_SEARCH_MAX_MM / board.grid_pitch_mm).ceil() as i32;

    let mut candidates: Vec<(u64, usize, usize, PointMm)> = Vec::new();
    for dy in -max_steps..=max_steps {
        for dx in -max_steps..=max_steps {
            let gx_i = cx as isize + dx as isize;
            let gy_i = cy as isize + dy as isize;
            if gx_i < 0 || gy_i < 0 || gx_i >= board.cols as isize || gy_i >= board.rows as isize {
                continue;
            }
            let gx = gx_i as usize;
            let gy = gy_i as usize;
            let pt = board.grid_to_world(gx, gy);
            let dist = pad.center.distance_to(pt);
            if dist < 0.60 || dist > STAGE1_VIA_SEARCH_MAX_MM {
                continue;
            }
            candidates.push(((dist * 10_000.0).round() as u64, gx, gy, pt));
        }
    }
    candidates.sort_by_key(|&(d, gx, gy, _)| (d, gx, gy));

    for (_, _, _, via_pt) in candidates {
        if !board.point_inside_net_zone(&params.name, via_pt, zone_margin_mm) {
            continue;
        }
        let hard = HardObstacles {
            tracks: hard_tracks,
            vias: hard_vias,
        };
        if !board.via_clears_hard_obstacles(
            ViaCheck {
                net: &params.name,
                at: via_pt,
                size_mm: params.via_size_mm,
                drill_mm: params.via_drill_mm,
                clearance_mm: params.clearance_mm,
            },
            hard,
        ) {
            continue;
        }
        for leg in octilinear_doglegs(pad.center, via_pt) {
            if leg.len() < 2 {
                continue;
            }
            let clear = leg.windows(2).all(|w| {
                board.segment_clears_hard_obstacles(
                    SegmentCheck {
                        net: &params.name,
                        layer,
                        start: w[0],
                        end: w[1],
                        width_mm: params.width_mm,
                        clearance_mm: params.clearance_mm,
                    },
                    hard,
                )
            });
            if clear {
                let segs = polyline_to_segments(&leg, params.width_mm, layer, &params.name);
                if !segs.is_empty() {
                    let via = ViaDef {
                        at: via_pt,
                        size_mm: params.via_size_mm,
                        drill_mm: params.via_drill_mm,
                        layers: (CopperLayer::FrontCu, CopperLayer::BackCu),
                        net: params.name.clone(),
                    };
                    return Some((segs, via));
                }
            }
        }
    }
    None
}

/// Routes a 2-pin or multi-pin net as a clean non-branching daisy chain with zero `90 deg` corners.
fn route_multipin_net(
    board: &BoardModel,
    params: &NetParams,
    hard_tracks: &[CommittedTrack],
    hard_vias: &[CommittedVia],
    congestion: Option<&CongestionField<'_>>,
) -> RouteResult<(Vec<TrackSegment>, Vec<ViaDef>)> {
    let pads = board.pads_for_net(&params.name);
    if pads.len() < 2 {
        return Ok((Vec::new(), Vec::new()));
    }

    // Order pins deterministically as a greedy nearest-neighbor chain (minimizes trace length & avoids T-junctions).
    let mut remaining: Vec<usize> = (1..pads.len()).collect();
    let mut order = vec![0_usize];
    while !remaining.is_empty() {
        let last = pads[*order.last().unwrap_or(&0)].center;
        let mut best_pos = 0_usize;
        let mut best_dist = f64::INFINITY;
        for (pos, &cand_idx) in remaining.iter().enumerate() {
            let d = last.distance_to(pads[cand_idx].center);
            if d < best_dist - 1e-6 {
                best_dist = d;
                best_pos = pos;
            }
        }
        order.push(remaining.remove(best_pos));
    }

    let mut all_segments: Vec<TrackSegment> = Vec::new();
    let mut all_vias: Vec<ViaDef> = Vec::new();
    let mut local_hard_vias: Vec<CommittedVia> = hard_vias.to_vec();

    for win in order.windows(2) {
        let p_start = pads[win[0]];
        let p_goal = pads[win[1]];
        let start_neighbors = collect_incident_neighbors(p_start.center, &all_segments);
        let goal_neighbors = collect_incident_neighbors(p_goal.center, &all_segments);

        let req = AStarRequest {
            net: &params.name,
            width_mm: params.width_mm,
            clearance_mm: params.clearance_mm,
            via_size_mm: params.via_size_mm,
            via_drill_mm: params.via_drill_mm,
            allowed_layers: &params.allowed_layers,
            start: p_start.center,
            start_layers: &p_start.connectable_layers(),
            start_forced_dir: None,
            goal: p_goal.center,
            goal_layers: &p_goal.connectable_layers(),
            goal_forced_dir: None,
            start_incident_neighbors: start_neighbors,
            goal_incident_neighbors: goal_neighbors,
            same_net_tracks: &all_segments,
        };

        let path = octilinear_astar(board, &req, hard_tracks, &local_hard_vias, congestion)
            .ok_or_else(|| RouteError::Unroutable {
                net: params.name.clone(),
                stage: params.stage,
                reason: format!(
                    "no valid octilinear route between `{}.{}` and `{}.{}`",
                    p_start.refdes, p_start.number, p_goal.refdes, p_goal.number
                ),
            })?;

        for via in &path.vias {
            local_hard_vias.push(CommittedVia {
                via: via.clone(),
                clearance_mm: params.clearance_mm,
            });
        }
        all_segments.extend(path.segments);
        all_vias.extend(path.vias);
    }

    Ok((all_segments, all_vias))
}

/// Collects existing segment neighbor points incident to `anchor` grouped by copper layer.
fn collect_incident_neighbors(
    anchor: PointMm,
    segments: &[TrackSegment],
) -> BTreeMap<CopperLayer, Vec<PointMm>> {
    let mut map: BTreeMap<CopperLayer, Vec<PointMm>> = BTreeMap::new();
    for seg in segments {
        if seg.start.approx_eq(anchor, COINCIDENT_EPS_MM) {
            map.entry(seg.layer).or_default().push(seg.end);
        } else if seg.end.approx_eq(anchor, COINCIDENT_EPS_MM) {
            map.entry(seg.layer).or_default().push(seg.start);
        }
    }
    map
}

/// Runs deterministic Stage 3 PathFinder negotiated-congestion rip-up and reroute.
fn run_stage3_pathfinder(
    board: &BoardModel,
    stage3_nets: &[&NetParams],
    frozen_tracks: &[CommittedTrack],
    frozen_vias: &[CommittedVia],
    max_iterations: u32,
) -> RouteResult<(BTreeMap<String, Stage3NetState>, u32)> {
    if stage3_nets.is_empty() {
        return Ok((BTreeMap::new(), 0));
    }

    let mut layer_set = BTreeSet::new();
    for params in stage3_nets {
        for &layer in &params.allowed_layers {
            if layer != CopperLayer::Inner1Cu {
                layer_set.insert(layer);
            }
        }
    }
    let layers: Vec<CopperLayer> = layer_set.into_iter().collect();
    let num_cells = board.num_cells();
    let total_grid = layers.len() * num_cells;

    let mut present_count = vec![0_u16; total_grid];
    let mut history_cost = vec![0.0_f64; total_grid];
    let mut current: BTreeMap<String, Stage3NetState> = BTreeMap::new();
    let params_by_name: BTreeMap<&str, &NetParams> =
        stage3_nets.iter().map(|p| (p.name.as_str(), *p)).collect();

    let mut conflicting_nets: BTreeSet<String> = BTreeSet::new();

    for iter in 1..=max_iterations {
        let present_factor =
            PATHFINDER_BASE_PRESENT_FACTOR + f64::from(iter - 1) * PATHFINDER_PRESENT_GROWTH;

        let to_route: Vec<String> = if iter == 1 {
            stage3_nets.iter().map(|p| p.name.clone()).collect()
        } else {
            conflicting_nets.iter().cloned().collect()
        };

        for net_name in to_route {
            if let Some(old_state) = current.remove(&net_name) {
                for &(lidx, cell) in &old_state.occupied_cells {
                    let flat = lidx * num_cells + cell;
                    if let Some(slot) = present_count.get_mut(flat) {
                        // saturating_sub - guards against underflow when ripping up a net's occupancy.
                        *slot = slot.saturating_sub(1);
                    }
                }
            }

            let params = params_by_name[net_name.as_str()];
            let cf = CongestionField {
                layers: &layers,
                present_count: &present_count,
                history_cost: &history_cost,
                present_factor,
                num_cells,
            };

            // On rip-up iterations >= 2, also try a clean hard-obstacle pass against non-conflicting Stage 3 copper first,
            // falling back to soft PathFinder congestion if full negotiation is still needed.
            let (segments, vias) = if iter >= 2 {
                let mut combined_tracks = frozen_tracks.to_vec();
                let mut combined_vias = frozen_vias.to_vec();
                for (other_name, other_state) in &current {
                    let other_clr = params_by_name[other_name.as_str()].clearance_mm;
                    for seg in &other_state.segments {
                        combined_tracks.push(CommittedTrack::new(seg.clone(), other_clr));
                    }
                    for via in &other_state.vias {
                        combined_vias.push(CommittedVia {
                            via: via.clone(),
                            clearance_mm: other_clr,
                        });
                    }
                }
                match route_multipin_net(board, params, &combined_tracks, &combined_vias, Some(&cf))
                {
                    Ok(clean) => clean,
                    Err(_) => {
                        route_multipin_net(board, params, frozen_tracks, frozen_vias, Some(&cf))?
                    }
                }
            } else {
                route_multipin_net(board, params, frozen_tracks, frozen_vias, Some(&cf))?
            };

            let occupied_cells =
                collect_occupied_cells(board, &layers, &segments, &vias, params.clearance_mm);
            for &(lidx, cell) in &occupied_cells {
                let flat = lidx * num_cells + cell;
                if let Some(slot) = present_count.get_mut(flat) {
                    // saturating_add - caps occupancy count cleanly at u16::MAX.
                    *slot = slot.saturating_add(1);
                }
            }

            current.insert(
                net_name,
                Stage3NetState {
                    segments,
                    vias,
                    occupied_cells,
                },
            );
        }

        // Exact geometric conflict check across all Stage 3 net pairs.
        let (next_conflicts, conflict_cells) =
            detect_stage3_conflicts(board, &layers, &current, &params_by_name);

        if next_conflicts.is_empty() {
            return Ok((current, iter));
        }

        // Accumulate PathFinder history cost on every conflicting cell.
        let hist_inc = PATHFINDER_HISTORY_STEP_PITCHES * board.grid_pitch_mm;
        for (lidx, cell) in conflict_cells {
            let flat = lidx * num_cells + cell;
            if let Some(h) = history_cost.get_mut(flat) {
                *h += hist_inc;
            }
        }
        conflicting_nets = next_conflicts;
    }

    let first_failed = conflicting_nets
        .into_iter()
        .next()
        .unwrap_or_else(|| "<stage3>".to_owned());
    Err(RouteError::Unroutable {
        net: first_failed,
        stage: RoutingStage::Stage3,
        reason: format!(
            "Stage 3 PathFinder failed to resolve congestion within {max_iterations} iterations"
        ),
    })
}

/// Detects all exact geometric clearance conflicts among Stage 3 nets and collects contested cells.
fn detect_stage3_conflicts(
    board: &BoardModel,
    layers: &[CopperLayer],
    current: &BTreeMap<String, Stage3NetState>,
    params: &BTreeMap<&str, &NetParams>,
) -> (BTreeSet<String>, BTreeSet<(usize, usize)>) {
    let names: Vec<&String> = current.keys().collect();
    let mut conflicting = BTreeSet::new();
    let mut conflict_cells = BTreeSet::new();

    for i in 0..names.len() {
        for j in (i + 1)..names.len() {
            let na = names[i];
            let nb = names[j];
            let sa = &current[na];
            let sb = &current[nb];
            let clr = params[na.as_str()]
                .clearance_mm
                .max(params[nb.as_str()].clearance_mm);

            let mut pair_hit = false;

            // Segment-to-segment exact clearance check.
            for ta in &sa.segments {
                for tb in &sb.segments {
                    if ta.layer != tb.layer {
                        continue;
                    }
                    let req = ta.width_mm * 0.5 + tb.width_mm * 0.5 + clr + CLEARANCE_SAFETY_EPS_MM;
                    if segment_to_segment_distance_mm(ta.start, ta.end, tb.start, tb.end) < req {
                        pair_hit = true;
                        if let Some(lidx) = layers.iter().position(|&l| l == ta.layer) {
                            mark_segment_midpoint_cells(board, lidx, ta, &mut conflict_cells);
                            mark_segment_midpoint_cells(board, lidx, tb, &mut conflict_cells);
                        }
                    }
                }
            }

            // Via-to-segment and segment-to-via exact clearance checks.
            for via in &sa.vias {
                for tb in &sb.segments {
                    let pad_req =
                        via.size_mm * 0.5 + tb.width_mm * 0.5 + clr + CLEARANCE_SAFETY_EPS_MM;
                    let hole_req = via.drill_mm * 0.5
                        + tb.width_mm * 0.5
                        + clr.max(KICAD_MIN_HOLE_CLEARANCE_MM)
                        + CLEARANCE_SAFETY_EPS_MM;
                    if point_to_segment_distance_mm(via.at, tb.start, tb.end)
                        < pad_req.max(hole_req)
                    {
                        pair_hit = true;
                        let (gx, gy) = board.world_to_nearest_grid(via.at);
                        for (lidx, _) in layers.iter().enumerate() {
                            conflict_cells.insert((lidx, board.cell_index(gx, gy)));
                        }
                    }
                }
            }
            for via in &sb.vias {
                for ta in &sa.segments {
                    let pad_req =
                        via.size_mm * 0.5 + ta.width_mm * 0.5 + clr + CLEARANCE_SAFETY_EPS_MM;
                    let hole_req = via.drill_mm * 0.5
                        + ta.width_mm * 0.5
                        + clr.max(KICAD_MIN_HOLE_CLEARANCE_MM)
                        + CLEARANCE_SAFETY_EPS_MM;
                    if point_to_segment_distance_mm(via.at, ta.start, ta.end)
                        < pad_req.max(hole_req)
                    {
                        pair_hit = true;
                        let (gx, gy) = board.world_to_nearest_grid(via.at);
                        for (lidx, _) in layers.iter().enumerate() {
                            conflict_cells.insert((lidx, board.cell_index(gx, gy)));
                        }
                    }
                }
            }

            // Via-to-via exact clearance check.
            for va in &sa.vias {
                for vb in &sb.vias {
                    let pad_req =
                        va.size_mm * 0.5 + vb.size_mm * 0.5 + clr + CLEARANCE_SAFETY_EPS_MM;
                    let hole_req = va.drill_mm * 0.5
                        + vb.drill_mm * 0.5
                        + KICAD_MIN_HOLE_TO_HOLE_MM
                        + CLEARANCE_SAFETY_EPS_MM;
                    if va.at.distance_to(vb.at) < pad_req.max(hole_req) {
                        pair_hit = true;
                        let (gx, gy) = board.world_to_nearest_grid(va.at);
                        for (lidx, _) in layers.iter().enumerate() {
                            conflict_cells.insert((lidx, board.cell_index(gx, gy)));
                        }
                    }
                }
            }

            if pair_hit {
                conflicting.insert(na.clone());
                conflicting.insert(nb.clone());
                for &cell in sa.occupied_cells.intersection(&sb.occupied_cells) {
                    conflict_cells.insert(cell);
                }
            }
        }
    }

    (conflicting, conflict_cells)
}

/// Marks the grid cells along a conflicting segment so PathFinder history cost rises across the corridor.
fn mark_segment_midpoint_cells(
    board: &BoardModel,
    lidx: usize,
    seg: &TrackSegment,
    out: &mut BTreeSet<(usize, usize)>,
) {
    let steps = ((seg.start.distance_to(seg.end) / board.grid_pitch_mm).ceil() as usize).max(1);
    for k in 0..=steps {
        let t = (k as f64) / (steps as f64);
        let pt = PointMm::new(
            seg.start.x + t * (seg.end.x - seg.start.x),
            seg.start.y + t * (seg.end.y - seg.start.y),
        );
        let (gx, gy) = board.world_to_nearest_grid(pt);
        out.insert((lidx, board.cell_index(gx, gy)));
    }
}

/// Merges consecutive collinear segments and prunes any redundant vias on a routed net.
fn post_route_cleanup(
    board: &BoardModel,
    net_name: &str,
    segments: Vec<TrackSegment>,
    vias: Vec<ViaDef>,
) -> (Vec<TrackSegment>, Vec<ViaDef>) {
    let has_zone = board.zones.iter().any(|z| z.net == net_name);

    // Prune vias that are not plane-backed and do not bridge tracks on >= 2 distinct layers.
    let mut kept_vias = Vec::with_capacity(vias.len());
    for via in vias {
        if has_zone {
            kept_vias.push(via);
            continue;
        }
        let mut touching_layers = BTreeSet::new();
        for seg in &segments {
            if seg.start.approx_eq(via.at, COINCIDENT_EPS_MM)
                || seg.end.approx_eq(via.at, COINCIDENT_EPS_MM)
            {
                touching_layers.insert(seg.layer);
            }
        }
        if touching_layers.len() >= 2 {
            kept_vias.push(via);
        }
    }

    // Preserve pad centers and kept via coordinates as non-mergeable anchor vertices.
    let mut anchors: Vec<PointMm> = board
        .pads_for_net(net_name)
        .into_iter()
        .map(|p| p.center)
        .collect();
    anchors.extend(kept_vias.iter().map(|v| v.at));

    let merged = merge_collinear_segments(segments, &anchors);
    (merged, kept_vias)
}

/// Merges consecutive same-layer, same-width collinear segments that meet at non-anchor degree-2 vertices.
fn merge_collinear_segments(
    mut segments: Vec<TrackSegment>,
    anchors: &[PointMm],
) -> Vec<TrackSegment> {
    let mut changed = true;
    while changed {
        changed = false;
        'outer: for i in 0..segments.len() {
            for j in (i + 1)..segments.len() {
                let a = &segments[i];
                let b = &segments[j];
                if a.layer != b.layer || a.net != b.net || (a.width_mm - b.width_mm).abs() > 1e-6 {
                    continue;
                }
                let shared = if a.end.approx_eq(b.start, COINCIDENT_EPS_MM) {
                    Some((a.end, a.start, b.end))
                } else if a.end.approx_eq(b.end, COINCIDENT_EPS_MM) {
                    Some((a.end, a.start, b.start))
                } else if a.start.approx_eq(b.start, COINCIDENT_EPS_MM) {
                    Some((a.start, a.end, b.end))
                } else if a.start.approx_eq(b.end, COINCIDENT_EPS_MM) {
                    Some((a.start, a.end, b.start))
                } else {
                    None
                };
                let Some((vertex, end1, end2)) = shared else {
                    continue;
                };
                if anchors
                    .iter()
                    .any(|&ep| ep.approx_eq(vertex, COINCIDENT_EPS_MM))
                {
                    continue;
                }
                // Only merge if vertex has degree 2 on this layer and angle is 180 deg.
                let deg = segments
                    .iter()
                    .filter(|s| {
                        s.layer == a.layer
                            && (s.start.approx_eq(vertex, COINCIDENT_EPS_MM)
                                || s.end.approx_eq(vertex, COINCIDENT_EPS_MM))
                    })
                    .count();
                if deg == 2
                    && interior_angle_deg(vertex, end1, end2)
                        .is_some_and(|ang| (180.0 - ang).abs() <= 0.05)
                {
                    let merged = TrackSegment {
                        start: round_point_mm(end1),
                        end: round_point_mm(end2),
                        width_mm: a.width_mm,
                        layer: a.layer,
                        net: a.net.clone(),
                    };
                    segments.remove(j);
                    segments[i] = merged;
                    changed = true;
                    break 'outer;
                }
            }
        }
    }
    segments
}

/// Rounds a metric scalar to 6 decimal places so JSON serialization round-trips bit-identically.
#[must_use]
fn round_metric_6(value: f64) -> f64 {
    let rounded = (value * 1_000_000.0).round() / 1_000_000.0;
    if rounded == 0.0 { 0.0 } else { rounded }
}

/// Computes total Euclidean trace length in millimeters across `segments`, rounded to 6 decimal places.
#[must_use]
fn total_segments_length(segments: &[TrackSegment]) -> f64 {
    round_metric_6(segments.iter().map(|s| s.start.distance_to(s.end)).sum())
}

/// Computes the minimum interior corner angle in degrees across all same-(layer, net) track junctions.
#[must_use]
fn compute_board_min_bend_angle_deg(tracks: &[TrackSegment]) -> Option<f64> {
    let mut grouped: BTreeMap<(CopperLayer, &str), Vec<&TrackSegment>> = BTreeMap::new();
    for seg in tracks {
        grouped
            .entry((seg.layer, seg.net.as_str()))
            .or_default()
            .push(seg);
    }

    let mut min_angle: Option<f64> = None;
    for segments in grouped.values() {
        for i in 0..segments.len() {
            for j in (i + 1)..segments.len() {
                let a = segments[i];
                let b = segments[j];
                for (va, other_a, vb, other_b) in [
                    (a.start, a.end, b.start, b.end),
                    (a.start, a.end, b.end, b.start),
                    (a.end, a.start, b.start, b.end),
                    (a.end, a.start, b.end, b.start),
                ] {
                    if va.approx_eq(vb, COINCIDENT_EPS_MM)
                        && let Some(angle) = interior_angle_deg(va, other_a, other_b)
                    {
                        min_angle = Some(match min_angle {
                            Some(prev) => prev.min(angle),
                            None => angle,
                        });
                    }
                }
            }
        }
    }
    min_angle
}

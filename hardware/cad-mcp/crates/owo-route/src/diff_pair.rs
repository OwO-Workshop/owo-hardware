//! Stage 2 coupled `90 Ohm` differential-pair routing and `45 deg` octilinear trombone skew matching.

use std::collections::BTreeMap;

use owo_cad_core::ir::{CopperLayer, TrackSegment};
use owo_cad_core::units::PointMm;

use crate::error::{RouteError, RouteResult};
use crate::geom::{
    COINCIDENT_EPS_MM, polyline_length_mm, polyline_min_angle_deg, round_point_mm,
    segment_to_segment_distance_mm, simplify_collinear_polyline,
};
use crate::obstacles::{
    AStarRequest, BoardModel, CLEARANCE_SAFETY_EPS_MM, CommittedTrack, CommittedVia, DIR8_UNIT,
    HardObstacles, SegmentCheck, octilinear_astar, octilinear_dir, octilinear_doglegs,
    polyline_to_segments,
};
use crate::spec::{DiffPairSpec, RoutingStage};

/// Minimum straight margin left untouched at both ends of a segment before starting a `45 deg` trombone bump.
const TROMBONE_ENDPOINT_MARGIN_MM: f64 = 0.35;
/// Minimum flat top length floor in millimeters for a `45 deg` trapezoid trombone bump.
const TROMBONE_MIN_FLAT_FLOOR_MM: f64 = 0.50;
/// Minimum trombone bump height in millimeters so adjacent legs stay clear of self-clearance DRC.
const TROMBONE_MIN_HEIGHT_MM: f64 = 0.32;
/// Maximum trombone bump height in millimeters per single meander bump.
const TROMBONE_MAX_HEIGHT_MM: f64 = 2.50;
/// Maximum number of trombone bump passes per trace to guarantee deterministic termination.
const MAX_TROMBONE_PASSES: usize = 8;
/// Candidate breakout standoff distances in millimeters tried from pad pairs into the coupled trunk.
const BREAKOUT_STANDOFFS_MM: [f64; 4] = [2.0, 2.6, 1.5, 3.2];
/// Minimum coupled trunk segment length in millimeters after parallel miter offsetting.
const MIN_OFFSET_SEG_MM: f64 = 0.04;

/// Result of routing a Stage 2 coupled differential pair.
#[derive(Debug, Clone)]
pub struct DiffPairRoute {
    /// Positive-leg copper segments (all on `dp.layer`, `dp.width_mm`).
    pub pos_segments: Vec<TrackSegment>,
    /// Negative-leg copper segments (all on `dp.layer`, `dp.width_mm`).
    pub neg_segments: Vec<TrackSegment>,
    /// Achieved intra-pair length skew `|len_pos - len_neg|` in millimeters.
    pub skew_mm: f64,
}

/// Computes the left unit normal `(-uy, ux)` for a unit direction `(ux, uy)`.
#[must_use]
const fn left_normal(u: (f64, f64)) -> (f64, f64) {
    (-u.1, u.0)
}

/// Offsets a simplified octilinear polyline laterally by signed `offset_mm` using exact `135 deg` miter joins.
#[must_use]
fn offset_octilinear_polyline(centerline: &[PointMm], offset_mm: f64) -> Option<Vec<PointMm>> {
    if centerline.len() < 2 {
        return None;
    }
    let mut seg_dirs: Vec<(f64, f64)> = Vec::with_capacity(centerline.len() - 1);
    for win in centerline.windows(2) {
        let dx = win[1].x - win[0].x;
        let dy = win[1].y - win[0].y;
        let len = dx.hypot(dy);
        if len <= COINCIDENT_EPS_MM {
            return None;
        }
        seg_dirs.push((dx / len, dy / len));
    }

    let mut out = Vec::with_capacity(centerline.len());
    // Start point offset perpendicularly from first segment.
    let n0 = left_normal(seg_dirs[0]);
    out.push(round_point_mm(PointMm::new(
        centerline[0].x + offset_mm * n0.0,
        centerline[0].y + offset_mm * n0.1,
    )));

    // Exact miter intersection at every interior vertex: V_i = C_i + offset * (n_{i-1} + n_i) / (1 + n_{i-1} . n_i).
    for i in 1..(centerline.len() - 1) {
        let n_prev = left_normal(seg_dirs[i - 1]);
        let n_next = left_normal(seg_dirs[i]);
        let denom = 1.0 + (n_prev.0 * n_next.0 + n_prev.1 * n_next.1);
        if denom <= 0.1 {
            return None;
        }
        let mx = (n_prev.0 + n_next.0) / denom;
        let my = (n_prev.1 + n_next.1) / denom;
        out.push(round_point_mm(PointMm::new(
            centerline[i].x + offset_mm * mx,
            centerline[i].y + offset_mm * my,
        )));
    }

    // End point offset perpendicularly from last segment.
    let n_last = left_normal(*seg_dirs.last()?);
    let last_pt = *centerline.last()?;
    out.push(round_point_mm(PointMm::new(
        last_pt.x + offset_mm * n_last.0,
        last_pt.y + offset_mm * n_last.1,
    )));

    // Verify no segment collapsed or flipped backward during inner-corner offsetting.
    for (idx, win) in out.windows(2).enumerate() {
        let dx = win[1].x - win[0].x;
        let dy = win[1].y - win[0].y;
        let len = dx.hypot(dy);
        if len < MIN_OFFSET_SEG_MM {
            return None;
        }
        let dot = (dx / len) * seg_dirs[idx].0 + (dy / len) * seg_dirs[idx].1;
        if dot < 0.99 {
            return None;
        }
    }

    Some(out)
}

/// Validates that a polyline clears all hard obstacles, maintains `>= 135 deg` corners, and clears `sibling`.
#[must_use]
#[allow(clippy::too_many_arguments)]
fn validate_leg_polyline(
    board: &BoardModel,
    net: &str,
    layer: CopperLayer,
    width_mm: f64,
    clearance_mm: f64,
    poly: &[PointMm],
    sibling_poly: Option<(&[PointMm], f64)>,
    hard_tracks: &[CommittedTrack],
    hard_vias: &[CommittedVia],
) -> bool {
    if poly.len() < 2 {
        return false;
    }
    if let Some(min_ang) = polyline_min_angle_deg(poly)
        && min_ang < 134.5
    {
        return false;
    }
    for win in poly.windows(2) {
        if win[0].distance_to(win[1]) <= COINCIDENT_EPS_MM {
            return false;
        }
        if !board.segment_clears_hard_obstacles(
            SegmentCheck {
                net,
                layer,
                start: win[0],
                end: win[1],
                width_mm,
                clearance_mm,
            },
            HardObstacles {
                tracks: hard_tracks,
                vias: hard_vias,
            },
        ) {
            return false;
        }
    }
    // Check self-intersection / sharp self-proximity among non-adjacent segments.
    for i in 0..(poly.len() - 1) {
        for j in (i + 2)..(poly.len() - 1) {
            let min_self_sep = width_mm + clearance_mm + CLEARANCE_SAFETY_EPS_MM;
            if segment_to_segment_distance_mm(poly[i], poly[i + 1], poly[j], poly[j + 1])
                < min_self_sep
            {
                return false;
            }
        }
    }
    // Check intra-pair spacing against the sibling leg (center-to-center >= width + gap).
    if let Some((sib, gap_mm)) = sibling_poly {
        let min_center_sep = width_mm + gap_mm - 0.005;
        for a in poly.windows(2) {
            for b in sib.windows(2) {
                if segment_to_segment_distance_mm(a[0], a[1], b[0], b[1]) < min_center_sep {
                    return false;
                }
            }
        }
    }
    true
}

/// Inserts a `45 deg` trapezoid trombone bump along `poly` to lengthen it toward `target_extra_mm`.
///
/// Every corner created by the bump is strictly `135.0 deg`, and the bump bulges away from
/// `sibling_poly` (if provided) while verifying clearance against all hard obstacles.
#[must_use]
#[allow(clippy::too_many_arguments)]
pub fn lengthen_polyline_with_45deg_trombone(
    board: &BoardModel,
    net: &str,
    layer: CopperLayer,
    width_mm: f64,
    clearance_mm: f64,
    poly: &[PointMm],
    target_extra_mm: f64,
    sibling_poly: Option<(&[PointMm], f64)>,
    hard_tracks: &[CommittedTrack],
    hard_vias: &[CommittedVia],
) -> Vec<PointMm> {
    let mut current = simplify_collinear_polyline(poly);
    let mut remaining = target_extra_mm;
    let extra_per_unit_height = 2.0 * (std::f64::consts::SQRT_2 - 1.0);

    for _pass in 0..MAX_TROMBONE_PASSES {
        if remaining <= 0.01 {
            break;
        }
        // Rank segments longest-first (deterministic index tie-break).
        let mut seg_order: Vec<(usize, f64)> = current
            .windows(2)
            .enumerate()
            .map(|(idx, w)| (idx, w[0].distance_to(w[1])))
            .collect();
        seg_order.sort_by(|a, b| b.1.total_cmp(&a.1).then_with(|| a.0.cmp(&b.0)));

        let mut improved = false;
        let min_flat_mm = (width_mm + clearance_mm + 0.15).max(TROMBONE_MIN_FLAT_FLOOR_MM);
        for (seg_idx, seg_len) in seg_order {
            let avail_span = seg_len - 2.0 * TROMBONE_ENDPOINT_MARGIN_MM - min_flat_mm;
            if avail_span < 2.0 * TROMBONE_MIN_HEIGHT_MM {
                continue;
            }
            let a = current[seg_idx];
            let b = current[seg_idx + 1];
            let u = ((b.x - a.x) / seg_len, (b.y - a.y) / seg_len);
            let n_left = left_normal(u);
            let n_right = (-n_left.0, -n_left.1);
            let mid = PointMm::new((a.x + b.x) * 0.5, (a.y + b.y) * 0.5);

            // Prefer bulging away from the sibling leg so intra-pair spacing never narrows.
            let normals = if let Some((sib, _)) = sibling_poly {
                let d_left = min_dist_to_polyline(
                    PointMm::new(mid.x + n_left.0 * 0.5, mid.y + n_left.1 * 0.5),
                    sib,
                );
                let d_right = min_dist_to_polyline(
                    PointMm::new(mid.x + n_right.0 * 0.5, mid.y + n_right.1 * 0.5),
                    sib,
                );
                if d_left >= d_right {
                    [n_left, n_right]
                } else {
                    [n_right, n_left]
                }
            } else {
                [n_left, n_right]
            };

            let max_h = (avail_span * 0.5).min(TROMBONE_MAX_HEIGHT_MM);
            let desired_h =
                (remaining / extra_per_unit_height).clamp(TROMBONE_MIN_HEIGHT_MM, max_h);

            // Try desired height first, then gradually back off if an obstacle sits nearby.
            let scales = [1.0, 0.75, 0.55, 0.35];
            'try_bump: for normal in normals {
                for &scale in &scales {
                    let h = desired_h * scale;
                    if h < TROMBONE_MIN_HEIGHT_MM {
                        continue;
                    }
                    let flat = min_flat_mm.min(
                        (seg_len - 2.0 * TROMBONE_ENDPOINT_MARGIN_MM - 2.0 * h).max(min_flat_mm),
                    );
                    let total_bump_span = 2.0 * h + flat;
                    if total_bump_span > seg_len - 2.0 * TROMBONE_ENDPOINT_MARGIN_MM + 1e-6 {
                        continue;
                    }
                    let offset_start = (seg_len - total_bump_span) * 0.5;
                    let p1 = round_point_mm(PointMm::new(
                        a.x + u.0 * offset_start,
                        a.y + u.1 * offset_start,
                    ));
                    let p2 = round_point_mm(PointMm::new(
                        p1.x + u.0 * h + normal.0 * h,
                        p1.y + u.1 * h + normal.1 * h,
                    ));
                    let p3 = round_point_mm(PointMm::new(p2.x + u.0 * flat, p2.y + u.1 * flat));
                    let p4 = round_point_mm(PointMm::new(
                        p3.x + u.0 * h - normal.0 * h,
                        p3.y + u.1 * h - normal.1 * h,
                    ));

                    let mut candidate = Vec::with_capacity(current.len() + 4);
                    candidate.extend_from_slice(&current[..=seg_idx]);
                    candidate.push(p1);
                    candidate.push(p2);
                    candidate.push(p3);
                    candidate.push(p4);
                    candidate.extend_from_slice(&current[(seg_idx + 1)..]);
                    let candidate = simplify_collinear_polyline(&candidate);

                    if validate_leg_polyline(
                        board,
                        net,
                        layer,
                        width_mm,
                        clearance_mm,
                        &candidate,
                        sibling_poly,
                        hard_tracks,
                        hard_vias,
                    ) {
                        let added = polyline_length_mm(&candidate) - polyline_length_mm(&current);
                        if added > 0.005 {
                            current = candidate;
                            remaining = (remaining - added).max(0.0);
                            improved = true;
                            break 'try_bump;
                        }
                    }
                }
            }
            if improved {
                break;
            }
        }
        if !improved {
            break;
        }
    }

    current
}

/// Computes minimum distance from `pt` to any segment of `poly`.
#[must_use]
fn min_dist_to_polyline(pt: PointMm, poly: &[PointMm]) -> f64 {
    poly.windows(2)
        .map(|w| owo_cad_core::units::point_to_segment_distance_mm(pt, w[0], w[1]))
        .fold(f64::INFINITY, f64::min)
}

/// Picks the best cardinal breakout direction `Dir8` (`0, 2, 4, 6`) from `from` toward `to`.
#[must_use]
fn primary_cardinal_dir(from: PointMm, to: PointMm) -> u8 {
    let dx = to.x - from.x;
    let dy = to.y - from.y;
    if dx.abs() >= dy.abs() {
        if dx >= 0.0 { 0 } else { 4 }
    } else if dy >= 0.0 {
        2
    } else {
        6
    }
}

/// Builds a clean fan-in dogleg from pad `pad_pt` to coupled trunk anchor `trunk_pt` arriving in `trunk_dir`.
#[must_use]
fn pick_aligned_dogleg(
    from: PointMm,
    to: PointMm,
    required_dir: u8,
    match_at_end: bool,
) -> Option<Vec<PointMm>> {
    for leg in octilinear_doglegs(from, to) {
        if leg.len() < 2 {
            continue;
        }
        let seg_dir = if match_at_end {
            octilinear_dir(leg[leg.len() - 2], leg[leg.len() - 1])
        } else {
            octilinear_dir(leg[0], leg[1])
        };
        if seg_dir == Some(required_dir) {
            return Some(leg);
        }
    }
    None
}

/// Routes a Stage 2 coupled differential pair with `0.24/0.15 mm`-class geometry and `45 deg` trombone tuning.
pub fn route_diff_pair(
    board: &BoardModel,
    dp: &DiffPairSpec,
    clearance_mm: f64,
    via_size_mm: f64,
    via_drill_mm: f64,
    hard_tracks: &[CommittedTrack],
    hard_vias: &[CommittedVia],
) -> RouteResult<DiffPairRoute> {
    let pos_pads = board.pads_for_net(&dp.pos_net);
    let neg_pads = board.pads_for_net(&dp.neg_net);
    if pos_pads.len() != 2 || neg_pads.len() != 2 {
        return Err(RouteError::Unroutable {
            net: dp.name.clone(),
            stage: RoutingStage::Stage2,
            reason: format!(
                "differential pair `{}` requires exactly 2 pads per net (got {} pos, {} neg)",
                dp.name,
                pos_pads.len(),
                neg_pads.len()
            ),
        });
    }

    // Pair endpoints deterministically so (p0, n0) are at one end and (p1, n1) at the other.
    let p0 = pos_pads[0].center;
    let p1 = pos_pads[1].center;
    let (n0, n1) = if p0.distance_to(neg_pads[0].center) + p1.distance_to(neg_pads[1].center)
        <= p0.distance_to(neg_pads[1].center) + p1.distance_to(neg_pads[0].center)
    {
        (neg_pads[0].center, neg_pads[1].center)
    } else {
        (neg_pads[1].center, neg_pads[0].center)
    };

    let coupled = try_coupled_centerline_route(
        board,
        dp,
        p0,
        p1,
        n0,
        n1,
        clearance_mm,
        via_size_mm,
        via_drill_mm,
        hard_tracks,
        hard_vias,
    );

    let (mut poly_p, mut poly_n) = match coupled {
        Some(pair) => pair,
        None => route_sequential_pair_fallback(
            board,
            dp,
            p0,
            p1,
            n0,
            n1,
            clearance_mm,
            via_size_mm,
            via_drill_mm,
            hard_tracks,
            hard_vias,
        )?,
    };

    // Apply 45-degree octilinear trombone skew matching if intra-pair skew exceeds max_skew_mm.
    let mut len_p = polyline_length_mm(&poly_p);
    let mut len_n = polyline_length_mm(&poly_n);
    let mut skew = (len_p - len_n).abs();

    if skew > dp.max_skew_mm {
        if len_p < len_n {
            poly_p = lengthen_polyline_with_45deg_trombone(
                board,
                &dp.pos_net,
                dp.layer,
                dp.width_mm,
                clearance_mm,
                &poly_p,
                skew,
                Some((&poly_n, dp.gap_mm)),
                hard_tracks,
                hard_vias,
            );
        } else {
            poly_n = lengthen_polyline_with_45deg_trombone(
                board,
                &dp.neg_net,
                dp.layer,
                dp.width_mm,
                clearance_mm,
                &poly_n,
                skew,
                Some((&poly_p, dp.gap_mm)),
                hard_tracks,
                hard_vias,
            );
        }
        len_p = polyline_length_mm(&poly_p);
        len_n = polyline_length_mm(&poly_n);
        skew = (len_p - len_n).abs();
    }

    if skew > dp.max_skew_mm + 1e-6 {
        return Err(RouteError::DiffPairSkewExceeded {
            pair_name: dp.name.clone(),
            actual_skew_mm: skew,
            max_skew_mm: dp.max_skew_mm,
        });
    }

    let pos_segments = polyline_to_segments(&poly_p, dp.width_mm, dp.layer, &dp.pos_net);
    let neg_segments = polyline_to_segments(&poly_n, dp.width_mm, dp.layer, &dp.neg_net);
    Ok(DiffPairRoute {
        pos_segments,
        neg_segments,
        skew_mm: skew,
    })
}

/// Attempts coupled centerline routing with exact parallel `135 deg` miter offset legs.
#[allow(clippy::too_many_arguments)]
fn try_coupled_centerline_route(
    board: &BoardModel,
    dp: &DiffPairSpec,
    p0: PointMm,
    p1: PointMm,
    n0: PointMm,
    n1: PointMm,
    clearance_mm: f64,
    via_size_mm: f64,
    via_drill_mm: f64,
    hard_tracks: &[CommittedTrack],
    hard_vias: &[CommittedVia],
) -> Option<(Vec<PointMm>, Vec<PointMm>)> {
    let half_offset = (dp.width_mm + dp.gap_mm) * 0.5;
    let m0 = PointMm::new((p0.x + n0.x) * 0.5, (p0.y + n0.y) * 0.5);
    let m1 = PointMm::new((p1.x + n1.x) * 0.5, (p1.y + n1.y) * 0.5);
    let d0 = primary_cardinal_dir(m0, m1);
    let d1 = d0; // Trunk enters and exits in the same primary cardinal direction for clean breakouts.
    let u0 = DIR8_UNIT[usize::from(d0)];
    let n_left = left_normal(u0);

    // Choose consistent side polarity so P and N never swap/cross along the trunk.
    let dot_start = (p0.x - n0.x) * n_left.0 + (p0.y - n0.y) * n_left.1;
    let dot_end = (p1.x - n1.x) * n_left.0 + (p1.y - n1.y) * n_left.1;
    if dot_start * dot_end < -1e-6 {
        // Opposite pad polarity requires sequential routing instead of direct uncrossed coupled trunk.
        return None;
    }
    let pos_sign = if dot_start >= 0.0 { 1.0 } else { -1.0 };

    let allowed = [dp.layer];
    let effective_width = 2.0 * dp.width_mm + dp.gap_mm;

    for &standoff in &BREAKOUT_STANDOFFS_MM {
        let t0 = round_point_mm(PointMm::new(m0.x + u0.0 * standoff, m0.y + u0.1 * standoff));
        let t1 = round_point_mm(PointMm::new(m1.x - u0.0 * standoff, m1.y - u0.1 * standoff));
        if t0.distance_to(t1) < 1.0 {
            continue;
        }

        let t0_p = round_point_mm(PointMm::new(
            t0.x + pos_sign * half_offset * n_left.0,
            t0.y + pos_sign * half_offset * n_left.1,
        ));
        let t0_n = round_point_mm(PointMm::new(
            t0.x - pos_sign * half_offset * n_left.0,
            t0.y - pos_sign * half_offset * n_left.1,
        ));
        let t1_p = round_point_mm(PointMm::new(
            t1.x + pos_sign * half_offset * n_left.0,
            t1.y + pos_sign * half_offset * n_left.1,
        ));
        let t1_n = round_point_mm(PointMm::new(
            t1.x - pos_sign * half_offset * n_left.0,
            t1.y - pos_sign * half_offset * n_left.1,
        ));

        let Some(fan_in_p) = pick_aligned_dogleg(p0, t0_p, d0, true) else {
            continue;
        };
        let Some(fan_in_n) = pick_aligned_dogleg(n0, t0_n, d0, true) else {
            continue;
        };
        let Some(fan_out_p) = pick_aligned_dogleg(t1_p, p1, d1, false) else {
            continue;
        };
        let Some(fan_out_n) = pick_aligned_dogleg(t1_n, n1, d1, false) else {
            continue;
        };

        // Route the coupled trunk centerline with inflated effective width.
        let req = AStarRequest {
            net: &dp.pos_net,
            width_mm: effective_width,
            clearance_mm,
            via_size_mm,
            via_drill_mm,
            allowed_layers: &allowed,
            start: t0,
            start_layers: &allowed,
            start_forced_dir: Some(d0),
            goal: t1,
            goal_layers: &allowed,
            goal_forced_dir: Some(d1),
            start_incident_neighbors: BTreeMap::new(),
            goal_incident_neighbors: BTreeMap::new(),
            same_net_tracks: &[],
        };
        let Some(center_path) = octilinear_astar(board, &req, hard_tracks, hard_vias, None) else {
            continue;
        };
        if center_path.segments.is_empty() || !center_path.vias.is_empty() {
            continue;
        }

        let mut centerline = Vec::with_capacity(center_path.segments.len() + 1);
        centerline.push(center_path.segments[0].start);
        for seg in &center_path.segments {
            centerline.push(seg.end);
        }
        let centerline = simplify_collinear_polyline(&centerline);

        let Some(trunk_p) = offset_octilinear_polyline(&centerline, pos_sign * half_offset) else {
            continue;
        };
        let Some(trunk_n) = offset_octilinear_polyline(&centerline, -pos_sign * half_offset) else {
            continue;
        };

        let mut full_p = fan_in_p;
        full_p.extend_from_slice(&trunk_p[1..]);
        full_p.extend_from_slice(&fan_out_p[1..]);
        let full_p = simplify_collinear_polyline(&full_p);

        let mut full_n = fan_in_n;
        full_n.extend_from_slice(&trunk_n[1..]);
        full_n.extend_from_slice(&fan_out_n[1..]);
        let full_n = simplify_collinear_polyline(&full_n);

        if validate_leg_polyline(
            board,
            &dp.pos_net,
            dp.layer,
            dp.width_mm,
            clearance_mm,
            &full_p,
            Some((&full_n, dp.gap_mm)),
            hard_tracks,
            hard_vias,
        ) && validate_leg_polyline(
            board,
            &dp.neg_net,
            dp.layer,
            dp.width_mm,
            clearance_mm,
            &full_n,
            Some((&full_p, dp.gap_mm)),
            hard_tracks,
            hard_vias,
        ) {
            return Some((full_p, full_n));
        }
    }

    None
}

/// Fallback when pads have inverted polarity or cramped geometry: routes P then N sequentially on `dp.layer`.
#[allow(clippy::too_many_arguments)]
fn route_sequential_pair_fallback(
    board: &BoardModel,
    dp: &DiffPairSpec,
    p0: PointMm,
    p1: PointMm,
    n0: PointMm,
    n1: PointMm,
    clearance_mm: f64,
    via_size_mm: f64,
    via_drill_mm: f64,
    hard_tracks: &[CommittedTrack],
    hard_vias: &[CommittedVia],
) -> RouteResult<(Vec<PointMm>, Vec<PointMm>)> {
    let allowed = [dp.layer];
    let req_p = AStarRequest {
        net: &dp.pos_net,
        width_mm: dp.width_mm,
        clearance_mm,
        via_size_mm,
        via_drill_mm,
        allowed_layers: &allowed,
        start: p0,
        start_layers: &allowed,
        start_forced_dir: None,
        goal: p1,
        goal_layers: &allowed,
        goal_forced_dir: None,
        start_incident_neighbors: BTreeMap::new(),
        goal_incident_neighbors: BTreeMap::new(),
        same_net_tracks: &[],
    };
    let path_p =
        octilinear_astar(board, &req_p, hard_tracks, hard_vias, None).ok_or_else(|| {
            RouteError::Unroutable {
                net: dp.pos_net.clone(),
                stage: RoutingStage::Stage2,
                reason: format!(
                    "diff pair `{}` positive leg unroutable on {:?}",
                    dp.name, dp.layer
                ),
            }
        })?;

    let mut tracks_with_p = hard_tracks.to_vec();
    for seg in &path_p.segments {
        tracks_with_p.push(CommittedTrack::new(
            seg.clone(),
            dp.gap_mm.max(clearance_mm),
        ));
    }

    let req_n = AStarRequest {
        net: &dp.neg_net,
        width_mm: dp.width_mm,
        clearance_mm: dp.gap_mm.max(clearance_mm),
        via_size_mm,
        via_drill_mm,
        allowed_layers: &allowed,
        start: n0,
        start_layers: &allowed,
        start_forced_dir: None,
        goal: n1,
        goal_layers: &allowed,
        goal_forced_dir: None,
        start_incident_neighbors: BTreeMap::new(),
        goal_incident_neighbors: BTreeMap::new(),
        same_net_tracks: &[],
    };
    let path_n =
        octilinear_astar(board, &req_n, &tracks_with_p, hard_vias, None).ok_or_else(|| {
            RouteError::Unroutable {
                net: dp.neg_net.clone(),
                stage: RoutingStage::Stage2,
                reason: format!(
                    "diff pair `{}` negative leg unroutable on {:?}",
                    dp.name, dp.layer
                ),
            }
        })?;

    let poly_p = segments_to_polyline(&path_p.segments);
    let poly_n = segments_to_polyline(&path_n.segments);
    Ok((poly_p, poly_n))
}

/// Reconstructs an ordered point polyline from sequential same-layer track segments.
#[must_use]
pub fn segments_to_polyline(segments: &[TrackSegment]) -> Vec<PointMm> {
    if segments.is_empty() {
        return Vec::new();
    }
    let mut pts = Vec::with_capacity(segments.len() + 1);
    pts.push(segments[0].start);
    for seg in segments {
        pts.push(seg.end);
    }
    simplify_collinear_polyline(&pts)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parallel_miter_offset_preserves_135_degree_corners_and_exact_spacing() {
        let center = vec![
            PointMm::new(10.0, 10.0),
            PointMm::new(15.0, 10.0),
            PointMm::new(18.0, 13.0),
            PointMm::new(25.0, 13.0),
        ];
        let half_offset = (0.24 + 0.15) * 0.5;
        let pos = offset_octilinear_polyline(&center, half_offset);
        let neg = offset_octilinear_polyline(&center, -half_offset);
        assert!(pos.is_some() && neg.is_some());
        if let (Some(p), Some(n)) = (pos, neg) {
            assert!(polyline_min_angle_deg(&p).is_some_and(|a| (a - 135.0).abs() <= 1e-2));
            assert!(polyline_min_angle_deg(&n).is_some_and(|a| (a - 135.0).abs() <= 1e-2));
            let sep = segment_to_segment_distance_mm(p[1], p[2], n[1], n[2]);
            assert!(
                (sep - 0.39).abs() <= 1e-3,
                "expected 0.39 mm pitch, got {sep}"
            );
        }
    }
}

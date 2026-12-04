//! Declarative `layout.toml` schema and fail-closed validation (`PROG-064`, `PROG-075`).

use std::collections::{BTreeMap, BTreeSet};

use owo_cad_core::ir::{BoardFinish, CopperLayer, PadDef, PadKind, PadShape};
use owo_cad_core::units::{PointMm, RectMm, point_in_polygon, polygons_overlap};
use serde::{Deserialize, Deserializer, Serialize, Serializer};

use crate::error::{RouteError, RouteResult};
use crate::geom::{
    courtyard_world_polygon, pad_occupies_copper_layer, pad_world_polygon,
    point_to_polygon_boundary_distance_mm, rounded_rect_polygon, transform_pcb_point,
};

/// Minimum PCBWay copper track width in millimeters (`ADR-0011`).
pub const PCBWAY_MIN_TRACK_WIDTH_MM: f64 = 0.10;
/// Minimum PCBWay copper-to-copper clearance in millimeters (`ADR-0011`).
pub const PCBWAY_MIN_CLEARANCE_MM: f64 = 0.10;
/// Minimum PCBWay plated drill diameter in millimeters (`ADR-0011`).
pub const PCBWAY_MIN_DRILL_MM: f64 = 0.30;
/// Minimum PCBWay copper-to-board-edge clearance in millimeters (`ADR-0011`).
pub const PCBWAY_MIN_EDGE_CLEARANCE_MM: f64 = 0.30;
/// Minimum PCBWay via/pad annular ring width in millimeters (`ADR-0011`).
pub const PCBWAY_MIN_ANNULAR_RING_MM: f64 = 0.10;
/// Minimum configurable routing grid pitch in millimeters.
pub const MIN_GRID_PITCH_MM: f64 = 0.05;
/// Maximum configurable routing grid pitch in millimeters.
pub const MAX_GRID_PITCH_MM: f64 = 1.00;
/// Default octilinear routing grid pitch in millimeters (`0.20 mm`).
pub const DEFAULT_GRID_PITCH_MM: f64 = 0.20;
/// Default PathFinder negotiated-congestion rip-up iteration ceiling.
pub const DEFAULT_MAX_PATHFINDER_ITERATIONS: u32 = 40;
/// Numerical epsilon in millimeters when checking DFM minimum boundaries (`PROG-020`).
const DFM_TOL_MM: f64 = 1e-6;

/// Strict 3-stage PCB routing order (`AGENTS.md` Rule 4).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum RoutingStage {
    /// Stage 1: `In1.Cu` `GND` plane, `In2.Cu` power zones, decoupling, and return vias (frozen).
    Stage1 = 1,
    /// Stage 2: High-speed differential pairs, crystals, QSPI/I2S buses, switching loops (frozen).
    Stage2 = 2,
    /// Stage 3: Remaining low-speed IOs routed with PathFinder rip-up and reroute.
    Stage3 = 3,
}

impl RoutingStage {
    /// Converts a stage integer (`1`, `2`, or `3`) to a [`RoutingStage`].
    #[must_use]
    pub const fn from_u8(value: u8) -> Option<Self> {
        match value {
            1 => Some(Self::Stage1),
            2 => Some(Self::Stage2),
            3 => Some(Self::Stage3),
            _ => None,
        }
    }

    /// Returns the numeric stage identifier (`1`, `2`, or `3`).
    #[must_use]
    pub const fn as_u8(self) -> u8 {
        self as u8
    }
}

impl Serialize for RoutingStage {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        serializer.serialize_u8(self.as_u8())
    }
}

impl<'de> Deserialize<'de> for RoutingStage {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: Deserializer<'de>,
    {
        let raw = u8::deserialize(deserializer)?;
        Self::from_u8(raw).ok_or_else(|| {
            serde::de::Error::custom(format!("invalid routing stage {raw}: expected 1, 2, or 3"))
        })
    }
}

/// Default `true` serde helper.
const fn default_true() -> bool {
    true
}

/// Default revision string (`"V1"`).
fn default_revision() -> String {
    "V1".to_owned()
}

/// Default company/license string (`"OwO Workshop (CERN-OHL-P-2.0)"`).
fn default_company() -> String {
    "OwO Workshop (CERN-OHL-P-2.0)".to_owned()
}

/// Default ground net name (`"GND"`).
fn default_ground_net() -> String {
    "GND".to_owned()
}

/// Default PCBWay edge clearance (`0.30 mm`).
const fn default_edge_clearance_mm() -> f64 {
    PCBWAY_MIN_EDGE_CLEARANCE_MM
}

/// Default octilinear grid pitch (`0.20 mm`).
const fn default_grid_pitch_mm() -> f64 {
    DEFAULT_GRID_PITCH_MM
}

/// Default PathFinder iteration ceiling (`40`).
const fn default_max_iterations() -> u32 {
    DEFAULT_MAX_PATHFINDER_ITERATIONS
}

/// Default Black & Gold solder mask color (`"Black"`).
fn default_mask_color() -> String {
    "Black".to_owned()
}

/// Default Black & Gold silkscreen color (`"White"`).
fn default_silk_color() -> String {
    "White".to_owned()
}

/// Default Black & Gold surface finish (`"ENIG"`).
fn default_copper_finish() -> String {
    "ENIG".to_owned()
}

/// Default 4-layer board thickness (`1.6 mm`).
const fn default_thickness_mm() -> f64 {
    1.6
}

/// Default copper layer count (`4`).
const fn default_layer_count() -> u8 {
    4
}

/// Default via outer diameter (`0.60 mm` for `0.30 mm` drill -> `0.15 mm` annular ring).
const fn default_via_size_mm() -> f64 {
    0.60
}

/// Default via drill diameter (`0.30 mm`).
const fn default_via_drill_mm() -> f64 {
    PCBWAY_MIN_DRILL_MM
}

/// Default signal routing layers (`F.Cu` and `B.Cu`; `In1.Cu` is strictly excluded).
fn default_signal_layers() -> Vec<CopperLayer> {
    vec![CopperLayer::FrontCu, CopperLayer::BackCu]
}

/// Default USB 2.0 `90 Ohm` differential pair width (`0.24 mm`).
const fn default_diff_width_mm() -> f64 {
    0.24
}

/// Default USB 2.0 `90 Ohm` differential pair gap (`0.15 mm`).
const fn default_diff_gap_mm() -> f64 {
    0.15
}

/// Default maximum intra-pair skew (`0.50 mm`).
const fn default_diff_max_skew_mm() -> f64 {
    0.50
}

/// Default front copper layer.
const fn default_front_cu() -> CopperLayer {
    CopperLayer::FrontCu
}

/// Default inner power layer (`In2.Cu`).
const fn default_in2_cu() -> CopperLayer {
    CopperLayer::Inner2Cu
}

/// Default Stage 3 routing priority.
const fn default_stage_3() -> RoutingStage {
    RoutingStage::Stage3
}

/// Default Stage 2 routing priority for buses.
const fn default_stage_2() -> RoutingStage {
    RoutingStage::Stage2
}

/// Default zone clearance (`0.20 mm`).
const fn default_zone_clearance_mm() -> f64 {
    0.20
}

/// Default zone minimum copper thickness (`0.15 mm`).
const fn default_zone_min_thickness_mm() -> f64 {
    0.15
}

/// Default pad technology (`PadKind::Smd`).
const fn default_pad_kind() -> PadKind {
    PadKind::Smd
}

/// Default pad shape (`PadShape::RoundRect`).
const fn default_pad_shape() -> PadShape {
    PadShape::RoundRect
}

/// Top-level board geometry, finish, grid pitch, and DFM parameters.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BoardSpec {
    /// KiCad project name.
    pub project_name: String,
    /// Hardware revision string.
    #[serde(default = "default_revision")]
    pub revision: String,
    /// Organization / license string for title blocks.
    #[serde(default = "default_company")]
    pub company: String,
    /// Board width in millimeters along `+X`.
    pub width_mm: f64,
    /// Board height in millimeters along `+Y`.
    pub height_mm: f64,
    /// Optional corner radius in millimeters (`0.0` for sharp rectangle).
    #[serde(default)]
    pub corner_radius_mm: f64,
    /// Optional explicit closed board outline polygon overriding `width_mm x height_mm`.
    #[serde(default)]
    pub outline: Option<Vec<PointMm>>,
    /// Copper-to-board-edge clearance in millimeters (must be `>= 0.30`).
    #[serde(default = "default_edge_clearance_mm")]
    pub edge_clearance_mm: f64,
    /// Octilinear routing grid pitch in millimeters (`0.05..=1.0`, default `0.20`).
    #[serde(default = "default_grid_pitch_mm")]
    pub grid_pitch_mm: f64,
    /// Bounded iteration cap for Stage 3 PathFinder rip-up and reroute.
    #[serde(default = "default_max_iterations")]
    pub max_pathfinder_iterations: u32,
    /// Solder mask color (default `"Black"`).
    #[serde(default = "default_mask_color")]
    pub solder_mask_color: String,
    /// Silkscreen color (default `"White"`).
    #[serde(default = "default_silk_color")]
    pub silkscreen_color: String,
    /// Copper surface finish (default `"ENIG"`).
    #[serde(default = "default_copper_finish")]
    pub copper_finish: String,
    /// Board thickness in millimeters (default `1.6`).
    #[serde(default = "default_thickness_mm")]
    pub thickness_mm: f64,
    /// Copper layer count (must be `4` for OwO 4-layer stackup).
    #[serde(default = "default_layer_count")]
    pub layer_count: u8,
}

impl BoardSpec {
    /// Returns the `BoardFinish` derived from this board specification.
    #[must_use]
    pub fn board_finish(&self) -> BoardFinish {
        BoardFinish {
            solder_mask_color: self.solder_mask_color.clone(),
            silkscreen_color: self.silkscreen_color.clone(),
            copper_finish: self.copper_finish.clone(),
            thickness_mm: self.thickness_mm,
            layer_count: self.layer_count,
        }
    }

    /// Returns the closed `Edge.Cuts` polygon vertices in millimeters.
    #[must_use]
    pub fn outline_polygon(&self) -> Vec<PointMm> {
        if let Some(poly) = &self.outline {
            return poly.clone();
        }
        rounded_rect_polygon(self.width_mm, self.height_mm, self.corner_radius_mm)
    }
}

/// Declared inner-layer power pour zone (typically on `In2.Cu`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct PowerZoneSpec {
    /// Human-readable zone name.
    pub name: String,
    /// Electrical net assigned to this pour.
    pub net: String,
    /// Copper layer (default `In2.Cu`; `In1.Cu` is only valid for `ground_net`).
    #[serde(default = "default_in2_cu")]
    pub layer: CopperLayer,
    /// Fill priority (higher fills first).
    #[serde(default)]
    pub priority: u32,
    /// Copper clearance to other nets in millimeters (`>= 0.10`).
    #[serde(default = "default_zone_clearance_mm")]
    pub clearance_mm: f64,
    /// Minimum copper pour width in millimeters (`>= 0.10`).
    #[serde(default = "default_zone_min_thickness_mm")]
    pub min_thickness_mm: f64,
    /// Optional axis-aligned bounding rectangle of the zone.
    #[serde(default)]
    pub rect: Option<RectMm>,
    /// Optional explicit polygon vertices of the zone.
    #[serde(default)]
    pub polygon: Option<Vec<PointMm>>,
}

impl PowerZoneSpec {
    /// Returns the resolved polygon vertices for this power zone, if configured.
    #[must_use]
    pub fn resolved_polygon(&self) -> Option<Vec<PointMm>> {
        if let Some(poly) = &self.polygon {
            Some(poly.clone())
        } else {
            self.rect.map(RectMm::to_polygon)
        }
    }
}

/// Four-layer stackup and plane pour configuration.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct StackupSpec {
    /// Reference ground net assigned to the unbroken `In1.Cu` (`L2`) plane (default `"GND"`).
    #[serde(default = "default_ground_net")]
    pub ground_net: String,
    /// Whether to emit a low-priority `In2.Cu` ground fill outside declared power zones.
    #[serde(default = "default_true")]
    pub in2_ground_fill: bool,
    /// Declared power zones on `In2.Cu` (Stage 1 locked).
    #[serde(default)]
    pub power_zones: Vec<PowerZoneSpec>,
}

impl Default for StackupSpec {
    fn default() -> Self {
        Self {
            ground_net: default_ground_net(),
            in2_ground_fill: true,
            power_zones: Vec::new(),
        }
    }
}

/// Rule-area keepout specification (all-layer RF keepout or per-layer mechanical keepout).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct KeepoutSpec {
    /// Keepout zone name (referenced by `.kicad_dru` and `DesignIr`).
    pub name: String,
    /// Copper layers restricted by this keepout; empty means all 4 copper layers.
    #[serde(default)]
    pub layers: Vec<CopperLayer>,
    /// Optional axis-aligned rectangle defining the keepout area.
    #[serde(default)]
    pub rect: Option<RectMm>,
    /// Optional polygon vertices defining the keepout area.
    #[serde(default)]
    pub polygon: Option<Vec<PointMm>>,
    /// Disallow copper tracks inside the keepout (default `true`).
    #[serde(default = "default_true")]
    pub disallow_tracks: bool,
    /// Disallow copper vias inside the keepout (default `true`).
    #[serde(default = "default_true")]
    pub disallow_vias: bool,
    /// Disallow copper pads inside the keepout (default `true`).
    #[serde(default = "default_true")]
    pub disallow_pads: bool,
    /// Disallow copper pours inside the keepout (default `true`).
    #[serde(default = "default_true")]
    pub disallow_copperpour: bool,
    /// Disallow footprints inside the keepout (default `true`).
    #[serde(default = "default_true")]
    pub disallow_footprints: bool,
}

impl KeepoutSpec {
    /// Returns the effective set of copper layers covered by this keepout.
    #[must_use]
    pub fn effective_layers(&self) -> BTreeSet<CopperLayer> {
        if self.layers.is_empty() {
            CopperLayer::all_four().into_iter().collect()
        } else {
            self.layers.iter().copied().collect()
        }
    }

    /// Returns the resolved keepout polygon vertices if valid.
    #[must_use]
    pub fn resolved_polygon(&self) -> Option<Vec<PointMm>> {
        if let Some(poly) = &self.polygon {
            Some(poly.clone())
        } else {
            self.rect.map(RectMm::to_polygon)
        }
    }
}

/// Electrical net-class geometry and stage rules.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct NetClassSpec {
    /// Net-class identifier (for example `"DEFAULT"`, `"POWER"`, `"USB2_90OHM_DIFF"`).
    pub name: String,
    /// Trace width in millimeters (`>= 0.10`).
    pub width_mm: f64,
    /// Minimum copper-to-copper clearance in millimeters (`>= 0.10`).
    pub clearance_mm: f64,
    /// Via outer pad diameter in millimeters (`>= via_drill_mm + 0.20`).
    #[serde(default = "default_via_size_mm")]
    pub via_size_mm: f64,
    /// Via drill hole diameter in millimeters (`>= 0.30`).
    #[serde(default = "default_via_drill_mm")]
    pub via_drill_mm: f64,
    /// Assigned routing stage (`1`, `2`, or `3`).
    #[serde(default = "default_stage_3")]
    pub stage: RoutingStage,
    /// Permitted copper routing layers (must NOT include `In1.Cu` for signal classes).
    #[serde(default = "default_signal_layers")]
    pub allowed_layers: Vec<CopperLayer>,
}

/// Coupled differential-pair routing constraint (Stage 2 locked).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct DiffPairSpec {
    /// Differential pair identifier (for example `"USB2_HOST_DIFF"`).
    pub name: String,
    /// Positive signal net name.
    pub pos_net: String,
    /// Negative signal net name.
    pub neg_net: String,
    /// Trace width per leg in millimeters (default `0.24`).
    #[serde(default = "default_diff_width_mm")]
    pub width_mm: f64,
    /// Edge-to-edge intra-pair gap in millimeters (default `0.15`).
    #[serde(default = "default_diff_gap_mm")]
    pub gap_mm: f64,
    /// Maximum permitted intra-pair length skew in millimeters (default `0.50`).
    #[serde(default = "default_diff_max_skew_mm")]
    pub max_skew_mm: f64,
    /// Copper layer for the coupled differential trunk (default `F.Cu`, never `In1.Cu`).
    #[serde(default = "default_front_cu")]
    pub layer: CopperLayer,
    /// Optional KiCad net-class name applied to both pair nets.
    #[serde(default)]
    pub net_class: Option<String>,
}

/// Parallel bus group routing constraint (such as `DISPLAY_QSPI_*` or `AUDIO_I2S_*`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BusGroupSpec {
    /// Bus group identifier.
    pub name: String,
    /// Ordered member net names belonging to this bus.
    pub nets: Vec<String>,
    /// Optional maximum intra-bus skew in millimeters.
    #[serde(default)]
    pub max_skew_mm: Option<f64>,
    /// Routing stage for the bus (default `Stage2`).
    #[serde(default = "default_stage_2")]
    pub stage: RoutingStage,
}

/// Electrical net declaration binding a net name to its net class and stage.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct NetSpec {
    /// Verbose plain-English net name (`RULE-029`).
    pub name: String,
    /// Net class name referencing `net_classes`.
    pub net_class: String,
    /// True if this net is a power or ground rail.
    #[serde(default)]
    pub is_power: bool,
    /// Optional stage override taking precedence over the net class stage.
    #[serde(default)]
    pub stage: Option<RoutingStage>,
}

/// Pad specification inside a placed component.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ComponentPadSpec {
    /// Pad number matching schematic symbol pin number.
    pub number: String,
    /// Pad center offset relative to the component origin in millimeters.
    pub at: PointMm,
    /// Pad width in millimeters.
    pub size_x_mm: f64,
    /// Pad height in millimeters.
    pub size_y_mm: f64,
    /// Pad technology (`smd`, `thru_hole`, `np_thru_hole`).
    #[serde(default = "default_pad_kind")]
    pub kind: PadKind,
    /// Pad geometry shape.
    #[serde(default = "default_pad_shape")]
    pub shape: PadShape,
    /// Optional pad local rotation in degrees.
    #[serde(default)]
    pub angle_deg: f64,
    /// Optional drill diameter in millimeters (`>= 0.30` for through-hole pads).
    #[serde(default)]
    pub drill_mm: Option<f64>,
    /// Optional connected electrical net name.
    #[serde(default)]
    pub net: Option<String>,
    /// Optional explicit KiCad layer strings; inferred from `kind` when omitted.
    #[serde(default)]
    pub layers: Option<Vec<String>>,
}

impl ComponentPadSpec {
    /// Returns the resolved KiCad layer list for this pad.
    #[must_use]
    pub fn resolved_layers(&self) -> Vec<String> {
        if let Some(layers) = &self.layers {
            return layers.clone();
        }
        match self.kind {
            PadKind::Smd => vec!["F.Cu".to_owned(), "F.Mask".to_owned(), "F.Paste".to_owned()],
            PadKind::ThruHole => vec!["*.Cu".to_owned(), "*.Mask".to_owned()],
            PadKind::NpThruHole => vec!["*.Cu".to_owned(), "*.Mask".to_owned()],
        }
    }

    /// Converts this pad spec into an `owo-cad-core` [`PadDef`].
    #[must_use]
    pub fn to_pad_def(&self) -> PadDef {
        PadDef {
            number: self.number.clone(),
            kind: self.kind,
            shape: self.shape,
            at: self.at,
            angle_deg: self.angle_deg,
            size_x_mm: self.size_x_mm,
            size_y_mm: self.size_y_mm,
            drill_mm: self.drill_mm,
            layers: self.resolved_layers(),
        }
    }
}

/// Placed component specification in `layout.toml`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ComponentSpec {
    /// Reference designator (for example `"U1"`, `"C1"`, `"R1"`).
    pub refdes: String,
    /// Component value string (for example `"100nF"`, `"10k"`).
    pub value: String,
    /// Optional schematic symbol name (defaults to `footprint_name`).
    #[serde(default)]
    pub symbol_name: Option<String>,
    /// Footprint name in `OwO-Custom-Parts`.
    pub footprint_name: String,
    /// Optional manufacturer part number.
    #[serde(default)]
    pub mpn: Option<String>,
    /// Optional manufacturer name.
    #[serde(default)]
    pub manufacturer: Option<String>,
    /// World-space placement coordinate in millimeters.
    pub at: PointMm,
    /// Footprint rotation in degrees (CCW in KiCad board space).
    #[serde(default)]
    pub angle_deg: f64,
    /// Mounting face (`FrontCu` or `BackCu`).
    #[serde(default = "default_front_cu")]
    pub layer: CopperLayer,
    /// Whether placement is locked against automated moves (default `true`).
    #[serde(default = "default_true")]
    pub locked: bool,
    /// Local courtyard bounding rectangle relative to component origin.
    pub courtyard: RectMm,
    /// Pads belonging to this component instance.
    pub pads: Vec<ComponentPadSpec>,
}

impl ComponentSpec {
    /// Returns the board-space courtyard polygon for this component.
    #[must_use]
    pub fn world_courtyard(&self) -> Vec<PointMm> {
        let on_back = self.layer == CopperLayer::BackCu;
        courtyard_world_polygon(self.at, self.angle_deg, on_back, self.courtyard)
    }

    /// Returns the board-space center coordinate for `pad`.
    #[must_use]
    pub fn world_pad_center(&self, pad: &ComponentPadSpec) -> PointMm {
        let on_back = self.layer == CopperLayer::BackCu;
        transform_pcb_point(self.at, self.angle_deg, on_back, pad.at)
    }

    /// Returns the board-space copper polygon for `pad`.
    #[must_use]
    pub fn world_pad_polygon(&self, pad: &ComponentPadSpec) -> Vec<PointMm> {
        let on_back = self.layer == CopperLayer::BackCu;
        let def = pad.to_pad_def();
        pad_world_polygon(self.at, self.angle_deg, on_back, &def)
    }
}

/// Root declarative `layout.toml` schema.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LayoutSpec {
    /// Board outline, stackup finish, grid pitch, and DFM settings.
    pub board: BoardSpec,
    /// Four-layer plane configuration (`In1.Cu` `GND` + `In2.Cu` power zones).
    #[serde(default)]
    pub stackup: StackupSpec,
    /// Rule-area keepout zones.
    #[serde(default)]
    pub keepouts: Vec<KeepoutSpec>,
    /// Net class definitions.
    #[serde(default)]
    pub net_classes: Vec<NetClassSpec>,
    /// Electrical net declarations.
    #[serde(default)]
    pub nets: Vec<NetSpec>,
    /// Coupled differential pairs (Stage 2).
    #[serde(default)]
    pub diff_pairs: Vec<DiffPairSpec>,
    /// Parallel bus groups.
    #[serde(default)]
    pub buses: Vec<BusGroupSpec>,
    /// Placed PCB components and pads.
    #[serde(default)]
    pub components: Vec<ComponentSpec>,
}

/// Returns `true` when `v` is finite and strictly greater than zero.
fn is_positive_finite(v: f64) -> bool {
    v.is_finite() && v > 0.0
}

impl LayoutSpec {
    /// Parses a `LayoutSpec` from TOML text and runs fail-closed validation.
    pub fn from_toml_str(toml_text: &str) -> RouteResult<Self> {
        let spec: Self = toml::from_str(toml_text).map_err(|source| RouteError::TomlParse {
            message: source.to_string(),
            source,
        })?;
        spec.validate()?;
        Ok(spec)
    }

    /// Validates all DFM, courtyard, bounds, keepout, stackup, and net-class invariants (`PROG-064`).
    pub fn validate(&self) -> RouteResult<()> {
        self.validate_board()?;
        let class_map = self.validate_net_classes()?;
        let net_map = self.validate_nets(&class_map)?;
        let keepout_polys = self.validate_keepouts()?;
        self.validate_stackup()?;
        self.validate_components(&net_map, &keepout_polys)?;
        self.validate_diff_pairs(&net_map)?;
        self.validate_buses(&net_map)?;
        Ok(())
    }

    /// Validates `[board]` dimensions, corner radius, DFM edge clearance, grid pitch, and 4-layer stackup.
    fn validate_board(&self) -> RouteResult<()> {
        let b = &self.board;
        if b.project_name.trim().is_empty() {
            return Err(RouteError::SchemaValidation {
                field: "board.project_name".to_owned(),
                reason: "project_name must not be empty".to_owned(),
            });
        }
        if !is_positive_finite(b.width_mm) || !is_positive_finite(b.height_mm) {
            return Err(RouteError::SchemaValidation {
                field: "board.width_mm/height_mm".to_owned(),
                reason: "board width and height must be finite and positive".to_owned(),
            });
        }
        if !b.corner_radius_mm.is_finite()
            || b.corner_radius_mm < 0.0
            || b.corner_radius_mm >= b.width_mm.min(b.height_mm) * 0.5
        {
            return Err(RouteError::SchemaValidation {
                field: "board.corner_radius_mm".to_owned(),
                reason: format!(
                    "corner_radius_mm ({}) must be in [0, min(width, height)/2)",
                    b.corner_radius_mm
                ),
            });
        }
        if let Some(outline) = &b.outline
            && outline.len() < 3
        {
            return Err(RouteError::SchemaValidation {
                field: "board.outline".to_owned(),
                reason: "explicit board outline must have at least 3 vertices".to_owned(),
            });
        }
        if !b.edge_clearance_mm.is_finite()
            || b.edge_clearance_mm < PCBWAY_MIN_EDGE_CLEARANCE_MM - DFM_TOL_MM
        {
            return Err(RouteError::DfmViolation {
                rule: "edge_clearance_mm".to_owned(),
                detail: format!(
                    "board.edge_clearance_mm ({:.3} mm) is below PCBWay minimum {:.2} mm",
                    b.edge_clearance_mm, PCBWAY_MIN_EDGE_CLEARANCE_MM
                ),
            });
        }
        if !b.grid_pitch_mm.is_finite()
            || b.grid_pitch_mm < MIN_GRID_PITCH_MM - DFM_TOL_MM
            || b.grid_pitch_mm > MAX_GRID_PITCH_MM + DFM_TOL_MM
        {
            return Err(RouteError::SchemaValidation {
                field: "board.grid_pitch_mm".to_owned(),
                reason: format!(
                    "grid_pitch_mm ({:.3} mm) must be within [{MIN_GRID_PITCH_MM:.2}, {MAX_GRID_PITCH_MM:.2}] mm",
                    b.grid_pitch_mm
                ),
            });
        }
        if b.max_pathfinder_iterations == 0 {
            return Err(RouteError::SchemaValidation {
                field: "board.max_pathfinder_iterations".to_owned(),
                reason: "max_pathfinder_iterations must be >= 1".to_owned(),
            });
        }
        if b.layer_count != 4 {
            return Err(RouteError::SchemaValidation {
                field: "board.layer_count".to_owned(),
                reason: format!(
                    "OwO 4-layer stackup requires layer_count == 4, got {}",
                    b.layer_count
                ),
            });
        }
        Ok(())
    }

    /// Validates all `[[net_classes]]`, rejecting sub-DFM minimums and `In1.Cu` signal routing.
    fn validate_net_classes(&self) -> RouteResult<BTreeMap<String, &NetClassSpec>> {
        let mut map = BTreeMap::new();
        for nc in &self.net_classes {
            if nc.name.trim().is_empty() {
                return Err(RouteError::SchemaValidation {
                    field: "net_classes.name".to_owned(),
                    reason: "net class name must not be empty".to_owned(),
                });
            }
            if map.insert(nc.name.clone(), nc).is_some() {
                return Err(RouteError::SchemaValidation {
                    field: format!("net_classes.{}", nc.name),
                    reason: "duplicate net class name".to_owned(),
                });
            }
            if !nc.width_mm.is_finite() || nc.width_mm < PCBWAY_MIN_TRACK_WIDTH_MM - DFM_TOL_MM {
                return Err(RouteError::DfmViolation {
                    rule: "min_track_width".to_owned(),
                    detail: format!(
                        "net class `{}` width_mm ({:.3}) is below PCBWay minimum {:.2} mm",
                        nc.name, nc.width_mm, PCBWAY_MIN_TRACK_WIDTH_MM
                    ),
                });
            }
            if !nc.clearance_mm.is_finite()
                || nc.clearance_mm < PCBWAY_MIN_CLEARANCE_MM - DFM_TOL_MM
            {
                return Err(RouteError::DfmViolation {
                    rule: "min_clearance".to_owned(),
                    detail: format!(
                        "net class `{}` clearance_mm ({:.3}) is below PCBWay minimum {:.2} mm",
                        nc.name, nc.clearance_mm, PCBWAY_MIN_CLEARANCE_MM
                    ),
                });
            }
            if !nc.via_drill_mm.is_finite() || nc.via_drill_mm < PCBWAY_MIN_DRILL_MM - DFM_TOL_MM {
                return Err(RouteError::DfmViolation {
                    rule: "min_via_drill".to_owned(),
                    detail: format!(
                        "net class `{}` via_drill_mm ({:.3}) is below PCBWay minimum {:.2} mm",
                        nc.name, nc.via_drill_mm, PCBWAY_MIN_DRILL_MM
                    ),
                });
            }
            let annular = (nc.via_size_mm - nc.via_drill_mm) * 0.5;
            if !nc.via_size_mm.is_finite() || annular < PCBWAY_MIN_ANNULAR_RING_MM - DFM_TOL_MM {
                return Err(RouteError::DfmViolation {
                    rule: "min_annular_ring".to_owned(),
                    detail: format!(
                        "net class `{}` via annular ring ({annular:.3} mm) is below PCBWay minimum {:.2} mm",
                        nc.name, PCBWAY_MIN_ANNULAR_RING_MM
                    ),
                });
            }
            if nc.allowed_layers.is_empty() {
                return Err(RouteError::SchemaValidation {
                    field: format!("net_classes.{}.allowed_layers", nc.name),
                    reason: "allowed_layers must contain at least one copper layer".to_owned(),
                });
            }
            if nc.allowed_layers.contains(&CopperLayer::Inner1Cu) {
                return Err(RouteError::SchemaValidation {
                    field: format!("net_classes.{}.allowed_layers", nc.name),
                    reason: "In1.Cu (L2) is reserved strictly for the unbroken GND reference plane and excluded from signal routing".to_owned(),
                });
            }
        }
        Ok(map)
    }

    /// Validates all `[[nets]]` against declared net classes.
    fn validate_nets<'a>(
        &'a self,
        classes: &BTreeMap<String, &NetClassSpec>,
    ) -> RouteResult<BTreeMap<String, &'a NetSpec>> {
        let mut map = BTreeMap::new();
        for net in &self.nets {
            if net.name.trim().is_empty() {
                return Err(RouteError::SchemaValidation {
                    field: "nets.name".to_owned(),
                    reason: "net name must not be empty".to_owned(),
                });
            }
            if map.insert(net.name.clone(), net).is_some() {
                return Err(RouteError::SchemaValidation {
                    field: format!("nets.{}", net.name),
                    reason: "duplicate net declaration".to_owned(),
                });
            }
            if !classes.contains_key(&net.net_class) {
                return Err(RouteError::SchemaValidation {
                    field: format!("nets.{}.net_class", net.name),
                    reason: format!("references unknown net_class `{}`", net.net_class),
                });
            }
        }
        Ok(map)
    }

    /// Validates all `[[keepouts]]` and returns `(keepout, resolved_polygon)` pairs.
    fn validate_keepouts(&self) -> RouteResult<Vec<(&KeepoutSpec, Vec<PointMm>)>> {
        let mut seen = BTreeSet::new();
        let mut resolved = Vec::with_capacity(self.keepouts.len());
        for ko in &self.keepouts {
            if ko.name.trim().is_empty() {
                return Err(RouteError::SchemaValidation {
                    field: "keepouts.name".to_owned(),
                    reason: "keepout name must not be empty".to_owned(),
                });
            }
            if !seen.insert(ko.name.clone()) {
                return Err(RouteError::SchemaValidation {
                    field: format!("keepouts.{}", ko.name),
                    reason: "duplicate keepout name".to_owned(),
                });
            }
            let Some(poly) = ko.resolved_polygon() else {
                return Err(RouteError::SchemaValidation {
                    field: format!("keepouts.{}", ko.name),
                    reason: "keepout must define either `rect` or `polygon`".to_owned(),
                });
            };
            if poly.len() < 3 {
                return Err(RouteError::SchemaValidation {
                    field: format!("keepouts.{}", ko.name),
                    reason: "keepout polygon must have at least 3 vertices".to_owned(),
                });
            }
            resolved.push((ko, poly));
        }
        Ok(resolved)
    }

    /// Validates `[stackup]` ground net and `[[stackup.power_zones]]`.
    fn validate_stackup(&self) -> RouteResult<()> {
        if self.stackup.ground_net.trim().is_empty() {
            return Err(RouteError::SchemaValidation {
                field: "stackup.ground_net".to_owned(),
                reason: "ground_net must not be empty".to_owned(),
            });
        }
        for pz in &self.stackup.power_zones {
            if pz.name.trim().is_empty() || pz.net.trim().is_empty() {
                return Err(RouteError::SchemaValidation {
                    field: "stackup.power_zones".to_owned(),
                    reason: "power zone name and net must not be empty".to_owned(),
                });
            }
            if pz.layer == CopperLayer::Inner1Cu && pz.net != self.stackup.ground_net {
                return Err(RouteError::SchemaValidation {
                    field: format!("stackup.power_zones.{}.layer", pz.name),
                    reason: "non-ground power zones cannot be placed on In1.Cu (L2 GND plane)"
                        .to_owned(),
                });
            }
            if !pz.clearance_mm.is_finite()
                || pz.clearance_mm < PCBWAY_MIN_CLEARANCE_MM - DFM_TOL_MM
            {
                return Err(RouteError::DfmViolation {
                    rule: "zone_clearance".to_owned(),
                    detail: format!(
                        "power zone `{}` clearance_mm ({:.3}) is below {:.2} mm",
                        pz.name, pz.clearance_mm, PCBWAY_MIN_CLEARANCE_MM
                    ),
                });
            }
            if !pz.min_thickness_mm.is_finite()
                || pz.min_thickness_mm < PCBWAY_MIN_TRACK_WIDTH_MM - DFM_TOL_MM
            {
                return Err(RouteError::DfmViolation {
                    rule: "zone_min_thickness".to_owned(),
                    detail: format!(
                        "power zone `{}` min_thickness_mm ({:.3}) is below {:.2} mm",
                        pz.name, pz.min_thickness_mm, PCBWAY_MIN_TRACK_WIDTH_MM
                    ),
                });
            }
            let Some(poly) = pz.resolved_polygon() else {
                return Err(RouteError::SchemaValidation {
                    field: format!("stackup.power_zones.{}", pz.name),
                    reason: "power zone must define `rect` or `polygon`".to_owned(),
                });
            };
            if poly.len() < 3 {
                return Err(RouteError::SchemaValidation {
                    field: format!("stackup.power_zones.{}", pz.name),
                    reason: "power zone polygon must have at least 3 vertices".to_owned(),
                });
            }
        }
        Ok(())
    }

    /// Validates all components, locked courtyards, pad bounds, pad DFM, and keepout clearances.
    fn validate_components(
        &self,
        net_map: &BTreeMap<String, &NetSpec>,
        keepouts: &[(&KeepoutSpec, Vec<PointMm>)],
    ) -> RouteResult<()> {
        let board_poly = self.board.outline_polygon();
        let mut seen_refdes = BTreeSet::new();
        let mut locked_courtyards: Vec<(&str, CopperLayer, Vec<PointMm>)> = Vec::new();

        for comp in &self.components {
            if comp.refdes.trim().is_empty() {
                return Err(RouteError::SchemaValidation {
                    field: "components.refdes".to_owned(),
                    reason: "component refdes must not be empty".to_owned(),
                });
            }
            if !seen_refdes.insert(comp.refdes.clone()) {
                return Err(RouteError::SchemaValidation {
                    field: format!("components.{}", comp.refdes),
                    reason: "duplicate component refdes".to_owned(),
                });
            }
            if !matches!(comp.layer, CopperLayer::FrontCu | CopperLayer::BackCu) {
                return Err(RouteError::SchemaValidation {
                    field: format!("components.{}.layer", comp.refdes),
                    reason: "component mounting layer must be FrontCu or BackCu".to_owned(),
                });
            }
            if !comp.at.x.is_finite() || !comp.at.y.is_finite() || !comp.angle_deg.is_finite() {
                return Err(RouteError::SchemaValidation {
                    field: format!("components.{}.at", comp.refdes),
                    reason: "component coordinates and rotation must be finite".to_owned(),
                });
            }
            if comp.courtyard.x_max <= comp.courtyard.x_min
                || comp.courtyard.y_max <= comp.courtyard.y_min
            {
                return Err(RouteError::SchemaValidation {
                    field: format!("components.{}.courtyard", comp.refdes),
                    reason: "component courtyard must have positive width and height".to_owned(),
                });
            }

            let crtyd_poly = comp.world_courtyard();
            if comp.locked {
                for (other_ref, other_layer, other_poly) in &locked_courtyards {
                    if *other_layer == comp.layer && polygons_overlap(&crtyd_poly, other_poly) {
                        return Err(RouteError::CourtyardOverlap {
                            comp_a: (*other_ref).to_owned(),
                            comp_b: comp.refdes.clone(),
                        });
                    }
                }
                locked_courtyards.push((comp.refdes.as_str(), comp.layer, crtyd_poly.clone()));
            }

            for (ko, ko_poly) in keepouts {
                if ko.disallow_footprints
                    && ko.effective_layers().contains(&comp.layer)
                    && polygons_overlap(&crtyd_poly, ko_poly)
                {
                    return Err(RouteError::SchemaValidation {
                        field: format!("components.{}", comp.refdes),
                        reason: format!(
                            "component `{}` courtyard intrudes into keepout `{}`",
                            comp.refdes, ko.name
                        ),
                    });
                }
            }

            let mut seen_pads = BTreeSet::new();
            for pad in &comp.pads {
                if pad.number.trim().is_empty() || !seen_pads.insert(pad.number.clone()) {
                    return Err(RouteError::SchemaValidation {
                        field: format!("components.{}.pads", comp.refdes),
                        reason: format!("invalid or duplicate pad number `{}`", pad.number),
                    });
                }
                if !is_positive_finite(pad.size_x_mm) || !is_positive_finite(pad.size_y_mm) {
                    return Err(RouteError::SchemaValidation {
                        field: format!("components.{}.pads.{}", comp.refdes, pad.number),
                        reason: "pad dimensions must be finite and positive".to_owned(),
                    });
                }
                if let Some(drill) = pad.drill_mm {
                    if !drill.is_finite() || drill < PCBWAY_MIN_DRILL_MM - DFM_TOL_MM {
                        return Err(RouteError::DfmViolation {
                            rule: "min_pad_drill".to_owned(),
                            detail: format!(
                                "pad `{}.{}` drill ({drill:.3} mm) is below PCBWay minimum {:.2} mm",
                                comp.refdes, pad.number, PCBWAY_MIN_DRILL_MM
                            ),
                        });
                    }
                    if pad.kind == PadKind::ThruHole {
                        let min_dim = pad.size_x_mm.min(pad.size_y_mm);
                        let annular = (min_dim - drill) * 0.5;
                        if annular < PCBWAY_MIN_ANNULAR_RING_MM - DFM_TOL_MM {
                            return Err(RouteError::DfmViolation {
                                rule: "min_pad_annular_ring".to_owned(),
                                detail: format!(
                                    "pad `{}.{}` annular ring ({annular:.3} mm) is below {:.2} mm",
                                    comp.refdes, pad.number, PCBWAY_MIN_ANNULAR_RING_MM
                                ),
                            });
                        }
                    }
                } else if matches!(pad.kind, PadKind::ThruHole | PadKind::NpThruHole) {
                    return Err(RouteError::SchemaValidation {
                        field: format!("components.{}.pads.{}.drill_mm", comp.refdes, pad.number),
                        reason: "through-hole pad must specify drill_mm".to_owned(),
                    });
                }

                let world_center = comp.world_pad_center(pad);
                let pad_poly = comp.world_pad_polygon(pad);
                let pad_in_board = point_in_polygon(world_center, &board_poly)
                    && pad_poly.iter().all(|&corner| {
                        point_in_polygon(corner, &board_poly)
                            && point_to_polygon_boundary_distance_mm(corner, &board_poly)
                                >= self.board.edge_clearance_mm - DFM_TOL_MM
                    });
                if !pad_in_board {
                    return Err(RouteError::PadOutOfBounds {
                        refdes: comp.refdes.clone(),
                        pad: pad.number.clone(),
                        at: world_center,
                    });
                }

                let pad_layers = pad.resolved_layers();
                for (ko, ko_poly) in keepouts {
                    if !ko.disallow_pads {
                        continue;
                    }
                    let ko_layers = ko.effective_layers();
                    let touches = ko_layers.iter().any(|&layer| {
                        pad_occupies_copper_layer(pad.kind, &pad_layers, comp.layer, layer)
                    });
                    if touches && polygons_overlap(&pad_poly, ko_poly) {
                        return Err(RouteError::SchemaValidation {
                            field: format!("components.{}.pads.{}", comp.refdes, pad.number),
                            reason: format!(
                                "pad `{}.{}` intrudes into keepout `{}`",
                                comp.refdes, pad.number, ko.name
                            ),
                        });
                    }
                }

                if let Some(net_name) = &pad.net
                    && !net_name.trim().is_empty()
                    && !net_map.contains_key(net_name)
                {
                    return Err(RouteError::SchemaValidation {
                        field: format!("components.{}.pads.{}.net", comp.refdes, pad.number),
                        reason: format!("references undeclared net `{net_name}`"),
                    });
                }
            }
        }
        Ok(())
    }

    /// Validates all `[[diff_pairs]]` against DFM constraints, layers, and declared nets.
    fn validate_diff_pairs(&self, net_map: &BTreeMap<String, &NetSpec>) -> RouteResult<()> {
        let mut seen = BTreeSet::new();
        for dp in &self.diff_pairs {
            if dp.name.trim().is_empty() || !seen.insert(dp.name.clone()) {
                return Err(RouteError::SchemaValidation {
                    field: "diff_pairs.name".to_owned(),
                    reason: format!("invalid or duplicate diff_pair name `{}`", dp.name),
                });
            }
            if dp.pos_net == dp.neg_net {
                return Err(RouteError::SchemaValidation {
                    field: format!("diff_pairs.{}", dp.name),
                    reason: "pos_net and neg_net must be distinct nets".to_owned(),
                });
            }
            for (label, net_name) in [("pos_net", &dp.pos_net), ("neg_net", &dp.neg_net)] {
                if !net_map.contains_key(net_name) {
                    return Err(RouteError::SchemaValidation {
                        field: format!("diff_pairs.{}.{label}", dp.name),
                        reason: format!("references undeclared net `{net_name}`"),
                    });
                }
            }
            if !dp.width_mm.is_finite() || dp.width_mm < PCBWAY_MIN_TRACK_WIDTH_MM - DFM_TOL_MM {
                return Err(RouteError::DfmViolation {
                    rule: "diff_pair_width".to_owned(),
                    detail: format!(
                        "diff pair `{}` width_mm ({:.3}) is below {:.2} mm",
                        dp.name, dp.width_mm, PCBWAY_MIN_TRACK_WIDTH_MM
                    ),
                });
            }
            if !dp.gap_mm.is_finite() || dp.gap_mm < PCBWAY_MIN_CLEARANCE_MM - DFM_TOL_MM {
                return Err(RouteError::DfmViolation {
                    rule: "diff_pair_gap".to_owned(),
                    detail: format!(
                        "diff pair `{}` gap_mm ({:.3}) is below {:.2} mm",
                        dp.name, dp.gap_mm, PCBWAY_MIN_CLEARANCE_MM
                    ),
                });
            }
            if !is_positive_finite(dp.max_skew_mm) {
                return Err(RouteError::SchemaValidation {
                    field: format!("diff_pairs.{}.max_skew_mm", dp.name),
                    reason: "max_skew_mm must be finite and positive".to_owned(),
                });
            }
            if dp.layer == CopperLayer::Inner1Cu {
                return Err(RouteError::SchemaValidation {
                    field: format!("diff_pairs.{}.layer", dp.name),
                    reason: "differential pairs cannot be routed on In1.Cu (L2 GND plane)"
                        .to_owned(),
                });
            }
        }
        Ok(())
    }

    /// Validates all `[[buses]]` against declared nets.
    fn validate_buses(&self, net_map: &BTreeMap<String, &NetSpec>) -> RouteResult<()> {
        let mut seen = BTreeSet::new();
        for bus in &self.buses {
            if bus.name.trim().is_empty() || !seen.insert(bus.name.clone()) {
                return Err(RouteError::SchemaValidation {
                    field: "buses.name".to_owned(),
                    reason: format!("invalid or duplicate bus name `{}`", bus.name),
                });
            }
            if bus.nets.is_empty() {
                return Err(RouteError::SchemaValidation {
                    field: format!("buses.{}.nets", bus.name),
                    reason: "bus must contain at least one net".to_owned(),
                });
            }
            for net_name in &bus.nets {
                if !net_map.contains_key(net_name) {
                    return Err(RouteError::SchemaValidation {
                        field: format!("buses.{}.nets", bus.name),
                        reason: format!("references undeclared net `{net_name}`"),
                    });
                }
            }
            if let Some(skew) = bus.max_skew_mm
                && !is_positive_finite(skew)
            {
                return Err(RouteError::SchemaValidation {
                    field: format!("buses.{}.max_skew_mm", bus.name),
                    reason: "bus max_skew_mm must be finite and positive".to_owned(),
                });
            }
        }
        Ok(())
    }

    /// Returns a deterministic map of net-class name to specification.
    #[must_use]
    pub fn net_class_map(&self) -> BTreeMap<String, &NetClassSpec> {
        self.net_classes
            .iter()
            .map(|nc| (nc.name.clone(), nc))
            .collect()
    }

    /// Returns a deterministic map of net name to specification.
    #[must_use]
    pub fn net_map(&self) -> BTreeMap<String, &NetSpec> {
        self.nets.iter().map(|n| (n.name.clone(), n)).collect()
    }
}

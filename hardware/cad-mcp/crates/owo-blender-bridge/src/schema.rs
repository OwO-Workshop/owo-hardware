//! Typed serde job manifest and verification report schemas for headless Blender execution.

use std::path::PathBuf;

use serde::{Deserialize, Serialize};

use crate::error::{BlenderBridgeError, BlenderBridgeResult};

/// Supported schema version exchanged between `owo-blender-bridge` and `headless_runner.py`.
pub const JOB_SCHEMA_VERSION: &str = "1.0.0";
/// Default FDM minimum wall thickness threshold in millimeters.
pub const DEFAULT_FDM_MIN_WALL_MM: f64 = 0.80;
/// Default CNC 6061 aluminum minimum wall thickness threshold in millimeters.
pub const DEFAULT_CNC_MIN_WALL_MM: f64 = 1.35;
/// Default unsupported downward overhang threshold angle from vertical in degrees.
pub const DEFAULT_OVERHANG_ANGLE_DEG: f64 = 45.0;
/// Default ADR-0011 synthetic USB-C overmold plug width in millimeters.
pub const DEFAULT_USBC_PLUG_WIDTH_MM: f64 = 12.5;
/// Default ADR-0011 synthetic USB-C overmold plug height in millimeters.
pub const DEFAULT_USBC_PLUG_HEIGHT_MM: f64 = 7.0;
/// Default ADR-0011 synthetic USB-C overmold plug sweep length in millimeters.
pub const DEFAULT_USBC_PLUG_LENGTH_MM: f64 = 18.0;
/// Default global scale applied when exporting mm-scaled STL meshes from Blender meters.
pub const DEFAULT_STL_EXPORT_SCALE: f64 = 1000.0;

/// Supported Blender 5.2 render engine identifiers.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum RenderEngine {
    /// Physically-based Cycles path tracer with Apple Silicon Metal GPU and OIDN denoising.
    #[serde(rename = "CYCLES")]
    Cycles,
    /// Real-time EEVEE preview engine for rapid visual smoke checks.
    #[serde(rename = "BLENDER_EEVEE")]
    BlenderEevee,
}

/// One CAD mesh or PCB `.glb` input to ingest in the batched headless Blender invocation.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct CadInputSpec {
    /// Verbose plain-English component identifier unique within the job.
    pub name: String,
    /// Absolute or workspace-resolved path to a `.glb`, `.gltf`, `.obj`, `.stl`, `.usd`, or `.step` file.
    pub path: PathBuf,
    /// Semantic role tag (e.g., `"enclosure"`, `"pcb"`, `"diffuser"`, `"base"`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub role: Option<String>,
    /// Unit scale applied to unitless `.obj`/`.stl` inputs (defaults to `0.001` for mm -> m).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub unit_scale: Option<f64>,
    /// Optional world translation override in millimeters.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub location_mm: Option<[f64; 3]>,
    /// Optional Euler XYZ rotation override in degrees.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub rotation_deg: Option<[f64; 3]>,
    /// Optional forward axis override for unitless `.obj`/`.stl` imports (defaults to `"Y"`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub forward_axis: Option<String>,
    /// Optional up axis override for unitless `.obj`/`.stl` imports (defaults to `"Z"`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub up_axis: Option<String>,
    /// Optional injected offline converter command prefix for `.step`/`.stp` files.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub step_converter_cmd: Option<Vec<String>>,
    /// Whether to preserve imported PBR material slots (e.g., KiCad PCB `.glb` layers).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub preserve_materials: Option<bool>,
    /// Fallback linear RGB color applied when an imported mesh has zero materials.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub fallback_color_rgb: Option<[f64; 3]>,
}

/// Dimensional datum-drift check evaluated against an imported part's world bounding box.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct DatumCheckSpec {
    /// Imported part name to verify.
    pub name: String,
    /// Optional expected minimum world `[x, y, z]` corner in millimeters.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub expected_min_mm: Option<[f64; 3]>,
    /// Optional expected maximum world `[x, y, z]` corner in millimeters.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub expected_max_mm: Option<[f64; 3]>,
    /// Optional expected `[dx, dy, dz]` envelope size in millimeters.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub expected_size_mm: Option<[f64; 3]>,
    /// Optional expected `[cx, cy, cz]` bounding-box center in millimeters.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub expected_center_mm: Option<[f64; 3]>,
    /// Maximum allowable drift per axis in millimeters.
    pub tolerance_mm: f64,
}

/// Configuration for the all-pairs triangulated `BVHTree.FromPolygons` collision & clearance matrix.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct CollisionMatrixSpec {
    /// Enables or disables the all-pairs BVH matrix stage.
    pub enabled: bool,
    /// Pairs of part names intentionally sharing a flush mechanical contact boundary.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub intentional_touch_allowlist: Vec<[String; 2]>,
}

/// Configuration for a synthetic USB-C overmold plug sweep (`12.5 x 7.0 x 18.0 mm` default).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct UsbcPortSweepSpec {
    /// Plain-English port identifier (e.g., `"Terminal_Rear_Upstream_USBC"`).
    pub name: String,
    /// Starting center `[x, y, z]` of the plug sweep in millimeters.
    pub origin_mm: [f64; 3],
    /// Outward insertion/extraction vector `[dx, dy, dz]`.
    pub axis: [f64; 3],
    /// Optional up vector orienting plug height (defaults to `[0, 0, 1]`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub up_axis: Option<[f64; 3]>,
    /// Plug overmold width in millimeters (defaults to `12.5`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub width_mm: Option<f64>,
    /// Plug overmold height in millimeters (defaults to `7.0`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub height_mm: Option<f64>,
    /// Plug sweep length in millimeters (defaults to `18.0`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub length_mm: Option<f64>,
    /// Part names excluded from obstruction checks (e.g., the receptacle housing itself).
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub ignore_parts: Vec<String>,
}

/// Configuration for `bmesh` manifold, inward-normal wall-thickness, and overhang audits.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct MeshAuditSpec {
    /// Enables or disables the mesh quality audit stage.
    pub enabled: bool,
    /// Optional subset of imported part names to audit (defaults to all imported parts).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub parts: Option<Vec<String>>,
    /// Minimum wall thickness threshold for FDM/MJF printing in millimeters (default `0.80`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub fdm_min_wall_mm: Option<f64>,
    /// Minimum wall thickness threshold for CNC aluminum in millimeters (default `1.35`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub cnc_min_wall_mm: Option<f64>,
    /// Downward overhang cutoff angle from vertical in degrees (default `45.0`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub overhang_angle_deg: Option<f64>,
    /// Whether non-watertight meshes fail the top-level `passed` flag (default `true`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub require_watertight: Option<bool>,
}

/// Configuration for one headless macro QC PNG render plate.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct RenderSpec {
    /// Human-readable view identifier (e.g., `"Rear_USBC_Macro"`).
    pub name: String,
    /// Destination path for the rendered PNG file.
    pub output_path: PathBuf,
    /// Camera world position `[x, y, z]` in millimeters.
    pub camera_location_mm: [f64; 3],
    /// Camera aim point `[x, y, z]` in millimeters.
    pub camera_target_mm: [f64; 3],
    /// Optional focal length in millimeters (default `50.0`).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub lens_mm: Option<f64>,
    /// Output width in pixels.
    pub width: u32,
    /// Output height in pixels.
    pub height: u32,
    /// Cycles path-tracing sample count.
    pub samples: u32,
    /// Render engine (`CYCLES` default or `BLENDER_EEVEE`).
    pub engine: RenderEngine,
    /// Whether to enable OpenImageDenoise (OIDN) for Cycles renders.
    pub use_denoising: bool,
    /// Optional AgX exposure offset in EV stops.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub exposure: Option<f64>,
}

/// Configuration for OwO Studio `.glb` Digital Twin and `components_manifest.json` export.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct GlbExportSpec {
    /// Destination path for the binary `.glb` asset.
    pub output_path: PathBuf,
    /// Optional destination path for `components_manifest.json`.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub manifest_path: Option<PathBuf>,
    /// Optional subset of imported part names to export (defaults to all imported parts).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub parts: Option<Vec<String>>,
    /// Optional assembly label recorded in `components_manifest.json`.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub assembly_name: Option<String>,
}

/// Configuration for one mm-scaled STL handoff export (`global_scale = 1000.0`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct StlExportSpec {
    /// Logical export name recorded in the report.
    pub name: String,
    /// Destination path for the exported `.stl` file.
    pub output_path: PathBuf,
    /// Optional subset of imported part names to include (defaults to all imported parts).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub parts: Option<Vec<String>>,
    /// Export unit scale factor (defaults to `1000.0` for Blender meters -> CAD millimeters).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub global_scale: Option<f64>,
    /// Optional ASCII STL toggle (defaults to binary STL).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub ascii_format: Option<bool>,
}

/// Top-level batched job request executed in a single headless Blender 5.2 LTS invocation.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BlenderJobSpec {
    /// CAD mesh and PCB `.glb` inputs to import.
    pub inputs: Vec<CadInputSpec>,
    /// Dimensional datum-drift checks evaluated against imported bounding boxes.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub datum_checks: Vec<DatumCheckSpec>,
    /// Optional all-pairs BVH collision and clearance matrix configuration.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub collision_matrix: Option<CollisionMatrixSpec>,
    /// Synthetic USB-C overmold plug clearance sweeps.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub usbc_port_sweeps: Vec<UsbcPortSweepSpec>,
    /// Optional `bmesh` manifold, wall-thickness, and overhang audit configuration.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub mesh_audits: Option<MeshAuditSpec>,
    /// Headless macro QC PNG renders.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub renders: Vec<RenderSpec>,
    /// Optional OwO Studio `.glb` + manifest export.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub glb_export: Option<GlbExportSpec>,
    /// Optional mm-scaled STL handoff exports.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub stl_exports: Vec<StlExportSpec>,
}

impl BlenderJobSpec {
    /// Validates all job fields fail-closed before creating staging directories or spawning Blender (`PROG-064`).
    pub fn validate(&self) -> BlenderBridgeResult<()> {
        if self.inputs.is_empty() {
            return Err(BlenderBridgeError::InvalidJobSpec {
                reason: "inputs must contain at least one CAD file".to_owned(),
            });
        }
        let mut seen_names = std::collections::BTreeSet::new();
        for input in &self.inputs {
            if input.name.trim().is_empty() || input.name.contains('\0') {
                return Err(BlenderBridgeError::InvalidJobSpec {
                    reason: "CAD input name must be non-empty and free of NUL bytes".to_owned(),
                });
            }
            if !seen_names.insert(input.name.as_str()) {
                return Err(BlenderBridgeError::InvalidJobSpec {
                    reason: format!("duplicate CAD input name `{}`", input.name),
                });
            }
            if input.path.as_os_str().is_empty() {
                return Err(BlenderBridgeError::InvalidJobSpec {
                    reason: format!("CAD input `{}` path must not be empty", input.name),
                });
            }
            if let Some(scale) = input.unit_scale
                && (!scale.is_finite() || scale <= 0.0)
            {
                return Err(BlenderBridgeError::InvalidJobSpec {
                    reason: format!(
                        "CAD input `{}` unit_scale must be finite and > 0",
                        input.name
                    ),
                });
            }
        }
        for check in &self.datum_checks {
            if !check.tolerance_mm.is_finite() || check.tolerance_mm < 0.0 {
                return Err(BlenderBridgeError::InvalidJobSpec {
                    reason: format!(
                        "datum check `{}` tolerance_mm must be finite and >= 0",
                        check.name
                    ),
                });
            }
        }
        for sweep in &self.usbc_port_sweeps {
            let axis_len_sq = sweep.axis[0] * sweep.axis[0]
                + sweep.axis[1] * sweep.axis[1]
                + sweep.axis[2] * sweep.axis[2];
            if !axis_len_sq.is_finite() || axis_len_sq < 1e-12 {
                return Err(BlenderBridgeError::InvalidJobSpec {
                    reason: format!("USB-C sweep `{}` axis must be non-zero", sweep.name),
                });
            }
        }
        for render in &self.renders {
            if render.width == 0 || render.height == 0 || render.samples == 0 {
                return Err(BlenderBridgeError::InvalidJobSpec {
                    reason: format!(
                        "render `{}` width, height, and samples must all be > 0",
                        render.name
                    ),
                });
            }
        }
        for stl in &self.stl_exports {
            if let Some(scale) = stl.global_scale
                && (!scale.is_finite() || scale <= 0.0)
            {
                return Err(BlenderBridgeError::InvalidJobSpec {
                    reason: format!(
                        "STL export `{}` global_scale must be finite and > 0",
                        stl.name
                    ),
                });
            }
        }
        Ok(())
    }
}

/// Wire manifest serialized to the staged `0o600` `job.json` consumed by `headless_runner.py`.
#[derive(Debug, Serialize)]
pub(crate) struct StagedJobManifest<'a> {
    /// Fixed schema version string (`"1.0.0"`).
    pub schema_version: &'static str,
    /// Staged path inside the `0o700` temp directory where `headless_runner.py` writes `report.json`.
    pub report_path: PathBuf,
    /// Flattened caller job specification fields.
    #[serde(flatten)]
    pub spec: &'a BlenderJobSpec,
}

/// World-space axis-aligned bounding box in millimeters.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BoundingBoxMm {
    /// Minimum `[x, y, z]` corner in millimeters.
    pub min_mm: [f64; 3],
    /// Maximum `[x, y, z]` corner in millimeters.
    pub max_mm: [f64; 3],
    /// Envelope dimensions `[dx, dy, dz]` in millimeters.
    pub size_mm: [f64; 3],
    /// Geometric center `[cx, cy, cz]` in millimeters.
    pub center_mm: [f64; 3],
}

/// Provenance and mesh statistics for one imported CAD part.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ImportedPartReport {
    /// Component identifier from the job spec.
    pub name: String,
    /// Semantic role label.
    pub role: String,
    /// Source file path ingested by Blender.
    pub source_file: String,
    /// Evaluated world vertex count.
    pub vertex_count: usize,
    /// Polygon count before triangulation.
    pub polygon_count: usize,
    /// Triangulated face count used for BVH queries.
    pub triangle_count: usize,
    /// Preserved or fallback Blender material names attached to the mesh.
    pub materials: Vec<String>,
    /// Evaluated world bounding box in millimeters.
    pub bbox_mm: BoundingBoxMm,
}

/// Result of one dimensional datum-drift check.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct DatumCheckReport {
    /// Checked part name.
    pub name: String,
    /// Whether maximum per-axis drift stayed within `tolerance_mm`.
    pub passed: bool,
    /// Allowed tolerance in millimeters, if part was found.
    pub tolerance_mm: Option<f64>,
    /// Maximum observed per-axis drift in millimeters.
    pub max_drift_mm: Option<f64>,
    /// Measured world bounding box, if part was found.
    pub actual_bbox_mm: Option<BoundingBoxMm>,
    /// Optional error detail if the referenced part was missing.
    pub error: Option<String>,
}

/// Pairwise BVH collision and minimum clearance measurement.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct CollisionPairReport {
    /// First part name in lexicographic order.
    pub part_a: String,
    /// Second part name in lexicographic order.
    pub part_b: String,
    /// `true` when triangles overlap and the pair is NOT in `intentional_touch_allowlist`.
    pub colliding: bool,
    /// `true` when triangles overlap and the pair IS explicitly allowlisted.
    pub allowed_touch: bool,
    /// Count of overlapping triangle pairs reported by `BVHTree.overlap()`.
    pub overlap_triangle_pairs: usize,
    /// Exact minimum separation distance in millimeters (`0.0` when overlapping/touching).
    pub min_clearance_mm: f64,
}

/// Summary of the all-pairs BVH collision and clearance matrix.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct CollisionMatrixReport {
    /// `true` when `collision_count == 0`.
    pub passed: bool,
    /// Total unordered part pairs evaluated.
    pub total_pairs: usize,
    /// Count of disallowed colliding pairs.
    pub collision_count: usize,
    /// Count of allowlisted flush-touch pairs.
    pub allowed_touch_count: usize,
    /// Detailed pairwise results.
    pub pairs: Vec<CollisionPairReport>,
}

/// Result of one synthetic USB-C overmold plug clearance sweep.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct UsbcSweepReport {
    /// Sweep identifier from the job spec.
    pub name: String,
    /// `true` when `obstructed_by` is empty.
    pub passed: bool,
    /// Sorted list of part names intersecting the swept plug volume.
    pub obstructed_by: Vec<String>,
    /// Minimum clearance in millimeters from the swept plug to non-ignored parts.
    pub min_clearance_mm: Option<f64>,
    /// World bounding box of the swept plug volume in millimeters.
    pub plug_bbox_mm: BoundingBoxMm,
}

/// Result of `bmesh` manifold, wall-thickness, and overhang inspection for one mesh.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct MeshAuditReport {
    /// Audited part name.
    pub name: String,
    /// `true` when zero non-manifold edges/verts, zero non-contiguous edges, and signed volume > 0.
    pub is_watertight: bool,
    /// Count of edges with `not edge.is_manifold`.
    pub non_manifold_edges: usize,
    /// Count of open boundary edges (`edge.is_boundary`).
    pub boundary_edges: usize,
    /// Count of vertices with `not vert.is_manifold`.
    pub non_manifold_verts: usize,
    /// Count of edges with inconsistent adjacent face winding (`not edge.is_contiguous`).
    pub non_contiguous_edges: usize,
    /// Signed closed volume in cubic millimeters (`> 0` for outward-wound solids).
    pub signed_volume_mm3: f64,
    /// Minimum inward-normal BVH raycast wall thickness in millimeters.
    pub min_wall_thickness_mm: Option<f64>,
    /// FDM threshold evaluated in millimeters.
    pub fdm_min_wall_mm: f64,
    /// CNC threshold evaluated in millimeters.
    pub cnc_min_wall_mm: f64,
    /// Whether `min_wall_thickness_mm >= fdm_min_wall_mm`.
    pub passes_fdm_wall_thickness: bool,
    /// Whether `min_wall_thickness_mm >= cnc_min_wall_mm`.
    pub passes_cnc_wall_thickness: bool,
    /// Overhang cutoff angle in degrees.
    pub overhang_angle_deg: f64,
    /// Total downward face area exceeding `overhang_angle_deg` above the build plate in `mm^2`.
    pub overhang_area_mm2: f64,
}

/// Metadata recorded for one rendered macro QC PNG plate.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RenderReport {
    /// View identifier from the job spec.
    pub name: String,
    /// Written PNG file path.
    pub output_path: String,
    /// Output width in pixels.
    pub width: u32,
    /// Output height in pixels.
    pub height: u32,
    /// Sample count used.
    pub samples: u32,
    /// Render engine identifier used (`CYCLES` or `BLENDER_EEVEE`).
    pub engine_used: String,
    /// Compute device used (`GPU` on Apple Silicon Metal, `CPU` fallback).
    pub compute_device_used: String,
    /// Denoiser used (`OPENIMAGEDENOISE` or `NONE`).
    pub denoiser_used: String,
    /// Written PNG file size in bytes.
    pub file_size_bytes: u64,
}

/// Metadata recorded for an OwO Studio `.glb` and optional manifest export.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct GlbExportReport {
    /// Written `.glb` output path.
    pub output_path: String,
    /// Optional written `components_manifest.json` path.
    pub manifest_path: Option<String>,
    /// Number of exported mesh components.
    pub component_count: usize,
    /// Written `.glb` size in bytes.
    pub file_size_bytes: u64,
}

/// Metadata recorded for one mm-scaled STL handoff export.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct StlExportReport {
    /// Export identifier from the job spec.
    pub name: String,
    /// Written `.stl` file path.
    pub output_path: String,
    /// Imported part names included in the STL file.
    pub parts: Vec<String>,
    /// Applied `global_scale` multiplier (typically `1000.0`).
    pub global_scale: f64,
    /// Written `.stl` size in bytes.
    pub file_size_bytes: u64,
}

/// Complete machine-readable JSON report emitted atomically by `headless_runner.py`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BlenderJobReport {
    /// Report schema version (`"1.0.0"`).
    pub schema_version: String,
    /// Blender version tuple `[major, minor, patch]`.
    pub blender_version: Vec<u32>,
    /// Human-readable Blender version string.
    pub blender_version_string: String,
    /// Aggregate pass/fail gate across datum checks, collisions, USB-C sweeps, and watertightness.
    pub passed: bool,
    /// Imported CAD part metadata and bounding boxes.
    pub imported_parts: Vec<ImportedPartReport>,
    /// Datum-drift check results.
    pub datum_checks: Vec<DatumCheckReport>,
    /// Optional all-pairs BVH collision and clearance matrix.
    pub collision_matrix: Option<CollisionMatrixReport>,
    /// Synthetic USB-C overmold plug sweep results.
    pub usbc_sweeps: Vec<UsbcSweepReport>,
    /// `bmesh` manifold, wall-thickness, and overhang audits.
    pub mesh_audits: Vec<MeshAuditReport>,
    /// Rendered macro QC PNG metadata.
    pub renders: Vec<RenderReport>,
    /// Optional OwO Studio `.glb` export metadata.
    pub glb_export: Option<GlbExportReport>,
    /// Exported mm-scaled STL handoff metadata.
    pub stl_exports: Vec<StlExportReport>,
}

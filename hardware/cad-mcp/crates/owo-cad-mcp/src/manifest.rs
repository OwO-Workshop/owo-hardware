//! Canonical `hardware/owo-board.toml` workspace manifest loader and target path resolver.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

use crate::dispatch::ToolDomainError;

/// Canonical workspace-relative path to the OwO hardware family manifest.
pub const DEFAULT_BOARD_MANIFEST_RELPATH: &str = "hardware/owo-board.toml";

/// Supported schema version for `hardware/owo-board.toml`.
pub const BOARD_MANIFEST_SCHEMA_VERSION: u32 = 1;

/// Gate 1 manufacturing hold metadata surfaced from `hardware/owo-board.toml`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Gate1HoldSpec {
    /// Whether the Gate 1 manufacturing hold is currently active.
    pub active: bool,
    /// Human-readable GitHub issue reference (e.g., `"#22"`).
    pub issue: String,
    /// Numeric GitHub issue identifier (e.g., `22`).
    pub issue_number: u32,
    /// Workspace-relative path to `hardware/release-gates.toml`.
    pub release_gates_path: String,
    /// Plain-English explanation of the hold condition.
    pub reason: String,
}

/// Gate 1 bench fit coupon paths (`OWO-V3-COUPON-001`, `OWO-PAD-COUPON-001`).
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct CouponSpec {
    /// Canonical part number (e.g., `"OWO-V3-COUPON-001"`).
    pub part_number: String,
    /// Workspace-relative STEP model path.
    pub step: String,
    /// Workspace-relative STL mesh path.
    pub stl: String,
    /// Workspace-relative 2D CNC/print drawing PDF path.
    pub pdf: String,
}

/// Native KiCad 10 ECAD paths for a board target.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct EcadTargetSpec {
    /// KiCad 10 `.kicad_pro` path.
    pub project: String,
    /// Root KiCad 10 `.kicad_sch` schematic path.
    pub root_sch: String,
    /// Ordered list of all hierarchical `.kicad_sch` files (root first).
    pub sch_paths: Vec<String>,
    /// KiCad 10 `.kicad_pcb` board path.
    pub pcb: String,
    /// KiCad 10 `.kicad_dru` custom DRC rules path.
    pub dru: String,
    /// KiCad 10 `.kicad_jobset` export pipeline path.
    pub jobset: String,
    /// Populated 3D PCB `.step` export path.
    pub pcb_step: String,
    /// Optional companion switch-plate `.kicad_pcb` path (OwO Pad).
    pub switch_plate_pcb: Option<String>,
    /// Optional companion switch-plate `.step` path (OwO Pad).
    pub switch_plate_step: Option<String>,
    /// Declarative `connectivity-tests.toml` path.
    pub connectivity_tests: String,
    /// Canonical PCBWay BOM CSV path.
    pub bom_csv: String,
    /// Machine-readable KiCad 10 sign-off digest JSON path.
    pub signoff_json: String,
    /// Firmware C pin-lock header path.
    pub firmware_pin_header: String,
    /// Optional QMK `keyboard.json` pin-lock path (OwO Pad).
    pub qmk_keyboard_json: Option<String>,
    /// Locked board dimensions `[width_mm, height_mm, thickness_mm]`.
    pub pcb_dimensions_mm: [f64; 3],
}

/// Parametric `build123d` MCAD paths for a board or assembly target.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct McadTargetSpec {
    /// Parametric `build123d` Python builder script path.
    pub builder: String,
    /// Assembled `.step` B-Rep model path.
    pub assembly_step: String,
    /// Optional real-CAD `.glb` Digital Twin path (docked assembly).
    pub assembly_glb: Option<String>,
    /// Optional PCBWay CNC output directory path.
    pub pcbway_dir: Option<String>,
    /// Optional CNC aluminum shell `.step` path.
    pub shell_step: Option<String>,
    /// Optional CNC weighted base `.step` path.
    pub base_step: Option<String>,
    /// Optional polycarbonate diffuser rim `.step` path.
    pub diffuser_step: Option<String>,
    /// Optional 1018 steel magnet keeper `.step` path.
    pub keeper_step: Option<String>,
    /// Optional MJF prototype `.stl` mesh path.
    pub mjf_stl: Option<String>,
    /// Optional Gate 1 dock test coupon `.step` path.
    pub coupon_step: Option<String>,
    /// Optional MCAD sign-off JSON path.
    pub signoff_json: Option<String>,
    /// Optional per-part OBJ exports directory (docked assembly).
    pub exports_dir: Option<String>,
}

/// Read-only headless Blender 5.2 LTS verification and render scene paths.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct BlenderTargetSpec {
    /// Scene builder script path.
    pub scene_script: String,
    /// Optional studio render script path.
    pub render_script: Option<String>,
    /// Unified headless Blender runner script path.
    pub headless_runner: String,
    /// Optional CAD import bridge script path.
    pub cad_import_bridge: Option<String>,
    /// Exported components `.glb` path.
    pub components_glb: String,
    /// Exported components manifest JSON path.
    pub components_manifest: String,
}

/// Target entry in `hardware/owo-board.toml` (`owo-terminal`, `owo-pad`, or `docked`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BoardTargetSpec {
    /// Plain-English hardware display name.
    pub display_name: String,
    /// Target kind (`"board"` or `"assembly"`).
    pub kind: String,
    /// Optional PCBWay fabrication notes preset (`"terminal_v3"` or `"pad_v1"`).
    pub board_preset: Option<String>,
    /// Hardware revision label.
    pub revision: String,
    /// Optional `owo-mcad-bridge` target name (`"terminal"` or `"pad"`).
    pub mcad_target: Option<String>,
    /// Locked exterior bounding envelope `[x_mm, y_mm, z_mm]`.
    pub envelope_mm: [f64; 3],
    /// Optional coplanar diffuser rim Z bounds `[z_min_mm, z_max_mm]` (docked assembly).
    pub coplanar_diffuser_z_mm: Option<[f64; 2]>,
    /// Optional maximum allowed coplanar diffuser step in millimeters.
    pub coplanar_diffuser_max_step_mm: Option<f64>,
    /// Optional native KiCad 10 ECAD configuration (present for board targets).
    pub ecad: Option<EcadTargetSpec>,
    /// Parametric `build123d` MCAD configuration.
    pub mcad: Option<McadTargetSpec>,
    /// Headless Blender 5.2 LTS scene configuration.
    pub blender: Option<BlenderTargetSpec>,
}

/// Root document parsed from `hardware/owo-board.toml`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BoardManifest {
    /// Manifest schema version (must equal `1`).
    pub schema_version: u32,
    /// Hardware family title.
    pub family: String,
    /// Maximum combined unique passive R/C/L BOM SKUs across the family (`23`).
    pub passive_bom_max_family_skus: usize,
    /// Required custom KiCad library nickname (`"OwO-Custom-Parts"`).
    pub custom_library_name: String,
    /// Workspace-relative custom symbol library path.
    pub custom_symbol_library: String,
    /// Workspace-relative custom footprint library directory.
    pub custom_footprint_library: String,
    /// Workspace-relative 3D STEP shapes directory.
    pub custom_3dshapes_dir: String,
    /// Workspace-relative declarative release gates path.
    pub release_gates_path: String,
    /// Workspace-relative PCBWay package validator script path.
    pub pcbway_validator: String,
    /// Declarative Gate 1 `#22` hold metadata.
    pub gate1_hold: Gate1HoldSpec,
    /// Gate 1 bench fit coupons keyed by identifier.
    pub coupons: BTreeMap<String, CouponSpec>,
    /// Named hardware targets (`owo-terminal`, `owo-pad`, `docked`).
    pub targets: BTreeMap<String, BoardTargetSpec>,
}

impl BoardManifest {
    /// Looks up a target by exact name (`"owo-terminal"`, `"owo-pad"`, `"docked"`).
    pub fn target(&self, name: &str) -> Result<&BoardTargetSpec, ToolDomainError> {
        self.targets.get(name).ok_or_else(|| {
            let known: Vec<&str> = self.targets.keys().map(String::as_str).collect();
            ToolDomainError::new(
                "UNKNOWN_TARGET",
                format!(
                    "target '{name}' not found in {DEFAULT_BOARD_MANIFEST_RELPATH} (known targets: {})",
                    known.join(", ")
                ),
            )
        })
    }

    /// Looks up an ECAD board target and returns its [`EcadTargetSpec`].
    pub fn ecad_target(&self, name: &str) -> Result<&EcadTargetSpec, ToolDomainError> {
        let target = self.target(name)?;
        target.ecad.as_ref().ok_or_else(|| {
            ToolDomainError::new(
                "INVALID_TARGET",
                format!(
                    "target '{name}' in {DEFAULT_BOARD_MANIFEST_RELPATH} has no [ecad] section"
                ),
            )
        })
    }
}

/// Returns the default `hardware/owo-board.toml` path under `workspace_root`.
#[must_use]
pub fn default_board_manifest_path(workspace_root: &Path) -> PathBuf {
    workspace_root.join(DEFAULT_BOARD_MANIFEST_RELPATH)
}

/// Parses and validates a `hardware/owo-board.toml` document from UTF-8 text.
pub fn parse_board_manifest_str(toml_text: &str) -> Result<BoardManifest, ToolDomainError> {
    let manifest: BoardManifest = toml::from_str(toml_text).map_err(|err| {
        ToolDomainError::new(
            "MANIFEST_PARSE_ERROR",
            format!("failed to parse {DEFAULT_BOARD_MANIFEST_RELPATH}: {err}"),
        )
    })?;
    if manifest.schema_version != BOARD_MANIFEST_SCHEMA_VERSION {
        return Err(ToolDomainError::new(
            "MANIFEST_SCHEMA_ERROR",
            format!(
                "unsupported {DEFAULT_BOARD_MANIFEST_RELPATH} schema_version {} (expected {BOARD_MANIFEST_SCHEMA_VERSION})",
                manifest.schema_version
            ),
        ));
    }
    Ok(manifest)
}

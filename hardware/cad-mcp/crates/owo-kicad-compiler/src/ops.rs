//! Typed headless `kicad-cli` 10.x command builders, report parsers, and [`RefilledBoard`] witness.

use std::ffi::OsString;
use std::fs;
use std::path::{Path, PathBuf};

use owo_cad_fs::{atomic_write_private, ensure_private_dir};
use serde::{Deserialize, Serialize};

use crate::error::{KicadCompilerError, KicadCompilerResult};
use crate::runner::KicadRunner;

/// Exit codes accepted from `kicad-cli sch erc` and `kicad-cli pcb drc` (`0` = clean, `5` = violations).
const CHECK_ALLOWED_EXIT_CODES: [i32; 2] = [0, 5];
/// Exit code accepted from standard `kicad-cli` export and render operations (`0` only).
const EXPORT_ALLOWED_EXIT_CODES: [i32; 1] = [0];
/// Complete 11-layer PCBWay 4-layer Gerber layer list passed to `pcb export gerbers -l`.
pub const PCBWAY_FOUR_LAYER_GERBER_LIST: &str =
    "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts";

/// Single ERC violation parsed from `kicad-cli sch erc --format json`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ErcViolation {
    /// KiCad violation type identifier.
    #[serde(rename = "type", default)]
    pub violation_type: String,
    /// Human-readable violation description.
    #[serde(default)]
    pub description: String,
    /// Violation severity (`error`, `warning`, `exclusion`, `ignore`).
    #[serde(default)]
    pub severity: String,
    /// Whether this violation is excluded in the schematic.
    #[serde(default)]
    pub excluded: bool,
}

/// Per-sheet ERC results inside an [`ErcReport`].
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ErcSheetReport {
    /// Hierarchical sheet path.
    #[serde(default)]
    pub path: String,
    /// Sheet UUID path.
    #[serde(default)]
    pub uuid_path: String,
    /// Violations reported on this sheet.
    #[serde(default)]
    pub violations: Vec<ErcViolation>,
}

/// Structured report parsed from `kicad-cli sch erc --format json -o <out.json>`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ErcReport {
    /// Source schematic filename reported by KiCad.
    #[serde(default)]
    pub source: String,
    /// KiCad version string embedded in the report.
    #[serde(default)]
    pub kicad_version: String,
    /// Coordinate units (`mm`).
    #[serde(default)]
    pub coordinate_units: String,
    /// Per-sheet violation lists.
    #[serde(default)]
    pub sheets: Vec<ErcSheetReport>,
}

impl ErcReport {
    /// Returns the total count of non-excluded `error` severity ERC violations across all sheets.
    pub fn error_count(&self) -> usize {
        self.sheets
            .iter()
            .flat_map(|sheet| sheet.violations.iter())
            .filter(|v| !v.excluded && v.severity.eq_ignore_ascii_case("error"))
            .count()
    }

    /// Returns the total count of non-excluded `warning` severity ERC violations across all sheets.
    pub fn warning_count(&self) -> usize {
        self.sheets
            .iter()
            .flat_map(|sheet| sheet.violations.iter())
            .filter(|v| !v.excluded && v.severity.eq_ignore_ascii_case("warning"))
            .count()
    }

    /// Returns `true` when zero non-excluded ERC errors were reported.
    pub fn is_clean(&self) -> bool {
        self.error_count() == 0
    }
}

/// Single DRC violation parsed from `kicad-cli pcb drc --format json`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct DrcViolation {
    /// KiCad DRC violation type identifier.
    #[serde(rename = "type", default)]
    pub violation_type: String,
    /// Human-readable violation description.
    #[serde(default)]
    pub description: String,
    /// Violation severity (`error`, `warning`, `exclusion`, `ignore`).
    #[serde(default)]
    pub severity: String,
    /// Whether this violation is excluded in the board.
    #[serde(default)]
    pub excluded: bool,
}

/// Structured report parsed from `kicad-cli pcb drc --format json -o <out.json>`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct DrcReport {
    /// Source PCB filename reported by KiCad.
    #[serde(default)]
    pub source: String,
    /// KiCad version string embedded in the report.
    #[serde(default)]
    pub kicad_version: String,
    /// Coordinate units (`mm`).
    #[serde(default)]
    pub coordinate_units: String,
    /// General DRC violations.
    #[serde(default)]
    pub violations: Vec<DrcViolation>,
    /// Unconnected net item violations.
    #[serde(default)]
    pub unconnected_items: Vec<DrcViolation>,
    /// Schematic parity violations (`--schematic-parity`).
    #[serde(default)]
    pub schematic_parity: Vec<DrcViolation>,
}

impl DrcReport {
    /// Returns an iterator over every violation across DRC, unconnected items, and schematic parity.
    fn all_violations(&self) -> impl Iterator<Item = &DrcViolation> {
        self.violations
            .iter()
            .chain(self.unconnected_items.iter())
            .chain(self.schematic_parity.iter())
    }

    /// Returns the total count of non-excluded `error` severity violations across DRC, unconnected items, and schematic parity.
    pub fn error_count(&self) -> usize {
        self.all_violations()
            .filter(|v| !v.excluded && v.severity.eq_ignore_ascii_case("error"))
            .count()
    }

    /// Returns the total count of non-excluded `warning` severity violations across DRC, unconnected items, and schematic parity.
    pub fn warning_count(&self) -> usize {
        self.all_violations()
            .filter(|v| !v.excluded && v.severity.eq_ignore_ascii_case("warning"))
            .count()
    }

    /// Returns the count of non-excluded unconnected items.
    pub fn unconnected_count(&self) -> usize {
        self.unconnected_items
            .iter()
            .filter(|v| !v.excluded)
            .count()
    }

    /// Returns `true` when zero non-excluded DRC errors, unconnected errors, or parity errors exist.
    pub fn is_clean(&self) -> bool {
        self.error_count() == 0
    }
}

/// Compile-time witness token proving `pcb drc --refill-zones --save-board` completed on a board.
///
/// `kicad-cli pcb export step/glb` and `pcb render` do NOT refill copper zones on their own, so
/// every 3D, render, and PCBWay CAM export requires a [`RefilledBoard`] produced exclusively by
/// [`KicadRunner::run_pcb_drc`] with `save_board = true` (or [`KicadRunner::refill_board_for_export`]).
///
/// Direct construction outside `owo-kicad-compiler` is impossible because fields are private:
///
/// ```compile_fail
/// use std::path::PathBuf;
/// use owo_kicad_compiler::{DrcReport, RefilledBoard};
///
/// let _forged = RefilledBoard {
///     pcb_path: PathBuf::from("board.kicad_pcb"),
///     drc_report: DrcReport {
///         source: String::new(),
///         kicad_version: String::new(),
///         coordinate_units: String::new(),
///         violations: Vec::new(),
///         unconnected_items: Vec::new(),
///         schematic_parity: Vec::new(),
///     },
/// };
/// ```
#[derive(Debug, Clone)]
pub struct RefilledBoard {
    /// Canonical path to the saved PCB whose copper zones were refilled.
    pcb_path: PathBuf,
    /// DRC report captured during the `--refill-zones --save-board` pass.
    drc_report: DrcReport,
}

impl RefilledBoard {
    /// Returns the path of the board whose zones were refilled and saved.
    pub fn pcb_path(&self) -> &Path {
        &self.pcb_path
    }

    /// Returns the DRC report captured while refilling zones.
    pub fn drc_report(&self) -> &DrcReport {
        &self.drc_report
    }

    /// Fails closed if the witness's DRC report contains any non-excluded error violations.
    pub fn require_clean_drc(&self) -> KicadCompilerResult<()> {
        let errors = self.drc_report.error_count();
        if errors > 0 {
            return Err(KicadCompilerError::InvalidInput {
                reason: format!(
                    "refilled board `{}` has {errors} non-excluded DRC error(s)",
                    self.pcb_path.display()
                ),
            });
        }
        Ok(())
    }
}

/// Output returned by [`KicadRunner::run_pcb_drc`].
#[derive(Debug, Clone)]
pub struct DrcRunOutput {
    /// Parsed structured JSON DRC report.
    pub report: DrcReport,
    /// Witness token populated ONLY when `save_board == true`.
    pub refilled_board: Option<RefilledBoard>,
    /// Actual `kicad-cli` exit code (`0` = clean, `5` = violations).
    pub exit_code: i32,
}

/// Raw Gerber and Excellon drill output paths produced before PCBWay normalization.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GerbersAndDrillOutput {
    /// Directory containing raw `--no-protel-ext` Gerber files.
    pub gerber_dir: PathBuf,
    /// Directory containing raw Excellon drill files and optional drill report.
    pub drill_dir: PathBuf,
    /// Path to generated drill hit report (`*-drl_rpt.txt`), when emitted.
    pub drill_report_path: Option<PathBuf>,
}

/// Options controlling `kicad-cli sch export bom` fields and grouping.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BomExportOptions {
    /// Comma-separated KiCad symbol fields to export.
    pub fields: String,
    /// Comma-separated CSV column labels matching `fields`.
    pub labels: String,
    /// Comma-separated fields used for row grouping.
    pub group_by: String,
    /// Whether to pass `--exclude-dnp`.
    pub exclude_dnp: bool,
}

impl Default for BomExportOptions {
    fn default() -> Self {
        Self {
            fields: "Reference,Value,Footprint,Manufacturer,MPN,Description,MountType,QUANTITY,DNP"
                .to_owned(),
            labels: "Designator,Value,Package,Manufacturer,MPN,Description,Type,Qty,DNP".to_owned(),
            group_by: "Value,Footprint,MPN,MountType,DNP".to_owned(),
            exclude_dnp: false,
        }
    }
}

/// Board face for Assembly PDF plots.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum AssemblySide {
    /// Front assembly plot (`F.Fab,F.Silkscreen,Edge.Cuts`).
    Top,
    /// Mirrored back assembly plot (`B.Fab,B.Silkscreen,Edge.Cuts`).
    Bottom,
}

/// Paths of exported vector PDFs (`Assembly-Top.pdf`, `Assembly-Bottom.pdf`, optional schematic).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ExportedPdfs {
    /// Top-side assembly and polarity drawing PDF.
    pub assembly_top: PathBuf,
    /// Mirrored bottom-side assembly and polarity drawing PDF.
    pub assembly_bottom: PathBuf,
    /// Optional schematic vector PDF when a `.kicad_sch` path was provided.
    pub schematic: Option<PathBuf>,
}

/// Camera viewpoint for `kicad-cli pcb render`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RenderSide {
    /// Top face (`+Z`).
    Top,
    /// Bottom face (`-Z`).
    Bottom,
    /// Left side (`-X`).
    Left,
    /// Right side (`+X`).
    Right,
    /// Front side (`-Y`).
    Front,
    /// Back side (`+Y`).
    Back,
}

impl RenderSide {
    /// Returns the exact CLI value accepted by `kicad-cli pcb render --side`.
    pub const fn as_cli_str(self) -> &'static str {
        match self {
            Self::Top => "top",
            Self::Bottom => "bottom",
            Self::Left => "left",
            Self::Right => "right",
            Self::Front => "front",
            Self::Back => "back",
        }
    }
}

/// Quality preset for `kicad-cli pcb render`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RenderQuality {
    /// Fast basic render.
    Basic,
    /// High-quality raytraced render.
    High,
}

impl RenderQuality {
    /// Returns the exact CLI value accepted by `kicad-cli pcb render --quality`.
    pub const fn as_cli_str(self) -> &'static str {
        match self {
            Self::Basic => "basic",
            Self::High => "high",
        }
    }
}

/// Options for headless `kicad-cli pcb render`.
#[derive(Debug, Clone, PartialEq)]
pub struct RenderBoardOptions {
    /// Output image width in pixels.
    pub width: u32,
    /// Output image height in pixels.
    pub height: u32,
    /// Camera side preset.
    pub side: RenderSide,
    /// Render quality preset.
    pub quality: RenderQuality,
    /// Background mode (`default`, `transparent`, or `opaque`).
    pub background: String,
    /// Whether to use perspective projection.
    pub perspective: bool,
    /// Whether to render floor shadows.
    pub floor: bool,
    /// Optional camera zoom factor.
    pub zoom: Option<f64>,
    /// Optional Euler rotation angles (`"X,Y,Z"`).
    pub rotate: Option<String>,
}

impl Default for RenderBoardOptions {
    fn default() -> Self {
        Self {
            width: 1280,
            height: 720,
            side: RenderSide::Top,
            quality: RenderQuality::Basic,
            background: "transparent".to_owned(),
            perspective: false,
            floor: false,
            zoom: None,
            rotate: None,
        }
    }
}

/// Structured board statistics report parsed from `kicad-cli pcb export stats --format json`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BoardStatsReport {
    /// Raw structured JSON object emitted by `kicad-cli pcb export stats --format json`.
    pub raw: serde_json::Value,
}

/// Builds exact CLI args for `kicad-cli sch erc --severity-all --format json --units mm -o <out.json> <sch>`.
pub fn build_sch_erc_args(sch_path: &Path, output_json: &Path) -> Vec<OsString> {
    vec![
        OsString::from("sch"),
        OsString::from("erc"),
        OsString::from("--severity-all"),
        OsString::from("--format"),
        OsString::from("json"),
        OsString::from("--units"),
        OsString::from("mm"),
        OsString::from("-o"),
        output_json.as_os_str().to_os_string(),
        sch_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli sch export netlist --format kicadsexpr -o <out.net> <sch>`.
pub fn build_sch_netlist_args(sch_path: &Path, output_net: &Path) -> Vec<OsString> {
    vec![
        OsString::from("sch"),
        OsString::from("export"),
        OsString::from("netlist"),
        OsString::from("--format"),
        OsString::from("kicadsexpr"),
        OsString::from("-o"),
        output_net.as_os_str().to_os_string(),
        sch_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli pcb drc --refill-zones [--save-board] --schematic-parity
/// --all-track-errors --severity-all --format json --units mm -o <out.json> <pcb>`.
pub fn build_pcb_drc_args(pcb_path: &Path, output_json: &Path, save_board: bool) -> Vec<OsString> {
    let mut args = vec![
        OsString::from("pcb"),
        OsString::from("drc"),
        OsString::from("--refill-zones"),
    ];
    if save_board {
        args.push(OsString::from("--save-board"));
    }
    args.extend([
        OsString::from("--schematic-parity"),
        OsString::from("--all-track-errors"),
        OsString::from("--severity-all"),
        OsString::from("--format"),
        OsString::from("json"),
        OsString::from("--units"),
        OsString::from("mm"),
        OsString::from("-o"),
        output_json.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]);
    args
}

/// Builds exact CLI args for `kicad-cli pcb export gerbers` (`--no-protel-ext` + 11 PCBWay layers).
pub fn build_export_gerbers_args(pcb_path: &Path, output_dir: &Path) -> Vec<OsString> {
    vec![
        OsString::from("pcb"),
        OsString::from("export"),
        OsString::from("gerbers"),
        OsString::from("--no-protel-ext"),
        OsString::from("--use-drill-file-origin"),
        OsString::from("--precision"),
        OsString::from("6"),
        OsString::from("--subtract-soldermask"),
        OsString::from("--no-x2"),
        OsString::from("--check-zones"),
        OsString::from("-l"),
        OsString::from(PCBWAY_FOUR_LAYER_GERBER_LIST),
        OsString::from("-o"),
        output_dir.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli pcb export drill` (Excellon mm, separate PTH/NPTH, report).
pub fn build_export_drill_args(pcb_path: &Path, output_dir: &Path) -> Vec<OsString> {
    vec![
        OsString::from("pcb"),
        OsString::from("export"),
        OsString::from("drill"),
        OsString::from("--format"),
        OsString::from("excellon"),
        OsString::from("--drill-origin"),
        OsString::from("plot"),
        OsString::from("--excellon-units"),
        OsString::from("mm"),
        OsString::from("--excellon-zeros-format"),
        OsString::from("decimal"),
        OsString::from("--excellon-oval-format"),
        OsString::from("alternate"),
        OsString::from("--excellon-separate-th"),
        OsString::from("--generate-report"),
        OsString::from("-o"),
        output_dir.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli pcb export pos` (`--units mm`, omitting `--smd-only` so
/// Hybrid parts such as `GCT USB4105-GF-A` are never dropped).
pub fn build_export_pos_args(pcb_path: &Path, output_csv: &Path) -> Vec<OsString> {
    vec![
        OsString::from("pcb"),
        OsString::from("export"),
        OsString::from("pos"),
        OsString::from("--format"),
        OsString::from("csv"),
        OsString::from("--units"),
        OsString::from("mm"),
        OsString::from("--side"),
        OsString::from("both"),
        OsString::from("--use-drill-file-origin"),
        OsString::from("--exclude-dnp"),
        OsString::from("-o"),
        output_csv.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli sch export bom` with range collapsing disabled.
pub fn build_export_bom_args(
    sch_path: &Path,
    output_csv: &Path,
    options: &BomExportOptions,
) -> Vec<OsString> {
    let mut args = vec![
        OsString::from("sch"),
        OsString::from("export"),
        OsString::from("bom"),
        OsString::from("--fields"),
        OsString::from(&options.fields),
        OsString::from("--labels"),
        OsString::from(&options.labels),
        OsString::from("--ref-delimiter"),
        OsString::from(","),
        // Empty range delimiter prevents KiCad from collapsing `R1,R2,R3` into `R1-R3`.
        OsString::from("--ref-range-delimiter"),
        OsString::from(""),
    ];
    if !options.group_by.is_empty() {
        args.push(OsString::from("--group-by"));
        args.push(OsString::from(&options.group_by));
    }
    if options.exclude_dnp {
        args.push(OsString::from("--exclude-dnp"));
    }
    args.extend([
        OsString::from("-o"),
        output_csv.as_os_str().to_os_string(),
        sch_path.as_os_str().to_os_string(),
    ]);
    args
}

/// Builds exact CLI args for `kicad-cli sch export pdf -o <out.pdf> <sch>`.
pub fn build_export_sch_pdf_args(sch_path: &Path, output_pdf: &Path) -> Vec<OsString> {
    vec![
        OsString::from("sch"),
        OsString::from("export"),
        OsString::from("pdf"),
        OsString::from("-o"),
        output_pdf.as_os_str().to_os_string(),
        sch_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli pcb export pdf` (single-file Top or mirrored Bottom Assembly PDF).
pub fn build_export_pcb_assembly_pdf_args(
    pcb_path: &Path,
    output_pdf: &Path,
    side: AssemblySide,
) -> Vec<OsString> {
    let layers = match side {
        AssemblySide::Top => "F.Fab,F.Silkscreen,Edge.Cuts",
        AssemblySide::Bottom => "B.Fab,B.Silkscreen,Edge.Cuts",
    };
    let mut args = vec![
        OsString::from("pcb"),
        OsString::from("export"),
        OsString::from("pdf"),
        OsString::from("--mode-single"),
        OsString::from("--layers"),
        OsString::from(layers),
        OsString::from("--sketch-pads-on-fab-layers"),
        OsString::from("--crossout-DNP-footprints-on-fab-layers"),
        OsString::from("--check-zones"),
    ];
    if matches!(side, AssemblySide::Bottom) {
        args.push(OsString::from("--mirror"));
    }
    args.extend([
        OsString::from("-o"),
        output_pdf.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]);
    args
}

/// Builds exact CLI args for `kicad-cli pcb export step`.
pub fn build_export_step_args(pcb_path: &Path, output_step: &Path) -> Vec<OsString> {
    vec![
        OsString::from("pcb"),
        OsString::from("export"),
        OsString::from("step"),
        OsString::from("--force"),
        OsString::from("--subst-models"),
        OsString::from("--drill-origin"),
        OsString::from("--no-dnp"),
        OsString::from("--include-tracks"),
        OsString::from("--include-pads"),
        OsString::from("--include-zones"),
        OsString::from("-o"),
        output_step.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli pcb export glb` (STEP flags + soldermask, silkscreen, via cuts).
pub fn build_export_glb_args(pcb_path: &Path, output_glb: &Path) -> Vec<OsString> {
    vec![
        OsString::from("pcb"),
        OsString::from("export"),
        OsString::from("glb"),
        OsString::from("--force"),
        OsString::from("--subst-models"),
        OsString::from("--drill-origin"),
        OsString::from("--no-dnp"),
        OsString::from("--include-tracks"),
        OsString::from("--include-pads"),
        OsString::from("--include-zones"),
        OsString::from("--include-soldermask"),
        OsString::from("--include-silkscreen"),
        OsString::from("--cut-vias-in-body"),
        OsString::from("-o"),
        output_glb.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli pcb render`.
pub fn build_render_board_args(
    pcb_path: &Path,
    output_image: &Path,
    options: &RenderBoardOptions,
) -> Vec<OsString> {
    let mut args = vec![
        OsString::from("pcb"),
        OsString::from("render"),
        OsString::from("--width"),
        OsString::from(options.width.to_string()),
        OsString::from("--height"),
        OsString::from(options.height.to_string()),
        OsString::from("--side"),
        OsString::from(options.side.as_cli_str()),
        OsString::from("--quality"),
        OsString::from(options.quality.as_cli_str()),
        OsString::from("--use-board-stackup-colors"),
    ];
    if !options.background.is_empty() {
        args.push(OsString::from("--background"));
        args.push(OsString::from(&options.background));
    }
    if options.perspective {
        args.push(OsString::from("--perspective"));
    }
    if options.floor {
        args.push(OsString::from("--floor"));
    }
    if let Some(zoom) = options.zoom {
        args.push(OsString::from("--zoom"));
        args.push(OsString::from(zoom.to_string()));
    }
    if let Some(rotate) = &options.rotate {
        args.push(OsString::from("--rotate"));
        args.push(OsString::from(rotate));
    }
    args.extend([
        OsString::from("-o"),
        output_image.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]);
    args
}

/// Builds exact CLI args for `kicad-cli pcb export stats --format json --units mm -o <out.json> <pcb>`.
pub fn build_export_stats_args(pcb_path: &Path, output_json: &Path) -> Vec<OsString> {
    vec![
        OsString::from("pcb"),
        OsString::from("export"),
        OsString::from("stats"),
        OsString::from("--format"),
        OsString::from("json"),
        OsString::from("--units"),
        OsString::from("mm"),
        OsString::from("-o"),
        output_json.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]
}

/// Builds exact CLI args for `kicad-cli pcb export ipcd356 -o <out.d356> <pcb>`.
pub fn build_export_ipcd356_args(pcb_path: &Path, output_d356: &Path) -> Vec<OsString> {
    vec![
        OsString::from("pcb"),
        OsString::from("export"),
        OsString::from("ipcd356"),
        OsString::from("-o"),
        output_d356.as_os_str().to_os_string(),
        pcb_path.as_os_str().to_os_string(),
    ]
}

/// Validates that an input KiCad file exists as a regular file and returns its canonical path.
fn ensure_input_file(path: &Path, label: &str) -> KicadCompilerResult<PathBuf> {
    if !path.is_file() {
        return Err(KicadCompilerError::InvalidInput {
            reason: format!(
                "{label} does not exist or is not a regular file: `{}`",
                path.display()
            ),
        });
    }
    fs::canonicalize(path).map_err(|source| KicadCompilerError::Io {
        context: "canonicalize KiCad input file",
        source,
    })
}

/// Stages an isolated read-only copy of `pcb_path` and its sibling project files (`.kicad_sch`,
/// `.kicad_pro`, `.kicad_dru`, and `${KIPRJMOD}`-resolved library tables) inside `stage_dir` so
/// `run_pcb_drc(..., save_board = false)` never touches workspace files while preserving
/// `--schematic-parity` and custom `.kicad_dru` rule checks.
fn stage_readonly_pcb_copy(pcb_path: &Path, stage_dir: &Path) -> KicadCompilerResult<PathBuf> {
    let filename = pcb_path
        .file_name()
        .ok_or_else(|| KicadCompilerError::InvalidInput {
            reason: format!("PCB path `{}` has no filename", pcb_path.display()),
        })?;
    let stem = pcb_path
        .file_stem()
        .and_then(|s| s.to_str())
        .ok_or_else(|| KicadCompilerError::InvalidInput {
            reason: format!("PCB path `{}` has no valid UTF-8 stem", pcb_path.display()),
        })?;
    let parent_dir = pcb_path
        .parent()
        .ok_or_else(|| KicadCompilerError::InvalidInput {
            reason: format!("PCB path `{}` has no parent directory", pcb_path.display()),
        })?;

    let pcb_bytes = fs::read(pcb_path).map_err(|source| KicadCompilerError::Io {
        context: "read PCB for isolated read-only DRC copy",
        source,
    })?;
    let staged_pcb = atomic_write_private(stage_dir, Path::new(filename), &pcb_bytes)?;

    for ext in ["kicad_sch", "kicad_pro", "kicad_dru"] {
        let sibling_name = format!("{stem}.{ext}");
        let sibling_src = parent_dir.join(&sibling_name);
        if sibling_src.is_file() {
            let bytes = fs::read(&sibling_src).map_err(|source| KicadCompilerError::Io {
                context: "read sibling KiCad project file for isolated DRC copy",
                source,
            })?;
            atomic_write_private(stage_dir, Path::new(&sibling_name), &bytes)?;
        }
    }

    let parent_str = parent_dir.to_string_lossy();
    for table_name in ["sym-lib-table", "fp-lib-table"] {
        let table_src = parent_dir.join(table_name);
        if table_src.is_file() {
            let text = fs::read_to_string(&table_src).map_err(|source| KicadCompilerError::Io {
                context: "read KiCad library table for isolated DRC copy",
                source,
            })?;
            // Resolve `${KIPRJMOD}` against the canonical source project directory so read-only
            // staged DRC still finds custom symbols/footprints without copying large libraries.
            let rewritten = text.replace("${KIPRJMOD}", &parent_str);
            atomic_write_private(stage_dir, Path::new(table_name), rewritten.as_bytes())?;
        }
    }

    Ok(staged_pcb)
}

impl KicadRunner {
    /// Runs `kicad-cli sch erc` and parses structured JSON strictly from `-o <staged.json>`,
    /// cleanly handling exit code `5` (violations present) and ignoring stderr noise.
    pub fn run_sch_erc(&self, sch_path: &Path) -> KicadCompilerResult<ErcReport> {
        let canonical_sch = ensure_input_file(sch_path, "schematic file")?;
        let staged = self.create_staged_dir("kicad-erc")?;
        let report_filename = Path::new("erc-report.json");
        let report_path = staged.path().join(report_filename);
        let args = build_sch_erc_args(&canonical_sch, &report_path);

        self.run_serialized(
            "sch erc",
            &args,
            canonical_sch.parent(),
            &CHECK_ALLOWED_EXIT_CODES,
        )?;
        self.read_staged_json(staged.path(), report_filename, "sch erc")
    }

    /// Exports a KiCad S-expression netlist from `sch_path` and commits it atomically to `output_net`.
    pub fn export_sch_netlist(
        &self,
        sch_path: &Path,
        output_net: &Path,
    ) -> KicadCompilerResult<PathBuf> {
        let canonical_sch = ensure_input_file(sch_path, "schematic file")?;
        let staged = self.create_staged_dir("kicad-netlist")?;
        let staged_name = Path::new("netlist.net");
        let staged_out = staged.path().join(staged_name);
        let args = build_sch_netlist_args(&canonical_sch, &staged_out);

        self.run_serialized(
            "sch export netlist",
            &args,
            canonical_sch.parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let bytes =
            self.read_staged_output_bytes(staged.path(), staged_name, "sch export netlist")?;
        self.commit_output_file(output_net, &bytes)
    }

    /// Runs `kicad-cli pcb drc --refill-zones [--save-board] --schematic-parity --all-track-errors
    /// --severity-all --format json --units mm`.
    ///
    /// When `save_board == false`, runs on an isolated staged copy so workspace files remain
    /// untouched and returns `refilled_board: None`.
    /// When `save_board == true`, refills and saves `pcb_path` and returns `refilled_board: Some(RefilledBoard)`.
    pub fn run_pcb_drc(
        &self,
        pcb_path: &Path,
        save_board: bool,
    ) -> KicadCompilerResult<DrcRunOutput> {
        let canonical_pcb = ensure_input_file(pcb_path, "PCB file")?;
        let staged = self.create_staged_dir("kicad-drc")?;
        let report_filename = Path::new("drc-report.json");
        let report_path = staged.path().join(report_filename);

        let target_pcb = if save_board {
            canonical_pcb.clone()
        } else {
            let copy_dir = ensure_private_dir(&staged.path().join("readonly-board"))?;
            stage_readonly_pcb_copy(&canonical_pcb, &copy_dir)?
        };

        let args = build_pcb_drc_args(&target_pcb, &report_path, save_board);
        let output = self.run_serialized(
            "pcb drc",
            &args,
            target_pcb.parent(),
            &CHECK_ALLOWED_EXIT_CODES,
        )?;
        let report: DrcReport = self.read_staged_json(staged.path(), report_filename, "pcb drc")?;

        let refilled_board = if save_board {
            Some(RefilledBoard {
                pcb_path: canonical_pcb,
                drc_report: report.clone(),
            })
        } else {
            None
        };

        Ok(DrcRunOutput {
            report,
            refilled_board,
            exit_code: output.exit_code.unwrap_or(0),
        })
    }

    /// Convenience wrapper running `pcb drc --refill-zones --save-board` and returning the
    /// [`RefilledBoard`] witness required by 3D, render, and CAM exports.
    pub fn refill_board_for_export(&self, pcb_path: &Path) -> KicadCompilerResult<RefilledBoard> {
        let run = self.run_pcb_drc(pcb_path, true)?;
        run.refilled_board
            .ok_or_else(|| KicadCompilerError::InvalidInput {
                reason: "save_board=true did not produce a RefilledBoard witness".to_owned(),
            })
    }

    /// Exports raw `--no-protel-ext` Gerbers and Excellon drill files for a [`RefilledBoard`].
    pub fn export_gerbers_and_drill(
        &self,
        board: &RefilledBoard,
        gerber_dir: &Path,
        drill_dir: &Path,
    ) -> KicadCompilerResult<GerbersAndDrillOutput> {
        let canonical_gerber_dir = ensure_private_dir(gerber_dir)?;
        let canonical_drill_dir = ensure_private_dir(drill_dir)?;

        let gerber_args = build_export_gerbers_args(board.pcb_path(), &canonical_gerber_dir);
        self.run_serialized(
            "pcb export gerbers",
            &gerber_args,
            board.pcb_path().parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;

        let drill_args = build_export_drill_args(board.pcb_path(), &canonical_drill_dir);
        self.run_serialized(
            "pcb export drill",
            &drill_args,
            board.pcb_path().parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;

        let mut drill_report_path = None;
        for entry in
            fs::read_dir(&canonical_drill_dir).map_err(|source| KicadCompilerError::Io {
                context: "scan drill export directory",
                source,
            })?
        {
            let entry = entry.map_err(|source| KicadCompilerError::Io {
                context: "read drill export directory entry",
                source,
            })?;
            let path = entry.path();
            if path.is_file()
                && path
                    .file_name()
                    .and_then(|n| n.to_str())
                    .is_some_and(|name| name.to_ascii_lowercase().ends_with("-drl_rpt.txt"))
            {
                drill_report_path = Some(path);
                break;
            }
        }

        Ok(GerbersAndDrillOutput {
            gerber_dir: canonical_gerber_dir,
            drill_dir: canonical_drill_dir,
            drill_report_path,
        })
    }

    /// Exports raw millimeter CSV position data (`--units mm`, omitting `--smd-only`) for a [`RefilledBoard`].
    pub fn export_pos_raw(
        &self,
        board: &RefilledBoard,
        output_csv: &Path,
    ) -> KicadCompilerResult<PathBuf> {
        let staged = self.create_staged_dir("kicad-pos")?;
        let staged_name = Path::new("pos-raw.csv");
        let staged_out = staged.path().join(staged_name);
        let args = build_export_pos_args(board.pcb_path(), &staged_out);

        self.run_serialized(
            "pcb export pos",
            &args,
            board.pcb_path().parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let bytes = self.read_staged_output_bytes(staged.path(), staged_name, "pcb export pos")?;
        self.commit_output_file(output_csv, &bytes)
    }

    /// Exports a raw CSV BOM from `sch_path` using `options`.
    pub fn export_bom_raw(
        &self,
        sch_path: &Path,
        output_csv: &Path,
        options: &BomExportOptions,
    ) -> KicadCompilerResult<PathBuf> {
        let canonical_sch = ensure_input_file(sch_path, "schematic file")?;
        let staged = self.create_staged_dir("kicad-bom")?;
        let staged_name = Path::new("bom-raw.csv");
        let staged_out = staged.path().join(staged_name);
        let args = build_export_bom_args(&canonical_sch, &staged_out, options);

        self.run_serialized(
            "sch export bom",
            &args,
            canonical_sch.parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let bytes = self.read_staged_output_bytes(staged.path(), staged_name, "sch export bom")?;
        self.commit_output_file(output_csv, &bytes)
    }

    /// Exports Top and mirrored Bottom Assembly PDFs (plus optional Schematic PDF) for a [`RefilledBoard`].
    pub fn export_pdfs(
        &self,
        board: &RefilledBoard,
        sch_path: Option<&Path>,
        out_dir: &Path,
        prefix: &str,
    ) -> KicadCompilerResult<ExportedPdfs> {
        validate_prefix(prefix)?;
        let canonical_out = ensure_private_dir(out_dir)?;
        let staged = self.create_staged_dir("kicad-pdfs")?;

        let top_staged_name = Path::new("assembly-top.pdf");
        let top_staged = staged.path().join(top_staged_name);
        let top_args =
            build_export_pcb_assembly_pdf_args(board.pcb_path(), &top_staged, AssemblySide::Top);
        self.run_serialized(
            "pcb export pdf (top)",
            &top_args,
            board.pcb_path().parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let top_bytes =
            self.read_staged_output_bytes(staged.path(), top_staged_name, "pcb export pdf (top)")?;
        let assembly_top = atomic_write_private(
            &canonical_out,
            format!("{prefix}-Assembly-Top.pdf"),
            &top_bytes,
        )?;

        let bot_staged_name = Path::new("assembly-bottom.pdf");
        let bot_staged = staged.path().join(bot_staged_name);
        let bot_args =
            build_export_pcb_assembly_pdf_args(board.pcb_path(), &bot_staged, AssemblySide::Bottom);
        self.run_serialized(
            "pcb export pdf (bottom)",
            &bot_args,
            board.pcb_path().parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let bot_bytes = self.read_staged_output_bytes(
            staged.path(),
            bot_staged_name,
            "pcb export pdf (bottom)",
        )?;
        let assembly_bottom = atomic_write_private(
            &canonical_out,
            format!("{prefix}-Assembly-Bottom.pdf"),
            &bot_bytes,
        )?;

        let schematic = match sch_path {
            Some(sch) => {
                let canonical_sch = ensure_input_file(sch, "schematic file")?;
                let sch_staged_name = Path::new("schematic.pdf");
                let sch_staged = staged.path().join(sch_staged_name);
                let sch_args = build_export_sch_pdf_args(&canonical_sch, &sch_staged);
                self.run_serialized(
                    "sch export pdf",
                    &sch_args,
                    canonical_sch.parent(),
                    &EXPORT_ALLOWED_EXIT_CODES,
                )?;
                let sch_bytes = self.read_staged_output_bytes(
                    staged.path(),
                    sch_staged_name,
                    "sch export pdf",
                )?;
                Some(atomic_write_private(
                    &canonical_out,
                    format!("{prefix}-Schematic.pdf"),
                    &sch_bytes,
                )?)
            }
            None => None,
        };

        Ok(ExportedPdfs {
            assembly_top,
            assembly_bottom,
            schematic,
        })
    }

    /// Exports a 3D STEP model from a [`RefilledBoard`] and commits it atomically to `output_step`.
    pub fn export_step(
        &self,
        board: &RefilledBoard,
        output_step: &Path,
    ) -> KicadCompilerResult<PathBuf> {
        let staged = self.create_staged_dir("kicad-step")?;
        let staged_name = Path::new("board.step");
        let staged_out = staged.path().join(staged_name);
        let args = build_export_step_args(board.pcb_path(), &staged_out);

        self.run_serialized(
            "pcb export step",
            &args,
            board.pcb_path().parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let bytes = self.read_staged_output_bytes(staged.path(), staged_name, "pcb export step")?;
        self.commit_output_file(output_step, &bytes)
    }

    /// Exports a 3D GLB model from a [`RefilledBoard`] and commits it atomically to `output_glb`.
    pub fn export_glb(
        &self,
        board: &RefilledBoard,
        output_glb: &Path,
    ) -> KicadCompilerResult<PathBuf> {
        let staged = self.create_staged_dir("kicad-glb")?;
        let staged_name = Path::new("board.glb");
        let staged_out = staged.path().join(staged_name);
        let args = build_export_glb_args(board.pcb_path(), &staged_out);

        self.run_serialized(
            "pcb export glb",
            &args,
            board.pcb_path().parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let bytes = self.read_staged_output_bytes(staged.path(), staged_name, "pcb export glb")?;
        self.commit_output_file(output_glb, &bytes)
    }

    /// Renders a 3D PNG/JPEG image from a [`RefilledBoard`] and commits it atomically to `output_image`.
    pub fn render_board(
        &self,
        board: &RefilledBoard,
        output_image: &Path,
        options: &RenderBoardOptions,
    ) -> KicadCompilerResult<PathBuf> {
        let staged = self.create_staged_dir("kicad-render")?;
        let ext = output_image
            .extension()
            .and_then(|e| e.to_str())
            .filter(|e| {
                e.eq_ignore_ascii_case("png")
                    || e.eq_ignore_ascii_case("jpg")
                    || e.eq_ignore_ascii_case("jpeg")
            })
            .unwrap_or("png");
        let staged_filename = format!("render.{ext}");
        let staged_name = Path::new(&staged_filename);
        let staged_out = staged.path().join(staged_name);
        let args = build_render_board_args(board.pcb_path(), &staged_out, options);

        self.run_serialized(
            "pcb render",
            &args,
            board.pcb_path().parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let bytes = self.read_staged_output_bytes(staged.path(), staged_name, "pcb render")?;
        self.commit_output_file(output_image, &bytes)
    }

    /// Exports structured JSON board statistics from `-o <staged.json>`.
    pub fn export_stats(&self, pcb_path: &Path) -> KicadCompilerResult<BoardStatsReport> {
        let canonical_pcb = ensure_input_file(pcb_path, "PCB file")?;
        let staged = self.create_staged_dir("kicad-stats")?;
        let staged_name = Path::new("board-stats.json");
        let staged_out = staged.path().join(staged_name);
        let args = build_export_stats_args(&canonical_pcb, &staged_out);

        self.run_serialized(
            "pcb export stats",
            &args,
            canonical_pcb.parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let raw: serde_json::Value =
            self.read_staged_json(staged.path(), staged_name, "pcb export stats")?;
        Ok(BoardStatsReport { raw })
    }

    /// Exports an IPC-D-356 netlist file and commits it atomically to `output_d356`.
    pub fn export_ipcd356(
        &self,
        pcb_path: &Path,
        output_d356: &Path,
    ) -> KicadCompilerResult<PathBuf> {
        let canonical_pcb = ensure_input_file(pcb_path, "PCB file")?;
        let staged = self.create_staged_dir("kicad-ipcd356")?;
        let staged_name = Path::new("board.d356");
        let staged_out = staged.path().join(staged_name);
        let args = build_export_ipcd356_args(&canonical_pcb, &staged_out);

        self.run_serialized(
            "pcb export ipcd356",
            &args,
            canonical_pcb.parent(),
            &EXPORT_ALLOWED_EXIT_CODES,
        )?;
        let bytes =
            self.read_staged_output_bytes(staged.path(), staged_name, "pcb export ipcd356")?;
        self.commit_output_file(output_d356, &bytes)
    }
}

/// Validates that a release filename prefix is a non-empty safe single path fragment.
pub(crate) fn validate_prefix(prefix: &str) -> KicadCompilerResult<()> {
    if prefix.is_empty()
        || prefix == "."
        || prefix == ".."
        || prefix.contains(['/', '\\'])
        || prefix.chars().any(char::is_control)
    {
        return Err(KicadCompilerError::InvalidInput {
            reason: format!("invalid output filename prefix `{prefix}`"),
        });
    }
    Ok(())
}

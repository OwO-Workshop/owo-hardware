//! Isolated headless `uv --offline` process orchestration for `mcad_bridge.py` and `bambu_3mf.py`.

use std::ffi::{OsStr, OsString};
use std::path::{Path, PathBuf};
use std::time::Duration;

use owo_cad_fs::{CadFsError, ProcessSpec, run_isolated_process};
use serde::Deserialize;
use serde::de::DeserializeOwned;

use crate::error::{McadBridgeError, McadBridgeResult};
use crate::types::{
    BambuPlateReport, BambuPlateRequest, BrepClashReport, BrepClashRequest, BuildMcadReport,
    BuildMcadRequest, InspectStepRequest, StepInspectReport, StepToGlbReport, StepToGlbRequest,
};

/// Default wall-clock timeout for headless OpenCASCADE / `build123d` bridge calls (5 minutes).
pub const DEFAULT_BRIDGE_TIMEOUT: Duration = Duration::from_secs(300);
/// Default maximum stdout/stderr bytes captured from a Python bridge invocation (`4 MiB`).
pub const DEFAULT_BRIDGE_MAX_OUTPUT_BYTES: usize = 4 * 1024 * 1024;
/// Default Homebrew library search path required for `cairosvg` on Apple Silicon macOS.
pub const DEFAULT_HOMEBREW_DYLD_PATH: &str = "/opt/homebrew/lib";
/// Minimal deterministic `PATH` allowlist passed to isolated `uv` subprocesses.
pub const DEFAULT_ALLOWLIST_PATH: &str =
    "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin";
/// Minimum allowed build-plate edge and inter-part spacing margin in millimeters.
pub const MIN_PLATE_MARGIN_MM: f64 = 4.0;
/// Minimum valid Bambu Lab AMS extruder slot index.
pub const MIN_AMS_EXTRUDER_SLOT: u8 = 1;
/// Maximum valid Bambu Lab AMS extruder slot index.
pub const MAX_AMS_EXTRUDER_SLOT: u8 = 4;

/// Relative path from repository root to the `hardware/` uv project directory.
const HARDWARE_SUBDIR: &str = "hardware";
/// Relative path from repository root to the stateless Python MCAD bridge script.
const MCAD_BRIDGE_SCRIPT_RELPATH: &str = "hardware/cad-mcp/python/mcad_bridge.py";
/// Relative path from repository root to the zero-GUI Bambu Lab `.3mf` packager script.
const BAMBU_3MF_SCRIPT_RELPATH: &str = "hardware/cad-mcp/python/bambu_3mf.py";

/// Configuration for invoking the offline `build123d` / OpenCASCADE Python bridges via `owo-cad-fs`.
#[derive(Debug, Clone)]
pub struct McadBridgeConfig {
    /// Repository root containing `hardware/pyproject.toml` and `hardware/cad-mcp/python/`.
    pub repo_root: PathBuf,
    /// Path to the `uv` executable (or test stub executable).
    pub uv_executable: PathBuf,
    /// Wall-clock timeout enforced via `owo_cad_fs::run_isolated_process`.
    pub timeout: Duration,
    /// Maximum stdout and stderr bytes captured per invocation.
    pub max_output_bytes: usize,
    /// Explicit `DYLD_FALLBACK_LIBRARY_PATH` value injected into the cleared child environment.
    pub dyld_fallback_library_path: OsString,
    /// Optional `HOME` directory forwarded to the child allowlist so `uv` locates its offline cache.
    pub home_dir: Option<PathBuf>,
    /// Optional explicit `UV_CACHE_DIR` forwarded to the child allowlist.
    pub uv_cache_dir: Option<PathBuf>,
    /// Additional explicit environment variables appended to the allowlist after `env_clear()`.
    pub extra_env: Vec<(OsString, OsString)>,
}

impl McadBridgeConfig {
    /// Creates a new configuration with explicit `repo_root` and `uv_executable` and safe defaults.
    pub fn new(repo_root: impl Into<PathBuf>, uv_executable: impl Into<PathBuf>) -> Self {
        Self {
            repo_root: repo_root.into(),
            uv_executable: uv_executable.into(),
            timeout: DEFAULT_BRIDGE_TIMEOUT,
            max_output_bytes: DEFAULT_BRIDGE_MAX_OUTPUT_BYTES,
            dyld_fallback_library_path: OsString::from(DEFAULT_HOMEBREW_DYLD_PATH),
            home_dir: std::env::var_os("HOME").map(PathBuf::from),
            uv_cache_dir: std::env::var_os("UV_CACHE_DIR").map(PathBuf::from),
            extra_env: Vec::new(),
        }
    }

    /// Creates a configuration for `repo_root`, locating the local `uv` binary automatically.
    pub fn for_repo_root(repo_root: impl Into<PathBuf>) -> McadBridgeResult<Self> {
        let uv_executable = discover_uv_executable()?;
        Ok(Self::new(repo_root, uv_executable))
    }

    /// Returns a copy of this configuration with a custom subprocess timeout.
    pub fn with_timeout(mut self, timeout: Duration) -> Self {
        self.timeout = timeout;
        self
    }

    /// Builds the exact [`ProcessSpec`] for running `script_relpath` with `script_args` offline.
    pub(crate) fn build_process_spec(
        &self,
        script_relpath: &str,
        script_args: Vec<OsString>,
    ) -> McadBridgeResult<ProcessSpec> {
        if self.repo_root.as_os_str().is_empty() {
            return Err(McadBridgeError::InvalidRequest {
                reason: "repo_root must not be empty".to_owned(),
            });
        }
        let hardware_dir = self.repo_root.join(HARDWARE_SUBDIR);
        let script_path = self.repo_root.join(script_relpath);
        if !hardware_dir.is_dir() {
            return Err(McadBridgeError::InvalidRequest {
                reason: format!(
                    "hardware directory does not exist: {}",
                    hardware_dir.display()
                ),
            });
        }
        if !script_path.is_file() {
            return Err(McadBridgeError::InvalidRequest {
                reason: format!("bridge script does not exist: {}", script_path.display()),
            });
        }

        let mut args: Vec<OsString> = vec![
            OsString::from("run"),
            OsString::from("--directory"),
            hardware_dir.into_os_string(),
            OsString::from("--offline"),
            OsString::from("python"),
            script_path.into_os_string(),
        ];
        args.extend(script_args);

        let mut env_allowlist: Vec<(OsString, OsString)> = vec![
            (
                OsString::from("PATH"),
                OsString::from(DEFAULT_ALLOWLIST_PATH),
            ),
            (
                OsString::from("DYLD_FALLBACK_LIBRARY_PATH"),
                self.dyld_fallback_library_path.clone(),
            ),
            (OsString::from("PYTHONNOUSERSITE"), OsString::from("1")),
            (
                OsString::from("PYTHONDONTWRITEBYTECODE"),
                OsString::from("1"),
            ),
            (OsString::from("UV_OFFLINE"), OsString::from("1")),
            (OsString::from("UV_NO_SYNC"), OsString::from("1")),
        ];
        if let Some(home_dir) = &self.home_dir {
            env_allowlist.push((OsString::from("HOME"), home_dir.clone().into_os_string()));
        }
        if let Some(uv_cache_dir) = &self.uv_cache_dir {
            env_allowlist.push((
                OsString::from("UV_CACHE_DIR"),
                uv_cache_dir.clone().into_os_string(),
            ));
        }
        env_allowlist.extend(self.extra_env.iter().cloned());

        let mut spec = ProcessSpec::new(self.uv_executable.clone(), self.timeout);
        spec.args = args;
        spec.working_dir = Some(self.repo_root.clone());
        spec.env_allowlist = env_allowlist;
        spec.max_stdout_bytes = self.max_output_bytes;
        spec.max_stderr_bytes = self.max_output_bytes;
        Ok(spec)
    }
}

/// Envelope header checked on every JSON response emitted by `mcad_bridge.py` and `bambu_3mf.py`.
#[derive(Debug, Deserialize)]
struct BridgeEnvelope {
    /// Indicates whether the bridge operation succeeded (`true`) or failed (`false`).
    ok: bool,
    /// Machine-readable error code when `ok == false`.
    error_code: Option<String>,
    /// Plain-English error message when `ok == false`.
    message: Option<String>,
}

/// Locates `uv` from `UV_BIN`, standard Apple Silicon install locations, or `PATH`.
fn discover_uv_executable() -> McadBridgeResult<PathBuf> {
    if let Some(explicit) = std::env::var_os("UV_BIN") {
        let candidate = PathBuf::from(explicit);
        if candidate.is_file() {
            return Ok(candidate);
        }
    }

    let mut candidates: Vec<PathBuf> = vec![
        PathBuf::from("/opt/homebrew/bin/uv"),
        PathBuf::from("/usr/local/bin/uv"),
    ];
    if let Some(home) = std::env::var_os("HOME") {
        let home_path = PathBuf::from(home);
        candidates.push(home_path.join(".local/bin/uv"));
        candidates.push(home_path.join(".cargo/bin/uv"));
    }
    if let Some(path_env) = std::env::var_os("PATH") {
        for dir in std::env::split_paths(&path_env) {
            candidates.push(dir.join("uv"));
        }
    }

    candidates
        .into_iter()
        .find(|candidate| candidate.is_file())
        .ok_or_else(|| McadBridgeError::InvalidRequest {
            reason: "could not locate `uv` binary (set UV_BIN or install uv in /opt/homebrew/bin)"
                .to_owned(),
        })
}

/// Validates that a caller-supplied path is non-empty and free of NUL bytes before spawning.
fn require_non_empty_path(path: &Path, field_name: &str) -> McadBridgeResult<()> {
    if path.as_os_str().is_empty() {
        return Err(McadBridgeError::InvalidRequest {
            reason: format!("{field_name} must not be empty"),
        });
    }
    Ok(())
}

/// Executes `script_relpath` inside `owo_cad_fs::run_isolated_process` and decodes its JSON payload.
fn invoke_python_bridge<T: DeserializeOwned>(
    config: &McadBridgeConfig,
    script_relpath: &str,
    script_args: Vec<OsString>,
) -> McadBridgeResult<T> {
    let spec = config.build_process_spec(script_relpath, script_args)?;
    let output = match run_isolated_process(&spec) {
        Ok(out) => out,
        Err(CadFsError::ProcessTimedOut { timeout_ms, .. }) => {
            return Err(McadBridgeError::TimedOut { timeout_ms });
        }
        Err(err) => return Err(McadBridgeError::Fs(err)),
    };

    let raw_stdout = String::from_utf8_lossy(&output.stdout).into_owned();
    let stderr = String::from_utf8_lossy(&output.stderr).into_owned();
    let trimmed_stdout = raw_stdout.trim();

    if trimmed_stdout.is_empty() {
        if output.success() {
            return Err(McadBridgeError::InvalidResponse {
                reason: "bridge exited 0 with empty stdout".to_owned(),
                raw_stdout,
                stderr,
            });
        }
        return Err(McadBridgeError::ProcessFailed {
            exit_code: output.exit_code,
            signal: output.signal,
            stderr,
        });
    }

    let envelope: BridgeEnvelope = serde_json::from_str(trimmed_stdout).map_err(|parse_err| {
        if !output.success() {
            McadBridgeError::ProcessFailed {
                exit_code: output.exit_code,
                signal: output.signal,
                stderr: if stderr.is_empty() {
                    format!("stdout={trimmed_stdout}; parse_err={parse_err}")
                } else {
                    stderr.clone()
                },
            }
        } else {
            McadBridgeError::InvalidResponse {
                reason: format!("failed to parse JSON envelope: {parse_err}"),
                raw_stdout: raw_stdout.clone(),
                stderr: stderr.clone(),
            }
        }
    })?;

    if !envelope.ok {
        return Err(McadBridgeError::BridgeError {
            error_code: envelope
                .error_code
                .unwrap_or_else(|| "UNKNOWN_BRIDGE_ERROR".to_owned()),
            message: envelope
                .message
                .unwrap_or_else(|| "bridge returned ok=false without a message".to_owned()),
            exit_code: output.exit_code,
            stderr,
        });
    }

    if !output.success() {
        return Err(McadBridgeError::ProcessFailed {
            exit_code: output.exit_code,
            signal: output.signal,
            stderr,
        });
    }

    serde_json::from_str(trimmed_stdout).map_err(|parse_err| McadBridgeError::InvalidResponse {
        reason: format!("failed to deserialize bridge response payload: {parse_err}"),
        raw_stdout,
        stderr,
    })
}

/// Builds OwO Terminal V3 or OwO Pad 2x1 MCAD artifacts headlessly into `request.output_dir`.
pub fn build_mcad(
    config: &McadBridgeConfig,
    request: &BuildMcadRequest,
) -> McadBridgeResult<BuildMcadReport> {
    require_non_empty_path(&request.output_dir, "output_dir")?;

    let mut args: Vec<OsString> = vec![
        OsString::from("build"),
        OsString::from("--target"),
        OsString::from(request.target.as_cli_arg()),
        OsString::from("--output-dir"),
        request.output_dir.clone().into_os_string(),
    ];
    if request.offline {
        args.push(OsString::from("--offline"));
    }

    invoke_python_bridge(config, MCAD_BRIDGE_SCRIPT_RELPATH, args)
}

/// Inspects a STEP file via OpenCASCADE (`build123d.import_step`) and returns solid/bbox metrics.
pub fn inspect_step(
    config: &McadBridgeConfig,
    request: &InspectStepRequest,
) -> McadBridgeResult<StepInspectReport> {
    require_non_empty_path(&request.step_path, "step_path")?;

    let args: Vec<OsString> = vec![
        OsString::from("inspect"),
        OsString::from("--step"),
        request.step_path.clone().into_os_string(),
    ];

    invoke_python_bridge(config, MCAD_BRIDGE_SCRIPT_RELPATH, args)
}

/// Runs pairwise OpenCASCADE B-Rep `.intersect()` clash verification across two or more STEP files.
pub fn check_brep_clash(
    config: &McadBridgeConfig,
    request: &BrepClashRequest,
) -> McadBridgeResult<BrepClashReport> {
    if request.step_paths.len() < 2 {
        return Err(McadBridgeError::InvalidRequest {
            reason: "check_brep_clash requires at least 2 STEP files".to_owned(),
        });
    }
    if let Some(tolerance) = request.tolerance_mm3
        && (!tolerance.is_finite() || tolerance < 0.0)
    {
        return Err(McadBridgeError::InvalidRequest {
            reason: format!("tolerance_mm3 must be finite and >= 0.0, got {tolerance}"),
        });
    }
    for step_path in &request.step_paths {
        require_non_empty_path(step_path, "step_paths entry")?;
    }

    let mut args: Vec<OsString> = vec![OsString::from("clash"), OsString::from("--steps")];
    args.extend(
        request
            .step_paths
            .iter()
            .map(|path| path.clone().into_os_string()),
    );
    if let Some(tolerance) = request.tolerance_mm3 {
        args.push(OsString::from("--tolerance-mm3"));
        args.push(OsString::from(tolerance.to_string()));
    }

    invoke_python_bridge(config, MCAD_BRIDGE_SCRIPT_RELPATH, args)
}

/// Converts a millimeter STEP file to a meter-scaled binary glTF 2.0 (`.glb`) 100% offline.
pub fn convert_step_to_glb(
    config: &McadBridgeConfig,
    request: &StepToGlbRequest,
) -> McadBridgeResult<StepToGlbReport> {
    require_non_empty_path(&request.step_path, "step_path")?;
    require_non_empty_path(&request.output_glb, "output_glb")?;
    if let Some(lin) = request.linear_deflection_mm
        && (!lin.is_finite() || lin <= 0.0)
    {
        return Err(McadBridgeError::InvalidRequest {
            reason: format!("linear_deflection_mm must be finite and > 0.0, got {lin}"),
        });
    }
    if let Some(ang) = request.angular_deflection_rad
        && (!ang.is_finite() || ang <= 0.0)
    {
        return Err(McadBridgeError::InvalidRequest {
            reason: format!("angular_deflection_rad must be finite and > 0.0, got {ang}"),
        });
    }

    let mut args: Vec<OsString> = vec![
        OsString::from("step-to-glb"),
        OsString::from("--step"),
        request.step_path.clone().into_os_string(),
        OsString::from("--output"),
        request.output_glb.clone().into_os_string(),
    ];
    if let Some(lin) = request.linear_deflection_mm {
        args.push(OsString::from("--linear-deflection"));
        args.push(OsString::from(lin.to_string()));
    }
    if let Some(ang) = request.angular_deflection_rad {
        args.push(OsString::from("--angular-deflection"));
        args.push(OsString::from(ang.to_string()));
    }

    invoke_python_bridge(config, MCAD_BRIDGE_SCRIPT_RELPATH, args)
}

/// Packs STEP solids (or a preset) into a zero-GUI Tier 1 + Tier 2 Bambu Lab `.3mf` + paired `.step`.
pub fn build_bambu_3mf_plate(
    config: &McadBridgeConfig,
    request: &BambuPlateRequest,
) -> McadBridgeResult<BambuPlateReport> {
    require_non_empty_path(&request.output_3mf, "output_3mf")?;
    if request.preset.is_none() && request.parts.is_empty() {
        return Err(McadBridgeError::InvalidRequest {
            reason: "build_bambu_3mf_plate requires either a preset or at least one part"
                .to_owned(),
        });
    }
    if let Some(margin) = request.margin_mm
        && (!margin.is_finite() || margin < MIN_PLATE_MARGIN_MM)
    {
        return Err(McadBridgeError::InvalidRequest {
            reason: format!(
                "margin_mm must be finite and >= {MIN_PLATE_MARGIN_MM:.1}, got {margin}"
            ),
        });
    }

    let mut args: Vec<OsString> = Vec::new();
    if let Some(preset) = request.preset {
        args.push(OsString::from("--preset"));
        args.push(OsString::from(preset.as_cli_arg()));
    }

    for part in &request.parts {
        require_non_empty_path(&part.step_path, "part.step_path")?;
        if part.name.trim().is_empty() || part.name.contains(':') {
            return Err(McadBridgeError::InvalidRequest {
                reason: format!("invalid Bambu plate part name: {:?}", part.name),
            });
        }
        if !(MIN_AMS_EXTRUDER_SLOT..=MAX_AMS_EXTRUDER_SLOT).contains(&part.extruder) {
            return Err(McadBridgeError::InvalidRequest {
                reason: format!(
                    "AMS extruder slot for '{}' must be in {}..={}, got {}",
                    part.name, MIN_AMS_EXTRUDER_SLOT, MAX_AMS_EXTRUDER_SLOT, part.extruder
                ),
            });
        }
        let mut part_arg = OsString::new();
        part_arg.push(part.step_path.as_os_str());
        part_arg.push(OsStr::new(":name="));
        part_arg.push(OsStr::new(&part.name));
        part_arg.push(OsStr::new(":extruder="));
        part_arg.push(OsStr::new(&part.extruder.to_string()));
        args.push(OsString::from("--part"));
        args.push(part_arg);
    }

    args.push(OsString::from("--bed"));
    args.push(OsString::from(request.bed.as_cli_arg()));
    if let Some(margin) = request.margin_mm {
        args.push(OsString::from("--margin-mm"));
        args.push(OsString::from(margin.to_string()));
    }
    if let Some(plate_name) = &request.plate_name {
        args.push(OsString::from("--plate-name"));
        args.push(OsString::from(plate_name));
    }
    args.push(OsString::from("--output-3mf"));
    args.push(request.output_3mf.clone().into_os_string());
    if let Some(output_step) = &request.output_step {
        require_non_empty_path(output_step, "output_step")?;
        args.push(OsString::from("--output-step"));
        args.push(output_step.clone().into_os_string());
    }

    invoke_python_bridge(config, BAMBU_3MF_SCRIPT_RELPATH, args)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::types::{BambuBedPreset, BambuPlatePart};

    fn repo_root_from_manifest() -> PathBuf {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../../../..")
            .canonicalize()
            .unwrap_or_else(|_| PathBuf::from("."))
    }

    #[test]
    fn process_spec_enforces_offline_flag_and_homebrew_dyld_allowlist() -> McadBridgeResult<()> {
        let root = repo_root_from_manifest();
        let config = McadBridgeConfig::new(&root, "/usr/bin/true");
        let spec = config
            .build_process_spec(MCAD_BRIDGE_SCRIPT_RELPATH, vec![OsString::from("inspect")])?;

        assert!(spec.args.contains(&OsString::from("--offline")));
        assert!(spec.args.contains(&OsString::from("--directory")));
        assert!(spec.env_allowlist.iter().any(|(k, v)| {
            k == OsStr::new("DYLD_FALLBACK_LIBRARY_PATH")
                && v == OsStr::new(DEFAULT_HOMEBREW_DYLD_PATH)
        }));
        assert!(
            spec.env_allowlist
                .iter()
                .any(|(k, v)| k == OsStr::new("UV_OFFLINE") && v == OsStr::new("1"))
        );
        Ok(())
    }

    #[test]
    fn preflight_validation_rejects_invalid_requests_without_spawning() {
        let root = repo_root_from_manifest();
        let config = McadBridgeConfig::new(&root, "/nonexistent/uv");

        let clash_err = check_brep_clash(
            &config,
            &BrepClashRequest {
                step_paths: vec![PathBuf::from("only_one.step")],
                tolerance_mm3: None,
            },
        );
        assert!(matches!(
            clash_err,
            Err(McadBridgeError::InvalidRequest { .. })
        ));

        let slot_err = build_bambu_3mf_plate(
            &config,
            &BambuPlateRequest {
                preset: None,
                parts: vec![BambuPlatePart {
                    step_path: PathBuf::from("part.step"),
                    name: "BadSlot".to_owned(),
                    extruder: 5,
                }],
                bed: BambuBedPreset::Bed256x256,
                margin_mm: Some(4.0),
                plate_name: None,
                output_3mf: PathBuf::from("out.3mf"),
                output_step: None,
            },
        );
        assert!(matches!(
            slot_err,
            Err(McadBridgeError::InvalidRequest { .. })
        ));

        let margin_err = build_bambu_3mf_plate(
            &config,
            &BambuPlateRequest {
                preset: Some(crate::types::BambuPlatePreset::Gate1CouponPlate),
                parts: Vec::new(),
                bed: BambuBedPreset::Bed256x256,
                margin_mm: Some(2.0),
                plate_name: None,
                output_3mf: PathBuf::from("out.3mf"),
                output_step: None,
            },
        );
        assert!(matches!(
            margin_err,
            Err(McadBridgeError::InvalidRequest { .. })
        ));

        let glb_err = convert_step_to_glb(
            &config,
            &StepToGlbRequest {
                step_path: PathBuf::from("in.step"),
                output_glb: PathBuf::from("out.glb"),
                linear_deflection_mm: Some(0.0),
                angular_deflection_rad: None,
            },
        );
        assert!(matches!(
            glb_err,
            Err(McadBridgeError::InvalidRequest { .. })
        ));
    }
}

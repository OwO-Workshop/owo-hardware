//! Production [`CadToolBackend`] wiring all 12 MCP tools across the 7 offline `hardware/cad-mcp` crates.

use std::ffi::OsString;
use std::fs::{self, OpenOptions};
use std::io::Read;
use std::os::unix::fs::OpenOptionsExt;
use std::path::{Component, Path, PathBuf};
use std::time::Duration;

use owo_blender_bridge::{
    BlenderBridge, BlenderBridgeConfig, BlenderJobSpec, CadInputSpec, CollisionMatrixSpec,
    DatumCheckSpec, GlbExportSpec, MeshAuditSpec, RenderSpec, StlExportSpec, UsbcPortSweepSpec,
    resolve_blender_binary, verify_blender_version,
};
use owo_cad_core::connectivity::{evaluate_connectivity_with_base_dir, parse_connectivity_suite};
use owo_cad_core::ir::{DesignIr, parse_kicad_netlist, parse_kicad_pcb, parse_kicad_sch};
use owo_cad_core::linter::{LintConfig, lint_design};
use owo_cad_fs::{ProcessSpec, resolve_staging_root, run_isolated_process};
use owo_fab_pack::{
    BambuBlenderGateSource, BambuBundleRequest, BambuPlateSource, BambuPrintGateThresholds,
    BambuSlicerDiscovery, DEFAULT_SLICER_TIMEOUT, DEFAULT_VALIDATOR_TIMEOUT, EcadPreflightReports,
    McadPackSource, PcbCamSource, PcbPackInput, PcbWayPackRequest, PcbWayScope, ReleaseMode,
    default_gates_path, detect_bambu_studio_cli, load_release_gates, package_bambu_bundle,
    package_pcbway_release,
};
use owo_kicad_compiler::{
    BomExportOptions, BomRow, FabNotesSpec, KicadRunner, KicadRunnerConfig, PcbWayCamRequest,
    RenderBoardOptions, RenderQuality, RenderSide, resolve_kicad_cli, verify_kicad_version,
};
use owo_mcad_bridge::{
    BambuBedPreset, BambuPlatePart, BambuPlatePreset, BambuPlateRequest, BrepClashRequest,
    BuildMcadRequest, InspectStepRequest, McadBridgeConfig, McadTarget, build_mcad,
    check_brep_clash, inspect_step,
};
use owo_route::{LayoutLockfile, route_layout_toml, write_routed_project};
use serde_json::{Map, Value, json};

use crate::dispatch::{CadToolBackend, ToolDomainError};
use crate::{SERVER_NAME, ServerConfig};

/// Maximum regular source file size (`64 MiB`) read into memory by ECAD tools.
const MAX_SOURCE_FILE_BYTES: u64 = 64 * 1024 * 1024;

/// Maximum stdout/stderr captured during quick `--version` toolchain probes.
const PROBE_MAX_OUTPUT_BYTES: usize = 8 * 1024;

/// Timeout for quick `--version` toolchain probes in `cad_status`.
const PROBE_TIMEOUT: Duration = Duration::from_secs(5);

/// Forbidden shared system temp roots rejected fail-closed (`ADR-0015`).
const FORBIDDEN_TEMP_ROOTS: [&str; 2] = ["/tmp", "/private/tmp"];

/// Production backend executing all 12 OwO CAD MCP tools locally with zero network I/O.
#[derive(Debug, Default, Clone)]
pub struct LocalCadBackend;

impl CadToolBackend for LocalCadBackend {
    fn call_tool(
        &self,
        tool_name: &str,
        arguments: &Value,
        config: &ServerConfig,
    ) -> Result<Value, ToolDomainError> {
        match tool_name {
            "cad_status" => handle_cad_status(config),
            "ecad_inspect" => handle_ecad_inspect(arguments, config),
            "ecad_test_connections" => handle_ecad_test_connections(arguments, config),
            "ecad_route" => handle_ecad_route(arguments, config),
            "ecad_check_drc" => handle_ecad_check_drc(arguments, config),
            "ecad_export" => handle_ecad_export(arguments, config),
            "mcad_build" => handle_mcad_build(arguments, config),
            "mcad_inspect" => handle_mcad_inspect(arguments, config),
            "blender_verify" => handle_blender_verify(arguments, config),
            "blender_render" => handle_blender_render(arguments, config),
            "fab_pack_pcbway" => handle_fab_pack_pcbway(arguments, config),
            "fab_pack_bambu" => handle_fab_pack_bambu(arguments, config),
            other => Err(ToolDomainError::new(
                "UNKNOWN_TOOL",
                format!("unrecognized tool '{other}'"),
            )),
        }
    }
}

/// Resolves a workspace-relative or absolute path while rejecting NUL/control characters,
/// `..` parent traversal, and forbidden `/tmp` or `/private/tmp` locations (`ADR-0015`).
fn resolve_clean_path(
    raw: &str,
    workspace_root: &Path,
    label: &str,
) -> Result<PathBuf, ToolDomainError> {
    if raw.is_empty() {
        return Err(ToolDomainError::new(
            "INVALID_PATH",
            format!("{label} must not be empty"),
        ));
    }
    if raw.bytes().any(|b| b == 0 || b < 0x20 || b == 0x7f) {
        return Err(ToolDomainError::new(
            "INVALID_PATH",
            format!("{label} contains forbidden control characters"),
        ));
    }
    let candidate = PathBuf::from(raw);
    for comp in candidate.components() {
        if matches!(comp, Component::ParentDir) {
            return Err(ToolDomainError::new(
                "INVALID_PATH",
                format!("{label} must not contain parent directory traversal '..'"),
            ));
        }
    }
    let resolved = if candidate.is_absolute() {
        candidate
    } else {
        workspace_root.join(candidate)
    };
    for forbidden in FORBIDDEN_TEMP_ROOTS {
        if resolved.starts_with(Path::new(forbidden)) {
            return Err(ToolDomainError::new(
                "FORBIDDEN_TEMP_PATH",
                format!("{label} targets forbidden shared system temp root '{forbidden}'"),
            ));
        }
    }
    Ok(resolved)
}

/// Reads a UTF-8 regular non-symlink file with `O_NOFOLLOW` and a strict byte ceiling.
fn read_bounded_utf8_file(path: &Path, label: &str) -> Result<String, ToolDomainError> {
    let meta = fs::symlink_metadata(path).map_err(|err| {
        ToolDomainError::new(
            "IO_ERROR",
            format!("failed to inspect {label} at `{}`: {err}", path.display()),
        )
    })?;
    if meta.file_type().is_symlink() {
        return Err(ToolDomainError::new(
            "SYMLINK_REJECTED",
            format!("{label} at `{}` must not be a symlink", path.display()),
        ));
    }
    if !meta.file_type().is_file() {
        return Err(ToolDomainError::new(
            "INVALID_INPUT",
            format!("{label} at `{}` must be a regular file", path.display()),
        ));
    }
    if meta.len() > MAX_SOURCE_FILE_BYTES {
        return Err(ToolDomainError::new(
            "FILE_TOO_LARGE",
            format!(
                "{label} at `{}` exceeds maximum size of {MAX_SOURCE_FILE_BYTES} bytes",
                path.display()
            ),
        ));
    }

    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc_o_nofollow())
        .open(path)
        .map_err(|err| {
            ToolDomainError::new(
                "IO_ERROR",
                format!("failed to open {label} at `{}`: {err}", path.display()),
            )
        })?;

    let mut bytes = Vec::new();
    file.take(MAX_SOURCE_FILE_BYTES.saturating_add(1))
        .read_to_end(&mut bytes)
        .map_err(|err| {
            ToolDomainError::new(
                "IO_ERROR",
                format!("failed to read {label} at `{}`: {err}", path.display()),
            )
        })?;
    if (bytes.len() as u64) > MAX_SOURCE_FILE_BYTES {
        return Err(ToolDomainError::new(
            "FILE_TOO_LARGE",
            format!(
                "{label} at `{}` grew beyond {MAX_SOURCE_FILE_BYTES} bytes while reading",
                path.display()
            ),
        ));
    }

    String::from_utf8(bytes).map_err(|err| {
        ToolDomainError::new(
            "INVALID_UTF8",
            format!("{label} at `{}` is not valid UTF-8: {err}", path.display()),
        )
    })
}

/// Returns the macOS `O_NOFOLLOW` open flag (`0x0100`) without pulling `libc` into `owo-cad-mcp`.
const fn libc_o_nofollow() -> i32 {
    0x0100
}

/// Extracts a required string field from a validated JSON object.
fn req_str<'a>(args: &'a Value, field: &str) -> Result<&'a str, ToolDomainError> {
    args.get(field)
        .and_then(Value::as_str)
        .ok_or_else(|| ToolDomainError::new("INVALID_ARGS", format!("missing string '{field}'")))
}

/// Extracts an optional string field from a validated JSON object.
fn opt_str<'a>(args: &'a Value, field: &str) -> Option<&'a str> {
    args.get(field).and_then(Value::as_str)
}

/// Extracts an optional boolean field with default value.
fn opt_bool(args: &Value, field: &str, default: bool) -> bool {
    args.get(field).and_then(Value::as_bool).unwrap_or(default)
}

/// Serializes any `Serialize` report into a JSON `Value`, mapping errors cleanly.
fn to_json_value<T: serde::Serialize>(value: &T, label: &str) -> Result<Value, ToolDomainError> {
    serde_json::to_value(value).map_err(|err| {
        ToolDomainError::new(
            "SERIALIZE_ERROR",
            format!("failed to serialize {label}: {err}"),
        )
    })
}

/// Collects ordered schematic file paths from optional `sch_path` and/or `sch_paths`.
fn collect_sch_paths(args: &Value, workspace_root: &Path) -> Result<Vec<PathBuf>, ToolDomainError> {
    let mut out = Vec::new();
    if let Some(single) = opt_str(args, "sch_path") {
        out.push(resolve_clean_path(single, workspace_root, "sch_path")?);
    }
    if let Some(arr) = args.get("sch_paths").and_then(Value::as_array) {
        for (idx, item) in arr.iter().enumerate() {
            if let Some(raw) = item.as_str() {
                out.push(resolve_clean_path(
                    raw,
                    workspace_root,
                    &format!("sch_paths[{idx}]"),
                )?);
            }
        }
    }
    Ok(out)
}

/// Tool 1: `cad_status` — probes staging root, KiCad 10, `uv` (`build123d`), Blender 5.2,
/// optional BambuStudio CLI, and declarative `hardware/release-gates.toml`.
fn handle_cad_status(config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let workspace_canonical = config
        .workspace_root
        .canonicalize()
        .unwrap_or_else(|_| config.workspace_root.clone());

    let (staging_root, staging_error) = match resolve_staging_root(&workspace_canonical) {
        Ok(path) => (Some(path.display().to_string()), None),
        Err(err) => (None, Some(err.to_string())),
    };

    let kicad = match resolve_kicad_cli() {
        Ok(bin) => match verify_kicad_version(&bin, &workspace_canonical) {
            Ok(ver) => json!({
                "available": true,
                "path": bin.display().to_string(),
                "version": ver.raw,
                "major": ver.major,
                "minor": ver.minor,
                "patch": ver.patch,
            }),
            Err(err) => json!({
                "available": false,
                "path": bin.display().to_string(),
                "error": err.to_string(),
            }),
        },
        Err(err) => json!({
            "available": false,
            "error": err.to_string(),
        }),
    };

    let mcad = match McadBridgeConfig::for_repo_root(&workspace_canonical) {
        Ok(cfg) => {
            let mut spec = ProcessSpec::new(&cfg.uv_executable, PROBE_TIMEOUT);
            spec.args = vec![OsString::from("--version")];
            spec.max_stdout_bytes = PROBE_MAX_OUTPUT_BYTES;
            spec.max_stderr_bytes = PROBE_MAX_OUTPUT_BYTES;
            match run_isolated_process(&spec) {
                Ok(out) if out.success() => json!({
                    "available": true,
                    "uv_path": cfg.uv_executable.display().to_string(),
                    "uv_version": String::from_utf8_lossy(&out.stdout).trim().to_owned(),
                }),
                Ok(out) => json!({
                    "available": false,
                    "uv_path": cfg.uv_executable.display().to_string(),
                    "error": format!("uv --version exited with {:?}", out.exit_code),
                }),
                Err(err) => json!({
                    "available": false,
                    "uv_path": cfg.uv_executable.display().to_string(),
                    "error": err.to_string(),
                }),
            }
        }
        Err(err) => json!({
            "available": false,
            "error": err.to_string(),
        }),
    };

    let blender = match resolve_blender_binary() {
        Ok(bin) => match verify_blender_version(&bin) {
            Ok(ver) => json!({
                "available": true,
                "path": bin.display().to_string(),
                "version": ver.raw,
                "major": ver.major,
                "minor": ver.minor,
                "patch": ver.patch,
            }),
            Err(err) => json!({
                "available": false,
                "path": bin.display().to_string(),
                "error": err.to_string(),
            }),
        },
        Err(err) => json!({
            "available": false,
            "error": err.to_string(),
        }),
    };

    let bambu_slicer = match detect_bambu_studio_cli() {
        Some(bin) => json!({
            "available": true,
            "path": bin.display().to_string(),
        }),
        None => json!({
            "available": false,
        }),
    };

    let gates_file = default_gates_path(&workspace_canonical);
    let release_gates = if gates_file.is_file() {
        match load_release_gates(&gates_file) {
            Ok(cfg) => json!({
                "loaded": true,
                "path": gates_file.display().to_string(),
                "schema_version": cfg.schema_version,
                "gate_count": cfg.gates.len(),
                "gates": cfg.gates,
            }),
            Err(err) => json!({
                "loaded": false,
                "path": gates_file.display().to_string(),
                "error": err.to_string(),
            }),
        }
    } else {
        json!({
            "loaded": false,
            "path": gates_file.display().to_string(),
        })
    };

    Ok(json!({
        "server": SERVER_NAME,
        "version": config.server_version,
        "read_only": config.read_only,
        "workspace_root": workspace_canonical.display().to_string(),
        "staging_root": staging_root,
        "staging_error": staging_error,
        "toolchains": {
            "kicad_cli": kicad,
            "mcad_uv": mcad,
            "blender": blender,
            "bambu_studio": bambu_slicer,
        },
        "release_gates": release_gates,
    }))
}

/// Tool 2: `ecad_inspect` — parses KiCad 10 schematics/PCB and optionally runs OwO 7-Rule lint.
fn handle_ecad_inspect(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let sch_paths = collect_sch_paths(args, &config.workspace_root)?;
    let pcb_path = match opt_str(args, "pcb_path") {
        Some(raw) => Some(resolve_clean_path(raw, &config.workspace_root, "pcb_path")?),
        None => None,
    };
    if sch_paths.is_empty() && pcb_path.is_none() {
        return Err(ToolDomainError::new(
            "INVALID_INPUT",
            "ecad_inspect requires at least one of 'sch_path', 'sch_paths', or 'pcb_path'",
        ));
    }

    let mut sch_texts = Vec::with_capacity(sch_paths.len());
    let mut sch_summaries = Vec::with_capacity(sch_paths.len());
    for path in &sch_paths {
        let text = read_bounded_utf8_file(path, "schematic file")?;
        let parsed = parse_kicad_sch(&text).map_err(|err| {
            ToolDomainError::new(
                "ECAD_PARSE_ERROR",
                format!("failed to parse schematic `{}`: {err}", path.display()),
            )
        })?;
        sch_summaries.push(json!({
            "path": path.display().to_string(),
            "version": parsed.version,
            "project_name": parsed.project_name,
            "title": parsed.title,
            "component_count": parsed.components.len(),
            "net_count": parsed.nets.len(),
            "sub_sheet_count": parsed.sheets.len(),
            "no_connect_count": parsed.no_connects.len(),
        }));
        sch_texts.push(text);
    }

    let mut pcb_text_opt = None;
    let mut pcb_summary = Value::Null;
    if let Some(ref pcb) = pcb_path {
        let text = read_bounded_utf8_file(pcb, "PCB file")?;
        let parsed = parse_kicad_pcb(&text).map_err(|err| {
            ToolDomainError::new(
                "ECAD_PARSE_ERROR",
                format!("failed to parse PCB `{}`: {err}", pcb.display()),
            )
        })?;
        pcb_summary = json!({
            "path": pcb.display().to_string(),
            "version": parsed.version,
            "footprint_count": parsed.footprints.len(),
            "net_count": parsed.nets.len(),
            "track_count": parsed.tracks.len(),
            "arc_count": parsed.arcs.len(),
            "via_count": parsed.vias.len(),
            "zone_count": parsed.zones.len(),
            "keepout_count": parsed.keepouts.len(),
            "edge_cut_segments": parsed.edge_cuts.len(),
        });
        pcb_text_opt = Some(text);
    }

    let run_linter = opt_bool(args, "run_linter", true);
    let lint_report = if run_linter
        && !sch_texts.is_empty()
        && let Some(ref pcb_text) = pcb_text_opt
    {
        let refs: Vec<&str> = sch_texts.iter().map(String::as_str).collect();
        let design = DesignIr::from_kicad_sheets(&refs, pcb_text).map_err(|err| {
            ToolDomainError::new(
                "ECAD_IR_ERROR",
                format!("failed to assemble DesignIr for lint: {err}"),
            )
        })?;
        let report = lint_design(&design, &LintConfig::owo_defaults());
        Some(to_json_value(&report, "lint_report")?)
    } else {
        None
    };

    Ok(json!({
        "schematics": sch_summaries,
        "pcb": pcb_summary,
        "lint_report": lint_report,
    }))
}

/// Tool 3: `ecad_test_connections` — evaluates `connectivity-tests.toml` + optional `kicad-cli sch erc`.
fn handle_ecad_test_connections(
    args: &Value,
    config: &ServerConfig,
) -> Result<Value, ToolDomainError> {
    let suite_path = resolve_clean_path(
        req_str(args, "connectivity_tests_path")?,
        &config.workspace_root,
        "connectivity_tests_path",
    )?;
    let suite_toml = read_bounded_utf8_file(&suite_path, "connectivity-tests.toml")?;
    let suite = parse_connectivity_suite(&suite_toml).map_err(|err| {
        ToolDomainError::new(
            "CONNECTIVITY_PARSE_ERROR",
            format!("failed to parse `{}`: {err}", suite_path.display()),
        )
    })?;

    let sch_paths = collect_sch_paths(args, &config.workspace_root)?;
    let pcb_path = match opt_str(args, "pcb_path") {
        Some(raw) => Some(resolve_clean_path(raw, &config.workspace_root, "pcb_path")?),
        None => None,
    };
    let netlist_path = match opt_str(args, "netlist_path") {
        Some(raw) => Some(resolve_clean_path(
            raw,
            &config.workspace_root,
            "netlist_path",
        )?),
        None => None,
    };

    let netlist = if let Some(ref net_path) = netlist_path {
        let net_text = read_bounded_utf8_file(net_path, "netlist file")?;
        parse_kicad_netlist(&net_text).map_err(|err| {
            ToolDomainError::new(
                "NETLIST_PARSE_ERROR",
                format!("failed to parse netlist `{}`: {err}", net_path.display()),
            )
        })?
    } else if !sch_paths.is_empty()
        && let Some(ref pcb) = pcb_path
    {
        let mut sch_texts = Vec::with_capacity(sch_paths.len());
        for path in &sch_paths {
            sch_texts.push(read_bounded_utf8_file(path, "schematic file")?);
        }
        let pcb_text = read_bounded_utf8_file(pcb, "PCB file")?;
        let refs: Vec<&str> = sch_texts.iter().map(String::as_str).collect();
        let design = DesignIr::from_kicad_sheets(&refs, &pcb_text).map_err(|err| {
            ToolDomainError::new(
                "ECAD_IR_ERROR",
                format!("failed to load DesignIr from schematics + PCB: {err}"),
            )
        })?;
        design.to_netlist_snapshot().map_err(|err| {
            ToolDomainError::new(
                "ECAD_NETLIST_ERROR",
                format!("failed to derive netlist snapshot: {err}"),
            )
        })?
    } else {
        return Err(ToolDomainError::new(
            "INVALID_INPUT",
            "ecad_test_connections requires either 'netlist_path' or ('sch_path'/'sch_paths' + 'pcb_path')",
        ));
    };

    let conn_report =
        evaluate_connectivity_with_base_dir(&suite, &netlist, Some(&config.workspace_root))
            .map_err(|err| {
                ToolDomainError::new(
                    "CONNECTIVITY_EVAL_ERROR",
                    format!("connectivity evaluation failed: {err}"),
                )
            })?;

    let run_erc = opt_bool(args, "run_erc", false);
    let erc_report = if run_erc {
        let primary_sch = sch_paths.first().ok_or_else(|| {
            ToolDomainError::new(
                "INVALID_INPUT",
                "run_erc: true requires 'sch_path' or 'sch_paths'",
            )
        })?;
        let runner =
            KicadRunner::discover(KicadRunnerConfig::for_workspace(&config.workspace_root))
                .map_err(|err| ToolDomainError::new("KICAD_UNAVAILABLE", err.to_string()))?;
        let erc = runner
            .run_sch_erc(primary_sch)
            .map_err(|err| ToolDomainError::new("KICAD_ERC_ERROR", err.to_string()))?;
        Some(erc)
    } else {
        None
    };

    let passed = conn_report.passed && erc_report.as_ref().is_none_or(|erc| erc.is_clean());
    Ok(json!({
        "passed": passed,
        "connectivity_report": to_json_value(&conn_report, "connectivity_report")?,
        "erc_report": erc_report.as_ref().map(|r| to_json_value(r, "erc_report")).transpose()?,
    }))
}

/// Tool 4: `ecad_route` — pure-Rust 3-stage octilinear PCB routing and atomic KiCad 10 emission.
fn handle_ecad_route(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let layout_path = resolve_clean_path(
        req_str(args, "layout_toml_path")?,
        &config.workspace_root,
        "layout_toml_path",
    )?;
    let output_dir = resolve_clean_path(
        req_str(args, "output_dir")?,
        &config.workspace_root,
        "output_dir",
    )?;
    let existing_lock = match opt_str(args, "existing_lock_path") {
        Some(raw) => {
            let lock_path = resolve_clean_path(raw, &config.workspace_root, "existing_lock_path")?;
            let lock_json = read_bounded_utf8_file(&lock_path, "existing layout.lock.json")?;
            let lock: LayoutLockfile = serde_json::from_str(&lock_json).map_err(|err| {
                ToolDomainError::new(
                    "LOCKFILE_PARSE_ERROR",
                    format!(
                        "failed to parse existing lockfile `{}`: {err}",
                        lock_path.display()
                    ),
                )
            })?;
            Some(lock)
        }
        None => None,
    };

    let layout_toml = read_bounded_utf8_file(&layout_path, "layout.toml")?;
    let routed = route_layout_toml(&layout_toml, existing_lock.as_ref())
        .map_err(|err| ToolDomainError::new("ECAD_ROUTE_ERROR", err.to_string()))?;
    let written = write_routed_project(&routed, &output_dir)
        .map_err(|err| ToolDomainError::new("ECAD_WRITE_ERROR", err.to_string()))?;

    Ok(json!({
        "project_name": routed.design.project_name,
        "replayed_stage12_nets": routed.replayed_stage12_nets,
        "metrics": to_json_value(&routed.lockfile.metrics, "routing_metrics")?,
        "lint_report": to_json_value(&routed.lint_report, "lint_report")?,
        "written_paths": {
            "lockfile_path": written.lockfile_path.display().to_string(),
            "sch_path": written.sch_path.display().to_string(),
            "pcb_path": written.pcb_path.display().to_string(),
            "pro_path": written.pro_path.display().to_string(),
            "dru_path": written.dru_path.display().to_string(),
            "footprint_count": written.footprint_paths.len(),
        },
    }))
}

/// Tool 5: `ecad_check_drc` — runs `kicad-cli pcb drc` (read-only temp copy by default; mutating
/// when `save_board: true`) plus optional OwO 7-Rule lint.
fn handle_ecad_check_drc(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let pcb_path = resolve_clean_path(
        req_str(args, "pcb_path")?,
        &config.workspace_root,
        "pcb_path",
    )?;
    let sch_path = match opt_str(args, "sch_path") {
        Some(raw) => Some(resolve_clean_path(raw, &config.workspace_root, "sch_path")?),
        None => None,
    };
    let save_board = opt_bool(args, "save_board", false);
    let run_linter = opt_bool(args, "run_linter", sch_path.is_some());

    let runner = KicadRunner::discover(KicadRunnerConfig::for_workspace(&config.workspace_root))
        .map_err(|err| ToolDomainError::new("KICAD_UNAVAILABLE", err.to_string()))?;
    let drc_out = runner
        .run_pcb_drc(&pcb_path, save_board)
        .map_err(|err| ToolDomainError::new("KICAD_DRC_ERROR", err.to_string()))?;

    let lint_report = if run_linter && let Some(ref sch) = sch_path {
        let sch_text = read_bounded_utf8_file(sch, "schematic file")?;
        let pcb_text = read_bounded_utf8_file(&pcb_path, "PCB file")?;
        let design = DesignIr::from_kicad_files(&sch_text, &pcb_text).map_err(|err| {
            ToolDomainError::new("ECAD_IR_ERROR", format!("failed to parse DesignIr: {err}"))
        })?;
        Some(lint_design(&design, &LintConfig::owo_defaults()))
    } else {
        None
    };

    let refilled_sha256 = drc_out.refilled_board.as_ref().map(|board| {
        let mut hex = String::with_capacity(64);
        for byte in board.pcb_sha256() {
            hex.push_str(&format!("{byte:02x}"));
        }
        hex
    });

    let passed =
        drc_out.report.is_clean() && lint_report.as_ref().is_none_or(|report| report.passed);

    Ok(json!({
        "passed": passed,
        "save_board": save_board,
        "exit_code": drc_out.exit_code,
        "refilled_pcb_sha256": refilled_sha256,
        "drc_report": to_json_value(&drc_out.report, "drc_report")?,
        "lint_report": lint_report.as_ref().map(|r| to_json_value(r, "lint_report")).transpose()?,
    }))
}

/// Tool 6: `ecad_export` — refills board zones and emits requested KiCad 10 deliverables.
fn handle_ecad_export(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let pcb_path = resolve_clean_path(
        req_str(args, "pcb_path")?,
        &config.workspace_root,
        "pcb_path",
    )?;
    let sch_path = match opt_str(args, "sch_path") {
        Some(raw) => Some(resolve_clean_path(raw, &config.workspace_root, "sch_path")?),
        None => None,
    };
    let output_dir = resolve_clean_path(
        req_str(args, "output_dir")?,
        &config.workspace_root,
        "output_dir",
    )?;
    let prefix = opt_str(args, "prefix").unwrap_or("owo-board");
    let formats = args
        .get("formats")
        .and_then(Value::as_array)
        .ok_or_else(|| ToolDomainError::new("INVALID_ARGS", "missing formats array"))?;

    let runner = KicadRunner::discover(KicadRunnerConfig::for_workspace(&config.workspace_root))
        .map_err(|err| ToolDomainError::new("KICAD_UNAVAILABLE", err.to_string()))?;
    let refilled = runner
        .refill_board_for_export(&pcb_path)
        .map_err(|err| ToolDomainError::new("KICAD_REFILL_ERROR", err.to_string()))?;

    let mut exported = Map::new();
    for fmt_val in formats {
        let Some(fmt) = fmt_val.as_str() else {
            continue;
        };
        match fmt {
            "gerbers" => {
                let out = runner
                    .export_gerbers_and_drill(
                        &refilled,
                        &output_dir.join("gerbers"),
                        &output_dir.join("drills"),
                    )
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("gerbers".to_owned(), to_json_value(&out, "gerbers")?);
            }
            "step" => {
                let path = runner
                    .export_step(&refilled, &output_dir.join(format!("{prefix}.step")))
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("step".to_owned(), json!(path.display().to_string()));
            }
            "glb" => {
                let path = runner
                    .export_glb(&refilled, &output_dir.join(format!("{prefix}.glb")))
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("glb".to_owned(), json!(path.display().to_string()));
            }
            "pdfs" => {
                let out = runner
                    .export_pdfs(&refilled, sch_path.as_deref(), &output_dir, prefix)
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("pdfs".to_owned(), to_json_value(&out, "pdfs")?);
            }
            "bom" => {
                let sch = sch_path.as_deref().ok_or_else(|| {
                    ToolDomainError::new(
                        "INVALID_INPUT",
                        "ecad_export format 'bom' requires 'sch_path'",
                    )
                })?;
                let path = runner
                    .export_bom_raw(
                        sch,
                        &output_dir.join(format!("{prefix}-BOM-raw.csv")),
                        &BomExportOptions::default(),
                    )
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("bom".to_owned(), json!(path.display().to_string()));
            }
            "pos" => {
                let path = runner
                    .export_pos_raw(&refilled, &output_dir.join(format!("{prefix}-POS-raw.csv")))
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("pos".to_owned(), json!(path.display().to_string()));
            }
            "stats" => {
                let stats = runner
                    .export_stats(refilled.pcb_path())
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("stats".to_owned(), stats.raw);
            }
            "ipcd356" => {
                let path = runner
                    .export_ipcd356(
                        refilled.pcb_path(),
                        &output_dir.join(format!("{prefix}.d356")),
                    )
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("ipcd356".to_owned(), json!(path.display().to_string()));
            }
            "render" => {
                let render_cfg = args.get("render");
                let side = match render_cfg.and_then(|r| opt_str(r, "side")).unwrap_or("top") {
                    "bottom" => RenderSide::Bottom,
                    "left" => RenderSide::Left,
                    "right" => RenderSide::Right,
                    "front" => RenderSide::Front,
                    "back" => RenderSide::Back,
                    _ => RenderSide::Top,
                };
                let quality = match render_cfg
                    .and_then(|r| opt_str(r, "quality"))
                    .unwrap_or("basic")
                {
                    "high" => RenderQuality::High,
                    _ => RenderQuality::Basic,
                };
                let width = render_cfg
                    .and_then(|r| r.get("width"))
                    .and_then(Value::as_u64)
                    .and_then(|v| u32::try_from(v).ok())
                    .unwrap_or(1600);
                let height = render_cfg
                    .and_then(|r| r.get("height"))
                    .and_then(Value::as_u64)
                    .and_then(|v| u32::try_from(v).ok())
                    .unwrap_or(1200);
                let filename = render_cfg
                    .and_then(|r| opt_str(r, "output_filename"))
                    .map(str::to_owned)
                    .unwrap_or_else(|| format!("{prefix}-render.png"));
                let opts = RenderBoardOptions {
                    width,
                    height,
                    side,
                    quality,
                    background: "default".to_owned(),
                    perspective: true,
                    floor: false,
                    zoom: None,
                    rotate: None,
                };
                let path = runner
                    .render_board(&refilled, &output_dir.join(filename), &opts)
                    .map_err(|err| ToolDomainError::new("KICAD_EXPORT_ERROR", err.to_string()))?;
                exported.insert("render".to_owned(), json!(path.display().to_string()));
            }
            "pcbway_cam" => {
                let bom_rows: Vec<BomRow> = args
                    .get("bom_rows")
                    .ok_or_else(|| {
                        ToolDomainError::new(
                            "INVALID_INPUT",
                            "ecad_export format 'pcbway_cam' requires 'bom_rows'",
                        )
                    })
                    .and_then(|val| {
                        serde_json::from_value(val.clone()).map_err(|err| {
                            ToolDomainError::new("INVALID_ARGS", format!("invalid bom_rows: {err}"))
                        })
                    })?;
                let fab_notes: FabNotesSpec = args
                    .get("fab_notes")
                    .ok_or_else(|| {
                        ToolDomainError::new(
                            "INVALID_INPUT",
                            "ecad_export format 'pcbway_cam' requires 'fab_notes'",
                        )
                    })
                    .and_then(|val| {
                        serde_json::from_value(val.clone()).map_err(|err| {
                            ToolDomainError::new(
                                "INVALID_ARGS",
                                format!("invalid fab_notes: {err}"),
                            )
                        })
                    })?;
                let cam_req = PcbWayCamRequest {
                    prefix: prefix.to_owned(),
                    output_dir: output_dir.clone(),
                    fab_notes,
                    bom_rows,
                    sch_path: sch_path.clone(),
                };
                let out = runner
                    .export_pcbway_cam(&refilled, &cam_req)
                    .map_err(|err| ToolDomainError::new("KICAD_CAM_ERROR", err.to_string()))?;
                exported.insert("pcbway_cam".to_owned(), to_json_value(&out, "pcbway_cam")?);
            }
            other => {
                return Err(ToolDomainError::new(
                    "INVALID_ARGS",
                    format!("unsupported export format '{other}'"),
                ));
            }
        }
    }

    Ok(json!({
        "output_dir": output_dir.display().to_string(),
        "drc_clean": refilled.drc_report().is_clean(),
        "exports": Value::Object(exported),
    }))
}

/// Parses an MCAD target string (`"terminal"` or `"pad"`).
fn parse_mcad_target(raw: &str) -> Result<McadTarget, ToolDomainError> {
    match raw {
        "terminal" => Ok(McadTarget::Terminal),
        "pad" => Ok(McadTarget::Pad),
        other => Err(ToolDomainError::new(
            "INVALID_ARGS",
            format!("unknown MCAD target '{other}'"),
        )),
    }
}

/// Builds an [`McadBridgeConfig`] for `workspace_root` with optional timeout override.
fn build_mcad_config(
    args: &Value,
    config: &ServerConfig,
) -> Result<McadBridgeConfig, ToolDomainError> {
    let mut bridge_cfg = McadBridgeConfig::for_repo_root(&config.workspace_root)
        .map_err(|err| ToolDomainError::new("MCAD_UNAVAILABLE", err.to_string()))?;
    if let Some(secs) = args.get("timeout_secs").and_then(Value::as_u64) {
        bridge_cfg = bridge_cfg.with_timeout(Duration::from_secs(secs));
    }
    Ok(bridge_cfg)
}

/// Tool 7: `mcad_build` — invokes `owo_mcad_bridge::build_mcad`.
fn handle_mcad_build(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let target = parse_mcad_target(req_str(args, "target")?)?;
    let output_dir = resolve_clean_path(
        req_str(args, "output_dir")?,
        &config.workspace_root,
        "output_dir",
    )?;
    let offline = opt_bool(args, "offline", false);
    let bridge_cfg = build_mcad_config(args, config)?;

    let report = build_mcad(
        &bridge_cfg,
        &BuildMcadRequest {
            target,
            output_dir,
            offline,
        },
    )
    .map_err(|err| ToolDomainError::new("MCAD_BUILD_ERROR", err.to_string()))?;

    to_json_value(&report, "build_mcad_report")
}

/// Tool 8: `mcad_inspect` — invokes `inspect_step` and/or pairwise `check_brep_clash`.
fn handle_mcad_inspect(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let step_path = match opt_str(args, "step_path") {
        Some(raw) => Some(resolve_clean_path(
            raw,
            &config.workspace_root,
            "step_path",
        )?),
        None => None,
    };
    let clash_paths = match args.get("clash_step_paths").and_then(Value::as_array) {
        Some(arr) => {
            let mut paths = Vec::with_capacity(arr.len());
            for (idx, item) in arr.iter().enumerate() {
                if let Some(raw) = item.as_str() {
                    paths.push(resolve_clean_path(
                        raw,
                        &config.workspace_root,
                        &format!("clash_step_paths[{idx}]"),
                    )?);
                }
            }
            Some(paths)
        }
        None => None,
    };

    if step_path.is_none() && clash_paths.is_none() {
        return Err(ToolDomainError::new(
            "INVALID_INPUT",
            "mcad_inspect requires 'step_path' and/or 'clash_step_paths'",
        ));
    }

    let bridge_cfg = build_mcad_config(args, config)?;

    let inspect_report = if let Some(path) = step_path {
        let rep = inspect_step(&bridge_cfg, &InspectStepRequest { step_path: path })
            .map_err(|err| ToolDomainError::new("MCAD_INSPECT_ERROR", err.to_string()))?;
        Some(to_json_value(&rep, "step_inspect_report")?)
    } else {
        None
    };

    let clash_report = if let Some(paths) = clash_paths {
        let tolerance_mm3 = args.get("tolerance_mm3").and_then(Value::as_f64);
        let rep = check_brep_clash(
            &bridge_cfg,
            &BrepClashRequest {
                step_paths: paths,
                tolerance_mm3,
            },
        )
        .map_err(|err| ToolDomainError::new("MCAD_CLASH_ERROR", err.to_string()))?;
        Some(to_json_value(&rep, "brep_clash_report")?)
    } else {
        None
    };

    Ok(json!({
        "step_inspect": inspect_report,
        "brep_clash": clash_report,
    }))
}

/// Parses and workspace-resolves `CadInputSpec` entries from a tool argument object.
fn parse_cad_inputs(
    args: &Value,
    field: &str,
    workspace_root: &Path,
) -> Result<Vec<CadInputSpec>, ToolDomainError> {
    let raw = args
        .get(field)
        .ok_or_else(|| ToolDomainError::new("INVALID_ARGS", format!("missing '{field}'")))?;
    let mut inputs: Vec<CadInputSpec> = serde_json::from_value(raw.clone())
        .map_err(|err| ToolDomainError::new("INVALID_ARGS", format!("invalid {field}: {err}")))?;
    for (idx, input) in inputs.iter_mut().enumerate() {
        let raw_path = input.path.to_string_lossy().into_owned();
        input.path =
            resolve_clean_path(&raw_path, workspace_root, &format!("{field}[{idx}].path"))?;
    }
    Ok(inputs)
}

/// Parses an optional serde-typed field from `args`.
fn parse_opt_typed<T: serde::de::DeserializeOwned>(
    args: &Value,
    field: &str,
) -> Result<Option<T>, ToolDomainError> {
    match args.get(field) {
        None => Ok(None),
        Some(val) => serde_json::from_value(val.clone())
            .map(Some)
            .map_err(|err| ToolDomainError::new("INVALID_ARGS", format!("invalid {field}: {err}"))),
    }
}

/// Constructs a discovered [`BlenderBridge`] with optional timeout override.
fn build_blender_bridge(
    args: &Value,
    config: &ServerConfig,
) -> Result<BlenderBridge, ToolDomainError> {
    let mut bridge_cfg = BlenderBridgeConfig::for_workspace(&config.workspace_root);
    if let Some(secs) = args.get("timeout_secs").and_then(Value::as_u64) {
        bridge_cfg.timeout = Duration::from_secs(secs);
    }
    BlenderBridge::discover(bridge_cfg)
        .map_err(|err| ToolDomainError::new("BLENDER_UNAVAILABLE", err.to_string()))
}

/// Tool 9: `blender_verify` — strictly read-only headless Blender 5.2 verification job.
fn handle_blender_verify(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let inputs = parse_cad_inputs(args, "inputs", &config.workspace_root)?;
    let datum_checks: Vec<DatumCheckSpec> =
        parse_opt_typed(args, "datum_checks")?.unwrap_or_default();
    let collision_matrix: Option<CollisionMatrixSpec> = parse_opt_typed(args, "collision_matrix")?;
    let usbc_port_sweeps: Vec<UsbcPortSweepSpec> =
        parse_opt_typed(args, "usbc_port_sweeps")?.unwrap_or_default();
    let mesh_audits: Option<MeshAuditSpec> = parse_opt_typed(args, "mesh_audits")?;

    let spec = BlenderJobSpec {
        inputs,
        datum_checks,
        collision_matrix,
        usbc_port_sweeps,
        mesh_audits,
        renders: Vec::new(),
        glb_export: None,
        stl_exports: Vec::new(),
    };

    let bridge = build_blender_bridge(args, config)?;
    let report = bridge
        .run_job(&spec)
        .map_err(|err| ToolDomainError::new("BLENDER_VERIFY_ERROR", err.to_string()))?;
    to_json_value(&report, "blender_verify_report")
}

/// Tool 10: `blender_render` — headless Blender 5.2 PNG renders, GLB Digital Twin, and STL handoffs.
fn handle_blender_render(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let inputs = parse_cad_inputs(args, "inputs", &config.workspace_root)?;
    let mut renders: Vec<RenderSpec> = parse_opt_typed(args, "renders")?.unwrap_or_default();
    for (idx, render) in renders.iter_mut().enumerate() {
        let raw_path = render.output_path.to_string_lossy().into_owned();
        render.output_path = resolve_clean_path(
            &raw_path,
            &config.workspace_root,
            &format!("renders[{idx}].output_path"),
        )?;
    }

    let mut glb_export: Option<GlbExportSpec> = parse_opt_typed(args, "glb_export")?;
    if let Some(ref mut glb) = glb_export {
        let raw_out = glb.output_path.to_string_lossy().into_owned();
        glb.output_path =
            resolve_clean_path(&raw_out, &config.workspace_root, "glb_export.output_path")?;
        if let Some(ref manifest) = glb.manifest_path {
            let raw_manifest = manifest.to_string_lossy().into_owned();
            glb.manifest_path = Some(resolve_clean_path(
                &raw_manifest,
                &config.workspace_root,
                "glb_export.manifest_path",
            )?);
        }
    }

    let mut stl_exports: Vec<StlExportSpec> =
        parse_opt_typed(args, "stl_exports")?.unwrap_or_default();
    for (idx, stl) in stl_exports.iter_mut().enumerate() {
        let raw_path = stl.output_path.to_string_lossy().into_owned();
        stl.output_path = resolve_clean_path(
            &raw_path,
            &config.workspace_root,
            &format!("stl_exports[{idx}].output_path"),
        )?;
    }

    if renders.is_empty() && glb_export.is_none() && stl_exports.is_empty() {
        return Err(ToolDomainError::new(
            "INVALID_INPUT",
            "blender_render requires at least one of 'renders', 'glb_export', or 'stl_exports'",
        ));
    }

    let datum_checks: Vec<DatumCheckSpec> =
        parse_opt_typed(args, "datum_checks")?.unwrap_or_default();
    let collision_matrix: Option<CollisionMatrixSpec> = parse_opt_typed(args, "collision_matrix")?;
    let usbc_port_sweeps: Vec<UsbcPortSweepSpec> =
        parse_opt_typed(args, "usbc_port_sweeps")?.unwrap_or_default();
    let mesh_audits: Option<MeshAuditSpec> = parse_opt_typed(args, "mesh_audits")?;

    let spec = BlenderJobSpec {
        inputs,
        datum_checks,
        collision_matrix,
        usbc_port_sweeps,
        mesh_audits,
        renders,
        glb_export,
        stl_exports,
    };

    let bridge = build_blender_bridge(args, config)?;
    let report = bridge
        .run_job(&spec)
        .map_err(|err| ToolDomainError::new("BLENDER_RENDER_ERROR", err.to_string()))?;
    to_json_value(&report, "blender_render_report")
}

/// Parses a `release_mode` field (`"prototype"` default or `"production"`).
fn parse_release_mode(args: &Value) -> Result<ReleaseMode, ToolDomainError> {
    match opt_str(args, "release_mode").unwrap_or("prototype") {
        "prototype" => Ok(ReleaseMode::Prototype),
        "production" => Ok(ReleaseMode::Production),
        other => Err(ToolDomainError::new(
            "INVALID_ARGS",
            format!("unknown release_mode '{other}'"),
        )),
    }
}

/// Tool 11: `fab_pack_pcbway` — orchestrates ECAD pre-flight, KiCad CAM, MCAD build/copy, and
/// `owo_fab_pack::package_pcbway_release`.
fn handle_fab_pack_pcbway(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let target_name = req_str(args, "target_name")?.to_owned();
    let revision = req_str(args, "revision")?.to_owned();
    let output_dir = resolve_clean_path(
        req_str(args, "output_dir")?,
        &config.workspace_root,
        "output_dir",
    )?;
    let scope = match req_str(args, "scope")? {
        "full" => PcbWayScope::Full,
        "pcb_only" => PcbWayScope::PcbOnly,
        "mjf_only" => PcbWayScope::MjfOnly,
        other => {
            return Err(ToolDomainError::new(
                "INVALID_ARGS",
                format!("unknown scope '{other}'"),
            ));
        }
    };
    let release_mode = parse_release_mode(args)?;
    let gates_path = match opt_str(args, "gates_path") {
        Some(raw) => Some(resolve_clean_path(
            raw,
            &config.workspace_root,
            "gates_path",
        )?),
        None => None,
    };

    let pcb = if let Some(pcb_val) = args.get("pcb") {
        let prefix = req_str(pcb_val, "prefix")?.to_owned();
        let pcb_path = resolve_clean_path(
            req_str(pcb_val, "pcb_path")?,
            &config.workspace_root,
            "pcb.pcb_path",
        )?;
        let sch_path = match opt_str(pcb_val, "sch_path") {
            Some(raw) => Some(resolve_clean_path(
                raw,
                &config.workspace_root,
                "pcb.sch_path",
            )?),
            None => None,
        };
        let conn_path = resolve_clean_path(
            req_str(pcb_val, "connectivity_tests_path")?,
            &config.workspace_root,
            "pcb.connectivity_tests_path",
        )?;
        let bom_rows: Vec<BomRow> = parse_opt_typed(pcb_val, "bom_rows")?
            .ok_or_else(|| ToolDomainError::new("INVALID_ARGS", "missing pcb.bom_rows"))?;
        let fab_notes = if let Some(custom) = parse_opt_typed::<FabNotesSpec>(pcb_val, "fab_notes")?
        {
            custom
        } else {
            match opt_str(pcb_val, "board_preset").unwrap_or("terminal_v3") {
                "pad_v1" => FabNotesSpec::owo_pad_v1(&revision),
                _ => FabNotesSpec::owo_terminal_v3(&revision),
            }
        };

        let suite_toml = read_bounded_utf8_file(&conn_path, "pcb.connectivity_tests_path")?;
        let suite = parse_connectivity_suite(&suite_toml)
            .map_err(|err| ToolDomainError::new("CONNECTIVITY_PARSE_ERROR", err.to_string()))?;

        let primary_sch = sch_path.as_deref().ok_or_else(|| {
            ToolDomainError::new(
                "INVALID_INPUT",
                "fab_pack_pcbway pcb packaging requires 'pcb.sch_path' for ERC, connectivity, and 7-Rule lint",
            )
        })?;
        let sch_text = read_bounded_utf8_file(primary_sch, "pcb.sch_path")?;
        let pcb_text = read_bounded_utf8_file(&pcb_path, "pcb.pcb_path")?;
        let design = DesignIr::from_kicad_files(&sch_text, &pcb_text)
            .map_err(|err| ToolDomainError::new("ECAD_IR_ERROR", err.to_string()))?;
        let netlist = design
            .to_netlist_snapshot()
            .map_err(|err| ToolDomainError::new("ECAD_NETLIST_ERROR", err.to_string()))?;
        let connectivity =
            evaluate_connectivity_with_base_dir(&suite, &netlist, Some(&config.workspace_root))
                .map_err(|err| ToolDomainError::new("CONNECTIVITY_EVAL_ERROR", err.to_string()))?;
        let lint = lint_design(&design, &LintConfig::owo_defaults());

        let runner =
            KicadRunner::discover(KicadRunnerConfig::for_workspace(&config.workspace_root))
                .map_err(|err| ToolDomainError::new("KICAD_UNAVAILABLE", err.to_string()))?;
        let erc = runner
            .run_sch_erc(primary_sch)
            .map_err(|err| ToolDomainError::new("KICAD_ERC_ERROR", err.to_string()))?;
        let refilled_board = runner
            .refill_board_for_export(&pcb_path)
            .map_err(|err| ToolDomainError::new("KICAD_DRC_ERROR", err.to_string()))?;
        let drc = refilled_board.drc_report().clone();

        Some(PcbPackInput {
            prefix,
            fab_notes,
            bom_rows,
            preflight: EcadPreflightReports {
                connectivity,
                erc,
                drc,
                lint,
            },
            cam_source: PcbCamSource::ExportViaKicad {
                runner,
                refilled_board,
                sch_path,
            },
        })
    } else {
        None
    };

    let mcad = if let Some(mcad_val) = args.get("mcad") {
        if let Some(prebuilt_raw) = opt_str(mcad_val, "prebuilt_mcad_dir") {
            let mcad_pcbway_dir = resolve_clean_path(
                prebuilt_raw,
                &config.workspace_root,
                "mcad.prebuilt_mcad_dir",
            )?;
            let mut mjf_mesh_paths = Vec::new();
            if let Some(arr) = mcad_val.get("mjf_mesh_paths").and_then(Value::as_array) {
                for (idx, item) in arr.iter().enumerate() {
                    if let Some(raw) = item.as_str() {
                        mjf_mesh_paths.push(resolve_clean_path(
                            raw,
                            &config.workspace_root,
                            &format!("mcad.mjf_mesh_paths[{idx}]"),
                        )?);
                    }
                }
            }
            Some(McadPackSource::PreBuiltDir {
                mcad_pcbway_dir,
                mjf_mesh_paths,
            })
        } else if let Some(target_raw) = opt_str(mcad_val, "target") {
            let target = parse_mcad_target(target_raw)?;
            let bridge_config = McadBridgeConfig::for_repo_root(&config.workspace_root)
                .map_err(|err| ToolDomainError::new("MCAD_UNAVAILABLE", err.to_string()))?;
            let include_mjf_prototype = opt_bool(mcad_val, "include_mjf_prototype", true);
            Some(McadPackSource::BuildViaBridge {
                target,
                bridge_config: Box::new(bridge_config),
                include_mjf_prototype,
                mjf_3mf_request: None,
            })
        } else {
            return Err(ToolDomainError::new(
                "INVALID_INPUT",
                "fab_pack_pcbway.mcad requires either 'target' or 'prebuilt_mcad_dir'",
            ));
        }
    } else {
        None
    };

    let request = PcbWayPackRequest {
        repo_root: config.workspace_root.clone(),
        gates_path,
        release_mode,
        scope,
        target_name,
        revision,
        output_dir,
        pcb,
        mcad,
        validator_python: None,
        validator_script: None,
        validator_timeout: DEFAULT_VALIDATOR_TIMEOUT,
    };

    let report = package_pcbway_release(&request)
        .map_err(|err| ToolDomainError::new("FAB_PACK_PCBWAY_ERROR", err.to_string()))?;
    to_json_value(&report, "pcbway_pack_report")
}

/// Tool 12: `fab_pack_bambu` — executes Blender printability gate, Bambu `.3mf` plate builder,
/// optional BambuStudio slicing, and SHA-256 manifest emission via `owo_fab_pack::package_bambu_bundle`.
fn handle_fab_pack_bambu(args: &Value, config: &ServerConfig) -> Result<Value, ToolDomainError> {
    let target_name = req_str(args, "target_name")?.to_owned();
    let revision = req_str(args, "revision")?.to_owned();
    let output_dir = resolve_clean_path(
        req_str(args, "output_dir")?,
        &config.workspace_root,
        "output_dir",
    )?;
    let release_mode = parse_release_mode(args)?;
    let gates_path = match opt_str(args, "gates_path") {
        Some(raw) => Some(resolve_clean_path(
            raw,
            &config.workspace_root,
            "gates_path",
        )?),
        None => None,
    };

    let preset = match opt_str(args, "preset") {
        Some("gate1_coupon_plate") => Some(BambuPlatePreset::Gate1CouponPlate),
        Some(other) => {
            return Err(ToolDomainError::new(
                "INVALID_ARGS",
                format!("unknown Bambu plate preset '{other}'"),
            ));
        }
        None => None,
    };

    let mut parts = Vec::new();
    if let Some(arr) = args.get("parts").and_then(Value::as_array) {
        for (idx, item) in arr.iter().enumerate() {
            let step_path = resolve_clean_path(
                req_str(item, "step_path")?,
                &config.workspace_root,
                &format!("parts[{idx}].step_path"),
            )?;
            let name = req_str(item, "name")?.to_owned();
            let extruder = item
                .get("extruder")
                .and_then(Value::as_u64)
                .and_then(|v| u8::try_from(v).ok())
                .ok_or_else(|| {
                    ToolDomainError::new("INVALID_ARGS", format!("invalid parts[{idx}].extruder"))
                })?;
            parts.push(BambuPlatePart {
                step_path,
                name,
                extruder,
            });
        }
    }

    if preset.is_none() && parts.is_empty() {
        return Err(ToolDomainError::new(
            "INVALID_INPUT",
            "fab_pack_bambu requires either 'preset' or non-empty 'parts'",
        ));
    }

    let bed = match opt_str(args, "bed").unwrap_or("256x256") {
        "180x180" => BambuBedPreset::Bed180x180,
        _ => BambuBedPreset::Bed256x256,
    };
    let margin_mm = args.get("margin_mm").and_then(Value::as_f64);
    let plate_name = opt_str(args, "plate_name").map(str::to_owned);

    let blender_inputs = parse_cad_inputs(args, "blender_inputs", &config.workspace_root)?;
    let mut thresholds = BambuPrintGateThresholds::default();
    if let Some(min_wall) = args.get("min_fdm_wall_mm").and_then(Value::as_f64) {
        thresholds.min_fdm_wall_mm = min_wall;
    }
    if let Some(max_overhang_area) = args.get("max_overhang_area_mm2").and_then(Value::as_f64) {
        thresholds.max_overhang_area_mm2 = Some(max_overhang_area);
    }
    if let Some(req_watertight) = args.get("require_watertight").and_then(Value::as_bool) {
        thresholds.require_watertight = req_watertight;
    }
    let overhang_angle_deg = args.get("overhang_angle_deg").and_then(Value::as_f64);

    let blender_bridge = build_blender_bridge(args, config)?;
    let job_spec = BlenderJobSpec {
        inputs: blender_inputs,
        datum_checks: Vec::new(),
        collision_matrix: Some(CollisionMatrixSpec {
            enabled: true,
            intentional_touch_allowlist: Vec::new(),
        }),
        usbc_port_sweeps: Vec::new(),
        mesh_audits: Some(MeshAuditSpec {
            enabled: true,
            parts: None,
            fdm_min_wall_mm: Some(thresholds.min_fdm_wall_mm),
            cnc_min_wall_mm: None,
            overhang_angle_deg,
            require_watertight: Some(thresholds.require_watertight),
        }),
        renders: Vec::new(),
        glb_export: None,
        stl_exports: Vec::new(),
    };

    let mcad_bridge_cfg = McadBridgeConfig::for_repo_root(&config.workspace_root)
        .map_err(|err| ToolDomainError::new("MCAD_UNAVAILABLE", err.to_string()))?;

    let plate_request = BambuPlateRequest {
        preset,
        parts,
        bed,
        margin_mm,
        plate_name,
        output_3mf: output_dir.join(format!("{target_name}-{revision}.3mf")),
        output_step: Some(output_dir.join(format!("{target_name}-{revision}.step"))),
    };

    let slicer_discovery = if opt_bool(args, "disable_slicer", false) {
        BambuSlicerDiscovery::ForceAbsent
    } else {
        BambuSlicerDiscovery::AutoDetect
    };

    let request = BambuBundleRequest {
        repo_root: config.workspace_root.clone(),
        gates_path,
        release_mode,
        target_name,
        revision,
        output_dir,
        blender_gate: BambuBlenderGateSource::RunViaBridge {
            bridge: blender_bridge,
            job_spec,
        },
        thresholds,
        plate_source: BambuPlateSource::BuildViaBridge {
            bridge_config: mcad_bridge_cfg,
            plate_request,
        },
        slicer_discovery,
        slicer_timeout: DEFAULT_SLICER_TIMEOUT,
    };

    let report = package_bambu_bundle(&request)
        .map_err(|err| ToolDomainError::new("FAB_PACK_BAMBU_ERROR", err.to_string()))?;
    to_json_value(&report, "bambu_bundle_report")
}

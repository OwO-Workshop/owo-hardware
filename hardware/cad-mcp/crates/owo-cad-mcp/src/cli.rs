//! Single-binary CLI parser and runner sharing the exact schema registry and dispatch path as MCP (`RULE-027`).

use std::io::{BufRead, Write};
use std::path::PathBuf;

use serde_json::{Value, json};

use crate::dispatch::{CadToolBackend, DispatchOutcome, dispatch_tool_call};
use crate::schema::{all_tool_definitions, tool_definitions_json};
use crate::transport::run_mcp_io;
use crate::{SERVER_NAME, ServerConfig};

/// Parsed CLI command for `owo-cad-mcp`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CliCommand {
    /// Run the synchronous JSON-RPC 2.0 stdio MCP server (default mode).
    ServeStdio {
        /// Workspace root directory (`--workspace <dir>`, defaults to `.`).
        workspace: PathBuf,
        /// When `true`, blocks all write tools with `READ_ONLY_MODE`.
        read_only: bool,
    },
    /// Run `cad_status` through the shared dispatcher.
    Doctor {
        /// Workspace root directory (`--workspace <dir>`, defaults to `.`).
        workspace: PathBuf,
        /// When `true`, prints machine-readable JSON.
        json_output: bool,
    },
    /// Print active tool definitions from the single schema registry.
    Tools {
        /// When `true`, filters output to read-capable tools active in `--read-only`.
        read_only: bool,
        /// When `true`, prints machine-readable `{"tools": [...]}` JSON.
        json_output: bool,
    },
    /// Execute a single tool through the exact same policy, schema validation, and handler as MCP `tools/call`.
    Call {
        /// Tool name from the 12-tool registry.
        tool_name: String,
        /// Raw JSON object arguments string (defaults to `"{}"`).
        json_args: String,
        /// Workspace root directory (`--workspace <dir>`, defaults to `.`).
        workspace: PathBuf,
        /// When `true`, enforces `--read-only` write blocking.
        read_only: bool,
    },
    /// Print CLI usage help text.
    Help,
    /// Print version string.
    Version,
}

/// Parses CLI arguments (excluding `argv[0]`) without pulling any external argument-parsing crate.
pub fn parse_cli_args(args: &[String]) -> Result<CliCommand, String> {
    let Some(first) = args.first().map(String::as_str) else {
        return Ok(CliCommand::ServeStdio {
            workspace: PathBuf::from("."),
            read_only: false,
        });
    };

    match first {
        "-h" | "--help" | "help" => Ok(CliCommand::Help),
        "-V" | "--version" => Ok(CliCommand::Version),
        "doctor" => parse_doctor_args(&args[1..]),
        "tools" => parse_tools_args(&args[1..]),
        "call" => parse_call_args(&args[1..]),
        flag if flag.starts_with('-') => parse_serve_args(args),
        other => Err(format!(
            "unknown subcommand '{other}'. Expected 'doctor', 'tools', 'call', or stdio flags (--workspace, --read-only)"
        )),
    }
}

/// Parses flags for the default stdio MCP server mode.
fn parse_serve_args(args: &[String]) -> Result<CliCommand, String> {
    let mut workspace = PathBuf::from(".");
    let mut read_only = false;
    let mut idx = 0;

    while idx < args.len() {
        match args[idx].as_str() {
            "--workspace" => {
                idx += 1;
                let dir = args
                    .get(idx)
                    .ok_or_else(|| "missing directory value after --workspace".to_owned())?;
                workspace = PathBuf::from(dir);
            }
            "--read-only" => read_only = true,
            "-h" | "--help" => return Ok(CliCommand::Help),
            "-V" | "--version" => return Ok(CliCommand::Version),
            other => return Err(format!("unknown flag '{other}' for stdio server mode")),
        }
        idx += 1;
    }

    Ok(CliCommand::ServeStdio {
        workspace,
        read_only,
    })
}

/// Parses flags for `owo-cad-mcp doctor [--workspace <dir>] [--json]`.
fn parse_doctor_args(args: &[String]) -> Result<CliCommand, String> {
    let mut workspace = PathBuf::from(".");
    let mut json_output = false;
    let mut idx = 0;

    while idx < args.len() {
        match args[idx].as_str() {
            "--workspace" => {
                idx += 1;
                let dir = args
                    .get(idx)
                    .ok_or_else(|| "missing directory value after --workspace".to_owned())?;
                workspace = PathBuf::from(dir);
            }
            "--json" => json_output = true,
            "-h" | "--help" => return Ok(CliCommand::Help),
            other => return Err(format!("unknown flag '{other}' for doctor")),
        }
        idx += 1;
    }

    Ok(CliCommand::Doctor {
        workspace,
        json_output,
    })
}

/// Parses flags for `owo-cad-mcp tools [--read-only] [--json]`.
fn parse_tools_args(args: &[String]) -> Result<CliCommand, String> {
    let mut read_only = false;
    let mut json_output = false;

    for arg in args {
        match arg.as_str() {
            "--read-only" => read_only = true,
            "--json" => json_output = true,
            "-h" | "--help" => return Ok(CliCommand::Help),
            other => return Err(format!("unknown flag '{other}' for tools")),
        }
    }

    Ok(CliCommand::Tools {
        read_only,
        json_output,
    })
}

/// Parses arguments for `owo-cad-mcp call <tool_name> [--json '{...}'] [--workspace <dir>] [--read-only]`.
fn parse_call_args(args: &[String]) -> Result<CliCommand, String> {
    let Some(first) = args.first().map(String::as_str) else {
        return Err("missing <tool_name> after 'call'".to_owned());
    };
    if matches!(first, "-h" | "--help") {
        return Ok(CliCommand::Help);
    }
    if first.starts_with('-') {
        return Err(format!("expected <tool_name> after 'call', got '{first}'"));
    }

    let tool_name = first.to_owned();
    let mut json_args = "{}".to_owned();
    let mut workspace = PathBuf::from(".");
    let mut read_only = false;
    let mut idx = 1;

    while idx < args.len() {
        match args[idx].as_str() {
            "--json" => {
                idx += 1;
                let raw = args
                    .get(idx)
                    .ok_or_else(|| "missing JSON payload after --json".to_owned())?;
                json_args = raw.clone();
            }
            "--workspace" => {
                idx += 1;
                let dir = args
                    .get(idx)
                    .ok_or_else(|| "missing directory value after --workspace".to_owned())?;
                workspace = PathBuf::from(dir);
            }
            "--read-only" => read_only = true,
            "-h" | "--help" => return Ok(CliCommand::Help),
            other => return Err(format!("unknown flag '{other}' for call")),
        }
        idx += 1;
    }

    Ok(CliCommand::Call {
        tool_name,
        json_args,
        workspace,
        read_only,
    })
}

/// Executes the parsed CLI command against injectable I/O streams and returns a POSIX exit code.
pub fn run_cli<R: BufRead, W: Write, E: Write, B: CadToolBackend>(
    args: &[String],
    reader: R,
    mut writer: W,
    mut err_writer: E,
    backend: &B,
) -> i32 {
    let command = match parse_cli_args(args) {
        Ok(cmd) => cmd,
        Err(msg) => {
            let _ = writeln!(err_writer, "error: {msg}");
            return 2;
        }
    };

    match command {
        CliCommand::Help => {
            let _ = write!(writer, "{}", usage_text());
            0
        }
        CliCommand::Version => {
            let _ = writeln!(writer, "{SERVER_NAME} {}", env!("CARGO_PKG_VERSION"));
            0
        }
        CliCommand::ServeStdio {
            workspace,
            read_only,
        } => {
            let config = ServerConfig::new(workspace, read_only);
            match run_mcp_io(reader, writer, err_writer, backend, &config) {
                Ok(()) => 0,
                Err(_) => 1,
            }
        }
        CliCommand::Doctor {
            workspace,
            json_output,
        } => {
            let config = ServerConfig::new(workspace, true);
            match dispatch_tool_call(backend, &config, "cad_status", &json!({})) {
                DispatchOutcome::Success(payload) => {
                    if json_output {
                        write_pretty_json(&mut writer, &payload)
                    } else {
                        write_human_doctor(&mut writer, &payload);
                        0
                    }
                }
                DispatchOutcome::DomainError(err) => {
                    let payload = serde_json::to_value(&err).unwrap_or_else(
                        |_| json!({ "error_code": err.error_code, "message": err.message }),
                    );
                    let _ = write_pretty_json(&mut writer, &payload);
                    1
                }
                DispatchOutcome::InvalidParams(msg) => {
                    let _ = writeln!(err_writer, "error: {msg}");
                    2
                }
            }
        }
        CliCommand::Tools {
            read_only,
            json_output,
        } => {
            if json_output {
                let payload = json!({ "tools": tool_definitions_json(read_only) });
                write_pretty_json(&mut writer, &payload)
            } else {
                for def in all_tool_definitions()
                    .into_iter()
                    .filter(|d| d.is_active_in_mode(read_only))
                {
                    let mode = if def.annotations.read_only_hint {
                        "read"
                    } else {
                        "write"
                    };
                    let _ = writeln!(writer, "{:<24} [{:<5}] {}", def.name, mode, def.description);
                }
                0
            }
        }
        CliCommand::Call {
            tool_name,
            json_args,
            workspace,
            read_only,
        } => {
            let parsed_args: Value = match serde_json::from_str(&json_args) {
                Ok(val) => val,
                Err(err) => {
                    let _ = writeln!(err_writer, "error: invalid --json payload: {err}");
                    return 2;
                }
            };
            let config = ServerConfig::new(workspace, read_only);
            match dispatch_tool_call(backend, &config, &tool_name, &parsed_args) {
                DispatchOutcome::Success(payload) => write_pretty_json(&mut writer, &payload),
                DispatchOutcome::DomainError(err) => {
                    let payload = serde_json::to_value(&err).unwrap_or_else(
                        |_| json!({ "error_code": err.error_code, "message": err.message }),
                    );
                    let _ = write_pretty_json(&mut writer, &payload);
                    1
                }
                DispatchOutcome::InvalidParams(msg) => {
                    let _ = writeln!(err_writer, "error: {msg}");
                    2
                }
            }
        }
    }
}

/// Serializes `payload` as pretty-printed JSON to `writer`, returning exit code `0` or `1`.
fn write_pretty_json<W: Write>(writer: &mut W, payload: &Value) -> i32 {
    match serde_json::to_string_pretty(payload) {
        Ok(rendered) => {
            if writeln!(writer, "{rendered}").is_ok() && writer.flush().is_ok() {
                0
            } else {
                1
            }
        }
        Err(_) => 1,
    }
}

/// Formats a concise human-readable summary of `cad_status` for `owo-cad-mcp doctor`.
fn write_human_doctor<W: Write>(writer: &mut W, payload: &Value) {
    let server = payload
        .get("server")
        .and_then(Value::as_str)
        .unwrap_or(SERVER_NAME);
    let version = payload
        .get("version")
        .and_then(Value::as_str)
        .unwrap_or(env!("CARGO_PKG_VERSION"));
    let workspace = payload
        .get("workspace_root")
        .and_then(Value::as_str)
        .unwrap_or(".");
    let staging = payload
        .get("staging_root")
        .and_then(Value::as_str)
        .unwrap_or("(unavailable)");

    let _ = writeln!(writer, "{server} v{version}");
    let _ = writeln!(writer, "workspace: {workspace}");
    let _ = writeln!(writer, "staging:   {staging}");

    if let Some(toolchains) = payload.get("toolchains").and_then(Value::as_object) {
        for (name, info) in toolchains {
            let available = info
                .get("available")
                .and_then(Value::as_bool)
                .unwrap_or(false);
            let detail = info
                .get("version")
                .or_else(|| info.get("uv_version"))
                .or_else(|| info.get("path"))
                .or_else(|| info.get("error"))
                .and_then(Value::as_str)
                .unwrap_or("absent");
            let status = if available { "OK" } else { "ABSENT" };
            let _ = writeln!(writer, "  {name:<14} [{status:<6}] {detail}");
        }
    }
    let _ = writer.flush();
}

/// Returns concise single-binary CLI usage help text.
fn usage_text() -> &'static str {
    "owo-cad-mcp — Zero-network offline CAD/ECAD/MCAD/Blender/PCBWay stdio MCP server & CLI\n\n\
USAGE:\n  \
  owo-cad-mcp [--workspace <dir>] [--read-only]\n  \
  owo-cad-mcp doctor [--workspace <dir>] [--json]\n  \
  owo-cad-mcp tools [--read-only] [--json]\n  \
  owo-cad-mcp call <tool_name> [--json '{...}'] [--workspace <dir>] [--read-only]\n  \
  owo-cad-mcp --help | --version\n"
}

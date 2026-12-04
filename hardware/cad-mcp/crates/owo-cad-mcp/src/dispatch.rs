//! Single shared tool dispatch path used by both MCP `tools/call` and CLI `doctor`/`call` (`RULE-027`).

use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

use crate::ServerConfig;
use crate::schema::{find_tool_definition, validate_against_schema};

/// Stable error code returned when a write operation is attempted under `--read-only`.
pub const ERROR_CODE_READ_ONLY_MODE: &str = "READ_ONLY_MODE";

/// Domain error returned by policy checks or backend execution.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ToolDomainError {
    /// Stable uppercase machine-readable error code (e.g., `"READ_ONLY_MODE"`).
    pub error_code: String,
    /// Plain-English explanation of the failure.
    pub message: String,
    /// Optional structured diagnostic details.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub details: Option<Value>,
}

impl ToolDomainError {
    /// Creates a domain error with `error_code` and `message`.
    pub fn new(error_code: impl Into<String>, message: impl Into<String>) -> Self {
        Self {
            error_code: error_code.into(),
            message: message.into(),
            details: None,
        }
    }

    /// Attaches structured diagnostic JSON metadata to this domain error.
    #[must_use]
    pub fn with_details(mut self, details: Value) -> Self {
        self.details = Some(details);
        self
    }
}

/// Injectable backend trait executing schema-validated tool calls.
pub trait CadToolBackend {
    /// Executes `tool_name` with validated JSON object `arguments` under `config`.
    fn call_tool(
        &self,
        tool_name: &str,
        arguments: &Value,
        config: &ServerConfig,
    ) -> Result<Value, ToolDomainError>;
}

/// Result of running policy checks, schema validation, and tool execution through the shared dispatcher.
#[derive(Debug, Clone, PartialEq)]
pub enum DispatchOutcome {
    /// Tool succeeded with a structured JSON payload.
    Success(Value),
    /// Tool was blocked by `--read-only` or failed with a structured domain error (`isError: true`).
    DomainError(ToolDomainError),
    /// Unknown tool name or JSON Schema violation (maps to JSON-RPC `-32602` Invalid params).
    InvalidParams(String),
}

impl DispatchOutcome {
    /// Formats a [`DispatchOutcome::Success`] or [`DispatchOutcome::DomainError`] as an MCP `CallToolResult`.
    #[must_use]
    pub fn to_mcp_call_result(&self) -> Option<Value> {
        match self {
            Self::Success(payload) => {
                let text = serde_json::to_string(payload).unwrap_or_else(|_| "{}".to_owned());
                Some(json!({
                    "isError": false,
                    "content": [
                        {
                            "type": "text",
                            "text": text
                        }
                    ]
                }))
            }
            Self::DomainError(err) => {
                let text = serde_json::to_string(err).unwrap_or_else(|_| {
                    format!(
                        "{{\"error_code\":\"{}\",\"message\":\"{}\"}}",
                        err.error_code, err.message
                    )
                });
                Some(json!({
                    "isError": true,
                    "content": [
                        {
                            "type": "text",
                            "text": text
                        }
                    ]
                }))
            }
            Self::InvalidParams(_) => None,
        }
    }
}

/// Executes tool lookup, `--read-only` policy enforcement, recursive JSON Schema validation,
/// and backend invocation through one shared code path (`RULE-027`).
pub fn dispatch_tool_call<B: CadToolBackend>(
    backend: &B,
    config: &ServerConfig,
    tool_name: &str,
    arguments: &Value,
) -> DispatchOutcome {
    let Some(definition) = find_tool_definition(tool_name) else {
        return DispatchOutcome::InvalidParams(format!("unknown tool '{tool_name}'"));
    };

    if !arguments.is_object() {
        return DispatchOutcome::InvalidParams(format!(
            "tool '{tool_name}' arguments must be a JSON object"
        ));
    }

    // Enforce `--read-only` before full required-field validation so write-blocked callers always receive `READ_ONLY_MODE`.
    if config.read_only && definition.requires_write(arguments) {
        return DispatchOutcome::DomainError(ToolDomainError::new(
            ERROR_CODE_READ_ONLY_MODE,
            format!(
                "tool '{tool_name}' requires write access and is blocked while running in --read-only mode"
            ),
        ));
    }

    if let Err(schema_err) = validate_against_schema(arguments, &definition.input_schema) {
        return DispatchOutcome::InvalidParams(format!(
            "invalid arguments for tool '{tool_name}': {schema_err}"
        ));
    }

    match backend.call_tool(tool_name, arguments, config) {
        Ok(payload) => DispatchOutcome::Success(payload),
        Err(domain_err) => DispatchOutcome::DomainError(domain_err),
    }
}

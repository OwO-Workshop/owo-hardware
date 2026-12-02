import type { Readable, Writable } from "node:stream";
import { StringDecoder } from "node:string_decoder";
import { StructuredStderrLogger } from "./logger.js";
import type { OwoTerminalClient } from "./terminal-client.js";
import { MCP_TOOL_DEFINITIONS, executeMcpToolCall } from "./tools.js";

export interface McpStdioServerOptions {
  readonly client: OwoTerminalClient;
  readonly input?: Readable;
  readonly output?: Writable;
  readonly errorOutput?: Writable;
  readonly serverVersion?: string;
}

interface JsonRpcRequest {
  readonly jsonrpc?: string;
  readonly id?: string | number | null;
  readonly method?: string;
  readonly params?: Record<string, unknown>;
}

const DEFAULT_PROTOCOL_VERSION = "2024-11-05";
const SERVER_NAME = "owo-terminal-mcp";

/**
 * Lightweight zero-dependency MCP JSON-RPC 2.0 stdio server.
 * Uses StringDecoder for chunk-safe UTF-8 framing on stdin/stdout and logs JSON lines to stderr.
 */
export class McpStdioServer {
  private readonly client: OwoTerminalClient;
  private readonly input: Readable;
  private readonly output: Writable;
  private readonly logger: StructuredStderrLogger;
  private readonly serverVersion: string;
  private readonly utf8Decoder = new StringDecoder("utf8");
  private readonly inFlightLines = new Set<Promise<void>>();
  private lineBuffer = "";
  private running = false;
  private runGeneration = 0;
  private stopPromise: Promise<void> | null = null;

  private readonly onInputData = (chunk: Buffer | string): void => {
    this.lineBuffer += typeof chunk === "string" ? chunk : this.utf8Decoder.write(chunk);
    let newlineIndex = this.lineBuffer.indexOf("\n");
    while (newlineIndex >= 0) {
      const rawLine = this.lineBuffer.slice(0, newlineIndex).trim();
      this.lineBuffer = this.lineBuffer.slice(newlineIndex + 1);
      if (rawLine.length > 0) {
        this.trackRawLine(rawLine);
      }
      newlineIndex = this.lineBuffer.indexOf("\n");
    }
  };

  private readonly onInputEnd = (): void => {
    const generation = this.runGeneration;
    const trailing = `${this.lineBuffer}${this.utf8Decoder.end()}`.trim();
    this.lineBuffer = "";
    if (trailing.length > 0) {
      this.trackRawLine(trailing);
    }
    if (this.inFlightLines.size === 0) {
      if (this.runGeneration === generation) {
        void this.stop();
      }
      return;
    }
    void Promise.allSettled([...this.inFlightLines]).finally(() => {
      if (this.runGeneration === generation) {
        void this.stop();
      }
    });
  };

  private readonly onInputError = (streamError: Error): void => {
    this.logger.log("error", "stdin_stream_error", { message: streamError.message });
    void this.stop();
  };

  private readonly onOutputError = (streamError: Error): void => {
    this.logger.log("error", "stdout_stream_error", { message: streamError.message });
    void this.stop();
  };

  public constructor(options: McpStdioServerOptions) {
    this.client = options.client;
    this.input = options.input ?? process.stdin;
    this.output = options.output ?? process.stdout;
    this.logger = new StructuredStderrLogger(options.errorOutput ?? process.stderr);
    this.serverVersion = options.serverVersion ?? "0.1.0";
  }

  public start(): void {
    if (this.running) {
      return;
    }
    this.running = true;
    this.runGeneration += 1;
    this.input.on("data", this.onInputData);
    this.input.on("end", this.onInputEnd);
    this.input.on("error", this.onInputError);
    this.output.on("error", this.onOutputError);
    this.logger.log("info", "server_started", { version: this.serverVersion });
  }

  public async stop(): Promise<void> {
    if (this.stopPromise) {
      return this.stopPromise;
    }
    if (!this.running) {
      return;
    }
    this.running = false;
    this.runGeneration += 1;
    this.input.off("data", this.onInputData);
    this.input.off("end", this.onInputEnd);
    this.input.off("error", this.onInputError);
    this.output.off("error", this.onOutputError);

    const stopOperation = (async (): Promise<void> => {
      await this.client.disconnect();
      this.logger.log("info", "server_stopped");
    })();
    this.stopPromise = stopOperation;
    try {
      await stopOperation;
    } finally {
      if (this.stopPromise === stopOperation) {
        this.stopPromise = null;
      }
    }
  }

  private writeMessage(message: Record<string, unknown>): void {
    if (!this.running || this.output.destroyed || this.output.writableEnded) {
      return;
    }
    try {
      this.output.write(`${JSON.stringify(message)}\n`);
    } catch (writeError) {
      const errorMessage = writeError instanceof Error ? writeError.message : String(writeError);
      this.logger.log("error", "stdout_write_failed", { message: errorMessage });
      void this.stop();
    }
  }

  private writeError(id: string | number | null, code: number, message: string): void {
    this.writeMessage({
      jsonrpc: "2.0",
      id,
      error: { code, message },
    });
  }

  private trackRawLine(rawLine: string): void {
    const task = this.handleRawLine(rawLine)
      .catch((unexpectedError: unknown) => {
        const message =
          unexpectedError instanceof Error ? unexpectedError.message : String(unexpectedError);
        this.logger.log("error", "line_handler_unexpected_failure", { message });
      })
      .finally(() => {
        this.inFlightLines.delete(task);
      });
    this.inFlightLines.add(task);
  }

  private async handleRawLine(rawLine: string): Promise<void> {
    let parsed: unknown;
    try {
      parsed = JSON.parse(rawLine);
    } catch {
      this.logger.log("warn", "invalid_json_rpc_line");
      this.writeError(null, -32700, "Parse error: invalid JSON");
      return;
    }

    if (parsed === null || typeof parsed !== "object" || Array.isArray(parsed)) {
      this.writeError(null, -32600, "Invalid Request");
      return;
    }

    const request = parsed as JsonRpcRequest;
    const hasId = Object.prototype.hasOwnProperty.call(request, "id") && request.id !== undefined;
    const requestId = hasId ? (request.id as string | number | null) : null;

    if (typeof request.method !== "string") {
      if (hasId) {
        this.writeError(requestId, -32600, "Invalid Request: missing method");
      }
      return;
    }

    // Per JSON-RPC 2.0, notifications (no id) must not receive responses.
    if (!hasId) {
      return;
    }

    switch (request.method) {
      case "initialize": {
        const requestedVersion =
          typeof request.params?.protocolVersion === "string"
            ? request.params.protocolVersion
            : DEFAULT_PROTOCOL_VERSION;
        this.writeMessage({
          jsonrpc: "2.0",
          id: requestId,
          result: {
            protocolVersion: requestedVersion,
            capabilities: {
              tools: {},
            },
            serverInfo: {
              name: SERVER_NAME,
              version: this.serverVersion,
            },
          },
        });
        return;
      }

      case "ping":
        this.writeMessage({ jsonrpc: "2.0", id: requestId, result: {} });
        return;

      case "tools/list":
        this.writeMessage({
          jsonrpc: "2.0",
          id: requestId,
          result: { tools: MCP_TOOL_DEFINITIONS },
        });
        return;

      case "tools/call": {
        const toolName = request.params?.name;
        const rawArguments = request.params?.arguments;
        if (
          rawArguments !== undefined &&
          (typeof rawArguments !== "object" || rawArguments === null || Array.isArray(rawArguments))
        ) {
          this.writeError(requestId, -32602, "Invalid params: arguments must be a JSON object");
          return;
        }
        const toolArgs = (rawArguments as Record<string, unknown> | undefined) ?? {};

        if (typeof toolName !== "string" || toolName.length === 0) {
          this.writeError(requestId, -32602, "Invalid params: tools/call requires tool name");
          return;
        }

        let result: Awaited<ReturnType<typeof executeMcpToolCall>>;
        try {
          result = await executeMcpToolCall(this.client, toolName, toolArgs);
        } catch (unexpectedError) {
          const message =
            unexpectedError instanceof Error ? unexpectedError.message : String(unexpectedError);
          this.logger.log("error", "tool_call_unexpected_failure", { toolName, message });
          this.writeError(requestId, -32603, `Internal tool execution error: ${message}`);
          return;
        }
        this.writeMessage({
          jsonrpc: "2.0",
          id: requestId,
          result,
        });
        return;
      }

      default:
        this.writeError(requestId, -32601, `Method not found: ${request.method}`);
    }
  }
}

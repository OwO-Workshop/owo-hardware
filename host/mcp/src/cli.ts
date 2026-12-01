#!/usr/bin/env node
import { StructuredStderrLogger } from "./logger.js";
import { McpStdioServer } from "./mcp-server.js";
import { OwoTerminalClient } from "./terminal-client.js";
import { NodeSerialTransportProvider } from "./transport.js";

interface CliConfig {
  readonly preferredPortPath?: string;
  readonly responseTimeoutMs: number;
}

function parseCliConfig(env: NodeJS.ProcessEnv): CliConfig {
  const preferredPortPath = env.OWO_SERIAL_PORT?.trim() || undefined;
  const rawTimeout = env.OWO_RESPONSE_TIMEOUT_MS?.trim();
  let responseTimeoutMs = 1500;
  if (rawTimeout !== undefined && rawTimeout.length > 0) {
    const parsed = Number.parseInt(rawTimeout, 10);
    if (!Number.isInteger(parsed) || parsed < 100 || parsed > 30000) {
      throw new Error(
        `Invalid OWO_RESPONSE_TIMEOUT_MS="${rawTimeout}": expected integer milliseconds in 100..30000`,
      );
    }
    responseTimeoutMs = parsed;
  }
  return { preferredPortPath, responseTimeoutMs };
}

function main(): void {
  const logger = new StructuredStderrLogger(process.stderr);
  let config: CliConfig;
  try {
    config = parseCliConfig(process.env);
  } catch (configError) {
    const message = configError instanceof Error ? configError.message : String(configError);
    logger.log("error", "invalid_configuration", { message });
    process.exit(1);
    return;
  }

  const provider = new NodeSerialTransportProvider();
  const client = new OwoTerminalClient(provider, {
    preferredPortPath: config.preferredPortPath,
    responseTimeoutMs: config.responseTimeoutMs,
  });
  const server = new McpStdioServer({ client });
  server.start();

  const shutdown = (): void => {
    void server.stop().finally(() => {
      process.exit(0);
    });
  };
  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}

main();

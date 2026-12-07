#!/usr/bin/env node
import { loadHardwareConfig } from "./hardware-config-loader.js";
import { StructuredStderrLogger } from "./logger.js";
import { McpStdioServer } from "./mcp-server.js";
import { OwoTerminalClient } from "./terminal-client.js";
import { NodeSerialTransportProvider } from "./transport.js";

function main(): void {
  const logger = new StructuredStderrLogger(process.stderr);
  let config;
  try {
    config = loadHardwareConfig({ env: process.env });
  } catch (configError) {
    const message = configError instanceof Error ? configError.message : String(configError);
    logger.log("error", "invalid_configuration", { message });
    process.exit(1);
    return;
  }

  const provider = new NodeSerialTransportProvider();
  const client = new OwoTerminalClient(provider, {
    preferredPortPath: config.terminal.serial_port,
    responseTimeoutMs: config.terminal.response_timeout_ms,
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

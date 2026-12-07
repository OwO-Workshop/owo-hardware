import { readFileSync } from "node:fs";
import path from "node:path";
import { PassThrough } from "node:stream";
import { describe, expect, it } from "vitest";
import {
  OWO_ERROR_CODE,
  OWO_FRAME_TYPE,
  VirtualOwoTerminal,
  packWireFrame,
} from "@owo-workshop/protocol";
import {
  LOCKED_MCP_TOOL_NAMES,
  McpStdioServer,
  OwoTerminalClient,
  StructuredStderrLogger,
  selectAndRankPortCandidates,
  type SerialByteConnection,
  type SerialPortCandidate,
  type SerialTransportProvider,
} from "../src/index.js";

function createVirtualTransportProvider(
  terminalsByPath: ReadonlyMap<string, VirtualOwoTerminal>,
  candidates: readonly SerialPortCandidate[],
  capturedWireFrames: Uint8Array[] = [],
  options: {
    readonly openDelayMs?: number;
    readonly responseDelayMs?: number;
    readonly dropResponsesAfter?: number;
  } = {},
): { readonly provider: SerialTransportProvider; readonly openCount: () => number } {
  let opens = 0;
  let totalWrites = 0;

  const provider: SerialTransportProvider = {
    async listPorts(): Promise<readonly SerialPortCandidate[]> {
      return candidates;
    },
    async openPort(portPath: string): Promise<SerialByteConnection> {
      opens += 1;
      if (options.openDelayMs && options.openDelayMs > 0) {
        await new Promise((resolve) => setTimeout(resolve, options.openDelayMs));
      }
      const terminal = terminalsByPath.get(portPath);
      if (!terminal) {
        throw new Error(`Port ${portPath} unavailable`);
      }
      let open = true;
      const dataListeners = new Set<(chunk: Uint8Array) => void>();
      const closeListeners = new Set<() => void>();

      return {
        path: portPath,
        isOpen: () => open,
        onData(listener) {
          dataListeners.add(listener);
          return () => {
            dataListeners.delete(listener);
          };
        },
        onClose(listener) {
          closeListeners.add(listener);
          return () => {
            closeListeners.delete(listener);
          };
        },
        async write(bytes: Uint8Array): Promise<void> {
          if (!open) {
            throw new Error("Port is closed");
          }
          totalWrites += 1;
          capturedWireFrames.push(new Uint8Array(bytes));
          if (options.dropResponsesAfter !== undefined && totalWrites > options.dropResponsesAfter) {
            return;
          }
          const responses = terminal.feedWireBytes(bytes);
          const emitResponses = (): void => {
            if (!open) return;
            for (const responseBytes of responses) {
              for (const listener of dataListeners) {
                listener(responseBytes);
              }
            }
          };
          if (options.responseDelayMs && options.responseDelayMs > 0) {
            setTimeout(emitResponses, options.responseDelayMs);
          } else {
            queueMicrotask(emitResponses);
          }
        },
        async close(): Promise<void> {
          if (!open) return;
          open = false;
          terminal.onDisconnect();
          for (const listener of closeListeners) {
            listener();
          }
        },
      };
    },
  };

  return { provider, openCount: () => opens };
}

async function sendRpcAndReadResponse(
  stdin: PassThrough,
  stdout: PassThrough,
  request: Record<string, unknown>,
): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    let buffer = "";
    const onData = (chunk: Buffer): void => {
      buffer += chunk.toString("utf8");
      const newlineIndex = buffer.indexOf("\n");
      if (newlineIndex >= 0) {
        stdout.off("data", onData);
        const line = buffer.slice(0, newlineIndex).trim();
        try {
          resolve(JSON.parse(line) as Record<string, unknown>);
        } catch (parseError) {
          reject(parseError);
        }
      }
    };
    stdout.on("data", onData);
    stdin.write(`${JSON.stringify(request)}\n`);
  });
}

function createPipedStdioHarness(client: OwoTerminalClient): {
  readonly stdin: PassThrough;
  readonly stdout: PassThrough;
  readonly stderr: PassThrough;
  readonly server: McpStdioServer;
  readonly receivedLines: Record<string, unknown>[];
  readonly waitUntilStopped: () => Promise<void>;
} {
  const stdin = new PassThrough();
  const stdout = new PassThrough();
  const stderr = new PassThrough();
  const receivedLines: Record<string, unknown>[] = [];

  let resolveStopped!: () => void;
  let rejectStopped!: (reason: unknown) => void;
  const stoppedPromise = new Promise<void>((resolve, reject) => {
    resolveStopped = resolve;
    rejectStopped = reject;
  });

  let stdoutBuffer = "";
  stdout.on("data", (chunk: Buffer) => {
    stdoutBuffer += chunk.toString("utf8");
    let newlineIndex = stdoutBuffer.indexOf("\n");
    while (newlineIndex >= 0) {
      const line = stdoutBuffer.slice(0, newlineIndex).trim();
      stdoutBuffer = stdoutBuffer.slice(newlineIndex + 1);
      if (line.length > 0) {
        try {
          receivedLines.push(JSON.parse(line) as Record<string, unknown>);
        } catch (parseError) {
          rejectStopped(parseError);
          return;
        }
      }
      newlineIndex = stdoutBuffer.indexOf("\n");
    }
  });

  let stderrBuffer = "";
  stderr.on("data", (chunk: Buffer) => {
    stderrBuffer += chunk.toString("utf8");
    if (stderrBuffer.includes('"event":"server_stopped"')) {
      resolveStopped();
    }
  });

  const server = new McpStdioServer({ client, input: stdin, output: stdout, errorOutput: stderr });
  return {
    stdin,
    stdout,
    stderr,
    server,
    receivedLines,
    waitUntilStopped: () => stoppedPromise,
  };
}

describe("OwO Terminal Mini-MCP server (v1 S1-Audio V3)", () => {
  it("exposes all 6 locked v1 MCP tools and executes end-to-end COBS+CRC16 wire round-trips", async () => {
    const virtualDevice = new VirtualOwoTerminal({ nowMs: () => 42000, padDocked: true });
    const capturedWireFrames: Uint8Array[] = [];
    const { provider } = createVirtualTransportProvider(
      new Map([["/dev/cu.usbmodemOWO1", virtualDevice]]),
      [
        {
          path: "/dev/cu.usbmodemOWO1",
          vendorId: "303a",
          productId: "4001",
          manufacturer: "Espressif",
        },
      ],
      capturedWireFrames,
    );

    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 500 });
    const stdin = new PassThrough();
    const stdout = new PassThrough();
    const stderr = new PassThrough();
    const server = new McpStdioServer({ client, input: stdin, output: stdout, errorOutput: stderr });
    server.start();

    const initResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 1,
      method: "initialize",
      params: { protocolVersion: "2024-11-05", clientInfo: { name: "vitest", version: "1.0.0" } },
    });
    expect((initResp.result as Record<string, unknown>).protocolVersion).toBe("2024-11-05");

    const listResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 2,
      method: "tools/list",
    });
    const tools = ((listResp.result as Record<string, unknown>).tools as Array<{ name: string }>).map(
      (tool) => tool.name,
    );
    expect(tools).toEqual([...LOCKED_MCP_TOOL_NAMES]);

    const avatarResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: {
        name: "set_avatar_state",
        arguments: { state: "working", subtitle: "Compiling...", foley: "pulse_think" },
      },
    });
    const avatarPayload = JSON.parse(
      (avatarResp.result as { content: Array<{ text: string }> }).content[0]?.text ?? "{}",
    ) as Record<string, unknown>;
    expect(avatarPayload.ok).toBe(true);
    expect(avatarPayload.active_avatar).toBe("working");
    expect(avatarPayload.foley_played).toBe(true);

    const foleyResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 4,
      method: "tools/call",
      params: { name: "play_foley", arguments: { clip_id: "ding_happy", volume: 85 } },
    });
    const foleyPayload = JSON.parse(
      (foleyResp.result as { content: Array<{ text: string }> }).content[0]?.text ?? "{}",
    ) as Record<string, unknown>;
    expect(foleyPayload.ok).toBe(true);
    expect(foleyPayload.played).toBe(true);
    expect(foleyPayload.effective_volume).toBe(85);

    const rgbResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 5,
      method: "tools/call",
      params: { name: "set_ambient_rgb", arguments: { mode: "solid", color: "#FFFFFF", brightness: 100 } },
    });
    const rgbPayload = JSON.parse(
      (rgbResp.result as { content: Array<{ text: string }> }).content[0]?.text ?? "{}",
    ) as Record<string, unknown>;
    expect(rgbPayload.ok).toBe(true);
    expect(rgbPayload.clamped).toBe(true);
    expect(Number(rgbPayload.rgb_est_ma)).toBeLessThanOrEqual(180);

    const cardResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 6,
      method: "tools/call",
      params: {
        name: "show_status_card",
        arguments: {
          title: "Tests Passing",
          lines: ["protocol: ok", "mcp: ok"],
          progress: 100,
          accent: "#22C55E",
        },
      },
    });
    const cardPayload = JSON.parse(
      (cardResp.result as { content: Array<{ text: string }> }).content[0]?.text ?? "{}",
    ) as Record<string, unknown>;
    expect(cardPayload.ok).toBe(true);
    expect(cardPayload.card_active).toBe(true);

    const statusResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 7,
      method: "tools/call",
      params: { name: "get_terminal_status", arguments: {} },
    });
    const statusPayload = JSON.parse(
      (statusResp.result as { content: Array<{ text: string }> }).content[0]?.text ?? "{}",
    ) as Record<string, unknown>;
    expect(statusPayload.connected).toBe(true);
    expect(statusPayload.hw_rev).toBe("S1-Audio V3");
    expect(statusPayload.audio_hpf_hz).toBe(300);
    expect(statusPayload.audio_gain_db).toBe(6);

    const clearResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 8,
      method: "tools/call",
      params: { name: "clear_card", arguments: {} },
    });
    const clearPayload = JSON.parse(
      (clearResp.result as { content: Array<{ text: string }> }).content[0]?.text ?? "{}",
    ) as Record<string, unknown>;
    expect(clearPayload.ok).toBe(true);
    expect(clearPayload.card_active).toBe(false);

    // Verify exact captured COBS+CRC16 wire bytes match packWireFrame for handshake
    const expectedHello = packWireFrame(
      OWO_FRAME_TYPE.COMMAND,
      1,
      new TextEncoder().encode('{"cmd":"hello"}'),
    );
    expect(expectedHello.ok).toBe(true);
    if (expectedHello.ok) {
      // Frame 0 is 0x00 flush delimiter; frame 1 is exact COBS+CRC16 hello command
      expect(Array.from(capturedWireFrames[0] ?? [])).toEqual([0x00]);
      expect(capturedWireFrames[1]).toEqual(expectedHello.value);
    }

    await server.stop();
  });

  it("excludes Silicon Labs CP2102N Port 3 (0x10C4) from auto-discovery to avoid DTR auto-reset", () => {
    const ranked = selectAndRankPortCandidates([
      { path: "/dev/cu.Bluetooth-Incoming-Port" },
      { path: "/dev/cu.SLAB_USBtoUART", vendorId: "10c4", productId: "ea60" },
      { path: "/dev/cu.usbmodemOWO1", vendorId: "303a", productId: "4001" },
    ]);
    expect(ranked.map((item) => item.path)).toEqual(["/dev/cu.usbmodemOWO1"]);
  });

  it("serializes concurrent ensureConnected() calls into a single handshake without tearing down ports", async () => {
    const virtualDevice = new VirtualOwoTerminal({ nowMs: () => 1000 });
    const { provider, openCount } = createVirtualTransportProvider(
      new Map([["/dev/cu.usbmodemOWO1", virtualDevice]]),
      [{ path: "/dev/cu.usbmodemOWO1", vendorId: "303a", productId: "4001" }],
      [],
      { openDelayMs: 25 },
    );
    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 500 });

    const [resA, resB] = await Promise.all([
      client.sendCommand({ cmd: "device.info" }),
      client.sendCommand({ cmd: "avatar.set", state: "thinking" }),
    ]);

    expect(resA.ok).toBe(true);
    expect(resB.ok).toBe(true);
    expect(openCount()).toBe(1);
    await client.disconnect();
  });

  it("disconnects wedged port on command timeout so next call recovers cleanly", async () => {
    const virtualDevice = new VirtualOwoTerminal({ nowMs: () => 2000 });
    const { provider } = createVirtualTransportProvider(
      new Map([["/dev/cu.usbmodemOWO1", virtualDevice]]),
      [{ path: "/dev/cu.usbmodemOWO1", vendorId: "303a", productId: "4001" }],
      [],
      // Flush (1) + hello (2) succeed; 3rd write hangs
      { dropResponsesAfter: 2 },
    );
    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 60 });
    const timedOut = await client.sendCommand({ cmd: "device.info" });
    expect(timedOut.ok).toBe(false);
    if (!timedOut.ok) {
      expect(timedOut.error.code).toBe("TIMEOUT");
      expect(timedOut.error.message).not.toContain("TIMEOUT: TIMEOUT:");
    }
    expect(client.getConnectedPortPath()).toBeNull();
  });

  it("handles multi-byte UTF-8 split across stdin chunks and reports graceful unplugged errors", async () => {
    const { provider } = createVirtualTransportProvider(new Map(), []);
    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 200 });
    const stdin = new PassThrough();
    const stdout = new PassThrough();
    const stderr = new PassThrough();
    const server = new McpStdioServer({ client, input: stdin, output: stdout, errorOutput: stderr });
    server.start();

    // Split a 3-byte UTF-8 character ("✓" = 0xE2 0x9C 0x93) right down the middle across two Buffer chunks
    const rawJson = `${JSON.stringify({
      jsonrpc: "2.0",
      id: 10,
      method: "tools/call",
      params: { name: "set_avatar_state", arguments: { state: "happy", subtitle: "Checks ✓" } },
    })}\n`;
    const bytes = Buffer.from(rawJson, "utf8");
    const splitAt = bytes.indexOf(0xe2) + 1;

    const responsePromise = new Promise<Record<string, unknown>>((resolve) => {
      let buf = "";
      stdout.on("data", (chunk: Buffer) => {
        buf += chunk.toString("utf8");
        if (buf.includes("\n")) {
          resolve(JSON.parse(buf.trim()) as Record<string, unknown>);
        }
      });
    });

    stdin.write(bytes.subarray(0, splitAt));
    stdin.write(bytes.subarray(splitAt));

    const resp = await responsePromise;
    const result = resp.result as { isError?: boolean; content: Array<{ text: string }> };
    expect(result.isError).toBe(true);
    const body = JSON.parse(result.content[0]?.text ?? "{}") as Record<string, unknown>;
    expect(body.connected).toBe(false);
    expect(body.error_code).toBe("DEVICE_NOT_CONNECTED");

    await server.stop();
  });

  it("validates tool inputs before sending any wire bytes (PROG-064 checks before effects)", async () => {
    const virtualDevice = new VirtualOwoTerminal({ nowMs: () => 5000 });
    const capturedWireFrames: Uint8Array[] = [];
    const { provider } = createVirtualTransportProvider(
      new Map([["/dev/cu.usbmodemOWO1", virtualDevice]]),
      [{ path: "/dev/cu.usbmodemOWO1", vendorId: "303a", productId: "4001" }],
      capturedWireFrames,
    );
    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 200 });
    const stdin = new PassThrough();
    const stdout = new PassThrough();
    const stderr = new PassThrough();
    const server = new McpStdioServer({ client, input: stdin, output: stdout, errorOutput: stderr });
    server.start();

    const badAvatar = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 20,
      method: "tools/call",
      params: { name: "set_avatar_state", arguments: { state: "angry_invalid" } },
    });
    const badAvatarResult = badAvatar.result as { isError?: boolean; content: Array<{ text: string }> };
    expect(badAvatarResult.isError).toBe(true);
    const parsedErr = JSON.parse(badAvatarResult.content[0]?.text ?? "{}") as Record<string, unknown>;
    expect(parsedErr.code).toBe(OWO_ERROR_CODE.ERR_INVALID_ARG);
    expect(capturedWireFrames.length).toBe(0);

    const badArgsShape = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 21,
      method: "tools/call",
      params: { name: "clear_card", arguments: ["not-an-object"] },
    });
    expect((badArgsShape.error as { code: number }).code).toBe(-32602);
    expect(capturedWireFrames.length).toBe(0);

    await server.stop();
  });

  it("redacts all secret field names in StructuredStderrLogger (PROG-081)", () => {
    const stderr = new PassThrough();
    let logged = "";
    stderr.on("data", (chunk: Buffer) => {
      logged += chunk.toString("utf8");
    });

    const logger = new StructuredStderrLogger(stderr);
    logger.log("info", "secret_redaction_check", {
      api_key: "SUPER_SECRET_KEY",
      auth_token: "SUPER_SECRET_TOKEN",
      wifi_password: "SUPER_SECRET_PASSWORD",
      authorization: "Bearer SUPER_SECRET_AUTH",
      safe_field: "visible_value",
    });

    expect(logged).not.toContain("SUPER_SECRET_KEY");
    expect(logged).not.toContain("SUPER_SECRET_TOKEN");
    expect(logged).not.toContain("SUPER_SECRET_PASSWORD");
    expect(logged).not.toContain("SUPER_SECRET_AUTH");
    expect(logged).toContain("[redacted]");
    expect(logged).toContain("visible_value");
  });

  it("completes all in-flight piped JSON-RPC requests and flushes responses before stdin EOF disconnects serial", async () => {
    const virtualDevice = new VirtualOwoTerminal({ nowMs: () => 6000 });
    const { provider } = createVirtualTransportProvider(
      new Map([["/dev/cu.usbmodemOWO1", virtualDevice]]),
      [{ path: "/dev/cu.usbmodemOWO1", vendorId: "303a", productId: "4001" }],
      [],
      { openDelayMs: 20, responseDelayMs: 15 },
    );
    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 500 });
    const { stdin, server, receivedLines, waitUntilStopped } = createPipedStdioHarness(client);
    server.start();

    const pipedPayload = [
      JSON.stringify({
        jsonrpc: "2.0",
        id: 101,
        method: "tools/call",
        params: { name: "set_avatar_state", arguments: { state: "working", subtitle: "Piped 1" } },
      }),
      JSON.stringify({
        jsonrpc: "2.0",
        id: 102,
        method: "tools/call",
        params: { name: "get_terminal_status", arguments: {} },
      }),
    ].join("\n");

    // Pipe newline-terminated lines and immediately close stdin (EOF)
    stdin.end(`${pipedPayload}\n`);

    await waitUntilStopped();

    expect(receivedLines.length).toBe(2);
    const byId = new Map(receivedLines.map((msg) => [msg.id, msg]));
    const first = byId.get(101);
    const second = byId.get(102);
    expect(first).toBeDefined();
    expect(second).toBeDefined();

    const firstResult = first?.result as { isError?: boolean; content: Array<{ text: string }> };
    expect(firstResult.isError).toBeUndefined();
    const firstPayload = JSON.parse(firstResult.content[0]?.text ?? "{}") as Record<string, unknown>;
    expect(firstPayload.ok).toBe(true);
    expect(firstPayload.active_avatar).toBe("working");

    const secondResult = second?.result as { isError?: boolean; content: Array<{ text: string }> };
    expect(secondResult.isError).toBeUndefined();
    const secondPayload = JSON.parse(secondResult.content[0]?.text ?? "{}") as Record<string, unknown>;
    expect(secondPayload.connected).toBe(true);
    expect(secondPayload.hw_rev).toBe("S1-Audio V3");
    expect(client.getConnectedPortPath()).toBeNull();
  });

  it("drains earlier slow requests even when a fast trailing line arrives right before stdin EOF", async () => {
    const virtualDevice = new VirtualOwoTerminal({ nowMs: () => 7000 });
    const { provider } = createVirtualTransportProvider(
      new Map([["/dev/cu.usbmodemOWO1", virtualDevice]]),
      [{ path: "/dev/cu.usbmodemOWO1", vendorId: "303a", productId: "4001" }],
      [],
      { openDelayMs: 20, responseDelayMs: 15 },
    );
    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 500 });
    const { stdin, server, receivedLines, waitUntilStopped } = createPipedStdioHarness(client);
    server.start();

    // Slow newline-terminated tool call followed by a fast non-newline-terminated ping at EOF
    const slowToolCall = JSON.stringify({
      jsonrpc: "2.0",
      id: 201,
      method: "tools/call",
      params: { name: "get_terminal_status", arguments: {} },
    });
    const trailingPing = JSON.stringify({ jsonrpc: "2.0", id: 202, method: "ping" });
    stdin.end(`${slowToolCall}\n${trailingPing}`);

    await waitUntilStopped();

    expect(receivedLines.length).toBe(2);
    const byId = new Map(receivedLines.map((msg) => [msg.id, msg]));
    expect(byId.get(202)?.result).toEqual({});
    const slowResult = byId.get(201)?.result as { isError?: boolean; content: Array<{ text: string }> };
    expect(slowResult.isError).toBeUndefined();
    const slowPayload = JSON.parse(slowResult.content[0]?.text ?? "{}") as Record<string, unknown>;
    expect(slowPayload.connected).toBe(true);
    expect(slowPayload.ok).toBe(true);
    expect(client.getConnectedPortPath()).toBeNull();
  });

  it("handles concurrent stop() calls and stdout EPIPE stream errors without crashing", async () => {
    const virtualDevice = new VirtualOwoTerminal({ nowMs: () => 9000 });
    const { provider } = createVirtualTransportProvider(
      new Map([["/dev/cu.usbmodemOWO1", virtualDevice]]),
      [{ path: "/dev/cu.usbmodemOWO1", vendorId: "303a", productId: "4001" }],
    );
    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 500 });
    const { stdout, stderr, server, waitUntilStopped } = createPipedStdioHarness(client);
    let stderrText = "";
    stderr.on("data", (chunk: Buffer) => {
      stderrText += chunk.toString("utf8");
    });

    server.start();
    stdout.emit("error", new Error("EPIPE: broken pipe"));
    await Promise.all([waitUntilStopped(), server.stop(), server.stop()]);
    expect(stderrText).toContain('"event":"stdout_stream_error"');
    expect(stderrText).toContain('"event":"server_stopped"');
  });

  it("preserves device NACK responses with connected: true through CobsWireClient delegation", async () => {
    const virtualDevice = new VirtualOwoTerminal({ nowMs: () => 8000, audioRailReady: false });
    const { provider } = createVirtualTransportProvider(
      new Map([["/dev/cu.usbmodemOWO1", virtualDevice]]),
      [{ path: "/dev/cu.usbmodemOWO1", vendorId: "303a", productId: "4001" }],
    );
    const client = new OwoTerminalClient(provider, { responseTimeoutMs: 500 });
    const stdin = new PassThrough();
    const stdout = new PassThrough();
    const stderr = new PassThrough();
    const server = new McpStdioServer({ client, input: stdin, output: stdout, errorOutput: stderr });
    server.start();

    const nackResp = await sendRpcAndReadResponse(stdin, stdout, {
      jsonrpc: "2.0",
      id: 301,
      method: "tools/call",
      params: { name: "play_foley", arguments: { clip_id: "click_confirm" } },
    });
    const result = nackResp.result as { isError?: boolean; content: Array<{ text: string }> };
    expect(result.isError).toBe(true);
    const body = JSON.parse(result.content[0]?.text ?? "{}") as Record<string, unknown>;
    expect(body.connected).toBe(true);
    expect(body.ok).toBe(false);
    expect(body.code).toBe(OWO_ERROR_CODE.ERR_AUDIO_NOT_READY);

    await server.stop();
  });
});

describe("@owo-workshop/mcp universal metadata and safe client docs", () => {
  const mcpRoot = path.resolve(import.meta.dirname, "..");

  it("uses @owo-workshop/mcp package identity with agent-agnostic description", () => {
    const pkg = JSON.parse(readFileSync(path.join(mcpRoot, "package.json"), "utf8")) as {
      name?: string;
      description?: string;
    };
    expect(pkg.name).toBe("@owo-workshop/mcp");
    expect(pkg.description).toBe(
      "Agent-agnostic MCP server bridging AI coding sessions to OwO Terminal S1-Audio (V3) over the open USB Wire Protocol v1",
    );
  });

  it("documents 6+ MCP clients with zero sh -c or npx registry fallback snippets and canonical repo URL", () => {
    const readme = readFileSync(path.join(mcpRoot, "README.md"), "utf8");
    expect(readme).not.toMatch(/\bsh\s+-c\b/);
    expect(readme).not.toMatch(/\bnpx\b/);
    expect(readme).not.toContain("1-Line Claude Install");
    expect(readme).not.toContain("constdecimalserrno/owo-terminal");
    expect(readme).toContain("OwO-Workshop/owo-hardware");
    for (const clientName of [
      "Claude Code",
      "Antigravity",
      "Codex",
      "OpenCode",
      "Cursor",
      "Windsurf",
      "Zed",
      "Goose",
    ]) {
      expect(readme, `README must document ${clientName}`).toContain(clientName);
    }
  });
});

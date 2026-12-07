import {
  CobsWireClient,
  OWO_PROTOCOL_VERSION_V1,
  OWO_USB_DEFAULT_BAUD_RATE,
  OWO_USB_ESPRESSIF_VENDOR_ID,
  OWO_USB_SILABS_CP2102N_VENDOR_ID,
  err,
  ok,
  type CobsClientError,
  type DeviceHelloResponse,
  type Result,
  type WireByteLink,
  type WireResponseEnvelope,
} from "@owo-workshop/protocol";
import type {
  SerialByteConnection,
  SerialPortCandidate,
  SerialTransportProvider,
} from "./transport.js";

export type OwoTransportErrorCode =
  | "DEVICE_NOT_CONNECTED"
  | "HANDSHAKE_FAILED"
  | "TIMEOUT"
  | "IO_ERROR"
  | "PROTOCOL_ERROR";

export class OwoTransportError extends Error {
  public readonly code: OwoTransportErrorCode;

  public constructor(code: OwoTransportErrorCode, message: string) {
    super(`${code}: ${message}`);
    this.name = "OwoTransportError";
    this.code = code;
  }
}

export interface OwoTerminalClientOptions {
  readonly preferredPortPath?: string;
  readonly baudRate?: number;
  readonly responseTimeoutMs?: number;
  readonly probeTimeoutMs?: number;
}

const DEFAULT_RESPONSE_TIMEOUT_MS = 1500;
const DEFAULT_PROBE_TIMEOUT_MS = 600;
const IGNORED_PORT_PATTERN = /bluetooth|debug-console|wlan/i;

function parseVendorIdHex(vendorId: string | undefined): number | null {
  if (!vendorId) return null;
  const cleaned = vendorId.replace(/^0x/i, "").trim();
  const parsed = Number.parseInt(cleaned, 16);
  return Number.isNaN(parsed) ? null : parsed;
}

function toWireByteLink(connection: SerialByteConnection): WireByteLink {
  return {
    isOpen: () => connection.isOpen(),
    onData: (listener) => connection.onData(listener),
    onDisconnect: (listener) => connection.onClose(listener),
    write: (bytes) => connection.write(bytes),
    close: () => connection.close(),
  };
}

function toTransportError(error: CobsClientError): OwoTransportError {
  const code: OwoTransportErrorCode =
    error.code === "NOT_CONNECTED" ? "DEVICE_NOT_CONNECTED" : error.code;
  return new OwoTransportError(code, error.detail);
}

/**
 * Selects safe serial ports for auto-discovery:
 * - Always excludes Silicon Labs CP2102N (0x10C4, Hub Port 3 flashing UART) unless explicitly
 *   selected via preferredPortPath, so DTR assertion never triggers an unintended ESP32-S3 reset.
 * - Prioritizes explicit preferredPortPath, then Espressif native USB CDC (0x303A).
 */
export function selectAndRankPortCandidates(
  candidates: readonly SerialPortCandidate[],
  preferredPortPath?: string,
): SerialPortCandidate[] {
  const safeCandidates = candidates.filter((candidate) => {
    if (candidate.path === preferredPortPath) {
      return true;
    }
    if (IGNORED_PORT_PATTERN.test(candidate.path)) {
      return false;
    }
    const vid = parseVendorIdHex(candidate.vendorId);
    if (vid === OWO_USB_SILABS_CP2102N_VENDOR_ID) {
      return false;
    }
    return vid === OWO_USB_ESPRESSIF_VENDOR_ID;
  });

  return [...safeCandidates].sort((left, right) => {
    const leftPreferred = left.path === preferredPortPath ? 1 : 0;
    const rightPreferred = right.path === preferredPortPath ? 1 : 0;
    return rightPreferred - leftPreferred;
  });
}

/**
 * OwO Terminal Wire Protocol v1 host client with single-flight USB auto-discovery,
 * shared CobsWireClient framing/correlation, timeout teardown, and graceful unplugged recovery.
 */
export class OwoTerminalClient {
  private readonly provider: SerialTransportProvider;
  private readonly preferredPortPath: string | undefined;
  private readonly baudRate: number;
  private readonly responseTimeoutMs: number;
  private readonly probeTimeoutMs: number;
  private readonly wireClient: CobsWireClient;

  private connectingPromise: Promise<Result<DeviceHelloResponse, OwoTransportError>> | null = null;
  private connectedPortPath: string | null = null;
  private lastHello: DeviceHelloResponse | null = null;
  private connectionGeneration = 0;

  public constructor(provider: SerialTransportProvider, options: OwoTerminalClientOptions = {}) {
    this.provider = provider;
    this.preferredPortPath = options.preferredPortPath;
    this.baudRate = options.baudRate ?? OWO_USB_DEFAULT_BAUD_RATE;
    this.responseTimeoutMs = options.responseTimeoutMs ?? DEFAULT_RESPONSE_TIMEOUT_MS;
    this.probeTimeoutMs = options.probeTimeoutMs ?? DEFAULT_PROBE_TIMEOUT_MS;
    this.wireClient = new CobsWireClient({
      defaultTimeoutMs: this.responseTimeoutMs,
      onDisconnect: () => {
        this.connectionGeneration += 1;
        this.connectedPortPath = null;
        this.lastHello = null;
      },
    });
  }

  public getConnectedPortPath(): string | null {
    return this.wireClient.isConnected() ? this.connectedPortPath : null;
  }

  public async disconnect(): Promise<void> {
    this.connectionGeneration += 1;
    this.connectedPortPath = null;
    this.lastHello = null;
    await this.wireClient.disconnect("serial connection closed");
  }

  public async ensureConnected(): Promise<Result<DeviceHelloResponse, OwoTransportError>> {
    if (this.wireClient.isConnected() && this.lastHello) {
      return ok(this.lastHello);
    }
    if (this.connectingPromise) {
      return this.connectingPromise;
    }

    const connectOperation = this.performConnect();
    this.connectingPromise = connectOperation;
    try {
      return await connectOperation;
    } finally {
      if (this.connectingPromise === connectOperation) {
        this.connectingPromise = null;
      }
    }
  }

  public async sendCommand(
    commandObject: Record<string, unknown>,
  ): Promise<Result<WireResponseEnvelope, OwoTransportError>> {
    const connected = await this.ensureConnected();
    if (!connected.ok) {
      return connected;
    }
    return this.sendOnActiveConnection(commandObject, this.responseTimeoutMs);
  }

  private async performConnect(): Promise<Result<DeviceHelloResponse, OwoTransportError>> {
    await this.disconnect();

    let candidates: readonly SerialPortCandidate[];
    try {
      candidates = await this.provider.listPorts();
    } catch (listError) {
      const message = listError instanceof Error ? listError.message : String(listError);
      return err(new OwoTransportError("IO_ERROR", `failed to enumerate serial ports: ${message}`));
    }

    const ranked = selectAndRankPortCandidates(candidates, this.preferredPortPath);
    if (this.preferredPortPath && !ranked.some((item) => item.path === this.preferredPortPath)) {
      ranked.unshift({ path: this.preferredPortPath });
    }

    if (ranked.length === 0) {
      return err(
        new OwoTransportError(
          "DEVICE_NOT_CONNECTED",
          "no OwO Terminal USB CDC port detected (VID 0x303A); connect USB-C or set OWO_SERIAL_PORT",
        ),
      );
    }

    for (const candidate of ranked) {
      const probeResult = await this.tryConnectAndHandshake(candidate.path);
      if (probeResult.ok) {
        return probeResult;
      }
    }

    return err(
      new OwoTransportError(
        "DEVICE_NOT_CONNECTED",
        `probed ${ranked.length} serial port(s) without a valid OwO Terminal v1 hello response`,
      ),
    );
  }

  private async tryConnectAndHandshake(
    portPath: string,
  ): Promise<Result<DeviceHelloResponse, OwoTransportError>> {
    let connection: SerialByteConnection;
    try {
      connection = await this.provider.openPort(portPath, this.baudRate);
    } catch (openError) {
      const message = openError instanceof Error ? openError.message : String(openError);
      return err(new OwoTransportError("IO_ERROR", `unable to open ${portPath}: ${message}`));
    }

    this.connectionGeneration += 1;
    this.connectedPortPath = portPath;
    this.wireClient.attach(toWireByteLink(connection));

    // Flush stale line bytes with a single 0x00 delimiter before handshake (docs/PROTOCOL.md §2).
    const flushResult = await this.wireClient.flush();
    if (!flushResult.ok) {
      await this.disconnect();
      if (flushResult.error.code === "IO_ERROR") {
        return err(
          new OwoTransportError("IO_ERROR", `flush write failed on ${portPath}: ${flushResult.error.detail}`),
        );
      }
      return err(toTransportError(flushResult.error));
    }

    const helloResult = await this.sendOnActiveConnection({ cmd: "hello" }, this.probeTimeoutMs);
    if (!helloResult.ok) {
      await this.disconnect();
      return helloResult;
    }

    const envelope = helloResult.value;
    if (
      !envelope.ok ||
      envelope.protocol_version !== OWO_PROTOCOL_VERSION_V1 ||
      typeof envelope.hw_rev !== "string"
    ) {
      await this.disconnect();
      return err(
        new OwoTransportError("HANDSHAKE_FAILED", `port ${portPath} did not return valid OwO v1 hello`),
      );
    }

    const helloResponse = envelope as DeviceHelloResponse;
    this.lastHello = helloResponse;
    return ok(helloResponse);
  }

  private async sendOnActiveConnection(
    commandObject: Record<string, unknown>,
    timeoutMs: number,
  ): Promise<Result<WireResponseEnvelope, OwoTransportError>> {
    const activeGeneration = this.connectionGeneration;
    const responseResult = await this.wireClient.sendCommand(commandObject, timeoutMs);
    if (!responseResult.ok) {
      if (
        (responseResult.error.code === "TIMEOUT" || responseResult.error.code === "IO_ERROR") &&
        this.connectionGeneration === activeGeneration
      ) {
        // Tear down a timed-out/wedged serial port so the next call re-discovers cleanly.
        await this.disconnect();
      }
      return err(toTransportError(responseResult.error));
    }
    return responseResult;
  }
}

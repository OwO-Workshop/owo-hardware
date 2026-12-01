import {
  OWO_PROTOCOL_FRAME_DELIMITER,
  OWO_PROTOCOL_VERSION_V1,
  OWO_USB_DEFAULT_BAUD_RATE,
  OWO_USB_ESPRESSIF_VENDOR_ID,
  OWO_USB_SILABS_CP2102N_VENDOR_ID,
  WireFrameStreamDecoder,
  decodeWireResponseFrame,
  encodeJsonCommandFrame,
  err,
  ok,
  type DeviceHelloResponse,
  type Result,
  type WireResponseEnvelope,
} from "@owo-terminal/protocol";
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

interface PendingRequest {
  readonly resolve: (value: Result<WireResponseEnvelope, OwoTransportError>) => void;
  readonly timer: ReturnType<typeof setTimeout>;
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
 * COBS+CRC16 sequence correlation, timeout teardown, and graceful unplugged recovery.
 */
export class OwoTerminalClient {
  private readonly provider: SerialTransportProvider;
  private readonly preferredPortPath: string | undefined;
  private readonly baudRate: number;
  private readonly responseTimeoutMs: number;
  private readonly probeTimeoutMs: number;

  private connection: SerialByteConnection | null = null;
  private unsubscribeData: (() => void) | null = null;
  private unsubscribeClose: (() => void) | null = null;
  private readonly streamDecoder = new WireFrameStreamDecoder();
  private readonly pendingBySeq = new Map<number, PendingRequest>();
  private connectingPromise: Promise<Result<DeviceHelloResponse, OwoTransportError>> | null = null;
  private nextSequenceId = 1;
  private connectedPortPath: string | null = null;
  private lastHello: DeviceHelloResponse | null = null;

  public constructor(provider: SerialTransportProvider, options: OwoTerminalClientOptions = {}) {
    this.provider = provider;
    this.preferredPortPath = options.preferredPortPath;
    this.baudRate = options.baudRate ?? OWO_USB_DEFAULT_BAUD_RATE;
    this.responseTimeoutMs = options.responseTimeoutMs ?? DEFAULT_RESPONSE_TIMEOUT_MS;
    this.probeTimeoutMs = options.probeTimeoutMs ?? DEFAULT_PROBE_TIMEOUT_MS;
  }

  public getConnectedPortPath(): string | null {
    return this.connection?.isOpen() ? this.connectedPortPath : null;
  }

  public async disconnect(): Promise<void> {
    this.failAllPending(new OwoTransportError("DEVICE_NOT_CONNECTED", "serial connection closed"));
    if (this.unsubscribeData) {
      this.unsubscribeData();
      this.unsubscribeData = null;
    }
    if (this.unsubscribeClose) {
      this.unsubscribeClose();
      this.unsubscribeClose = null;
    }
    const existing = this.connection;
    this.connection = null;
    this.connectedPortPath = null;
    this.lastHello = null;
    this.streamDecoder.reset();
    if (existing) {
      try {
        await existing.close();
      } catch {
        // Closing an already-unplugged USB CDC port can fail on OS teardown; keep state clean.
      }
    }
  }

  public async ensureConnected(): Promise<Result<DeviceHelloResponse, OwoTransportError>> {
    if (this.connection?.isOpen() && this.lastHello) {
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

    this.attachConnection(connection, portPath);

    try {
      // Flush stale line bytes with a single 0x00 delimiter before handshake (docs/PROTOCOL.md §2).
      await connection.write(new Uint8Array([OWO_PROTOCOL_FRAME_DELIMITER]));
    } catch (flushError) {
      await this.disconnect();
      const message = flushError instanceof Error ? flushError.message : String(flushError);
      return err(new OwoTransportError("IO_ERROR", `flush write failed on ${portPath}: ${message}`));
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

  private attachConnection(connection: SerialByteConnection, portPath: string): void {
    this.connection = connection;
    this.connectedPortPath = portPath;
    this.streamDecoder.reset();

    this.unsubscribeData = connection.onData((chunk) => {
      const frames = this.streamDecoder.feed(chunk);
      for (const frameResult of frames) {
        if (!frameResult.ok) {
          continue;
        }
        const decoded = decodeWireResponseFrame(frameResult.value);
        if (!decoded.ok) {
          continue;
        }
        const pending = this.pendingBySeq.get(frameResult.value.sequenceId);
        if (!pending) {
          continue;
        }
        clearTimeout(pending.timer);
        this.pendingBySeq.delete(frameResult.value.sequenceId);
        pending.resolve(ok(decoded.value));
      }
    });

    this.unsubscribeClose = connection.onClose(() => {
      if (this.connection === connection) {
        this.connection = null;
        this.connectedPortPath = null;
        this.lastHello = null;
        this.failAllPending(new OwoTransportError("DEVICE_NOT_CONNECTED", "OwO Terminal disconnected"));
      }
    });
  }

  private async sendOnActiveConnection(
    commandObject: Record<string, unknown>,
    timeoutMs: number,
  ): Promise<Result<WireResponseEnvelope, OwoTransportError>> {
    const active = this.connection;
    if (!active || !active.isOpen()) {
      return err(new OwoTransportError("DEVICE_NOT_CONNECTED", "serial connection not open"));
    }

    const sequenceId = this.allocateSequenceId();
    const packed = encodeJsonCommandFrame(sequenceId, commandObject);
    if (!packed.ok) {
      return err(new OwoTransportError("PROTOCOL_ERROR", packed.error.message));
    }

    const responsePromise = new Promise<Result<WireResponseEnvelope, OwoTransportError>>((resolve) => {
      const timer = setTimeout(() => {
        this.pendingBySeq.delete(sequenceId);
        // Tear down a timed-out/wedged serial port so the next call re-discovers cleanly.
        void this.disconnect();
        resolve(
          err(
            new OwoTransportError(
              "TIMEOUT",
              `command "${String(commandObject.cmd)}" timed out after ${timeoutMs} ms`,
            ),
          ),
        );
      }, timeoutMs);

      this.pendingBySeq.set(sequenceId, { resolve, timer });
    });

    try {
      await active.write(packed.value);
    } catch (writeError) {
      const pending = this.pendingBySeq.get(sequenceId);
      if (pending) {
        clearTimeout(pending.timer);
        this.pendingBySeq.delete(sequenceId);
      }
      await this.disconnect();
      const message = writeError instanceof Error ? writeError.message : String(writeError);
      return err(new OwoTransportError("IO_ERROR", `serial write failed: ${message}`));
    }

    return responsePromise;
  }

  private allocateSequenceId(): number {
    const current = this.nextSequenceId;
    this.nextSequenceId = this.nextSequenceId >= 0xffff ? 1 : this.nextSequenceId + 1;
    return current;
  }

  private failAllPending(error: OwoTransportError): void {
    for (const [seq, pending] of this.pendingBySeq.entries()) {
      clearTimeout(pending.timer);
      this.pendingBySeq.delete(seq);
      pending.resolve(err(error));
    }
  }
}

import { OWO_FRAME_TYPE, OWO_PROTOCOL_FRAME_DELIMITER } from "./constants.js";
import { WireFrameStreamDecoder } from "./cobs-crc.js";
import { err, ok, type OwoProtocolError, type Result } from "./errors.js";
import {
  decodeTelemetryEventFrame,
  decodeWireResponseFrame,
  encodeJsonCommandFrame,
  type TelemetryStateEvent,
  type WireResponseEnvelope,
} from "./messages.js";

const DEFAULT_RESPONSE_TIMEOUT_MS = 1500;
const MAX_SEQUENCE_ID = 0xffff;
const FLUSH_DELIMITER_FRAME = new Uint8Array([OWO_PROTOCOL_FRAME_DELIMITER]);

/** Minimal byte-stream seam shared by Node serialport (MCP) and browser WebSerial (Web). */
export interface WireByteLink {
  isOpen?(): boolean;
  onData(listener: (chunk: Uint8Array) => void): () => void;
  onDisconnect?(listener: () => void): () => void;
  write(bytes: Uint8Array): Promise<void>;
  close(): Promise<void>;
}

export type CobsClientErrorCode = "NOT_CONNECTED" | "TIMEOUT" | "IO_ERROR" | "PROTOCOL_ERROR";

export class CobsClientError extends Error {
  public readonly code: CobsClientErrorCode;
  public readonly protocolError: OwoProtocolError | undefined;

  public constructor(
    code: CobsClientErrorCode,
    message: string,
    protocolError?: OwoProtocolError,
  ) {
    super(`${code}: ${message}`);
    this.name = "CobsClientError";
    this.code = code;
    this.protocolError = protocolError;
  }
}

export interface CobsWireClientOptions {
  readonly defaultTimeoutMs?: number;
  readonly onEvent?: (event: TelemetryStateEvent) => void;
  readonly onDisconnect?: () => void;
}

interface PendingWireRequest {
  readonly resolve: (value: Result<WireResponseEnvelope, CobsClientError>) => void;
  readonly timer: ReturnType<typeof setTimeout>;
}

/**
 * Shared COBS+CRC16 request/response client over any byte-stream transport (RULE-027).
 * Owns WireFrameStreamDecoder, uint16 sequence correlation, timeout teardown, and optional telemetry dispatch.
 */
export class CobsWireClient {
  private readonly defaultTimeoutMs: number;
  private readonly onEvent: ((event: TelemetryStateEvent) => void) | undefined;
  private readonly onDisconnect: (() => void) | undefined;
  private readonly streamDecoder = new WireFrameStreamDecoder();
  private readonly pendingBySeq = new Map<number, PendingWireRequest>();

  private link: WireByteLink | null = null;
  private unsubscribeData: (() => void) | null = null;
  private unsubscribeDisconnect: (() => void) | null = null;
  private nextSequenceId = 1;

  public constructor(options: CobsWireClientOptions = {}) {
    this.defaultTimeoutMs = options.defaultTimeoutMs ?? DEFAULT_RESPONSE_TIMEOUT_MS;
    this.onEvent = options.onEvent;
    this.onDisconnect = options.onDisconnect;
  }

  public isConnected(): boolean {
    if (this.link === null) {
      return false;
    }
    return this.link.isOpen ? this.link.isOpen() : true;
  }

  public attach(link: WireByteLink): void {
    if (this.link !== null) {
      this.clearAttachedLink(new CobsClientError("NOT_CONNECTED", "wire link replaced"));
    }

    this.link = link;
    this.streamDecoder.reset();

    this.unsubscribeData = link.onData((chunk) => {
      this.handleIncomingBytes(chunk);
    });

    if (link.onDisconnect) {
      this.unsubscribeDisconnect = link.onDisconnect(() => {
        if (this.link !== link) {
          return;
        }
        this.clearAttachedLink(new CobsClientError("NOT_CONNECTED", "wire link disconnected"));
        this.onDisconnect?.();
      });
    }
  }

  public async flush(): Promise<Result<void, CobsClientError>> {
    const activeLink = this.link;
    if (!activeLink || (activeLink.isOpen && !activeLink.isOpen())) {
      return err(new CobsClientError("NOT_CONNECTED", "wire link not open"));
    }

    try {
      await activeLink.write(FLUSH_DELIMITER_FRAME);
      return ok(undefined);
    } catch (flushError) {
      const message = flushError instanceof Error ? flushError.message : String(flushError);
      return err(new CobsClientError("IO_ERROR", `flush write failed: ${message}`));
    }
  }

  public async sendCommand(
    commandObject: Record<string, unknown>,
    timeoutMs: number = this.defaultTimeoutMs,
  ): Promise<Result<WireResponseEnvelope, CobsClientError>> {
    const activeLink = this.link;
    if (!activeLink || (activeLink.isOpen && !activeLink.isOpen())) {
      return err(new CobsClientError("NOT_CONNECTED", "wire link not open"));
    }

    const sequenceId = this.peekAvailableSequenceId();
    if (sequenceId === null) {
      return err(
        new CobsClientError("PROTOCOL_ERROR", "all uint16 sequence IDs are currently in flight"),
      );
    }

    const packed = encodeJsonCommandFrame(sequenceId, commandObject);
    if (!packed.ok) {
      return err(new CobsClientError("PROTOCOL_ERROR", packed.error.message, packed.error));
    }

    this.nextSequenceId = sequenceId >= MAX_SEQUENCE_ID ? 1 : sequenceId + 1;

    const responsePromise = new Promise<Result<WireResponseEnvelope, CobsClientError>>((resolve) => {
      const timer = setTimeout(() => {
        this.pendingBySeq.delete(sequenceId);
        resolve(
          err(
            new CobsClientError(
              "TIMEOUT",
              `command "${String(commandObject.cmd)}" timed out after ${timeoutMs} ms`,
            ),
          ),
        );
      }, timeoutMs);

      this.pendingBySeq.set(sequenceId, { resolve, timer });
    });

    try {
      await activeLink.write(packed.value);
    } catch (writeError) {
      const pending = this.pendingBySeq.get(sequenceId);
      if (pending) {
        clearTimeout(pending.timer);
        this.pendingBySeq.delete(sequenceId);
      }
      const message = writeError instanceof Error ? writeError.message : String(writeError);
      return err(new CobsClientError("IO_ERROR", `write failed: ${message}`));
    }

    return responsePromise;
  }

  public async disconnect(reason: string = "connection closed"): Promise<void> {
    const existing = this.link;
    this.clearAttachedLink(new CobsClientError("NOT_CONNECTED", reason));
    if (existing) {
      try {
        await existing.close();
      } catch {
        // Closing an already-unplugged serial link can throw on OS teardown; keep state clean.
      }
    }
  }

  private handleIncomingBytes(chunk: Uint8Array): void {
    const frames = this.streamDecoder.feed(chunk);
    for (const frameResult of frames) {
      if (!frameResult.ok) {
        continue;
      }
      const frame = frameResult.value;
      if (frame.frameType === OWO_FRAME_TYPE.RESPONSE) {
        const decoded = decodeWireResponseFrame(frame);
        if (!decoded.ok) {
          continue;
        }
        const pending = this.pendingBySeq.get(frame.sequenceId);
        if (!pending) {
          continue;
        }
        clearTimeout(pending.timer);
        this.pendingBySeq.delete(frame.sequenceId);
        pending.resolve(ok(decoded.value));
      } else if (frame.frameType === OWO_FRAME_TYPE.EVENT && this.onEvent) {
        const eventResult = decodeTelemetryEventFrame(frame);
        if (eventResult.ok) {
          this.onEvent(eventResult.value);
        }
      }
    }
  }

  private peekAvailableSequenceId(): number | null {
    let candidate = this.nextSequenceId;
    for (let attempts = 0; attempts < MAX_SEQUENCE_ID; attempts += 1) {
      if (!this.pendingBySeq.has(candidate)) {
        return candidate;
      }
      candidate = candidate >= MAX_SEQUENCE_ID ? 1 : candidate + 1;
    }
    return null;
  }

  private clearAttachedLink(error: CobsClientError): void {
    this.failAllPending(error);
    if (this.unsubscribeData) {
      this.unsubscribeData();
      this.unsubscribeData = null;
    }
    if (this.unsubscribeDisconnect) {
      this.unsubscribeDisconnect();
      this.unsubscribeDisconnect = null;
    }
    this.link = null;
    this.streamDecoder.reset();
  }

  private failAllPending(error: CobsClientError): void {
    for (const [seq, pending] of this.pendingBySeq.entries()) {
      clearTimeout(pending.timer);
      this.pendingBySeq.delete(seq);
      pending.resolve(err(error));
    }
  }
}

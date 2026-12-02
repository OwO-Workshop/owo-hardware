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

/** Default per-command response timeout in milliseconds when callers omit an override. */
const DEFAULT_RESPONSE_TIMEOUT_MS = 1500;
/** Maximum 32-bit signed delay accepted by JS/Node setTimeout without clamping or overflow warning. */
const MAX_TIMEOUT_MS = 2_147_483_647;
/** Upper bound of non-zero uint16 wire sequence IDs (0 is reserved for unsolicited events and framing errors). */
const MAX_SEQUENCE_ID = 0xffff;

function isValidTimeoutMs(timeoutMs: number): boolean {
  return Number.isFinite(timeoutMs) && timeoutMs > 0 && timeoutMs <= MAX_TIMEOUT_MS;
}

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
  /** Unprefixed error detail so callers wrapping this error avoid doubled error-code prefixes. */
  public readonly detail: string;
  public readonly protocolError: OwoProtocolError | undefined;

  public constructor(
    code: CobsClientErrorCode,
    detail: string,
    protocolError?: OwoProtocolError,
  ) {
    super(`${code}: ${detail}`);
    this.name = "CobsClientError";
    this.code = code;
    this.detail = detail;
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
  private readonly pendingBySequenceId = new Map<number, PendingWireRequest>();

  private link: WireByteLink | null = null;
  private unsubscribeData: (() => void) | null = null;
  private unsubscribeDisconnect: (() => void) | null = null;
  private closingPromise: Promise<void> | null = null;
  private nextSequenceId = 1;

  public constructor(options: CobsWireClientOptions = {}) {
    const defaultTimeoutMs = options.defaultTimeoutMs ?? DEFAULT_RESPONSE_TIMEOUT_MS;
    if (!isValidTimeoutMs(defaultTimeoutMs)) {
      throw new RangeError(
        `defaultTimeoutMs must be a finite number in (0, ${MAX_TIMEOUT_MS}], got ${String(defaultTimeoutMs)}`,
      );
    }
    this.defaultTimeoutMs = defaultTimeoutMs;
    this.onEvent = options.onEvent;
    this.onDisconnect = options.onDisconnect;
  }

  public isConnected(): boolean {
    if (this.link === null) {
      return false;
    }
    return this.link.isOpen ? this.link.isOpen() : true;
  }

  /**
   * Attaches a byte link to the client.
   * Replacing an already-attached link detaches its listeners and fails its pending requests
   * without calling close() on the old link; call disconnect() first to close the previous link.
   */
  public attach(link: WireByteLink): void {
    if (this.link !== null) {
      this.clearAttachedLink(new CobsClientError("NOT_CONNECTED", "wire link replaced"));
    }

    this.link = link;
    this.streamDecoder.reset();

    let unsubscribeData: (() => void) | null = null;
    try {
      unsubscribeData = link.onData((chunk) => {
        if (this.link !== link) {
          return;
        }
        this.handleIncomingBytes(link, chunk);
      });
      if (this.link !== link) {
        unsubscribeData();
        return;
      }
      this.unsubscribeData = unsubscribeData;

      if (link.onDisconnect) {
        const unsubscribeDisconnect = link.onDisconnect(() => {
          if (this.link !== link) {
            return;
          }
          this.clearAttachedLink(new CobsClientError("NOT_CONNECTED", "wire link disconnected"));
          this.onDisconnect?.();
        });
        if (this.link !== link) {
          unsubscribeDisconnect();
          return;
        }
        this.unsubscribeDisconnect = unsubscribeDisconnect;
      }
    } catch (attachError) {
      if (this.link === link) {
        this.link = null;
        this.unsubscribeData = null;
        this.unsubscribeDisconnect = null;
        this.streamDecoder.reset();
      }
      if (unsubscribeData) {
        try {
          unsubscribeData();
        } catch {
          // Ignore rollback error so the original attach error propagates.
        }
      }
      throw attachError;
    }
  }

  public async flush(): Promise<Result<void, CobsClientError>> {
    const activeLink = this.link;
    if (!activeLink || (activeLink.isOpen && !activeLink.isOpen())) {
      return err(new CobsClientError("NOT_CONNECTED", "wire link not open"));
    }

    try {
      await activeLink.write(new Uint8Array([OWO_PROTOCOL_FRAME_DELIMITER]));
      return ok(undefined);
    } catch (flushError) {
      const message = flushError instanceof Error ? flushError.message : String(flushError);
      return err(new CobsClientError("IO_ERROR", `flush write failed: ${message}`));
    }
  }

  public sendCommand(
    commandObject: Record<string, unknown>,
    timeoutMs: number = this.defaultTimeoutMs,
  ): Promise<Result<WireResponseEnvelope, CobsClientError>> {
    const activeLink = this.link;
    if (!activeLink || (activeLink.isOpen && !activeLink.isOpen())) {
      return Promise.resolve(err(new CobsClientError("NOT_CONNECTED", "wire link not open")));
    }
    if (!isValidTimeoutMs(timeoutMs)) {
      return Promise.resolve(
        err(
          new CobsClientError(
            "PROTOCOL_ERROR",
            `timeoutMs must be a finite number in (0, ${MAX_TIMEOUT_MS}], got ${String(timeoutMs)}`,
          ),
        ),
      );
    }

    const sequenceId = this.peekAvailableSequenceId();
    if (sequenceId === null) {
      return Promise.resolve(
        err(new CobsClientError("PROTOCOL_ERROR", "all uint16 sequence IDs are currently in flight")),
      );
    }

    const packed = encodeJsonCommandFrame(sequenceId, commandObject);
    if (!packed.ok) {
      return Promise.resolve(
        err(new CobsClientError("PROTOCOL_ERROR", packed.error.message, packed.error)),
      );
    }

    this.nextSequenceId = sequenceId >= MAX_SEQUENCE_ID ? 1 : sequenceId + 1;

    let entry!: PendingWireRequest;
    const responsePromise = new Promise<Result<WireResponseEnvelope, CobsClientError>>((resolve) => {
      const timer = setTimeout(() => {
        if (this.pendingBySequenceId.get(sequenceId) !== entry) {
          return;
        }
        this.pendingBySequenceId.delete(sequenceId);
        resolve(
          err(
            new CobsClientError(
              "TIMEOUT",
              `command "${String(commandObject.cmd)}" timed out after ${timeoutMs} ms`,
            ),
          ),
        );
      }, timeoutMs);

      entry = { resolve, timer };
      this.pendingBySequenceId.set(sequenceId, entry);
    });

    const handleWriteFailure = (writeError: unknown): void => {
      if (this.pendingBySequenceId.get(sequenceId) !== entry || this.link !== activeLink) {
        return;
      }
      clearTimeout(entry.timer);
      this.pendingBySequenceId.delete(sequenceId);
      const message = writeError instanceof Error ? writeError.message : String(writeError);
      entry.resolve(err(new CobsClientError("IO_ERROR", `write failed: ${message}`)));
    };

    // Kick off write without blocking responsePromise so stalled USB writes still time out cleanly.
    try {
      Promise.resolve(activeLink.write(packed.value)).catch(handleWriteFailure);
    } catch (syncWriteError) {
      handleWriteFailure(syncWriteError);
    }

    return responsePromise;
  }

  public async disconnect(reason: string = "connection closed"): Promise<void> {
    const existing = this.link;
    this.clearAttachedLink(new CobsClientError("NOT_CONNECTED", reason));

    if (existing) {
      const closeOperation = (async (): Promise<void> => {
        try {
          await existing.close();
        } catch {
          // Closing an already-unplugged serial link can throw on OS teardown; keep state clean.
        }
      })();
      const previousClose = this.closingPromise;
      const chainedClose = previousClose
        ? previousClose.then(() => closeOperation)
        : closeOperation;
      this.closingPromise = chainedClose;
      try {
        await chainedClose;
      } finally {
        if (this.closingPromise === chainedClose) {
          this.closingPromise = null;
        }
      }
      return;
    }

    if (this.closingPromise) {
      await this.closingPromise;
    }
  }

  private handleIncomingBytes(link: WireByteLink, chunk: Uint8Array): void {
    const frames = this.streamDecoder.feed(chunk);
    for (const frameResult of frames) {
      if (this.link !== link) {
        break;
      }
      if (!frameResult.ok) {
        continue;
      }
      const frame = frameResult.value;
      if (frame.frameType === OWO_FRAME_TYPE.RESPONSE) {
        const decoded = decodeWireResponseFrame(frame);
        if (!decoded.ok) {
          continue;
        }
        const pending = this.pendingBySequenceId.get(frame.sequenceId);
        if (!pending) {
          continue;
        }
        clearTimeout(pending.timer);
        this.pendingBySequenceId.delete(frame.sequenceId);
        pending.resolve(ok(decoded.value));
      } else if (frame.frameType === OWO_FRAME_TYPE.EVENT && this.onEvent) {
        const eventResult = decodeTelemetryEventFrame(frame);
        if (eventResult.ok) {
          try {
            this.onEvent(eventResult.value);
          } catch {
            // Isolate telemetry listener failures so sibling RESPONSE frames and transport read loops survive.
          }
        }
      }
    }
  }

  private peekAvailableSequenceId(): number | null {
    let candidate = this.nextSequenceId;
    for (let attempts = 0; attempts < MAX_SEQUENCE_ID; attempts += 1) {
      if (!this.pendingBySequenceId.has(candidate)) {
        return candidate;
      }
      candidate = candidate >= MAX_SEQUENCE_ID ? 1 : candidate + 1;
    }
    return null;
  }

  private clearAttachedLink(error: CobsClientError): void {
    const unsubscribeData = this.unsubscribeData;
    const unsubscribeDisconnect = this.unsubscribeDisconnect;
    this.link = null;
    this.unsubscribeData = null;
    this.unsubscribeDisconnect = null;
    this.streamDecoder.reset();

    try {
      unsubscribeData?.();
    } finally {
      try {
        unsubscribeDisconnect?.();
      } finally {
        this.failAllPending(error);
      }
    }
  }

  private failAllPending(error: CobsClientError): void {
    for (const [sequenceId, pending] of this.pendingBySequenceId.entries()) {
      clearTimeout(pending.timer);
      this.pendingBySequenceId.delete(sequenceId);
      pending.resolve(err(error));
    }
  }
}

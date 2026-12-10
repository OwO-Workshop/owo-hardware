import {
  OWO_CRC16_INITIAL_VALUE,
  OWO_CRC16_POLYNOMIAL,
  OWO_ERROR_CODE,
  OWO_FRAME_TYPE,
  OWO_PROTOCOL_CRC_BYTES,
  OWO_PROTOCOL_FRAME_DELIMITER,
  OWO_PROTOCOL_HEADER_BYTES,
  OWO_PROTOCOL_MAX_COBS_BYTES,
  OWO_PROTOCOL_MAX_PAYLOAD_BYTES,
  OWO_PROTOCOL_MAX_RAW_FRAME_BYTES,
  OWO_PROTOCOL_MIN_RAW_FRAME_BYTES,
  OWO_PROTOCOL_VERSION_V1,
  type OwoFrameType,
} from "./constants.js";
import { ok, protocolError, type OwoProtocolError, type Result } from "./errors.js";

export interface DecodedWireFrame {
  readonly version: number;
  readonly frameType: OwoFrameType;
  readonly sequenceId: number;
  readonly payload: Uint8Array;
}

export function isValidFrameType(value: number): value is OwoFrameType {
  return (
    value === OWO_FRAME_TYPE.COMMAND ||
    value === OWO_FRAME_TYPE.BINARY_PIXEL ||
    value === OWO_FRAME_TYPE.RESPONSE ||
    value === OWO_FRAME_TYPE.EVENT
  );
}

/** Computes CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, unreflected, xorout 0x0000). */
export function computeCrc16CcittFalse(bytes: Uint8Array): number {
  let crc = OWO_CRC16_INITIAL_VALUE;
  for (let index = 0; index < bytes.length; index += 1) {
    const byteValue = bytes[index] ?? 0;
    crc ^= byteValue << 8;
    for (let bit = 0; bit < 8; bit += 1) {
      if ((crc & 0x8000) !== 0) {
        crc = ((crc << 1) ^ OWO_CRC16_POLYNOMIAL) & 0xffff;
      } else {
        crc = (crc << 1) & 0xffff;
      }
    }
  }
  return crc;
}

/**
 * Canonical COBS encoding (exact 254-byte non-zero blocks omit a trailing 0x01 code byte).
 * Does NOT append the trailing 0x00 wire delimiter.
 */
export function encodeCanonicalCobs(input: Uint8Array): Result<Uint8Array> {
  if (input.length === 0) {
    return ok(new Uint8Array([0x01]));
  }

  const maxOutputLength = input.length + Math.ceil(input.length / 254) + 1;
  const output = new Uint8Array(maxOutputLength);
  let codeIndex = 0;
  let writeIndex = 1;
  let code = 1;

  for (let readIndex = 0; readIndex < input.length; readIndex += 1) {
    const byteValue = input[readIndex] ?? 0;
    const hasNextByte = readIndex + 1 < input.length;

    if (byteValue === 0x00) {
      output[codeIndex] = code;
      code = 1;
      codeIndex = writeIndex;
      writeIndex += 1;
    } else {
      output[writeIndex] = byteValue;
      writeIndex += 1;
      code += 1;
      if (code === 0xff) {
        output[codeIndex] = code;
        code = 1;
        codeIndex = writeIndex;
        if (hasNextByte) {
          writeIndex += 1;
        }
      }
    }
  }

  if (codeIndex < writeIndex) {
    output[codeIndex] = code;
  }

  return ok(output.subarray(0, writeIndex));
}

/**
 * Decodes a COBS frame (excluding the trailing 0x00 delimiter).
 * Rejects empty buffers, embedded 0x00 bytes, and truncated runs with ERR_FRAMING.
 */
export function decodeCanonicalCobs(
  input: Uint8Array,
  maxOutputBytes: number = OWO_PROTOCOL_MAX_RAW_FRAME_BYTES,
): Result<Uint8Array> {
  if (input.length === 0) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "empty COBS frame");
  }

  const output = new Uint8Array(Math.min(input.length, maxOutputBytes));
  let readIndex = 0;
  let writeIndex = 0;

  while (readIndex < input.length) {
    const code = input[readIndex] ?? 0;
    readIndex += 1;
    if (code === 0x00) {
      return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "unexpected zero code byte in COBS stream");
    }

    const copyCount = code - 1;
    if (readIndex + copyCount > input.length) {
      return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "truncated COBS run");
    }
    if (writeIndex + copyCount > maxOutputBytes) {
      return protocolError(OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE, "decoded COBS exceeds max frame size");
    }

    for (let offset = 0; offset < copyCount; offset += 1) {
      const byteValue = input[readIndex] ?? 0;
      readIndex += 1;
      if (byteValue === 0x00) {
        return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "embedded zero byte in COBS payload");
      }
      output[writeIndex] = byteValue;
      writeIndex += 1;
    }

    if (code < 0xff && readIndex < input.length) {
      if (writeIndex >= maxOutputBytes) {
        return protocolError(OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE, "decoded COBS zero exceeds max frame size");
      }
      output[writeIndex] = 0x00;
      writeIndex += 1;
    }
  }

  return ok(output.subarray(0, writeIndex));
}

/** Packs header + payload + CRC-16, canonical COBS-encodes, and appends trailing 0x00 delimiter. */
export function packWireFrame(
  frameType: OwoFrameType,
  sequenceId: number,
  payload: Uint8Array,
): Result<Uint8Array> {
  if (!isValidFrameType(frameType)) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, `invalid frame type ${frameType}`);
  }
  if (!Number.isInteger(sequenceId) || sequenceId < 0 || sequenceId > 0xffff) {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, "sequenceId must be uint16 (0..65535)");
  }
  if (payload.length > OWO_PROTOCOL_MAX_PAYLOAD_BYTES) {
    return protocolError(
      OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE,
      `payload length ${payload.length} exceeds maximum ${OWO_PROTOCOL_MAX_PAYLOAD_BYTES} bytes`,
    );
  }

  const rawLength = OWO_PROTOCOL_HEADER_BYTES + payload.length + OWO_PROTOCOL_CRC_BYTES;
  const rawFrame = new Uint8Array(rawLength);
  rawFrame[0] = OWO_PROTOCOL_VERSION_V1;
  rawFrame[1] = frameType;
  rawFrame[2] = (sequenceId >>> 8) & 0xff;
  rawFrame[3] = sequenceId & 0xff;
  rawFrame.set(payload, OWO_PROTOCOL_HEADER_BYTES);

  const crcOffset = OWO_PROTOCOL_HEADER_BYTES + payload.length;
  const crc = computeCrc16CcittFalse(rawFrame.subarray(0, crcOffset));
  rawFrame[crcOffset] = (crc >>> 8) & 0xff;
  rawFrame[crcOffset + 1] = crc & 0xff;

  const encoded = encodeCanonicalCobs(rawFrame);
  if (!encoded.ok) {
    return encoded;
  }
  if (encoded.value.length > OWO_PROTOCOL_MAX_COBS_BYTES) {
    return protocolError(OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE, "COBS frame exceeds 4113-byte wire ceiling");
  }

  const wireFrame = new Uint8Array(encoded.value.length + 1);
  wireFrame.set(encoded.value, 0);
  wireFrame[encoded.value.length] = OWO_PROTOCOL_FRAME_DELIMITER;
  return ok(wireFrame);
}

/** Unpacks one COBS frame (WITHOUT trailing 0x00 delimiter), verifying CRC-16, version, and frame_type. */
export function unpackWireFrame(cobsWithoutDelimiter: Uint8Array): Result<DecodedWireFrame> {
  if (cobsWithoutDelimiter.length === 0) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "empty wire frame");
  }
  if (cobsWithoutDelimiter.length > OWO_PROTOCOL_MAX_COBS_BYTES) {
    return protocolError(
      OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE,
      `COBS frame length ${cobsWithoutDelimiter.length} exceeds ${OWO_PROTOCOL_MAX_COBS_BYTES}`,
    );
  }

  const decoded = decodeCanonicalCobs(cobsWithoutDelimiter, OWO_PROTOCOL_MAX_RAW_FRAME_BYTES);
  if (!decoded.ok) {
    return decoded;
  }

  const rawFrame = decoded.value;
  if (rawFrame.length < OWO_PROTOCOL_MIN_RAW_FRAME_BYTES) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "raw frame shorter than 6-byte minimum");
  }
  if (rawFrame.length > OWO_PROTOCOL_MAX_RAW_FRAME_BYTES) {
    return protocolError(OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE, "raw frame exceeds 4096-byte maximum");
  }

  const crcOffset = rawFrame.length - OWO_PROTOCOL_CRC_BYTES;
  const expectedCrc = computeCrc16CcittFalse(rawFrame.subarray(0, crcOffset));
  const receivedCrc = ((rawFrame[crcOffset] ?? 0) << 8) | (rawFrame[crcOffset + 1] ?? 0);
  if (expectedCrc !== receivedCrc) {
    return protocolError(
      OWO_ERROR_CODE.ERR_CRC,
      `CRC mismatch: expected 0x${expectedCrc.toString(16).padStart(4, "0")}, got 0x${receivedCrc.toString(16).padStart(4, "0")}`,
    );
  }

  const version = rawFrame[0] ?? 0;
  if (version !== OWO_PROTOCOL_VERSION_V1) {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_VERSION, `unsupported protocol version ${version}`);
  }

  const frameTypeByte = rawFrame[1] ?? 0;
  if (!isValidFrameType(frameTypeByte)) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, `invalid frame type 0x${frameTypeByte.toString(16)}`);
  }

  const sequenceId = ((rawFrame[2] ?? 0) << 8) | (rawFrame[3] ?? 0);
  const payload = rawFrame.slice(OWO_PROTOCOL_HEADER_BYTES, crcOffset);

  return ok({
    version,
    frameType: frameTypeByte,
    sequenceId,
    payload,
  });
}

export interface WireFrameStreamStats {
  readonly emptyDelimiters: number;
  readonly overflowFrames: number;
  readonly droppedOverflowBytes: number;
}

/**
 * Resync-safe streaming accumulator for USB CDC byte chunks.
 * Counts consecutive 0x00 flush bytes and overflow drops via `stats()` while recovering cleanly after overflowed or corrupted frames.
 */
export class WireFrameStreamDecoder {
  private readonly accumulator = new Uint8Array(OWO_PROTOCOL_MAX_COBS_BYTES);
  private accumulatorLength = 0;
  private overflowed = false;
  private emptyDelimiters = 0;
  private overflowFrames = 0;
  private droppedOverflowBytes = 0;

  public reset(): void {
    this.accumulatorLength = 0;
    this.overflowed = false;
    this.emptyDelimiters = 0;
    this.overflowFrames = 0;
    this.droppedOverflowBytes = 0;
  }

  public stats(): WireFrameStreamStats {
    return {
      emptyDelimiters: this.emptyDelimiters,
      overflowFrames: this.overflowFrames,
      droppedOverflowBytes: this.droppedOverflowBytes,
    };
  }

  public feed(chunk: Uint8Array): Result<DecodedWireFrame, OwoProtocolError>[] {
    const results: Result<DecodedWireFrame, OwoProtocolError>[] = [];

    for (let index = 0; index < chunk.length; index += 1) {
      const byteValue = chunk[index] ?? 0;
      if (byteValue === OWO_PROTOCOL_FRAME_DELIMITER) {
        if (this.overflowed) {
          this.overflowed = false;
          this.accumulatorLength = 0;
          this.overflowFrames += 1;
          results.push(
            protocolError(
              OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE,
              "frame exceeded 4113-byte maximum COBS wire length",
            ),
          );
          continue;
        }
        if (this.accumulatorLength === 0) {
          this.emptyDelimiters += 1;
          continue;
        }
        const frameSlice = this.accumulator.slice(0, this.accumulatorLength);
        this.accumulatorLength = 0;
        results.push(unpackWireFrame(frameSlice));
        continue;
      }

      if (this.overflowed) {
        this.droppedOverflowBytes += 1;
        continue;
      }
      if (this.accumulatorLength >= OWO_PROTOCOL_MAX_COBS_BYTES) {
        this.overflowed = true;
        this.droppedOverflowBytes += 1;
        continue;
      }
      this.accumulator[this.accumulatorLength] = byteValue;
      this.accumulatorLength += 1;
    }

    return results;
  }
}

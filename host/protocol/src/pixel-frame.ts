import {
  OWO_DISPLAY_HEIGHT,
  OWO_DISPLAY_WIDTH,
  OWO_ERROR_CODE,
  OWO_FRAME_TYPE,
  OWO_PIXEL_ENCODING,
  OWO_PIXEL_FLAG_FLUSH_ON_VSYNC,
  OWO_PIXEL_HEADER_BYTES,
  OWO_PIXEL_MAX_DATA_BYTES,
  type OwoPixelEncoding,
} from "./constants.js";
import { packWireFrame } from "./cobs-crc.js";
import { ok, protocolError, type Result } from "./errors.js";

export interface BinaryPixelPushRequest {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
  readonly encoding: OwoPixelEncoding;
  readonly flushOnVsync: boolean;
  readonly pixelBytes: Uint8Array;
}

export interface ParsedBinaryPixelHeader {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
  readonly encoding: OwoPixelEncoding;
  readonly flags: number;
  readonly dataLength: number;
}

function readUint16Be(bytes: Uint8Array, offset: number): number {
  return ((bytes[offset] ?? 0) << 8) | (bytes[offset + 1] ?? 0);
}

function writeUint16Be(bytes: Uint8Array, offset: number, value: number): void {
  bytes[offset] = (value >>> 8) & 0xff;
  bytes[offset + 1] = value & 0xff;
}

/** Encodes big-endian RGB565 bytes into 3-byte RLE triples [run_count(1..255), hi, lo]. */
export function encodeRgb565Rle(rawRgb565Bytes: Uint8Array): Result<Uint8Array> {
  if (rawRgb565Bytes.length === 0 || rawRgb565Bytes.length % 2 !== 0) {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, "RGB565 buffer must be non-empty even byte length");
  }

  const triples: number[] = [];
  let index = 0;
  while (index < rawRgb565Bytes.length) {
    const hi = rawRgb565Bytes[index] ?? 0;
    const lo = rawRgb565Bytes[index + 1] ?? 0;
    let runLength = 1;
    index += 2;

    while (
      index < rawRgb565Bytes.length &&
      runLength < 255 &&
      rawRgb565Bytes[index] === hi &&
      rawRgb565Bytes[index + 1] === lo
    ) {
      runLength += 1;
      index += 2;
    }

    triples.push(runLength, hi, lo);
  }

  return ok(new Uint8Array(triples));
}

/** Decodes 3-byte RGB565_RLE triples into exact expectedPixelCount * 2 raw RGB565 bytes. */
export function decodeRgb565Rle(rleBytes: Uint8Array, expectedPixelCount: number): Result<Uint8Array> {
  if (rleBytes.length === 0 || rleBytes.length % 3 !== 0) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "RGB565_RLE payload must be non-empty multiple of 3 bytes");
  }
  if (!Number.isInteger(expectedPixelCount) || expectedPixelCount <= 0) {
    return protocolError(OWO_ERROR_CODE.ERR_INVALID_ARG, "expectedPixelCount must be positive integer");
  }

  const output = new Uint8Array(expectedPixelCount * 2);
  let decodedPixels = 0;

  for (let offset = 0; offset < rleBytes.length; offset += 3) {
    const runCount = rleBytes[offset] ?? 0;
    const hi = rleBytes[offset + 1] ?? 0;
    const lo = rleBytes[offset + 2] ?? 0;
    if (runCount === 0) {
      return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "RGB565_RLE run_count cannot be 0");
    }
    if (decodedPixels + runCount > expectedPixelCount) {
      return protocolError(OWO_ERROR_CODE.ERR_BOUNDS, "RGB565_RLE expands past target pixel count");
    }
    for (let step = 0; step < runCount; step += 1) {
      const pixelOffset = (decodedPixels + step) * 2;
      output[pixelOffset] = hi;
      output[pixelOffset + 1] = lo;
    }
    decodedPixels += runCount;
  }

  if (decodedPixels !== expectedPixelCount) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "RGB565_RLE pixel count does not match rectangle");
  }
  return ok(output);
}

/** Validates and parses the 12-byte big-endian frame.push binary header (docs/PROTOCOL.md §6). */
export function parseBinaryPixelHeader(payload: Uint8Array): Result<ParsedBinaryPixelHeader> {
  if (payload.length < OWO_PIXEL_HEADER_BYTES) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "pixel payload shorter than 12-byte header");
  }

  const x = readUint16Be(payload, 0);
  const y = readUint16Be(payload, 2);
  const width = readUint16Be(payload, 4);
  const height = readUint16Be(payload, 6);
  const encodingByte = payload[8] ?? 0xff;
  const flags = payload[9] ?? 0;
  const dataLength = readUint16Be(payload, 10);

  if (width < 2 || height < 2 || (x & 1) !== 0 || (y & 1) !== 0 || (width & 1) !== 0 || (height & 1) !== 0) {
    return protocolError(OWO_ERROR_CODE.ERR_BOUNDS, "x, y, width, height must be even and >= 2");
  }
  if (x + width > OWO_DISPLAY_WIDTH || y + height > OWO_DISPLAY_HEIGHT) {
    return protocolError(OWO_ERROR_CODE.ERR_BOUNDS, "pixel rectangle exceeds 600x450 display bounds");
  }
  if (
    encodingByte !== OWO_PIXEL_ENCODING.RGB565_RAW &&
    encodingByte !== OWO_PIXEL_ENCODING.RGB565_RLE
  ) {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, `unsupported pixel encoding ${encodingByte}`);
  }
  if (payload.length - OWO_PIXEL_HEADER_BYTES !== dataLength) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "pixel data_len does not match frame payload size");
  }

  if (encodingByte === OWO_PIXEL_ENCODING.RGB565_RAW) {
    const expectedRawBytes = width * height * 2;
    if (dataLength !== expectedRawBytes) {
      return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "RGB565_RAW data_len does not equal w * h * 2");
    }
  } else if (dataLength === 0 || dataLength % 3 !== 0) {
    return protocolError(OWO_ERROR_CODE.ERR_FRAMING, "RGB565_RLE data_len must be non-empty multiple of 3");
  }

  return ok({
    x,
    y,
    width,
    height,
    encoding: encodingByte,
    flags,
    dataLength,
  });
}

/** Builds a validated 12-byte header + pixel data payload for OWO_FRAME_BINARY_PIXEL. */
export function packBinaryPixelPayload(request: BinaryPixelPushRequest): Result<Uint8Array> {
  const isUint16 = (value: number): boolean =>
    Number.isInteger(value) && value >= 0 && value <= 0xffff;
  if (
    !isUint16(request.x) ||
    !isUint16(request.y) ||
    !isUint16(request.width) ||
    !isUint16(request.height)
  ) {
    return protocolError(OWO_ERROR_CODE.ERR_BOUNDS, "pixel coordinates and dimensions must be uint16 integers");
  }
  if (request.pixelBytes.length > OWO_PIXEL_MAX_DATA_BYTES) {
    return protocolError(
      OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE,
      `pixel payload ${request.pixelBytes.length} exceeds ${OWO_PIXEL_MAX_DATA_BYTES}-byte frame ceiling`,
    );
  }
  const payload = new Uint8Array(OWO_PIXEL_HEADER_BYTES + request.pixelBytes.length);
  writeUint16Be(payload, 0, request.x);
  writeUint16Be(payload, 2, request.y);
  writeUint16Be(payload, 4, request.width);
  writeUint16Be(payload, 6, request.height);
  payload[8] = request.encoding;
  payload[9] = request.flushOnVsync ? OWO_PIXEL_FLAG_FLUSH_ON_VSYNC : 0x00;
  writeUint16Be(payload, 10, request.pixelBytes.length);
  payload.set(request.pixelBytes, OWO_PIXEL_HEADER_BYTES);

  const validated = parseBinaryPixelHeader(payload);
  if (!validated.ok) {
    return validated;
  }
  return ok(payload);
}

/** Packs a complete COBS+CRC16 wire frame for binary pixel streaming (`frame_type = 0x02`). */
export function packPixelPushWireFrame(
  sequenceId: number,
  request: BinaryPixelPushRequest,
): Result<Uint8Array> {
  const payloadResult = packBinaryPixelPayload(request);
  if (!payloadResult.ok) {
    return payloadResult;
  }
  return packWireFrame(OWO_FRAME_TYPE.BINARY_PIXEL, sequenceId, payloadResult.value);
}

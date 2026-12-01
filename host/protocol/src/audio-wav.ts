import {
  OWO_AUDIO_ALLOWED_SAMPLE_RATES_HZ,
  OWO_AUDIO_MAX_WAV_BYTES,
  OWO_ERROR_CODE,
} from "./constants.js";
import { ok, protocolError, type Result } from "./errors.js";

export interface ParsedFoleyWavInfo {
  readonly sampleRateHz: number;
  readonly channels: number;
  readonly bitsPerSample: number;
  readonly dataOffsetBytes: number;
  readonly dataSizeBytes: number;
  readonly durationMs: number;
}

const WAV_MINIMUM_HEADER_BYTES = 44;
const WAV_PCM_AUDIO_FORMAT = 1;
const WAV_REQUIRED_CHANNELS = 1;
const WAV_REQUIRED_BITS_PER_SAMPLE = 16;

function readAscii4(bytes: Uint8Array, offset: number): string {
  return String.fromCharCode(
    bytes[offset] ?? 0,
    bytes[offset + 1] ?? 0,
    bytes[offset + 2] ?? 0,
    bytes[offset + 3] ?? 0,
  );
}

function readUint16Le(bytes: Uint8Array, offset: number): number {
  return (bytes[offset] ?? 0) | ((bytes[offset + 1] ?? 0) << 8);
}

function readUint32Le(bytes: Uint8Array, offset: number): number {
  return (
    ((bytes[offset] ?? 0) |
      ((bytes[offset + 1] ?? 0) << 8) |
      ((bytes[offset + 2] ?? 0) << 16) |
      ((bytes[offset + 3] ?? 0) << 24)) >>>
    0
  );
}

/**
 * Validates a RIFF/WAVE Foley clip against docs/PROTOCOL.md §5.3:
 * PCM (format=1), mono (channels=1), 16-bit signed LE, allowed sample rate, totalSize <= 256 KiB.
 */
export function parseAndValidateFoleyWavHeader(
  bytes: Uint8Array,
  declaredTotalSizeBytes: number,
): Result<ParsedFoleyWavInfo> {
  if (declaredTotalSizeBytes <= 0 || declaredTotalSizeBytes > OWO_AUDIO_MAX_WAV_BYTES) {
    return protocolError(
      OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE,
      `WAV size ${declaredTotalSizeBytes} must be 1..${OWO_AUDIO_MAX_WAV_BYTES} bytes`,
    );
  }
  if (bytes.length < WAV_MINIMUM_HEADER_BYTES) {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, "WAV buffer shorter than 44-byte header");
  }
  if (readAscii4(bytes, 0) !== "RIFF" || readAscii4(bytes, 8) !== "WAVE") {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, "missing RIFF/WAVE header signature");
  }

  let cursor = 12;
  let audioFormat = 0;
  let channels = 0;
  let sampleRateHz = 0;
  let bitsPerSample = 0;
  let hasFmtChunk = false;
  let dataOffsetBytes = 0;
  let dataSizeBytes = 0;
  let hasDataChunk = false;

  while (cursor + 8 <= bytes.length) {
    const chunkId = readAscii4(bytes, cursor);
    const chunkSize = readUint32Le(bytes, cursor + 4);
    const chunkBodyOffset = cursor + 8;

    if (chunkId === "fmt ") {
      if (chunkSize < 16 || chunkBodyOffset + 16 > bytes.length) {
        return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, "truncated WAV fmt chunk");
      }
      audioFormat = readUint16Le(bytes, chunkBodyOffset);
      channels = readUint16Le(bytes, chunkBodyOffset + 2);
      sampleRateHz = readUint32Le(bytes, chunkBodyOffset + 4);
      bitsPerSample = readUint16Le(bytes, chunkBodyOffset + 14);
      hasFmtChunk = true;
    } else if (chunkId === "data") {
      dataOffsetBytes = chunkBodyOffset;
      dataSizeBytes = chunkSize;
      hasDataChunk = true;
      break;
    }

    const paddedChunkSize = chunkSize + (chunkSize & 1);
    const nextCursor = chunkBodyOffset + paddedChunkSize;
    if (nextCursor <= cursor) {
      return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, "invalid WAV chunk size");
    }
    cursor = nextCursor;
  }

  if (!hasFmtChunk || !hasDataChunk) {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, "WAV missing required fmt or data chunk");
  }
  if (audioFormat !== WAV_PCM_AUDIO_FORMAT) {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, `WAV audio format ${audioFormat} must be PCM (1)`);
  }
  if (channels !== WAV_REQUIRED_CHANNELS) {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, `WAV must be mono (1 channel), got ${channels}`);
  }
  if (bitsPerSample !== WAV_REQUIRED_BITS_PER_SAMPLE) {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, `WAV must be 16-bit PCM, got ${bitsPerSample}-bit`);
  }
  const allowedRates: readonly number[] = OWO_AUDIO_ALLOWED_SAMPLE_RATES_HZ;
  if (!allowedRates.includes(sampleRateHz)) {
    return protocolError(
      OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT,
      `WAV sample rate ${sampleRateHz} Hz must be one of ${OWO_AUDIO_ALLOWED_SAMPLE_RATES_HZ.join(", ")} Hz`,
    );
  }
  if (dataSizeBytes === 0 || dataSizeBytes % 2 !== 0 || dataOffsetBytes + dataSizeBytes > declaredTotalSizeBytes) {
    return protocolError(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT, "WAV data chunk length invalid or truncated");
  }

  const sampleCount = dataSizeBytes / 2;
  const durationMs = Math.round((sampleCount / sampleRateHz) * 1000);

  return ok({
    sampleRateHz,
    channels,
    bitsPerSample,
    dataOffsetBytes,
    dataSizeBytes,
    durationMs,
  });
}

/** Synthesizes a valid mono 16-bit PCM WAV buffer with a clean envelope for tests and previews. */
export function synthesizeMonoPcm16Wav(
  sampleRateHz: (typeof OWO_AUDIO_ALLOWED_SAMPLE_RATES_HZ)[number],
  durationSeconds: number,
  frequencyHz: number,
): Uint8Array {
  const sampleCount = Math.max(1, Math.round(sampleRateHz * durationSeconds));
  const dataSizeBytes = sampleCount * 2;
  const totalBytes = WAV_MINIMUM_HEADER_BYTES + dataSizeBytes;
  const buffer = new Uint8Array(totalBytes);
  const view = new DataView(buffer.buffer);

  buffer.set([0x52, 0x49, 0x46, 0x46], 0);
  view.setUint32(4, totalBytes - 8, true);
  buffer.set([0x57, 0x41, 0x56, 0x45], 8);
  buffer.set([0x66, 0x6d, 0x74, 0x20], 12);
  view.setUint32(16, 16, true);
  view.setUint16(20, WAV_PCM_AUDIO_FORMAT, true);
  view.setUint16(22, WAV_REQUIRED_CHANNELS, true);
  view.setUint32(24, sampleRateHz, true);
  view.setUint32(28, sampleRateHz * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, WAV_REQUIRED_BITS_PER_SAMPLE, true);
  buffer.set([0x64, 0x61, 0x74, 0x61], 36);
  view.setUint32(40, dataSizeBytes, true);

  for (let sampleIndex = 0; sampleIndex < sampleCount; sampleIndex += 1) {
    const timeSec = sampleIndex / sampleRateHz;
    const decayEnvelope = Math.exp(-timeSec * 12);
    const sampleFloat = Math.sin(2 * Math.PI * frequencyHz * timeSec) * decayEnvelope * 0.45;
    const pcm16 = Math.max(-32768, Math.min(32767, Math.round(sampleFloat * 32767)));
    view.setInt16(WAV_MINIMUM_HEADER_BYTES + sampleIndex * 2, pcm16, true);
  }

  return buffer;
}

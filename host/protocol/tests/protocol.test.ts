import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import {
  CobsWireClient,
  OWO_AVATAR_ACCENT_HEX,
  OWO_AVATAR_STATES,
  OWO_BUILTIN_FOLEY_CLIPS,
  OWO_ERROR_CODE,
  OWO_FRAME_TYPE,
  OWO_PIXEL_ENCODING,
  OWO_PROTOCOL_FRAME_DELIMITER,
  OWO_PROTOCOL_MAX_COBS_BYTES,
  OWO_PROTOCOL_MAX_RAW_FRAME_BYTES,
  OWO_PROTOCOL_VERSION_V1,
  VirtualOwoTerminal,
  WireFrameStreamDecoder,
  applyRgbCurrentCap,
  computeCrc16CcittFalse,
  decodeBase64Strict,
  decodeCanonicalCobs,
  decodeRgb565Rle,
  decodeTelemetryEventFrame,
  decodeWireResponseFrame,
  encodeBase64,
  encodeCanonicalCobs,
  encodeJsonCommandFrame,
  encodeRgb565Rle,
  estimateRgbMilliamps,
  packPixelPushWireFrame,
  packWireFrame,
  parseAndValidateFoleyWavHeader,
  parseBinaryPixelHeader,
  synthesizeMonoPcm16Wav,
  unpackWireFrame,
  type TelemetryStateEvent,
  type WireByteLink,
} from "@owo-workshop/protocol";

const textEncoder = new TextEncoder();

describe("CRC-16/CCITT-FALSE and Canonical COBS framing", () => {
  it("matches the standard CRC-16/CCITT-FALSE test vector 0x29B1", () => {
    const asciiBytes = textEncoder.encode("123456789");
    expect(computeCrc16CcittFalse(asciiBytes)).toBe(0x29b1);
    expect(computeCrc16CcittFalse(new Uint8Array(0))).toBe(0xffff);
  });

  it("encodes an exact 254 non-zero byte run canonically into 255 bytes without trailing 0x01", () => {
    const block254 = new Uint8Array(254);
    for (let i = 0; i < 254; i += 1) {
      block254[i] = (i % 250) + 1;
    }

    const encodedResult = encodeCanonicalCobs(block254);
    expect(encodedResult.ok).toBe(true);
    if (!encodedResult.ok) return;

    expect(encodedResult.value.length).toBe(255);
    expect(encodedResult.value[0]).toBe(0xff);
    expect(encodedResult.value.includes(0x00)).toBe(false);

    const decodedResult = decodeCanonicalCobs(encodedResult.value);
    expect(decodedResult.ok).toBe(true);
    if (!decodedResult.ok) return;
    expect(decodedResult.value).toEqual(block254);
  });

  it("round-trips empty, all-zero, and mixed long buffers cleanly", () => {
    const emptyEncoded = encodeCanonicalCobs(new Uint8Array(0));
    expect(emptyEncoded.ok).toBe(true);
    if (emptyEncoded.ok) {
      expect(Array.from(emptyEncoded.value)).toEqual([0x01]);
      const emptyDecoded = decodeCanonicalCobs(emptyEncoded.value);
      expect(emptyDecoded.ok).toBe(true);
      if (emptyDecoded.ok) {
        expect(emptyDecoded.value.length).toBe(0);
      }
    }

    const mixed = new Uint8Array(600);
    for (let i = 0; i < mixed.length; i += 1) {
      mixed[i] = i % 70 === 0 ? 0x00 : (i % 250) + 1;
    }
    const encoded = encodeCanonicalCobs(mixed);
    expect(encoded.ok).toBe(true);
    if (!encoded.ok) return;
    expect(encoded.value.includes(0x00)).toBe(false);

    const decoded = decodeCanonicalCobs(encoded.value);
    expect(decoded.ok).toBe(true);
    if (!decoded.ok) return;
    expect(decoded.value).toEqual(mixed);
  });

  it("rejects malformed COBS streams with ERR_FRAMING", () => {
    const embeddedZero = decodeCanonicalCobs(new Uint8Array([0x03, 0x11, 0x00, 0x22]));
    expect(embeddedZero.ok).toBe(false);
    if (!embeddedZero.ok) {
      expect(embeddedZero.error.code).toBe(OWO_ERROR_CODE.ERR_FRAMING);
    }

    const truncated = decodeCanonicalCobs(new Uint8Array([0x06, 0x11, 0x22]));
    expect(truncated.ok).toBe(false);
    if (!truncated.ok) {
      expect(truncated.error.code).toBe(OWO_ERROR_CODE.ERR_FRAMING);
    }

    const empty = decodeCanonicalCobs(new Uint8Array(0));
    expect(empty.ok).toBe(false);
    if (!empty.ok) {
      expect(empty.error.code).toBe(OWO_ERROR_CODE.ERR_FRAMING);
    }
  });

  it("packs and unpacks wire frames, detecting CRC corruption and version mismatch", () => {
    const payload = textEncoder.encode('{"cmd":"hello"}');
    const packed = packWireFrame(OWO_FRAME_TYPE.COMMAND, 0x1234, payload);
    expect(packed.ok).toBe(true);
    if (!packed.ok) return;

    const wireBytes = packed.value;
    expect(wireBytes[wireBytes.length - 1]).toBe(OWO_PROTOCOL_FRAME_DELIMITER);

    const cobsWithoutDelimiter = wireBytes.subarray(0, wireBytes.length - 1);
    const unpacked = unpackWireFrame(cobsWithoutDelimiter);
    expect(unpacked.ok).toBe(true);
    if (!unpacked.ok) return;
    expect(unpacked.value.version).toBe(OWO_PROTOCOL_VERSION_V1);
    expect(unpacked.value.frameType).toBe(OWO_FRAME_TYPE.COMMAND);
    expect(unpacked.value.sequenceId).toBe(0x1234);
    expect(unpacked.value.payload).toEqual(payload);

    const corrupted = new Uint8Array(cobsWithoutDelimiter);
    corrupted[4] = (corrupted[4] ?? 0) ^ 0x01;
    const crcFail = unpackWireFrame(corrupted);
    expect(crcFail.ok).toBe(false);
    if (!crcFail.ok) {
      expect(crcFail.error.code).toBe(OWO_ERROR_CODE.ERR_CRC);
    }

    // Construct a valid CRC frame with unsupported protocol version 0x02
    const badVersionRaw = new Uint8Array(6);
    badVersionRaw[0] = 0x02;
    badVersionRaw[1] = OWO_FRAME_TYPE.COMMAND;
    badVersionRaw[2] = 0x00;
    badVersionRaw[3] = 0x01;
    const badVersionCrc = computeCrc16CcittFalse(badVersionRaw.subarray(0, 4));
    badVersionRaw[4] = (badVersionCrc >>> 8) & 0xff;
    badVersionRaw[5] = badVersionCrc & 0xff;
    const badVersionCobs = encodeCanonicalCobs(badVersionRaw);
    expect(badVersionCobs.ok).toBe(true);
    if (badVersionCobs.ok) {
      const versionFail = unpackWireFrame(badVersionCobs.value);
      expect(versionFail.ok).toBe(false);
      if (!versionFail.ok) {
        expect(versionFail.error.code).toBe(OWO_ERROR_CODE.ERR_UNSUPPORTED_VERSION);
      }
    }
  });

  it("enforces exact 4096 raw / 4113 COBS frame boundaries on both sides", () => {
    const maxPayload = new Uint8Array(OWO_PROTOCOL_MAX_RAW_FRAME_BYTES - 6).fill(0x41);
    const maxOk = packWireFrame(OWO_FRAME_TYPE.COMMAND, 1, maxPayload);
    expect(maxOk.ok).toBe(true);
    if (maxOk.ok) {
      expect(maxOk.value.length - 1).toBeLessThanOrEqual(OWO_PROTOCOL_MAX_COBS_BYTES);
    }

    const oversizedPayload = new Uint8Array(OWO_PROTOCOL_MAX_RAW_FRAME_BYTES - 5).fill(0x41);
    const maxFail = packWireFrame(OWO_FRAME_TYPE.COMMAND, 2, oversizedPayload);
    expect(maxFail.ok).toBe(false);
    if (!maxFail.ok) {
      expect(maxFail.error.code).toBe(OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE);
    }
  });

  it("resyncs cleanly across empty 0x00 flush bytes and oversized frames in WireFrameStreamDecoder", () => {
    const decoder = new WireFrameStreamDecoder();
    const frameA = encodeJsonCommandFrame(7, { cmd: "hello" });
    expect(frameA.ok).toBe(true);
    if (!frameA.ok) return;

    const oversized = new Uint8Array(OWO_PROTOCOL_MAX_COBS_BYTES + 20).fill(0x22);
    const combined = new Uint8Array(2 + oversized.length + 1 + frameA.value.length);
    combined[0] = 0x00;
    combined[1] = 0x00;
    combined.set(oversized, 2);
    combined[2 + oversized.length] = 0x00;
    combined.set(frameA.value, 3 + oversized.length);

    const results = decoder.feed(combined);
    expect(results.length).toBe(2);
    expect(results[0]?.ok).toBe(false);
    if (results[0] && !results[0].ok) {
      expect(results[0].error.code).toBe(OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE);
    }
    expect(results[1]?.ok).toBe(true);
    if (results[1]?.ok) {
      expect(results[1].value.sequenceId).toBe(7);
    }
  });
});

describe("Binary pixel frame.push (RGB565_RAW & RGB565_RLE)", () => {
  it("packs, parses, and RLE-roundtrips even-aligned display strips", () => {
    const rawPixels = new Uint8Array([
      0xf8, 0x00, 0xf8, 0x00, 0xf8, 0x00, 0x07, 0xe0,
      0x07, 0xe0, 0x00, 0x1f, 0x00, 0x1f, 0x00, 0x1f,
    ]);
    const rleResult = encodeRgb565Rle(rawPixels);
    expect(rleResult.ok).toBe(true);
    if (!rleResult.ok) return;
    expect(rleResult.value.length).toBe(9);

    const decoded = decodeRgb565Rle(rleResult.value, 8);
    expect(decoded.ok).toBe(true);
    if (!decoded.ok) return;
    expect(decoded.value).toEqual(rawPixels);

    const wire = packPixelPushWireFrame(11, {
      x: 10,
      y: 20,
      width: 4,
      height: 2,
      encoding: OWO_PIXEL_ENCODING.RGB565_RLE,
      flushOnVsync: true,
      pixelBytes: rleResult.value,
    });
    expect(wire.ok).toBe(true);
    if (!wire.ok) return;

    const unpacked = unpackWireFrame(wire.value.subarray(0, wire.value.length - 1));
    expect(unpacked.ok).toBe(true);
    if (!unpacked.ok) return;
    const header = parseBinaryPixelHeader(unpacked.value.payload);
    expect(header.ok).toBe(true);
    if (!header.ok) return;
    expect(header.value.x).toBe(10);
    expect(header.value.y).toBe(20);
    expect(header.value.width).toBe(4);
    expect(header.value.height).toBe(2);
    expect(header.value.encoding).toBe(OWO_PIXEL_ENCODING.RGB565_RLE);
    expect(header.value.flags).toBe(1);
    expect(header.value.dataLength).toBe(9);
  });

  it("rejects odd coordinates and out-of-bounds rectangles with ERR_BOUNDS", () => {
    const rawPixels = new Uint8Array(8);
    const oddX = packPixelPushWireFrame(1, {
      x: 1,
      y: 0,
      width: 2,
      height: 2,
      encoding: OWO_PIXEL_ENCODING.RGB565_RAW,
      flushOnVsync: false,
      pixelBytes: rawPixels,
    });
    expect(oddX.ok).toBe(false);
    if (!oddX.ok) {
      expect(oddX.error.code).toBe(OWO_ERROR_CODE.ERR_BOUNDS);
    }

    const outOfBounds = packPixelPushWireFrame(2, {
      x: 598,
      y: 448,
      width: 4,
      height: 2,
      encoding: OWO_PIXEL_ENCODING.RGB565_RAW,
      flushOnVsync: false,
      pixelBytes: new Uint8Array(16),
    });
    expect(outOfBounds.ok).toBe(false);
    if (!outOfBounds.ok) {
      expect(outOfBounds.error.code).toBe(OWO_ERROR_CODE.ERR_BOUNDS);
    }

    const wrappedOverflow = packPixelPushWireFrame(3, {
      x: 0x10000,
      y: 0,
      width: 2,
      height: 2,
      encoding: OWO_PIXEL_ENCODING.RGB565_RAW,
      flushOnVsync: false,
      pixelBytes: rawPixels,
    });
    expect(wrappedOverflow.ok).toBe(false);
    if (!wrappedOverflow.ok) {
      expect(wrappedOverflow.error.code).toBe(OWO_ERROR_CODE.ERR_BOUNDS);
    }
  });
});

describe("WAV Foley validator and SK6812MINI-E RGB current cap", () => {
  it("accepts valid mono 16-bit PCM WAV at MAX98357A-supported rates and rejects stereo or unsupported 22.05/24 kHz rates", () => {
    for (const rateHz of [16000, 32000, 44100, 48000] as const) {
      const wav = synthesizeMonoPcm16Wav(rateHz, 0.05, 880);
      const parsed = parseAndValidateFoleyWavHeader(wav, wav.length);
      expect(parsed.ok).toBe(true);
      if (parsed.ok) {
        expect(parsed.value.sampleRateHz).toBe(rateHz);
        expect(parsed.value.channels).toBe(1);
        expect(parsed.value.bitsPerSample).toBe(16);
      }
    }

    const wav = synthesizeMonoPcm16Wav(48000, 0.05, 880);

    for (const unsupportedRateHz of [22050, 24000]) {
      const badRateWav = new Uint8Array(wav);
      const view = new DataView(badRateWav.buffer);
      view.setUint32(24, unsupportedRateHz, true);
      view.setUint32(28, unsupportedRateHz * 2, true);
      const badRateResult = parseAndValidateFoleyWavHeader(badRateWav, badRateWav.length);
      expect(badRateResult.ok).toBe(false);
      if (!badRateResult.ok) {
        expect(badRateResult.error.code).toBe(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT);
      }
    }

    const stereoWav = new Uint8Array(wav);
    stereoWav[22] = 2;
    const stereoResult = parseAndValidateFoleyWavHeader(stereoWav, stereoWav.length);
    expect(stereoResult.ok).toBe(false);
    if (!stereoResult.ok) {
      expect(stereoResult.error.code).toBe(OWO_ERROR_CODE.ERR_UNSUPPORTED_FORMAT);
    }
  });

  it("clamps 6x SK6812MINI-E full white strictly below rgb_cap_ma (<= 180 mA default / 200 mA max)", () => {
    const fullWhite = Array.from({ length: 6 }, () => ({ r: 255, g: 255, b: 255 }));
    expect(estimateRgbMilliamps(fullWhite)).toBe(366);

    const capped = applyRgbCurrentCap(fullWhite, 180);
    expect(capped.wasClamped).toBe(true);
    expect(capped.estimatedMa).toBeLessThanOrEqual(180);

    const hardCapped = applyRgbCurrentCap(fullWhite, 500);
    expect(hardCapped.wasClamped).toBe(true);
    expect(hardCapped.estimatedMa).toBeLessThanOrEqual(200);
  });
});

describe("VirtualOwoTerminal wire-level protocol simulator", () => {
  it("executes hello, avatar.set, foley.play, rgb.set, card.show/clear, asset.upload, and guarded factory_wipe over real COBS frames", () => {
    let clockMs = 1000;
    const device = new VirtualOwoTerminal({ nowMs: () => clockMs });

    const sendCommand = (seq: number, command: Record<string, unknown>) => {
      const encoded = encodeJsonCommandFrame(seq, command);
      expect(encoded.ok).toBe(true);
      if (!encoded.ok) throw encoded.error;
      const responses = device.feedWireBytes(encoded.value);
      expect(responses.length).toBe(1);
      const wire = responses[0];
      if (!wire) throw new Error("expected response frame");
      const unpacked = unpackWireFrame(wire.subarray(0, wire.length - 1));
      expect(unpacked.ok).toBe(true);
      if (!unpacked.ok) throw unpacked.error;
      const parsed = decodeWireResponseFrame(unpacked.value);
      expect(parsed.ok).toBe(true);
      if (!parsed.ok) throw parsed.error;
      return parsed.value;
    };

    const hello = sendCommand(1, { cmd: "hello" });
    expect(hello.ok).toBe(true);
    expect(hello.hw_rev).toBe("S1-Audio V3");

    const avatar = sendCommand(2, {
      cmd: "avatar.set",
      state: "thinking",
      subtitle: "Running tests...",
      foley: OWO_BUILTIN_FOLEY_CLIPS[1],
    });
    expect(avatar.ok).toBe(true);
    expect(avatar.active_avatar).toBe("thinking");
    expect(avatar.foley_played).toBe(true);

    const rgb = sendCommand(3, {
      cmd: "rgb.set",
      mode: "solid",
      color: "#FFFFFF",
      brightness: 100,
    });
    expect(rgb.ok).toBe(true);
    expect(rgb.clamped).toBe(true);
    expect(Number(rgb.rgb_est_ma)).toBeLessThanOrEqual(180);

    const card = sendCommand(4, {
      cmd: "card.show",
      title: "Build #42",
      lines: ["Compiling host", "0 warnings"],
      progress: 80,
      accent: "#22C55E",
    });
    expect(card.ok).toBe(true);
    expect(card.card_active).toBe(true);

    const wipeDenied = sendCommand(5, { cmd: "system.factory_wipe", confirm: "NOPE" });
    expect(wipeDenied.ok).toBe(false);
    expect(wipeDenied.code).toBe(OWO_ERROR_CODE.ERR_CONFIRMATION_REQUIRED);
    expect(device.getSnapshot().cardActive).toBe(true);

    const wipeOk = sendCommand(6, { cmd: "system.factory_wipe", confirm: "FACTORY_WIPE" });
    expect(wipeOk.ok).toBe(true);
    expect(wipeOk.rebooting).toBe(true);
    expect(device.getSnapshot().activeAvatar).toBe("idle");
    expect(device.getSnapshot().cardActive).toBe(false);

    // system.bootloader requires exact ESPFLASH confirm token and validates mode + firmware_sha256
    const bootDenied = sendCommand(61, { cmd: "system.bootloader", mode: "espflash", confirm: "NOPE" });
    expect(bootDenied.ok).toBe(false);
    expect(bootDenied.code).toBe(OWO_ERROR_CODE.ERR_CONFIRMATION_REQUIRED);

    const bootBadMode = sendCommand(62, { cmd: "system.bootloader", mode: "jtag", confirm: "ESPFLASH" });
    expect(bootBadMode.ok).toBe(false);
    expect(bootBadMode.code).toBe(OWO_ERROR_CODE.ERR_INVALID_ARG);

    const bootBadSha = sendCommand(63, {
      cmd: "system.bootloader",
      mode: "espflash",
      confirm: "ESPFLASH",
      firmware_sha256: "not-hex",
    });
    expect(bootBadSha.ok).toBe(false);
    expect(bootBadSha.code).toBe(OWO_ERROR_CODE.ERR_INVALID_ARG);

    const bootOk = sendCommand(64, {
      cmd: "system.bootloader",
      mode: "espflash",
      confirm: "ESPFLASH",
      firmware_sha256: "0123456789abcdef".repeat(4),
    });
    expect(bootOk.ok).toBe(true);
    expect(bootOk.mode).toBe("espflash");
    expect(bootOk.bootloader).toBe(true);

    clockMs += 500;
    const sub = sendCommand(7, { cmd: "telemetry.subscribe", enabled: true, rate_hz: 25 });
    expect(sub.ok).toBe(true);
    const telemetryFrame = device.maybeEmitTelemetry(clockMs);
    expect(telemetryFrame).not.toBeNull();
    if (telemetryFrame) {
      const unpackedEvent = unpackWireFrame(telemetryFrame.subarray(0, telemetryFrame.length - 1));
      expect(unpackedEvent.ok).toBe(true);
      if (unpackedEvent.ok) {
        const parsedEvent = decodeTelemetryEventFrame(unpackedEvent.value);
        expect(parsedEvent.ok).toBe(true);
      }
    }

    // Audio rail fault returns ERR_AUDIO_NOT_READY
    device.setAudioRailReady(false);
    const audioFault = sendCommand(8, { cmd: "foley.play", clip_id: "click_confirm" });
    expect(audioFault.ok).toBe(false);
    expect(audioFault.code).toBe(OWO_ERROR_CODE.ERR_AUDIO_NOT_READY);

    // Gapped non-contiguous chunk upload is rejected with ERR_FRAMING
    const gapped = sendCommand(9, {
      cmd: "asset.upload",
      asset_id: "gap_test",
      kind: "avatar",
      offset: 10,
      total_size: 20,
      data_b64: encodeBase64(new Uint8Array(10)),
      final: true,
    });
    expect(gapped.ok).toBe(false);
    expect(gapped.code).toBe(OWO_ERROR_CODE.ERR_FRAMING);
  });

  it("rejects malformed telemetry.state leds arrays", () => {
    const badTelemetry = decodeTelemetryEventFrame({
      version: OWO_PROTOCOL_VERSION_V1,
      frameType: OWO_FRAME_TYPE.EVENT,
      sequenceId: 0,
      payload: textEncoder.encode(
        JSON.stringify({
          event: "telemetry.state",
          active_avatar: "idle",
          rgb_mode: "solid",
          pad_docked: true,
          card_active: false,
          leds: [null, null, null, null, null, null],
        }),
      ),
    });
    expect(badTelemetry.ok).toBe(false);
    if (!badTelemetry.ok) {
      expect(badTelemetry.error.code).toBe(OWO_ERROR_CODE.ERR_FRAMING);
    }
  });
});

describe("Strict Base64 codec", () => {
  it("matches RFC 4648 test vectors and round-trips all 256 byte values and large buffers", () => {
    const vectors: ReadonlyArray<readonly [string, string]> = [
      ["", ""],
      ["f", "Zg=="],
      ["fo", "Zm8="],
      ["foo", "Zm9v"],
      ["foob", "Zm9vYg=="],
      ["fooba", "Zm9vYmE="],
      ["foobar", "Zm9vYmFy"],
    ];

    for (const [plain, expectedB64] of vectors) {
      const raw = textEncoder.encode(plain);
      expect(encodeBase64(raw)).toBe(expectedB64);
      const decoded = decodeBase64Strict(expectedB64);
      expect(decoded).toEqual(raw);
    }

    const allBytes = new Uint8Array(256);
    for (let i = 0; i < 256; i += 1) {
      allBytes[i] = i;
    }
    expect(decodeBase64Strict(encodeBase64(allBytes))).toEqual(allBytes);

    // Test lengths covering 0, 1, and 2 padding bytes across a multi-KiB payload
    for (const size of [1, 2, 3, 4, 2046, 2047, 2048]) {
      const buf = new Uint8Array(size);
      for (let i = 0; i < size; i += 1) {
        buf[i] = (i * 37 + 13) & 0xff;
      }
      expect(decodeBase64Strict(encodeBase64(buf))).toEqual(buf);
    }
  });

  it("rejects invalid lengths, non-alphabet ASCII, non-ASCII chars, whitespace, and malformed padding", () => {
    const invalidInputs = [
      "A",
      "AA",
      "AAA",
      "AAAAA",
      "AA=A",
      "A===",
      "====",
      "AA==AAAA",
      "AAA=AAAA",
      "AA==AA==",
      "AAA=AAA=",
      "Zm-v",
      "Zm_v",
      "Zm v",
      "Zm\nv",
      "Zm\tv",
      "Zm!v",
      "Zm\0v",
      "Zm*v",
      "Zm,v",
      "Zm.v",
      "Zm:v",
      "Zm@v",
      "Zm[v",
      "Zm`v",
      "Zm{v",
      "Zm~v",
      "Zm\x7fv",
      "\x80AAA",
      "é===",
      "✓AAA",
      "😀AA",
    ];
    for (const bad of invalidInputs) {
      expect(decodeBase64Strict(bad)).toBeNull();
    }
  });
});

function createTestWireByteLink(
  options: {
    readonly device?: VirtualOwoTerminal;
    readonly omitIsOpen?: boolean;
    readonly onWrite?: (bytes: Uint8Array, emitData: (chunk: Uint8Array) => void) => Promise<void> | void;
  } = {},
): {
  readonly link: WireByteLink;
  readonly writes: Uint8Array[];
  readonly emitData: (chunk: Uint8Array) => void;
  readonly triggerRemoteDisconnect: () => void;
  readonly closeCount: () => number;
} {
  let open = true;
  let closes = 0;
  const writes: Uint8Array[] = [];
  const dataListeners = new Set<(chunk: Uint8Array) => void>();
  const disconnectListeners = new Set<() => void>();

  const emitData = (chunk: Uint8Array): void => {
    for (const listener of dataListeners) {
      listener(chunk);
    }
  };

  const triggerRemoteDisconnect = (): void => {
    if (!open) return;
    open = false;
    for (const listener of disconnectListeners) {
      listener();
    }
  };

  const baseLink: WireByteLink = {
    ...(options.omitIsOpen ? {} : { isOpen: () => open }),
    onData(listener) {
      dataListeners.add(listener);
      return () => {
        dataListeners.delete(listener);
      };
    },
    onDisconnect(listener) {
      disconnectListeners.add(listener);
      return () => {
        disconnectListeners.delete(listener);
      };
    },
    async write(bytes: Uint8Array): Promise<void> {
      if (!open) {
        throw new Error("link closed");
      }
      writes.push(new Uint8Array(bytes));
      if (options.onWrite) {
        await options.onWrite(bytes, emitData);
        return;
      }
      if (options.device) {
        const responses = options.device.feedWireBytes(bytes);
        queueMicrotask(() => {
          for (const response of responses) {
            emitData(response);
          }
        });
      }
    },
    async close(): Promise<void> {
      closes += 1;
      if (!open) return;
      open = false;
      for (const listener of disconnectListeners) {
        listener();
      }
    },
  };

  return {
    link: baseLink,
    writes,
    emitData,
    triggerRemoteDisconnect,
    closeCount: () => closes,
  };
}

describe("Shared CobsWireClient", () => {
  it("flushes with 0x00 delimiter, executes commands over VirtualOwoTerminal, and passes device NACKs as ok(envelope)", async () => {
    const device = new VirtualOwoTerminal({ nowMs: () => 12345, audioRailReady: false });
    const harness = createTestWireByteLink({ device, omitIsOpen: true });
    const client = new CobsWireClient({ defaultTimeoutMs: 500 });

    expect(client.isConnected()).toBe(false);
    const detachedFlush = await client.flush();
    expect(detachedFlush.ok).toBe(false);
    if (!detachedFlush.ok) {
      expect(detachedFlush.error.code).toBe("NOT_CONNECTED");
    }

    const detachedResult = await client.sendCommand({ cmd: "hello" });
    expect(detachedResult.ok).toBe(false);
    if (!detachedResult.ok) {
      expect(detachedResult.error.code).toBe("NOT_CONNECTED");
    }

    client.attach(harness.link);
    expect(client.isConnected()).toBe(true);

    const flushResult = await client.flush();
    expect(flushResult.ok).toBe(true);
    expect(Array.from(harness.writes[0] ?? [])).toEqual([OWO_PROTOCOL_FRAME_DELIMITER]);

    const helloResult = await client.sendCommand({ cmd: "hello" });
    expect(helloResult.ok).toBe(true);
    if (helloResult.ok) {
      expect(helloResult.value.ok).toBe(true);
      expect(helloResult.value.hw_rev).toBe("S1-Audio V3");
    }

    // Device NACK is returned as ok(WireResponseEnvelope) with ok: false so callers distinguish NACK vs transport failure
    const nackResult = await client.sendCommand({ cmd: "foley.play", clip_id: "click_confirm" });
    expect(nackResult.ok).toBe(true);
    if (nackResult.ok) {
      expect(nackResult.value.ok).toBe(false);
      expect(nackResult.value.code).toBe(OWO_ERROR_CODE.ERR_AUDIO_NOT_READY);
    }

    await client.disconnect();
    expect(client.isConnected()).toBe(false);
    expect(harness.closeCount()).toBe(1);
  });

  it("correlates out-of-order concurrent responses by sequenceId and isolates throwing EVENT listeners", async () => {
    const events: TelemetryStateEvent[] = [];
    let throwOnEvent = false;
    const seenSeqs: number[] = [];
    const heldResponses: Uint8Array[] = [];
    const decoder = new WireFrameStreamDecoder();
    const device = new VirtualOwoTerminal({ nowMs: () => 5000 });

    const harness = createTestWireByteLink({
      onWrite(bytes, emitData) {
        const frames = decoder.feed(bytes);
        const wireResponses = device.feedWireBytes(bytes);
        for (const frameResult of frames) {
          if (frameResult.ok) {
            seenSeqs.push(frameResult.value.sequenceId);
          }
        }
        heldResponses.push(...wireResponses);
        if (heldResponses.length === 2) {
          // Reply in reverse order (seq 2 before seq 1) to prove sequenceId correlation
          const second = heldResponses[1];
          const first = heldResponses[0];
          queueMicrotask(() => {
            if (second) emitData(second);
            if (first) emitData(first);
          });
        }
      },
    });

    const client = new CobsWireClient({
      defaultTimeoutMs: 500,
      onEvent: (event) => {
        if (throwOnEvent) {
          throw new Error("UI listener exploded");
        }
        events.push(event);
      },
    });
    client.attach(harness.link);

    const [firstPromise, secondPromise] = [
      client.sendCommand({ cmd: "hello" }),
      client.sendCommand({ cmd: "avatar.set", state: "thinking" }),
    ];

    const [firstRes, secondRes] = await Promise.all([firstPromise, secondPromise]);
    expect(seenSeqs).toEqual([1, 2]);
    expect(firstRes.ok).toBe(true);
    expect(secondRes.ok).toBe(true);
    if (firstRes.ok && secondRes.ok) {
      expect(firstRes.value.cmd).toBe("hello");
      expect(secondRes.value.cmd).toBe("avatar.set");
      expect(secondRes.value.active_avatar).toBe("thinking");
    }

    // Emit unsolicited telemetry EVENT frame
    const subEncoded = encodeJsonCommandFrame(99, { cmd: "telemetry.subscribe", enabled: true, rate_hz: 10 });
    expect(subEncoded.ok).toBe(true);
    if (!subEncoded.ok) return;
    const subRes = device.feedWireBytes(subEncoded.value);
    expect(subRes.length).toBe(1);

    const telemetryFrame = device.maybeEmitTelemetry(6000);
    expect(telemetryFrame).not.toBeNull();
    if (telemetryFrame) {
      harness.emitData(telemetryFrame);
    }
    expect(events.length).toBe(1);
    expect(events[0]?.active_avatar).toBe("thinking");

    // Verify a throwing onEvent listener does not drop a sibling RESPONSE frame in the same chunk
    const siblingFrame = device.maybeEmitTelemetry(6200);
    const replyWire = packWireFrame(
      OWO_FRAME_TYPE.RESPONSE,
      3,
      textEncoder.encode(JSON.stringify({ ok: true, cmd: "hello", code: OWO_ERROR_CODE.OK })),
    );
    expect(siblingFrame).not.toBeNull();
    expect(replyWire.ok).toBe(true);
    if (siblingFrame && replyWire.ok) {
      throwOnEvent = true;
      const thirdPromise = client.sendCommand({ cmd: "hello" });
      const combined = new Uint8Array(siblingFrame.length + replyWire.value.length);
      combined.set(siblingFrame, 0);
      combined.set(replyWire.value, siblingFrame.length);
      harness.emitData(combined);
      const thirdRes = await thirdPromise;
      expect(thirdRes.ok).toBe(true);
    }

    await client.disconnect();
  });

  it("handles stalled writes, timeouts, IO errors, invalid args, link replacement, and remote vs explicit disconnect", async () => {
    let remoteDisconnectNotifications = 0;
    let writeMode: "drop" | "throw" | "hang" = "drop";

    const harness = createTestWireByteLink({
      onWrite() {
        if (writeMode === "throw") {
          throw new Error("USB pipe broken");
        }
        if (writeMode === "hang") {
          return new Promise<void>(() => {
            // Intentionally never resolves to simulate wedged USB drain
          });
        }
      },
    });

    expect(() => new CobsWireClient({ defaultTimeoutMs: 0 })).toThrow(RangeError);

    const client = new CobsWireClient({
      defaultTimeoutMs: 50,
      onDisconnect: () => {
        remoteDisconnectNotifications += 1;
      },
    });
    client.attach(harness.link);

    // Invalid command and invalid timeoutMs fail before any write (PROG-064)
    const invalidRes = await client.sendCommand({ cmd: "" });
    expect(invalidRes.ok).toBe(false);
    if (!invalidRes.ok) {
      expect(invalidRes.error.code).toBe("PROTOCOL_ERROR");
      expect(invalidRes.error.protocolError?.code).toBe(OWO_ERROR_CODE.ERR_INVALID_ARG);
    }
    const badTimeoutRes = await client.sendCommand({ cmd: "hello" }, -5);
    expect(badTimeoutRes.ok).toBe(false);
    if (!badTimeoutRes.ok) {
      expect(badTimeoutRes.error.code).toBe("PROTOCOL_ERROR");
    }
    expect(harness.writes.length).toBe(0);

    // Dropped reply times out cleanly
    const timeoutRes = await client.sendCommand({ cmd: "device.info" }, 35);
    expect(timeoutRes.ok).toBe(false);
    if (!timeoutRes.ok) {
      expect(timeoutRes.error.code).toBe("TIMEOUT");
    }

    // Never-resolving stalled write still times out cleanly instead of hanging forever
    writeMode = "hang";
    const stalledRes = await client.sendCommand({ cmd: "device.info" }, 35);
    expect(stalledRes.ok).toBe(false);
    if (!stalledRes.ok) {
      expect(stalledRes.error.code).toBe("TIMEOUT");
    }

    // Write failure returns IO_ERROR for both flush() and sendCommand()
    writeMode = "throw";
    const flushErr = await client.flush();
    expect(flushErr.ok).toBe(false);
    if (!flushErr.ok) {
      expect(flushErr.error.code).toBe("IO_ERROR");
    }
    const ioRes = await client.sendCommand({ cmd: "device.info" }, 200);
    expect(ioRes.ok).toBe(false);
    if (!ioRes.ok) {
      expect(ioRes.error.code).toBe("IO_ERROR");
    }
    writeMode = "drop";

    // Replacing an attached link fails prior pending requests without closing the old link
    const pendingBeforeReplace = client.sendCommand({ cmd: "device.info" }, 500);
    const replacementHarness = createTestWireByteLink({});
    client.attach(replacementHarness.link);
    const replacedRes = await pendingBeforeReplace;
    expect(replacedRes.ok).toBe(false);
    if (!replacedRes.ok) {
      expect(replacedRes.error.code).toBe("NOT_CONNECTED");
    }
    expect(harness.closeCount()).toBe(0);

    // Unsolicited remote disconnect fails pending request and fires onDisconnect once
    const pendingRemote = client.sendCommand({ cmd: "device.info" }, 500);
    replacementHarness.triggerRemoteDisconnect();
    const remoteRes = await pendingRemote;
    expect(remoteRes.ok).toBe(false);
    if (!remoteRes.ok) {
      expect(remoteRes.error.code).toBe("NOT_CONNECTED");
    }
    expect(remoteDisconnectNotifications).toBe(1);
    expect(client.isConnected()).toBe(false);

    // Explicit disconnect fails pending request and does NOT fire onDisconnect
    const thirdHarness = createTestWireByteLink({});
    client.attach(thirdHarness.link);
    const pendingExplicit = client.sendCommand({ cmd: "device.info" }, 500);
    await client.disconnect("explicit teardown");
    const explicitRes = await pendingExplicit;
    expect(explicitRes.ok).toBe(false);
    if (!explicitRes.ok) {
      expect(explicitRes.error.code).toBe("NOT_CONNECTED");
    }
    expect(remoteDisconnectNotifications).toBe(1);
    expect(thirdHarness.closeCount()).toBe(1);
  });

  it("wraps uint16 sequenceId cleanly from 0xffff back to 1 without emitting sequenceId 0", async () => {
    const seenBoundarySeqs: number[] = [];
    const replyPayload = textEncoder.encode(
      JSON.stringify({ ok: true, cmd: "hello", code: OWO_ERROR_CODE.OK }),
    );
    const decoder = new WireFrameStreamDecoder();

    const harness = createTestWireByteLink({
      onWrite(bytes, emitData) {
        const frames = decoder.feed(bytes);
        const frame = frames[0];
        if (!frame || !frame.ok) return;
        const seq = frame.value.sequenceId;
        if (seq === 1 || seq === 0xfffe || seq === 0xffff) {
          seenBoundarySeqs.push(seq);
        }
        const reply = packWireFrame(OWO_FRAME_TYPE.RESPONSE, seq, replyPayload);
        if (reply.ok) {
          emitData(reply.value);
        }
      },
    });

    const client = new CobsWireClient({ defaultTimeoutMs: 500 });
    client.attach(harness.link);

    // Drive through full uint16 range + 1 wraparound command
    for (let i = 0; i < 0x10000; i += 1) {
      const res = await client.sendCommand({ cmd: "hello" });
      if (!res.ok) {
        throw res.error;
      }
    }

    expect(seenBoundarySeqs).toEqual([1, 0xfffe, 0xffff, 1]);
    await client.disconnect();
  });

  it("tracks consecutive 0x00 delimiters and overflow drops via WireFrameStreamDecoder.stats() and clears on reset()", () => {
    const decoder = new WireFrameStreamDecoder();
    expect(decoder.stats()).toEqual({
      emptyDelimiters: 0,
      overflowFrames: 0,
      droppedOverflowBytes: 0,
    });

    // Consecutive 0x00 flush bytes are counted instead of silently discarded.
    const emptyOut = decoder.feed(new Uint8Array([0x00, 0x00, 0x00]));
    expect(emptyOut).toHaveLength(0);
    expect(decoder.stats()).toEqual({
      emptyDelimiters: 3,
      overflowFrames: 0,
      droppedOverflowBytes: 0,
    });

    // Exceeding OWO_PROTOCOL_MAX_COBS_BYTES (4113) by 5 bytes records overflow frame + 5 dropped bytes.
    const oversized = new Uint8Array(4113 + 5 + 1);
    oversized.fill(0x41, 0, 4113 + 5);
    oversized[4113 + 5] = 0x00;
    const overflowOut = decoder.feed(oversized);
    expect(overflowOut).toHaveLength(1);
    expect(overflowOut[0]?.ok).toBe(false);
    if (overflowOut[0] && !overflowOut[0].ok) {
      expect(overflowOut[0].error.code).toBe(OWO_ERROR_CODE.ERR_PAYLOAD_TOO_LARGE);
    }
    expect(decoder.stats()).toEqual({
      emptyDelimiters: 3,
      overflowFrames: 1,
      droppedOverflowBytes: 5,
    });

    decoder.reset();
    expect(decoder.stats()).toEqual({
      emptyDelimiters: 0,
      overflowFrames: 0,
      droppedOverflowBytes: 0,
    });
  });
});

describe("Avatar accent token parity (.owo-spec/tokens/tokens.json)", () => {
  it("matches .owo-spec/tokens/tokens.json states.<state>.hex for every avatar state", () => {
    const repoRoot = path.resolve(import.meta.dirname, "..", "..", "..");
    const tokensPath = path.join(repoRoot, ".owo-spec", "tokens", "tokens.json");
    const parsed = JSON.parse(readFileSync(tokensPath, "utf8")) as {
      readonly states: Readonly<Record<string, { readonly hex: string }>>;
    };

    expect(Object.keys(parsed.states).sort()).toEqual([...OWO_AVATAR_STATES].sort());
    for (const state of OWO_AVATAR_STATES) {
      expect(OWO_AVATAR_ACCENT_HEX[state]).toBe(parsed.states[state]?.hex);
    }
  });
});

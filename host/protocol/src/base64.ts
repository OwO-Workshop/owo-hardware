const BASE64_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
/** ASCII range (0..127) covered by the Base64 lookup table; any code >= 128 is rejected. */
const BASE64_ASCII_TABLE_SIZE = 128;
/** Sentinel stored in BASE64_DECODE_TABLE for characters outside the standard Base64 alphabet. */
const BASE64_INVALID_SEXTET = 0xff;
/** ASCII code for '=' padding. */
const BASE64_PADDING_CHAR_CODE = 61;

/** O(1) ASCII lookup table mapping Base64 characters to 6-bit sextets (0xff = invalid). */
const BASE64_DECODE_TABLE = new Uint8Array(BASE64_ASCII_TABLE_SIZE).fill(BASE64_INVALID_SEXTET);
for (let index = 0; index < BASE64_ALPHABET.length; index += 1) {
  BASE64_DECODE_TABLE[BASE64_ALPHABET.charCodeAt(index)] = index;
}

function decodeSextet(charCode: number): number {
  if (charCode >= BASE64_ASCII_TABLE_SIZE) {
    return BASE64_INVALID_SEXTET;
  }
  return BASE64_DECODE_TABLE[charCode] ?? BASE64_INVALID_SEXTET;
}

/** Shared runtime-independent Base64 encoder for chunked asset uploads (RULE-027). */
export function encodeBase64(bytes: Uint8Array): string {
  let result = "";
  for (let i = 0; i < bytes.length; i += 3) {
    const b0 = bytes[i] ?? 0;
    const has1 = i + 1 < bytes.length;
    const has2 = i + 2 < bytes.length;
    const b1 = has1 ? (bytes[i + 1] ?? 0) : 0;
    const b2 = has2 ? (bytes[i + 2] ?? 0) : 0;

    const triple = (b0 << 16) | (b1 << 8) | b2;
    result += BASE64_ALPHABET[(triple >>> 18) & 0x3f] ?? "";
    result += BASE64_ALPHABET[(triple >>> 12) & 0x3f] ?? "";
    result += has1 ? (BASE64_ALPHABET[(triple >>> 6) & 0x3f] ?? "") : "=";
    result += has2 ? (BASE64_ALPHABET[triple & 0x3f] ?? "") : "=";
  }
  return result;
}

/** Strict Base64 decoder matching firmware/components/owo_core/src/owo_protocol.c. */
export function decodeBase64Strict(input: string): Uint8Array | null {
  const length = input.length;
  if (length === 0) {
    return new Uint8Array(0);
  }
  if (length % 4 !== 0) {
    return null;
  }

  const lastIsPad = input.charCodeAt(length - 1) === BASE64_PADDING_CHAR_CODE;
  const secondLastIsPad = input.charCodeAt(length - 2) === BASE64_PADDING_CHAR_CODE;
  if (secondLastIsPad && !lastIsPad) {
    return null;
  }

  const paddingCount = (lastIsPad ? 1 : 0) + (secondLastIsPad ? 1 : 0);
  const output = new Uint8Array((length / 4) * 3 - paddingCount);
  let writeIndex = 0;

  for (let i = 0; i < length; i += 4) {
    const isLastBlock = i + 4 === length;
    const pad2 = isLastBlock && secondLastIsPad;
    const pad3 = isLastBlock && lastIsPad;

    const c0 = decodeSextet(input.charCodeAt(i));
    const c1 = decodeSextet(input.charCodeAt(i + 1));
    const c2 = pad2 ? 0 : decodeSextet(input.charCodeAt(i + 2));
    const c3 = pad3 ? 0 : decodeSextet(input.charCodeAt(i + 3));

    if (
      c0 === BASE64_INVALID_SEXTET ||
      c1 === BASE64_INVALID_SEXTET ||
      c2 === BASE64_INVALID_SEXTET ||
      c3 === BASE64_INVALID_SEXTET
    ) {
      return null;
    }

    const triple = (c0 << 18) | (c1 << 12) | (c2 << 6) | c3;
    output[writeIndex] = (triple >>> 16) & 0xff;
    writeIndex += 1;
    if (!pad2) {
      output[writeIndex] = (triple >>> 8) & 0xff;
      writeIndex += 1;
    }
    if (!pad3) {
      output[writeIndex] = triple & 0xff;
      writeIndex += 1;
    }
  }

  return output;
}

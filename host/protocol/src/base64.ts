const BASE64_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
const STRICT_BASE64_PATTERN = /^[A-Za-z0-9+/]*={0,2}$/;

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
  if (input.length === 0) {
    return new Uint8Array(0);
  }
  if (input.length % 4 !== 0 || !STRICT_BASE64_PATTERN.test(input)) {
    return null;
  }
  const output: number[] = [];
  for (let i = 0; i < input.length; i += 4) {
    const c0 = BASE64_ALPHABET.indexOf(input[i] ?? "");
    const c1 = BASE64_ALPHABET.indexOf(input[i + 1] ?? "");
    const pad2 = input[i + 2] === "=";
    const pad3 = input[i + 3] === "=";
    const c2 = pad2 ? 0 : BASE64_ALPHABET.indexOf(input[i + 2] ?? "");
    const c3 = pad3 ? 0 : BASE64_ALPHABET.indexOf(input[i + 3] ?? "");
    if (c0 < 0 || c1 < 0 || c2 < 0 || c3 < 0 || (pad2 && !pad3)) {
      return null;
    }
    if ((pad2 || pad3) && i + 4 !== input.length) {
      return null;
    }
    const triple = (c0 << 18) | (c1 << 12) | (c2 << 6) | c3;
    output.push((triple >>> 16) & 0xff);
    if (!pad2) {
      output.push((triple >>> 8) & 0xff);
    }
    if (!pad3) {
      output.push(triple & 0xff);
    }
  }
  return new Uint8Array(output);
}

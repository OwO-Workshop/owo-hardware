import { OWO_ERROR_NAMES, type OwoErrorCode } from "./constants.js";

export interface OwoProtocolErrorDetails {
  readonly code: OwoErrorCode;
  readonly errorName: string;
  readonly message: string;
}

export class OwoProtocolError extends Error implements OwoProtocolErrorDetails {
  public readonly code: OwoErrorCode;
  public readonly errorName: string;

  public constructor(code: OwoErrorCode, message: string) {
    const errorName = OWO_ERROR_NAMES[code] ?? "ERR_UNKNOWN";
    super(`${errorName} (${code}): ${message}`);
    this.name = "OwoProtocolError";
    this.code = code;
    this.errorName = errorName;
  }
}

export type Result<Value, Err = OwoProtocolError> =
  | { readonly ok: true; readonly value: Value }
  | { readonly ok: false; readonly error: Err };

export function ok<Value>(value: Value): Result<Value, never> {
  return { ok: true, value };
}

export function err<Err>(error: Err): Result<never, Err> {
  return { ok: false, error };
}

export function protocolError(code: OwoErrorCode, message: string): Result<never, OwoProtocolError> {
  return err(new OwoProtocolError(code, message));
}

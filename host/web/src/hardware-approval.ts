export const HARDWARE_SERVICE_BASE_PATH = "/api/svc/hardware";
export const OWO_CTL_PROTOCOL_SEMVER = "2.0.0";
export const OWO_CTL_MIN_PROTOCOL_SEMVER = "2.0.0";

const STRICT_SEMVER_PATTERN = /^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$/;
const MAX_SEMVER_LEN = 32;
const MAX_SEMVER_COMPONENT = 0xffff;

export type OwoCtlVersionNegotiationResult =
  | {
      readonly ok: true;
      readonly negotiated: string;
      readonly server: string;
      readonly client: string;
    }
  | {
      readonly ok: false;
      readonly error: string;
    };

export type HardwareErrorCode =
  | "POLICY_DENIED"
  | "SECRET_REJECTED"
  | "UNAUTHORIZED"
  | "UNSUPPORTED_VERSION"
  | "APPROVAL_REQUIRED"
  | "APPROVAL_DENIED"
  | "BROKER_ERROR";

export interface ApprovalPromptConfig {
  readonly title: string;
  readonly badge?: string;
  readonly summary?: string;
  readonly scope?: string;
  readonly danger?: boolean;
  readonly approveLabel?: string;
  readonly denyLabel?: string;
}

export interface ApprovalChallenge {
  readonly action: string;
  readonly approvalId: string | null;
  readonly uiSurface: string;
  readonly expiresAtSecs: number | null;
  readonly highRisk: boolean;
  readonly message: string;
}

export type ApprovalHandlerResult =
  | boolean
  | { readonly approved: boolean; readonly approvalToken?: string };

export type HardwareApprovalHandler = (
  prompt: ApprovalPromptConfig,
  challenge: ApprovalChallenge,
) => Promise<ApprovalHandlerResult>;

export type OwOControlCaller = (
  endpoint: string,
  body?: unknown,
  options?: { readonly method?: string },
) => Promise<unknown>;

interface GlobalOwOUIApprovalHost {
  readonly OwOUI?: {
    readonly confirmApproval?: (config: ApprovalPromptConfig) => Promise<boolean>;
  };
}

const HIGH_RISK_HARDWARE_ACTIONS = new Set(["espflash", "system_factory_wipe"]);

const ACTION_TITLES: Readonly<Record<string, string>> = {
  espflash: "Confirm OwO Terminal Firmware Flash (espflash)",
  system_factory_wipe: "Confirm OwO Terminal Factory Wipe",
  vial_set_keymap: "Confirm OwO Pad Keymap Write",
  vial_set_macro_buffer: "Confirm OwO Pad Macro Write",
  vial_reset_eeprom: "Confirm OwO Pad EEPROM Reset",
};

export class HardwareControlError extends Error {
  public readonly code: HardwareErrorCode;
  public readonly approvalId: string | null;
  public readonly uiSurface: string | null;
  public readonly highRisk: boolean;
  public readonly expiresAtSecs: number | null;

  public constructor(
    code: HardwareErrorCode,
    message: string,
    details?: {
      readonly approvalId?: string | null;
      readonly uiSurface?: string | null;
      readonly highRisk?: boolean;
      readonly expiresAtSecs?: number | null;
    },
  ) {
    super(message);
    this.name = "HardwareControlError";
    this.code = code;
    this.approvalId = details?.approvalId ?? null;
    this.uiSurface = details?.uiSurface ?? null;
    this.highRisk = details?.highRisk === true;
    this.expiresAtSecs = details?.expiresAtSecs ?? null;
  }
}

function asRecord(value: unknown): Record<string, unknown> | null {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return null;
  }
  return value as Record<string, unknown>;
}

function nonEmptyString(value: unknown): string | null {
  return typeof value === "string" && value.trim().length > 0 ? value.trim() : null;
}

function finiteNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

/**
 * Unwraps an `owo-control` / `owo-hw-broker` JSON response across flat objects,
 * `{ result: {...} }` envelopes, and MCP `ToolCallResult` `{ content: [{ text }] }` shapes.
 */
export function unwrapControlRecord(raw: unknown): Record<string, unknown> {
  const obj = asRecord(raw);
  if (!obj) {
    return {};
  }
  const nestedResult = asRecord(obj.result);
  if (nestedResult) {
    return unwrapControlRecord(nestedResult);
  }
  if (Array.isArray(obj.content)) {
    const first = asRecord(obj.content[0]);
    const text = nonEmptyString(first?.text);
    if (text && text.startsWith("{")) {
      try {
        const parsed = JSON.parse(text) as unknown;
        const parsedRecord = asRecord(parsed);
        if (parsedRecord) {
          return parsedRecord;
        }
      } catch {
        // Fall through to return outer record when text is plain prose.
      }
    }
  }
  return obj;
}

function parseStrictSemver(raw: unknown): readonly [number, number, number] | null {
  if (typeof raw !== "string" || raw.length === 0 || raw.length > MAX_SEMVER_LEN) {
    return null;
  }
  const match = STRICT_SEMVER_PATTERN.exec(raw);
  if (!match) {
    return null;
  }
  const major = Number(match[1]);
  const minor = Number(match[2]);
  const patch = Number(match[3]);
  if (
    major > MAX_SEMVER_COMPONENT ||
    minor > MAX_SEMVER_COMPONENT ||
    patch > MAX_SEMVER_COMPONENT
  ) {
    return null;
  }
  return [major, minor, patch];
}

function compareSemver(
  a: readonly [number, number, number],
  b: readonly [number, number, number],
): number {
  if (a[0] !== b[0]) return a[0] - b[0];
  if (a[1] !== b[1]) return a[1] - b[1];
  return a[2] - b[2];
}

/**
 * Pure fail-closed SemVer 2.0.0 negotiator for `owo-ctl`.
 * Requires same major version and `min(client, server) >= minSemver`,
 * rejecting missing, non-string, oversized, or malformed versions without throwing.
 */
export function negotiateOwoCtlSemver(
  serverSemver: unknown,
  clientSemver: string = OWO_CTL_PROTOCOL_SEMVER,
  minSemver: string = OWO_CTL_MIN_PROTOCOL_SEMVER,
): OwoCtlVersionNegotiationResult {
  const client = parseStrictSemver(clientSemver);
  const min = parseStrictSemver(minSemver);
  if (!client || !min || compareSemver(min, client) > 0) {
    return {
      ok: false,
      error: `Invalid client owo-ctl version bounds (${String(minSemver)}..${String(clientSemver)}). Run 'owo update' to reinstall OwO Hardware.`,
    };
  }
  const server = parseStrictSemver(serverSemver);
  if (!server) {
    const label =
      typeof serverSemver === "string" && serverSemver.length > 0
        ? JSON.stringify(serverSemver.slice(0, MAX_SEMVER_LEN))
        : "missing";
    return {
      ok: false,
      error: `Incompatible or malformed owo-ctl protocol version (${label}); expected ${client[0]}.x (>= ${minSemver}). Run 'owo update' to align OwO Control and OwO Hardware.`,
    };
  }
  const serverStr = serverSemver as string;
  if (server[0] !== client[0]) {
    return {
      ok: false,
      error: `Incompatible owo-ctl protocol version ${serverStr} (expected major ${client[0]}.x, client ${clientSemver}). Run 'owo update' to align OwO Control and OwO Hardware.`,
    };
  }
  const negotiated = compareSemver(client, server) <= 0 ? client : server;
  if (compareSemver(negotiated, min) < 0) {
    return {
      ok: false,
      error: `Incompatible owo-ctl protocol version ${serverStr} is below minimum ${minSemver}. Run 'owo update' to upgrade OwO Control.`,
    };
  }
  return {
    ok: true,
    negotiated: negotiated === client ? clientSemver : serverStr,
    server: serverStr,
    client: clientSemver,
  };
}

function formatFailClosedGuidance(
  code: "POLICY_DENIED" | "SECRET_REJECTED" | "UNAUTHORIZED" | "UNSUPPORTED_VERSION",
  detail: string | null,
): string {
  const suffix = detail ? ` (${detail})` : "";
  switch (code) {
    case "POLICY_DENIED":
      return `Blocked by ~/.config/owo/mcp-policy.toml (POLICY_DENIED)${suffix}. Update the hardware policy in ~/.config/owo/mcp-policy.toml or OwO Control (owo ui policy) and try again.`;
    case "SECRET_REJECTED":
      return `Payload rejected by RULE-036 secret filter (SECRET_REJECTED)${suffix}. Remove any tokens, keys, or credentials and try again.`;
    case "UNAUTHORIZED":
      return `OwO Control session is unauthorized (UNAUTHORIZED)${suffix}. Reopen this surface via 'owo ui hardware' to refresh your session token.`;
    case "UNSUPPORTED_VERSION":
      return `Incompatible owo-ctl protocol version (UNSUPPORTED_VERSION)${suffix}. Run 'owo update' to align OwO Control, owo-hw-broker, and OwO Hardware on owo-ctl ${OWO_CTL_PROTOCOL_SEMVER}.`;
  }
}

export function extractFailClosedError(raw: unknown, httpStatus?: number): HardwareControlError | null {
  const outer = asRecord(raw);
  const inner = asRecord(outer?.result);
  let detail: string | null = null;
  for (const obj of [outer, inner]) {
    if (!obj) continue;
    const errObj = asRecord(obj.error);
    const rawCode = nonEmptyString(errObj?.code) ?? nonEmptyString(obj.code);
    const candidateDetail =
      nonEmptyString(errObj?.message) ?? nonEmptyString(obj.message) ?? nonEmptyString(obj.error);
    if (candidateDetail && !detail) {
      detail = candidateDetail;
    }
    if (
      rawCode === "POLICY_DENIED" ||
      rawCode === "SECRET_REJECTED" ||
      rawCode === "UNAUTHORIZED" ||
      rawCode === "UNSUPPORTED_VERSION"
    ) {
      return new HardwareControlError(rawCode, formatFailClosedGuidance(rawCode, candidateDetail));
    }
  }
  if (httpStatus === 401) {
    return new HardwareControlError("UNAUTHORIZED", formatFailClosedGuidance("UNAUTHORIZED", detail));
  }
  if (httpStatus === 403) {
    return new HardwareControlError("POLICY_DENIED", formatFailClosedGuidance("POLICY_DENIED", detail));
  }
  if (httpStatus === 426) {
    return new HardwareControlError(
      "UNSUPPORTED_VERSION",
      formatFailClosedGuidance("UNSUPPORTED_VERSION", detail),
    );
  }
  return null;
}

function extractApprovalChallenge(action: string, raw: unknown): ApprovalChallenge | null {
  const outer = asRecord(raw);
  const inner = asRecord(outer?.result);
  for (const obj of [outer, inner]) {
    if (!obj) continue;

    // Shape 1: canonical owo-ctl/v1 error envelope { ok: false, error: { code: "APPROVAL_REQUIRED", approval_id, data: {...} } }
    const errObj = asRecord(obj.error);
    if (errObj && nonEmptyString(errObj.code) === "APPROVAL_REQUIRED") {
      const data = asRecord(errObj.data);
      const approvalId =
        nonEmptyString(errObj.approval_id) ??
        nonEmptyString(data?.approval_id) ??
        nonEmptyString(obj.approval_id);
      const uiSurface = nonEmptyString(data?.ui_surface) ?? "approve";
      const expiresAtSecs = finiteNumber(data?.expires_at_secs);
      const highRisk = data?.high_risk === true || HIGH_RISK_HARDWARE_ACTIONS.has(action);
      const message =
        nonEmptyString(errObj.message) ??
        `Action '${action}' requires human confirmation via owo ui ${uiSurface}.`;
      return { action, approvalId, uiSurface, expiresAtSecs, highRisk, message };
    }

    // Shape 2: flat owo-control UI API response { approval_required: true, approval_id?, approval?: {...} }
    const status = nonEmptyString(obj.status);
    if (
      obj.approval_required === true ||
      status === "approval_required" ||
      status === "prompt_user_required"
    ) {
      const card = asRecord(obj.approval);
      const approvalId = nonEmptyString(obj.approval_id) ?? nonEmptyString(card?.id);
      const uiSurface = nonEmptyString(obj.ui_surface) ?? "approve";
      const expiresAtSecs = finiteNumber(obj.expires_at_secs) ?? finiteNumber(card?.expires_at_secs);
      const highRisk =
        obj.high_risk === true ||
        card?.high_risk === true ||
        card?.danger === true ||
        HIGH_RISK_HARDWARE_ACTIONS.has(action);
      const message =
        nonEmptyString(obj.message) ??
        `Action '${action}' requires human confirmation via owo ui ${uiSurface}.`;
      return { action, approvalId, uiSurface, expiresAtSecs, highRisk, message };
    }
  }

  return null;
}

function extractToolError(action: string, raw: unknown): HardwareControlError | null {
  const outer = asRecord(raw);
  if (!outer) {
    return null;
  }
  const inner = asRecord(outer.result);
  for (const candidate of [outer, inner]) {
    if (!candidate) continue;
    if (candidate.is_error === true || candidate.isError === true) {
      const first = Array.isArray(candidate.content) ? asRecord(candidate.content[0]) : null;
      const message = nonEmptyString(first?.text) ?? `owo_hardware_${action} returned an error.`;
      return new HardwareControlError("BROKER_ERROR", message);
    }
    if (candidate.ok === false) {
      const errObj = asRecord(candidate.error);
      const message =
        nonEmptyString(errObj?.message) ??
        nonEmptyString(candidate.message) ??
        nonEmptyString(candidate.error) ??
        `owo_hardware_${action} failed.`;
      return new HardwareControlError("BROKER_ERROR", message);
    }
  }
  return null;
}

function resolveDefaultApprovalHandler(): HardwareApprovalHandler | null {
  const host = globalThis as unknown as GlobalOwOUIApprovalHost;
  const confirmApproval = host.OwOUI?.confirmApproval;
  if (typeof confirmApproval !== "function") {
    return null;
  }
  return async (prompt) => confirmApproval(prompt);
}

function buildApprovalPrompt(challenge: ApprovalChallenge): ApprovalPromptConfig {
  const title = ACTION_TITLES[challenge.action] ?? `Confirm hardware action: ${challenge.action}`;
  const scopeParts = [`service: hardware`, `action: ${challenge.action}`];
  if (challenge.approvalId) {
    scopeParts.push(`approval_id: ${challenge.approvalId}`);
  }
  if (challenge.expiresAtSecs !== null) {
    scopeParts.push(
      challenge.expiresAtSecs > 1_000_000_000
        ? `expires: ${new Date(challenge.expiresAtSecs * 1000).toISOString()}`
        : `ttl: ${challenge.expiresAtSecs}s`,
    );
  }
  return {
    title,
    badge: challenge.highRisk ? "High-Risk Hardware Action" : "Policy Approval Required",
    summary: `${challenge.message} Approve to retry once with a single-use token, or open 'owo ui ${challenge.uiSurface}'.`,
    scope: scopeParts.join(" · "),
    danger: challenge.highRisk,
    approveLabel: challenge.highRisk ? "Approve High-Risk Action" : "Approve",
    denyLabel: "Deny",
  };
}

function formatHandoffMessage(challenge: ApprovalChallenge): string {
  const idPart = challenge.approvalId ? ` (approval ${challenge.approvalId})` : "";
  return `${challenge.message}${idPart} Open 'owo ui ${challenge.uiSurface}' to approve.`;
}

export interface InvokeHardwareToolOptions {
  readonly caller: OwOControlCaller;
  readonly action: string;
  readonly payload: Record<string, unknown>;
  readonly onApproval?: HardwareApprovalHandler;
}

/**
 * Invokes `/api/svc/hardware/<action>` under default-open `allow`, with reactive
 * opt-in `prompt-user` Micro-Approval handling (single-use `approval_token` retry)
 * and fail-closed guidance on `POLICY_DENIED`, `SECRET_REJECTED`, `UNAUTHORIZED`,
 * and `UNSUPPORTED_VERSION`.
 */
export async function invokeHardwareTool(
  options: InvokeHardwareToolOptions,
): Promise<Record<string, unknown>> {
  const endpoint = `${HARDWARE_SERVICE_BASE_PATH}/${options.action}`;

  const executeOnce = async (
    body: Record<string, unknown>,
  ): Promise<{ readonly challenge?: ApprovalChallenge; readonly record?: Record<string, unknown> }> => {
    let raw: unknown;
    try {
      raw = await options.caller(endpoint, body, { method: "POST" });
    } catch (err: unknown) {
      const errRecord = asRecord(err);
      const httpStatus = finiteNumber(errRecord?.status) ?? undefined;
      const errPayload = errRecord?.payload;

      const failClosed = extractFailClosedError(errPayload ?? err, httpStatus);
      if (failClosed) {
        throw failClosed;
      }
      const challenge = extractApprovalChallenge(options.action, errPayload);
      if (challenge) {
        return { challenge };
      }
      throw err;
    }

    const failClosed = extractFailClosedError(raw);
    if (failClosed) {
      throw failClosed;
    }
    const challenge = extractApprovalChallenge(options.action, raw);
    if (challenge) {
      return { challenge };
    }
    const toolError = extractToolError(options.action, raw);
    if (toolError) {
      throw toolError;
    }
    return { record: unwrapControlRecord(raw) };
  };

  const firstAttempt = await executeOnce(options.payload);
  if (!firstAttempt.challenge) {
    return firstAttempt.record ?? {};
  }

  const challenge = firstAttempt.challenge;
  const handler = options.onApproval ?? resolveDefaultApprovalHandler();
  if (!handler) {
    throw new HardwareControlError("APPROVAL_REQUIRED", formatHandoffMessage(challenge), {
      approvalId: challenge.approvalId,
      uiSurface: challenge.uiSurface,
      highRisk: challenge.highRisk,
      expiresAtSecs: challenge.expiresAtSecs,
    });
  }

  const decision = await handler(buildApprovalPrompt(challenge), challenge);
  const decisionRecord = asRecord(decision);
  const approved = typeof decision === "boolean" ? decision : decisionRecord?.approved === true;
  if (!approved) {
    throw new HardwareControlError(
      "APPROVAL_DENIED",
      `Approval denied for '${options.action}'. No hardware change was applied.`,
      {
        approvalId: challenge.approvalId,
        uiSurface: challenge.uiSurface,
        highRisk: challenge.highRisk,
      },
    );
  }

  const approvalToken = nonEmptyString(decisionRecord?.approvalToken) ?? challenge.approvalId;
  if (!approvalToken) {
    throw new HardwareControlError("APPROVAL_REQUIRED", formatHandoffMessage(challenge), {
      approvalId: challenge.approvalId,
      uiSurface: challenge.uiSurface,
      highRisk: challenge.highRisk,
      expiresAtSecs: challenge.expiresAtSecs,
    });
  }

  // Retry at most once with the single-use approval_token.
  const retryAttempt = await executeOnce({
    ...options.payload,
    approval_token: approvalToken,
  });
  if (retryAttempt.challenge) {
    throw new HardwareControlError(
      "APPROVAL_REQUIRED",
      formatHandoffMessage(retryAttempt.challenge),
      {
        approvalId: retryAttempt.challenge.approvalId,
        uiSurface: retryAttempt.challenge.uiSurface,
        highRisk: retryAttempt.challenge.highRisk,
        expiresAtSecs: retryAttempt.challenge.expiresAtSecs,
      },
    );
  }
  return retryAttempt.record ?? {};
}

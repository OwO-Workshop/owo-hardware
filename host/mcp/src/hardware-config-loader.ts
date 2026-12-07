import { closeSync, constants, fstatSync, lstatSync, openSync, readFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import {
  HARDWARE_CONFIG_DEFAULTS,
  HARDWARE_CONFIG_MAX_BYTES,
  HardwareConfigError,
  parseAndValidateHardwareToml,
  type HardwareConfig,
} from "@owo-workshop/protocol";

export interface LoadHardwareConfigOptions {
  readonly configPath?: string;
  readonly homeDir?: string;
  readonly env?: NodeJS.ProcessEnv;
}

const CONTROL_CHAR_PATTERN = /[\u0000-\u001F\u007F]/;
const UNSIGNED_INT_PATTERN = /^\d+$/;

function getErrnoCode(error: unknown): string | undefined {
  if (typeof error === "object" && error !== null && "code" in error) {
    const code = (error as { code?: unknown }).code;
    return typeof code === "string" ? code : undefined;
  }
  return undefined;
}

export function resolveDefaultHardwareConfigPath(homeDir: string = os.homedir()): string {
  return path.join(homeDir, ".config", "owo", "hardware.toml");
}

/**
 * Applies OWO_SERIAL_PORT and OWO_RESPONSE_TIMEOUT_MS environment variable overrides
 * on top of a validated HardwareConfig, aligning bounds with schemas/v1/hardware.schema.json.
 */
export function applyHardwareEnvOverrides(
  config: HardwareConfig,
  env: NodeJS.ProcessEnv = process.env,
): HardwareConfig {
  let serialPort = config.terminal.serial_port;
  const rawSerialPort = env.OWO_SERIAL_PORT?.trim();
  if (rawSerialPort !== undefined && rawSerialPort.length > 0) {
    if (rawSerialPort.length > 256 || CONTROL_CHAR_PATTERN.test(rawSerialPort)) {
      throw new HardwareConfigError(
        "ENV_ERROR",
        `Invalid OWO_SERIAL_PORT: expected 1..256 printable characters without control chars`,
      );
    }
    serialPort = rawSerialPort;
  }

  let responseTimeoutMs = config.terminal.response_timeout_ms;
  const rawTimeout = env.OWO_RESPONSE_TIMEOUT_MS?.trim();
  if (rawTimeout !== undefined && rawTimeout.length > 0) {
    if (!UNSIGNED_INT_PATTERN.test(rawTimeout)) {
      throw new HardwareConfigError(
        "ENV_ERROR",
        `Invalid OWO_RESPONSE_TIMEOUT_MS="${rawTimeout}": expected integer milliseconds in 100..10000`,
      );
    }
    const parsed = Number.parseInt(rawTimeout, 10);
    if (!Number.isInteger(parsed) || parsed < 100 || parsed > 10000) {
      throw new HardwareConfigError(
        "ENV_ERROR",
        `Invalid OWO_RESPONSE_TIMEOUT_MS="${rawTimeout}": expected integer milliseconds in 100..10000`,
      );
    }
    responseTimeoutMs = parsed;
  }

  return {
    ...config,
    terminal: {
      ...config.terminal,
      ...(serialPort !== undefined ? { serial_port: serialPort } : {}),
      response_timeout_ms: responseTimeoutMs,
    },
  };
}

function readSecureHardwareToml(configPath: string): string | null {
  const parentDir = path.dirname(configPath);

  let parentStat;
  try {
    parentStat = lstatSync(parentDir);
  } catch (error) {
    if (getErrnoCode(error) === "ENOENT") {
      return null;
    }
    throw new HardwareConfigError(
      "IO_ERROR",
      `Failed to inspect config directory "${parentDir}": ${error instanceof Error ? error.message : String(error)}`,
    );
  }

  if (parentStat.isSymbolicLink()) {
    throw new HardwareConfigError(
      "SYMLINK_ERROR",
      `Refusing to load config from symlinked directory "${parentDir}"`,
    );
  }
  if (!parentStat.isDirectory()) {
    throw new HardwareConfigError(
      "IO_ERROR",
      `Config parent path "${parentDir}" is not a directory`,
    );
  }
  if (process.platform !== "win32" && (parentStat.mode & 0o022) !== 0) {
    throw new HardwareConfigError(
      "PERMISSION_ERROR",
      `Config directory "${parentDir}" must not be group- or world-writable (mode 0o${(parentStat.mode & 0o777).toString(8)})`,
    );
  }

  let fileLstat;
  try {
    fileLstat = lstatSync(configPath);
  } catch (error) {
    if (getErrnoCode(error) === "ENOENT") {
      return null;
    }
    throw new HardwareConfigError(
      "IO_ERROR",
      `Failed to inspect "${configPath}": ${error instanceof Error ? error.message : String(error)}`,
    );
  }

  if (fileLstat.isSymbolicLink()) {
    throw new HardwareConfigError(
      "SYMLINK_ERROR",
      `Refusing to follow symlinked config file "${configPath}"`,
    );
  }

  const openFlags = constants.O_RDONLY | (constants.O_NOFOLLOW ?? 0);
  let fd: number;
  try {
    fd = openSync(configPath, openFlags);
  } catch (error) {
    const code = getErrnoCode(error);
    if (code === "ENOENT") {
      return null;
    }
    if (code === "ELOOP") {
      throw new HardwareConfigError(
        "SYMLINK_ERROR",
        `Refusing to follow symlinked config file "${configPath}"`,
      );
    }
    throw new HardwareConfigError(
      "IO_ERROR",
      `Failed to open "${configPath}": ${error instanceof Error ? error.message : String(error)}`,
    );
  }

  try {
    const fdStat = fstatSync(fd);
    if (!fdStat.isFile()) {
      throw new HardwareConfigError("IO_ERROR", `"${configPath}" must be a regular file`);
    }
    if (process.platform !== "win32" && (fdStat.mode & 0o077) !== 0) {
      throw new HardwareConfigError(
        "PERMISSION_ERROR",
        `"${configPath}" must have mode 0600 (no group/world access), got 0o${(fdStat.mode & 0o777).toString(8)}`,
      );
    }
    if (fdStat.size > HARDWARE_CONFIG_MAX_BYTES) {
      throw new HardwareConfigError(
        "SIZE_LIMIT_ERROR",
        `"${configPath}" exceeds ${HARDWARE_CONFIG_MAX_BYTES} byte limit (${fdStat.size} bytes)`,
      );
    }
    return readFileSync(fd, "utf8");
  } finally {
    closeSync(fd);
  }
}

/**
 * Loads optional ~/.config/owo/hardware.toml (enforcing 0600 permissions, symlink refusal,
 * size limit, and schemas/v1/hardware.schema.json validation), then applies env var overrides.
 */
export function loadHardwareConfig(options: LoadHardwareConfigOptions = {}): HardwareConfig {
  const configPath = options.configPath ?? resolveDefaultHardwareConfigPath(options.homeDir);
  const env = options.env ?? process.env;
  const tomlSource = readSecureHardwareToml(configPath);
  const baseConfig =
    tomlSource === null ? HARDWARE_CONFIG_DEFAULTS : parseAndValidateHardwareToml(tomlSource);
  return applyHardwareEnvOverrides(baseConfig, env);
}

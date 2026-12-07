import {
  closeSync,
  constants,
  fstatSync,
  lstatSync,
  openSync,
  readSync,
  realpathSync,
  type Stats,
} from "node:fs";
import os from "node:os";
import path from "node:path";
import {
  assertValidHardwarePath,
  HARDWARE_CONFIG_DEFAULTS,
  HARDWARE_CONFIG_MAX_BYTES,
  HardwareConfigError,
  hasControlCharacters,
  parseAndValidateHardwareToml,
  type HardwareConfig,
} from "@owo-workshop/protocol";

export interface LoadHardwareConfigOptions {
  readonly configPath?: string;
  readonly homeDir?: string;
  readonly env?: NodeJS.ProcessEnv;
}

const UNSIGNED_INT_PATTERN = /^\d+$/;

function getErrnoCode(error: unknown): string | undefined {
  if (typeof error === "object" && error !== null && "code" in error) {
    const code = (error as { code?: unknown }).code;
    return typeof code === "string" ? code : undefined;
  }
  return undefined;
}

function assertValidAbsoluteFsPath(label: string, value: string): string {
  if (value.length === 0 || value.includes("\0") || !path.isAbsolute(value)) {
    throw new HardwareConfigError(
      "IO_ERROR",
      `${label} must be a non-empty absolute path without NUL bytes`,
    );
  }
  return value;
}

function resolveHomeDir(homeDir?: string): string {
  let resolved: string;
  if (homeDir !== undefined) {
    resolved = homeDir;
  } else {
    try {
      resolved = os.homedir();
    } catch (error) {
      throw new HardwareConfigError(
        "IO_ERROR",
        `Failed to determine home directory: ${error instanceof Error ? error.message : String(error)}`,
      );
    }
  }
  return assertValidAbsoluteFsPath("homeDir", resolved);
}

export function resolveDefaultHardwareConfigPath(homeDir?: string): string {
  return path.join(resolveHomeDir(homeDir), ".config", "owo", "hardware.toml");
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
  const rawSerialPort = env.OWO_SERIAL_PORT;
  if (rawSerialPort !== undefined && rawSerialPort.length > 0) {
    assertValidHardwarePath("OWO_SERIAL_PORT", rawSerialPort, 256, "ENV_ERROR");
    serialPort = rawSerialPort.trim();
  }

  let responseTimeoutMs = config.terminal.response_timeout_ms;
  const rawTimeout = env.OWO_RESPONSE_TIMEOUT_MS;
  if (rawTimeout !== undefined && rawTimeout.length > 0) {
    if (hasControlCharacters(rawTimeout)) {
      throw new HardwareConfigError(
        "ENV_ERROR",
        "Invalid OWO_RESPONSE_TIMEOUT_MS: must not contain control characters",
      );
    }
    const trimmedTimeout = rawTimeout.trim();
    const parsed = UNSIGNED_INT_PATTERN.test(trimmedTimeout)
      ? Number.parseInt(trimmedTimeout, 10)
      : Number.NaN;
    if (!Number.isInteger(parsed) || parsed < 100 || parsed > 10000) {
      throw new HardwareConfigError(
        "ENV_ERROR",
        `Invalid OWO_RESPONSE_TIMEOUT_MS="${trimmedTimeout}": expected integer milliseconds in 100..10000`,
      );
    }
    responseTimeoutMs = parsed;
  }

  return {
    schema_version: config.schema_version,
    terminal: {
      ...config.terminal,
      ...(serialPort !== undefined ? { serial_port: serialPort } : {}),
      response_timeout_ms: responseTimeoutMs,
    },
    pad: {
      ...config.pad,
    },
  };
}

function lstatOrMissing(targetPath: string, label: string): Stats | undefined {
  try {
    return lstatSync(targetPath);
  } catch (error) {
    if (getErrnoCode(error) === "ENOENT") {
      return undefined;
    }
    throw new HardwareConfigError(
      "IO_ERROR",
      `Failed to inspect ${label} "${targetPath}": ${error instanceof Error ? error.message : String(error)}`,
    );
  }
}

function assertDirectoryTrust(dirPath: string, stat: Stats): void {
  if (!stat.isDirectory()) {
    throw new HardwareConfigError(
      "IO_ERROR",
      `Config parent path "${dirPath}" is not a directory`,
    );
  }
  if (process.platform !== "win32") {
    if ((stat.mode & 0o022) !== 0) {
      throw new HardwareConfigError(
        "PERMISSION_ERROR",
        `Config directory "${dirPath}" must not be group- or world-writable (mode 0o${(stat.mode & 0o777).toString(8)})`,
      );
    }
    if (typeof process.geteuid === "function" && stat.uid !== process.geteuid()) {
      throw new HardwareConfigError(
        "PERMISSION_ERROR",
        `Config directory "${dirPath}" must be owned by current user`,
      );
    }
  }
}

function openAndReadConfigFile(configPath: string, fileLstat: Stats): string | undefined {
  if (!fileLstat.isFile()) {
    throw new HardwareConfigError(
      "PERMISSION_ERROR",
      `"${configPath}" must be a regular file`,
    );
  }

  const openFlags =
    constants.O_RDONLY | (constants.O_NOFOLLOW ?? 0) | (constants.O_NONBLOCK ?? 0);
  let fd: number;
  try {
    fd = openSync(configPath, openFlags);
  } catch (error) {
    const code = getErrnoCode(error);
    if (code === "ENOENT") {
      return undefined;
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
      throw new HardwareConfigError(
        "PERMISSION_ERROR",
        `"${configPath}" must be a regular file`,
      );
    }
    if (process.platform !== "win32") {
      if ((fdStat.mode & 0o077) !== 0) {
        throw new HardwareConfigError(
          "PERMISSION_ERROR",
          `"${configPath}" must have mode 0600 (no group/world access), got 0o${(fdStat.mode & 0o777).toString(8)}`,
        );
      }
      if (typeof process.geteuid === "function" && fdStat.uid !== process.geteuid()) {
        throw new HardwareConfigError(
          "PERMISSION_ERROR",
          `"${configPath}" must be owned by current user`,
        );
      }
    }
    if (fdStat.size > HARDWARE_CONFIG_MAX_BYTES) {
      throw new HardwareConfigError(
        "SIZE_LIMIT_ERROR",
        `"${configPath}" exceeds ${HARDWARE_CONFIG_MAX_BYTES} byte limit (${fdStat.size} bytes)`,
      );
    }

    const maxRead = HARDWARE_CONFIG_MAX_BYTES + 1;
    const buffer = Buffer.allocUnsafe(maxRead);
    let totalBytes = 0;
    while (totalBytes < maxRead) {
      const bytesRead = readSync(fd, buffer, totalBytes, maxRead - totalBytes, null);
      if (bytesRead === 0) {
        break;
      }
      totalBytes += bytesRead;
    }
    if (totalBytes > HARDWARE_CONFIG_MAX_BYTES) {
      throw new HardwareConfigError(
        "SIZE_LIMIT_ERROR",
        `"${configPath}" exceeds ${HARDWARE_CONFIG_MAX_BYTES} byte limit`,
      );
    }
    return buffer.subarray(0, totalBytes).toString("utf8");
  } finally {
    closeSync(fd);
  }
}

function readSecureHardwareToml(options: {
  readonly configPath?: string;
  readonly homeDir?: string;
}): string | undefined {
  if (options.configPath !== undefined) {
    const configPath = assertValidAbsoluteFsPath("configPath", options.configPath);
    const parentDir = path.dirname(configPath);
    const parentStat = lstatOrMissing(parentDir, "config directory");
    if (parentStat === undefined) {
      return undefined;
    }
    if (parentStat.isSymbolicLink()) {
      throw new HardwareConfigError(
        "SYMLINK_ERROR",
        `Refusing to load config from symlinked directory "${parentDir}"`,
      );
    }

    const fileLstat = lstatOrMissing(configPath, "config file");
    if (fileLstat === undefined) {
      return undefined;
    }
    if (fileLstat.isSymbolicLink()) {
      throw new HardwareConfigError(
        "SYMLINK_ERROR",
        `Refusing to follow symlinked config file "${configPath}"`,
      );
    }

    assertDirectoryTrust(parentDir, parentStat);
    return openAndReadConfigFile(configPath, fileLstat);
  }

  const homeDir = resolveHomeDir(options.homeDir);
  let canonicalHome: string;
  try {
    canonicalHome = realpathSync(homeDir);
  } catch (error) {
    if (getErrnoCode(error) === "ENOENT") {
      return undefined;
    }
    throw new HardwareConfigError(
      "IO_ERROR",
      `Failed to resolve home directory "${homeDir}": ${error instanceof Error ? error.message : String(error)}`,
    );
  }

  const dotConfigPath = path.join(canonicalHome, ".config");
  const dotConfigStat = lstatOrMissing(dotConfigPath, "config directory");
  if (dotConfigStat === undefined) {
    return undefined;
  }
  if (dotConfigStat.isSymbolicLink()) {
    throw new HardwareConfigError(
      "SYMLINK_ERROR",
      `Refusing to load config from symlinked directory "${dotConfigPath}"`,
    );
  }

  const owoDirPath = path.join(dotConfigPath, "owo");
  const owoDirStat = lstatOrMissing(owoDirPath, "config directory");
  if (owoDirStat === undefined) {
    return undefined;
  }
  if (owoDirStat.isSymbolicLink()) {
    throw new HardwareConfigError(
      "SYMLINK_ERROR",
      `Refusing to load config from symlinked directory "${owoDirPath}"`,
    );
  }

  const configPath = path.join(owoDirPath, "hardware.toml");
  const fileLstat = lstatOrMissing(configPath, "config file");
  if (fileLstat === undefined) {
    return undefined;
  }
  if (fileLstat.isSymbolicLink()) {
    throw new HardwareConfigError(
      "SYMLINK_ERROR",
      `Refusing to follow symlinked config file "${configPath}"`,
    );
  }

  assertDirectoryTrust(dotConfigPath, dotConfigStat);
  assertDirectoryTrust(owoDirPath, owoDirStat);

  let canonicalParent: string;
  try {
    canonicalParent = realpathSync(owoDirPath);
  } catch (error) {
    if (getErrnoCode(error) === "ENOENT") {
      return undefined;
    }
    throw new HardwareConfigError(
      "IO_ERROR",
      `Failed to resolve config directory "${owoDirPath}": ${error instanceof Error ? error.message : String(error)}`,
    );
  }
  const relativeParent = path.relative(canonicalHome, canonicalParent);
  if (
    relativeParent === "" ||
    relativeParent.startsWith("..") ||
    path.isAbsolute(relativeParent)
  ) {
    throw new HardwareConfigError(
      "SYMLINK_ERROR",
      `Config directory "${owoDirPath}" resolves outside home directory`,
    );
  }

  return openAndReadConfigFile(configPath, fileLstat);
}

/**
 * Loads optional ~/.config/owo/hardware.toml (enforcing 0600 permissions, symlink refusal,
 * size limit, and schemas/v1/hardware.schema.json validation), then applies env var overrides.
 */
export function loadHardwareConfig(options: LoadHardwareConfigOptions = {}): HardwareConfig {
  const env = options.env ?? process.env;
  const tomlSource = readSecureHardwareToml(options);
  const baseConfig =
    tomlSource === undefined ? HARDWARE_CONFIG_DEFAULTS : parseAndValidateHardwareToml(tomlSource);
  return applyHardwareEnvOverrides(baseConfig, env);
}

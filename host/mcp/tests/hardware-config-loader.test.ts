import { chmodSync, mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import {
  HARDWARE_CONFIG_DEFAULTS,
  HARDWARE_CONFIG_MAX_BYTES,
  HardwareConfigError,
} from "@owo-workshop/protocol";
import {
  applyHardwareEnvOverrides,
  loadHardwareConfig,
} from "../src/hardware-config-loader.js";

const tempDirs: string[] = [];

function createTempDir(): string {
  const dir = mkdtempSync(path.join(os.tmpdir(), "owo-hardware-config-test-"));
  chmodSync(dir, 0o700);
  tempDirs.push(dir);
  return dir;
}

function createConfigFile(
  rootDir: string,
  content: string,
  fileMode: number = 0o600,
  dirMode: number = 0o700,
): string {
  const owoDir = path.join(rootDir, ".config", "owo");
  mkdirSync(owoDir, { recursive: true });
  chmodSync(path.join(rootDir, ".config"), 0o700);
  chmodSync(owoDir, dirMode);
  const configPath = path.join(owoDir, "hardware.toml");
  writeFileSync(configPath, content, { encoding: "utf8", mode: fileMode });
  chmodSync(configPath, fileMode);
  return configPath;
}

afterEach(() => {
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop();
    if (dir) {
      rmSync(dir, { recursive: true, force: true });
    }
  }
});

describe("loadHardwareConfig", () => {
  it("returns schema defaults when ~/.config/owo/hardware.toml does not exist", () => {
    const homeDir = createTempDir();
    const config = loadHardwareConfig({ homeDir, env: {} });
    expect(config).toEqual(HARDWARE_CONFIG_DEFAULTS);
  });

  it("loads and validates a 0600 hardware.toml file", () => {
    const homeDir = createTempDir();
    createConfigFile(
      homeDir,
      `schema_version = 1\n[terminal]\nserial_port = "/dev/cu.usbmodem1234"\nresponse_timeout_ms = 2400\nrgb_current_cap_ma = 120\n[pad]\ndefault_layer = 1\n`,
      0o600,
    );

    const config = loadHardwareConfig({ homeDir, env: {} });
    expect(config.terminal.serial_port).toBe("/dev/cu.usbmodem1234");
    expect(config.terminal.response_timeout_ms).toBe(2400);
    expect(config.terminal.rgb_current_cap_ma).toBe(120);
    expect(config.terminal.foley_enabled).toBe(true);
    expect(config.pad.default_layer).toBe(1);
    expect(config.pad.rgb_brightness_cap).toBe(85);
  });

  it("applies OWO_SERIAL_PORT and OWO_RESPONSE_TIMEOUT_MS overrides on top of hardware.toml", () => {
    const homeDir = createTempDir();
    createConfigFile(
      homeDir,
      `schema_version = 1\n[terminal]\nserial_port = "/dev/cu.usbmodem1111"\nresponse_timeout_ms = 2000\n`,
      0o600,
    );

    const config = loadHardwareConfig({
      homeDir,
      env: {
        OWO_SERIAL_PORT: "  /dev/cu.usbmodem9999  ",
        OWO_RESPONSE_TIMEOUT_MS: "10000",
      },
    });
    expect(config.terminal.serial_port).toBe("/dev/cu.usbmodem9999");
    expect(config.terminal.response_timeout_ms).toBe(10000);
  });

  it("rejects OWO_RESPONSE_TIMEOUT_MS outside 100..10000 ms (including legacy 30000)", () => {
    for (const invalidValue of ["99", "10001", "30000", "1500ms", "1500.5", "-100", "abc"]) {
      expect(
        () =>
          applyHardwareEnvOverrides(HARDWARE_CONFIG_DEFAULTS, {
            OWO_RESPONSE_TIMEOUT_MS: invalidValue,
          }),
        `expected rejection for OWO_RESPONSE_TIMEOUT_MS="${invalidValue}"`,
      ).toThrowError(HardwareConfigError);
    }

    const minConfig = applyHardwareEnvOverrides(HARDWARE_CONFIG_DEFAULTS, {
      OWO_RESPONSE_TIMEOUT_MS: "100",
    });
    expect(minConfig.terminal.response_timeout_ms).toBe(100);
  });

  it("rejects group-writable, world-writable, and group/world-readable hardware.toml files", () => {
    for (const badMode of [0o620, 0o602, 0o666, 0o640, 0o644]) {
      const homeDir = createTempDir();
      createConfigFile(homeDir, "schema_version = 1\n", badMode);

      let caught: unknown;
      try {
        loadHardwareConfig({ homeDir, env: {} });
      } catch (error) {
        caught = error;
      }
      expect(caught, `expected PERMISSION_ERROR for mode 0o${badMode.toString(8)}`).toBeInstanceOf(
        HardwareConfigError,
      );
      expect((caught as HardwareConfigError).code).toBe("PERMISSION_ERROR");
    }
  });

  it("rejects group- or world-writable parent config directory", () => {
    for (const badDirMode of [0o720, 0o702, 0o777]) {
      const homeDir = createTempDir();
      createConfigFile(homeDir, "schema_version = 1\n", 0o600, badDirMode);

      let caught: unknown;
      try {
        loadHardwareConfig({ homeDir, env: {} });
      } catch (error) {
        caught = error;
      }
      expect(
        caught,
        `expected PERMISSION_ERROR for parent dir mode 0o${badDirMode.toString(8)}`,
      ).toBeInstanceOf(HardwareConfigError);
      expect((caught as HardwareConfigError).code).toBe("PERMISSION_ERROR");
    }
  });

  it("rejects symlink hardware.toml file (fail closed)", () => {
    const homeDir = createTempDir();
    const targetPath = path.join(homeDir, "target.toml");
    writeFileSync(targetPath, "schema_version = 1\n", { mode: 0o600 });
    chmodSync(targetPath, 0o600);

    const owoDir = path.join(homeDir, ".config", "owo");
    mkdirSync(owoDir, { recursive: true });
    chmodSync(owoDir, 0o700);
    symlinkSync(targetPath, path.join(owoDir, "hardware.toml"));

    let caught: unknown;
    try {
      loadHardwareConfig({ homeDir, env: {} });
    } catch (error) {
      caught = error;
    }
    expect(caught).toBeInstanceOf(HardwareConfigError);
    expect((caught as HardwareConfigError).code).toBe("SYMLINK_ERROR");
  });

  it("rejects symlink parent directory (~/.config/owo)", () => {
    const homeDir = createTempDir();
    const realTargetDir = path.join(homeDir, "real-owo");
    mkdirSync(realTargetDir, { mode: 0o700 });
    writeFileSync(path.join(realTargetDir, "hardware.toml"), "schema_version = 1\n", {
      mode: 0o600,
    });
    chmodSync(path.join(realTargetDir, "hardware.toml"), 0o600);

    const dotConfig = path.join(homeDir, ".config");
    mkdirSync(dotConfig, { mode: 0o700 });
    symlinkSync(realTargetDir, path.join(dotConfig, "owo"));

    let caught: unknown;
    try {
      loadHardwareConfig({ homeDir, env: {} });
    } catch (error) {
      caught = error;
    }
    expect(caught).toBeInstanceOf(HardwareConfigError);
    expect((caught as HardwareConfigError).code).toBe("SYMLINK_ERROR");
  });

  it("rejects oversized hardware.toml files", () => {
    const homeDir = createTempDir();
    createConfigFile(
      homeDir,
      `schema_version = 1\n# ${"z".repeat(HARDWARE_CONFIG_MAX_BYTES + 16)}\n`,
      0o600,
    );

    let caught: unknown;
    try {
      loadHardwareConfig({ homeDir, env: {} });
    } catch (error) {
      caught = error;
    }
    expect(caught).toBeInstanceOf(HardwareConfigError);
    expect((caught as HardwareConfigError).code).toBe("SIZE_LIMIT_ERROR");
  });
});

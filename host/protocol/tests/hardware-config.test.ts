import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import {
  HARDWARE_CONFIG_DEFAULTS,
  HARDWARE_CONFIG_MAX_BYTES,
  HARDWARE_CONFIG_SCHEMA_VERSION,
  HardwareConfigError,
  parseAndValidateHardwareToml,
  parseHardwareToml,
  validateHardwareConfig,
} from "../src/hardware-config.js";

describe("hardware.toml parser and schema validator", () => {
  it("matches .owo-spec/schemas/v1/hardware.schema.json defaults and schema_version", () => {
    const schemaPath = path.resolve(
      import.meta.dirname,
      "../../../.owo-spec/schemas/v1/hardware.schema.json",
    );
    const schema = JSON.parse(readFileSync(schemaPath, "utf8")) as {
      properties: {
        schema_version: { const: number };
        terminal: { properties: Record<string, { default?: unknown }> };
        pad: { properties: Record<string, { default?: unknown }> };
      };
    };

    expect(HARDWARE_CONFIG_SCHEMA_VERSION).toBe(schema.properties.schema_version.const);
    expect(HARDWARE_CONFIG_DEFAULTS.schema_version).toBe(1);

    for (const [key, prop] of Object.entries(schema.properties.terminal.properties)) {
      if ("default" in prop) {
        if (key === "broker_socket_path") {
          expect(HARDWARE_CONFIG_DEFAULTS.terminal.broker_socket_path).toBe(
            "~/Library/Application Support/owo/hardware/control.sock",
          );
          continue;
        }
        expect(HARDWARE_CONFIG_DEFAULTS.terminal[key as keyof typeof HARDWARE_CONFIG_DEFAULTS.terminal]).toBe(
          prop.default,
        );
      }
    }
    for (const [key, prop] of Object.entries(schema.properties.pad.properties)) {
      if ("default" in prop) {
        expect(HARDWARE_CONFIG_DEFAULTS.pad[key as keyof typeof HARDWARE_CONFIG_DEFAULTS.pad]).toBe(
          prop.default,
        );
      }
    }
  });

  it("fills all schema defaults for a minimal valid hardware.toml", () => {
    const config = parseAndValidateHardwareToml("schema_version = 1\n");
    expect(config).toEqual(HARDWARE_CONFIG_DEFAULTS);
  });

  it("parses and validates a complete hardware.toml with comments and escapes", () => {
    const toml = `
# OwO Hardware configuration
schema_version = 1 # required version

[terminal]
enabled = false
serial_port = "/dev/cu.usbmodem1101"
usb_vid = "0x303a"
response_timeout_ms = 2_500
rgb_current_cap_ma = 150
foley_enabled = false
foley_volume = 0.75
broker_socket_path = '~/Library/Application Support/owo/hardware/broker.sock'
default_state = "thinking"

[pad]
enabled = true
usb_vid = "0x1209"
vial_usage_page = "0xFF60"
vial_usage = "0x0061"
rgb_brightness_cap = 60
sync_rgb_with_terminal = false
default_layer = 2
`;
    const config = parseAndValidateHardwareToml(toml);
    expect(config).toEqual({
      schema_version: 1,
      terminal: {
        enabled: false,
        serial_port: "/dev/cu.usbmodem1101",
        usb_vid: "0x303a",
        response_timeout_ms: 2500,
        rgb_current_cap_ma: 150,
        foley_enabled: false,
        foley_volume: 0.75,
        broker_socket_path: "~/Library/Application Support/owo/hardware/broker.sock",
        default_state: "thinking",
      },
      pad: {
        enabled: true,
        usb_vid: "0x1209",
        vial_usage_page: "0xFF60",
        vial_usage: "0x0061",
        rgb_brightness_cap: 60,
        sync_rgb_with_terminal: false,
        default_layer: 2,
      },
    });
  });

  it("handles escaped characters in basic strings and inline comments after strings", () => {
    const parsed = parseHardwareToml(
      `schema_version = 1\n[terminal]\nbroker_socket_path = "/var/run/owo\\\\sock # not a comment" # real comment\n`,
    );
    expect(parsed).toEqual({
      schema_version: 1,
      terminal: {
        broker_socket_path: "/var/run/owo\\sock # not a comment",
      },
    });
  });

  it("rejects missing or invalid schema_version", () => {
    expect(() => parseAndValidateHardwareToml("[terminal]\nenabled = true\n")).toThrowError(
      HardwareConfigError,
    );
    expect(() => parseAndValidateHardwareToml("schema_version = 2\n")).toThrowError(/schema_version/);
    expect(() => parseAndValidateHardwareToml('schema_version = "1"\n')).toThrowError(/schema_version/);
    expect(() => parseAndValidateHardwareToml("schema_version = 1.5\n")).toThrowError(/schema_version/);
  });

  it("rejects unknown keys and tables (additionalProperties: false)", () => {
    expect(() =>
      parseAndValidateHardwareToml("schema_version = 1\nunknown_top = true\n"),
    ).toThrowError(/unknown_top/);

    expect(() =>
      parseAndValidateHardwareToml("schema_version = 1\n[terminal]\nextra_field = 123\n"),
    ).toThrowError(/extra_field/);

    expect(() =>
      parseAndValidateHardwareToml("schema_version = 1\n[pad]\nunknown_pad_key = true\n"),
    ).toThrowError(/unknown_pad_key/);

    expect(() =>
      parseAndValidateHardwareToml("schema_version = 1\n[macros]\nenabled = true\n"),
    ).toThrowError(/macros/);
  });

  it("rejects duplicate keys and duplicate tables", () => {
    expect(() =>
      parseHardwareToml("schema_version = 1\nschema_version = 1\n"),
    ).toThrowError(/duplicate/i);

    expect(() =>
      parseHardwareToml("schema_version = 1\n[terminal]\nenabled = true\n[terminal]\nfoley_enabled = false\n"),
    ).toThrowError(/duplicate/i);
  });

  it("rejects out-of-range numeric values for terminal and pad fields", () => {
    const invalidCases = [
      "[terminal]\nresponse_timeout_ms = 99",
      "[terminal]\nresponse_timeout_ms = 10001",
      "[terminal]\nresponse_timeout_ms = 30000",
      "[terminal]\nresponse_timeout_ms = 1500.5",
      "[terminal]\nrgb_current_cap_ma = 19",
      "[terminal]\nrgb_current_cap_ma = 201",
      "[terminal]\nrgb_current_cap_ma = 100.5",
      "[terminal]\nfoley_volume = -0.01",
      "[terminal]\nfoley_volume = 1.01",
      "[pad]\nrgb_brightness_cap = -1",
      "[pad]\nrgb_brightness_cap = 86",
      "[pad]\nrgb_brightness_cap = 42.5",
      "[pad]\ndefault_layer = -1",
      "[pad]\ndefault_layer = 4",
      "[pad]\ndefault_layer = 1.5",
    ];

    for (const snippet of invalidCases) {
      expect(
        () => parseAndValidateHardwareToml(`schema_version = 1\n${snippet}\n`),
        `expected rejection for: ${snippet}`,
      ).toThrowError(HardwareConfigError);
    }
  });

  it("rejects invalid regex patterns, enums, and string lengths", () => {
    const invalidCases = [
      '[terminal]\nserial_port = ""',
      `[terminal]\nserial_port = "${"a".repeat(257)}"`,
      '[terminal]\nusb_vid = "303A"',
      '[terminal]\nusb_vid = "0x303"',
      '[terminal]\nusb_vid = "0x303AA"',
      '[terminal]\nusb_vid = "0xGGGG"',
      '[terminal]\nbroker_socket_path = ""',
      `[terminal]\nbroker_socket_path = "${"b".repeat(513)}"`,
      '[terminal]\ndefault_state = "running"',
      '[pad]\nusb_vid = "0x120"',
      '[pad]\nvial_usage_page = "0xFF6"',
      '[pad]\nvial_usage = "0x6"',
      '[pad]\nvial_usage = "0x12345"',
    ];

    for (const snippet of invalidCases) {
      expect(
        () => parseAndValidateHardwareToml(`schema_version = 1\n${snippet}\n`),
        `expected rejection for: ${snippet}`,
      ).toThrowError(HardwareConfigError);
    }
  });

  it("rejects control characters in serial_port and broker_socket_path", () => {
    expect(() =>
      validateHardwareConfig({
        schema_version: 1,
        terminal: { serial_port: "/dev/cu.usbmodem\0evil" },
      }),
    ).toThrowError(/control/i);

    expect(() =>
      validateHardwareConfig({
        schema_version: 1,
        terminal: { broker_socket_path: "/tmp/broker\n.sock" },
      }),
    ).toThrowError(/control/i);
  });

  it("rejects oversized TOML payloads before parsing", () => {
    const oversized = `schema_version = 1\n# ${"x".repeat(HARDWARE_CONFIG_MAX_BYTES)}\n`;
    expect(() => parseAndValidateHardwareToml(oversized)).toThrowError(HardwareConfigError);
    try {
      parseAndValidateHardwareToml(oversized);
    } catch (error) {
      expect(error).toBeInstanceOf(HardwareConfigError);
      expect((error as HardwareConfigError).code).toBe("SIZE_LIMIT_ERROR");
    }
  });

  it("deep-freezes HARDWARE_CONFIG_DEFAULTS", () => {
    expect(Object.isFrozen(HARDWARE_CONFIG_DEFAULTS)).toBe(true);
    expect(Object.isFrozen(HARDWARE_CONFIG_DEFAULTS.terminal)).toBe(true);
    expect(Object.isFrozen(HARDWARE_CONFIG_DEFAULTS.pad)).toBe(true);
  });

  it("rejects path traversal (..) and whitespace-only values in serial_port and broker_socket_path", () => {
    const invalidPaths = [
      "   ",
      "\t  ",
      "..",
      "../etc/passwd",
      "/dev/../etc/passwd",
      "foo/..",
      "C:\\foo\\..\\bar",
    ];

    for (const badPath of invalidPaths) {
      expect(
        () =>
          validateHardwareConfig({
            schema_version: 1,
            terminal: { serial_port: badPath },
          }),
        `expected serial_port rejection for ${JSON.stringify(badPath)}`,
      ).toThrowError(HardwareConfigError);

      expect(
        () =>
          validateHardwareConfig({
            schema_version: 1,
            terminal: { broker_socket_path: badPath },
          }),
        `expected broker_socket_path rejection for ${JSON.stringify(badPath)}`,
      ).toThrowError(HardwareConfigError);
    }
  });

  it("rejects UTF-16 surrogate code points in \\u and \\U escapes", () => {
    for (const escapeSeq of ["\\uD800", "\\uDFFF", "\\U0000D800", "\\U0000DFFF"]) {
      let caught: unknown;
      try {
        parseHardwareToml(`schema_version = 1\n[terminal]\nserial_port = "${escapeSeq}"\n`);
      } catch (error) {
        caught = error;
      }
      expect(caught, `expected SYNTAX_ERROR for ${escapeSeq}`).toBeInstanceOf(HardwareConfigError);
      expect((caught as HardwareConfigError).code).toBe("SYNTAX_ERROR");
    }
  });

  it("accepts interior whitespace in table headers and handles UTF-8 BOM with CRLF", () => {
    const toml =
      "\uFEFFschema_version = 1\r\n[ terminal ]\r\nresponse_timeout_ms = 2200\r\n[  pad  ] # comment\r\ndefault_layer = 3\r\n";
    const config = parseAndValidateHardwareToml(toml);
    expect(config.terminal.response_timeout_ms).toBe(2200);
    expect(config.pad.default_layer).toBe(3);
  });

  it("rejects __proto__ as a TOML key/table or unknown JSON property", () => {
    expect(() => parseHardwareToml("schema_version = 1\n__proto__ = 1\n")).toThrowError(
      HardwareConfigError,
    );
    expect(() => parseHardwareToml("schema_version = 1\n[__proto__]\na = 1\n")).toThrowError(
      HardwareConfigError,
    );

    const jsonWithProto = JSON.parse('{"schema_version":1,"__proto__":{"polluted":true}}') as unknown;
    expect(() => validateHardwareConfig(jsonWithProto)).toThrowError(/__proto__/);
  });
});

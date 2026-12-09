import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import {
  ECOSYSTEM_STATE_PRECEDENCE,
  OWO_AVATAR_SUBTITLE_MAX_BYTES,
  aggregateEcosystemState,
  applyStateWatchDelta,
  stateEntriesToEcosystemSnapshots,
  utf8ByteLength,
  validateHardwareStateTableSnapshot,
  type EcosystemAggregateOptions,
  type EcosystemAggregateOutput,
  type EcosystemProductStatusSnapshot,
  type OwoStateTableEntry,
} from "../src/index.js";

interface GoldenVector {
  readonly name: string;
  readonly description: string;
  readonly options?: EcosystemAggregateOptions;
  readonly entries: readonly EcosystemProductStatusSnapshot[];
  readonly expected: EcosystemAggregateOutput;
}

interface GoldenFile {
  readonly schema_version: number;
  readonly precedence: readonly string[];
  readonly vectors: readonly GoldenVector[];
}

describe("product-agnostic 6-state ecosystem aggregator (golden vectors)", () => {
  const goldenPath = path.resolve(import.meta.dirname, "ecosystem-state.golden.json");
  const golden = JSON.parse(readFileSync(goldenPath, "utf8")) as GoldenFile;

  it("matches canonical severity/activity precedence order", () => {
    expect(ECOSYSTEM_STATE_PRECEDENCE).toEqual([
      "alert",
      "working",
      "thinking",
      "happy",
      "idle",
      "sleeping",
    ]);
    expect(golden.precedence).toEqual(ECOSYSTEM_STATE_PRECEDENCE);
  });

  for (const vector of golden.vectors) {
    it(`golden vector: ${vector.name}`, () => {
      const actual = aggregateEcosystemState(vector.entries, vector.options);
      expect(actual).toEqual(vector.expected);
    });
  }

  it("accepts Record and Map inputs identically to array inputs without mutating callers", () => {
    const a: EcosystemProductStatusSnapshot = {
      source_id: "unknown-lab-tool",
      state: "thinking",
      summary: "Analyzing mesh",
      updated_at: 1730000090000,
    };
    const b: EcosystemProductStatusSnapshot = {
      source_id: "custom-audio-node",
      state: "working",
      summary: "Rendering stems",
      updated_at: 1730000095000,
    };

    const fromArray = aggregateEcosystemState([a, b], { nowMs: 1730000100000, maxAgeMs: 60000 });
    const fromRecord = aggregateEcosystemState(
      { first: a, second: b },
      { nowMs: 1730000100000, maxAgeMs: 60000 },
    );
    const fromMap = aggregateEcosystemState(
      new Map([
        ["first", a],
        ["second", b],
      ]),
      { nowMs: 1730000100000, maxAgeMs: 60000 },
    );

    expect(fromRecord).toEqual(fromArray);
    expect(fromMap).toEqual(fromArray);
    expect(fromArray.activeSourceId).toBe("custom-audio-node");
  });

  it("truncates long UTF-8 subtitles safely within OWO_AVATAR_SUBTITLE_MAX_BYTES", () => {
    const longSubtitle = "🚀 ".repeat(30);
    const result = aggregateEcosystemState([
      {
        source_id: "dropin-x",
        state: "working",
        subtitle: longSubtitle,
        updated_at: 1730000099000,
      },
    ]);
    expect(utf8ByteLength(result.subtitle)).toBeLessThanOrEqual(OWO_AVATAR_SUBTITLE_MAX_BYTES);
    expect(result.subtitle.length).toBeGreaterThan(0);
  });

  it("applies state.delta upserts and tombstone removals immutably and converts StateTable entries", () => {
    const initial: readonly OwoStateTableEntry[] = [
      {
        service_id: "mux",
        key: "status",
        summary_state: "idle",
        payload: { summary: "Ready" },
        updated_at_unix_ms: 1730000001000,
      },
      {
        service_id: "hardware",
        key: "presence",
        summary_state: "happy",
        payload: { terminal: { connected: true } },
        updated_at_unix_ms: 1730000002000,
      },
    ];

    const afterUpsert = applyStateWatchDelta(initial, {
      service_id: "future-laser-cutter",
      key: "job",
      removed: false,
      summary_state: "working",
      payload: { summary: "Cutting acrylic", foley: "click_confirm" },
      updated_at_unix_ms: 1730000003000,
    });
    expect(initial.length).toBe(2);
    expect(afterUpsert.length).toBe(3);

    const snapshots = stateEntriesToEcosystemSnapshots(afterUpsert, {
      excludeServiceIds: ["hardware"],
    });
    const agg = aggregateEcosystemState(snapshots, { nowMs: 1730000004000, maxAgeMs: 60000 });
    expect(agg.avatar).toBe("working");
    expect(agg.subtitle).toBe("Cutting acrylic");
    expect(agg.foley).toBe("click_confirm");
    expect(agg.activeSourceId).toBe("future-laser-cutter");

    const afterTombstone = applyStateWatchDelta(afterUpsert, {
      service_id: "future-laser-cutter",
      key: "job",
      removed: true,
      updated_at_unix_ms: 1730000005000,
    });
    expect(afterTombstone.length).toBe(2);

    // Out-of-order older delta must not overwrite a newer existing entry.
    const afterStaleDelta = applyStateWatchDelta(afterUpsert, {
      service_id: "future-laser-cutter",
      key: "job",
      removed: false,
      summary_state: "alert",
      payload: { summary: "Stale replay" },
      updated_at_unix_ms: 1730000002000,
    });
    expect(afterStaleDelta.find((e) => e.service_id === "future-laser-cutter")?.summary_state).toBe(
      "working",
    );

    const recovered = aggregateEcosystemState(
      stateEntriesToEcosystemSnapshots(afterTombstone, { excludeServiceIds: ["hardware"] }),
      { nowMs: 1730000006000, maxAgeMs: 60000 },
    );
    expect(recovered.avatar).toBe("idle");
    expect(recovered.activeSourceId).toBe("mux");
  });
});

describe("HardwareStateTableSnapshot schema validator", () => {
  it("validates a complete connected terminal + pad presence payload", () => {
    const res = validateHardwareStateTableSnapshot({
      terminal: {
        connected: true,
        port: "/dev/cu.usbmodem1101",
        firmware_version: "0.2.0",
        active_avatar: "working",
        pad_docked: true,
        serial_health: "healthy",
      },
      pad: {
        connected: true,
        transport: "vial_hid",
        vial_protocol_version: 9,
        hid_health: "healthy",
      },
      updated_at_unix_ms: 1730000100000,
    });

    expect(res.ok).toBe(true);
    if (!res.ok) return;
    expect(res.value.terminal.connected).toBe(true);
    expect(res.value.terminal.port).toBe("/dev/cu.usbmodem1101");
    expect(res.value.terminal.serial_health).toBe("healthy");
    expect(res.value.pad.vial_protocol_version).toBe(9);
    expect(res.value.pad.hid_health).toBe("healthy");
  });

  it("validates disconnected terminal + pad with null optional device metadata", () => {
    const res = validateHardwareStateTableSnapshot({
      terminal: {
        connected: false,
        port: null,
        firmware_version: null,
        active_avatar: null,
        pad_docked: false,
        serial_health: "disconnected",
      },
      pad: {
        connected: false,
        transport: "none",
        vial_protocol_version: null,
        hid_health: "disconnected",
      },
    });
    expect(res.ok).toBe(true);
  });

  it("rejects unknown keys, invalid enums, traversal ports, and bad types fail-closed", () => {
    const invalidPayloads: unknown[] = [
      null,
      [],
      {},
      {
        terminal: {
          connected: true,
          port: "/dev/../etc/passwd",
          firmware_version: "0.1.0",
          active_avatar: "idle",
          pad_docked: false,
          serial_health: "healthy",
        },
        pad: {
          connected: false,
          transport: "none",
          vial_protocol_version: null,
          hid_health: "disconnected",
        },
      },
      {
        terminal: {
          connected: true,
          port: "/dev/cu.usbmodem101",
          firmware_version: "0.1.0",
          active_avatar: "not_a_state",
          pad_docked: false,
          serial_health: "healthy",
        },
        pad: {
          connected: false,
          transport: "none",
          vial_protocol_version: null,
          hid_health: "disconnected",
        },
      },
      {
        terminal: {
          connected: true,
          port: "/dev/cu.usbmodem101",
          firmware_version: "0.1.0",
          active_avatar: "idle",
          pad_docked: false,
          serial_health: "healthy",
          extra_key: 1,
        },
        pad: {
          connected: false,
          transport: "none",
          vial_protocol_version: null,
          hid_health: "disconnected",
        },
      },
      {
        terminal: {
          connected: false,
          port: null,
          firmware_version: null,
          active_avatar: null,
          pad_docked: false,
          serial_health: "disconnected",
        },
        pad: {
          connected: true,
          transport: "vial_hid",
          vial_protocol_version: -1,
          hid_health: "healthy",
        },
      },
    ];

    for (const bad of invalidPayloads) {
      const res = validateHardwareStateTableSnapshot(bad);
      expect(res.ok, `expected rejection for ${JSON.stringify(bad)}`).toBe(false);
    }
  });
});

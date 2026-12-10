import { afterEach, describe, expect, it, vi } from "vitest";
import { BrokerTransport } from "../src/pad-hid-transport.js";
import { openBrowserWebSerialLink } from "../src/serial-adapter.js";

describe("Transport fault observability (RULE-025 / ADR-0017)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("logs late broker rejections instead of silently swallowing them when transactReport times out", async () => {
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    let rejectLateCall: ((reason: Error) => void) | null = null;

    let inTransact = false;
    const transport = new BrokerTransport({
      call: async (endpoint) => {
        if (!inTransact) {
          if (endpoint.endsWith("/vial_get_protocol_version")) {
            return { ok: true, connected: true, protocol_version: 9 };
          }
          if (endpoint.endsWith("/vial_get_layer_count")) {
            return { layer_count: 4 };
          }
        }
        return await new Promise<Record<string, unknown>>((_resolve, reject) => {
          rejectLateCall = reject;
        });
      },
    });

    const connected = await transport.connect();
    expect(connected.ok).toBe(true);
    inTransact = true;

    // 0x02 = VIA_CMD_GET_KEYBOARD_VALUE, 0x03 = VIA_KB_VALUE_SWITCH_MATRIX_STATE
    const packet = new Uint8Array(32);
    packet[0] = 0x02;
    packet[1] = 0x03;

    await expect(
      transport.transactReport(packet, () => true, 15),
    ).rejects.toThrow(/timed out/i);

    // Trigger late rejection after timeout won the race.
    expect(rejectLateCall).not.toBeNull();
    rejectLateCall!(new Error("broker socket closed"));
    await new Promise((resolve) => setTimeout(resolve, 10));

    expect(warnSpy).toHaveBeenCalledWith(
      expect.stringContaining("[owo-pad-hid] late broker rejection for command 0x2: broker socket closed"),
    );
  });

  it("logs queued WebSerial write failures while keeping subsequent writes unblocked", async () => {
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    const written: Uint8Array[] = [];
    let attempt = 0;

    const fakePort = {
      open: vi.fn(async () => {}),
      setSignals: vi.fn(async () => {}),
      close: vi.fn(async () => {}),
      readable: null,
      writable: {
        getWriter: () => ({
          write: async (chunk: Uint8Array) => {
            attempt += 1;
            if (attempt === 1) {
              throw new Error("transient USB stall");
            }
            written.push(chunk);
          },
          releaseLock: () => {},
        }),
      },
    };

    vi.stubGlobal("navigator", {
      serial: {
        requestPort: vi.fn(async () => fakePort),
      },
    });

    const link = await openBrowserWebSerialLink();

    await expect(link.write(new Uint8Array([1, 2]))).rejects.toThrow("transient USB stall");
    await link.write(new Uint8Array([3, 4]));

    expect(written).toHaveLength(1);
    expect(Array.from(written[0] ?? [])).toEqual([3, 4]);
    expect(warnSpy).toHaveBeenCalledWith(
      expect.stringContaining("[owo-serial] queued WebSerial write failed: transient USB stall"),
    );

    await link.close();
  });
});

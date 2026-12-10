import {
  OWO_USB_DEFAULT_BAUD_RATE,
  OWO_USB_ESPRESSIF_VENDOR_ID,
  VirtualOwoTerminal,
  type WireByteLink,
} from "@owo-workshop/protocol";

export interface WebSerialByteLink extends WireByteLink {
  readonly label: string;
  readonly isVirtual: boolean;
  onDisconnect(listener: () => void): () => void;
}

interface BrowserSerialPortLike {
  open(options: { baudRate: number }): Promise<void>;
  setSignals?(signals: { dataTerminalReady?: boolean; requestToSend?: boolean }): Promise<void>;
  readonly readable: ReadableStream<Uint8Array> | null;
  readonly writable: WritableStream<Uint8Array> | null;
  close(): Promise<void>;
}

interface BrowserSerialNavigatorLike {
  serial?: {
    requestPort(options?: { filters?: Array<{ usbVendorId?: number }> }): Promise<BrowserSerialPortLike>;
  };
}

export function isWebSerialSupported(): boolean {
  if (typeof navigator === "undefined") {
    return false;
  }
  return Boolean((navigator as unknown as BrowserSerialNavigatorLike).serial);
}

/** Virtual link wrapping VirtualOwoTerminal directly behind the WebSerial byte-stream seam (PROG-043). */
export class VirtualWebSerialLink implements WebSerialByteLink {
  public readonly label = "Virtual OwO Terminal S1-Audio (V3)";
  public readonly isVirtual = true;
  public readonly device: VirtualOwoTerminal;

  private readonly dataListeners = new Set<(chunk: Uint8Array) => void>();
  private readonly disconnectListeners = new Set<() => void>();
  private telemetryTimer: ReturnType<typeof setInterval> | null = null;
  private closed = false;

  public constructor(device: VirtualOwoTerminal) {
    this.device = device;
    this.telemetryTimer = setInterval(() => {
      if (this.closed) return;
      const telemetryWire = this.device.maybeEmitTelemetry();
      if (telemetryWire) {
        this.emitData(telemetryWire);
      }
    }, 40);
  }

  public onData(listener: (chunk: Uint8Array) => void): () => void {
    this.dataListeners.add(listener);
    return () => {
      this.dataListeners.delete(listener);
    };
  }

  public onDisconnect(listener: () => void): () => void {
    this.disconnectListeners.add(listener);
    return () => {
      this.disconnectListeners.delete(listener);
    };
  }

  public async write(bytes: Uint8Array): Promise<void> {
    if (this.closed) {
      throw new Error("Virtual serial link closed");
    }
    const responses = this.device.feedWireBytes(bytes);
    queueMicrotask(() => {
      for (const response of responses) {
        this.emitData(response);
      }
    });
  }

  public async close(): Promise<void> {
    if (this.closed) return;
    this.closed = true;
    if (this.telemetryTimer !== null) {
      clearInterval(this.telemetryTimer);
      this.telemetryTimer = null;
    }
    this.device.onDisconnect();
    for (const listener of this.disconnectListeners) {
      listener();
    }
  }

  private emitData(chunk: Uint8Array): void {
    for (const listener of this.dataListeners) {
      listener(chunk);
    }
  }
}

/**
 * Opens a real Chromium WebSerial CDC-ACM port (Hub Port 2) with DTR asserted (docs/PROTOCOL.md §2),
 * serialized write queueing so rapid slider events never collide on WritableStream locks,
 * and clean reader release awaiting before port.close().
 */
export async function openBrowserWebSerialLink(): Promise<WebSerialByteLink> {
  const serialApi = (navigator as unknown as BrowserSerialNavigatorLike).serial;
  if (!serialApi) {
    throw new Error("WebSerial is unavailable in this browser. Use Chromium (Chrome, Edge, or Brave).");
  }

  const port = await serialApi.requestPort({
    filters: [{ usbVendorId: OWO_USB_ESPRESSIF_VENDOR_ID }],
  });
  await port.open({ baudRate: OWO_USB_DEFAULT_BAUD_RATE });
  if (typeof port.setSignals === "function") {
    await port.setSignals({ dataTerminalReady: true });
  }

  const dataListeners = new Set<(chunk: Uint8Array) => void>();
  const disconnectListeners = new Set<() => void>();
  let closed = false;
  let reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  let writeQueue: Promise<void> = Promise.resolve();

  const readLoopPromise = (async (): Promise<void> => {
    if (!port.readable) return;
    reader = port.readable.getReader();
    try {
      while (!closed) {
        const result = await reader.read();
        if (result.done) {
          break;
        }
        if (result.value && result.value.length > 0) {
          for (const listener of dataListeners) {
            listener(result.value);
          }
        }
      }
    } catch {
      // Unplugging USB-C terminates the readable stream; notify disconnect listeners cleanly.
    } finally {
      try {
        reader.releaseLock();
      } catch {
        // Reader may already be released during explicit close.
      }
      reader = null;
      if (!closed) {
        closed = true;
        for (const listener of disconnectListeners) {
          listener();
        }
      }
    }
  })();

  return {
    label: "OwO Terminal USB-C (WebSerial)",
    isVirtual: false,
    onData(listener) {
      dataListeners.add(listener);
      return () => {
        dataListeners.delete(listener);
      };
    },
    onDisconnect(listener) {
      disconnectListeners.add(listener);
      return () => {
        disconnectListeners.delete(listener);
      };
    },
    write(bytes: Uint8Array): Promise<void> {
      const payloadCopy = new Uint8Array(bytes);
      const nextWrite = writeQueue.then(async () => {
        if (closed || !port.writable) {
          throw new Error("WebSerial port is not writable");
        }
        const writer = port.writable.getWriter();
        try {
          await writer.write(payloadCopy);
        } finally {
          writer.releaseLock();
        }
      });
      // Keep writeQueue unblocked for subsequent frames while logging write faults (RULE-025).
      writeQueue = nextWrite.catch((err: unknown) => {
        const reason = err instanceof Error ? err.message : String(err);
        console.warn(`[owo-serial] queued WebSerial write failed: ${reason}`);
      });
      return nextWrite;
    },
    async close(): Promise<void> {
      if (closed) return;
      closed = true;
      await writeQueue;
      if (reader) {
        try {
          await reader.cancel();
        } catch {
          // Ignore cancel error if port vanished.
        }
      }
      await readLoopPromise;
      try {
        await port.close();
      } catch {
        // Ignore OS teardown errors on already-unplugged CDC port.
      }
      for (const listener of disconnectListeners) {
        listener();
      }
    },
  };
}

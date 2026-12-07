import { OWO_USB_DEFAULT_BAUD_RATE } from "@owo-workshop/protocol";

export interface SerialPortCandidate {
  readonly path: string;
  readonly vendorId?: string;
  readonly productId?: string;
  readonly manufacturer?: string;
  readonly serialNumber?: string;
}

export interface SerialByteConnection {
  readonly path: string;
  isOpen(): boolean;
  onData(listener: (chunk: Uint8Array) => void): () => void;
  onClose(listener: () => void): () => void;
  write(bytes: Uint8Array): Promise<void>;
  close(): Promise<void>;
}

/** Transport seam sitting strictly at the raw USB serial byte stream (PROG-035, PROG-043). */
export interface SerialTransportProvider {
  listPorts(): Promise<readonly SerialPortCandidate[]>;
  openPort(portPath: string, baudRate?: number): Promise<SerialByteConnection>;
}

/** Real Node.js serialport adapter with full error listener wiring so USB unplug never crashes Node (RULE-025). */
export class NodeSerialTransportProvider implements SerialTransportProvider {
  public async listPorts(): Promise<readonly SerialPortCandidate[]> {
    const { SerialPort } = await import("serialport");
    const ports = await SerialPort.list();
    return ports.map((port) => ({
      path: port.path,
      vendorId: port.vendorId,
      productId: port.productId,
      manufacturer: port.manufacturer,
      serialNumber: port.serialNumber,
    }));
  }

  public async openPort(
    portPath: string,
    baudRate: number = OWO_USB_DEFAULT_BAUD_RATE,
  ): Promise<SerialByteConnection> {
    const { SerialPort } = await import("serialport");
    const port = new SerialPort({
      path: portPath,
      baudRate,
      autoOpen: false,
    });

    const closeListeners = new Set<() => void>();
    let closedNotified = false;
    const notifyClosed = (): void => {
      if (closedNotified) return;
      closedNotified = true;
      for (const listener of closeListeners) {
        listener();
      }
    };

    // Always attach error handler before open() so USB disconnects never throw Unhandled 'error' event.
    port.on("error", () => {
      if (port.isOpen) {
        port.close(() => {
          notifyClosed();
        });
      } else {
        notifyClosed();
      }
    });
    port.on("close", notifyClosed);

    await new Promise<void>((resolve, reject) => {
      port.open((openError) => {
        if (openError) {
          reject(openError);
          return;
        }
        port.set({ dtr: true }, (dtrError) => {
          if (dtrError) {
            port.close(() => reject(dtrError));
            return;
          }
          resolve();
        });
      });
    });

    return {
      path: portPath,
      isOpen: () => port.isOpen,
      onData(listener: (chunk: Uint8Array) => void): () => void {
        const wrapped = (buffer: Buffer): void => {
          listener(new Uint8Array(buffer.buffer, buffer.byteOffset, buffer.byteLength));
        };
        port.on("data", wrapped);
        return () => {
          port.off("data", wrapped);
        };
      },
      onClose(listener: () => void): () => void {
        closeListeners.add(listener);
        return () => {
          closeListeners.delete(listener);
        };
      },
      write(bytes: Uint8Array): Promise<void> {
        return new Promise<void>((resolve, reject) => {
          port.write(Buffer.from(bytes), (writeError) => {
            if (writeError) {
              reject(writeError);
              return;
            }
            port.drain((drainError) => {
              if (drainError) {
                reject(drainError);
                return;
              }
              resolve();
            });
          });
        });
      },
      close(): Promise<void> {
        if (!port.isOpen) {
          notifyClosed();
          return Promise.resolve();
        }
        return new Promise<void>((resolve) => {
          port.close(() => {
            notifyClosed();
            resolve();
          });
        });
      },
    };
  }
}

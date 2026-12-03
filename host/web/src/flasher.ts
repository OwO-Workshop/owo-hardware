import {
  OWO_USB_ESPRESSIF_VENDOR_ID,
  OWO_USB_SILABS_CP2102N_PRODUCT_ID,
  OWO_USB_SILABS_CP2102N_VENDOR_ID,
} from "@owo-terminal/protocol";
import { ESPLoader, Transport, type IEspLoaderTerminal } from "esptool-js";

export interface FlashFirmwareCallbacks {
  readonly onLog: (line: string) => void;
  readonly onProgress: (percent: number) => void;
}

export type LocalFirmwareValidationResult =
  | { readonly ok: true; readonly byteLength: number; readonly fileName: string }
  | { readonly ok: false; readonly message: string };

/** Maximum flash image size matching ESP32-S3-WROOM-1-N16R8 16 MiB Flash. */
export const ESP32_S3_MAX_FIRMWARE_BYTES = 16 * 1024 * 1024;
const ESP32_S3_FLASH_BAUDRATE = 460800;
const ESP32_S3_MERGED_IMAGE_ADDRESS = 0x0;

/**
 * Validates a user-selected local firmware binary before WebSerial flashing (zero-network air-gap safe).
 */
export function validateLocalFirmwareBinary(
  firmwareBytes: Uint8Array,
  fileName: string = "firmware.bin",
): LocalFirmwareValidationResult {
  const trimmedName = fileName.trim();
  if (!trimmedName.toLowerCase().endsWith(".bin")) {
    return {
      ok: false,
      message: `Unsupported firmware file "${trimmedName || "(unnamed)"}". Select a compiled .bin image.`,
    };
  }
  if (firmwareBytes.length === 0) {
    return { ok: false, message: "Firmware binary is empty." };
  }
  if (firmwareBytes.length > ESP32_S3_MAX_FIRMWARE_BYTES) {
    return {
      ok: false,
      message: `Firmware binary (${firmwareBytes.length} bytes) exceeds ESP32-S3 16 MiB flash limit.`,
    };
  }
  return { ok: true, byteLength: firmwareBytes.length, fileName: trimmedName };
}

/**
 * Flashes an ESP32-S3 merged firmware .bin image via esptool-js over Hub Port 3
 * (Silicon Labs CP2102N Unbrickable Auto-Reset, VID 0x10C4 / PID 0xEA60).
 */
export async function flashFirmwareViaWebSerial(
  firmwareBytes: Uint8Array,
  flashAddress: number = ESP32_S3_MERGED_IMAGE_ADDRESS,
  callbacks: FlashFirmwareCallbacks,
): Promise<{ readonly ok: true; readonly chipName: string } | { readonly ok: false; readonly message: string }> {
  type EspTransportPort = ConstructorParameters<typeof Transport>[0];
  const nav = navigator as unknown as {
    serial?: {
      requestPort(options: { filters: Array<{ usbVendorId: number; usbProductId?: number }> }): Promise<EspTransportPort>;
    };
  };
  if (!nav.serial) {
    return {
      ok: false,
      message: "WebSerial is unavailable in this browser. Use Chromium to flash over CP2102N Port 3.",
    };
  }

  const validation = validateLocalFirmwareBinary(firmwareBytes);
  if (!validation.ok) {
    return validation;
  }

  let transport: Transport | null = null;
  try {
    callbacks.onLog("Select the OwO Terminal CP2102N (Port 3) or ESP32-S3 serial port...");
    const port = await nav.serial.requestPort({
      filters: [
        {
          usbVendorId: OWO_USB_SILABS_CP2102N_VENDOR_ID,
          usbProductId: OWO_USB_SILABS_CP2102N_PRODUCT_ID,
        },
        { usbVendorId: OWO_USB_ESPRESSIF_VENDOR_ID },
      ],
    });

    transport = new Transport(port, false);
    const terminal: IEspLoaderTerminal = {
      clean: () => undefined,
      writeLine: (line: string) => callbacks.onLog(line),
      write: (text: string) => {
        const trimmed = text.trim();
        if (trimmed.length > 0) callbacks.onLog(trimmed);
      },
    };

    const loader = new ESPLoader({
      transport,
      baudrate: ESP32_S3_FLASH_BAUDRATE,
      romBaudrate: 115200,
      terminal,
    });

    callbacks.onLog("Triggering CP2102N DTR/RTS Unbrickable Auto-Reset...");
    const chipName = await loader.main();
    callbacks.onLog(`Connected to ${chipName}. Writing ${firmwareBytes.length} bytes @ 0x${flashAddress.toString(16)}...`);

    await loader.writeFlash({
      fileArray: [{ data: firmwareBytes, address: flashAddress }],
      flashSize: "16MB",
      flashMode: "qio",
      flashFreq: "80m",
      eraseAll: false,
      compress: true,
      reportProgress: (_fileIndex, written, total) => {
        if (total > 0) {
          callbacks.onProgress(Math.min(100, Math.round((written / total) * 100)));
        }
      },
    });

    callbacks.onLog("Flash complete — performing hard reset...");
    await loader.after("hard_reset");
    callbacks.onProgress(100);
    return { ok: true, chipName };
  } catch (flashError) {
    const message = flashError instanceof Error ? flashError.message : String(flashError);
    callbacks.onLog(`Flash error: ${message}`);
    return { ok: false, message };
  } finally {
    if (transport) {
      try {
        await transport.disconnect();
      } catch {
        // Ignore disconnect cleanup error after reset.
      }
    }
  }
}

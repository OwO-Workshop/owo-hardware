import {
  OWO_USB_ESPRESSIF_VENDOR_ID,
  OWO_USB_SILABS_CP2102N_PRODUCT_ID,
  OWO_USB_SILABS_CP2102N_VENDOR_ID,
} from "@owo-workshop/protocol";
import { ESPLoader, Transport, type IEspLoaderTerminal } from "esptool-js";

export interface FlashFirmwareCallbacks {
  readonly onLog: (line: string) => void;
  readonly onProgress: (percent: number) => void;
}

export const LOCAL_FIRMWARE_ERROR_CODE = {
  INVALID_EXTENSION: "INVALID_EXTENSION",
  INVALID_FILENAME: "INVALID_FILENAME",
  EMPTY_BINARY: "EMPTY_BINARY",
  TOO_LARGE: "TOO_LARGE",
  INVALID_FLASH_ADDRESS: "INVALID_FLASH_ADDRESS",
} as const;

export type LocalFirmwareErrorCode =
  (typeof LOCAL_FIRMWARE_ERROR_CODE)[keyof typeof LOCAL_FIRMWARE_ERROR_CODE];

export type LocalFirmwareValidationResult =
  | { readonly ok: true; readonly byteLength: number; readonly fileName: string }
  | { readonly ok: false; readonly code: LocalFirmwareErrorCode; readonly message: string };

/** Maximum flash image size matching ESP32-S3-WROOM-1-N16R8 16 MiB Flash. */
export const ESP32_S3_MAX_FIRMWARE_BYTES = 16 * 1024 * 1024;
const ESP32_S3_FLASH_BAUDRATE = 460800;
const ESP32_S3_MERGED_IMAGE_ADDRESS = 0x0;
const CONTROL_OR_PATH_SEPARATOR_PATTERN = /[\u0000-\u001f\u007f/\\]/;

/**
 * Validates firmware filename and byte length before allocating an ArrayBuffer in RAM (PROG-064).
 */
export function validateLocalFirmwareMetadata(
  fileName: string,
  byteLength: number,
): LocalFirmwareValidationResult {
  const trimmedName = fileName.trim();
  if (trimmedName.length === 0 || CONTROL_OR_PATH_SEPARATOR_PATTERN.test(trimmedName)) {
    return {
      ok: false,
      code: LOCAL_FIRMWARE_ERROR_CODE.INVALID_FILENAME,
      message: "Firmware filename must not be empty or contain control characters or path separators.",
    };
  }
  const lowerName = trimmedName.toLowerCase();
  if (!lowerName.endsWith(".bin") || trimmedName.length <= ".bin".length) {
    return {
      ok: false,
      code: LOCAL_FIRMWARE_ERROR_CODE.INVALID_EXTENSION,
      message: `Unsupported firmware file "${trimmedName}". Select a compiled .bin image.`,
    };
  }
  if (!Number.isInteger(byteLength) || byteLength <= 0) {
    return {
      ok: false,
      code: LOCAL_FIRMWARE_ERROR_CODE.EMPTY_BINARY,
      message: "Firmware binary is empty.",
    };
  }
  if (byteLength > ESP32_S3_MAX_FIRMWARE_BYTES) {
    return {
      ok: false,
      code: LOCAL_FIRMWARE_ERROR_CODE.TOO_LARGE,
      message: `Firmware binary (${byteLength} bytes) exceeds ESP32-S3 16 MiB flash limit.`,
    };
  }
  return { ok: true, byteLength, fileName: trimmedName };
}

/**
 * Validates a user-selected local firmware binary before WebSerial flashing (zero-network air-gap safe).
 */
export function validateLocalFirmwareBinary(
  firmwareBytes: Uint8Array,
  fileName: string = "firmware.bin",
): LocalFirmwareValidationResult {
  return validateLocalFirmwareMetadata(fileName, firmwareBytes.length);
}

/**
 * Validates that the target flash offset and payload length stay inside ESP32-S3 16 MiB Flash.
 */
export function validateFlashAddressBounds(
  flashAddress: number,
  byteLength: number,
): { readonly ok: true } | { readonly ok: false; readonly code: LocalFirmwareErrorCode; readonly message: string } {
  if (
    !Number.isInteger(flashAddress) ||
    flashAddress < 0 ||
    flashAddress + byteLength > ESP32_S3_MAX_FIRMWARE_BYTES
  ) {
    return {
      ok: false,
      code: LOCAL_FIRMWARE_ERROR_CODE.INVALID_FLASH_ADDRESS,
      message: `Flash range [0x${Math.max(0, flashAddress).toString(16)}..+${byteLength}] exceeds ESP32-S3 16 MiB flash bounds.`,
    };
  }
  return { ok: true };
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
  const validation = validateLocalFirmwareBinary(firmwareBytes);
  if (!validation.ok) {
    return { ok: false, message: validation.message };
  }
  const boundsCheck = validateFlashAddressBounds(flashAddress, firmwareBytes.length);
  if (!boundsCheck.ok) {
    return { ok: false, message: boundsCheck.message };
  }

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
    try {
      callbacks.onLog(`Flash error: ${message}`);
    } catch {
      // Never mask the returned error if log UI throws.
    }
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

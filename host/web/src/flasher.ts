import {
  OWO_USB_ESPRESSIF_VENDOR_ID,
  OWO_USB_SILABS_CP2102N_PRODUCT_ID,
  OWO_USB_SILABS_CP2102N_VENDOR_ID,
} from "@owo-terminal/protocol";
import { ESPLoader, Transport, type IEspLoaderTerminal } from "esptool-js";

export interface FirmwareReleaseSummary {
  readonly tagName: string;
  readonly publishedAt: string;
  readonly binaryAssetUrl: string | null;
  readonly binaryAssetName: string | null;
  readonly htmlUrl: string;
}

export interface FlashFirmwareCallbacks {
  readonly onLog: (line: string) => void;
  readonly onProgress: (percent: number) => void;
}

const GITHUB_LATEST_RELEASE_URL =
  "https://api.github.com/repos/constdecimalserrno/owo-terminal/releases/latest";
const ESP32_S3_FLASH_BAUDRATE = 460800;
const ESP32_S3_MERGED_IMAGE_ADDRESS = 0x0;

/** Queries GitHub Releases for the latest OwO Terminal firmware .bin asset (no secrets, public API). */
export async function fetchLatestFirmwareRelease(): Promise<
  { readonly ok: true; readonly release: FirmwareReleaseSummary } | { readonly ok: false; readonly message: string }
> {
  try {
    const response = await fetch(GITHUB_LATEST_RELEASE_URL, {
      headers: { Accept: "application/vnd.github+json" },
    });
    if (!response.ok) {
      return {
        ok: false,
        message:
          response.status === 404
            ? "No GitHub Release published yet — load a local .bin image below to flash."
            : `GitHub Releases returned HTTP ${response.status}.`,
      };
    }

    const payload = (await response.json()) as {
      tag_name?: string;
      published_at?: string;
      html_url?: string;
      assets?: Array<{ name?: string; browser_download_url?: string }>;
    };
    const binAsset = (payload.assets ?? []).find((asset) =>
      typeof asset.name === "string" && asset.name.endsWith(".bin"),
    );
    return {
      ok: true,
      release: {
        tagName: payload.tag_name ?? "unknown",
        publishedAt: payload.published_at ?? "",
        binaryAssetUrl: binAsset?.browser_download_url ?? null,
        binaryAssetName: binAsset?.name ?? null,
        htmlUrl: payload.html_url ?? "https://github.com/constdecimalserrno/owo-terminal/releases",
      },
    };
  } catch (fetchError) {
    const message = fetchError instanceof Error ? fetchError.message : String(fetchError);
    return { ok: false, message: `Unable to query GitHub Releases: ${message}` };
  }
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
  if (firmwareBytes.length === 0) {
    return { ok: false, message: "Firmware binary is empty." };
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

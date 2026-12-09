import { OWO_FACTORY_WIPE_CONFIRM_TOKEN } from "@owo-workshop/protocol";
import {
  flashFirmwareViaWebSerial,
  validateLocalFirmwareBinary,
  validateLocalFirmwareMetadata,
} from "../flasher.js";
import type { OwoTerminalController, TerminalUiState } from "../terminal-controller.js";
import { requireElement, showToast } from "./dom.js";

export interface DiagnosticsSummary {
  readonly hw: string;
  readonly fw: string;
  readonly rail: string;
  readonly dsp: string;
  readonly flash: string;
  readonly dock: string;
}

/** Builds the System diagnostics readout matching locked ADR-0011 + ADR-0012 (5-pin resistive POGO_DOCK_ID). */
export function buildDiagnosticsSummary(state: TerminalUiState): DiagnosticsSummary {
  const info = state.deviceInfo;
  return {
    hw: info?.hw_rev ?? "S1-Audio V3",
    fw: info?.fw_version ?? "0.1.0",
    rail: state.audioRailReady ? "TPS2553 Ready" : "Fault / Off",
    dsp: `${info?.audio_hpf_hz ?? 300} Hz HPF · ${info?.audio_gain_db ?? 6} dB`,
    flash: `${info?.free_storage_kb ?? 9800} KiB`,
    dock: state.padDocked ? "Docked (5-pin ID)" : "Detached",
  };
}

export interface SystemPanelController {
  render(state: TerminalUiState): void;
}

export function mountSystemPanel(deps: {
  readonly terminalController: OwoTerminalController;
}): SystemPanelController {
  const { terminalController } = deps;
  const diagValueElements = new Map<keyof DiagnosticsSummary, HTMLElement>();
  let loadedFirmwareBytes: Uint8Array | null = null;
  let loadedFirmwareLabel = "";
  let loadGeneration = 0;
  let isFlashing = false;

  const diagList = requireElement<HTMLDListElement>("diagnostics-list");
  diagList.replaceChildren();
  const diagKeys: readonly [keyof DiagnosticsSummary, string][] = [
    ["hw", "Hardware rev"],
    ["fw", "Firmware"],
    ["rail", "Audio rail"],
    ["dsp", "Audio DSP"],
    ["flash", "Flash free"],
    ["dock", "OwO Pad dock"],
  ];
  for (const [id, label] of diagKeys) {
    const wrapper = document.createElement("div");
    wrapper.className = "diag-item";
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    diagValueElements.set(id, dd);
    wrapper.append(dt, dd);
    diagList.appendChild(wrapper);
  }

  requireElement<HTMLButtonElement>("refresh-info-btn").addEventListener("click", () => {
    void terminalController.refreshDeviceState().then((res) => {
      if (!res.ok) showToast(res.error.message, true);
      else showToast("Diagnostics refreshed");
    });
  });

  requireElement<HTMLButtonElement>("save-wifi-btn").addEventListener("click", () => {
    const ssid = requireElement<HTMLInputElement>("wifi-ssid").value.trim();
    const password = requireElement<HTMLInputElement>("wifi-password").value;
    if (ssid.length === 0) {
      showToast("Enter a Wi-Fi SSID or use Clear Wi-Fi.", true);
      return;
    }
    void terminalController
      .updateConfig({ wifiSsid: ssid, wifiPassword: password, wifiEnabled: true })
      .then((res) => {
        if (!res.ok) showToast(res.error.message, true);
        else {
          requireElement<HTMLInputElement>("wifi-password").value = "";
          showToast("Wi-Fi credentials saved (write-only)");
        }
      });
  });

  requireElement<HTMLButtonElement>("clear-wifi-btn").addEventListener("click", () => {
    void terminalController.updateConfig({ wifiSsid: "", wifiEnabled: false }).then((res) => {
      if (!res.ok) showToast(res.error.message, true);
      else showToast("Wi-Fi credentials cleared");
    });
  });

  const flashBtn = requireElement<HTMLButtonElement>("flash-firmware-btn");
  const releaseSummary = requireElement<HTMLParagraphElement>("release-summary");
  const flashLog = requireElement<HTMLPreElement>("flash-log");
  const flashProgressText = requireElement<HTMLSpanElement>("flash-progress-text");

  const syncFlashButtonState = (): void => {
    flashBtn.disabled = isFlashing || loadedFirmwareBytes === null;
  };

  const appendFlashLog = (line: string): void => {
    flashLog.textContent = `${flashLog.textContent}\n${line}`.trim();
    flashLog.scrollTop = flashLog.scrollHeight;
  };

  requireElement<HTMLInputElement>("firmware-bin-input").addEventListener("change", (event) => {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = "";
    if (!file) return;

    loadGeneration += 1;
    const currentGeneration = loadGeneration;
    loadedFirmwareBytes = null;
    loadedFirmwareLabel = "";
    syncFlashButtonState();

    // Reject invalid extensions and oversized files before reading bytes into RAM (PROG-064).
    const preflight = validateLocalFirmwareMetadata(file.name, file.size);
    if (!preflight.ok) {
      releaseSummary.textContent = preflight.message;
      showToast(preflight.message, true);
      return;
    }

    releaseSummary.textContent = `Reading ${preflight.fileName}...`;
    void file
      .arrayBuffer()
      .then((buf) => {
        if (currentGeneration !== loadGeneration) return;
        const candidateBytes = new Uint8Array(buf);
        const validation = validateLocalFirmwareBinary(candidateBytes, file.name);
        if (!validation.ok) {
          releaseSummary.textContent = validation.message;
          showToast(validation.message, true);
          return;
        }
        loadedFirmwareBytes = candidateBytes;
        loadedFirmwareLabel = validation.fileName;
        syncFlashButtonState();
        releaseSummary.textContent = `Loaded local binary ${validation.fileName} (${validation.byteLength} bytes).`;
      })
      .catch((readError: unknown) => {
        if (currentGeneration !== loadGeneration) return;
        loadedFirmwareBytes = null;
        loadedFirmwareLabel = "";
        syncFlashButtonState();
        const message = readError instanceof Error ? readError.message : String(readError);
        releaseSummary.textContent = `Failed to read binary: ${message}`;
        showToast(`Could not read firmware .bin: ${message}`, true);
      });
  });

  flashBtn.addEventListener("click", () => {
    if (isFlashing || !loadedFirmwareBytes) return;
    const firmwareToFlash = loadedFirmwareBytes;
    const labelToFlash = loadedFirmwareLabel;
    isFlashing = true;
    syncFlashButtonState();
    flashLog.textContent = `Starting esptool-js flash for ${labelToFlash}...`;
    void flashFirmwareViaWebSerial(firmwareToFlash, 0x0, {
      onLog: appendFlashLog,
      onProgress: (percent) => {
        flashProgressText.textContent = `${percent}%`;
      },
    })
      .then((res) => {
        if (!res.ok) showToast(res.message, true);
        else showToast(`Flashed ${res.chipName} successfully`);
      })
      .catch((unexpectedError: unknown) => {
        const message = unexpectedError instanceof Error ? unexpectedError.message : String(unexpectedError);
        showToast(`Flash failed: ${message}`, true);
      })
      .finally(() => {
        isFlashing = false;
        syncFlashButtonState();
      });
  });

  const wipeModal = requireElement<HTMLDivElement>("wipe-modal");
  const wipeInput = requireElement<HTMLInputElement>("wipe-confirm-input");
  const executeWipeBtn = requireElement<HTMLButtonElement>("execute-wipe-btn");
  const wipeFeedback = requireElement<HTMLParagraphElement>("wipe-modal-feedback");

  const closeWipeModal = (): void => {
    wipeModal.hidden = true;
    wipeInput.value = "";
    executeWipeBtn.disabled = true;
    wipeFeedback.textContent = "";
  };

  requireElement<HTMLButtonElement>("open-wipe-modal-btn").addEventListener("click", () => {
    wipeModal.hidden = false;
    wipeInput.focus();
  });

  requireElement<HTMLButtonElement>("cancel-wipe-btn").addEventListener("click", closeWipeModal);
  wipeInput.addEventListener("input", () => {
    executeWipeBtn.disabled = wipeInput.value.trim() !== OWO_FACTORY_WIPE_CONFIRM_TOKEN;
  });

  executeWipeBtn.addEventListener("click", () => {
    wipeFeedback.textContent = "Muting audio, erasing NVS & Flash assets, rebooting...";
    executeWipeBtn.disabled = true;
    void terminalController.factoryWipe(wipeInput.value.trim()).then((res) => {
      if (!res.ok) {
        wipeFeedback.textContent = res.error.message;
        executeWipeBtn.disabled = false;
        showToast(res.error.message, true);
        return;
      }
      closeWipeModal();
      showToast("Factory Wipe complete — restored to gift-ready stock defaults");
    });
  });

  return {
    render(state: TerminalUiState): void {
      requireElement<HTMLSpanElement>("wifi-status-text").textContent = state.wifiConfigured
        ? state.wifiEnabled
          ? "Configured · Enabled"
          : "Configured · Off"
        : "Disabled";

      const diagUpdates = buildDiagnosticsSummary(state);
      for (const [id, text] of Object.entries(diagUpdates) as [keyof DiagnosticsSummary, string][]) {
        const el = diagValueElements.get(id);
        if (el && el.textContent !== text) {
          el.textContent = text;
        }
      }
    },
  };
}

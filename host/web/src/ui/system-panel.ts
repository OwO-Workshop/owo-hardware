import { OWO_FACTORY_WIPE_CONFIRM_TOKEN } from "@owo-terminal/protocol";
import { fetchLatestFirmwareRelease, flashFirmwareViaWebSerial } from "../flasher.js";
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

  const diagList = requireElement<HTMLDListElement>("diagnostics-list");
  diagList.innerHTML = "";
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
  const releaseLink = requireElement<HTMLAnchorElement>("release-download-link");
  const flashLog = requireElement<HTMLPreElement>("flash-log");
  const flashProgressText = requireElement<HTMLSpanElement>("flash-progress-text");

  const appendFlashLog = (line: string): void => {
    flashLog.textContent = `${flashLog.textContent}\n${line}`.trim();
    flashLog.scrollTop = flashLog.scrollHeight;
  };

  requireElement<HTMLButtonElement>("check-release-btn").addEventListener("click", () => {
    releaseSummary.textContent = "Checking GitHub Releases...";
    releaseLink.hidden = true;
    void fetchLatestFirmwareRelease().then((result) => {
      if (!result.ok) {
        releaseSummary.textContent = result.message;
        return;
      }
      if (!result.release.binaryAssetUrl) {
        releaseSummary.textContent = `Release ${result.release.tagName} has no .bin asset; load a local .bin below.`;
        return;
      }
      releaseSummary.textContent = `Latest release ${result.release.tagName} (${result.release.binaryAssetName}). Download below, then pick it with "Load local .bin".`;
      releaseLink.href = result.release.binaryAssetUrl;
      releaseLink.textContent = `Download ${result.release.binaryAssetName ?? result.release.tagName}`;
      releaseLink.hidden = false;
    });
  });

  requireElement<HTMLInputElement>("firmware-bin-input").addEventListener("change", (event) => {
    const file = (event.target as HTMLInputElement).files?.[0];
    if (!file) return;
    void file
      .arrayBuffer()
      .then((buf) => {
        loadedFirmwareBytes = new Uint8Array(buf);
        loadedFirmwareLabel = file.name;
        flashBtn.disabled = false;
        releaseSummary.textContent = `Loaded local binary ${file.name} (${loadedFirmwareBytes.length} bytes).`;
      })
      .catch((readError: unknown) => {
        const message = readError instanceof Error ? readError.message : String(readError);
        releaseSummary.textContent = `Failed to read binary: ${message}`;
        showToast(`Could not read firmware .bin: ${message}`, true);
      });
  });

  flashBtn.addEventListener("click", () => {
    if (!loadedFirmwareBytes) return;
    flashBtn.disabled = true;
    flashLog.textContent = `Starting esptool-js flash for ${loadedFirmwareLabel}...`;
    void flashFirmwareViaWebSerial(loadedFirmwareBytes, 0x0, {
      onLog: appendFlashLog,
      onProgress: (percent) => {
        flashProgressText.textContent = `${percent}%`;
      },
    }).then((res) => {
      flashBtn.disabled = false;
      if (!res.ok) showToast(res.message, true);
      else showToast(`Flashed ${res.chipName} successfully`);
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

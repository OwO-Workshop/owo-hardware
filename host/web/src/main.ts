import "../../../.owo-spec/tokens/tokens.css";
import "../../../.owo-spec/themes/themes.css";
import "./styles.css";
import { OWO_AVATAR_ACCENT_HEX } from "@owo-workshop/protocol";
import { OwODigitalTwinScene } from "./digital-twin.js";
import { BrowserFoleyPreviewer } from "./foley-audio-preview.js";
import { OwOPadController } from "./pad-controller.js";
import { isWebSerialSupported } from "./serial-adapter.js";
import { OwoTerminalController, type TerminalUiState } from "./terminal-controller.js";
import { initializeThemeSwitcher } from "./theme.js";
import { CAMERA_PRESETS, type CameraPreset } from "./twin-state.js";
import { mountDisplayPanel } from "./ui/display-panel.js";
import { initializeTabs, requireElement, showToast } from "./ui/dom.js";
import { mountFoleyPanel } from "./ui/foley-panel.js";
import { mountPadPanel } from "./ui/pad-panel.js";
import { mountRgbPanel } from "./ui/rgb-panel.js";
import { mountSystemPanel } from "./ui/system-panel.js";

function renderStageAndTopbar(state: TerminalUiState): void {
  const effectiveGlow =
    state.rgbMode === "follow_avatar" ? OWO_AVATAR_ACCENT_HEX[state.activeAvatar] : state.rgbColor;
  document.documentElement.style.setProperty("--rim-glow", effectiveGlow);

  const badge = requireElement<HTMLSpanElement>("connection-badge");
  const connectBtn = requireElement<HTMLButtonElement>("connect-terminal-btn");
  const disconnectBtn = requireElement<HTMLButtonElement>("disconnect-terminal-btn");

  if (state.connectionMode === "webserial") {
    badge.textContent = "USB-C Connected";
    badge.className = "status-pill status-pill--connected";
    connectBtn.hidden = true;
    disconnectBtn.hidden = false;
  } else if (state.connectionMode === "virtual") {
    badge.textContent = "Offline Preview";
    badge.className = "status-pill status-pill--virtual";
    connectBtn.hidden = false;
    disconnectBtn.hidden = true;
  } else {
    badge.textContent = "Disconnected";
    badge.className = "status-pill";
    connectBtn.hidden = false;
    disconnectBtn.hidden = true;
  }

  requireElement<HTMLButtonElement>("dock-toggle-btn").textContent = state.padDocked
    ? "Pad: Docked"
    : "Pad: Detached";
  requireElement<HTMLSpanElement>("telemetry-envelope").textContent = state.padDocked
    ? "78×107×50 mm"
    : "78×67×50 + Pad";
  requireElement<HTMLSpanElement>("telemetry-rgb").textContent = `${state.rgbEstMa} / ${state.rgbCapMa} mA`;
  requireElement<HTMLSpanElement>("telemetry-audio").textContent = state.audioMuted
    ? "300 Hz HPF · Muted"
    : `300 Hz HPF · ${state.audioVolume}%`;
  requireElement<HTMLSpanElement>("telemetry-wire").textContent = state.lastWireStatus;
}

function mountCameraPresets(twin: OwODigitalTwinScene): void {
  const cameraContainer = requireElement<HTMLDivElement>("camera-presets");
  cameraContainer.replaceChildren();
  const cameraButtons = new Map<CameraPreset["id"], HTMLButtonElement>();
  let activeCameraPreset: CameraPreset["id"] = "hero";

  for (const preset of CAMERA_PRESETS) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `segmented-btn${preset.id === activeCameraPreset ? " is-active" : ""}`;
    button.textContent = preset.label;
    button.addEventListener("click", () => {
      activeCameraPreset = preset.id;
      twin.setCameraPreset(preset.id);
      for (const [id, btn] of cameraButtons.entries()) {
        btn.classList.toggle("is-active", id === activeCameraPreset);
      }
    });
    cameraButtons.set(preset.id, button);
    cameraContainer.appendChild(button);
  }
}

async function bootstrap(): Promise<void> {
  const disposeThemeSwitcher = initializeThemeSwitcher();
  const workbenchEl = document.querySelector<HTMLElement>(".workbench");
  const webViewerMount = requireElement<HTMLDivElement>("web-viewer-mount");
  let viewerShellPromise: Promise<import("./viewer/viewer-shell.js").HardwareViewerShell> | null =
    null;

  const ensureWebViewerMounted = (hash: string): void => {
    if (!viewerShellPromise) {
      viewerShellPromise = import("./viewer/viewer-shell.js").then(
        ({ HardwareViewerShell, parseViewerHashParams }) =>
          new HardwareViewerShell({
            container: webViewerMount,
            assetBaseUrl: "./assets/viewer",
            initialParams: parseViewerHashParams(hash),
            onError: (err) => showToast(err instanceof Error ? err.message : String(err), true),
          }),
      );
      return;
    }
    void Promise.all([viewerShellPromise, import("./viewer/viewer-shell.js")]).then(
      ([shell, { parseViewerHashParams }]) => {
        const params = parseViewerHashParams(hash);
        if (Object.keys(params).length > 0) {
          void shell.ready().then(() => shell.applyHashParams(params));
        }
      },
    );
  };

  const disposeTabs = initializeTabs({
    onTabChange: (tab) => {
      workbenchEl?.classList.toggle("workbench--viewer", tab === "viewer");
      if (tab === "viewer") {
        ensureWebViewerMounted(window.location.hash);
      }
    },
  });

  const terminalController = new OwoTerminalController();
  const padController = new OwOPadController();
  const foleyPreviewer = new BrowserFoleyPreviewer();

  const syncPadRgb = (): void => {
    const termState = terminalController.getState();
    const effectiveColor =
      termState.rgbMode === "follow_avatar"
        ? OWO_AVATAR_ACCENT_HEX[termState.activeAvatar]
        : termState.rgbColor;
    void padController
      .syncRgbFromTerminal({
        mode: termState.rgbMode,
        color: effectiveColor,
        brightness: termState.rgbBrightness,
        speed: termState.rgbSpeed,
        activeAvatar: termState.activeAvatar,
      })
      .then((res) => {
        if (!res.ok) showToast(res.message, true);
        else showToast("Synced coplanar Diffuser Rim glow to OwO Pad");
      });
  };

  const displayPanel = mountDisplayPanel({ terminalController, foleyPreviewer });
  const foleyPanel = mountFoleyPanel({ terminalController, foleyPreviewer });
  const rgbPanel = mountRgbPanel({ terminalController, onSyncPadRgb: syncPadRgb });
  const padPanel = mountPadPanel({ padController, onSyncPadRgb: syncPadRgb });
  const systemPanel = mountSystemPanel({ terminalController });

  const viewport = requireElement<HTMLDivElement>("twin-viewport");
  const twin = new OwODigitalTwinScene(viewport, {
    onKeycapPressChange: (keyIndex, pressed) => {
      padPanel.selectKey(keyIndex);
      padController.setKeyPressed(keyIndex, pressed);
    },
  });
  mountCameraPresets(twin);

  requireElement<HTMLButtonElement>("connect-terminal-btn").addEventListener("click", () => {
    if (!isWebSerialSupported()) {
      showToast("WebSerial requires Chromium (Chrome, Edge, or Brave). Staying in Offline Preview.", true);
      return;
    }
    void terminalController.connectWebSerial().then((result) => {
      if (!result.ok) {
        showToast(result.error.message, true);
        if (terminalController.getState().connectionMode === "disconnected") {
          void terminalController.connectVirtual();
        }
        return;
      }
      showToast(`Connected to ${result.value.hw_rev}`);
    });
  });

  requireElement<HTMLButtonElement>("disconnect-terminal-btn").addEventListener("click", () => {
    void terminalController.connectVirtual().then((res) => {
      if (res.ok) showToast("Returned to Offline Preview mode");
      else showToast(res.error.message, true);
    });
  });

  requireElement<HTMLButtonElement>("dock-toggle-btn").addEventListener("click", () => {
    terminalController.setVirtualPadDocked(!terminalController.getState().padDocked);
  });

  terminalController.subscribe((termState) => {
    renderStageAndTopbar(termState);
    displayPanel.render(termState);
    foleyPanel.render(termState);
    rgbPanel.render(termState);
    systemPanel.render(termState);
    twin.updateStates(termState, padController.getState());
  });

  padController.subscribe((padState) => {
    padPanel.render(padState);
    twin.updateStates(terminalController.getState(), padState);
  });

  const virtualBoot = await terminalController.connectVirtual();
  if (!virtualBoot.ok) {
    showToast(virtualBoot.error.message, true);
  }

  window.addEventListener("beforeunload", () => {
    disposeThemeSwitcher();
    disposeTabs();
    rgbPanel.dispose();
    twin.dispose();
    if (viewerShellPromise) {
      void viewerShellPromise.then((shell) => shell.dispose());
    }
  });
}

void bootstrap().catch((bootError: unknown) => {
  const message = bootError instanceof Error ? bootError.message : String(bootError);
  try {
    showToast(`OwO Hardware configurator failed to initialize: ${message}`, true);
  } catch {
    console.error("OwO Hardware configurator failed to initialize:", bootError);
  }
});

import "./styles.css";
import {
  OWO_AVATAR_ACCENT_HEX,
  OWO_AVATAR_STATES,
  OWO_BUILTIN_FOLEY_CLIPS,
  OWO_FACTORY_WIPE_CONFIRM_TOKEN,
  OWO_PAD_RGB_HARD_MAX_CAP_MA,
  OWO_RGB_MODES,
  synthesizeMonoPcm16Wav,
  type OwoAvatarState,
  type OwoRgbMode,
} from "@owo-terminal/protocol";
import { OwODigitalTwinScene } from "./digital-twin.js";
import { fetchLatestFirmwareRelease, flashFirmwareViaWebSerial } from "./flasher.js";
import { BrowserFoleyPreviewer } from "./foley-audio-preview.js";
import {
  OwOPadController,
  PAD_COMMON_KEYCODES,
  isWebHidSupported,
  type OwOPadState,
} from "./pad-controller.js";
import { isWebSerialSupported } from "./serial-adapter.js";
import { OwoTerminalController, type TerminalUiState } from "./terminal-controller.js";
import { CAMERA_PRESETS, type CameraPreset } from "./twin-state.js";

function requireElement<T extends HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) {
    throw new Error(`Missing required DOM element #${id}`);
  }
  return el as T;
}

function setInputValueIfUnfocused(input: HTMLInputElement, nextValue: string): void {
  if (document.activeElement !== input && input.value !== nextValue) {
    input.value = nextValue;
  }
}

const terminalController = new OwoTerminalController();
const padController = new OwOPadController();
const foleyPreviewer = new BrowserFoleyPreviewer();

let selectedPadKeyIndex: 0 | 1 | 2 = 0;
let activeCameraPreset: CameraPreset["id"] = "hero";
let loadedFirmwareBytes: Uint8Array | null = null;
let loadedFirmwareLabel = "";
let lastRenderedAssetsSignature = "";
let lastSelectedPadBindingSignature = "";

const avatarButtons = new Map<OwoAvatarState, HTMLButtonElement>();
const stockFoleyButtons = new Map<string, HTMLButtonElement>();
const rgbModeButtons = new Map<OwoRgbMode, HTMLButtonElement>();
const cameraButtons = new Map<CameraPreset["id"], HTMLButtonElement>();
const padLayerButtons: HTMLButtonElement[] = [];
const padKeyButtons: { button: HTMLButtonElement; labelEl: HTMLElement; codeEl: HTMLElement }[] = [];
const diagValueElements = new Map<string, HTMLElement>();

function showToast(message: string, isError: boolean = false): void {
  const region = requireElement<HTMLDivElement>("toast-region");
  const item = document.createElement("div");
  item.className = isError ? "toast toast--error" : "toast";
  item.textContent = message;
  region.appendChild(item);
  setTimeout(() => {
    item.remove();
  }, 3200);
}

function reportIfFailed(result: { readonly ok: boolean; readonly error?: { readonly message: string } }): void {
  if (!result.ok && result.error) {
    showToast(result.error.message, true);
  }
}

function initializeTabs(): void {
  const tabButtons = Array.from(document.querySelectorAll<HTMLButtonElement>(".tab-btn"));
  const panels = Array.from(document.querySelectorAll<HTMLElement>(".panel"));

  for (const button of tabButtons) {
    button.addEventListener("click", () => {
      const targetTab = button.dataset.tab;
      for (const btn of tabButtons) {
        const active = btn.dataset.tab === targetTab;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-selected", String(active));
      }
      for (const panel of panels) {
        panel.hidden = panel.id !== `panel-${targetTab}`;
      }
    });
  }
}

/** Mounts all static button grids ONCE so 25 Hz telemetry ticks never wipe DOM nodes or drop clicks. */
function mountStaticControls(twin: OwODigitalTwinScene): void {
  const cameraContainer = requireElement<HTMLDivElement>("camera-presets");
  cameraContainer.innerHTML = "";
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

  const avatarGrid = requireElement<HTMLDivElement>("avatar-grid");
  avatarGrid.innerHTML = "";
  for (const avatarState of OWO_AVATAR_STATES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "tile-btn";
    const dot = document.createElement("span");
    dot.className = "swatch-dot";
    dot.style.background = OWO_AVATAR_ACCENT_HEX[avatarState];
    const label = document.createElement("span");
    const firstChar = avatarState.slice(0, 1).toUpperCase();
    label.textContent = `${firstChar}${avatarState.slice(1)}`;
    btn.append(dot, label);
    btn.addEventListener("click", () => {
      const state = terminalController.getState();
      const subtitle = requireElement<HTMLInputElement>("avatar-subtitle").value;
      const foley = requireElement<HTMLSelectElement>("avatar-foley").value || undefined;
      void terminalController.setAvatarState(avatarState, subtitle, foley).then((res) => {
        if (!res.ok) {
          showToast(res.error.message, true);
          return;
        }
        if (foley && state.connectionMode !== "webserial") {
          void foleyPreviewer.playPreview(foley, state.audioVolume, state.audioMuted);
        }
      });
    });
    avatarButtons.set(avatarState, btn);
    avatarGrid.appendChild(btn);
  }

  const stockList = requireElement<HTMLDivElement>("stock-foley-list");
  stockList.innerHTML = "";
  for (const clipId of OWO_BUILTIN_FOLEY_CLIPS) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "tile-btn";
    btn.textContent = clipId;
    btn.addEventListener("click", () => {
      const state = terminalController.getState();
      void terminalController.playFoley(clipId).then((res) => {
        if (!res.ok) {
          showToast(res.error.message, true);
          return;
        }
        if (state.connectionMode !== "webserial") {
          void foleyPreviewer.playPreview(clipId, state.audioVolume, state.audioMuted);
        }
      });
    });
    stockFoleyButtons.set(clipId, btn);
    stockList.appendChild(btn);
  }

  const modeGrid = requireElement<HTMLDivElement>("rgb-mode-grid");
  modeGrid.innerHTML = "";
  for (const mode of OWO_RGB_MODES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "tile-btn";
    btn.textContent = mode.replace("_", " ");
    btn.addEventListener("click", () => {
      const state = terminalController.getState();
      void terminalController
        .setAmbientRgb({
          mode,
          color: state.rgbColor,
          brightness: state.rgbBrightness,
          speed: state.rgbSpeed,
        })
        .then(reportIfFailed);
    });
    rgbModeButtons.set(mode, btn);
    modeGrid.appendChild(btn);
  }

  const layerTabs = requireElement<HTMLDivElement>("pad-layer-tabs");
  layerTabs.innerHTML = "";
  for (let layerIndex = 0; layerIndex < 4; layerIndex += 1) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "segmented-btn";
    btn.textContent = `L${layerIndex}`;
    btn.addEventListener("click", () => {
      padController.setActiveLayer(layerIndex);
    });
    padLayerButtons.push(btn);
    layerTabs.appendChild(btn);
  }

  const keysVisual = requireElement<HTMLDivElement>("pad-keys-visual");
  keysVisual.innerHTML = "";
  for (let index = 0; index < 3; index += 1) {
    const keyIndex = index as 0 | 1 | 2;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "xda-key-btn";
    const labelEl = document.createElement("strong");
    const codeEl = document.createElement("span");
    codeEl.className = "xda-key-code";
    btn.append(labelEl, codeEl);

    btn.addEventListener("pointerdown", () => {
      selectedPadKeyIndex = keyIndex;
      padController.setKeyPressed(keyIndex, true);
    });
    btn.addEventListener("pointerup", () => {
      padController.setKeyPressed(keyIndex, false);
    });
    btn.addEventListener("pointercancel", () => {
      padController.setKeyPressed(keyIndex, false);
    });
    btn.addEventListener("pointerleave", () => {
      if (padController.getState().pressedKeys[keyIndex]) {
        padController.setKeyPressed(keyIndex, false);
      }
    });

    padKeyButtons.push({ button: btn, labelEl, codeEl });
    keysVisual.appendChild(btn);
  }

  const diagList = requireElement<HTMLDListElement>("diagnostics-list");
  diagList.innerHTML = "";
  const diagKeys: readonly [string, string][] = [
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
}

function renderUploadedAssetsIfChanged(state: TerminalUiState): void {
  const signature = state.assets.map((a) => `${a.asset_id}:${a.kind}:${a.size}`).join("|");
  if (signature === lastRenderedAssetsSignature) {
    return;
  }
  lastRenderedAssetsSignature = signature;

  const assetList = requireElement<HTMLDivElement>("uploaded-assets-list");
  assetList.innerHTML = "";
  for (const asset of state.assets) {
    const row = document.createElement("div");
    row.className = "asset-row";
    const meta = document.createElement("span");
    meta.className = "mono";
    meta.textContent = `${asset.asset_id} (${Math.ceil(asset.size / 1024)} KiB)`;

    const actions = document.createElement("div");
    actions.className = "action-row";

    if (asset.kind === "foley_wav") {
      const playBtn = document.createElement("button");
      playBtn.type = "button";
      playBtn.className = "btn btn--surface btn--sm";
      playBtn.textContent = "Play";
      playBtn.addEventListener("click", () => {
        const current = terminalController.getState();
        void terminalController.playFoley(asset.asset_id).then((res) => {
          if (!res.ok) {
            showToast(res.error.message, true);
            return;
          }
          if (current.connectionMode !== "webserial") {
            void foleyPreviewer.playPreview(asset.asset_id, current.audioVolume, current.audioMuted);
          }
        });
      });
      actions.appendChild(playBtn);
    }

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn btn--ghost btn--sm";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", () => {
      void terminalController.deleteAsset(asset.asset_id).then((res) => {
        if (!res.ok) {
          showToast(res.error.message, true);
          return;
        }
        foleyPreviewer.removeCustomClip(asset.asset_id);
        showToast(`Deleted ${asset.asset_id}`);
      });
    });
    actions.appendChild(delBtn);

    row.append(meta, actions);
    assetList.appendChild(row);
  }
}

function renderTerminalUi(state: TerminalUiState): void {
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

  for (const [avatarState, btn] of avatarButtons.entries()) {
    btn.classList.toggle("is-active", state.activeAvatar === avatarState);
  }
  setInputValueIfUnfocused(
    requireElement<HTMLInputElement>("amoled-brightness"),
    String(state.amoledBrightness),
  );
  requireElement<HTMLSpanElement>("amoled-brightness-val").textContent = `${state.amoledBrightness} / 255`;

  setInputValueIfUnfocused(requireElement<HTMLInputElement>("audio-volume"), String(state.audioVolume));
  requireElement<HTMLSpanElement>("audio-volume-val").textContent = `${state.audioVolume}%`;
  requireElement<HTMLButtonElement>("audio-mute-btn").textContent = state.audioMuted
    ? "Unmute speaker"
    : "Mute speaker";

  for (const [clipId, btn] of stockFoleyButtons.entries()) {
    btn.classList.toggle("is-active", state.lastFoleyClipId === clipId);
  }
  renderUploadedAssetsIfChanged(state);

  for (const [mode, btn] of rgbModeButtons.entries()) {
    btn.classList.toggle("is-active", state.rgbMode === mode);
  }

  setInputValueIfUnfocused(requireElement<HTMLInputElement>("rgb-color"), state.rgbColor);
  setInputValueIfUnfocused(requireElement<HTMLInputElement>("rgb-hex-input"), state.rgbColor);
  setInputValueIfUnfocused(
    requireElement<HTMLInputElement>("rgb-brightness"),
    String(state.rgbBrightness),
  );
  requireElement<HTMLSpanElement>("rgb-brightness-val").textContent = `${state.rgbBrightness}%`;
  setInputValueIfUnfocused(requireElement<HTMLInputElement>("rgb-speed"), String(state.rgbSpeed));
  requireElement<HTMLSpanElement>("rgb-speed-val").textContent = `${state.rgbSpeed}%`;
  setInputValueIfUnfocused(requireElement<HTMLInputElement>("rgb-cap-ma"), String(state.rgbCapMa));
  requireElement<HTMLSpanElement>("rgb-cap-ma-val").textContent = `${state.rgbCapMa} mA`;

  requireElement<HTMLSpanElement>("rgb-power-readout").textContent = `${state.rgbEstMa} / ${state.rgbCapMa} mA`;
  const fillPercent = Math.min(100, Math.round((state.rgbEstMa / Math.max(1, state.rgbCapMa)) * 100));
  requireElement<HTMLDivElement>("rgb-power-fill").style.width = `${fillPercent}%`;
  requireElement<HTMLParagraphElement>("rgb-clamp-note").textContent = state.rgbClamped
    ? `Auto-clamped uniformly to stay within ${state.rgbCapMa} mA hardware ceiling.`
    : "Running within unclipped USB current budget.";

  requireElement<HTMLSpanElement>("wifi-status-text").textContent = state.wifiConfigured
    ? state.wifiEnabled
      ? "Configured · Enabled"
      : "Configured · Off"
    : "Disabled";

  const info = state.deviceInfo;
  const diagUpdates: Readonly<Record<string, string>> = {
    hw: info?.hw_rev ?? "S1-Audio V3",
    fw: info?.fw_version ?? "0.1.0",
    rail: state.audioRailReady ? "TPS2553 Ready" : "Fault / Off",
    dsp: `${info?.audio_hpf_hz ?? 300} Hz HPF · ${info?.audio_gain_db ?? 6} dB`,
    flash: `${info?.free_storage_kb ?? 9800} KiB`,
    dock: state.padDocked ? "Docked (Hall)" : "Detached",
  };
  for (const [id, text] of Object.entries(diagUpdates)) {
    const el = diagValueElements.get(id);
    if (el && el.textContent !== text) {
      el.textContent = text;
    }
  }
}

function renderPadUi(padState: OwOPadState): void {
  requireElement<HTMLSpanElement>("pad-connection-label").textContent = padState.deviceName;
  requireElement<HTMLParagraphElement>("pad-event-note").textContent = padState.lastEventNote;
  requireElement<HTMLButtonElement>("connect-pad-btn").hidden = padState.connectedMode === "webhid";
  requireElement<HTMLButtonElement>("disconnect-pad-btn").hidden = padState.connectedMode !== "webhid";

  padLayerButtons.forEach((btn, layerIndex) => {
    btn.classList.toggle("is-active", padState.activeLayer === layerIndex);
  });

  padKeyButtons.forEach(({ button, labelEl, codeEl }, index) => {
    const binding = padState.keys[index];
    if (binding) {
      labelEl.textContent = binding.label;
      codeEl.textContent = binding.keycode;
    }
    button.classList.toggle("is-selected", selectedPadKeyIndex === index);
    button.classList.toggle("is-pressed", padState.pressedKeys[index] === true);
  });

  const selected = padState.keys[selectedPadKeyIndex];
  const bindingSig = `${padState.activeLayer}:${selectedPadKeyIndex}:${selected?.label ?? ""}:${selected?.keycode ?? ""}:${selected?.macroText ?? ""}`;
  if (selected && bindingSig !== lastSelectedPadBindingSignature) {
    lastSelectedPadBindingSignature = bindingSig;
    setInputValueIfUnfocused(requireElement<HTMLInputElement>("pad-key-label"), selected.label);
    setInputValueIfUnfocused(requireElement<HTMLInputElement>("pad-key-code"), selected.keycode);
    setInputValueIfUnfocused(requireElement<HTMLInputElement>("pad-key-macro"), selected.macroText);
  }

  requireElement<HTMLSpanElement>("pad-rgb-readout").textContent =
    `${padState.rgbEstMa} / ${OWO_PAD_RGB_HARD_MAX_CAP_MA} mA${padState.rgbClamped ? " (clamped)" : ""}`;
}

function wireEvents(): void {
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
    const nextDocked = !terminalController.getState().padDocked;
    terminalController.setVirtualPadDocked(nextDocked);
  });

  requireElement<HTMLInputElement>("amoled-brightness").addEventListener("change", (event) => {
    const value = Number((event.target as HTMLInputElement).value);
    void terminalController.updateConfig({ amoledBrightness: value }).then(reportIfFailed);
  });

  requireElement<HTMLInputElement>("card-progress").addEventListener("input", (event) => {
    const value = Number((event.target as HTMLInputElement).value);
    requireElement<HTMLSpanElement>("card-progress-val").textContent = value < 0 ? "Hidden" : `${value}%`;
  });

  requireElement<HTMLButtonElement>("show-card-btn").addEventListener("click", () => {
    const title = requireElement<HTMLInputElement>("card-title").value.trim() || "Status";
    const lines = requireElement<HTMLTextAreaElement>("card-lines")
      .value.split("\n")
      .map((line) => line.trim())
      .filter((line) => line.length > 0)
      .slice(0, 6);
    const progress = Number(requireElement<HTMLInputElement>("card-progress").value);
    const accent = requireElement<HTMLInputElement>("card-accent").value;
    const monoSnippet = requireElement<HTMLInputElement>("card-mono").value.trim();

    void terminalController
      .showStatusCard({ title, lines, progress, accent, monoSnippet })
      .then(reportIfFailed);
  });

  requireElement<HTMLButtonElement>("clear-card-btn").addEventListener("click", () => {
    void terminalController.clearStatusCard().then(reportIfFailed);
  });

  requireElement<HTMLInputElement>("audio-volume").addEventListener("change", (event) => {
    const value = Number((event.target as HTMLInputElement).value);
    void terminalController.updateConfig({ audioVolume: value }).then(reportIfFailed);
  });

  requireElement<HTMLButtonElement>("audio-mute-btn").addEventListener("click", () => {
    void terminalController
      .setAudioMuted(!terminalController.getState().audioMuted)
      .then(reportIfFailed);
  });

  requireElement<HTMLButtonElement>("audio-stop-btn").addEventListener("click", () => {
    void terminalController.stopFoley().then(reportIfFailed);
  });

  const handleWavUpload = async (assetId: string, wavBytes: Uint8Array): Promise<void> => {
    const statusEl = requireElement<HTMLParagraphElement>("wav-upload-status");
    statusEl.textContent = "Validating and uploading chunks...";
    const res = await terminalController.uploadFoleyWav(assetId, wavBytes, (pct) => {
      statusEl.textContent = `Uploading "${assetId}"... ${pct}%`;
    });
    if (!res.ok) {
      statusEl.textContent = res.error.message;
      showToast(res.error.message, true);
      return;
    }
    foleyPreviewer.registerCustomClip(assetId, wavBytes);
    statusEl.textContent = `Uploaded "${assetId}" (${wavBytes.length} bytes).`;
    showToast(`Uploaded Foley clip "${assetId}"`);
  };

  requireElement<HTMLButtonElement>("upload-wav-btn").addEventListener("click", () => {
    const fileInput = requireElement<HTMLInputElement>("wav-file-input");
    const file = fileInput.files?.[0];
    if (!file) {
      showToast("Choose a mono 16-bit PCM .wav file first.", true);
      return;
    }
    const rawId =
      requireElement<HTMLInputElement>("wav-asset-id").value.trim() ||
      file.name.replace(/\.wav$/i, "").replace(/[^a-zA-Z0-9_-]/g, "_");
    void file.arrayBuffer().then((buf) => handleWavUpload(rawId.slice(0, 48), new Uint8Array(buf)));
  });

  requireElement<HTMLButtonElement>("generate-sample-wav-btn").addEventListener("click", () => {
    const sampleId = requireElement<HTMLInputElement>("wav-asset-id").value.trim() || "synth_bell";
    const wav = synthesizeMonoPcm16Wav(24000, 0.22, 920);
    void handleWavUpload(sampleId, wav);
  });

  const applyRgbFromInputs = (): void => {
    const state = terminalController.getState();
    const color = requireElement<HTMLInputElement>("rgb-color").value;
    const brightness = Number(requireElement<HTMLInputElement>("rgb-brightness").value);
    const speed = Number(requireElement<HTMLInputElement>("rgb-speed").value);
    void terminalController
      .setAmbientRgb({ mode: state.rgbMode, color, brightness, speed })
      .then(reportIfFailed);
  };

  requireElement<HTMLInputElement>("rgb-color").addEventListener("input", applyRgbFromInputs);
  requireElement<HTMLInputElement>("rgb-hex-input").addEventListener("change", (event) => {
    const raw = (event.target as HTMLInputElement).value.trim();
    if (/^#[0-9a-fA-F]{6}$/.test(raw)) {
      requireElement<HTMLInputElement>("rgb-color").value = raw;
      applyRgbFromInputs();
    } else {
      showToast("Hex color must match #RRGGBB.", true);
    }
  });
  requireElement<HTMLInputElement>("rgb-brightness").addEventListener("change", applyRgbFromInputs);
  requireElement<HTMLInputElement>("rgb-speed").addEventListener("change", applyRgbFromInputs);
  requireElement<HTMLInputElement>("rgb-cap-ma").addEventListener("change", (event) => {
    const capMa = Number((event.target as HTMLInputElement).value);
    void terminalController.updateConfig({ rgbCapMa: capMa }).then((res) => {
      if (!res.ok) {
        showToast(res.error.message, true);
        return;
      }
      applyRgbFromInputs();
    });
  });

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
        activeAvatar: termState.activeAvatar,
      })
      .then((res) => {
        if (!res.ok) showToast(res.message, true);
        else showToast("Synced coplanar Diffuser Rim glow to OwO Pad");
      });
  };

  requireElement<HTMLButtonElement>("sync-pad-rgb-btn").addEventListener("click", syncPadRgb);
  requireElement<HTMLButtonElement>("pad-sync-now-btn").addEventListener("click", syncPadRgb);
  requireElement<HTMLButtonElement>("pad-reset-defaults-btn").addEventListener("click", () => {
    void padController.resetDefaults().then((res) => {
      if (!res.ok) showToast(res.message, true);
      else showToast("Restored OwO Pad factory keymaps & RGB");
    });
  });

  const keycodeDatalist = requireElement<HTMLDataListElement>("pad-keycode-list");
  for (const code of PAD_COMMON_KEYCODES) {
    const option = document.createElement("option");
    option.value = code;
    keycodeDatalist.appendChild(option);
  }

  requireElement<HTMLButtonElement>("connect-pad-btn").addEventListener("click", () => {
    if (!isWebHidSupported()) {
      showToast("Vial WebHID requires Chromium. Continuing with Virtual OwO Pad.", true);
      return;
    }
    void padController.connectWebHid().then((res) => {
      if (!res.ok) showToast(res.message, true);
      else showToast("Connected to OwO Pad over Vial WebHID");
    });
  });

  requireElement<HTMLButtonElement>("disconnect-pad-btn").addEventListener("click", () => {
    void padController.disconnectWebHid();
  });

  requireElement<HTMLButtonElement>("save-pad-key-btn").addEventListener("click", () => {
    const label = requireElement<HTMLInputElement>("pad-key-label").value.trim() || `Key ${selectedPadKeyIndex + 1}`;
    const keycode = requireElement<HTMLInputElement>("pad-key-code").value.trim() || "KC_NO";
    const macroText = requireElement<HTMLInputElement>("pad-key-macro").value;
    void padController
      .updateKeyBinding(padController.getState().activeLayer, selectedPadKeyIndex, {
        label,
        keycode,
        macroText,
      })
      .then((res) => {
        if (!res.ok) showToast(res.message, true);
        else showToast(`Saved ${label} (${keycode})`);
      });
  });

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
      // GitHub release downloads redirect without browser CORS headers; surface a 1-click download link
      // so the user saves the signed .bin locally and flashes it via Load local .bin.
      releaseSummary.textContent = `Latest release ${result.release.tagName} (${result.release.binaryAssetName}). Download below, then pick it with "Load local .bin".`;
      releaseLink.href = result.release.binaryAssetUrl;
      releaseLink.textContent = `Download ${result.release.binaryAssetName ?? result.release.tagName}`;
      releaseLink.hidden = false;
    });
  });

  requireElement<HTMLInputElement>("firmware-bin-input").addEventListener("change", (event) => {
    const file = (event.target as HTMLInputElement).files?.[0];
    if (!file) return;
    void file.arrayBuffer().then((buf) => {
      loadedFirmwareBytes = new Uint8Array(buf);
      loadedFirmwareLabel = file.name;
      flashBtn.disabled = false;
      releaseSummary.textContent = `Loaded local binary ${file.name} (${loadedFirmwareBytes.length} bytes).`;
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
}

async function bootstrap(): Promise<void> {
  initializeTabs();

  const viewport = requireElement<HTMLDivElement>("twin-viewport");
  const twin = new OwODigitalTwinScene(viewport, {
    onKeycapPressChange: (keyIndex, pressed) => {
      selectedPadKeyIndex = keyIndex;
      padController.setKeyPressed(keyIndex, pressed);
    },
  });

  mountStaticControls(twin);

  terminalController.subscribe((termState) => {
    renderTerminalUi(termState);
    twin.updateStates(termState, padController.getState());
  });

  padController.subscribe((padState) => {
    renderPadUi(padState);
    twin.updateStates(terminalController.getState(), padState);
  });

  wireEvents();

  const virtualBoot = await terminalController.connectVirtual();
  if (!virtualBoot.ok) {
    showToast(virtualBoot.error.message, true);
  }
}

void bootstrap();

import "./styles.css";
import {
  OWO_AVATAR_STATES,
  OWO_BUILTIN_FOLEY_CLIPS,
  OWO_RGB_DEFAULT_CAP_MA,
  OWO_RGB_HARD_MAX_CAP_MA,
  OWO_RGB_MIN_CAP_MA,
  OWO_RGB_MODES,
  type OwoAvatarState,
  type OwoBuiltinFoleyClipId,
  type OwoRgbMode,
} from "@owo-workshop/protocol";
import {
  OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID,
  OWO_PAD_KEY_COUNT,
  OWO_PAD_LAYER_COUNT,
  OWO_PAD_MACRO_PRESETS,
  OWO_PAD_MACRO_SLOT_COUNT,
  OwOPadController,
  PAD_COMMON_KEYCODES,
  extractMacroSlotIndex,
  isWebHidSupported,
  resolveQmkKeycode,
  type OwOPadState,
} from "../pad-controller.js";
import {
  createHardwareControlClient,
  resolveHardwareUiRoute,
  type HardwareUiRoute,
  type TerminalBrokerStatus,
} from "./control-client.js";

interface OwOUIGlobal {
  readonly applyTheme?: (preset: string) => string;
  readonly transport?: () => string;
  readonly toast?: (message: string, kind?: "ok" | "warn" | "error") => void;
}

function getOwOUI(): OwOUIGlobal {
  return (globalThis as unknown as { OwOUI?: OwOUIGlobal }).OwOUI ?? {};
}

function notify(message: string, kind: "ok" | "warn" | "error" = "ok"): void {
  const ui = getOwOUI();
  if (typeof ui.toast === "function") {
    ui.toast(message, kind);
  }
}

function requireEl<T extends HTMLElement>(id: string): T {
  const node = document.getElementById(id);
  if (!node) {
    throw new Error(`Missing required owo ui hardware DOM element #${id}`);
  }
  return node as T;
}

function bootstrapHardwareUi(): void {
  const controlClient = createHardwareControlClient();
  const padController = new OwOPadController({ matrixPollIntervalMs: 0 });

  const transportMode = getOwOUI().transport?.() ?? "offline";
  const transportBadge = requireEl<HTMLSpanElement>("hw-transport-badge");
  transportBadge.textContent =
    transportMode === "owo-ui"
      ? "OwO Mux (owo-ui://)"
      : transportMode === "loopback"
        ? "Loopback Browser"
        : "Offline Preview";

  const tabButtons = Array.from(document.querySelectorAll<HTMLButtonElement>(".hw-tab"));
  const panels: Record<HardwareUiRoute, HTMLElement> = {
    terminal: requireEl<HTMLElement>("panel-terminal"),
    pad: requireEl<HTMLElement>("panel-pad"),
  };

  const setActiveRoute = (route: HardwareUiRoute, syncHash: boolean = false): void => {
    for (const btn of tabButtons) {
      const active = btn.dataset.route === route;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", String(active));
    }
    panels.terminal.hidden = route !== "terminal";
    panels.pad.hidden = route !== "pad";
    if (syncHash && typeof window !== "undefined") {
      const targetHash = `#${route}`;
      if (window.location.hash !== targetHash && typeof window.history?.replaceState === "function") {
        window.history.replaceState(null, "", targetHash);
      }
    }
    if (route === "terminal") {
      void refreshTerminalStatus();
    }
  };

  for (const btn of tabButtons) {
    btn.addEventListener("click", () => {
      const route = btn.dataset.route as HardwareUiRoute | undefined;
      if (route) {
        setActiveRoute(route, true);
      }
    });
  }

  window.addEventListener("hashchange", () => {
    setActiveRoute(resolveHardwareUiRoute(window.location.pathname, window.location.hash));
  });

  // =========================================================================
  // TAB 1: OWO TERMINAL (owo-hw-broker)
  // =========================================================================
  let selectedAvatar: OwoAvatarState = "idle";
  const terminalStatusDetail = requireEl<HTMLParagraphElement>("terminal-status-detail");
  const terminalConnPill = requireEl<HTMLSpanElement>("terminal-connection-pill");
  const terminalOfflineBanner = requireEl<HTMLDivElement>("terminal-offline-banner");
  const terminalAvatarGrid = requireEl<HTMLDivElement>("terminal-avatar-grid");
  const terminalSubtitleInput = requireEl<HTMLInputElement>("terminal-subtitle-input");
  const terminalRgbMode = requireEl<HTMLSelectElement>("terminal-rgb-mode");
  const terminalRgbColor = requireEl<HTMLInputElement>("terminal-rgb-color");
  const terminalRgbBrightness = requireEl<HTMLInputElement>("terminal-rgb-brightness");
  const terminalRgbCap = requireEl<HTMLInputElement>("terminal-rgb-cap");
  const terminalFoleySelect = requireEl<HTMLSelectElement>("terminal-foley-select");
  const terminalFlashPath = requireEl<HTMLInputElement>("terminal-flash-path");

  for (const mode of OWO_RGB_MODES) {
    const opt = document.createElement("option");
    opt.value = mode;
    opt.textContent = mode;
    terminalRgbMode.appendChild(opt);
  }
  for (const clip of OWO_BUILTIN_FOLEY_CLIPS) {
    const opt = document.createElement("option");
    opt.value = clip;
    opt.textContent = clip;
    terminalFoleySelect.appendChild(opt);
  }

  const renderAvatarButtons = (): void => {
    terminalAvatarGrid.replaceChildren();
    for (const state of OWO_AVATAR_STATES) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hw-seg-btn";
      btn.classList.toggle("is-active", selectedAvatar === state);
      btn.textContent = state;
      btn.addEventListener("click", () => {
        selectedAvatar = state;
        renderAvatarButtons();
      });
      terminalAvatarGrid.appendChild(btn);
    }
  };
  renderAvatarButtons();

  const renderTerminalStatus = (status: TerminalBrokerStatus | null, errorMessage?: string): void => {
    if (!status) {
      terminalOfflineBanner.hidden = false;
      terminalOfflineBanner.textContent =
        errorMessage ?? "owo-hw-broker is unavailable. Open via owo ui hardware to control live USB devices.";
      terminalConnPill.textContent = "Offline";
      return;
    }
    terminalOfflineBanner.hidden = true;
    terminalConnPill.textContent = status.connected ? "Connected" : "Unplugged";
    const dockText = status.padDocked ? "OwO Pad docked" : "OwO Pad undocked";
    terminalStatusDetail.textContent = status.connected
      ? `${status.port ?? "USB CDC Port 2"} · fw ${status.firmwareVersion ?? "unknown"} · ${dockText}`
      : "No OwO Terminal plugged in on USB CDC Port 2 (VID 0x303A).";
  };

  const refreshTerminalStatus = async (): Promise<void> => {
    try {
      const status = await controlClient.getTerminalStatus();
      renderTerminalStatus(status);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err);
      renderTerminalStatus(null, `owo-hw-broker unavailable: ${message}`);
    }
  };

  requireEl<HTMLButtonElement>("terminal-refresh-btn").addEventListener("click", () => {
    void refreshTerminalStatus();
  });

  requireEl<HTMLButtonElement>("terminal-apply-avatar-btn").addEventListener("click", () => {
    void controlClient
      .setAvatarState(selectedAvatar, terminalSubtitleInput.value)
      .then(() => notify(`Updated avatar state to "${selectedAvatar}"`, "ok"))
      .catch((err: unknown) => notify(err instanceof Error ? err.message : String(err), "error"));
  });

  requireEl<HTMLButtonElement>("terminal-apply-rgb-btn").addEventListener("click", () => {
    const mode = (terminalRgbMode.value as OwoRgbMode) || "follow_avatar";
    const color = terminalRgbColor.value.trim();
    if (!/^#[0-9a-fA-F]{6}$/.test(color)) {
      notify("Enter a valid 6-digit hex color (e.g. #7C5CFF).", "warn");
      return;
    }
    const parsedBrightness = Number.parseInt(terminalRgbBrightness.value, 10);
    const brightness = Number.isNaN(parsedBrightness) ? 65 : Math.max(0, Math.min(100, parsedBrightness));
    const parsedCap = Number.parseInt(terminalRgbCap.value, 10);
    const capMa = Number.isNaN(parsedCap)
      ? OWO_RGB_DEFAULT_CAP_MA
      : Math.max(OWO_RGB_MIN_CAP_MA, Math.min(OWO_RGB_HARD_MAX_CAP_MA, parsedCap));
    void controlClient
      .setAmbientRgb({ mode, color, brightness, capMa })
      .then(() => notify(`Applied Ambient RGB (${mode}, ${capMa} mA cap)`, "ok"))
      .catch((err: unknown) => notify(err instanceof Error ? err.message : String(err), "error"));
  });

  requireEl<HTMLButtonElement>("terminal-play-foley-btn").addEventListener("click", () => {
    const clip = (terminalFoleySelect.value as OwoBuiltinFoleyClipId) || "click_confirm";
    void controlClient
      .playFoley(clip)
      .then(() => notify(`Played Foley clip "${clip}"`, "ok"))
      .catch((err: unknown) => notify(err instanceof Error ? err.message : String(err), "error"));
  });

  requireEl<HTMLButtonElement>("terminal-flash-btn").addEventListener("click", () => {
    const imagePath = terminalFlashPath.value.trim();
    if (!imagePath || !imagePath.toLowerCase().endsWith(".bin") || imagePath.split("/").includes("..")) {
      notify("Enter a valid local .bin firmware path without '..' traversal.", "warn");
      return;
    }
    void controlClient
      .requestFirmwareFlash(imagePath)
      .then((res) => {
        if (res.approval_required === true) {
          notify("Micro-Approval Card sent to OwO Control for espflash.", "warn");
        } else {
          notify("Firmware flash request submitted to owo-hw-broker.", "ok");
        }
      })
      .catch((err: unknown) => notify(err instanceof Error ? err.message : String(err), "error"));
  });

  requireEl<HTMLButtonElement>("terminal-wipe-btn").addEventListener("click", () => {
    void controlClient
      .requestFactoryWipe()
      .then((res) => {
        if (res.approval_required === true) {
          notify("Micro-Approval Card sent to OwO Control for Factory Wipe.", "warn");
        } else {
          notify("Factory Wipe request submitted to owo-hw-broker.", "ok");
        }
      })
      .catch((err: unknown) => notify(err instanceof Error ? err.message : String(err), "error"));
  });

  const hydrateThemeFromControl = async (): Promise<void> => {
    try {
      const data = await controlClient.getConfig();
      const effective =
        data.effective && typeof data.effective === "object"
          ? (data.effective as Record<string, unknown>)
          : data;
      const themeObj = effective.theme as { preset?: unknown } | undefined;
      if (typeof themeObj?.preset === "string") {
        getOwOUI().applyTheme?.(themeObj.preset);
      }
    } catch {
      // Offline preview mode keeps default owo_brass theme.
    }
  };

  // =========================================================================
  // TAB 2: OWO PAD (VIAL) + 4 MACRO PRESETS
  // =========================================================================
  let selectedPadKey: 0 | 1 | 2 = 0;
  const padDeviceLabel = requireEl<HTMLParagraphElement>("pad-device-label");
  const padTransportPill = requireEl<HTMLSpanElement>("pad-transport-pill");
  const padConnectBtn = requireEl<HTMLButtonElement>("pad-connect-btn");
  const padDisconnectBtn = requireEl<HTMLButtonElement>("pad-disconnect-btn");
  const padLayerTabs = requireEl<HTMLDivElement>("pad-layer-tabs");
  const padKeysVisual = requireEl<HTMLDivElement>("pad-keys-visual");
  const padKeyLabelInput = requireEl<HTMLInputElement>("pad-key-label");
  const padKeyCodeInput = requireEl<HTMLInputElement>("pad-key-code");
  const padKeyMacroInput = requireEl<HTMLInputElement>("pad-key-macro");
  const padEventNote = requireEl<HTMLSpanElement>("pad-event-note");
  const padKeycodeList = requireEl<HTMLDataListElement>("pad-keycode-list");
  const padMacroSlotSelect = requireEl<HTMLSelectElement>("pad-macro-slot-select");
  const padMacroPresetsEl = requireEl<HTMLDivElement>("pad-macro-presets");

  for (const code of PAD_COMMON_KEYCODES) {
    const opt = document.createElement("option");
    opt.value = code;
    padKeycodeList.appendChild(opt);
  }
  for (let slot = 0; slot < OWO_PAD_MACRO_SLOT_COUNT; slot += 1) {
    const opt = document.createElement("option");
    opt.value = String(slot);
    opt.textContent = `MACRO_${slot}`;
    padMacroSlotSelect.appendChild(opt);
  }

  for (const preset of OWO_PAD_MACRO_PRESETS) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "owo-btn hw-preset-btn";
    const title = document.createElement("strong");
    title.textContent = preset.label;
    const desc = document.createElement("span");
    desc.className = "hw-preset-desc";
    desc.textContent = preset.description;
    btn.append(title, desc);
    btn.addEventListener("click", () => {
      const slotIndex = Number.parseInt(padMacroSlotSelect.value, 10) || 0;
      const layerIndex = padController.getState().activeLayer;
      void padController
        .applyMacroPreset(layerIndex, selectedPadKey, slotIndex, preset.id)
        .then((res) => {
          if (!res.ok) {
            notify(res.message, "error");
          } else {
            notify(`Wrote "${preset.label}" to MACRO_${slotIndex} and bound Key ${selectedPadKey + 1}`, "ok");
          }
        })
        .catch((err: unknown) => {
          notify(err instanceof Error ? err.message : String(err), "error");
        });
    });
    padMacroPresetsEl.appendChild(btn);
  }

  padConnectBtn.textContent = isWebHidSupported() ? "Connect Pad (WebHID)" : "Connect Pad (Broker)";
  padConnectBtn.addEventListener("click", () => {
    void padController
      .connect()
      .then((res) => {
        if (!res.ok) {
          notify(res.message, "error");
        } else {
          notify(`Connected to ${padController.getState().deviceName}`, "ok");
        }
      })
      .catch((err: unknown) => {
        notify(err instanceof Error ? err.message : String(err), "error");
      });
  });

  padDisconnectBtn.addEventListener("click", () => {
    void padController.disconnect().catch((err: unknown) => {
      notify(err instanceof Error ? err.message : String(err), "error");
    });
  });

  requireEl<HTMLButtonElement>("pad-save-key-btn").addEventListener("click", () => {
    const layer = padController.getState().activeLayer;
    const label = padKeyLabelInput.value.trim() || `Key ${selectedPadKey + 1}`;
    const keycode = padKeyCodeInput.value.trim();
    const macroText = padKeyMacroInput.value;
    void padController
      .updateKeyBinding(layer, selectedPadKey, { label, keycode, macroText })
      .then((res) => {
        if (!res.ok) notify(res.message, "error");
        else notify(`Saved ${label} (${keycode})`, "ok");
      })
      .catch((err: unknown) => {
        notify(err instanceof Error ? err.message : String(err), "error");
      });
  });

  requireEl<HTMLButtonElement>("pad-apply-thc-btn").addEventListener("click", () => {
    void padController
      .applyTalkHopConfirmPreset()
      .then((res) => {
        if (!res.ok) notify(res.message, "error");
        else notify("Applied Talk / Hop / Confirm preset", "ok");
      })
      .catch((err: unknown) => {
        notify(err instanceof Error ? err.message : String(err), "error");
      });
  });

  requireEl<HTMLButtonElement>("pad-bind-attn-btn").addEventListener("click", () => {
    const layer = padController.getState().activeLayer;
    void padController
      .bindHelperActionPreset(layer, selectedPadKey, OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID)
      .then((res) => {
        if (!res.ok) notify(res.message, "error");
        else notify("Bound Focus Next Attention (OwO Mux)", "ok");
      })
      .catch((err: unknown) => {
        notify(err instanceof Error ? err.message : String(err), "error");
      });
  });

  requireEl<HTMLButtonElement>("pad-reset-btn").addEventListener("click", () => {
    void padController
      .resetDefaults()
      .then((res) => {
        if (!res.ok) notify(res.message, "error");
        else notify("Restored OwO Pad defaults", "ok");
      })
      .catch((err: unknown) => {
        notify(err instanceof Error ? err.message : String(err), "error");
      });
  });

  const renderPadPanel = (padState: OwOPadState): void => {
    padDeviceLabel.textContent = padState.deviceName;
    padTransportPill.textContent =
      padState.connectedMode === "webhid"
        ? "WebHID"
        : padState.connectedMode === "broker"
          ? "Broker (IOKit HID)"
          : "Virtual";
    padConnectBtn.hidden = padState.connectedMode !== "virtual";
    padDisconnectBtn.hidden = padState.connectedMode === "virtual";
    padEventNote.textContent = padState.lastEventNote;

    padLayerTabs.replaceChildren();
    for (let l = 0; l < OWO_PAD_LAYER_COUNT; l += 1) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hw-seg-btn";
      btn.classList.toggle("is-active", padState.activeLayer === l);
      btn.textContent = `L${l}`;
      btn.addEventListener("click", () => padController.setActiveLayer(l));
      padLayerTabs.appendChild(btn);
    }

    padKeysVisual.replaceChildren();
    for (let i = 0; i < OWO_PAD_KEY_COUNT; i += 1) {
      const keyIdx = i as 0 | 1 | 2;
      const binding = padState.keys[keyIdx];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hw-pad-key-btn";
      btn.classList.toggle("is-selected", selectedPadKey === keyIdx);
      btn.classList.toggle("is-pressed", padState.pressedKeys[keyIdx] === true);
      const labelEl = document.createElement("strong");
      labelEl.textContent = binding.label;
      const codeEl = document.createElement("span");
      codeEl.className = "hw-pad-key-code";
      codeEl.textContent = binding.keycode;
      btn.append(labelEl, codeEl);
      btn.addEventListener("click", () => {
        selectedPadKey = keyIdx;
        renderPadPanel(padController.getState());
      });
      padKeysVisual.appendChild(btn);
    }

    const activeBinding = padState.keys[selectedPadKey];
    if (document.activeElement !== padKeyLabelInput) {
      padKeyLabelInput.value = activeBinding.label;
    }
    if (document.activeElement !== padKeyCodeInput) {
      padKeyCodeInput.value = activeBinding.keycode;
    }
    const resolved = resolveQmkKeycode(activeBinding.keycode);
    const slot = resolved.ok ? extractMacroSlotIndex(resolved.code) : null;
    if (document.activeElement !== padKeyMacroInput) {
      padKeyMacroInput.value = slot !== null ? (padState.macros[slot] ?? activeBinding.macroText) : "";
    }
  };

  padController.subscribe(renderPadPanel);

  const initialRoute = resolveHardwareUiRoute(window.location.pathname, window.location.hash);
  setActiveRoute(initialRoute);
  void hydrateThemeFromControl();
}

if (typeof document !== "undefined") {
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrapHardwareUi, { once: true });
  } else {
    bootstrapHardwareUi();
  }
}

import "./styles.css";
import {
  OWO_AVATAR_STATES,
  OWO_BUILTIN_FOLEY_CLIPS,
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
import { HardwareControlError } from "../hardware-approval.js";
import { owoLog } from "../owo-log.js";
import {
  createHardwareControlClient,
  resolveHardwareUiRoute,
  type HardwareUiRoute,
  type TerminalBrokerStatus,
} from "./control-client.js";
import { startHardwareThemeSync } from "./theme-sync.js";
import {
  startHardwareStateWatch,
  type HardwareLiveStateView,
} from "./state-watch.js";
import { applySemanticPillState } from "./pill-state.js";

interface OwOProductBadgeHandle {
  readonly element: HTMLElement;
  readonly setState: (state?: string) => void;
}

interface OwOUIGlobal {
  readonly applyTheme?: (preset: string) => string;
  readonly syncEmbeddedMode?: (force?: boolean) => boolean;
  readonly transport?: () => string;
  readonly toast?: (message: string, kind?: "ok" | "warn" | "error") => void;
  readonly mountProductBadge?: (config: {
    slug: string;
    name: string;
    iconBase?: string;
    state?: string;
    container?: Element;
  }) => OwOProductBadgeHandle | null;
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

function notifyError(err: unknown): void {
  if (err instanceof HardwareControlError) {
    const kind = err.code === "APPROVAL_REQUIRED" || err.code === "APPROVAL_DENIED" ? "warn" : "error";
    owoLog(kind, "hardware.ui", "ui.control_error", { code: err.code, message: err.message });
    notify(err.message, kind);
    return;
  }
  const message = err instanceof Error ? err.message : String(err);
  owoLog("error", "hardware.ui", "ui.error", { message });
  notify(message, "error");
}

function requireEl<T extends HTMLElement>(id: string): T {
  const node = document.getElementById(id);
  if (!node) {
    throw new Error(`Missing required owo ui hardware DOM element #${id}`);
  }
  return node as T;
}

function bootstrapHardwareUi(): void {
  getOwOUI().syncEmbeddedMode?.();
  const controlClient = createHardwareControlClient();
  const padController = new OwOPadController();

  const transportMode = getOwOUI().transport?.() ?? "offline";
  const transportBadge = requireEl<HTMLSpanElement>("hw-transport-badge");
  transportBadge.textContent =
    transportMode === "owo-ui"
      ? "OwO Mux (owo-ui://)"
      : transportMode === "loopback"
        ? "Loopback Browser"
        : "Offline Preview";
  applySemanticPillState(
    transportBadge,
    transportMode === "owo-ui" ? "happy" : transportMode === "loopback" ? "working" : "idle",
  );

  let productBadgeHandle: OwOProductBadgeHandle | null = null;
  const topbarActions = document.querySelector(".owo-topbar-actions");
  if (topbarActions) {
    const mountFn = getOwOUI().mountProductBadge;
    if (typeof mountFn === "function") {
      topbarActions.querySelector("[data-hw-badge-placeholder]")?.remove();
      productBadgeHandle = mountFn({
        slug: "owo-terminal",
        name: "OwO Hardware",
        iconBase: "./assets/product-icons/svg",
        container: topbarActions,
      });
    } else {
      const existing = topbarActions.querySelector<HTMLElement>(".owo-product-badge");
      if (existing) {
        productBadgeHandle = {
          element: existing,
          setState(nextState?: string) {
            if (nextState) {
              existing.setAttribute("data-owo-state", nextState);
            } else {
              existing.removeAttribute("data-owo-state");
            }
          },
        };
      }
    }
  }

  const hwShell = document.querySelector<HTMLElement>(".hw-shell");
  const tabButtons = Array.from(document.querySelectorAll<HTMLButtonElement>(".hw-tab"));
  const panels: Record<HardwareUiRoute, HTMLElement> = {
    terminal: requireEl<HTMLElement>("panel-terminal"),
    pad: requireEl<HTMLElement>("panel-pad"),
    firmware: requireEl<HTMLElement>("panel-firmware"),
    viewer: requireEl<HTMLElement>("panel-viewer"),
  };
  const viewerMount = requireEl<HTMLDivElement>("hw-viewer-mount");
  let viewerShellPromise: Promise<import("../viewer/viewer-shell.js").HardwareViewerShell> | null =
    null;

  const ensureViewerMounted = (hash: string): void => {
    if (!viewerShellPromise) {
      viewerShellPromise = import("../viewer/viewer-shell.js").then(
        ({ HardwareViewerShell, parseViewerHashParams }) =>
          new HardwareViewerShell({
            container: viewerMount,
            assetBaseUrl: "./assets/viewer",
            initialParams: parseViewerHashParams(hash),
            onError: notifyError,
          }),
      );
      return;
    }
    void Promise.all([viewerShellPromise, import("../viewer/viewer-shell.js")]).then(
      ([shell, { parseViewerHashParams }]) => {
        const params = parseViewerHashParams(hash);
        if (Object.keys(params).length > 0) {
          void shell.ready().then(() => shell.applyHashParams(params));
        }
      },
    );
  };

  const setActiveRoute = (route: HardwareUiRoute, syncHash: boolean = false): void => {
    for (const btn of tabButtons) {
      const active = btn.dataset.route === route;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", String(active));
    }
    panels.terminal.hidden = route !== "terminal";
    panels.pad.hidden = route !== "pad";
    panels.firmware.hidden = route !== "firmware";
    panels.viewer.hidden = route !== "viewer";
    hwShell?.classList.toggle("is-viewer-route", route === "viewer");
    owoLog("debug", "hardware.ui", "ui.route_changed", { route });
    if (syncHash && typeof window !== "undefined") {
      const targetHash = `#${route}`;
      const currentBaseHash = (window.location.hash.split("?")[0] ?? "").toLowerCase();
      if (
        currentBaseHash !== targetHash &&
        typeof window.history?.replaceState === "function"
      ) {
        window.history.replaceState(null, "", targetHash);
      }
    }
    if (route === "terminal" || route === "firmware") {
      void refreshTerminalStatus();
    } else if (route === "viewer") {
      ensureViewerMounted(typeof window !== "undefined" ? window.location.hash : "");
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
  // TAB 1: OWO TERMINAL (owo-hw-broker /api/svc/hardware/*)
  // =========================================================================
  let selectedAvatar: OwoAvatarState = "idle";
  const terminalStatusDetail = requireEl<HTMLParagraphElement>("terminal-status-detail");
  const terminalConnPill = requireEl<HTMLSpanElement>("terminal-connection-pill");
  const terminalOfflineBanner = requireEl<HTMLDivElement>("terminal-offline-banner");
  const ecosystemAvatarPill = requireEl<HTMLSpanElement>("ecosystem-avatar-pill");
  const ecosystemSourceDetail = requireEl<HTMLSpanElement>("ecosystem-source-detail");
  const padPresencePill = requireEl<HTMLSpanElement>("pad-presence-pill");
  const padPresenceDetail = requireEl<HTMLSpanElement>("pad-presence-detail");
  const terminalAvatarGrid = requireEl<HTMLDivElement>("terminal-avatar-grid");
  const terminalSubtitleInput = requireEl<HTMLInputElement>("terminal-subtitle-input");
  const terminalCardTitle = requireEl<HTMLInputElement>("terminal-card-title");
  const terminalCardLines = requireEl<HTMLTextAreaElement>("terminal-card-lines");
  const terminalCardProgress = requireEl<HTMLInputElement>("terminal-card-progress");
  const terminalCardAccent = requireEl<HTMLInputElement>("terminal-card-accent");
  const terminalCardMono = requireEl<HTMLInputElement>("terminal-card-mono");
  const terminalRgbMode = requireEl<HTMLSelectElement>("terminal-rgb-mode");
  const terminalRgbColor = requireEl<HTMLInputElement>("terminal-rgb-color");
  const terminalRgbBrightness = requireEl<HTMLInputElement>("terminal-rgb-brightness");
  const terminalRgbSpeed = requireEl<HTMLInputElement>("terminal-rgb-speed");
  const terminalFoleySelect = requireEl<HTMLSelectElement>("terminal-foley-select");
  const firmwareConnPill = requireEl<HTMLSpanElement>("firmware-connection-pill");
  const firmwareTerminalVersion = requireEl<HTMLSpanElement>("firmware-terminal-version");
  const firmwareTerminalPort = requireEl<HTMLSpanElement>("firmware-terminal-port");
  const firmwarePadVersion = requireEl<HTMLSpanElement>("firmware-pad-version");
  const terminalFlashSha256 = requireEl<HTMLInputElement>("terminal-flash-sha256");
  const terminalFlashPort = requireEl<HTMLInputElement>("terminal-flash-port");
  const firmwareWipeConfirm = requireEl<HTMLInputElement>("firmware-wipe-confirm");
  const firmwareWipeBtn = requireEl<HTMLButtonElement>("firmware-wipe-btn");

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
      const active = selectedAvatar === state;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
      btn.textContent = state;
      btn.addEventListener("click", () => {
        selectedAvatar = state;
        renderAvatarButtons();
      });
      terminalAvatarGrid.appendChild(btn);
    }
  };
  renderAvatarButtons();

  let activeProtocolError: string | null = null;
  let activeBrokerOfflineError: string | null = null;

  const syncTerminalOfflineBanner = (): void => {
    const message = activeProtocolError ?? activeBrokerOfflineError;
    terminalOfflineBanner.hidden = message === null;
    terminalOfflineBanner.textContent = message ?? "";
  };

  const renderTerminalStatus = (
    status: TerminalBrokerStatus | null,
    errorMessage?: string,
    serialHealth?: string,
  ): void => {
    if (!status) {
      activeBrokerOfflineError =
        errorMessage ?? "owo-hw-broker is unavailable. Open via owo ui hardware to control live USB devices.";
      syncTerminalOfflineBanner();
      terminalConnPill.textContent = "Offline";
      applySemanticPillState(terminalConnPill, "alert");
      firmwareConnPill.textContent = "Offline";
      applySemanticPillState(firmwareConnPill, "alert");
      firmwareTerminalVersion.textContent = "Offline";
      firmwareTerminalPort.textContent = "owo-hw-broker unavailable";
      return;
    }
    activeBrokerOfflineError = null;
    syncTerminalOfflineBanner();
    terminalConnPill.textContent = status.connected ? "Connected" : "Unplugged";
    applySemanticPillState(terminalConnPill, status.connected ? "happy" : "working");
    firmwareConnPill.textContent = status.connected ? "Connected" : "Unplugged";
    applySemanticPillState(firmwareConnPill, status.connected ? "happy" : "working");
    firmwareTerminalVersion.textContent = status.connected
      ? `v${status.firmwareVersion ?? "unknown"}`
      : "Unplugged";
    firmwareTerminalPort.textContent = status.connected
      ? `${status.port ?? "USB CDC Port 2"}`
      : "No OwO Terminal detected on USB CDC Port 2";
    const dockText = status.padDocked ? "OwO Pad docked" : "OwO Pad undocked";
    const healthPart = serialHealth ? ` · ${serialHealth}` : "";
    terminalStatusDetail.textContent = status.connected
      ? `${status.port ?? "USB CDC Port 2"} · fw ${status.firmwareVersion ?? "unknown"}${healthPart} · ${dockText}`
      : "No OwO Terminal plugged in on USB CDC Port 2 (VID 0x303A).";
  };

  const refreshTerminalStatus = async (): Promise<void> => {
    try {
      const status = await controlClient.getTerminalStatus();
      renderTerminalStatus(status);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err);
      owoLog("warn", "hardware.ui", "broker.status_failed", { message });
      renderTerminalStatus(null, `owo-hw-broker unavailable: ${message}`);
    }
  };

  requireEl<HTMLButtonElement>("terminal-refresh-btn").addEventListener("click", () => {
    void refreshTerminalStatus();
  });

  requireEl<HTMLButtonElement>("firmware-refresh-btn").addEventListener("click", () => {
    void refreshTerminalStatus();
  });

  requireEl<HTMLButtonElement>("terminal-apply-avatar-btn").addEventListener("click", () => {
    void controlClient
      .setAvatarState(selectedAvatar, terminalSubtitleInput.value)
      .then(() => notify(`Updated avatar state to "${selectedAvatar}"`, "ok"))
      .catch(notifyError);
  });

  requireEl<HTMLButtonElement>("terminal-show-card-btn").addEventListener("click", () => {
    const title = terminalCardTitle.value.trim();
    if (!title) {
      notify("Enter a Status Card title.", "warn");
      return;
    }
    const accent = terminalCardAccent.value.trim();
    if (accent.length > 0 && !/^#[0-9a-fA-F]{6}$/.test(accent)) {
      notify("Enter a valid 6-digit hex accent color (e.g. #56D364).", "warn");
      return;
    }
    const lines = terminalCardLines.value
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => line.length > 0)
      .slice(0, 6);
    const parsedProgress = Number.parseInt(terminalCardProgress.value, 10);
    const progress = Number.isNaN(parsedProgress) ? -1 : Math.max(-1, Math.min(100, parsedProgress));
    void controlClient
      .showStatusCard({
        title,
        lines: lines.length > 0 ? lines : undefined,
        progress,
        accent: accent.length > 0 ? accent : undefined,
        monoSnippet: terminalCardMono.value.trim() || undefined,
      })
      .then(() => notify(`Displayed Status Card "${title}"`, "ok"))
      .catch(notifyError);
  });

  requireEl<HTMLButtonElement>("terminal-clear-card-btn").addEventListener("click", () => {
    void controlClient
      .clearCard()
      .then(() => notify("Cleared active Status Card", "ok"))
      .catch(notifyError);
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
    const parsedSpeed = Number.parseInt(terminalRgbSpeed.value, 10);
    const speed = Number.isNaN(parsedSpeed) ? 50 : Math.max(0, Math.min(100, parsedSpeed));
    void controlClient
      .setAmbientRgb({ mode, color, brightness, speed })
      .then(async () => {
        if (padController.getState().connectedMode !== "virtual") {
          const padSync = await padController.syncRgbFromTerminal({
            mode,
            color,
            brightness,
            speed,
            activeAvatar: selectedAvatar,
          });
          if (!padSync.ok) {
            notify(`Applied Terminal RGB, but Pad RGB sync failed: ${padSync.message}`, "warn");
            return;
          }
        }
        notify(`Applied Ambient RGB (${mode}, brightness ${brightness}%, speed ${speed}%)`, "ok");
      })
      .catch(notifyError);
  });

  requireEl<HTMLButtonElement>("terminal-play-foley-btn").addEventListener("click", () => {
    const clipId = (terminalFoleySelect.value as OwoBuiltinFoleyClipId) || "click_confirm";
    void controlClient
      .playFoley(clipId)
      .then(() => notify(`Played Foley clip "${clipId}"`, "ok"))
      .catch(notifyError);
  });

  requireEl<HTMLButtonElement>("terminal-flash-btn").addEventListener("click", () => {
    const firmwareSha256 = terminalFlashSha256.value.trim();
    if (firmwareSha256.length > 0 && !/^[0-9a-fA-F]{64}$/.test(firmwareSha256)) {
      notify("Enter a valid 64-character hex SHA-256 digest (or leave blank for bootloader entry).", "warn");
      return;
    }
    const port = terminalFlashPort.value.trim();
    void controlClient
      .requestFirmwareFlash({
        firmwareSha256: firmwareSha256 || undefined,
        port: port || undefined,
      })
      .then(() => notify("espflash command executed via owo-hw-broker.", "ok"))
      .catch(notifyError);
  });

  const syncFirmwareWipeUnlock = (): void => {
    firmwareWipeBtn.disabled = firmwareWipeConfirm.value.trim() !== "FACTORY_WIPE";
  };
  firmwareWipeConfirm.addEventListener("input", syncFirmwareWipeUnlock);
  syncFirmwareWipeUnlock();

  firmwareWipeBtn.addEventListener("click", () => {
    if (firmwareWipeConfirm.value.trim() !== "FACTORY_WIPE") {
      notify('Type "FACTORY_WIPE" to confirm recovery.', "warn");
      return;
    }
    void controlClient
      .requestFactoryWipe()
      .then(() => {
        firmwareWipeConfirm.value = "";
        syncFirmwareWipeUnlock();
        notify("Factory Wipe executed via owo-hw-broker.", "ok");
      })
      .catch(notifyError);
  });

  const renderLiveStateView = (view: HardwareLiveStateView): void => {
    const { aggregate, presence, owodConnected, protocolError } = view;
    activeProtocolError = protocolError;
    ecosystemAvatarPill.textContent = aggregate.avatar;
    applySemanticPillState(ecosystemAvatarPill, aggregate.avatar);
    productBadgeHandle?.setState(aggregate.avatar);
    if (!owodConnected) {
      ecosystemSourceDetail.textContent = "owod offline — using manual status refresh";
    } else if (aggregate.activeSourceId) {
      const subtitlePart = aggregate.subtitle ? ` · ${aggregate.subtitle}` : "";
      ecosystemSourceDetail.textContent = `Driven by ${aggregate.activeSourceId}${subtitlePart} (${aggregate.activeCount} active)`;
    } else {
      ecosystemSourceDetail.textContent = "No active ecosystem products reported";
    }

    if (presence) {
      renderTerminalStatus(
        {
          connected: presence.terminal.connected,
          port: presence.terminal.port,
          firmwareVersion: presence.terminal.firmware_version,
          activeAvatar: presence.terminal.active_avatar,
          padDocked: presence.terminal.pad_docked,
        },
        undefined,
        presence.terminal.serial_health,
      );
      padPresencePill.textContent = presence.pad.connected ? "Connected" : "Unplugged";
      applySemanticPillState(padPresencePill, presence.pad.connected ? "happy" : "working");
      padPresenceDetail.textContent = presence.pad.connected
        ? `${presence.pad.transport} · Vial v${presence.pad.vial_protocol_version ?? "?"} · ${presence.pad.hid_health}`
        : `No OwO Pad HID detected (${presence.pad.hid_health})`;
      firmwarePadVersion.textContent = presence.pad.connected
        ? `Vial v${presence.pad.vial_protocol_version ?? "?"} (${presence.pad.transport})`
        : "Unplugged";
    } else if (!owodConnected) {
      padPresencePill.textContent = "Offline";
      applySemanticPillState(padPresencePill, "alert");
      padPresenceDetail.textContent = "Live HID presence unavailable while owod is offline.";
    } else {
      padPresencePill.textContent = "Unknown";
      applySemanticPillState(padPresencePill, "idle");
      padPresenceDetail.textContent = "Awaiting hardware StateTable…";
    }

    syncTerminalOfflineBanner();
  };

  const stateWatch = startHardwareStateWatch({
    controlClient,
    onUpdate: renderLiveStateView,
  });

  const themeSync = startHardwareThemeSync({
    controlClient,
    applyTheme: (preset) => getOwOUI().applyTheme?.(preset),
  });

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
        .catch(notifyError);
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
      .catch(notifyError);
  });

  padDisconnectBtn.addEventListener("click", () => {
    void padController.disconnect().catch(notifyError);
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
      .catch(notifyError);
  });

  requireEl<HTMLButtonElement>("pad-apply-thc-btn").addEventListener("click", () => {
    void padController
      .applyTalkHopConfirmPreset()
      .then((res) => {
        if (!res.ok) notify(res.message, "error");
        else notify("Applied Talk / Hop / Confirm preset", "ok");
      })
      .catch(notifyError);
  });

  requireEl<HTMLButtonElement>("pad-bind-attn-btn").addEventListener("click", () => {
    const layer = padController.getState().activeLayer;
    void padController
      .bindHelperActionPreset(layer, selectedPadKey, OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID)
      .then((res) => {
        if (!res.ok) notify(res.message, "error");
        else notify("Bound Focus Next Attention (OwO Mux)", "ok");
      })
      .catch(notifyError);
  });

  requireEl<HTMLButtonElement>("pad-reset-btn").addEventListener("click", () => {
    void padController
      .resetDefaults()
      .then((res) => {
        if (!res.ok) notify(res.message, "error");
        else notify("Restored OwO Pad defaults", "ok");
      })
      .catch(notifyError);
  });

  const renderPadPanel = (padState: OwOPadState): void => {
    padDeviceLabel.textContent = padState.deviceName;
    padTransportPill.textContent =
      padState.connectedMode === "webhid"
        ? "WebHID"
        : padState.connectedMode === "broker"
          ? "Broker (IOKit HID)"
          : "Virtual";
    applySemanticPillState(
      padTransportPill,
      padState.connectedMode === "virtual" ? "idle" : "happy",
    );
    padConnectBtn.hidden = padState.connectedMode !== "virtual";
    padDisconnectBtn.hidden = padState.connectedMode === "virtual";
    padEventNote.textContent = padState.lastEventNote;

    padLayerTabs.replaceChildren();
    for (let l = 0; l < OWO_PAD_LAYER_COUNT; l += 1) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hw-seg-btn";
      const activeLayer = padState.activeLayer === l;
      btn.classList.toggle("is-active", activeLayer);
      btn.setAttribute("aria-pressed", String(activeLayer));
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
      const selected = selectedPadKey === keyIdx;
      btn.classList.toggle("is-selected", selected);
      btn.setAttribute("aria-pressed", String(selected));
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
  // Wait for deferred /hardware-bootstrap.js (injected by owo-control) to hydrate X-OwO-Token before calling /api/theme.
  if (document.readyState === "complete") {
    void themeSync.hydrate();
    void stateWatch.hydrate();
  } else {
    window.addEventListener(
      "load",
      () => {
        void themeSync.hydrate();
        void stateWatch.hydrate();
      },
      { once: true },
    );
  }
  window.addEventListener("pagehide", () => {
    themeSync.dispose();
    stateWatch.dispose();
    if (viewerShellPromise) {
      void viewerShellPromise.then((shell) => shell.dispose());
    }
  });
}

if (typeof document !== "undefined") {
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrapHardwareUi, { once: true });
  } else {
    bootstrapHardwareUi();
  }
}

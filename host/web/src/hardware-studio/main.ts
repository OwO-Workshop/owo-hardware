import "./styles.css";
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
  BUILT_IN_ACTIONS,
  DEFAULT_HOTKEY_CONFIG,
  KEYPAD_PROFILES,
  SELECTABLE_HOTKEY_NAMES,
  actionRequiresApproval,
  formatActionsJson,
  formatHotkeysJson,
  parseActionsEntries,
  parseHotkeyConfig,
  parseKeypadProfile,
  resolveHardwareStudioRoute,
  validateActionEntry,
  validateHotkeyConfig,
  type HardwareStudioRoute,
  type HelperActionEntry,
  type HelperActionKind,
  type HotkeyConfig,
  type KeypadProfile,
} from "./helper-config.js";
import {
  createHardwareControlClient,
  type HelperAutomationTargetStatus,
  type HelperStatusResponse,
} from "./control-client.js";

const KEYPAD_PROFILE_STORAGE_KEY = "owo-hardware-studio-keypad-profile";
const DEFAULT_AUTOMATION_TARGETS: readonly HelperAutomationTargetStatus[] = [
  { bundle_id: "com.googlecode.iterm2", name: "iTerm2", granted: false },
  { bundle_id: "com.mitchellh.ghostty", name: "Ghostty", granted: false },
];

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
    throw new Error(`Missing required Hardware Studio DOM element #${id}`);
  }
  return node as T;
}

function loadStoredKeypadProfile(): KeypadProfile {
  try {
    return parseKeypadProfile(window.localStorage.getItem(KEYPAD_PROFILE_STORAGE_KEY));
  } catch {
    return "owoPad";
  }
}

function saveStoredKeypadProfile(profile: KeypadProfile): void {
  try {
    window.localStorage.setItem(KEYPAD_PROFILE_STORAGE_KEY, profile);
  } catch {
    // Ignore storage quota / privacy mode restrictions.
  }
}

function bootstrapHardwareStudio(): void {
  const controlClient = createHardwareControlClient();
  const padController = new OwOPadController({ matrixPollIntervalMs: 0 });

  // Transport badge in header
  const transportMode = getOwOUI().transport?.() ?? "offline";
  const transportBadge = requireEl<HTMLSpanElement>("hw-transport-badge");
  transportBadge.textContent =
    transportMode === "owo-ui"
      ? "OwO Mux (owo-ui://)"
      : transportMode === "loopback"
        ? "Loopback Browser"
        : "Offline Preview";

  // Route / Tab management
  const tabButtons = Array.from(document.querySelectorAll<HTMLButtonElement>(".hw-tab"));
  const panels: Record<HardwareStudioRoute, HTMLElement> = {
    keys: requireEl<HTMLElement>("panel-keys"),
    pad: requireEl<HTMLElement>("panel-pad"),
    setup: requireEl<HTMLElement>("panel-setup"),
  };

  const setActiveRoute = (route: HardwareStudioRoute, syncHash: boolean = false): void => {
    for (const btn of tabButtons) {
      const active = btn.dataset.route === route;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", String(active));
    }
    panels.keys.hidden = route !== "keys";
    panels.pad.hidden = route !== "pad";
    panels.setup.hidden = route !== "setup";
    if (syncHash && typeof window !== "undefined") {
      const targetHash = `#${route}`;
      if (window.location.hash !== targetHash && typeof window.history?.replaceState === "function") {
        window.history.replaceState(null, "", targetHash);
      }
    }
    if (route === "setup") {
      void refreshHelperStatus();
    }
  };

  for (const btn of tabButtons) {
    btn.addEventListener("click", () => {
      const route = btn.dataset.route as HardwareStudioRoute | undefined;
      if (route) {
        setActiveRoute(route, true);
      }
    });
  }

  window.addEventListener("hashchange", () => {
    setActiveRoute(resolveHardwareStudioRoute(window.location.pathname, window.location.hash));
  });

  // =========================================================================
  // TAB 1: CONFIGURE KEYS (menubar.swift parity)
  // =========================================================================
  let keypadProfile: KeypadProfile = loadStoredKeypadProfile();
  let savedHotkeys: HotkeyConfig = DEFAULT_HOTKEY_CONFIG;
  let draftHotkeys: HotkeyConfig = DEFAULT_HOTKEY_CONFIG;
  let savedActions: readonly HelperActionEntry[] | null = [
    { kind: "type", text: "" },
    { kind: "type", text: "" },
    { kind: "type", text: "" },
  ];
  let draftActions: HelperActionEntry[] = [
    { kind: "type", text: "" },
    { kind: "type", text: "" },
    { kind: "type", text: "" },
  ];

  const profileBar = requireEl<HTMLDivElement>("keypad-profile-bar");
  const macroRowEl = requireEl<HTMLDivElement>("keypad-macro-row");
  const mainRowEl = requireEl<HTMLDivElement>("keypad-main-row");
  const profileDescEl = requireEl<HTMLParagraphElement>("keypad-profile-description");
  const macroSubtitleEl = requireEl<HTMLParagraphElement>("macro-keys-subtitle");
  const actionsRowsEl = requireEl<HTMLDivElement>("actions-rows");
  const actionsErrorBox = requireEl<HTMLDivElement>("actions-error-box");
  const actionsApprovalHint = requireEl<HTMLSpanElement>("actions-approval-hint");
  const actionsStatusNote = requireEl<HTMLSpanElement>("actions-status-note");
  const actionsRevertBtn = requireEl<HTMLButtonElement>("actions-revert-btn");
  const actionsSaveBtn = requireEl<HTMLButtonElement>("actions-save-btn");

  const hotkeysPickersEl = requireEl<HTMLDivElement>("hotkeys-pickers");
  const hotkeysStatusNote = requireEl<HTMLSpanElement>("hotkeys-status-note");
  const hotkeysResetBtn = requireEl<HTMLButtonElement>("hotkeys-reset-btn");
  const hotkeysSaveBtn = requireEl<HTMLButtonElement>("hotkeys-save-btn");

  const areActionsDirty = (): boolean => {
    if (!savedActions) return false;
    return JSON.stringify(draftActions) !== JSON.stringify(savedActions);
  };

  const areHotkeysDirty = (): boolean =>
    draftHotkeys.hop !== savedHotkeys.hop ||
    draftHotkeys.macros[0] !== savedHotkeys.macros[0] ||
    draftHotkeys.macros[1] !== savedHotkeys.macros[1] ||
    draftHotkeys.macros[2] !== savedHotkeys.macros[2];

  const renderKeypadDiagram = (): void => {
    profileBar.replaceChildren();
    for (const profile of KEYPAD_PROFILES) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hw-seg-btn";
      btn.classList.toggle("is-active", keypadProfile === profile.id);
      btn.textContent = profile.shortTitle;
      btn.addEventListener("click", () => {
        keypadProfile = profile.id;
        saveStoredKeypadProfile(profile.id);
        renderKeypadDiagram();
      });
      profileBar.appendChild(btn);
    }

    const [m1, m2, m3] = savedHotkeys.macros;
    macroSubtitleEl.textContent = `${m1}, ${m2}, ${m3} — left to right (~/.config/owo/actions.json)`;

    macroRowEl.hidden = keypadProfile !== "wootingUwu";
    macroRowEl.replaceChildren();
    if (keypadProfile === "wootingUwu") {
      const miniCaps: readonly [string, string][] = [
        ["M1", m1],
        ["M2", m2],
        ["M3", m3],
      ];
      for (const [legend, sends] of miniCaps) {
        const cap = document.createElement("div");
        cap.className = "hw-mini-cap";
        const legendSpan = document.createElement("span");
        legendSpan.textContent = legend;
        const sendsSpan = document.createElement("span");
        sendsSpan.className = "hw-mini-cap-key";
        sendsSpan.textContent = sends;
        cap.append(legendSpan, sendsSpan);
        macroRowEl.appendChild(cap);
      }
    }

    mainRowEl.replaceChildren();
    const mainCaps: readonly [string, string][] = [
      ["talk.", "Right Ctrl"],
      ["hop.", savedHotkeys.hop],
      ["confirm.", "Return"],
    ];
    for (const [legend, sends] of mainCaps) {
      const cap = document.createElement("div");
      cap.className = "hw-keycap";
      const legendEl = document.createElement("span");
      legendEl.className = "hw-keycap-legend";
      legendEl.textContent = legend;
      const sendsEl = document.createElement("span");
      sendsEl.className = "hw-keycap-sends";
      sendsEl.textContent = sends;
      cap.append(legendEl, sendsEl);
      mainRowEl.appendChild(cap);
    }

    if (keypadProfile === "owoPad") {
      profileDescEl.textContent = `OwO Pad (3-key): Hold Hop + Left/Right for ${m1}/${m2}; Hold Confirm + Left for ${m3}.`;
    } else if (keypadProfile === "wootingUwu") {
      profileDescEl.textContent =
        "Wooting UwU (6-key): hardware keycodes live in Wootility onboard slot 1; configure M1–M3 actions and hotkeys below.";
    } else {
      profileDescEl.textContent = `Custom keypad: map Right Ctrl (Talk), ${savedHotkeys.hop} (Hop), Return (Confirm), and ${m1}, ${m2}, ${m3} (Macros 1–3).`;
    }
  };

  const hintForActionKind = (kind: HelperActionKind): string => {
    switch (kind) {
      case "type":
        return "text to type, never a Return";
      case "run":
        return "a shell command";
      case "script":
        return "a bash or AppleScript file";
      case "action":
        return "built-in OwO Helper action";
      case "odd":
        return "";
    }
  };

  const renderActionsEditor = (): void => {
    actionsRowsEl.replaceChildren();
    if (!savedActions) {
      actionsErrorBox.hidden = false;
      actionsErrorBox.textContent =
        "Your ~/.config/owo/actions.json isn't a JSON list, so Hardware Studio won't overwrite it.";
      actionsRevertBtn.disabled = true;
      actionsSaveBtn.disabled = true;
      actionsApprovalHint.hidden = true;
      return;
    }

    actionsErrorBox.hidden = true;
    const needsApproval = draftActions.some(actionRequiresApproval);
    actionsApprovalHint.hidden = !needsApproval;

    for (let index = 0; index < 3; index += 1) {
      const entry = draftActions[index] ?? { kind: "type", text: "" };
      const row = document.createElement("div");
      row.className = "hw-action-row";

      const badge = document.createElement("div");
      badge.className = "hw-pos-badge";
      const dots = document.createElement("span");
      dots.className = "hw-pos-dots";
      for (let k = 0; k < 3; k += 1) {
        const dot = document.createElement("span");
        dot.className = k === index ? "hw-pos-dot is-current" : "hw-pos-dot";
        dots.appendChild(dot);
      }
      const labelSpan = document.createElement("span");
      labelSpan.textContent = `M${index + 1}`;
      badge.append(dots, labelSpan);

      const kindSelect = document.createElement("select");
      kindSelect.className = "owo-select";
      kindSelect.setAttribute("aria-label", `Macro ${index + 1} type`);
      const kindOptions: readonly [HelperActionKind, string][] = [
        ["type", "Type"],
        ["run", "Run"],
        ["script", "Script"],
        ["action", "Action"],
      ];
      for (const [val, label] of kindOptions) {
        const opt = document.createElement("option");
        opt.value = val;
        opt.textContent = label;
        if (entry.kind === val) opt.selected = true;
        kindSelect.appendChild(opt);
      }
      if (savedActions[index]?.kind === "odd") {
        const opt = document.createElement("option");
        opt.value = "odd";
        opt.textContent = "As is";
        if (entry.kind === "odd") opt.selected = true;
        kindSelect.appendChild(opt);
      }

      kindSelect.addEventListener("change", () => {
        const nextKind = kindSelect.value as HelperActionKind;
        const current = draftActions[index] ?? entry;
        if (nextKind === "odd" && savedActions?.[index]) {
          draftActions[index] = savedActions[index]!;
        } else if (nextKind === "action") {
          draftActions[index] = { kind: "action", text: BUILT_IN_ACTIONS[0]!.id };
        } else if (current.kind === "odd" || current.kind === "action") {
          draftActions[index] = { kind: nextKind, text: "" };
        } else {
          draftActions[index] = { kind: nextKind, text: current.text };
        }
        renderActionsEditor();
      });

      let valueControl: HTMLElement;
      if (entry.kind === "action") {
        const actionSelect = document.createElement("select");
        actionSelect.className = "owo-select";
        actionSelect.setAttribute("aria-label", `Macro ${index + 1} built-in action`);
        for (const builtIn of BUILT_IN_ACTIONS) {
          const opt = document.createElement("option");
          opt.value = builtIn.id;
          opt.textContent = builtIn.title;
          if (entry.text === builtIn.id) opt.selected = true;
          actionSelect.appendChild(opt);
        }
        actionSelect.addEventListener("change", () => {
          draftActions[index] = { kind: "action", text: actionSelect.value };
          syncActionButtons();
        });
        valueControl = actionSelect;
      } else {
        const input = document.createElement("input");
        input.type = "text";
        input.className = entry.kind === "type" ? "owo-input" : "owo-input hw-mono";
        input.value = entry.text;
        input.placeholder = hintForActionKind(entry.kind);
        input.disabled = entry.kind === "odd";
        input.setAttribute("aria-label", `Macro ${index + 1} value`);
        input.addEventListener("input", () => {
          draftActions[index] = { kind: entry.kind, text: input.value };
          syncActionButtons();
        });
        valueControl = input;
      }

      row.append(badge, kindSelect, valueControl);
      actionsRowsEl.appendChild(row);
    }

    syncActionButtons();
  };

  const syncActionButtons = (): void => {
    const dirty = areActionsDirty();
    actionsRevertBtn.disabled = !dirty;
    actionsSaveBtn.disabled = !savedActions || !dirty;
    actionsApprovalHint.hidden = !draftActions.some(actionRequiresApproval);
  };

  actionsRevertBtn.addEventListener("click", () => {
    if (savedActions) {
      draftActions = savedActions.map((item) => ({ ...item }));
      actionsStatusNote.textContent = "Reverted unsaved changes.";
      renderActionsEditor();
    }
  });

  const isApprovalRequiredResponse = (res: Record<string, unknown>): boolean =>
    res.approval_required === true || res.status === "approval_required";

  actionsSaveBtn.addEventListener("click", () => {
    const snapshot = draftActions.map((item) => ({ ...item }));
    for (let i = 0; i < snapshot.length; i += 1) {
      const check = validateActionEntry(snapshot[i]!);
      if (!check.ok) {
        actionsStatusNote.textContent = `M${i + 1}: ${check.message}`;
        notify(`M${i + 1}: ${check.message}`, "error");
        return;
      }
    }
    const serialized = formatActionsJson(snapshot);
    void controlClient
      .setConfig("actions", "actions", serialized)
      .then(async (res) => {
        if (isApprovalRequiredResponse(res)) {
          actionsStatusNote.textContent = "Approval required for run/script entry — confirm in OwO Control.";
          notify("Staged Micro-Approval Card for run/script action.", "warn");
          return;
        }
        savedActions = snapshot;
        actionsStatusNote.textContent = "Saved actions.json.";
        notify("Saved actions.json", "ok");
        syncActionButtons();
        try {
          await controlClient.reloadHelperConfig();
        } catch {
          // Helper may be offline; config file is already persisted.
        }
      })
      .catch((err: unknown) => {
        const message = err instanceof Error ? err.message : String(err);
        actionsStatusNote.textContent = `Save failed: ${message}`;
        notify(message, "error");
      });
  });

  const renderHotkeysEditor = (): void => {
    hotkeysPickersEl.replaceChildren();
    const fields: readonly { label: string; value: string; onChange: (val: string) => void }[] = [
      {
        label: "Hop",
        value: draftHotkeys.hop,
        onChange: (val) => {
          draftHotkeys = { ...draftHotkeys, hop: val };
          syncHotkeyButtons();
        },
      },
      {
        label: "Macro 1",
        value: draftHotkeys.macros[0],
        onChange: (val) => {
          draftHotkeys = { ...draftHotkeys, macros: [val, draftHotkeys.macros[1], draftHotkeys.macros[2]] };
          syncHotkeyButtons();
        },
      },
      {
        label: "Macro 2",
        value: draftHotkeys.macros[1],
        onChange: (val) => {
          draftHotkeys = { ...draftHotkeys, macros: [draftHotkeys.macros[0], val, draftHotkeys.macros[2]] };
          syncHotkeyButtons();
        },
      },
      {
        label: "Macro 3",
        value: draftHotkeys.macros[2],
        onChange: (val) => {
          draftHotkeys = { ...draftHotkeys, macros: [draftHotkeys.macros[0], draftHotkeys.macros[1], val] };
          syncHotkeyButtons();
        },
      },
    ];

    for (const field of fields) {
      const wrapper = document.createElement("label");
      wrapper.className = "hw-field";
      const labelSpan = document.createElement("span");
      labelSpan.textContent = field.label;
      const select = document.createElement("select");
      select.className = "owo-select";
      for (const name of SELECTABLE_HOTKEY_NAMES) {
        const opt = document.createElement("option");
        opt.value = name;
        opt.textContent = name;
        if (name === field.value) opt.selected = true;
        select.appendChild(opt);
      }
      select.addEventListener("change", () => field.onChange(select.value));
      wrapper.append(labelSpan, select);
      hotkeysPickersEl.appendChild(wrapper);
    }
    syncHotkeyButtons();
  };

  const syncHotkeyButtons = (): void => {
    const dirty = areHotkeysDirty();
    const isDefault =
      savedHotkeys.hop === DEFAULT_HOTKEY_CONFIG.hop &&
      savedHotkeys.macros.join(",") === DEFAULT_HOTKEY_CONFIG.macros.join(",") &&
      !dirty;
    hotkeysSaveBtn.disabled = !dirty;
    hotkeysResetBtn.disabled = isDefault;
  };

  const applyHotkeys = (next: HotkeyConfig): void => {
    const validated = validateHotkeyConfig(next);
    if (!validated.ok) {
      hotkeysStatusNote.textContent = validated.message;
      notify(validated.message, "error");
      return;
    }
    const serialized = formatHotkeysJson(validated.value);
    void controlClient
      .setConfig("hotkeys", "hotkeys", serialized)
      .then(async (res) => {
        if (isApprovalRequiredResponse(res)) {
          hotkeysStatusNote.textContent = "Approval required to update hotkeys.json — confirm in OwO Control.";
          notify("Staged Micro-Approval Card for hotkeys.json.", "warn");
          return;
        }
        savedHotkeys = validated.value;
        draftHotkeys = validated.value;
        hotkeysStatusNote.textContent = "Saved hotkeys.json.";
        notify("Saved hotkeys.json", "ok");
        renderKeypadDiagram();
        renderHotkeysEditor();
        try {
          await controlClient.reloadHelperConfig();
        } catch {
          // Helper may be offline; config file is already persisted.
        }
      })
      .catch((err: unknown) => {
        const message = err instanceof Error ? err.message : String(err);
        hotkeysStatusNote.textContent = `Save failed: ${message}`;
        notify(message, "error");
      });
  };

  hotkeysSaveBtn.addEventListener("click", () => applyHotkeys(draftHotkeys));
  hotkeysResetBtn.addEventListener("click", () => {
    const alreadyDefault =
      savedHotkeys.hop === DEFAULT_HOTKEY_CONFIG.hop &&
      savedHotkeys.macros.join(",") === DEFAULT_HOTKEY_CONFIG.macros.join(",");
    if (alreadyDefault) {
      draftHotkeys = DEFAULT_HOTKEY_CONFIG;
      hotkeysStatusNote.textContent = "";
      renderHotkeysEditor();
      return;
    }
    applyHotkeys(DEFAULT_HOTKEY_CONFIG);
  });

  const hydrateConfigFromControl = async (): Promise<void> => {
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

      const rawHotkeys = (data.hotkeys ?? effective.hotkeys) as string | Record<string, unknown> | undefined;
      if (rawHotkeys !== undefined) {
        const parsedHotkeys = parseHotkeyConfig(rawHotkeys);
        if (parsedHotkeys.ok) {
          savedHotkeys = parsedHotkeys.value;
          draftHotkeys = parsedHotkeys.value;
        } else {
          hotkeysStatusNote.textContent = parsedHotkeys.message;
        }
      }

      const rawActions = (data.actions ?? effective.actions) as string | unknown[] | undefined;
      if (rawActions !== undefined) {
        const parsedActions = parseActionsEntries(rawActions);
        if (parsedActions.ok) {
          savedActions = parsedActions.entries;
          draftActions = parsedActions.entries.map((e) => ({ ...e }));
        } else {
          savedActions = null;
          draftActions = [];
          actionsStatusNote.textContent = parsedActions.message;
        }
      }
    } catch {
      // Offline preview mode: keep defaults editable in memory.
      actionsStatusNote.textContent = "Offline preview — open via owo ui hardware to persist changes.";
    }
    renderKeypadDiagram();
    renderActionsEditor();
    renderHotkeysEditor();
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

  // =========================================================================
  // TAB 3: SETUP & PERMISSIONS (/api/svc/helper/*)
  // =========================================================================
  const helperOfflineBanner = requireEl<HTMLDivElement>("helper-offline-banner");
  const helperAxPill = requireEl<HTMLSpanElement>("helper-ax-pill");
  const helperAxDesc = requireEl<HTMLParagraphElement>("helper-ax-desc");
  const helperHotkeysPill = requireEl<HTMLSpanElement>("helper-hotkeys-pill");
  const helperHotkeyErrors = requireEl<HTMLUListElement>("helper-hotkey-errors");
  const helperAutomationList = requireEl<HTMLDivElement>("helper-automation-list");

  const renderHelperStatus = (status: HelperStatusResponse | null, errorMessage?: string): void => {
    if (!status) {
      helperOfflineBanner.hidden = false;
      helperOfflineBanner.textContent =
        errorMessage ?? "OwO Helper daemon is not reachable. Start OwO Helper and refresh.";
      helperAxPill.textContent = "Unavailable";
      helperHotkeysPill.textContent = "—";
      helperHotkeyErrors.hidden = true;
      renderAutomationRows(DEFAULT_AUTOMATION_TARGETS);
      return;
    }

    helperOfflineBanner.hidden = true;
    helperAxPill.textContent = status.accessibility_trusted ? "Granted" : "Not Granted";
    helperAxDesc.textContent = status.accessibility_trusted
      ? "On — Macro keys can type."
      : "Off — Macro keys can't type until Accessibility is granted.";
    helperHotkeysPill.textContent = `${status.hotkeys_loaded} active`;

    helperHotkeyErrors.replaceChildren();
    if (status.hotkey_errors.length > 0) {
      helperHotkeyErrors.hidden = false;
      for (const errText of status.hotkey_errors) {
        const li = document.createElement("li");
        li.textContent = errText;
        helperHotkeyErrors.appendChild(li);
      }
    } else {
      helperHotkeyErrors.hidden = true;
    }

    const targets = status.automation.length > 0 ? status.automation : DEFAULT_AUTOMATION_TARGETS;
    renderAutomationRows(targets);
  };

  const renderAutomationRows = (targets: readonly HelperAutomationTargetStatus[]): void => {
    helperAutomationList.replaceChildren();
    for (const target of targets) {
      const row = document.createElement("div");
      row.className = "hw-automation-row";

      const info = document.createElement("div");
      const title = document.createElement("strong");
      title.textContent = target.name ?? target.bundle_id;
      const sub = document.createElement("p");
      sub.className = "hw-muted hw-mono";
      sub.textContent = target.bundle_id;
      info.append(title, sub);

      const controls = document.createElement("div");
      controls.className = "hw-btn-row";
      const pill = document.createElement("span");
      pill.className = "owo-pill";
      pill.textContent = target.granted ? "Granted" : (target.status ?? "Not Granted");

      const askBtn = document.createElement("button");
      askBtn.type = "button";
      askBtn.className = "owo-btn";
      askBtn.textContent = "Ask Permission";
      askBtn.addEventListener("click", () => {
        void controlClient
          .askAutomation(target.bundle_id)
          .then(() => {
            notify(`Requested Automation permission for ${target.name ?? target.bundle_id}`, "ok");
            return refreshHelperStatus();
          })
          .catch((err: unknown) => {
            notify(err instanceof Error ? err.message : String(err), "error");
          });
      });

      controls.append(pill, askBtn);
      row.append(info, controls);
      helperAutomationList.appendChild(row);
    }
  };

  const refreshHelperStatus = async (): Promise<void> => {
    try {
      const status = await controlClient.getHelperStatus();
      renderHelperStatus(status);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err);
      renderHelperStatus(null, `OwO Helper unavailable: ${message}`);
    }
  };

  requireEl<HTMLButtonElement>("helper-refresh-btn").addEventListener("click", () => {
    void refreshHelperStatus();
  });

  requireEl<HTMLButtonElement>("helper-reload-btn").addEventListener("click", () => {
    void controlClient
      .reloadHelperConfig()
      .then(() => {
        notify("Reloaded OwO Helper config", "ok");
        return refreshHelperStatus();
      })
      .catch((err: unknown) => {
        notify(err instanceof Error ? err.message : String(err), "error");
      });
  });

  requireEl<HTMLButtonElement>("helper-request-ax-btn").addEventListener("click", () => {
    void controlClient
      .requestAccessibility()
      .then(() => {
        notify("Accessibility prompt requested from OwO Helper", "ok");
        return refreshHelperStatus();
      })
      .catch((err: unknown) => {
        notify(err instanceof Error ? err.message : String(err), "error");
      });
  });

  requireEl<HTMLButtonElement>("helper-open-ax-btn").addEventListener("click", () => {
    void controlClient
      .openSettingsPane("accessibility")
      .then(() => notify("Opened Accessibility settings", "ok"))
      .catch((err: unknown) => notify(err instanceof Error ? err.message : String(err), "error"));
  });

  requireEl<HTMLButtonElement>("helper-open-auto-btn").addEventListener("click", () => {
    void controlClient
      .openSettingsPane("automation")
      .then(() => notify("Opened Automation settings", "ok"))
      .catch((err: unknown) => notify(err instanceof Error ? err.message : String(err), "error"));
  });

  // Initial route + hydration
  const initialRoute = resolveHardwareStudioRoute(window.location.pathname, window.location.hash);
  setActiveRoute(initialRoute);
  void hydrateConfigFromControl();
}

if (typeof document !== "undefined") {
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrapHardwareStudio, { once: true });
  } else {
    bootstrapHardwareStudio();
  }
}

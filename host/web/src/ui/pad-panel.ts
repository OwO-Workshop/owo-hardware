import { OWO_PAD_RGB_HARD_MAX_CAP_MA } from "@owo-workshop/protocol";
import {
  OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID,
  OWO_PAD_KEY_COUNT,
  OWO_PAD_LAYER_COUNT,
  PAD_COMMON_KEYCODES,
  extractMacroSlotIndex,
  findHelperActionPreset,
  isWebHidSupported,
  resolveQmkKeycode,
  type OwOPadController,
  type OwOPadState,
} from "../pad-controller.js";
import { requireElement, setInputValueIfUnfocused, showToast } from "./dom.js";

export interface PadPanelController {
  render(padState: OwOPadState): void;
  selectKey(keyIndex: 0 | 1 | 2): void;
}

export function mountPadPanel(deps: {
  readonly padController: OwOPadController;
  readonly onSyncPadRgb: () => void;
}): PadPanelController {
  const { padController, onSyncPadRgb } = deps;
  let selectedPadKeyIndex: 0 | 1 | 2 = 0;
  let lastSelectedKeyAddress = "";
  let lastSelectedPadBindingSignature = "";

  const padLayerButtons: HTMLButtonElement[] = [];
  const padKeyButtons: { button: HTMLButtonElement; labelEl: HTMLElement; codeEl: HTMLElement }[] = [];

  const layerTabs = requireElement<HTMLDivElement>("pad-layer-tabs");
  layerTabs.replaceChildren();
  for (let layerIndex = 0; layerIndex < OWO_PAD_LAYER_COUNT; layerIndex += 1) {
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
  keysVisual.replaceChildren();
  for (let index = 0; index < OWO_PAD_KEY_COUNT; index += 1) {
    const keyIndex = index as 0 | 1 | 2;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "xda-key-btn";
    const labelEl = document.createElement("strong");
    const codeEl = document.createElement("span");
    codeEl.className = "xda-key-code";
    btn.append(labelEl, codeEl);

    btn.addEventListener("click", () => {
      if (selectedPadKeyIndex !== keyIndex) {
        selectedPadKeyIndex = keyIndex;
        render(padController.getState());
      }
    });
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

  const keycodeDatalist = requireElement<HTMLDataListElement>("pad-keycode-list");
  keycodeDatalist.replaceChildren();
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

  const savePadKeyBtn = requireElement<HTMLButtonElement>("save-pad-key-btn");
  savePadKeyBtn.addEventListener("click", () => {
    const label = requireElement<HTMLInputElement>("pad-key-label").value.trim() || `Key ${selectedPadKeyIndex + 1}`;
    const keycode = requireElement<HTMLInputElement>("pad-key-code").value.trim();
    const macroText = requireElement<HTMLInputElement>("pad-key-macro").value;
    const targetLayer = padController.getState().activeLayer;
    const targetKey = selectedPadKeyIndex;
    void padController
      .updateKeyBinding(targetLayer, targetKey, {
        label,
        keycode,
        macroText,
      })
      .then((res) => {
        if (!res.ok) {
          showToast(res.message, true);
          return;
        }
        const savedKeycode = padController.getState().layers[targetLayer]?.[targetKey]?.keycode ?? keycode;
        showToast(`Saved ${label} (${savedKeycode})`);
      });
  });

  const focusAttentionPreset = findHelperActionPreset(OWO_HELPER_FOCUS_NEXT_ATTENTION_ACTION_ID);
  if (focusAttentionPreset && savePadKeyBtn.parentElement && !document.getElementById("bind-helper-next-attention-btn")) {
    const helperRow = document.createElement("div");
    helperRow.className = "field-row";

    const helperBtn = document.createElement("button");
    helperBtn.id = "bind-helper-next-attention-btn";
    helperBtn.type = "button";
    helperBtn.className = "btn btn--ghost btn--full";
    helperBtn.textContent = `Bind Key to ${focusAttentionPreset.label} (${focusAttentionPreset.recommendedKeycode})`;
    helperBtn.addEventListener("click", () => {
      const targetLayer = padController.getState().activeLayer;
      const targetKey = selectedPadKeyIndex;
      void padController
        .bindHelperActionPreset(targetLayer, targetKey, focusAttentionPreset.actionId)
        .then((res) => {
          if (!res.ok) {
            showToast(res.message, true);
            return;
          }
          showToast(`Bound ${focusAttentionPreset.keyLabel} (${focusAttentionPreset.recommendedKeycode}) -> ${focusAttentionPreset.actionId}`);
        });
    });

    const helperHint = document.createElement("p");
    helperHint.className = "helper-note";
    helperHint.textContent = `${focusAttentionPreset.description} (${focusAttentionPreset.helperActionJson})`;

    helperRow.append(helperBtn, helperHint);
    savePadKeyBtn.insertAdjacentElement("afterend", helperRow);
  }

  requireElement<HTMLButtonElement>("apply-talk-hop-confirm-preset-btn").addEventListener("click", () => {
    void padController.applyTalkHopConfirmPreset().then((res) => {
      if (!res.ok) showToast(res.message, true);
      else showToast("Applied Talk / Hop / Confirm preset (4 layers)");
    });
  });

  requireElement<HTMLButtonElement>("pad-sync-now-btn").addEventListener("click", onSyncPadRgb);
  requireElement<HTMLButtonElement>("pad-reset-defaults-btn").addEventListener("click", () => {
    void padController.resetDefaults().then((res) => {
      if (!res.ok) showToast(res.message, true);
      else showToast("Restored OwO Pad factory keymaps & RGB");
    });
  });

  const render = (padState: OwOPadState): void => {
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
    const resolvedSelected = selected ? resolveQmkKeycode(selected.keycode) : null;
    const macroSlot = resolvedSelected?.ok ? extractMacroSlotIndex(resolvedSelected.code) : null;
    const effectiveMacroText =
      macroSlot !== null ? (padState.macros[macroSlot] ?? selected?.macroText ?? "") : (selected?.macroText ?? "");

    const keyAddress = `${padState.activeLayer}:${selectedPadKeyIndex}`;
    const bindingSignature = `${keyAddress}:${selected?.label ?? ""}:${selected?.keycode ?? ""}:${effectiveMacroText}`;

    if (selected) {
      const labelInput = requireElement<HTMLInputElement>("pad-key-label");
      const codeInput = requireElement<HTMLInputElement>("pad-key-code");
      const macroInput = requireElement<HTMLInputElement>("pad-key-macro");

      if (keyAddress !== lastSelectedKeyAddress) {
        // Switching active key or layer always syncs all three inputs even if one held focus.
        lastSelectedKeyAddress = keyAddress;
        lastSelectedPadBindingSignature = bindingSignature;
        labelInput.value = selected.label;
        codeInput.value = selected.keycode;
        macroInput.value = effectiveMacroText;
      } else if (bindingSignature !== lastSelectedPadBindingSignature) {
        const anyFocused =
          document.activeElement === labelInput ||
          document.activeElement === codeInput ||
          document.activeElement === macroInput;
        setInputValueIfUnfocused(labelInput, selected.label);
        setInputValueIfUnfocused(codeInput, selected.keycode);
        setInputValueIfUnfocused(macroInput, effectiveMacroText);
        if (!anyFocused) {
          lastSelectedPadBindingSignature = bindingSignature;
        }
      }
    }

    requireElement<HTMLSpanElement>("pad-rgb-readout").textContent =
      `${padState.rgbEstMa} / ${OWO_PAD_RGB_HARD_MAX_CAP_MA} mA${padState.rgbClamped ? " (clamped)" : ""}`;
  };

  return {
    render,
    selectKey(keyIndex: 0 | 1 | 2): void {
      selectedPadKeyIndex = keyIndex;
      render(padController.getState());
    },
  };
}

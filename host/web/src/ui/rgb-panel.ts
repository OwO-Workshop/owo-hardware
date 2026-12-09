import { OWO_RGB_MODES, type OwoRgbMode } from "@owo-workshop/protocol";
import type { OwoTerminalController, TerminalUiState } from "../terminal-controller.js";
import { reportIfFailed, requireElement, setInputValueIfUnfocused, showToast } from "./dom.js";
import { createLeadingTrailingThrottle } from "./throttle.js";

/** ~20 Hz cap for live color picker / slider drags so USB serial writes never back up. */
export const RGB_SLIDER_THROTTLE_INTERVAL_MS = 50;

export interface RgbPanelController {
  render(state: TerminalUiState): void;
  dispose(): void;
}

export function mountRgbPanel(deps: {
  readonly terminalController: OwoTerminalController;
  readonly onSyncPadRgb: () => void;
}): RgbPanelController {
  const { terminalController, onSyncPadRgb } = deps;
  const rgbModeButtons = new Map<OwoRgbMode, HTMLButtonElement>();

  const applyRgbFromInputs = (): void => {
    const state = terminalController.getState();
    const color = requireElement<HTMLInputElement>("rgb-color").value;
    const brightness = Number(requireElement<HTMLInputElement>("rgb-brightness").value);
    const speed = Number(requireElement<HTMLInputElement>("rgb-speed").value);
    void terminalController
      .setAmbientRgb({ mode: state.rgbMode, color, brightness, speed })
      .then(reportIfFailed);
  };

  const throttledApplyRgb = createLeadingTrailingThrottle(
    applyRgbFromInputs,
    RGB_SLIDER_THROTTLE_INTERVAL_MS,
  );

  const modeGrid = requireElement<HTMLDivElement>("rgb-mode-grid");
  modeGrid.replaceChildren();
  for (const mode of OWO_RGB_MODES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "tile-btn";
    btn.textContent = mode.replace("_", " ");
    btn.addEventListener("click", () => {
      throttledApplyRgb.cancel();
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

  const rgbColorInput = requireElement<HTMLInputElement>("rgb-color");
  rgbColorInput.addEventListener("input", () => {
    requireElement<HTMLInputElement>("rgb-hex-input").value = rgbColorInput.value.toUpperCase();
    throttledApplyRgb.trigger();
  });
  rgbColorInput.addEventListener("change", () => {
    throttledApplyRgb.cancel();
    applyRgbFromInputs();
  });

  requireElement<HTMLInputElement>("rgb-hex-input").addEventListener("change", (event) => {
    const raw = (event.target as HTMLInputElement).value.trim();
    if (/^#[0-9a-fA-F]{6}$/.test(raw)) {
      rgbColorInput.value = raw;
      throttledApplyRgb.cancel();
      applyRgbFromInputs();
    } else {
      showToast("Hex color must match #RRGGBB.", true);
    }
  });

  const rgbBrightnessInput = requireElement<HTMLInputElement>("rgb-brightness");
  rgbBrightnessInput.addEventListener("input", () => {
    requireElement<HTMLSpanElement>("rgb-brightness-val").textContent = `${rgbBrightnessInput.value}%`;
    throttledApplyRgb.trigger();
  });
  rgbBrightnessInput.addEventListener("change", () => {
    throttledApplyRgb.cancel();
    applyRgbFromInputs();
  });

  const rgbSpeedInput = requireElement<HTMLInputElement>("rgb-speed");
  rgbSpeedInput.addEventListener("input", () => {
    requireElement<HTMLSpanElement>("rgb-speed-val").textContent = `${rgbSpeedInput.value}%`;
    throttledApplyRgb.trigger();
  });
  rgbSpeedInput.addEventListener("change", () => {
    throttledApplyRgb.cancel();
    applyRgbFromInputs();
  });

  requireElement<HTMLInputElement>("rgb-cap-ma").addEventListener("change", (event) => {
    throttledApplyRgb.cancel();
    const capMa = Number((event.target as HTMLInputElement).value);
    void terminalController.updateConfig({ rgbCapMa: capMa }).then((res) => {
      if (!res.ok) {
        showToast(res.error.message, true);
        return;
      }
      applyRgbFromInputs();
    });
  });

  requireElement<HTMLButtonElement>("sync-pad-rgb-btn").addEventListener("click", onSyncPadRgb);

  const hexInput = requireElement<HTMLInputElement>("rgb-hex-input");
  const brightnessReadout = requireElement<HTMLSpanElement>("rgb-brightness-val");
  const speedReadout = requireElement<HTMLSpanElement>("rgb-speed-val");

  return {
    render(state: TerminalUiState): void {
      for (const [mode, btn] of rgbModeButtons.entries()) {
        btn.classList.toggle("is-active", state.rgbMode === mode);
      }

      setInputValueIfUnfocused(rgbColorInput, state.rgbColor);
      if (document.activeElement !== rgbColorInput) {
        setInputValueIfUnfocused(hexInput, state.rgbColor);
      }
      setInputValueIfUnfocused(rgbBrightnessInput, String(state.rgbBrightness));
      if (document.activeElement !== rgbBrightnessInput) {
        brightnessReadout.textContent = `${state.rgbBrightness}%`;
      }
      setInputValueIfUnfocused(rgbSpeedInput, String(state.rgbSpeed));
      if (document.activeElement !== rgbSpeedInput) {
        speedReadout.textContent = `${state.rgbSpeed}%`;
      }
      setInputValueIfUnfocused(requireElement<HTMLInputElement>("rgb-cap-ma"), String(state.rgbCapMa));
      requireElement<HTMLSpanElement>("rgb-cap-ma-val").textContent = `${state.rgbCapMa} mA`;

      requireElement<HTMLSpanElement>("rgb-power-readout").textContent = `${state.rgbEstMa} / ${state.rgbCapMa} mA`;
      const fillPercent = Math.min(100, Math.round((state.rgbEstMa / Math.max(1, state.rgbCapMa)) * 100));
      requireElement<HTMLDivElement>("rgb-power-fill").style.width = `${fillPercent}%`;
      requireElement<HTMLParagraphElement>("rgb-clamp-note").textContent = state.rgbClamped
        ? `Auto-clamped uniformly to stay within ${state.rgbCapMa} mA hardware ceiling.`
        : "Running within unclipped USB current budget.";
    },
    dispose(): void {
      throttledApplyRgb.cancel();
    },
  };
}

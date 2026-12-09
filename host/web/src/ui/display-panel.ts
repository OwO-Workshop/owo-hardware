import {
  OWO_AVATAR_ACCENT_HEX,
  OWO_AVATAR_STATES,
  type OwoAvatarState,
} from "@owo-workshop/protocol";
import type { BrowserFoleyPreviewer } from "../foley-audio-preview.js";
import type { OwoTerminalController, TerminalUiState } from "../terminal-controller.js";
import { reportIfFailed, requireElement, setInputValueIfUnfocused, showToast } from "./dom.js";

export interface DisplayPanelController {
  render(state: TerminalUiState): void;
}

export function mountDisplayPanel(deps: {
  readonly terminalController: OwoTerminalController;
  readonly foleyPreviewer: BrowserFoleyPreviewer;
}): DisplayPanelController {
  const { terminalController, foleyPreviewer } = deps;
  const avatarButtons = new Map<OwoAvatarState, HTMLButtonElement>();

  const avatarGrid = requireElement<HTMLDivElement>("avatar-grid");
  avatarGrid.replaceChildren();
  for (const avatarState of OWO_AVATAR_STATES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "tile-btn";
    const dot = document.createElement("span");
    dot.className = "swatch-dot";
    dot.style.background = OWO_AVATAR_ACCENT_HEX[avatarState];
    const label = document.createElement("span");
    label.textContent = `${avatarState.slice(0, 1).toUpperCase()}${avatarState.slice(1)}`;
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

  return {
    render(state: TerminalUiState): void {
      for (const [avatarState, btn] of avatarButtons.entries()) {
        btn.classList.toggle("is-active", state.activeAvatar === avatarState);
      }
      setInputValueIfUnfocused(
        requireElement<HTMLInputElement>("amoled-brightness"),
        String(state.amoledBrightness),
      );
      requireElement<HTMLSpanElement>("amoled-brightness-val").textContent = `${state.amoledBrightness} / 255`;
    },
  };
}

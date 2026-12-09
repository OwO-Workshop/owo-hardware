import {
  OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ,
  OWO_BUILTIN_FOLEY_CLIPS,
  synthesizeMonoPcm16Wav,
} from "@owo-workshop/protocol";
import type { BrowserFoleyPreviewer } from "../foley-audio-preview.js";
import type { OwoTerminalController, TerminalUiState } from "../terminal-controller.js";
import { reportIfFailed, requireElement, setInputValueIfUnfocused, showToast } from "./dom.js";

const MAX_WAV_ASSET_ID_LENGTH = 48;
const DEFAULT_WAV_ASSET_ID = "custom_clip";

/**
 * Resolves a WAV clip asset ID: preserves non-empty user input (up to 48 chars, validated
 * upstream by `isValidAssetId`) or derives a safe `[a-zA-Z0-9_-]` ID from the filename,
 * falling back to `custom_clip` when non-ASCII filenames (e.g. emoji) sanitize to empty.
 */
export function sanitizeWavAssetId(
  rawInput: string,
  fileName: string,
  fallbackId: string = DEFAULT_WAV_ASSET_ID,
): string {
  const explicit = rawInput.trim();
  if (explicit.length > 0) {
    return explicit.slice(0, MAX_WAV_ASSET_ID_LENGTH);
  }
  const stem = fileName.replace(/\.wav$/i, "");
  const cleaned = stem
    .replace(/[^a-zA-Z0-9_-]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, MAX_WAV_ASSET_ID_LENGTH);
  if (!/[a-zA-Z0-9]/.test(cleaned)) {
    return fallbackId;
  }
  return cleaned;
}

export interface FoleyPanelController {
  render(state: TerminalUiState): void;
}

export function mountFoleyPanel(deps: {
  readonly terminalController: OwoTerminalController;
  readonly foleyPreviewer: BrowserFoleyPreviewer;
}): FoleyPanelController {
  const { terminalController, foleyPreviewer } = deps;
  const stockFoleyButtons = new Map<string, HTMLButtonElement>();
  let lastRenderedAssetsSignature = "";

  const stockList = requireElement<HTMLDivElement>("stock-foley-list");
  stockList.replaceChildren();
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
    const assetId = sanitizeWavAssetId(requireElement<HTMLInputElement>("wav-asset-id").value, file.name);
    void file
      .arrayBuffer()
      .then((buf) => handleWavUpload(assetId, new Uint8Array(buf)))
      .catch((readError: unknown) => {
        const message = readError instanceof Error ? readError.message : String(readError);
        requireElement<HTMLParagraphElement>("wav-upload-status").textContent = `File read failed: ${message}`;
        showToast(`Could not read WAV file: ${message}`, true);
      });
  });

  requireElement<HTMLButtonElement>("generate-sample-wav-btn").addEventListener("click", () => {
    const sampleId = sanitizeWavAssetId(
      requireElement<HTMLInputElement>("wav-asset-id").value,
      "synth_bell.wav",
      "synth_bell",
    );
    const wav = synthesizeMonoPcm16Wav(OWO_AUDIO_DEFAULT_SAMPLE_RATE_HZ, 0.22, 920);
    void handleWavUpload(sampleId, wav);
  });

  const renderUploadedAssetsIfChanged = (state: TerminalUiState): void => {
    const signature = state.assets.map((a) => `${a.asset_id}:${a.kind}:${a.size}`).join("|");
    if (signature === lastRenderedAssetsSignature) {
      return;
    }
    lastRenderedAssetsSignature = signature;

    const assetList = requireElement<HTMLDivElement>("uploaded-assets-list");
    assetList.replaceChildren();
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
  };

  return {
    render(state: TerminalUiState): void {
      setInputValueIfUnfocused(requireElement<HTMLInputElement>("audio-volume"), String(state.audioVolume));
      requireElement<HTMLSpanElement>("audio-volume-val").textContent = `${state.audioVolume}%`;
      requireElement<HTMLButtonElement>("audio-mute-btn").textContent = state.audioMuted
        ? "Unmute speaker"
        : "Mute speaker";

      for (const [clipId, btn] of stockFoleyButtons.entries()) {
        btn.classList.toggle("is-active", state.lastFoleyClipId === clipId);
      }
      renderUploadedAssetsIfChanged(state);
    },
  };
}

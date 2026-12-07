import { OWO_AUDIO_HPF_CUTOFF_HZ } from "@owo-workshop/protocol";

/**
 * Browser WebAudio preview engine with a 300 Hz 2nd-order Butterworth high-pass filter
 * matching the Same Sky CES-693118-34L200 acoustic response for Offline Preview Mode.
 */
export class BrowserFoleyPreviewer {
  private audioContext: AudioContext | null = null;
  private readonly customClips = new Map<string, Uint8Array>();

  public registerCustomClip(clipId: string, wavBytes: Uint8Array): void {
    this.customClips.set(clipId, wavBytes.slice());
  }

  public removeCustomClip(clipId: string): void {
    this.customClips.delete(clipId);
  }

  public async playPreview(clipId: string, volumePercent: number, muted: boolean): Promise<void> {
    if (muted || volumePercent <= 0 || typeof window === "undefined") {
      return;
    }
    const ctx = this.ensureAudioContext();
    if (!ctx) return;

    if (ctx.state === "suspended") {
      try {
        await ctx.resume();
      } catch {
        return;
      }
    }

    const gainValue = Math.max(0, Math.min(1, volumePercent / 100)) * 0.45;
    const hpf = ctx.createBiquadFilter();
    hpf.type = "highpass";
    hpf.frequency.value = OWO_AUDIO_HPF_CUTOFF_HZ;
    hpf.Q.value = Math.SQRT1_2;

    const masterGain = ctx.createGain();
    masterGain.gain.value = gainValue;
    hpf.connect(masterGain);
    masterGain.connect(ctx.destination);

    const customBytes = this.customClips.get(clipId);
    if (customBytes) {
      try {
        const bufferCopy = new ArrayBuffer(customBytes.byteLength);
        new Uint8Array(bufferCopy).set(customBytes);
        const decoded = await ctx.decodeAudioData(bufferCopy);
        const source = ctx.createBufferSource();
        source.buffer = decoded;
        source.connect(hpf);
        source.start();
        return;
      } catch {
        // Fall through to tactile synthetic preview if browser refuses WAV decoding.
      }
    }

    this.playStockSynth(ctx, hpf, clipId);
  }

  private ensureAudioContext(): AudioContext | null {
    if (this.audioContext) {
      return this.audioContext;
    }
    const Ctor =
      window.AudioContext ??
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!Ctor) return null;
    this.audioContext = new Ctor();
    return this.audioContext;
  }

  private playStockSynth(ctx: AudioContext, destination: AudioNode, clipId: string): void {
    const now = ctx.currentTime;
    const patterns: Record<string, readonly { freq: number; delay: number; dur: number; type: OscillatorType }[]> = {
      click_confirm: [{ freq: 1180, delay: 0, dur: 0.055, type: "triangle" }],
      chime_soft: [
        { freq: 660, delay: 0, dur: 0.16, type: "sine" },
        { freq: 990, delay: 0.08, dur: 0.22, type: "sine" },
      ],
      pulse_think: [
        { freq: 520, delay: 0, dur: 0.12, type: "sine" },
        { freq: 620, delay: 0.11, dur: 0.14, type: "sine" },
      ],
      ding_happy: [
        { freq: 784, delay: 0, dur: 0.12, type: "triangle" },
        { freq: 1046, delay: 0.09, dur: 0.14, type: "triangle" },
        { freq: 1318, delay: 0.18, dur: 0.24, type: "sine" },
      ],
      tone_alert: [
        { freq: 880, delay: 0, dur: 0.11, type: "sawtooth" },
        { freq: 660, delay: 0.14, dur: 0.15, type: "sawtooth" },
      ],
      whoosh_sleep: [
        { freq: 580, delay: 0, dur: 0.18, type: "sine" },
        { freq: 410, delay: 0.14, dur: 0.26, type: "sine" },
      ],
    };

    const defaultNotes: readonly { freq: number; delay: number; dur: number; type: OscillatorType }[] = [
      { freq: 1180, delay: 0, dur: 0.055, type: "triangle" },
    ];
    const notes = patterns[clipId] ?? defaultNotes;
    for (const note of notes) {
      const osc = ctx.createOscillator();
      const env = ctx.createGain();
      osc.type = note.type;
      osc.frequency.setValueAtTime(note.freq, now + note.delay);

      env.gain.setValueAtTime(0.0001, now + note.delay);
      env.gain.exponentialRampToValueAtTime(0.9, now + note.delay + 0.012);
      env.gain.exponentialRampToValueAtTime(0.0001, now + note.delay + note.dur);

      osc.connect(env);
      env.connect(destination);
      osc.start(now + note.delay);
      osc.stop(now + note.delay + note.dur + 0.02);
    }
  }
}

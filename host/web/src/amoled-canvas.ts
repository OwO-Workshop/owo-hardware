import {
  OWO_AVATAR_ACCENT_HEX,
  OWO_DISPLAY_HEIGHT,
  OWO_DISPLAY_WIDTH,
  type OwoAvatarState,
} from "@owo-terminal/protocol";
import type { TerminalUiState } from "./terminal-controller.js";

/**
 * Renders the 2.41" 600x450 (4:3) RM690B0 QSPI AMOLED display onto an offscreen HTMLCanvasElement
 * for live CanvasTexture projection onto the 35.0-degree ramp of the 3D Digital Twin.
 */
export class AmoledDisplayRenderer {
  public readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;

  public constructor() {
    this.canvas = document.createElement("canvas");
    this.canvas.width = OWO_DISPLAY_WIDTH;
    this.canvas.height = OWO_DISPLAY_HEIGHT;
    const context = this.canvas.getContext("2d");
    if (!context) {
      throw new Error("2D canvas context unavailable for AMOLED renderer");
    }
    this.ctx = context;
  }

  public render(state: TerminalUiState, elapsedSeconds: number): void {
    const ctx = this.ctx;
    const width = OWO_DISPLAY_WIDTH;
    const height = OWO_DISPLAY_HEIGHT;

    // True OLED deep black base
    ctx.fillStyle = "#040507";
    ctx.fillRect(0, 0, width, height);

    if (state.cardActive && state.statusCard) {
      this.renderStatusCard(ctx, width, height, state);
    } else {
      this.renderAvatarFace(ctx, width, height, state.activeAvatar, state.subtitle, elapsedSeconds);
    }

    // Subtle AMOLED brightness dimming overlay reflecting MIPI DCS 0x51 (0..255)
    const brightnessFactor = Math.max(0.08, Math.min(1, state.amoledBrightness / 255));
    if (brightnessFactor < 0.99) {
      ctx.fillStyle = `rgba(0, 0, 0, ${(1 - brightnessFactor) * 0.85})`;
      ctx.fillRect(0, 0, width, height);
    }

    // Subtle top telemetry hairline
    ctx.fillStyle = "rgba(255,255,255,0.06)";
    ctx.fillRect(28, 22, width - 56, 1);
    ctx.fillStyle = "rgba(236,234,228,0.45)";
    ctx.font = "400 13px 'JetBrains Mono', ui-monospace, monospace";
    ctx.textAlign = "left";
    ctx.fillText("OwO S1-Audio V3", 28, 16);
    ctx.textAlign = "right";
    ctx.fillText(state.audioMuted ? "MUTE" : `VOL ${state.audioVolume}%`, width - 28, 16);
  }

  private renderAvatarFace(
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    avatar: OwoAvatarState,
    subtitle: string,
    t: number,
  ): void {
    const accent = OWO_AVATAR_ACCENT_HEX[avatar];
    const cx = width / 2;
    const cy = height * 0.45 + Math.sin(t * 2.1) * (avatar === "sleeping" ? 2 : 5);

    // Ambient OLED radial aura behind eyes
    const glow = ctx.createRadialGradient(cx, cy, 18, cx, cy, 210);
    glow.addColorStop(0, `${accent}3A`);
    glow.addColorStop(0.6, `${accent}10`);
    glow.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, width, height);

    const blinkCycle = t % 4.4;
    const isBlinking = avatar !== "alert" && avatar !== "sleeping" && blinkCycle > 4.24;

    ctx.save();
    ctx.strokeStyle = accent;
    ctx.fillStyle = accent;
    ctx.shadowColor = accent;
    ctx.shadowBlur = 22;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    const eyeOffsetX = 96;
    const eyeY = cy - 12;

    if (avatar === "sleeping") {
      // Soft closed crescent eyes + floating zZz
      ctx.lineWidth = 10;
      for (const dir of [-1, 1]) {
        ctx.beginPath();
        ctx.arc(cx + dir * eyeOffsetX, eyeY + 8, 34, Math.PI * 0.15, Math.PI * 0.85, false);
        ctx.stroke();
      }
      ctx.font = "700 24px 'Space Grotesk', ui-sans-serif, system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.globalAlpha = 0.55 + 0.35 * Math.sin(t * 1.8);
      ctx.fillText("z  z  Z", cx + 128, eyeY - 58 - ((t * 10) % 18));
      ctx.globalAlpha = 1;
    } else if (avatar === "happy") {
      // Joyful upward arches + subtle OwO mouth
      ctx.lineWidth = 12;
      for (const dir of [-1, 1]) {
        ctx.beginPath();
        ctx.arc(cx + dir * eyeOffsetX, eyeY + 14, 38, Math.PI * 1.15, Math.PI * 1.85, false);
        ctx.stroke();
      }
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.arc(cx - 18, cy + 54, 18, 0.1 * Math.PI, 0.92 * Math.PI, false);
      ctx.arc(cx + 18, cy + 54, 18, 0.08 * Math.PI, 0.9 * Math.PI, false);
      ctx.stroke();
    } else if (avatar === "alert") {
      // Sharp angled alert eyes + pulse chevron
      ctx.lineWidth = 12;
      const pulse = 0.88 + 0.12 * Math.sin(t * 12);
      ctx.globalAlpha = pulse;
      for (const dir of [-1, 1]) {
        const ex = cx + dir * eyeOffsetX;
        ctx.beginPath();
        ctx.moveTo(ex - dir * 38, eyeY - 22);
        ctx.lineTo(ex + dir * 28, eyeY + 2);
        ctx.lineTo(ex - dir * 32, eyeY + 26);
        ctx.stroke();
      }
      ctx.beginPath();
      ctx.roundRect(cx - 8, cy + 56, 16, 46, 8);
      ctx.fill();
      ctx.globalAlpha = 1;
    } else if (avatar === "thinking") {
      // Asymmetric scanning eyes + orbiting progress dots
      const lookX = Math.sin(t * 2.2) * 18;
      for (const dir of [-1, 1]) {
        const radiusY = isBlinking ? 5 : dir === -1 ? 42 : 30;
        ctx.beginPath();
        ctx.roundRect(cx + dir * eyeOffsetX - 30 + lookX, eyeY - radiusY, 60, radiusY * 2, 24);
        ctx.fill();
      }
      for (let dot = 0; dot < 3; dot += 1) {
        const active = Math.floor(t * 3.5) % 3 === dot;
        ctx.globalAlpha = active ? 1 : 0.3;
        ctx.beginPath();
        ctx.arc(cx + (dot - 1) * 28, cy + 72, active ? 7 : 5, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    } else if (avatar === "working") {
      // Focused visor eyes with animated scanline pulse
      const scanOffset = Math.sin(t * 5) * 14;
      for (const dir of [-1, 1]) {
        const h = isBlinking ? 6 : 54;
        ctx.beginPath();
        ctx.roundRect(cx + dir * eyeOffsetX - 42, eyeY - h / 2, 84, h, 14);
        ctx.fill();
      }
      ctx.fillStyle = "#040507";
      ctx.shadowBlur = 0;
      ctx.fillRect(cx - 145, eyeY + scanOffset - 2, 290, 4);
      ctx.fillStyle = accent;
      ctx.fillRect(cx - 72, cy + 68, 144, 6);
    } else {
      // Idle: warm expressive OwO eyes + gentle mouth
      for (const dir of [-1, 1]) {
        const h = isBlinking ? 6 : 82;
        ctx.beginPath();
        ctx.roundRect(cx + dir * eyeOffsetX - 34, eyeY - h / 2, 68, h, 30);
        ctx.fill();
        if (!isBlinking) {
          ctx.fillStyle = "#040507";
          ctx.shadowBlur = 0;
          ctx.beginPath();
          ctx.arc(cx + dir * eyeOffsetX + 10, eyeY - 14, 11, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillStyle = accent;
          ctx.shadowBlur = 22;
        }
      }
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.arc(cx - 14, cy + 56, 14, 0.1 * Math.PI, 0.9 * Math.PI, false);
      ctx.arc(cx + 14, cy + 56, 14, 0.1 * Math.PI, 0.9 * Math.PI, false);
      ctx.stroke();
    }
    ctx.restore();

    // Subtitle / state caption
    const displayCaption = subtitle.trim().length > 0 ? subtitle.trim() : avatar;
    ctx.fillStyle = "#ECEAE4";
    ctx.font = "400 22px ui-sans-serif, system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(displayCaption, cx, height - 48, width - 64);
  }

  private renderStatusCard(
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    state: TerminalUiState,
  ): void {
    const card = state.statusCard;
    if (!card) return;
    const accent = card.accent || "#7C5CFF";

    // Card frame with machined left accent rail
    ctx.fillStyle = "#101216";
    ctx.beginPath();
    ctx.roundRect(28, 44, width - 56, height - 74, 18);
    ctx.fill();
    ctx.strokeStyle = "rgba(255,255,255,0.12)";
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = accent;
    ctx.beginPath();
    ctx.roundRect(28, 44, 10, height - 74, [18, 0, 0, 18]);
    ctx.fill();

    // Title
    ctx.fillStyle = "#F5F3EE";
    ctx.font = "700 32px 'Space Grotesk', system-ui, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(card.title, 62, 104, width - 110);

    // Body lines
    ctx.fillStyle = "#C9CCD4";
    ctx.font = "400 22px ui-sans-serif, system-ui, sans-serif";
    let cursorY = 152;
    for (const line of card.lines.slice(0, 6)) {
      ctx.fillText(line, 62, cursorY, width - 110);
      cursorY += 34;
    }

    // Optional monospace snippet pill
    if (card.monoSnippet.trim().length > 0) {
      const boxY = Math.min(height - 134, Math.max(cursorY + 6, 265));
      ctx.fillStyle = "#08090C";
      ctx.beginPath();
      ctx.roundRect(62, boxY, width - 116, 44, 10);
      ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.1)";
      ctx.lineWidth = 1;
      ctx.stroke();

      ctx.fillStyle = accent;
      ctx.font = "400 18px 'JetBrains Mono', ui-monospace, monospace";
      ctx.fillText(`$ ${card.monoSnippet}`, 78, boxY + 28, width - 148);
    }

    // Optional progress bar (0..100)
    if (card.progress >= 0) {
      const barY = height - 68;
      const barW = width - 116;
      ctx.fillStyle = "rgba(255,255,255,0.1)";
      ctx.beginPath();
      ctx.roundRect(62, barY, barW, 14, 7);
      ctx.fill();

      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.roundRect(62, barY, Math.max(12, (barW * Math.min(100, card.progress)) / 100), 14, 7);
      ctx.fill();

      ctx.fillStyle = "#ECEAE4";
      ctx.font = "400 15px 'JetBrains Mono', ui-monospace, monospace";
      ctx.textAlign = "right";
      ctx.fillText(`${card.progress}%`, 62 + barW, barY - 10);
    }
  }
}

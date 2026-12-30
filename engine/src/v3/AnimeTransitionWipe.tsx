import React, { useEffect, useRef } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { JP_PALETTE } from "./jpPalette";

export type AnimeWipeMode =
  | "mangaDiagonalSlash"
  | "speedLineSweep"
  | "panelTear"
  | "shutterFlash"
  | "petalBurst"
  | "mangaDiagonal"
  /** @deprecated Legacy alias kept for Ep 06 compatibility — now renders a crisp non-wavy diagonal ribbon (zero dashed/wavy lines). */
  | "whipRibbon";

export interface AnimeTransitionWipeProps {
  /** v4.3 crisp Japanese anime transition style (default: mangaDiagonalSlash). */
  mode?: AnimeWipeMode;
  /** Total wipe duration in frames (recommended 4-5f slash/sweep/tear/petal, 2f shutter). */
  durationFrames?: number;
  /** Main fill color (defaults to deep Japanese indigo #12102B). */
  color?: string;
  /** Leading edge accent stripe color. */
  accentColor?: string;
  /** Native pixel block step for crisp staircase edge (default 2px). */
  pixelStep?: number;
}

/**
 * Pure Canvas 2D crisp Japanese anime transition wipe (v4.3).
 * ZERO WebGL, ZERO wavy rounded dashed-line CapCut wipes, ZERO single-frame white tear lines.
 */
export const AnimeTransitionWipe: React.FC<AnimeTransitionWipeProps> = ({
  mode = "mangaDiagonalSlash",
  durationFrames = 5,
  color = JP_PALETTE.indigoDeep,
  accentColor = JP_PALETTE.festivalGold,
  pixelStep = 2,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    const dur = Math.max(2, durationFrames);
    if (frame < 0 || frame >= dur) return;
    const u = frame / (dur - 1);
    const step = Math.max(1, Math.round(pixelStep));

    if (mode === "mangaDiagonalSlash") {
      // Razor-sharp diagonal katana slash sweeping top-right -> bottom-left with hard cream/ink/accent blade edge.
      const sweep = Math.round(u * (width + height * 0.85));
      const bladeW = u < 0.5 ? 28 + Math.round(u * 44) : Math.max(10, Math.round((1 - u) * 72));
      for (let y = 0; y < height; y += step) {
        const xRight = width + 40 - sweep + Math.round(y * 0.62);
        const x0 = Math.round(xRight - bladeW);
        const sx = Math.max(0, x0);
        const sw = Math.min(width, xRight) - sx;
        if (sw > 0) {
          ctx.fillStyle = JP_PALETTE.ink;
          ctx.fillRect(Math.max(0, sx - 2), y, Math.min(width - Math.max(0, sx - 2), sw + 4), step);
          ctx.fillStyle = color;
          ctx.fillRect(sx, y, sw, step);
        }
        // Leading katana highlight edge
        const edgeX = Math.max(0, Math.min(width - 6, x0));
        if (x0 >= -4 && x0 < width) {
          ctx.fillStyle = accentColor;
          ctx.fillRect(edgeX, y, Math.min(6, width - edgeX), step);
          ctx.fillStyle = JP_PALETTE.flashWhite;
          ctx.fillRect(edgeX, y, Math.min(2, width - edgeX), step);
        }
      }
      // Single clean diagonal flash glint across peak cut frame (no horizontal tear!)
      if (Math.abs(u - 0.5) < 0.18) {
        for (let y = 0; y < height; y += step) {
          const gx = Math.round(width * 0.92 - (y / height) * width * 0.84);
          ctx.fillStyle = JP_PALETTE.flashWhite;
          ctx.fillRect(gx - 2, y, 5, step);
          ctx.fillStyle = accentColor;
          ctx.fillRect(gx + 3, y, 3, step);
        }
      }
      return;
    }

    if (mode === "speedLineSweep") {
      // Crisp directional ink & accent speed-line burst sweeping horizontally (no sine waves, no dashes).
      const travel = u < 0.5 ? u * 2 : (1 - u) * 2;
      const lineCount = 32;
      for (let i = 0; i < lineCount; i++) {
        const y0 = Math.round((i / lineCount) * height);
        const thick = (i % 5 === 0 ? 10 : i % 3 === 0 ? 6 : 3);
        const len = Math.round(width * (0.45 + travel * 0.95));
        const shift = ((i * 37 + frame * 53) % 90) - 45;
        const fromRight = i % 2 === 0;
        const x0 = fromRight ? width - len + shift : -shift;
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(x0, y0 - 1, len, thick + 2);
        ctx.fillStyle = i % 4 === 0 ? JP_PALETTE.flashWhite : i % 2 === 0 ? accentColor : color;
        ctx.fillRect(x0, y0, len, thick);
      }
      // Solid peak center band on cut frame so cut is masked cleanly without dark void
      if (Math.abs(u - 0.5) < 0.18) {
        const bx = Math.round(width * 0.15);
        const bw = Math.round(width * 0.7);
        ctx.fillStyle = color;
        ctx.fillRect(bx, 0, bw, height);
        ctx.fillStyle = accentColor;
        ctx.fillRect(bx + 10, 0, 8, height);
        ctx.fillRect(bx + bw - 18, 0, 8, height);
      }
      return;
    }

    if (mode === "panelTear") {
      // Hard-edged manga panel gutter tear splitting diagonally with bold solid ink borders.
      const splitGap = u < 0.5 ? Math.round((1 - u * 2) * 140) : Math.round((u - 0.5) * 2 * 220);
      const gutterH = Math.max(8, Math.round(28 - splitGap * 0.12));
      for (let x = 0; x < width; x += step) {
        const centerY = Math.round(height * 0.5 + (x / width - 0.5) * 68);
        const topEnd = Math.max(0, centerY - Math.round(splitGap * 0.5) - gutterH);
        const botStart = Math.min(height, centerY + Math.round(splitGap * 0.5) + gutterH);
        if (u <= 0.5) {
          // Closing crisp solid ink manga panels
          ctx.fillStyle = color;
          ctx.fillRect(x, 0, step, topEnd + gutterH);
          ctx.fillRect(x, botStart - gutterH, step, height - (botStart - gutterH));
          ctx.fillStyle = accentColor;
          ctx.fillRect(x, Math.max(0, topEnd + gutterH - 4), step, 4);
          ctx.fillRect(x, Math.min(height - 4, botStart - gutterH), step, 4);
          ctx.fillStyle = JP_PALETTE.ink;
          ctx.fillRect(x, Math.max(0, topEnd + gutterH - 2), step, 2);
          ctx.fillRect(x, Math.min(height - 2, botStart - gutterH), step, 2);
        } else {
          // Parting panels exposing incoming frame cleanly with bold gutter trim
          const openH = Math.round((u - 0.5) * 2 * (height * 0.65));
          const yA = Math.max(0, centerY - openH);
          const yB = Math.min(height, centerY + openH);
          ctx.fillStyle = color;
          ctx.fillRect(x, 0, step, yA);
          ctx.fillRect(x, yB, step, height - yB);
          ctx.fillStyle = accentColor;
          ctx.fillRect(x, Math.max(0, yA - 5), step, 5);
          ctx.fillRect(x, yB, step, 5);
          ctx.fillStyle = JP_PALETTE.ink;
          ctx.fillRect(x, Math.max(0, yA - 2), step, 2);
          ctx.fillRect(x, yB, step, 2);
        }
      }
      return;
    }

    if (mode === "petalBurst") {
      const cx = width / 2;
      const cy = height / 2;
      const veilAlpha = u < 0.5 ? 0.22 + u * 1.32 : Math.max(0.12, (1 - u) * 1.5);
      ctx.fillStyle = Math.abs(u - 0.5) < 0.16 ? JP_PALETTE.flashWhite : u < 0.5 ? accentColor : JP_PALETTE.festivalGold;
      ctx.globalAlpha = Math.min(0.88, veilAlpha);
      ctx.fillRect(0, 0, width, height);
      ctx.globalAlpha = 1;

      for (let i = 0; i < 36; i++) {
        const seed = (i * 73 + 19) % 997;
        const ang = ((seed % 360) * Math.PI) / 180;
        const baseR = 12 + (seed % 64);
        const speed = 38 + (i % 5) * 18;
        const r = baseR + frame * speed * (u <= 0.5 ? 0.58 : 0.94);
        const px = Math.round(cx + Math.cos(ang) * r);
        const py = Math.round(cy + Math.sin(ang) * r * 1.3 - frame * 22);
        if (px < -10 || px > width + 10 || py < -10 || py > height + 10) continue;
        if (i % 3 === 0) {
          const sz = Math.abs(u - 0.5) < 0.18 ? 4 : 3;
          ctx.fillStyle = JP_PALETTE.festivalGold;
          ctx.fillRect(px - sz, py, sz * 2 + 1, 2);
          ctx.fillRect(px, py - sz, 2, sz * 2 + 1);
          ctx.fillStyle = JP_PALETTE.flashWhite;
          ctx.fillRect(px, py, 2, 2);
        } else {
          ctx.fillStyle = i % 2 === 0 ? accentColor : JP_PALETTE.sakuraSoft;
          ctx.fillRect(px, py, 5, 3);
          ctx.fillRect(px + 2, py - 2, 4, 3);
        }
      }
      return;
    }

    if (mode === "whipRibbon") {
      // Deprecated alias (Ep 06 compat): crisp flat diagonal graphic ribbon — ZERO sine wave, ZERO dashed white lines.
      const headX = Math.round(width * (1.05 - u * 1.55));
      const bandW = 136;
      for (let y = 0; y < height; y += step) {
        const slant = Math.round((y / height) * 58);
        const x0 = headX + slant;
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(x0 - 3, y, bandW + 6, step);
        ctx.fillStyle = color;
        ctx.fillRect(x0, y, bandW, step);
        ctx.fillStyle = accentColor;
        ctx.fillRect(x0 + 10, y, Math.max(8, bandW - 24), step);
        ctx.fillStyle = JP_PALETTE.flashWhite;
        ctx.fillRect(x0 + 4, y, 3, step);
      }
      return;
    }

    if (mode === "shutterFlash") {
      ctx.fillStyle = frame === 0 ? JP_PALETTE.flashWhite : JP_PALETTE.festivalGold;
      ctx.globalAlpha = u < 0.5 ? 0.82 : 0.34;
      ctx.fillRect(0, 0, width, height);
      ctx.globalAlpha = u < 0.5 ? 0.95 : 0.55;
      for (let i = 0; i < 28; i++) {
        const x = Math.round(((i * 19 + frame * 11) % (width - 4)) + 2);
        const y0 = (i * 47 + frame * 30) % 120;
        const len = 140 + (i % 5) * 60;
        ctx.fillStyle = i % 3 === 0 ? JP_PALETTE.festivalGold : i % 3 === 1 ? JP_PALETTE.flashWhite : accentColor;
        ctx.fillRect(x, y0, i % 4 === 0 ? 2 : 1, Math.min(height - y0, len));
      }
      ctx.globalAlpha = 1;
      return;
    }

    // Legacy mangaDiagonal stepped wipe
    const slant = 90;
    const maxEdge = width + slant;
    const closing = u <= 0.5;
    const edge = Math.round((closing ? u * 2 : (u - 0.5) * 2) * maxEdge);
    for (let y = 0; y < height; y += step) {
      const diagOffset = Math.round((y / height) * slant);
      const cutX = Math.round((edge - diagOffset) / step) * step;
      if (closing) {
        const fillW = Math.max(0, Math.min(width, cutX));
        if (fillW > 0) {
          ctx.fillStyle = color;
          ctx.fillRect(0, y, fillW, step);
        }
        if (cutX >= 0 && cutX < width) {
          ctx.fillStyle = accentColor;
          ctx.fillRect(Math.max(0, cutX - 4), y, 4, step);
          ctx.fillStyle = JP_PALETTE.flashWhite;
          ctx.fillRect(Math.max(0, cutX - 2), y, 2, step);
        }
      } else {
        const startX = Math.max(0, Math.min(width, cutX));
        if (startX < width) {
          ctx.fillStyle = color;
          ctx.fillRect(startX, y, width - startX, step);
        }
        if (cutX >= 0 && cutX < width) {
          ctx.fillStyle = accentColor;
          ctx.fillRect(startX, y, 4, step);
          ctx.fillStyle = JP_PALETTE.flashWhite;
          ctx.fillRect(startX, y, 2, step);
        }
      }
    }
  }, [frame, width, height, mode, durationFrames, color, accentColor, pixelStep]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        width,
        height,
        pointerEvents: "none",
        imageRendering: "pixelated",
        zIndex: 18,
      }}
    />
  );
};

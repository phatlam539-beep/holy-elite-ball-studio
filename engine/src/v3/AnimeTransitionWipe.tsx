import React, { useEffect, useRef } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { JP_PALETTE } from "./jpPalette";

export type AnimeWipeMode = "mangaDiagonal" | "shutterFlash" | "petalBurst" | "whipRibbon";

export interface AnimeTransitionWipeProps {
  /** Transition style: stepped diagonal manga-panel wipe, shutter flash, petal burst, or whip ribbon. */
  mode?: AnimeWipeMode;
  /** Total wipe duration in frames (recommended 4-8f diagonal/ribbon, 2-4f shutter, 5f petalBurst). */
  durationFrames?: number;
  /** Main fill color (defaults to deep Japanese indigo #12102B). */
  color?: string;
  /** Leading edge accent stripe color. */
  accentColor?: string;
  /** Native pixel block step for crisp diagonal staircase edge (default 2px). */
  pixelStep?: number;
}

/**
 * Pure Canvas 2D anime transition wipe (NO WebGL, integer pixel-snapped, zero blur).
 * Upgraded in v4.2 with petalBurst & whipRibbon presets synced to 04_brain/anime_edit_dna.json.
 */
export const AnimeTransitionWipe: React.FC<AnimeTransitionWipeProps> = ({
  mode = "mangaDiagonal",
  durationFrames = 8,
  color = JP_PALETTE.indigoDeep,
  accentColor = JP_PALETTE.sakuraPink,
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

    if (mode === "petalBurst") {
      const cx = width / 2;
      const cy = height / 2;
      const veilAlpha = u < 0.5 ? 0.22 + u * 1.32 : Math.max(0.12, (1 - u) * 1.5);
      ctx.fillStyle = Math.abs(u - 0.5) < 0.16 ? JP_PALETTE.flashWhite : u < 0.5 ? accentColor : JP_PALETTE.festivalGold;
      ctx.globalAlpha = Math.min(0.88, veilAlpha);
      ctx.fillRect(0, 0, width, height);
      ctx.globalAlpha = 1;

      for (let i = 0; i < 40; i++) {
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
      // Persona-5 style stepped right-to-left graphic wave wipe (ZERO dark void frame)
      const headX = Math.round(width * (0.95 - u * 1.45));
      const bandW = 148;
      for (let y = 0; y < height; y += 4) {
        const wave = Math.round(Math.sin(y * 0.055 + frame * 1.8) * 14);
        const x0 = headX + wave;
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(x0 - 3, y, bandW + 6, 4);
        ctx.fillStyle = color;
        ctx.fillRect(x0, y, bandW, 4);
        ctx.fillStyle = accentColor;
        ctx.fillRect(x0 + 12, y, Math.max(8, bandW - 28), 4);
        if ((y >> 2) % 3 === 0) {
          ctx.fillStyle = JP_PALETTE.flashWhite;
          ctx.fillRect(x0 + Math.round(bandW * 0.42), y, 14, 4);
        }
      }
      return;
    }

    if (mode === "shutterFlash") {
      // Crisp warm cream/gold shutter flash + full-height vertical anime speedlines (NO black bars)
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

    // Diagonal stepped manga-panel wipe sweeping across (0..0.5 close, 0.5..1 reveal)
    const step = Math.max(1, Math.round(pixelStep));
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

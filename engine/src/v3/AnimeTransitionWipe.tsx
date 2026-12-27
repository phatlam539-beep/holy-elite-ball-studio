import React, { useEffect, useRef } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { JP_PALETTE } from "./jpPalette";

export type AnimeWipeMode = "mangaDiagonal" | "shutterFlash";

export interface AnimeTransitionWipeProps {
  /** Transition style: stepped diagonal manga-panel wipe or quick shutter flash. */
  mode?: AnimeWipeMode;
  /** Total wipe duration in frames (recommended 6-10f diagonal, 2-4f shutter). */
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
 * Pairs cleanly with or replaces Bayer iris loops on high-energy cuts.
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

    if (mode === "shutterFlash") {
      // Snappy 2-3f shutter bars snapping closed -> flash -> open
      if (u < 0.45) {
        const coverH = Math.round((height / 2) * (u / 0.45));
        ctx.fillStyle = color;
        ctx.fillRect(0, 0, width, coverH);
        ctx.fillRect(0, height - coverH, width, coverH);
        ctx.fillStyle = accentColor;
        ctx.fillRect(0, Math.max(0, coverH - 2), width, 2);
        ctx.fillRect(0, Math.min(height - 2, height - coverH), width, 2);
      } else if (u < 0.65) {
        ctx.fillStyle = JP_PALETTE.flashWhite;
        ctx.fillRect(0, 0, width, height);
      } else {
        const openT = (u - 0.65) / 0.35;
        const barH = Math.round((height / 2) * (1 - openT));
        ctx.fillStyle = color;
        ctx.fillRect(0, 0, width, barH);
        ctx.fillRect(0, height - barH, width, barH);
      }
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
        zIndex: 28,
      }}
    />
  );
};

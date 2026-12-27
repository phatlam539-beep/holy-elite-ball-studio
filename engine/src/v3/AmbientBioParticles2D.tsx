import React, { useEffect, useRef } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { JP_PALETTE } from "./jpPalette";

export interface AmbientBioParticles2DProps {
  /** Number of deterministic drifting pixel ions/sparks. */
  count?: number;
  /** Restrict top Y so particles stay subtle or avoid blinding bright captions. */
  minY?: number;
  maxY?: number;
  /** Override accent colors (defaults to vibrant JP sakura/cyan/gold/lilac mix). */
  colors?: string[];
  /** Deterministic PRNG seed. */
  seed?: number;
  /** Low-contrast layer alpha (default 0.36 so organs & captions pop cleanly). */
  opacity?: number;
  /** Drift speed multiplier. */
  speed?: number;
  /** Paint deep indigo backdrop behind particles (default false for overlaying plates). */
  fillBackdrop?: boolean;
}

const mulberry32 = (seed: number): (() => number) => {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

/**
 * Pure Canvas 2D deterministic drifting pixel ions/sparks (NO WebGL, integer-snapped).
 * Fills #12102B anatomy voids with subtle living energy inspired by @8bit_sciences density.
 */
export const AmbientBioParticles2D: React.FC<AmbientBioParticles2DProps> = ({
  count = 28,
  minY = 58,
  maxY = 468,
  colors = [
    JP_PALETTE.electricCyan,
    JP_PALETTE.sakuraPink,
    JP_PALETTE.festivalGold,
    JP_PALETTE.softLilac,
  ],
  seed = 1337,
  opacity = 0.36,
  speed = 1.0,
  fillBackdrop = false,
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

    if (fillBackdrop) {
      ctx.fillStyle = JP_PALETTE.indigoDeep;
      ctx.fillRect(0, 0, width, height);
    }

    const rng = mulberry32(seed);
    const spanY = Math.max(16, maxY - minY);

    for (let i = 0; i < count; i++) {
      const x0 = rng() * width;
      const y0 = rng() * spanY;
      const vy = (0.35 + rng() * 0.75) * speed;
      const swayAmp = 1 + Math.floor(rng() * 3);
      const swayPeriod = 36 + Math.floor(rng() * 36);
      const phase = rng() * Math.PI * 2;
      const size = rng() > 0.72 ? 2 : 1;
      const col = colors[i % colors.length];
      const twinkle = (frame + i * 7) % 24 < 18;
      if (!twinkle) continue;

      const py = Math.round(minY + (((y0 - frame * vy) % spanY) + spanY) % spanY);
      const px = Math.round(x0 + Math.sin(frame / swayPeriod + phase) * swayAmp);

      ctx.globalAlpha = opacity * (size === 2 ? 0.85 : 1.0);
      ctx.fillStyle = col;
      ctx.fillRect(px, py, size, size);

      // Subtle 1px cross glint on occasional larger sparks
      if (size === 2 && (frame + i * 5) % 30 < 6) {
        ctx.globalAlpha = opacity * 0.45;
        ctx.fillRect(px - 1, py, 1, 1);
        ctx.fillRect(px + 2, py, 1, 1);
        ctx.fillRect(px, py - 1, 1, 1);
        ctx.fillRect(px, py + 2, 1, 1);
      }
    }
    ctx.globalAlpha = 1;
  }, [frame, width, height, count, minY, maxY, colors, seed, opacity, speed, fillBackdrop]);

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
      }}
    />
  );
};

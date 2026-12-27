import React, { useEffect, useRef } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";

export type RGB = [number, number, number];

export interface WarpTunnelCanvasProps {
  /** 0..1 overall color transition override (auto-ramps across composition duration if omitted). */
  colorShift?: number;
  /** Optional custom color ramp: [start, mid, end]. Default: cool blue -> warm gold/amber -> crimson. */
  palette?: [RGB, RGB, RGB];
  /** Rotation & radial speed multiplier. */
  speed?: number;
  /** Optional max frame span when used inside a sub-sequence. */
  durationFrames?: number;
  /** Optional 4-frame bright flare bloom at the end of the shot to hide cuts into the next clip. */
  endFlare?: boolean;
}

const DEFAULT_PALETTE: [RGB, RGB, RGB] = [
  [18, 178, 255],  // Cool cyan-blue
  [255, 194, 52],  // Warm gold-amber
  [255, 68, 92],   // Deep crimson pulse
];

const BAYER_4X4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));
const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;

const sampleRamp = (pal: [RGB, RGB, RGB], t: number): RGB => {
  const u = clamp01(t);
  if (u <= 0.5) {
    const k = u * 2;
    return [lerp(pal[0][0], pal[1][0], k), lerp(pal[0][1], pal[1][1], k), lerp(pal[0][2], pal[1][2], k)];
  }
  const k = (u - 0.5) * 2;
  return [lerp(pal[1][0], pal[2][0], k), lerp(pal[1][1], pal[2][1], k), lerp(pal[1][2], pal[2][2], k)];
};

/**
 * Native 270x480 Canvas 2D pixel-snapped kaleidoscope / neural speed-tunnel shader.
 * Pure CPU ImageData render (no WebGL/SwiftShader), deterministic per frame, controlled bloom + Bayer 4x4.
 */
export const WarpTunnelCanvas: React.FC<WarpTunnelCanvasProps> = ({
  colorShift,
  palette = DEFAULT_PALETTE,
  speed = 1.0,
  durationFrames,
  endFlare = false,
}) => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const span = Math.max(1, durationFrames ?? durationInFrames);
  const shift = colorShift !== undefined ? clamp01(colorShift) : clamp01(frame / Math.max(1, span - 1));
  const t = (frame / 24) * speed;
  const flareFrames = 4;
  const flareAmt =
    endFlare && frame >= span - flareFrames
      ? clamp01((frame - (span - flareFrames) + 1) / flareFrames)
      : 0;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const w = width;
    const h = height;
    const img = ctx.createImageData(w, h);
    const data = img.data;

    const cx = w * 0.5;
    const cy = h * 0.52;
    const baseColor = sampleRamp(palette, shift * 0.62);
    const accentColor = sampleRamp(palette, Math.min(1, shift * 0.62 + 0.34));
    const deepR = lerp(8, 28, shift);
    const deepG = lerp(14, 16, shift);
    const deepB = lerp(34, 18, shift);

    for (let y = 0; y < h; y++) {
      const dy = (y - cy) / (w * 0.5);
      const bRow = BAYER_4X4[y & 3];
      for (let x = 0; x < w; x++) {
        const dx = (x - cx) / (w * 0.5);
        const r = Math.hypot(dx, dy) + 0.045;
        const ang = Math.atan2(dy, dx);

        // 8-fold kaleidoscopic tunnel fold + swirling depth rings (crisper outer rays)
        const depth = 1.35 / r + t * 2.1;
        const swirl = ang + Math.sin(depth * 0.45) * 0.24 + t * 0.28;
        const sector = Math.pow(Math.abs(Math.cos(swirl * 4.0)), 1.65);
        const ring = 0.5 + 0.5 * Math.cos(depth * 4.8);
        const fineRing = Math.pow(0.5 + 0.5 * Math.cos(depth * 9.6 - t * 1.5), 3.6);

        // Crisper racing radial energy streaks
        const streak = Math.pow(0.5 + 0.5 * Math.cos(swirl * 12.0 + Math.sin(t * 1.4)), 9.0);
        const streakGate = Math.pow(0.5 + 0.5 * Math.sin(depth * 2.8 + swirl * 3.0), 2.4);

        // Tighter core bloom so outer tunnel rays stay razor-distinct
        const coreGlow = Math.exp(-r * r * 9.5);
        const outerVig = Math.max(0.24, 1.0 - r * 0.30);

        const lum =
          (ring * (0.26 + 0.48 * sector) + fineRing * 0.26 + streak * streakGate * 0.72) *
            Math.min(1.0, r * 1.75) *
            outerVig +
          coreGlow * 0.88;

        // Subtle Bayer 4x4 quantization (crisp outer rays, controlled core bloom)
        const dither = (bRow[x & 3] / 16.0 - 0.5) * 0.055;
        const levels = 13.0;
        const qLum = Math.max(0, Math.min(1.15, Math.round((lum + dither) * levels) / levels));

        const mixT = clamp01(fineRing * 0.65 + coreGlow * 0.55 + streak * 0.45);
        const cr = lerp(baseColor[0], accentColor[0], mixT);
        const cg = lerp(baseColor[1], accentColor[1], mixT);
        const cb = lerp(baseColor[2], accentColor[2], mixT);

        // White-hot core lift + optional 4-frame end flare cut-hider
        const hot = Math.max(0, qLum - 0.86) * 2.1;
        const flareLift = flareAmt * flareAmt * (0.72 + 0.48 * Math.exp(-r * r * 2.2));
        const pr = Math.min(255, Math.round(lerp(deepR, cr, qLum) + hot * 96 + flareLift * 255));
        const pg = Math.min(255, Math.round(lerp(deepG, cg, qLum) + hot * 84 + flareLift * 244));
        const pb = Math.min(255, Math.round(lerp(deepB, cb, qLum) + hot * 70 + flareLift * 218));

        const idx = (y * w + x) * 4;
        data[idx] = pr;
        data[idx + 1] = pg;
        data[idx + 2] = pb;
        data[idx + 3] = 255;
      }
    }

    ctx.imageSmoothingEnabled = false;
    ctx.putImageData(img, 0, 0);
  }, [frame, width, height, palette, shift, t, flareAmt]);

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
        imageRendering: "pixelated",
      }}
    />
  );
};

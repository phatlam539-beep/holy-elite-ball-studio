import React, { useEffect, useRef } from "react";
import { Img, useCurrentFrame, useVideoConfig } from "remotion";

export interface NeuralPulsePathSpec {
  p0: [number, number];
  p1: [number, number];
  p2: [number, number];
  p3: [number, number];
  phase: number;
  freq: number;
}

export interface NeuralPulseOverlayProps {
  /** Optional Nano Banana anatomical plate or frozen Flow final frame underneath the shader overlay. */
  backgroundImage?: string;
  /** Number of branching axon paths radiating down/across the frame. */
  pathCount?: number;
  /** Optional custom curved anatomical paths (e.g. brainstem -> visual cortex -> eye). */
  customPaths?: NeuralPulsePathSpec[];
  /** Duration frames for wave progress (defaults to composition duration). */
  durationFrames?: number;
  /** Speed multiplier for traveling electric impulses. */
  pulseSpeed?: number;
}

interface AxonPath {
  p0: [number, number];
  p1: [number, number];
  p2: [number, number];
  p3: [number, number];
  phase: number;
  freq: number;
}

const cubic = (p0: number, p1: number, p2: number, p3: number, t: number): number => {
  const m = 1 - t;
  return m * m * m * p0 + 3 * m * m * t * p1 + 3 * m * t * t * p2 + t * t * t * p3;
};

const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;
const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

const buildPaths = (w: number, h: number, count: number): AxonPath[] => {
  const out: AxonPath[] = [];
  for (let i = 0; i < count; i++) {
    const u = count <= 1 ? 0.5 : i / (count - 1);
    const sx = w * (0.08 + 0.84 * u);
    const sway1 = Math.sin(i * 2.17 + 0.4) * w * 0.22;
    const sway2 = Math.cos(i * 1.63 + 1.1) * w * 0.20;
    const ex = w * (0.14 + 0.72 * ((i * 0.37 + 0.15) % 1));
    out.push({
      p0: [sx, -8],
      p1: [Math.max(14, Math.min(w - 14, sx + sway1)), h * 0.34],
      p2: [Math.max(14, Math.min(w - 14, ex + sway2)), h * 0.68],
      p3: [ex, h + 10],
      phase: (i * 0.23) % 1,
      freq: 0.62 + (i % 4) * 0.14,
    });
  }
  return out;
};

type RGB = [number, number, number];

const COOL_RGB: RGB = [0, 224, 255];
const WARM_RGB: RGB = [255, 194, 52];
const HOT_RGB: RGB = [255, 72, 92];

const mixRgb = (a: RGB, b: RGB, t: number): RGB => [
  Math.round(lerp(a[0], b[0], t)),
  Math.round(lerp(a[1], b[1], t)),
  Math.round(lerp(a[2], b[2], t)),
];

const samplePulseColor = (u: number): RGB => {
  const c = clamp01(u);
  return c <= 0.55 ? mixRgb(COOL_RGB, WARM_RGB, c / 0.55) : mixRgb(WARM_RGB, HOT_RGB, (c - 0.55) / 0.45);
};

const rgba = (c: RGB, a: number): string => `rgba(${c[0]}, ${c[1]}, ${c[2]}, ${a.toFixed(2)})`;

/**
 * Native 270x480 Canvas 2D neural pulse shader.
 * Renders glowing impulses tinted smoothly along curved axon paths with soft radial dots & ripple rings.
 * Pass optional backgroundImage to composite directly over a Nano Banana anatomical plate or Flow last-frame.
 */
export const NeuralPulseOverlay: React.FC<NeuralPulseOverlayProps> = ({
  backgroundImage,
  pathCount = 9,
  customPaths,
  durationFrames,
  pulseSpeed = 1.0,
}) => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const span = Math.max(1, durationFrames ?? durationInFrames);
  const progress = clamp01(frame / Math.max(1, span - 1));
  const tSec = (frame / 24) * pulseSpeed;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // Moody organic base when running standalone (zero backgroundImage)
    if (!backgroundImage) {
      const grad = ctx.createLinearGradient(0, 0, 0, height);
      grad.addColorStop(0, "#090E1D");
      grad.addColorStop(0.52, "#14122B");
      grad.addColorStop(1, "#1F0D1B");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, width, height);

      for (let i = 0; i < 6; i++) {
        const gx = Math.round(width * (0.18 + 0.64 * ((i * 0.41 + 0.1) % 1)));
        const gy = Math.round(height * (0.16 + 0.72 * ((i * 0.29 + 0.08) % 1)));
        const col = samplePulseColor(progress * 0.78 + (i % 3) * 0.09);
        const r = Math.round(44 + (i % 3) * 14);
        const rad = ctx.createRadialGradient(gx, gy, 2, gx, gy, r);
        rad.addColorStop(0, rgba(col, 0.18));
        rad.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = rad;
        ctx.fillRect(gx - r, gy - r, r * 2, r * 2);
      }
    }

    // Additive curved axon filaments & traveling color-tinted impulses (NO flat horizontal wipe band!)
    ctx.save();
    ctx.globalCompositeOperation = "lighter";

    const paths = customPaths && customPaths.length > 0 ? customPaths : buildPaths(width, height, pathCount);
    const steps = 68;

    for (let i = 0; i < paths.length; i++) {
      const p = paths[i];
      // 1. Subtle axon trace tinted smoothly along progress + path arc
      for (let s = 0; s < steps; s++) {
        const u = s / steps;
        const px = Math.round(cubic(p.p0[0], p.p1[0], p.p2[0], p.p3[0], u));
        const py = Math.round(cubic(p.p0[1], p.p1[1], p.p2[1], p.p3[1], u));
        const segCol = samplePulseColor(progress * 0.75 + u * 0.25);
        ctx.fillStyle = rgba(segCol, 0.24);
        ctx.fillRect(px, py, 2, 2);
      }

      // 2. Traveling glowing electric impulses tinted directly along each pulse trail
      for (let k = 0; k < 2; k++) {
        const headU = (tSec * p.freq + p.phase + k * 0.5) % 1.0;
        const trailLen = 14;
        for (let j = trailLen; j >= 0; j--) {
          const u = headU - j * 0.011;
          if (u < 0 || u > 1) continue;
          const px = Math.round(cubic(p.p0[0], p.p1[0], p.p2[0], p.p3[0], u));
          const py = Math.round(cubic(p.p0[1], p.p1[1], p.p2[1], p.p3[1], u));
          const falloff = 1.0 - j / (trailLen + 1);
          const pulseCol = samplePulseColor(clamp01(progress * 0.65 + u * 0.45 - j * 0.015));

          // Soft radial glowing pixel halo
          if (j < 7) {
            const haloR = Math.round(4 + 3 * falloff);
            const g = ctx.createRadialGradient(px, py, 0, px, py, haloR);
            g.addColorStop(0, rgba(pulseCol, 0.42 * falloff));
            g.addColorStop(1, "rgba(0, 0, 0, 0)");
            ctx.fillStyle = g;
            ctx.fillRect(px - haloR, py - haloR, haloR * 2, haloR * 2);
          }
          const coreCol = mixRgb(pulseCol, [255, 249, 219], 0.45 * falloff);
          ctx.fillStyle = rgba(coreCol, 0.85 * falloff);
          ctx.fillRect(px - 1, py - 1, 3, 3);
        }

        // White-hot radial glowing pixel dot at impulse head
        const hx = Math.round(cubic(p.p0[0], p.p1[0], p.p2[0], p.p3[0], headU));
        const hy = Math.round(cubic(p.p0[1], p.p1[1], p.p2[1], p.p3[1], headU));
        const headCol = samplePulseColor(clamp01(progress * 0.65 + headU * 0.45));
        const headGrad = ctx.createRadialGradient(hx, hy, 0, hx, hy, 6);
        headGrad.addColorStop(0, "#FFF9DB");
        headGrad.addColorStop(0.35, rgba(headCol, 0.82));
        headGrad.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = headGrad;
        ctx.fillRect(hx - 6, hy - 6, 12, 12);

        // Subtle circular ripple rings at mid-screen synapse junctions (NO hollow square strokeRect!)
        for (const anchorU of [0.5, 0.78]) {
          const dist = Math.abs(headU - anchorU);
          if (dist < 0.09) {
            const age = 1 - dist / 0.09;
            const ripR = Math.round(4 + age * 9);
            ctx.beginPath();
            ctx.arc(hx, hy, ripR, 0, Math.PI * 2);
            ctx.strokeStyle = rgba(headCol, 0.42 * (1 - age * 0.55));
            ctx.lineWidth = 1;
            ctx.stroke();
          }
        }
      }
    }

    ctx.restore();
  }, [frame, width, height, backgroundImage, pathCount, customPaths, progress, tSec]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden" }}>
      {backgroundImage && (
        <Img
          src={backgroundImage}
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            width,
            height,
            imageRendering: "pixelated",
          }}
        />
      )}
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
    </div>
  );
};

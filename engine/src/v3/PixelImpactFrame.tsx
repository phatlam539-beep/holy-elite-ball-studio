import React, { useEffect, useRef } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { JP_PALETTE, SAFE_ZONES } from "./jpPalette";

export type ImpactVariant = "bw" | "vermilionGold";

export interface PixelImpactFrameProps {
  /** Frame index (local to Sequence) when the impact fires. */
  triggerFrame?: number;
  /** Center of radial shūchūsen speedlines & shockwave ring. */
  centerX?: number;
  centerY?: number;
  /** Color mode for the 1-2f impact flash ("bw" or "vermilionGold"). */
  variant?: ImpactVariant;
  /** Duration of radiating speedlines + shockwave decay in frames (default 8f). */
  decayFrames?: number;
  /** Hard ceiling so speedlines/flashes never cross upper-third captions (default y=145). */
  ceilingY?: number;
  /** Show subtle dark scrim behind upper caption during bright 2f impact flash. */
  captionScrim?: boolean;
  /** Optional wrapper children receiving integer 1-2px micro-shake on peak impact frames. */
  children?: React.ReactNode;
}

const SHAKE_SEQ: Array<[number, number]> = [
  [-2, 1],
  [2, -1],
  [-1, 1],
  [1, 0],
];

/**
 * Pure Canvas 2D anime impact FX (NO WebGL, NO fractional scale/rotate):
 * - 1-2f B/W or vermilion-gold impact flash
 * - Radial shūchūsen (集中線) concentration lines clipped strictly below y=145
 * - Integer-stepped concentric pixel shockwave ring
 * - Optional 1-2px micro-shake wrapper around children
 */
export const PixelImpactFrame: React.FC<PixelImpactFrameProps> = ({
  triggerFrame = 0,
  centerX = 135,
  centerY = 278,
  variant = "vermilionGold",
  decayFrames = 8,
  ceilingY = SAFE_ZONES.fxCeilingY,
  captionScrim = true,
  children,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const dt = frame - triggerFrame;
  const active = dt >= 0 && dt < decayFrames;

  const shake = dt >= 0 && dt < SHAKE_SEQ.length ? SHAKE_SEQ[dt] : [0, 0];

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (!active) return;

    const topClip = Math.round(Math.max(0, ceilingY));
    const cx = Math.round(centerX);
    const cy = Math.round(Math.max(topClip + 24, centerY));

    // Subtle upper scrim during 2f flash keeps captions legible
    if (captionScrim && dt < 2) {
      ctx.fillStyle = "rgba(18, 16, 43, 0.55)";
      ctx.fillRect(0, 0, width, topClip);
    }

    // Clip all impact flashes, speedlines, and shockwave strictly below ceilingY (y=145)
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, topClip, width, height - topClip);
    ctx.clip();

    // 1-2f impact flash frame
    if (dt === 0) {
      ctx.fillStyle = variant === "bw" ? JP_PALETTE.flashWhite : JP_PALETTE.festivalGold;
      ctx.globalAlpha = 0.72;
      ctx.fillRect(0, topClip, width, height - topClip);
    } else if (dt === 1) {
      ctx.fillStyle = variant === "bw" ? JP_PALETTE.indigoDeep : JP_PALETTE.vermilionCoral;
      ctx.globalAlpha = 0.42;
      ctx.fillRect(0, topClip, width, height - topClip);
    }

    // Radial pixel-stepped shūchūsen concentration speedlines
    const rayCount = 24;
    const progress = dt / Math.max(1, decayFrames - 1);
    const innerR = Math.round(48 + progress * 46);
    const outerR = Math.round(Math.hypot(width, height));
    const lineCol =
      dt === 0 && variant === "bw"
        ? JP_PALETTE.ink
        : variant === "bw"
          ? JP_PALETTE.flashWhite
          : dt % 2 === 0
            ? JP_PALETTE.festivalGold
            : JP_PALETTE.vermilionCoral;

    ctx.globalAlpha = Math.max(0, 1 - progress * 0.85);
    ctx.fillStyle = lineCol;
    for (let i = 0; i < rayCount; i++) {
      const ang = (i / rayCount) * Math.PI * 2 + ((i * 19 + dt * 3) % 7) * 0.03;
      const cos = Math.cos(ang);
      const sin = Math.sin(ang);
      const rStart = innerR + ((i * 17) % 18);
      for (let r = rStart; r < outerR; r += 3) {
        const px = Math.round(cx + cos * r);
        const py = Math.round(cy + sin * r);
        if (px < 0 || px >= width || py < topClip || py >= height) continue;
        const thick = r > rStart + 42 ? 2 : 1;
        ctx.fillRect(px, py, thick, thick);
      }
    }

    // Integer-stepped pixel shockwave ring expanding & decaying
    const ringR = Math.round(18 + dt * 16);
    ctx.fillStyle = variant === "bw" ? JP_PALETTE.flashWhite : JP_PALETTE.electricCyan;
    ctx.globalAlpha = Math.max(0, 0.9 - progress * 0.9);
    const ringSteps = Math.max(32, Math.round(ringR * 4));
    for (let s = 0; s < ringSteps; s++) {
      const a = (s / ringSteps) * Math.PI * 2;
      const rx = Math.round(cx + Math.cos(a) * ringR);
      const ry = Math.round(cy + Math.sin(a) * ringR);
      if (ry >= topClip && ry < height && rx >= 0 && rx < width) {
        ctx.fillRect(rx, ry, 2, 2);
      }
    }

    ctx.restore();
    ctx.globalAlpha = 1;
  }, [active, dt, width, height, centerX, centerY, variant, decayFrames, ceilingY, captionScrim]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden" }}>
      {children ? (
        <div
          style={{
            position: "absolute",
            left: shake[0],
            top: shake[1],
            width,
            height,
          }}
        >
          {children}
        </div>
      ) : null}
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
          zIndex: 15,
        }}
      />
    </div>
  );
};

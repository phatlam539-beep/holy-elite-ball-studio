import React from "react";
import { useCurrentFrame } from "remotion";
import { JP_PALETTE, SAFE_ZONES } from "./jpPalette";

export type MangaSfxSize = "sm" | "md" | "lg" | "titan";

export interface MangaSfxStampProps {
  /** Expressive Katakana/manga sound text (e.g. "ドン!!", "ガーン!!", "ゴゴゴ"). */
  text: string;
  /** Top-left anchor on native 270x480 canvas (clamped safely inside IG margins). */
  x: number;
  y: number;
  /** Scale tier (native 270x480 -> 4x final: sm 56px, md 80px, lg 112px, titan 144px). */
  size?: MangaSfxSize;
  /** Main glyph fill color. */
  color?: string;
  /** Contrasting comic rim color behind fill and inside outer ink. */
  rimColor?: string;
  /** Outer ink outline color. */
  inkColor?: string;
  /** Integer horizontal step per glyph for diagonal JoJo/Nichijou lettering (NO CSS rotate!). */
  stepX?: number;
  /** Integer vertical step per glyph for diagonal comic rhythm. */
  stepY?: number;
  /** Tension jitter amplitude in integer pixels (0 = calm, 1-2 = punch/rumble). */
  jitter?: 0 | 1 | 2;
  /** Animate 2f slam-in using integer fontSize overshoot (NO fractional CSS scale!). */
  slamIn?: boolean;
  opacity?: number;
}

const SIZE_PX: Readonly<Record<MangaSfxSize, number>> = {
  sm: 14,
  md: 20,
  lg: 28,
  titan: 36,
};

const FONT_STACK = "'Noto Sans CJK JP', 'Yu Gothic', 'Meiryo', 'MS Gothic', sans-serif";

/**
 * Giant 3-layer manga Katakana SFX stamp (v4.2).
 * Stepped diagonal glyph stacking gives authentic hand-lettered manga punch with ZERO CSS rotate/scale.
 */
export const MangaSfxStamp: React.FC<MangaSfxStampProps> = ({
  text,
  x,
  y,
  size = "lg",
  color = JP_PALETTE.vermilionCoral,
  rimColor = JP_PALETTE.flashWhite,
  inkColor = JP_PALETTE.ink,
  stepX = 0,
  stepY = 0,
  jitter = 1,
  slamIn = true,
  opacity = 1,
}) => {
  const frame = useCurrentFrame();
  const basePx = SIZE_PX[size];

  // 2-frame integer overshoot slam-in (1.35 -> 1.1 -> 1.0)
  const fs = !slamIn
    ? basePx
    : frame === 0
      ? Math.round(basePx * 1.28)
      : frame === 1
        ? Math.round(basePx * 1.1)
        : basePx;

  const chars = Array.from(text);
  const autoStepX = stepX !== 0 ? stepX : Math.round(fs * 0.96);
  const totalW = Math.max(fs, Math.abs(autoStepX) * (chars.length - 1) + fs);
  const totalH = Math.max(fs, Math.abs(stepY) * (chars.length - 1) + fs);

  const clampedX = Math.round(
    Math.max(SAFE_ZONES.leftMargin, Math.min(SAFE_ZONES.rightExcluded - totalW, x))
  );
  const clampedY = Math.round(
    Math.max(SAFE_ZONES.topExcluded + 4, Math.min(SAFE_ZONES.bottomExcluded - totalH, y))
  );

  // Deterministic integer tremble for dramatic rumble/shock beats
  const jx = jitter === 0 ? 0 : (((frame * 7 + text.length * 3) % (jitter * 2 + 1)) - jitter);
  const jy = jitter === 0 ? 0 : (((frame * 11 + text.length * 5) % (jitter * 2 + 1)) - jitter);

  const rimOffsets: readonly (readonly [number, number])[] = [
    [-1, 0], [1, 0], [0, -1], [0, 1],
    [-1, -1], [1, -1], [-1, 1], [1, 1],
  ];
  const inkOffsets: readonly (readonly [number, number])[] = [
    [-2, 0], [2, 0], [0, -2], [0, 2],
    [-2, -1], [2, -1], [-2, 1], [2, 1],
    [-1, -2], [1, -2], [-1, 2], [1, 2],
    [-2, -2], [2, -2], [-2, 2], [2, 2],
    [3, 3], [2, 3], [3, 2],
  ];

  const baseStyle: React.CSSProperties = {
    position: "absolute",
    fontFamily: FONT_STACK,
    fontWeight: 900,
    fontSize: fs,
    lineHeight: 1,
    whiteSpace: "nowrap",
    WebkitFontSmoothing: "none",
  };

  return (
    <div
      style={{
        position: "absolute",
        left: clampedX + jx,
        top: clampedY + jy,
        opacity,
        pointerEvents: "none",
        zIndex: 24,
      }}
    >
      {chars.map((ch, idx) => {
        const gx = autoStepX >= 0 ? idx * autoStepX : (chars.length - 1 - idx) * Math.abs(autoStepX);
        const gy = stepY >= 0 ? idx * stepY : (chars.length - 1 - idx) * Math.abs(stepY);
        // Alternating subtle comic bob per glyph
        const bob = ((frame + idx * 3) % 8 < 4) ? 0 : -1;
        return (
          <div key={`${ch}-${idx}`} style={{ position: "absolute", left: gx, top: gy + bob }}>
            {inkOffsets.map(([ox, oy], k) => (
              <span key={`i-${k}`} aria-hidden="true" style={{ ...baseStyle, left: ox, top: oy, color: inkColor }}>
                {ch}
              </span>
            ))}
            {rimOffsets.map(([ox, oy], k) => (
              <span key={`r-${k}`} aria-hidden="true" style={{ ...baseStyle, left: ox, top: oy, color: rimColor }}>
                {ch}
              </span>
            ))}
            <span style={{ ...baseStyle, left: 0, top: 0, color }}>
              {ch}
            </span>
          </div>
        );
      })}
    </div>
  );
};

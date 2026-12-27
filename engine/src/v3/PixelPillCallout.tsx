import React, { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile, useVideoConfig } from "remotion";
import { JP_PALETTE, SAFE_ZONES } from "./jpPalette";

export interface PixelPillCalloutProps {
  /** Short 1-3 word plain-English label (e.g. "VAGUS NERVE"). */
  label: string;
  /** Pill top-left anchor (auto-clamped strictly inside x: 18..224). */
  x: number;
  y: number;
  /** Organ target pixel coordinate for white-core leader line. */
  targetX: number;
  targetY: number;
  accentColor?: string;
  fontSize?: number;
}

let pillFontPromise: Promise<void> | null = null;
const ensureSilkscreenPill = (): Promise<void> => {
  if (typeof document === "undefined") return Promise.resolve();
  if (!pillFontPromise) {
    const face = new FontFace(
      "Silkscreen",
      `url(${staticFile("fonts/Silkscreen-Bold.ttf")}) format("truetype")`,
      { weight: "700", style: "normal" }
    );
    pillFontPromise = face.load().then((loaded) => {
      document.fonts.add(loaded);
    });
  }
  return pillFontPromise;
};

/**
 * Crisp dark-indigo pill callout + thin white-core leader line (Canvas 2D / DOM integer grid).
 * Clamped strictly inside native x: 18..224 so bright rays never wash out text and labels never hit IG rails.
 */
export const PixelPillCallout: React.FC<PixelPillCalloutProps> = ({
  label,
  x,
  y,
  targetX,
  targetY,
  accentColor = JP_PALETTE.festivalGold,
  fontSize = 8,
}) => {
  const { width, height } = useVideoConfig();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const handle = delayRender("Load Silkscreen-Bold for PixelPillCallout");
    ensureSilkscreenPill()
      .then(() => {
        setReady(true);
        continueRender(handle);
      })
      .catch(() => {
        setReady(true);
        continueRender(handle);
      });
  }, []);

  if (!ready) return null;

  const text = label.toUpperCase();
  const fs = Math.round(fontSize);
  const padX = 4;
  const padY = 2;
  // Silkscreen-Bold character advance ~0.82 * fontSize (rounded conservatively so box never clips text)
  const pillW = Math.round(text.length * fs * 0.82 + padX * 2);
  const pillH = Math.round(fs + padY * 2 + 2);

  const clampedX = Math.round(
    Math.max(SAFE_ZONES.captionXMin, Math.min(SAFE_ZONES.captionXMax - pillW, x))
  );
  const clampedY = Math.round(
    Math.max(SAFE_ZONES.captionYMin, Math.min(SAFE_ZONES.bottomExcluded - pillH, y))
  );

  // Anchor leader line strictly at outer pill edge (never strikes through text!)
  const targetRight = targetX >= clampedX + pillW / 2;
  const startX = targetRight ? clampedX + pillW + 1 : clampedX - 1;
  const startY = Math.round(clampedY + pillH / 2);
  const tx = Math.round(targetX);
  const ty = Math.round(targetY);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, pointerEvents: "none", zIndex: 18 }}>
      {/* White-core crisp leader line with 1px deep-indigo casing */}
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{ position: "absolute", left: 0, top: 0, shapeRendering: "crispEdges" }}
      >
        <line x1={startX} y1={startY} x2={tx} y2={ty} stroke={JP_PALETTE.indigoDeep} strokeWidth={3} />
        <line x1={startX} y1={startY} x2={tx} y2={ty} stroke={JP_PALETTE.flashWhite} strokeWidth={1} />
        <rect x={tx - 2} y={ty - 2} width={4} height={4} fill={JP_PALETTE.indigoDeep} />
        <rect x={tx - 1} y={ty - 1} width={2} height={2} fill={accentColor} />
      </svg>

      {/* Dark-indigo translucent pill backing + 1px accent rim */}
      <div
        style={{
          position: "absolute",
          left: clampedX,
          top: clampedY,
          height: pillH,
          paddingLeft: padX,
          paddingRight: padX,
          paddingTop: padY,
          backgroundColor: "rgba(18, 16, 43, 0.90)",
          border: `1px solid ${accentColor}`,
          boxShadow: `1px 1px 0 ${JP_PALETTE.ink}`,
          color: JP_PALETTE.crispWhite,
          fontFamily: "'Silkscreen', monospace",
          fontWeight: 700,
          fontSize: fs,
          lineHeight: 1,
          whiteSpace: "nowrap",
          boxSizing: "border-box",
        }}
      >
        {text}
      </div>
    </div>
  );
};

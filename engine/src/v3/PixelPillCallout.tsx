import React, { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile, useVideoConfig } from "remotion";
import { clampAndAvoidBoxes, ExcludeBox, JP_PALETTE, SAFE_ZONES } from "./jpPalette";

export interface PixelPillCalloutProps {
  /** Short 1-3 word plain-English label with explicit unit if numeric (e.g. "305 MASS"). */
  label: string;
  /** Pill top-left anchor (auto-clamped strictly inside x: 18..224, y: 65..365). */
  x: number;
  y: number;
  /** Measured landmark organ target pixel coordinate (from `build_qa.py --mode grid`). */
  targetX: number;
  targetY: number;
  accentColor?: string;
  /** Minimum readable native font size (default 9px -> 36px final @ 4x). */
  fontSize?: number;
  /** Optional leader line toggle (default true; pass false for compact standalone v4.4b pills). */
  showLeader?: boolean;
  /** v4.3 exclusion boxes (`face_bbox` / active cut-in bands) so pills never cover faces. */
  excludeBoxes?: readonly ExcludeBox[];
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
 * Crisp dark-indigo pill callout + thin white-core leader line (v4.3 safe bounds + face_bbox clamp).
 */
export const PixelPillCallout: React.FC<PixelPillCalloutProps> = ({
  label,
  x,
  y,
  targetX,
  targetY,
  accentColor = JP_PALETTE.festivalGold,
  fontSize = 9,
  showLeader = true,
  excludeBoxes = [],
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
  const fs = Math.max(8, Math.round(fontSize));
  const padX = 4;
  const padY = 2;
  const pillW = Math.round(text.length * fs * 0.82 + padX * 2);
  const pillH = Math.round(fs + padY * 2 + 2);

  const [clampedX, clampedY] = clampAndAvoidBoxes(
    x,
    y,
    pillW,
    pillH,
    excludeBoxes,
    {
      xMin: SAFE_ZONES.overlayXMin,
      xMax: SAFE_ZONES.overlayXMax,
      yMin: SAFE_ZONES.overlayYMin,
      yMax: SAFE_ZONES.overlayYMax,
    }
  );

  // Anchor leader line strictly at outer pill edge (never strikes through text!)
  const targetRight = targetX >= clampedX + pillW / 2;
  const startX = targetRight ? clampedX + pillW + 1 : clampedX - 1;
  const startY = Math.round(clampedY + pillH / 2);
  const tx = Math.round(Math.max(4, Math.min(width - 4, targetX)));
  const ty = Math.round(Math.max(4, Math.min(height - 4, targetY)));

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, pointerEvents: "none", zIndex: 18 }}>
      {showLeader ? (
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
      ) : null}

      <div
        style={{
          position: "absolute",
          left: clampedX,
          top: clampedY,
          height: pillH,
          paddingLeft: padX,
          paddingRight: padX,
          paddingTop: padY,
          backgroundColor: "rgba(18, 16, 43, 0.92)",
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

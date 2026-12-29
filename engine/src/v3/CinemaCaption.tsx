import React, { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile, useVideoConfig } from "remotion";
import { JP_PALETTE } from "./jpPalette";

export type CaptionPolarity = "darkBg" | "brightBg";

export interface CinemaCaptionProps {
  /** Plain-English upper-third caption (3-6 words/beat, zero jargon). */
  text: string;
  /** Vertical position on 270x480 canvas (strictly upper third y: 72..140). */
  y?: number;
  /** Font size on 270x480 native grid (13-18px -> 52-72px final at 4x). */
  fontSize?: number;
  color?: string;
  /** v4.2 adaptive polarity so captions keep >= 4.5:1 contrast on both dark & bright anime backdrops. */
  polarity?: CaptionPolarity;
  /** Optional subtle comic ribbon backing (auto-enabled on brightBg for crisp anime legibility). */
  showRibbon?: boolean;
}

let fontReadyPromise: Promise<void> | null = null;

const ensureSilkscreenLoaded = (): Promise<void> => {
  if (typeof document === "undefined") return Promise.resolve();
  if (!fontReadyPromise) {
    const face = new FontFace(
      "Silkscreen",
      `url(${staticFile("fonts/Silkscreen-Bold.ttf")}) format("truetype")`,
      { weight: "700", style: "normal" }
    );
    fontReadyPromise = face.load().then((loaded) => {
      document.fonts.add(loaded);
    });
  }
  return fontReadyPromise;
};

/**
 * Full-bleed Pixel-Cinema upper-third caption (Silkscreen-Bold, v4.2 adaptive polarity).
 * Dark bg -> light text + 8-dir #090C14 ink outline.
 * Bright bg -> bold #090C14 ink text on crisp #FFF9E6 comic ribbon with #090C14 hard drop shadow.
 */
export const CinemaCaption: React.FC<CinemaCaptionProps> = ({
  text,
  y = 92,
  fontSize = 15,
  color,
  polarity = "darkBg",
  showRibbon,
}) => {
  const { width } = useVideoConfig();
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    const handle = delayRender("Load Silkscreen-Bold font");
    ensureSilkscreenLoaded()
      .then(() => {
        setLoaded(true);
        continueRender(handle);
      })
      .catch(() => {
        setLoaded(true);
        continueRender(handle);
      });
  }, []);

  if (!loaded) return null;

  const isBright = polarity === "brightBg";
  const fgColor = color ?? (isBright ? JP_PALETTE.ink : "#F8FAFC");
  const outlineColor = isBright ? JP_PALETTE.flashWhite : JP_PALETTE.ink;
  const useRibbon = showRibbon ?? isBright;
  const clampedY = Math.round(Math.max(72, Math.min(140, y)));
  const sidePad = Math.round(width * 0.08);
  const label = text.toUpperCase();

  const baseTextStyle: React.CSSProperties = {
    position: "absolute",
    left: 0,
    top: 0,
    width: "100%",
    textAlign: "center",
    fontFamily: "'Silkscreen', monospace",
    fontWeight: 700,
    fontSize: Math.round(fontSize),
    lineHeight: 1.25,
    letterSpacing: 0,
    whiteSpace: "pre-line",
    WebkitFontSmoothing: "none",
    MozOsxFontSmoothing: "grayscale",
    imageRendering: "pixelated",
  };
  const outlineOffsets: Array<[number, number]> = isBright
    ? [[-1, 0], [1, 0], [0, -1], [0, 1]]
    : [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1], [1, 2]];

  return (
    <div
      style={{
        position: "absolute",
        left: sidePad,
        top: clampedY,
        width: width - sidePad * 2,
        padding: useRibbon ? "3px 4px" : 0,
        backgroundColor: useRibbon ? "rgba(255, 249, 230, 0.94)" : "transparent",
        border: useRibbon ? `2px solid ${JP_PALETTE.ink}` : "none",
        boxShadow: useRibbon ? `2px 2px 0 ${JP_PALETTE.ink}` : "none",
        boxSizing: "border-box",
        pointerEvents: "none",
        zIndex: 26,
      }}
    >
      <div style={{ position: "relative" }}>
        {outlineOffsets.map(([ox, oy], idx) => (
          <span
            key={idx}
            aria-hidden="true"
            style={{
              ...baseTextStyle,
              color: outlineColor,
              left: ox,
              top: oy,
            }}
          >
            {label}
          </span>
        ))}
        <span style={{ ...baseTextStyle, color: fgColor, position: "relative", display: "block" }}>
          {label}
        </span>
      </div>
    </div>
  );
};

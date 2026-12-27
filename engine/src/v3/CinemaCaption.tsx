import React, { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile, useVideoConfig } from "remotion";

export interface CinemaCaptionProps {
  /** Plain-English upper-third caption (3-6 words/beat, zero jargon). */
  text: string;
  /** Vertical position on 270x480 canvas (strictly upper third y: 72..140). */
  y?: number;
  /** Font size on 270x480 native grid (14-18px -> 56-72px final at 4x). */
  fontSize?: number;
  color?: string;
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
 * Full-bleed v3.0 Pixel-Cinema upper-third caption (Silkscreen-Bold).
 * Strictly ZERO HUD, ZERO clocks, ZERO bars, ZERO arrows, ZERO boxes.
 */
export const CinemaCaption: React.FC<CinemaCaptionProps> = ({
  text,
  y = 92,
  fontSize = 15,
  color = "#F8FAFC",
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
  // Solid 4-direction 1px #090C14 pixel outline + 1px bottom-right shadow so white text pops over gold/orange bloom
  const outlineOffsets: Array<[number, number]> = [
    [-1, 0],
    [1, 0],
    [0, -1],
    [0, 1],
    [1, 2],
  ];

  return (
    <div
      style={{
        position: "absolute",
        left: sidePad,
        top: clampedY,
        width: width - sidePad * 2,
        pointerEvents: "none",
        zIndex: 20,
      }}
    >
      {outlineOffsets.map(([ox, oy], idx) => (
        <span
          key={idx}
          aria-hidden="true"
          style={{
            ...baseTextStyle,
            color: "#090C14",
            transform: `translate(${ox}px, ${oy}px)`,
          }}
        >
          {label}
        </span>
      ))}
      <span style={{ ...baseTextStyle, color, position: "relative", display: "block" }}>
        {label}
      </span>
    </div>
  );
};

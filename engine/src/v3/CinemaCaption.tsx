import React, { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile, useVideoConfig } from "remotion";
import { JP_PALETTE, SAFE_ZONES } from "./jpPalette";

export type CaptionPolarity = "darkBg" | "brightBg";

/** v4.3 varied Japanese comic caption styles (require >= 3 distinct styles per ep07+). */
export type CaptionStyle = "cleanOutline" | "ribbonSlant" | "mangaBox" | "spikyShout" | "stampBar";

export interface CinemaCaptionProps {
  /** Plain-English upper-third caption (3-6 words/beat, zero jargon). */
  text: string;
  /** Vertical position on 270x480 canvas (strictly upper third y: 68..140). */
  y?: number;
  /** Font size on 270x480 native grid (13-18px -> 52-72px final at 4x). */
  fontSize?: number;
  color?: string;
  /** Adaptive polarity so captions keep >= 4.5:1 contrast on both dark & bright anime backdrops. */
  polarity?: CaptionPolarity;
  /** v4.3 Japanese comic caption style (defaults match legacy v4.2 behavior when omitted). */
  captionStyle?: CaptionStyle;
  /** Optional accent bar/border color (stampBar / ribbonSlant / spikyShout). */
  accentColor?: string;
  /** Optional explicit ribbon backing override (legacy v4.2 compatibility). */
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

/** Pixel-snapped SVG spiky manga shout polygon (zero CSS blur, zero fractional rotate). */
const SpikyShoutBacking: React.FC<{ w: number; h: number; fill: string; stroke: string; accent: string }> = ({
  w,
  h,
  fill,
  stroke,
  accent,
}) => {
  const cx = Math.round(w / 2);
  const cy = Math.round(h / 2);
  const rx = Math.round(w / 2) + 8;
  const ry = Math.round(h / 2) + 7;
  const pts: string[] = [];
  const spikes = 16;
  for (let i = 0; i < spikes * 2; i++) {
    const a = (i / (spikes * 2)) * Math.PI * 2;
    const isOuter = i % 2 === 0;
    const sx = isOuter ? rx + (i % 4 === 0 ? 4 : 0) : rx - 7;
    const sy = isOuter ? ry + (i % 4 === 0 ? 3 : 0) : ry - 5;
    pts.push(`${Math.round(cx + Math.cos(a) * sx)},${Math.round(cy + Math.sin(a) * sy)}`);
  }
  const poly = pts.join(" ");
  return (
    <svg
      width={w + 24}
      height={h + 22}
      viewBox={`-12 -11 ${w + 24} ${h + 22}`}
      style={{ position: "absolute", left: -12, top: -11, pointerEvents: "none", shapeRendering: "crispEdges" }}
    >
      <polygon points={poly} fill={stroke} transform="translate(2, 2)" />
      <polygon points={poly} fill={accent} stroke={stroke} strokeWidth={3} />
      <polygon
        points={pts
          .map((p) => {
            const [px, py] = p.split(",").map(Number);
            return `${Math.round(cx + (px - cx) * 0.88)},${Math.round(cy + (py - cy) * 0.84)}`;
          })
          .join(" ")}
        fill={fill}
      />
    </svg>
  );
};

/**
 * Full-bleed Pixel-Cinema upper-third caption (Silkscreen-Bold, v4.3 varied comic styles).
 * Supports cleanOutline, ribbonSlant, mangaBox, spikyShout, and stampBar with >= 4.5:1 contrast.
 */
export const CinemaCaption: React.FC<CinemaCaptionProps> = ({
  text,
  y = 92,
  fontSize = 15,
  color,
  polarity = "darkBg",
  captionStyle,
  accentColor,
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
  const resolvedStyle: CaptionStyle =
    captionStyle ?? (showRibbon === false ? "cleanOutline" : isBright ? "mangaBox" : "cleanOutline");

  const accent = accentColor ?? (isBright ? JP_PALETTE.vermilionCoral : JP_PALETTE.festivalGold);
  const clampedY = Math.round(Math.max(SAFE_ZONES.captionYMin + 3, Math.min(140, y)));
  const boxLeft = SAFE_ZONES.captionXMin;
  const boxWidth = Math.min(width - boxLeft * 2, SAFE_ZONES.captionXMax - SAFE_ZONES.captionXMin);
  const label = text.toUpperCase();
  const fs = Math.round(fontSize);
  const lineCount = label.split("\n").length;
  const estH = Math.round(lineCount * fs * 1.25 + 8);

  const fgColor =
    color ??
    (resolvedStyle === "stampBar" || resolvedStyle === "cleanOutline"
      ? JP_PALETTE.flashWhite
      : resolvedStyle === "ribbonSlant" || resolvedStyle === "mangaBox" || resolvedStyle === "spikyShout"
        ? JP_PALETTE.ink
        : isBright
          ? JP_PALETTE.ink
          : "#F8FAFC");

  const outlineColor =
    resolvedStyle === "cleanOutline" || resolvedStyle === "stampBar"
      ? JP_PALETTE.ink
      : JP_PALETTE.flashWhite;

  const outlineOffsets: Array<[number, number]> =
    resolvedStyle === "cleanOutline"
      ? [
          [-2, 0], [2, 0], [0, -2], [0, 2],
          [-2, -1], [2, -1], [-2, 1], [2, 1],
          [-1, -2], [1, -2], [-1, 2], [1, 2],
          [-1, -1], [1, -1], [-1, 1], [1, 1],
          [2, 2], [1, 3], [2, 3],
        ]
      : resolvedStyle === "stampBar"
        ? [[-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1], [1, 2]]
        : [[-1, 0], [1, 0], [0, -1], [0, 1]];

  const baseTextStyle: React.CSSProperties = {
    position: "absolute",
    left: 0,
    top: 0,
    width: "100%",
    textAlign: "center",
    fontFamily: "'Silkscreen', monospace",
    fontWeight: 700,
    fontSize: fs,
    lineHeight: 1.25,
    letterSpacing: 0,
    whiteSpace: "pre-line",
    WebkitFontSmoothing: "none",
    MozOsxFontSmoothing: "grayscale",
    imageRendering: "pixelated",
  };

  let wrapperStyle: React.CSSProperties = {
    position: "absolute",
    left: boxLeft,
    top: clampedY,
    width: boxWidth,
    boxSizing: "border-box",
    pointerEvents: "none",
    zIndex: 26,
  };

  if (resolvedStyle === "mangaBox") {
    wrapperStyle = {
      ...wrapperStyle,
      padding: "3px 4px",
      backgroundColor: "rgba(255, 249, 230, 0.95)",
      border: `2px solid ${JP_PALETTE.ink}`,
      boxShadow: `2px 2px 0 ${JP_PALETTE.ink}`,
    };
  } else if (resolvedStyle === "ribbonSlant") {
    wrapperStyle = {
      ...wrapperStyle,
      padding: "4px 6px",
      backgroundColor: isBright ? JP_PALETTE.festivalGold : JP_PALETTE.sunCream,
      borderTop: `2px solid ${JP_PALETTE.ink}`,
      borderBottom: `2px solid ${JP_PALETTE.ink}`,
      borderLeft: `6px solid ${accent}`,
      borderRight: `2px solid ${JP_PALETTE.ink}`,
      clipPath: "polygon(6px 0, 100% 0, calc(100% - 6px) 100%, 0 100%)",
    };
  } else if (resolvedStyle === "stampBar") {
    wrapperStyle = {
      ...wrapperStyle,
      padding: "4px 6px",
      backgroundColor: JP_PALETTE.indigoDeep,
      borderTop: `2px solid ${accent}`,
      borderBottom: `2px solid ${accent}`,
      boxShadow: `0 2px 0 ${JP_PALETTE.ink}`,
    };
  } else if (resolvedStyle === "spikyShout") {
    wrapperStyle = {
      ...wrapperStyle,
      padding: "4px 6px",
    };
  }

  return (
    <div style={wrapperStyle}>
      {resolvedStyle === "spikyShout" ? (
        <SpikyShoutBacking
          w={boxWidth}
          h={estH}
          fill={JP_PALETTE.flashWhite}
          stroke={JP_PALETTE.ink}
          accent={accent}
        />
      ) : null}
      <div style={{ position: "relative" }}>
        {outlineOffsets.map(([ox, oy], idx) => (
          <span
            key={idx}
            aria-hidden="true"
            style={{ ...baseTextStyle, color: outlineColor, left: ox, top: oy }}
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

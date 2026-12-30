import React, { useEffect, useRef, useState } from "react";
import { continueRender, delayRender, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { CaptionStyle } from "./CinemaCaption";
import { ExcludeBox, JP_PALETTE, SAFE_ZONES } from "./jpPalette";
import { MangaSfxSize, MangaSfxStamp } from "./MangaSfxStamp";

/** Shared 4x4 Bayer ordered dithering matrix (integer pixel-snapped). */
export const BAYER4: readonly (readonly number[])[] = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

export const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

let silkscreenPromise: Promise<void> | null = null;
/** Singleton FontFace loader for Silkscreen-Bold (safe across multiple components). */
export const ensureSilkscreen = (): Promise<void> => {
  if (typeof document === "undefined") return Promise.resolve();
  if (!silkscreenPromise) {
    const face = new FontFace(
      "Silkscreen",
      `url(${staticFile("fonts/Silkscreen-Bold.ttf")}) format("truetype")`,
      { weight: "700", style: "normal" }
    );
    silkscreenPromise = face.load().then((loaded) => {
      document.fonts.add(loaded);
    });
  }
  return silkscreenPromise;
};

export type EmoteId =
  | "pixel_anger_vein"
  | "pixel_sparkle_star"
  | "pixel_down_arrow_cute"
  | "pixel_lightning_mini"
  | "pixel_cute_heart_soft"
  | "pixel_music_note_sparkle"
  | "pixel_exclamation_double"
  | "pixel_sweat_drop";

export interface EmoteSpec {
  rows: readonly string[];
  palette: Readonly<Record<string, string>>;
}

/** Shared hand-drawn crisp pixel anime emote matrices (integer px, zero blur). */
export const EMOTE_GRIDS: Readonly<Record<EmoteId, EmoteSpec>> = {
  pixel_anger_vein: {
    rows: [
      "..R...R...",
      "...R.R....",
      "RRR...RRR.",
      "...R.R....",
      ".R.W.W.R..",
      "...R.R....",
      "RRR...RRR.",
      "...R.R....",
      "..R...R...",
    ],
    palette: { R: JP_PALETTE.vermilionCoral, W: "#FFE4E6" },
  },
  pixel_sparkle_star: {
    rows: [
      "....W....",
      "....Y....",
      "...CWC...",
      "..CYWYC..",
      "WYWWWWYW.",
      "..CYWYC..",
      "...CWC...",
      "....Y....",
      "....W....",
    ],
    palette: { W: JP_PALETTE.flashWhite, Y: JP_PALETTE.festivalGold, C: JP_PALETTE.electricCyan },
  },
  pixel_down_arrow_cute: {
    rows: [
      "...CCC...",
      "...CWC...",
      "...CCC...",
      "...CCC...",
      ".CCCCCCC.",
      "..CWWWC..",
      "...CCC...",
      "....C....",
    ],
    palette: { C: JP_PALETTE.electricCyan, W: "#E8FBFF" },
  },
  pixel_lightning_mini: {
    rows: [
      "....YYY..",
      "...YWW...",
      "..YWW....",
      ".YYYYYY..",
      "....YWY..",
      "...YWY...",
      "..YWY....",
      ".YY......",
    ],
    palette: { Y: JP_PALETTE.festivalGold, W: "#FFF9DB" },
  },
  pixel_cute_heart_soft: {
    rows: [
      ".PP...PP.",
      "PWWP.PPWP",
      "PWWPPWWPP",
      "PPPPPPPPP",
      ".PPCCCPP.",
      "..PCPCP..",
      "...PCP...",
      "....P....",
    ],
    palette: { P: JP_PALETTE.sakuraPink, W: "#FFEAF4", C: JP_PALETTE.electricCyan },
  },
  pixel_music_note_sparkle: {
    rows: [
      "....YYYY.",
      "...Y...Y.",
      "...Y...Y.",
      "...Y..YY.",
      ".YYY.YWW.",
      "YWWY..YY.",
      ".YY......",
    ],
    palette: { Y: JP_PALETTE.festivalGold, W: "#FFF9DB" },
  },
  pixel_exclamation_double: {
    rows: [
      ".RR..RR..",
      ".RW..RW..",
      ".RR..RR..",
      ".RR..RR..",
      ".RR..RR..",
      ".........",
      ".RR..RR..",
      ".RW..RW..",
    ],
    palette: { R: JP_PALETTE.vermilionCoral, W: "#FFE5E5" },
  },
  pixel_sweat_drop: {
    rows: [
      "....C....",
      "...CWC...",
      "..CWCCC..",
      ".CWCCCCC.",
      ".CCCCCCC.",
      ".CCBBCCC.",
      "..CCCCC..",
      "...CCC...",
    ],
    palette: { C: JP_PALETTE.electricCyan, W: "#F0FDFF", B: "#1B8EC2" },
  },
};

export interface PixelEmoteProps {
  id: EmoteId;
  x: number;
  y: number;
  px?: number;
}

/** Integer-snapped bobbing pixel anime emote (pure React.createElement for .ts compatibility). */
export const PixelEmote: React.FC<PixelEmoteProps> = ({ id, x, y, px = 2 }) => {
  const f = useCurrentFrame();
  const spec = EMOTE_GRIDS[id];
  const bob = f % 10 < 5 ? 0 : -1;
  const cx = Math.round(Math.max(SAFE_ZONES.leftMargin, Math.min(SAFE_ZONES.rightExcluded - 18, x)));
  const cy = Math.round(Math.max(SAFE_ZONES.captionYMin, Math.min(SAFE_ZONES.bottomExcluded - 18, y + bob)));
  const outlines: React.ReactNode[] = [];
  const pixels: React.ReactNode[] = [];

  spec.rows.forEach((row, ry) => {
    for (let rx = 0; rx < row.length; rx++) {
      const col = spec.palette[row[rx]];
      if (!col) continue;
      outlines.push(
        React.createElement("div", {
          key: `o-${ry}-${rx}`,
          style: {
            position: "absolute",
            left: rx * px - 1,
            top: ry * px - 1,
            width: px + 2,
            height: px + 2,
            backgroundColor: JP_PALETTE.ink,
          },
        })
      );
      pixels.push(
        React.createElement("div", {
          key: `p-${ry}-${rx}`,
          style: {
            position: "absolute",
            left: rx * px,
            top: ry * px,
            width: px,
            height: px,
            backgroundColor: col,
          },
        })
      );
    }
  });

  return React.createElement(
    "div",
    { style: { position: "absolute", left: cx, top: cy, pointerEvents: "none", zIndex: 25 } },
    outlines,
    pixels
  );
};

export interface KatakanaStampProps {
  text: string;
  x: number;
  y: number;
  color?: string;
  opacity?: number;
  fontSize?: number;
}

/** Legacy Katakana SFX stamp clamped strictly inside v4.1 safe accent zones (kept for Ep 04/05 compat). */
export const KatakanaStamp: React.FC<KatakanaStampProps> = ({
  text,
  x,
  y,
  color = JP_PALETTE.festivalGold,
  opacity = 0.9,
  fontSize = 10,
}) => {
  const f = useCurrentFrame();
  const fs = Math.round(fontSize);
  const estW = Math.round(text.length * fs * 0.95);
  const cx = Math.round(Math.max(SAFE_ZONES.captionXMin, Math.min(SAFE_ZONES.captionXMax - estW, x)));
  const cy = Math.round(
    Math.max(SAFE_ZONES.captionYMin, Math.min(SAFE_ZONES.captionYMax - fs, y + (f % 8 < 4 ? 0 : -1)))
  );
  return React.createElement(
    "div",
    {
      style: {
        position: "absolute",
        left: cx,
        top: cy,
        fontFamily: "'Noto Sans CJK JP', 'Meiryo', 'Yu Gothic', 'MS Gothic', sans-serif",
        fontWeight: 900,
        fontSize: fs,
        lineHeight: 1,
        color,
        opacity,
        textShadow: `-1px 0 ${JP_PALETTE.ink}, 1px 0 ${JP_PALETTE.ink}, 0 -1px ${JP_PALETTE.ink}, 0 1px ${JP_PALETTE.ink}, 1px 1px ${JP_PALETTE.ink}`,
        pointerEvents: "none",
        zIndex: 23,
        whiteSpace: "nowrap",
      },
    },
    text
  );
};

export interface CaptionSegment {
  text: string;
  color?: string;
}

/** Pure integer 3-frame squash-stretch font size (0.80 -> 1.15 -> 1.0); Frame-0 hook stays baseSize. */
export const getSquashStretchFontSize = (
  frame: number,
  baseSize: number,
  skipPopOnFrame0 = false
): number => {
  if (skipPopOnFrame0 && frame === 0) return Math.round(baseSize);
  if (frame === 0) return Math.max(10, Math.round(baseSize * 0.8));
  if (frame === 1) return Math.round(baseSize * 1.15);
  return Math.round(baseSize);
};

/** Pure integer vertical pop offset aligned with squash-stretch font steps. */
export const getSquashStretchDy = (frame: number, skipPopOnFrame0 = false): number => {
  if (skipPopOnFrame0 && frame === 0) return 0;
  if (frame === 0) return 3;
  if (frame === 1) return -2;
  return 0;
};

export interface AnimeCaptionProps {
  lines: CaptionSegment[][];
  y?: number;
  baseSize?: number;
  skipPopOnFrame0?: boolean;
  /** v4.2 adaptive polarity: "darkBg" (white + dark outline) or "brightBg" (ink on cream comic ribbon). */
  polarity?: "darkBg" | "brightBg";
  /** Optional v4.3 varied comic caption style (when omitted, legacy v4.2 behavior is preserved verbatim). */
  captionStyle?: CaptionStyle;
  /** Optional accent color for ribbonSlant / stampBar / spikyShout. */
  accentColor?: string;
  /** Optional subtle borderless gradient scrim behind darkBg captions. */
  scrim?: boolean;
  emote?: EmoteId;
  emotePos?: [number, number];
  sfxStamp?: string;
  sfxColor?: string;
  sfxPos?: [number, number];
  sfxOpacity?: number;
  /** Optional v4.2 size upgrade ("sm"|"md"|"lg"|"titan") using MangaSfxStamp instead of legacy 10px. */
  sfxSize?: MangaSfxSize;
  /** Optional v4.3 exclusion boxes for embedded MangaSfxStamp. */
  excludeBoxes?: readonly ExcludeBox[];
}

const OUTLINE_OFFSETS: readonly (readonly [number, number])[] = [
  [-1, 0], [1, 0], [0, -1], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1], [1, 2],
];
const BRIGHT_OUTLINE: readonly (readonly [number, number])[] = [
  [-1, 0], [1, 0], [0, -1], [0, 1],
];

/** Plain-English Silkscreen-Bold caption with integer squash-stretch pop-in & v4.2 polarity. */
export const AnimeCaption: React.FC<AnimeCaptionProps> = ({
  lines,
  y = 72,
  baseSize = 13,
  skipPopOnFrame0 = false,
  polarity = "darkBg",
  captionStyle,
  accentColor,
  scrim = false,
  emote,
  emotePos,
  sfxStamp,
  sfxColor = JP_PALETTE.festivalGold,
  sfxPos,
  sfxOpacity = 0.92,
  sfxSize,
  excludeBoxes = [],
}) => {
  const f = useCurrentFrame();
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    const h = delayRender("Load Silkscreen-Bold (pixelPrimitives)");
    ensureSilkscreen()
      .then(() => {
        setLoaded(true);
        continueRender(h);
      })
      .catch(() => {
        setLoaded(true);
        continueRender(h);
      });
  }, []);

  if (!loaded) return null;

  const isBright = polarity === "brightBg";
  const resolvedStyle: CaptionStyle | undefined = captionStyle;
  const effectiveBright =
    resolvedStyle === "mangaBox" || resolvedStyle === "ribbonSlant" || resolvedStyle === "spikyShout"
      ? true
      : resolvedStyle === "stampBar" || resolvedStyle === "cleanOutline"
        ? false
        : isBright;
  const accent = accentColor ?? (effectiveBright ? JP_PALETTE.vermilionCoral : JP_PALETTE.festivalGold);
  const fs = getSquashStretchFontSize(f, baseSize, skipPopOnFrame0);
  const dy = getSquashStretchDy(f, skipPopOnFrame0);
  const clampedY = Math.round(Math.max(SAFE_ZONES.captionYMin, Math.min(118, y + dy)));
  const offsets: readonly (readonly [number, number])[] =
    resolvedStyle === "cleanOutline"
      ? [
          [-2, 0], [2, 0], [0, -2], [0, 2],
          [-2, -1], [2, -1], [-2, 1], [2, 1],
          [-1, -2], [1, -2], [-1, 2], [1, 2],
          [-1, -1], [1, -1], [-1, 1], [1, 1],
          [2, 2], [1, 3], [2, 3],
        ]
      : effectiveBright
        ? BRIGHT_OUTLINE
        : OUTLINE_OFFSETS;

  const renderLines = (forceOutline: boolean) =>
    React.createElement(
      "div",
      {
        style: {
          textAlign: "center",
          fontFamily: "'Silkscreen', monospace",
          fontWeight: 700,
          fontSize: fs,
          lineHeight: 1.24,
          letterSpacing: 0,
        },
      },
      lines.map((segs, li) =>
        React.createElement(
          "div",
          { key: li, style: { whiteSpace: "nowrap" } },
          segs.map((seg, si) =>
            React.createElement(
              "span",
              {
                key: si,
                style: {
                  color: forceOutline
                    ? effectiveBright ? JP_PALETTE.flashWhite : JP_PALETTE.ink
                    : seg.color ?? (effectiveBright ? JP_PALETTE.ink : JP_PALETTE.crispWhite),
                },
              },
              seg.text
            )
          )
        )
      )
    );

  const boxInner = React.createElement(
    "div",
    { style: { position: "relative", width: "100%" } },
    offsets.map(([ox, oy], idx) =>
      React.createElement(
        "div",
        {
          key: idx,
          "aria-hidden": true,
          style: { position: "absolute", left: ox, top: oy, width: "100%" },
        },
        renderLines(true)
      )
    ),
    React.createElement("div", { style: { position: "relative", width: "100%" } }, renderLines(false))
  );

  const boxW = SAFE_ZONES.captionXMax - SAFE_ZONES.captionXMin;
  const estH = Math.round(lines.length * fs * 1.24 + 8);
  let spikySvg: React.ReactNode = null;
  const boxStyle: React.CSSProperties = {
    position: "absolute",
    left: SAFE_ZONES.captionXMin,
    top: clampedY,
    width: boxW,
    boxSizing: "border-box",
    pointerEvents: "none",
    zIndex: 26,
  };

  if (resolvedStyle === "cleanOutline") {
    boxStyle.padding = 0;
    boxStyle.backgroundColor = "transparent";
    boxStyle.border = "none";
  } else if (resolvedStyle === "ribbonSlant") {
    boxStyle.padding = "4px 6px";
    boxStyle.backgroundColor = JP_PALETTE.festivalGold;
    boxStyle.borderTop = `2px solid ${JP_PALETTE.ink}`;
    boxStyle.borderBottom = `2px solid ${JP_PALETTE.ink}`;
    boxStyle.borderLeft = `6px solid ${accent}`;
    boxStyle.borderRight = `2px solid ${JP_PALETTE.ink}`;
    boxStyle.clipPath = "polygon(6px 0, 100% 0, calc(100% - 6px) 100%, 0 100%)";
  } else if (resolvedStyle === "stampBar") {
    boxStyle.padding = "4px 6px";
    boxStyle.backgroundColor = JP_PALETTE.indigoDeep;
    boxStyle.borderTop = `2px solid ${accent}`;
    boxStyle.borderBottom = `2px solid ${accent}`;
    boxStyle.boxShadow = `0 2px 0 ${JP_PALETTE.ink}`;
  } else if (resolvedStyle === "spikyShout") {
    boxStyle.padding = "4px 6px";
    const cx = Math.round(boxW / 2);
    const cy = Math.round(estH / 2);
    const rx = Math.round(boxW / 2) + 8;
    const ry = Math.round(estH / 2) + 7;
    const pts: string[] = [];
    for (let i = 0; i < 32; i++) {
      const a = (i / 32) * Math.PI * 2;
      const isOuter = i % 2 === 0;
      const sx = isOuter ? rx + (i % 4 === 0 ? 4 : 0) : rx - 7;
      const sy = isOuter ? ry + (i % 4 === 0 ? 3 : 0) : ry - 5;
      pts.push(`${Math.round(cx + Math.cos(a) * sx)},${Math.round(cy + Math.sin(a) * sy)}`);
    }
    const innerPts = pts
      .map((p) => {
        const [px, py] = p.split(",").map(Number);
        return `${Math.round(cx + (px - cx) * 0.88)},${Math.round(cy + (py - cy) * 0.84)}`;
      })
      .join(" ");
    spikySvg = React.createElement(
      "svg",
      {
        width: boxW + 24,
        height: estH + 22,
        viewBox: `-12 -11 ${boxW + 24} ${estH + 22}`,
        style: { position: "absolute", left: -12, top: -11, pointerEvents: "none", shapeRendering: "crispEdges" },
      },
      React.createElement("polygon", { points: pts.join(" "), fill: JP_PALETTE.ink, transform: "translate(2, 2)" }),
      React.createElement("polygon", { points: pts.join(" "), fill: accent, stroke: JP_PALETTE.ink, strokeWidth: 3 }),
      React.createElement("polygon", { points: innerPts, fill: JP_PALETTE.flashWhite })
    );
  } else {
    // Legacy v4.2 default (mangaBox on brightBg, cleanOutline on darkBg)
    boxStyle.padding = effectiveBright ? "3px 4px" : 0;
    boxStyle.backgroundColor = effectiveBright ? "rgba(255, 249, 230, 0.94)" : "transparent";
    boxStyle.border = effectiveBright ? `2px solid ${JP_PALETTE.ink}` : "none";
    boxStyle.boxShadow = effectiveBright ? `2px 2px 0 ${JP_PALETTE.ink}` : "none";
  }

  const captionBox = React.createElement("div", { style: boxStyle }, spikySvg, boxInner);

  const scrimEl =
    scrim && !effectiveBright
      ? React.createElement("div", {
          style: {
            position: "absolute",
            left: 0,
            top: 0,
            width: 270,
            height: 148,
            background: "linear-gradient(to bottom, rgba(18,16,43,0.82) 0%, rgba(18,16,43,0.72) 68%, rgba(18,16,43,0) 100%)",
            pointerEvents: "none",
            zIndex: 14,
          },
        })
      : null;

  const sfxEl =
    sfxStamp && sfxPos
      ? sfxSize
        ? React.createElement(MangaSfxStamp, {
            text: sfxStamp,
            x: sfxPos[0],
            y: sfxPos[1],
            size: sfxSize,
            color: sfxColor,
            excludeBoxes,
            opacity: sfxOpacity,
          })
        : React.createElement(KatakanaStamp, {
            text: sfxStamp,
            x: sfxPos[0],
            y: sfxPos[1],
            color: sfxColor,
            opacity: sfxOpacity,
          })
      : null;

  return React.createElement(
    React.Fragment,
    null,
    scrimEl,
    captionBox,
    emote && emotePos ? React.createElement(PixelEmote, { id: emote, x: emotePos[0], y: emotePos[1], px: 2 }) : null,
    sfxEl
  );
};

export interface FlowSeqProps {
  basePath: string;
  folder: string;
  count: number;
  punchFromFrame?: number;
}

/** Frame-accurate 1:1 native 270x480 sequence player with optional integer anime punch-in. */
export const FlowSeq: React.FC<FlowSeqProps> = ({ basePath, folder, count, punchFromFrame }) => {
  const f = useCurrentFrame();
  const idx = Math.min(count, Math.max(1, f + 1));
  const punched = punchFromFrame !== undefined && f >= punchFromFrame;
  const w = punched ? 292 : 270;
  const h = punched ? 518 : 480;
  const left = punched ? -11 : 0;
  const top = punched ? -22 : 0;
  return React.createElement(Img, {
    src: staticFile(`${basePath}/${folder}/f_${String(idx).padStart(3, "0")}.png`),
    style: { position: "absolute", left, top, width: w, height: h, imageRendering: "pixelated" },
  });
};

export interface BayerCrossDitherLoopProps {
  durationFrames: number;
  fromSrc: string;
  toSrc: string;
  ditherFrames?: number;
}

/** Fast 6f 4x4 Bayer cross-dither directly from final pose to exact f000 loop image (zero black void). */
export const BayerCrossDitherLoop: React.FC<BayerCrossDitherLoopProps> = ({
  fromSrc,
  toSrc,
  ditherFrames = 6,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [fromImg, setFromImg] = useState<HTMLImageElement | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const h = delayRender("Load final frame for BayerCrossDitherLoop");
    const img = new window.Image();
    img.crossOrigin = "anonymous";
    img.onload = () => {
      setFromImg(img);
      continueRender(h);
    };
    img.onerror = () => continueRender(h);
    img.src = staticFile(fromSrc);
  }, [fromSrc]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (!fromImg || frame >= ditherFrames) return;
    ctx.drawImage(fromImg, 0, 0, width, height);
    const progress = (frame + 1) / (ditherFrames + 1);
    const blk = 2;
    for (let y = 0; y < height; y += blk) {
      const bRow = BAYER4[(y >> 1) & 3];
      for (let x = 0; x < width; x += blk) {
        if (progress >= (bRow[(x >> 1) & 3] + 0.5) / 16) {
          ctx.clearRect(x, y, blk, blk);
        }
      }
    }
  }, [frame, fromImg, width, height, ditherFrames]);

  return React.createElement(
    "div",
    {
      style: {
        position: "absolute",
        left: 0,
        top: 0,
        width,
        height,
        overflow: "hidden",
        backgroundColor: JP_PALETTE.indigoDeep,
      },
    },
    React.createElement(Img, {
      src: staticFile(toSrc),
      style: { position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" },
    }),
    frame < ditherFrames
      ? React.createElement("canvas", {
          ref: canvasRef,
          width,
          height,
          style: { position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" },
        })
      : null
  );
};

export interface BayerIrisLoopProps {
  durationFrames: number;
  fromSrc: string;
  toSrc: string;
  centerX?: number;
  centerY?: number;
  closeFrames?: number;
}

/** Legacy 4x4 Bayer iris closing from last shot onto exact Frame-0 loop image. */
export const BayerIrisLoop: React.FC<BayerIrisLoopProps> = ({
  durationFrames,
  fromSrc,
  toSrc,
  centerX = 135,
  centerY = 248,
  closeFrames = 12,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const showTarget = frame >= closeFrames;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (frame >= Math.max(closeFrames + 4, durationFrames - 8)) return;

    const blk = 2;
    const isClosing = frame < closeFrames;
    const u = isClosing
      ? clamp01(frame / Math.max(1, closeFrames - 1))
      : clamp01((frame - closeFrames) / Math.max(1, durationFrames - closeFrames - 8));
    const r = isClosing ? (1 - u) * 280 : u * 310;
    const feather = isClosing ? 36 : 32;

    for (let y = 0; y < height; y += blk) {
      const bRow = BAYER4[(y >> 1) & 3];
      for (let x = 0; x < width; x += blk) {
        const d = Math.hypot(x - centerX, (y - centerY) * 0.88);
        const t = clamp01((d - r) / feather);
        if (t > bRow[(x >> 1) & 3] / 16) {
          ctx.fillStyle = JP_PALETTE.ink;
          ctx.fillRect(x, y, blk, blk);
        }
      }
    }
  }, [frame, width, height, durationFrames, centerX, centerY, closeFrames]);

  return React.createElement(
    "div",
    {
      style: {
        position: "absolute",
        left: 0,
        top: 0,
        width,
        height,
        overflow: "hidden",
        backgroundColor: JP_PALETTE.ink,
      },
    },
    React.createElement(Img, {
      src: staticFile(showTarget ? toSrc : fromSrc),
      style: { position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" },
    }),
    React.createElement("canvas", {
      ref: canvasRef,
      width,
      height,
      style: { position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" },
    })
  );
};

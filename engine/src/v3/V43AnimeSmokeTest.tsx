import React, { useEffect, useRef } from "react";
import { useCurrentFrame } from "remotion";
import { ExcludeBox, JP_PALETTE } from "./jpPalette";
import {
  EpisodeCalloutSpec,
  EpisodeCaptionSpec,
  EpisodeMangaSfxSpec,
  EpisodeShotSpec,
  PixelEpisodeShell,
} from "./PixelEpisodeShell";

/**
 * Pure Canvas 2D stylized Jay-inspired silhouette + crisp side-profile anatomy plate (0 Flow credits).
 * Proves v4.3 upgrades: mangaDiagonalSlash / speedLineSweep / panelTear wipes, 4 distinct caption styles
 * (incl. spikyShout), clamped MangaSfxStamp avoiding face_bbox, and unit-labeled PixelPillCallout.
 */
const HeroOrAnatomyPlate: React.FC<{ variant: "hook" | "reaction" | "profile" | "shock" }> = ({ variant }) => {
  const frame = useCurrentFrame();
  const ref = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, 270, 480);

    const bob = frame % 8 < 4 ? 0 : -2;

    if (variant === "profile") {
      // Friendly bright side-profile airway/nose silhouette (zero dark red globs, readable in 1s!)
      const ox = 72;
      const oy = 175 + bob;
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(ox + 18, oy + 12, 114, 152);
      ctx.fillStyle = JP_PALETTE.jayMid;
      ctx.fillRect(ox + 22, oy + 16, 106, 144);
      // Distinct nose bridge projecting left
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(ox, oy + 62, 26, 26);
      ctx.fillStyle = JP_PALETTE.jayMid;
      ctx.fillRect(ox + 4, oy + 66, 22, 18);
      // Bright cyan nasal cavity -> palate -> airway tube
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(ox + 14, oy + 72, 74, 24);
      ctx.fillRect(ox + 72, oy + 72, 26, 86);
      ctx.fillStyle = JP_PALETTE.skyPop;
      ctx.fillRect(ox + 18, oy + 76, 66, 16);
      ctx.fillRect(ox + 76, oy + 76, 18, 78);
      // Amber tongue/palate separation
      ctx.fillStyle = JP_PALETTE.peachPop;
      ctx.fillRect(ox + 22, oy + 102, 50, 22);
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(ox + 18, oy + 98, 56, 4);
      // Animated lime volatile vapor particles travelling UP nasal channel
      for (let i = 0; i < 4; i++) {
        const px = ox + 24 + ((frame * 3 + i * 16) % 52);
        const py = oy + 80 + (i % 2) * 4;
        ctx.fillStyle = JP_PALETTE.matchaMint;
        ctx.fillRect(px, py, 6, 6);
        ctx.fillStyle = JP_PALETTE.flashWhite;
        ctx.fillRect(px + 1, py + 1, 2, 2);
      }
      return;
    }

    const cx = variant === "hook" ? 112 : variant === "reaction" ? 156 : 135;
    const cy = 278 + bob;
    for (let dy = -38; dy <= 38; dy += 2) {
      for (let dx = -30; dx <= 30; dx += 2) {
        const d = (dx * dx) / (30 * 30) + (dy * dy) / (38 * 38);
        if (d <= 1.0) {
          ctx.fillStyle =
            d > 0.85 ? JP_PALETTE.ink : dy < -18 ? JP_PALETTE.jayShadow : dy < 8 ? JP_PALETTE.jayMid : JP_PALETTE.jayHighlight;
          ctx.fillRect(cx + dx, cy - 28 + dy, 2, 2);
        }
      }
    }
    ctx.fillStyle = JP_PALETTE.ink;
    for (let i = -20; i <= 20; i += 8) {
      ctx.fillRect(cx + i - 2, cy - 66, 4, 24);
    }
    ctx.fillStyle = JP_PALETTE.ink;
    ctx.fillRect(cx - 56, cy + 16, 112, 92);
    ctx.fillStyle = variant === "shock" ? "#231B45" : "#2D3359";
    ctx.fillRect(cx - 52, cy + 20, 104, 86);
    ctx.fillStyle = JP_PALETTE.crispWhite;
    ctx.fillRect(cx - 22, cy + 18, 44, 2);
    ctx.fillRect(cx - 18, cy + 22, 36, 2);

    if (variant === "shock") {
      for (const ex of [-14, 14]) {
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(cx + ex - 9, cy - 38, 18, 20);
        ctx.fillStyle = JP_PALETTE.flashWhite;
        ctx.fillRect(cx + ex - 7, cy - 36, 14, 16);
        ctx.fillStyle = JP_PALETTE.electricCyan;
        ctx.fillRect(cx + ex - 3, cy - 30, 6, 6);
      }
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(cx - 10, cy - 12, 20, 14);
      ctx.fillStyle = JP_PALETTE.vermilionCoral;
      ctx.fillRect(cx - 8, cy - 4, 16, 4);
    } else if (variant === "reaction") {
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(cx - 20, cy - 28, 12, 4);
      ctx.fillRect(cx + 8, cy - 28, 12, 4);
      ctx.fillStyle = JP_PALETTE.sakuraPink;
      for (let i = 0; i < 3; i++) {
        ctx.fillRect(cx - 24 + i * 4, cy - 16, 2, 6);
        ctx.fillRect(cx + 14 + i * 4, cy - 16, 2, 6);
      }
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(cx - 6, cy - 12, 12, 6);
    } else {
      for (const ex of [-14, 14]) {
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(cx + ex - 8, cy - 36, 16, 14);
        ctx.fillStyle = JP_PALETTE.flashWhite;
        ctx.fillRect(cx + ex - 6, cy - 34, 12, 10);
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(cx + ex - 2, cy - 32, 6, 8);
        ctx.fillStyle = JP_PALETTE.flashWhite;
        ctx.fillRect(cx + ex - 4, cy - 34, 4, 4);
      }
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(cx - 10, cy - 12, 20, 6);
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(cx - 10, cy - 14, 20, 2);
      ctx.fillRect(cx - 10, cy - 6, 20, 2);
    }
  }, [frame, variant]);

  return (
    <canvas
      ref={ref}
      width={270}
      height={480}
      style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, imageRendering: "pixelated" }}
    />
  );
};

// Explicit face_bbox exclusion rectangles demonstrating zero SFX/face occlusion!
const FACE_HOOK: ExcludeBox[] = [[78, 210, 146, 294]];
const FACE_REACT: ExcludeBox[] = [[122, 210, 190, 294]];
const FACE_SHOCK: ExcludeBox[] = [[100, 208, 170, 294]];

const SHOTS: EpisodeShotSpec[] = [
  {
    id: "v43_s1_slash",
    startFrame: 0,
    durationFrames: 24,
    backdrop: { mood: "sunburstPop" },
    impact: { triggerFrame: 0, variant: "vermilionGold", decayFrames: 5, captionScrim: false },
    customNode: <HeroOrAnatomyPlate variant="hook" />,
  },
  {
    id: "v43_s2_sweep",
    startFrame: 24,
    durationFrames: 24,
    backdrop: { mood: "shoujoSparkle" },
    wipeIn: { mode: "mangaDiagonalSlash", durationFrames: 5, color: JP_PALETTE.indigoDeep, accentColor: JP_PALETTE.festivalGold },
    customNode: <HeroOrAnatomyPlate variant="reaction" />,
  },
  {
    id: "v43_s3_profile",
    startFrame: 48,
    durationFrames: 24,
    backdrop: { mood: "bioCutaway" },
    wipeIn: { mode: "speedLineSweep", durationFrames: 5, color: JP_PALETTE.indigoDeep, accentColor: JP_PALETTE.electricCyan },
    customNode: <HeroOrAnatomyPlate variant="profile" />,
  },
  {
    id: "v43_s4_tear",
    startFrame: 72,
    durationFrames: 24,
    backdrop: { mood: "shockLightning" },
    wipeIn: { mode: "panelTear", durationFrames: 5, color: JP_PALETTE.indigoDeep, accentColor: JP_PALETTE.vermilionCoral },
    customNode: <HeroOrAnatomyPlate variant="shock" />,
  },
];

const CALLOUTS: EpisodeCalloutSpec[] = [
  {
    startFrame: 52,
    durationFrames: 20,
    label: "99 g/mol GAS",
    x: 20,
    y: 196,
    targetX: 128,
    targetY: 256,
    accentColor: JP_PALETTE.matchaMint,
    fontSize: 9,
  },
  {
    startFrame: 52,
    durationFrames: 20,
    label: "305 MASS OIL",
    x: 20,
    y: 326,
    targetX: 128,
    targetY: 288,
    accentColor: JP_PALETTE.peachPop,
    fontSize: 9,
  },
];

const MANGA_SFX: EpisodeMangaSfxSpec[] = [
  // Intentionally placed near face & left/right edges so v4.3 clampAndAvoidBoxes nudges them cleanly!
  { startFrame: 0, durationFrames: 24, text: "ドン!!", x: 110, y: 224, size: "md", color: JP_PALETTE.vermilionCoral, rimColor: JP_PALETTE.flashWhite, stepX: 18, stepY: 12, jitter: 1, excludeBoxes: FACE_HOOK },
  { startFrame: 29, durationFrames: 19, text: "キラッ", x: 2, y: 230, size: "md", color: JP_PALETTE.festivalGold, rimColor: JP_PALETTE.ink, stepX: 18, stepY: 10, jitter: 0, excludeBoxes: FACE_REACT },
  { startFrame: 77, durationFrames: 19, text: "ガーン", x: 120, y: 215, size: "md", color: JP_PALETTE.festivalGold, rimColor: JP_PALETTE.vermilionCoral, stepX: 18, stepY: 12, jitter: 1, excludeBoxes: FACE_SHOCK },
];

const CAPTIONS: EpisodeCaptionSpec[] = [
  {
    startFrame: 0,
    durationFrames: 24,
    polarity: "brightBg",
    captionStyle: "cleanOutline",
    skipPopOnFrame0: true,
    y: 74,
    baseSize: 12,
    lines: [[{ text: "CLEAN " }, { text: "OUTLINE!", color: JP_PALETTE.festivalGold }]],
  },
  {
    startFrame: 24,
    durationFrames: 24,
    polarity: "brightBg",
    captionStyle: "ribbonSlant",
    accentColor: JP_PALETTE.sakuraPink,
    y: 74,
    baseSize: 13,
    lines: [[{ text: "SLANT " }, { text: "RIBBON", color: "#7A1241" }]],
  },
  {
    startFrame: 48,
    durationFrames: 24,
    polarity: "darkBg",
    captionStyle: "stampBar",
    accentColor: JP_PALETTE.electricCyan,
    y: 74,
    baseSize: 12,
    lines: [[{ text: "SIDE " }, { text: "99 g/mol", color: JP_PALETTE.matchaMint }]],
  },
  {
    startFrame: 72,
    durationFrames: 24,
    polarity: "brightBg",
    captionStyle: "spikyShout",
    accentColor: JP_PALETTE.festivalGold,
    y: 78,
    baseSize: 13,
    lines: [[{ text: "SPIKY " }, { text: "SHOUT!", color: "#C81E4C" }]],
  },
];

/**
 * 4.0s (96f @ 24fps, 270x480 -> 4x 1080x1920) v4.3 Sharp Anime Post-Mortem smoke test.
 * ZERO Flow credits — demonstrates mangaDiagonalSlash, speedLineSweep, panelTear wipes,
 * 4 distinct caption styles (cleanOutline, ribbonSlant, stampBar, spikyShout),
 * face_bbox-clamped MangaSfxStamp, unit-labeled PixelPillCallout, and side-profile anatomy.
 */
export const V43AnimeSmokeTest: React.FC = () => (
  <PixelEpisodeShell shots={SHOTS} captions={CAPTIONS} mangaSfx={MANGA_SFX} callouts={CALLOUTS} />
);

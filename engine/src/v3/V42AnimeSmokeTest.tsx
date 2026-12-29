import React, { useEffect, useRef } from "react";
import { useCurrentFrame } from "remotion";
import { JP_PALETTE } from "./jpPalette";
import { EpisodeCaptionSpec, EpisodeMangaSfxSpec, EpisodeShotSpec, PixelEpisodeShell } from "./PixelEpisodeShell";

/**
 * Pure Canvas 2D stylized Jay-inspired silhouette / glowing muscle-cell plate (0 Flow credits).
 * Demonstrates dynamic framing alongside v4.2 AnimeBackdrop2D, AnimeCamera2D, MangaSfxStamp & polarity captions.
 */
const AnimeHeroSilhouette: React.FC<{ variant: "hype" | "bliss" | "rush" | "shock" }> = ({ variant }) => {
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
    const cx = 135;
    const cy = 278 + bob;

    // Stylized 16-bit dark-brown anime hero silhouette bust + glowing ATP/energy emblem (Jay_Anime colors!)
    // Head base
    for (let dy = -38; dy <= 38; dy += 2) {
      for (let dx = -30; dx <= 30; dx += 2) {
        const d = (dx * dx) / (30 * 30) + (dy * dy) / (38 * 38);
        if (d <= 1.0) {
          const isRim = d > 0.85;
          ctx.fillStyle = isRim ? JP_PALETTE.ink : dy < -18 ? JP_PALETTE.jayShadow : dy < 8 ? JP_PALETTE.jayMid : JP_PALETTE.jayHighlight;
          ctx.fillRect(cx + dx, cy - 28 + dy, 2, 2);
        }
      }
    }
    // Crisp dark cornrow hairline ridges
    ctx.fillStyle = JP_PALETTE.ink;
    for (let i = -20; i <= 20; i += 8) {
      ctx.fillRect(cx + i - 2, cy - 66, 4, 24);
    }
    // Shoulders & hoodie block
    ctx.fillStyle = JP_PALETTE.ink;
    ctx.fillRect(cx - 56, cy + 16, 112, 92);
    ctx.fillStyle = variant === "shock" ? "#231B45" : "#2D3359";
    ctx.fillRect(cx - 52, cy + 20, 104, 86);
    // Silver chain pixels
    ctx.fillStyle = JP_PALETTE.crispWhite;
    ctx.fillRect(cx - 22, cy + 18, 44, 2);
    ctx.fillRect(cx - 18, cy + 22, 36, 2);
    ctx.fillRect(cx - 4, cy + 26, 8, 6);

    // Expressive cute-anime eyes + blush hatches (identity lock: warm dark-brown skin!)
    if (variant === "bliss") {
      // Happy crescent eyes + rosy blush hatches
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(cx - 20, cy - 28, 12, 4);
      ctx.fillRect(cx - 18, cy - 32, 8, 4);
      ctx.fillRect(cx + 8, cy - 28, 12, 4);
      ctx.fillRect(cx + 10, cy - 32, 8, 4);
      ctx.fillStyle = JP_PALETTE.sakuraPink;
      for (let i = 0; i < 3; i++) {
        ctx.fillRect(cx - 24 + i * 4, cy - 16, 2, 6);
        ctx.fillRect(cx + 14 + i * 4, cy - 16, 2, 6);
      }
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(cx - 6, cy - 12, 12, 6);
    } else if (variant === "shock") {
      // Huge shimmering teary anime shock eyes + open gasp mouth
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
    } else {
      // Fierce/hype multi-dot cel eyes
      for (const ex of [-14, 14]) {
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(cx + ex - 8, cy - 36, 16, 14);
        ctx.fillStyle = JP_PALETTE.flashWhite;
        ctx.fillRect(cx + ex - 6, cy - 34, 12, 10);
        ctx.fillStyle = variant === "rush" ? JP_PALETTE.festivalGold : JP_PALETTE.ink;
        ctx.fillRect(cx + ex - 2, cy - 32, 6, 8);
        ctx.fillStyle = JP_PALETTE.flashWhite;
        ctx.fillRect(cx + ex - 4, cy - 34, 4, 4);
      }
      // Confident anime grin
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(cx - 10, cy - 12, 20, 6);
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(cx - 10, cy - 14, 20, 2);
      ctx.fillRect(cx - 10, cy - 6, 20, 2);
    }

    // Glowing creatine/ATP crystal floating by chest on rush beat
    if (variant === "rush") {
      const py = cy + 54 + (frame % 6 < 3 ? 0 : -3);
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(cx - 16, py - 16, 32, 32);
      ctx.fillStyle = JP_PALETTE.festivalGold;
      ctx.fillRect(cx - 12, py - 12, 24, 24);
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(cx - 6, py - 6, 12, 12);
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

const SHOTS: EpisodeShotSpec[] = [
  {
    id: "v42_s1_sunburst",
    startFrame: 0,
    durationFrames: 24,
    backdrop: { mood: "sunburstPop" },
    camera: { preset: "offCenterL" },
    impact: { triggerFrame: 0, variant: "vermilionGold", decayFrames: 6, captionScrim: false },
    customNode: <AnimeHeroSilhouette variant="hype" />,
  },
  {
    id: "v42_s2_shoujo",
    startFrame: 24,
    durationFrames: 24,
    backdrop: { mood: "shoujoSparkle" },
    camera: { preset: "offCenterR" },
    wipeIn: { mode: "petalBurst", durationFrames: 5, accentColor: JP_PALETTE.sakuraPink },
    customNode: <AnimeHeroSilhouette variant="bliss" />,
  },
  {
    id: "v42_s3_speed",
    startFrame: 48,
    durationFrames: 24,
    backdrop: { mood: "speedStripes" },
    camera: { preset: "panLR" },
    wipeIn: { mode: "whipRibbon", durationFrames: 4, color: JP_PALETTE.indigoDeep, accentColor: JP_PALETTE.electricCyan },
    customNode: <AnimeHeroSilhouette variant="rush" />,
  },
  {
    id: "v42_s4_shock",
    startFrame: 72,
    durationFrames: 24,
    backdrop: { mood: "shockLightning" },
    camera: { preset: "zoomPunch", punchAt: 0, shakePx: 3 },
    wipeIn: { mode: "shutterFlash", durationFrames: 2, accentColor: JP_PALETTE.electricCyan },
    customNode: <AnimeHeroSilhouette variant="shock" />,
  },
];

const MANGA_SFX: EpisodeMangaSfxSpec[] = [
  { startFrame: 0, durationFrames: 24, text: "ドン!!", x: 112, y: 162, size: "lg", color: JP_PALETTE.vermilionCoral, rimColor: JP_PALETTE.flashWhite, stepX: 25, stepY: 14, jitter: 2 },
  { startFrame: 26, durationFrames: 22, text: "キラッ", x: 18, y: 192, size: "lg", color: JP_PALETTE.festivalGold, rimColor: JP_PALETTE.flashWhite, stepX: 22, stepY: 12, jitter: 0 },
  { startFrame: 50, durationFrames: 22, text: "シュッ!", x: 138, y: 164, size: "md", color: JP_PALETTE.electricCyan, rimColor: JP_PALETTE.ink, stepX: 20, stepY: -10, jitter: 1 },
  { startFrame: 72, durationFrames: 24, text: "ガーン", x: 18, y: 162, size: "lg", color: JP_PALETTE.festivalGold, rimColor: JP_PALETTE.vermilionCoral, stepX: 24, stepY: 12, jitter: 2 },
];

const CAPTIONS: EpisodeCaptionSpec[] = [
  {
    startFrame: 0,
    durationFrames: 24,
    polarity: "brightBg",
    skipPopOnFrame0: true,
    y: 74,
    baseSize: 13,
    lines: [[{ text: "TRUE ANIME " }, { text: "V4.2", color: "#C81E4C" }]],
  },
  {
    startFrame: 24,
    durationFrames: 24,
    polarity: "brightBg",
    y: 74,
    baseSize: 13,
    emote: "pixel_sparkle_star",
    emotePos: [18, 114],
    lines: [[{ text: "BRIGHT " }, { text: "MOOD FLIP", color: "#A11457" }]],
  },
  {
    startFrame: 48,
    durationFrames: 24,
    polarity: "brightBg",
    y: 74,
    baseSize: 13,
    lines: [[{ text: "CAMERA " }, { text: "PAN + PUNCH", color: "#005E80" }]],
  },
  {
    startFrame: 72,
    durationFrames: 24,
    polarity: "darkBg",
    scrim: true,
    y: 74,
    baseSize: 13,
    emote: "pixel_exclamation_double",
    emotePos: [198, 114],
    lines: [[{ text: "GIANT " }, { text: "SFX SLAM!", color: JP_PALETTE.festivalGold }]],
  },
];

/**
 * 4.0s (96f @ 24fps, 270x480 -> 4x 1080x1920) v4.2 True Anime Edition visual smoke test.
 * ZERO Flow credits, ZERO gitignored assets — verifies dynamic backdrops, camera framing,
 * adaptive polarity captions (>=4.5:1 on both bright & dark), and giant stepped Katakana SFX.
 */
export const V42AnimeSmokeTest: React.FC = () => (
  <PixelEpisodeShell shots={SHOTS} captions={CAPTIONS} mangaSfx={MANGA_SFX} />
);

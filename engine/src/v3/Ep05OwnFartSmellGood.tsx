import React, { useEffect, useRef, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { AmbientBioParticles2D } from "./AmbientBioParticles2D";
import { JP_PALETTE, SAFE_ZONES } from "./jpPalette";
import { PixelPillCallout } from "./PixelPillCallout";

// Exact 15.000s (360 frames @ 24fps, native 270x480 -> 4x 1080x1920)
// Pixel-Cinema Hybrid v4.1 — Cute-Anime Jay + Vibrant JP Palette (Canvas 2D only, zero WebGL, zero fractional transforms)
export const EP05_SHOT_PLAN = {
  s1Frames: 67, // 0.00 - 2.79s (Flow #1 Jay sneaky toot -> cute shoujo-anime bliss)
  s2Frames: 77, // 2.79 - 6.00s (Flow #2 99% odorless vs <1% sulfur cutaway)
  s3Frames: 82, // 6.00 - 9.42s (Flow #3 Brain olfactory habituation safe filter)
  s4Frames: 98, // 9.42 - 13.50s (Flow #4 Friend stink ribbon -> anime shock + pixel ghost)
  s5Frames: 36, // 13.50 - 15.00s (6f Bayer cross-dither match cut -> ep05_shot1_frame0.png)
} as const;

const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

const CREAM_WHITE = "#FFF9E6";
const NEON_LIME = "#A8FF60";

let ep05FontPromise: Promise<void> | null = null;
const ensureSilkscreen = (): Promise<void> => {
  if (typeof document === "undefined") return Promise.resolve();
  if (!ep05FontPromise) {
    const face = new FontFace(
      "Silkscreen",
      `url(${staticFile("fonts/Silkscreen-Bold.ttf")}) format("truetype")`,
      { weight: "700", style: "normal" }
    );
    ep05FontPromise = face.load().then((loaded) => {
      document.fonts.add(loaded);
    });
  }
  return ep05FontPromise;
};

type EmoteId =
  | "pixel_sweat_drop"
  | "pixel_sparkle_star"
  | "pixel_lightning_mini"
  | "pixel_cute_heart_soft"
  | "pixel_music_note_sparkle"
  | "pixel_exclamation_double"
  | "pixel_anger_vein";

const EMOTE_GRIDS: Record<EmoteId, { rows: string[]; palette: Record<string, string> }> = {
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
};

const PixelEmote: React.FC<{ id: EmoteId; x: number; y: number; px?: number }> = ({ id, x, y, px = 2 }) => {
  const f = useCurrentFrame();
  const spec = EMOTE_GRIDS[id];
  const bob = f % 10 < 5 ? 0 : -1;
  const cx = Math.round(Math.max(SAFE_ZONES.captionXMin, Math.min(SAFE_ZONES.captionXMax - 20, x)));
  const cy = Math.round(Math.max(SAFE_ZONES.captionYMin, Math.min(SAFE_ZONES.captionYMax - 18, y + bob)));
  return (
    <div style={{ position: "absolute", left: cx, top: cy, pointerEvents: "none", zIndex: 28 }}>
      {spec.rows.map((row, ry) =>
        row.split("").map((ch, rx) => {
          if (!spec.palette[ch]) return null;
          return (
            <div
              key={`o-${ry}-${rx}`}
              style={{
                position: "absolute",
                left: rx * px - 1,
                top: ry * px - 1,
                width: px + 2,
                height: px + 2,
                backgroundColor: JP_PALETTE.indigoDeep,
              }}
            />
          );
        })
      )}
      {spec.rows.map((row, ry) =>
        row.split("").map((ch, rx) => {
          const col = spec.palette[ch];
          if (!col) return null;
          return (
            <div
              key={`c-${ry}-${rx}`}
              style={{
                position: "absolute",
                left: rx * px,
                top: ry * px,
                width: px,
                height: px,
                backgroundColor: col,
              }}
            />
          );
        })
      )}
    </div>
  );
};

interface CaptionSegment {
  text: string;
  color?: string;
}

/** Anime 3-frame squash-stretch pop-in caption (integer fontSize + Y bounce; Frame 0 stays full baseSize). */
const AnimeCaption: React.FC<{
  lines: CaptionSegment[][];
  y?: number;
  baseSize?: number;
  skipPopOnFrame0?: boolean;
  emote?: EmoteId;
  emotePos?: [number, number];
  sfxStamp?: string;
  sfxColor?: string;
  sfxPos?: [number, number];
  sfxOpacity?: number;
}> = ({
  lines,
  y = 74,
  baseSize = 13,
  skipPopOnFrame0 = false,
  emote,
  emotePos,
  sfxStamp,
  sfxColor = JP_PALETTE.festivalGold,
  sfxPos,
  sfxOpacity = 0.9,
}) => {
  const f = useCurrentFrame();
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    const h = delayRender("Load Silkscreen-Bold for Ep05");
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

  const fs =
    skipPopOnFrame0 && f === 0
      ? baseSize
      : f === 0
        ? Math.max(10, Math.round(baseSize * 0.8))
        : f === 1
          ? Math.round(baseSize * 1.15)
          : baseSize;
  const dy = skipPopOnFrame0 && f === 0 ? 0 : f === 0 ? 3 : f === 1 ? -2 : 0;
  const clampedY = Math.round(Math.max(SAFE_ZONES.captionYMin, Math.min(118, y + dy)));
  const offsets: Array<[number, number]> = [
    [-1, 0],
    [1, 0],
    [0, -1],
    [0, 1],
    [-1, -1],
    [1, -1],
    [-1, 1],
    [1, 1],
    [1, 2],
  ];

  const renderLines = (forceInk: boolean) => (
    <div
      style={{
        textAlign: "center",
        fontFamily: "'Silkscreen', monospace",
        fontWeight: 700,
        fontSize: fs,
        lineHeight: 1.24,
        letterSpacing: 0,
      }}
    >
      {lines.map((segs, li) => (
        <div key={li} style={{ whiteSpace: "nowrap" }}>
          {segs.map((seg, si) => (
            <span key={si} style={{ color: forceInk ? JP_PALETTE.ink : seg.color ?? JP_PALETTE.crispWhite }}>
              {seg.text}
            </span>
          ))}
        </div>
      ))}
    </div>
  );

  const clampedSfxX = sfxPos ? Math.round(Math.max(SAFE_ZONES.captionXMin, Math.min(182, sfxPos[0]))) : 18;
  const clampedSfxY = sfxPos
    ? Math.round(Math.max(SAFE_ZONES.captionYMin, Math.min(SAFE_ZONES.captionYMax - 12, sfxPos[1] + (f % 8 < 4 ? 0 : -1))))
    : 102;

  return (
    <>
      <div style={{ position: "absolute", left: 14, top: clampedY, width: 214, pointerEvents: "none", zIndex: 26 }}>
        {offsets.map(([ox, oy], idx) => (
          <div key={idx} aria-hidden="true" style={{ position: "absolute", left: ox, top: oy, width: "100%" }}>
            {renderLines(true)}
          </div>
        ))}
        <div style={{ position: "relative", width: "100%" }}>{renderLines(false)}</div>
      </div>
      {emote && emotePos && <PixelEmote id={emote} x={emotePos[0]} y={emotePos[1]} px={2} />}
      {sfxStamp && sfxPos && (
        <div
          style={{
            position: "absolute",
            left: clampedSfxX,
            top: clampedSfxY,
            fontFamily: "'Noto Sans CJK JP', 'Meiryo', 'Yu Gothic', 'MS Gothic', sans-serif",
            fontWeight: 900,
            fontSize: 10,
            lineHeight: 1,
            color: sfxColor,
            opacity: sfxOpacity,
            textShadow: `-1px 0 ${JP_PALETTE.indigoDeep}, 1px 0 ${JP_PALETTE.indigoDeep}, 0 -1px ${JP_PALETTE.indigoDeep}, 0 1px ${JP_PALETTE.indigoDeep}, 1px 1px ${JP_PALETTE.ink}`,
            pointerEvents: "none",
            zIndex: 27,
            whiteSpace: "nowrap",
          }}
        >
          {sfxStamp}
        </div>
      )}
    </>
  );
};

/** Frame-accurate native 270x480 sequence player with optional integer punch-in crop and settle/impact offset. */
const FlowSeq: React.FC<{
  folder: string;
  count: number;
  punchFromFrame?: number;
  settleYFrames?: number[];
  impactTriggerFrame?: number;
}> = ({ folder, count, punchFromFrame, settleYFrames, impactTriggerFrame }) => {
  const f = useCurrentFrame();
  const idx = Math.min(count, Math.max(1, f + 1));

  // Optional damped 3px -> 1px shake + integer crop punch-in bounce on impact cut (zero CSS scale)
  let w = 270;
  let h = 480;
  let left = 0;
  let top = 0;

  if (punchFromFrame !== undefined && f >= punchFromFrame) {
    w = 292;
    h = 518;
    left = -11;
    top = -22;
  }

  if (settleYFrames && f < settleYFrames.length) {
    top += settleYFrames[f];
  }

  if (impactTriggerFrame !== undefined) {
    const dt = f - impactTriggerFrame;
    // dcbb197 preset: 3f damped integer shake (3px -> 1px) + +12px -> 0px punch-in crop bounce
    const shakeSeq: Array<[number, number, number]> = [
      [-3, 2, 12],
      [2, -1, 6],
      [-1, 0, 2],
    ];
    if (dt >= 0 && dt < shakeSeq.length) {
      const [sx, sy, grow] = shakeSeq[dt];
      const gw = grow * 2;
      const gh = Math.round((grow * 2 * 480) / 270);
      w = 270 + gw;
      h = 480 + gh;
      left = -Math.round(gw / 2) + sx;
      top = -Math.round(gh / 2) + sy;
    }
  }

  return (
    <Img
      src={staticFile(`ep05/${folder}/f_${String(idx).padStart(3, "0")}.png`)}
      style={{ position: "absolute", left, top, width: w, height: h, imageRendering: "pixelated" }}
    />
  );
};

/**
 * Transition 1 (5 frames across Shot 1B -> Shot 2 cut, f65..f69):
 * Explosive sakura-petal & white-gold burst whip-cut (zero dark void frame).
 */
const SakuraBurstWhipCut: React.FC = () => {
  const frame = useCurrentFrame(); // 0..4 (cut happens at frame 2)
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    const cx = 135;
    const cy = 240;
    // Peak white-gold/sakura flash right on the cut frame (frame 2) — zero empty dark void
    const veilAlpha = [0.22, 0.56, 0.88, 0.48, 0.16][frame] ?? 0;
    if (veilAlpha > 0) {
      ctx.fillStyle = frame === 2 ? CREAM_WHITE : frame < 2 ? JP_PALETTE.sakuraPink : JP_PALETTE.festivalGold;
      ctx.globalAlpha = veilAlpha;
      ctx.fillRect(0, 0, width, height);
    }

    // Crisp upward/outward whipping sakura petals & white-gold 4-point sparkles
    ctx.globalAlpha = 1;
    const total = 44;
    for (let i = 0; i < total; i++) {
      const seed = (i * 73 + 19) % 997;
      const ang = ((seed % 360) * Math.PI) / 180;
      const baseR = 14 + (seed % 70);
      const speed = 38 + (i % 5) * 18;
      // Whip inward-upward before cut, burst outward after cut
      const r = frame <= 2 ? baseR + frame * speed * 0.55 : baseR + frame * speed * 0.92;
      const px = Math.round(cx + Math.cos(ang) * r);
      const py = Math.round(cy + Math.sin(ang) * r * 1.35 - frame * 26);
      if (px < -10 || px > width + 10 || py < -10 || py > height + 10) continue;

      if (i % 3 === 0) {
        // White-gold 4-point pixel sparkle
        const sz = frame === 2 ? 4 : 3;
        ctx.fillStyle = JP_PALETTE.festivalGold;
        ctx.fillRect(px - sz, py, sz * 2 + 1, 2);
        ctx.fillRect(px, py - sz, 2, sz * 2 + 1);
        ctx.fillStyle = CREAM_WHITE;
        ctx.fillRect(px, py, 2, 2);
      } else {
        // Crisp sakura pixel petal (diagonal 4x3 block)
        ctx.fillStyle = i % 2 === 0 ? JP_PALETTE.sakuraPink : "#FFB7DA";
        ctx.fillRect(px, py, 5, 3);
        ctx.fillRect(px + 2, py - 2, 4, 3);
        ctx.fillStyle = CREAM_WHITE;
        ctx.fillRect(px + 1, py, 2, 1);
      }
    }

    // Crisp diagonal gold-white whip streaks on peak frames 1..3
    if (frame >= 1 && frame <= 3) {
      ctx.fillStyle = CREAM_WHITE;
      ctx.globalAlpha = frame === 2 ? 0.92 : 0.55;
      for (let s = 0; s < 14; s++) {
        const sx = ((s * 29 + frame * 17) % (width + 40)) - 20;
        const sy = ((s * 53 + frame * 31) % height);
        for (let k = 0; k < 22; k += 2) {
          ctx.fillRect(Math.round(sx + k), Math.round(sy - k * 1.8), 2, 3);
        }
      }
    }
    ctx.globalAlpha = 1;
  }, [frame, width, height]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      style={{ position: "absolute", left: 0, top: 0, width, height, pointerEvents: "none", imageRendering: "pixelated", zIndex: 20 }}
    />
  );
};

/**
 * Transition 2 (2 frames at Shot 2 -> Shot 3 cut, f144..f145):
 * Crisp anime shutter cut: pure cream-white/gold flash + vertical speed-lines (NO black horizontal bars).
 */
const AnimeShutterCut: React.FC = () => {
  const frame = useCurrentFrame(); // 0..1
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // Pure cream-white / warm gold anime shutter flash
    ctx.fillStyle = frame === 0 ? CREAM_WHITE : JP_PALETTE.festivalGold;
    ctx.globalAlpha = frame === 0 ? 0.82 : 0.34;
    ctx.fillRect(0, 0, width, height);

    // Crisp vertical anime speed-lines
    ctx.globalAlpha = frame === 0 ? 0.95 : 0.55;
    for (let i = 0; i < 28; i++) {
      const x = Math.round(((i * 19 + frame * 11) % (width - 4)) + 2);
      const y0 = (i * 47 + frame * 30) % 120;
      const len = 140 + (i % 5) * 60;
      ctx.fillStyle = i % 3 === 0 ? JP_PALETTE.festivalGold : i % 3 === 1 ? CREAM_WHITE : JP_PALETTE.electricCyan;
      ctx.fillRect(x, y0, i % 4 === 0 ? 2 : 1, Math.min(height - y0, len));
    }
    ctx.globalAlpha = 1;
  }, [frame, width, height]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      style={{ position: "absolute", left: 0, top: 0, width, height, pointerEvents: "none", imageRendering: "pixelated", zIndex: 20 }}
    />
  );
};

/**
 * Transition 3 (4 frames across Shot 3 -> Shot 4A cut, f224..f227):
 * Snappy right-to-left comic green stink-swipe whip leading the eye straight into Jay's smiling nose.
 */
const StinkWhipCut: React.FC = () => {
  const frame = useCurrentFrame(); // 0..3 (cut at frame 2)
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // Right-to-left sweep head position across 4 frames
    const headX = [210, 95, 18, -90][frame] ?? -90;
    const bandW = [110, 175, 150, 95][frame] ?? 95;

    // Stepped wavy pixel ribbons sweeping right-to-left (neon lime, matcha mint, coral core)
    for (let y = 0; y < height; y += 4) {
      const wave = Math.round(Math.sin(y * 0.055 + frame * 1.7) * 16 + Math.cos(y * 0.12) * 6);
      const x0 = Math.round(headX + wave);
      const w = bandW;

      ctx.fillStyle = JP_PALETTE.indigoDeep;
      ctx.fillRect(x0 - 3, y, w + 6, 4);

      ctx.fillStyle = JP_PALETTE.matchaMint;
      ctx.fillRect(x0, y, w, 4);

      ctx.fillStyle = NEON_LIME;
      ctx.fillRect(x0 + 10, y, Math.max(8, w - 24), 4);

      // Coral comic accent core stripe on center bands
      if ((y >> 2) % 3 === 0) {
        ctx.fillStyle = JP_PALETTE.vermilionCoral;
        ctx.fillRect(x0 + Math.round(w * 0.35), y, Math.max(6, Math.round(w * 0.24)), 4);
      }
    }

    // Crisp horizontal speed streaks trailing right-to-left toward Jay's nose (y~270)
    ctx.fillStyle = CREAM_WHITE;
    for (let i = 0; i < 16; i++) {
      const sy = 40 + i * 26 + ((frame * 7) % 12);
      const sx = Math.round(headX + ((i * 23) % 80) - 24);
      ctx.fillRect(sx, sy, 34 + (i % 3) * 16, 2);
    }
  }, [frame, width, height]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      style={{ position: "absolute", left: 0, top: 0, width, height, pointerEvents: "none", imageRendering: "pixelated", zIndex: 20 }}
    />
  );
};

/**
 * Transition 4 (Full-bleed authentic anime impact cut at Shot 4A -> Shot 4B, f254..f258):
 * 2f stark high-contrast indigo/cream manga impact frame with full-bleed radial speed-lines (NO y=145 clip seam!),
 * layered strictly BELOW AnimeCaption (zIndex 16 < zIndex 26).
 */
const FullBleedAnimeImpact: React.FC<{ triggerFrame: number; centerX?: number; centerY?: number }> = ({
  triggerFrame,
  centerX = 135,
  centerY = 250,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const dt = frame - triggerFrame;
  const decayFrames = 6;
  const active = dt >= 0 && dt < decayFrames;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (!active) return;

    const cx = Math.round(centerX);
    const cy = Math.round(centerY);

    // 2 frames of stark high-contrast indigo / cream-white manga impact flash (FULL-BLEED, zero horizontal seam)
    if (dt === 0) {
      ctx.fillStyle = CREAM_WHITE;
      ctx.globalAlpha = 0.78;
      ctx.fillRect(0, 0, width, height);
    } else if (dt === 1) {
      ctx.fillStyle = JP_PALETTE.indigoDeep;
      ctx.globalAlpha = 0.52;
      ctx.fillRect(0, 0, width, height);
    }

    // Full-bleed radial shūchūsen manga speed-lines centered on Jay's face
    const rayCount = 32;
    const progress = dt / Math.max(1, decayFrames - 1);
    const innerR = Math.round(54 + progress * 56);
    const outerR = Math.round(Math.hypot(width, height));

    ctx.globalAlpha = dt < 2 ? 0.96 : Math.max(0, 0.72 - progress * 0.72);
    for (let i = 0; i < rayCount; i++) {
      const ang = (i / rayCount) * Math.PI * 2 + ((i * 17 + dt * 5) % 9) * 0.025;
      const cos = Math.cos(ang);
      const sin = Math.sin(ang);
      const rStart = innerR + ((i * 19) % 24);
      ctx.fillStyle =
        dt === 0
          ? JP_PALETTE.indigoDeep
          : dt === 1
            ? i % 3 === 0
              ? JP_PALETTE.vermilionCoral
              : CREAM_WHITE
            : i % 2 === 0
              ? JP_PALETTE.festivalGold
              : JP_PALETTE.vermilionCoral;
      for (let r = rStart; r < outerR; r += 3) {
        const px = Math.round(cx + cos * r);
        const py = Math.round(cy + sin * r);
        if (px < 0 || px >= width || py < 0 || py >= height) continue;
        const thick = r > rStart + 44 ? 2 : 1;
        ctx.fillRect(px, py, thick, thick);
      }
    }

    // Crisp pixel shockwave ring expanding outward from Jay's face
    const ringR = Math.round(28 + dt * 24);
    ctx.fillStyle = dt === 0 ? JP_PALETTE.indigoDeep : JP_PALETTE.electricCyan;
    ctx.globalAlpha = Math.max(0, 0.9 - progress * 0.9);
    const steps = Math.max(40, ringR * 4);
    for (let s = 0; s < steps; s++) {
      const a = (s / steps) * Math.PI * 2;
      const rx = Math.round(cx + Math.cos(a) * ringR);
      const ry = Math.round(cy + Math.sin(a) * ringR);
      if (rx >= 0 && rx < width && ry >= 0 && ry < height) {
        ctx.fillRect(rx, ry, 2, 2);
      }
    }
    ctx.globalAlpha = 1;
  }, [active, dt, width, height, centerX, centerY]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      style={{ position: "absolute", left: 0, top: 0, width, height, pointerEvents: "none", imageRendering: "pixelated", zIndex: 16 }}
    />
  );
};

/**
 * Transition 5 (Shot 5, 13.50 - 15.00s, 36f):
 * Fast 6-frame Bayer 4x4 cross-dither MATCH CUT directly from panicked Jay to smiling Jay (ep05_shot1_frame0.png)
 * with ZERO black void frames, holding clean ep05_shot1_frame0.png into f359 so f000 loops seamlessly.
 */
const BayerCrossDitherMatchCut: React.FC<{ lastShot4Frame: number }> = ({ lastShot4Frame }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [fromImg, setFromImg] = useState<HTMLImageElement | null>(null);
  const ditherFrames = 6;

  useEffect(() => {
    if (typeof window === "undefined") return;
    const h = delayRender("Load Shot 4 last frame for Bayer cross-dither match cut");
    const img = new window.Image();
    img.crossOrigin = "anonymous";
    img.onload = () => {
      setFromImg(img);
      continueRender(h);
    };
    img.onerror = () => {
      continueRender(h);
    };
    img.src = staticFile(`ep05/shot4/f_${String(lastShot4Frame).padStart(3, "0")}.png`);
  }, [lastShot4Frame]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (!fromImg || frame >= ditherFrames) return;

    // Draw panicked Jay first, then punch out 2x2 Bayer blocks progressively to reveal smiling Jay underneath
    ctx.drawImage(fromImg, 0, 0, width, height);
    const progress = (frame + 1) / (ditherFrames + 1); // 1/7 .. 6/7
    const blk = 2;
    for (let y = 0; y < height; y += blk) {
      const bRow = BAYER4[(y >> 1) & 3];
      for (let x = 0; x < width; x += blk) {
        const threshold = (bRow[(x >> 1) & 3] + 0.5) / 16;
        if (progress >= threshold) {
          ctx.clearRect(x, y, blk, blk);
        }
      }
    }
  }, [frame, fromImg, width, height]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden", backgroundColor: JP_PALETTE.indigoDeep }}>
      <Img
        src={staticFile("ep05/ep05_shot1_frame0.png")}
        style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }}
      />
      {frame < ditherFrames && (
        <canvas
          ref={canvasRef}
          width={width}
          height={height}
          style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }}
        />
      )}
    </div>
  );
};

export const Ep05OwnFartSmellGood: React.FC = () => {
  const { s1Frames, s2Frames, s3Frames, s4Frames, s5Frames } = EP05_SHOT_PLAN;
  const s1Start = 0;
  const s2Start = s1Start + s1Frames; // 67
  const s3Start = s2Start + s2Frames; // 144
  const s4Start = s3Start + s3Frames; // 226
  const s5Start = s4Start + s4Frames; // 324

  return (
    <AbsoluteFill style={{ backgroundColor: JP_PALETTE.indigoDeep, overflow: "hidden", imageRendering: "pixelated" }}>
      {/* ==================== SHOT 1 (0.00 - 2.79s, 67f): Sneaky couch toot -> cute shoujo-anime bliss ==================== */}
      <Sequence from={s1Start} durationInFrames={s1Frames}>
        <FlowSeq folder="shot1" count={s1Frames} punchFromFrame={34} />
      </Sequence>
      <Sequence from={s1Start} durationInFrames={34}>
        <AnimeCaption
          lines={[[{ text: "WHY YOUR" }], [{ text: "OWN FARTS", color: JP_PALETTE.festivalGold }]]}
          y={74}
          baseSize={13}
          skipPopOnFrame0={true}
          emote="pixel_sweat_drop"
          emotePos={[18, 102]}
          sfxStamp="ぷっ"
          sfxColor={JP_PALETTE.sakuraPink}
          sfxPos={[180, 106]}
          sfxOpacity={0.85}
        />
      </Sequence>
      <Sequence from={s1Start + 34} durationInFrames={s1Frames - 34}>
        {/* Deepened borderless top-third indigo veil so "SMELL KINDA GOOD" clears >= 4.5:1 contrast over sakura petals */}
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            width: 270,
            height: 148,
            background:
              "linear-gradient(to bottom, rgba(18,16,43,0.82) 0%, rgba(18,16,43,0.74) 68%, rgba(18,16,43,0) 100%)",
            pointerEvents: "none",
            zIndex: 14,
          }}
        />
        <AnimeCaption
          lines={[[{ text: "SMELL" }], [{ text: "KINDA GOOD", color: JP_PALETTE.sakuraPink }]]}
          y={74}
          baseSize={13}
          emote="pixel_sparkle_star"
          emotePos={[18, 102]}
          sfxStamp="キラッ"
          sfxColor={JP_PALETTE.festivalGold}
          sfxPos={[174, 104]}
          sfxOpacity={0.95}
        />
      </Sequence>

      {/* ==================== SHOT 2 (2.79 - 6.00s, 77f): 99% odorless vs <1% sulfur ==================== */}
      <Sequence from={s2Start} durationInFrames={s2Frames}>
        <FlowSeq folder="shot2" count={s2Frames} />
        <AmbientBioParticles2D
          count={26}
          minY={152}
          maxY={466}
          colors={[JP_PALETTE.electricCyan, JP_PALETTE.softLilac, JP_PALETTE.festivalGold]}
          seed={502}
          opacity={0.34}
        />
      </Sequence>
      {/* Transition 1: 5f sakura-petal / white-gold burst whip-cut across f65..f69 (zero empty dark gap) */}
      <Sequence from={s2Start - 2} durationInFrames={5}>
        <SakuraBurstWhipCut />
      </Sequence>
      <Sequence from={s2Start + 6} durationInFrames={34}>
        <PixelPillCallout label="99% ODORLESS" x={20} y={206} targetX={162} targetY={232} accentColor={JP_PALETTE.electricCyan} />
      </Sequence>
      <Sequence from={s2Start + 40} durationInFrames={s2Frames - 40}>
        <PixelPillCallout label="<1% SULFUR" x={20} y={248} targetX={176} targetY={382} accentColor={JP_PALETTE.festivalGold} />
      </Sequence>
      {/* Delayed by 4f so SakuraBurstWhipCut clears cleanly before caption pops in */}
      <Sequence from={s2Start + 4} durationInFrames={34}>
        <AnimeCaption
          lines={[[{ text: "99% HAS" }], [{ text: "ZERO SMELL.", color: JP_PALETTE.electricCyan }]]}
          y={74}
          baseSize={13}
          emote="pixel_sparkle_star"
          emotePos={[18, 100]}
        />
      </Sequence>
      <Sequence from={s2Start + 38} durationInFrames={s2Frames - 38}>
        <AnimeCaption
          lines={[[{ text: "ONLY " }, { text: "1% IS", color: JP_PALETTE.festivalGold }], [{ text: "STINKY.", color: JP_PALETTE.festivalGold }]]}
          y={74}
          baseSize={13}
          emote="pixel_lightning_mini"
          emotePos={[18, 100]}
          sfxStamp="ビビッ"
          sfxColor={JP_PALETTE.electricCyan}
          sfxPos={[174, 104]}
          sfxOpacity={0.92}
        />
      </Sequence>

      {/* ==================== SHOT 3 (6.00 - 9.42s, 82f): Brain safe filter (habituation) ==================== */}
      <Sequence from={s3Start} durationInFrames={s3Frames}>
        <FlowSeq folder="shot3" count={s3Frames} settleYFrames={[2, -1]} />
        <AmbientBioParticles2D
          count={24}
          minY={152}
          maxY={466}
          colors={[JP_PALETTE.sakuraPink, JP_PALETTE.matchaMint, JP_PALETTE.electricCyan]}
          seed={503}
          opacity={0.32}
        />
      </Sequence>
      {/* Transition 2 (dcbb197): 1f #FFF9E6 flash + vertical speed-lines + 2f 2px vertical settle (zero horizontal bars) */}
      <Sequence from={s3Start} durationInFrames={1}>
        <AnimeShutterCut />
      </Sequence>
      {/* Extended all the way to cut frame s4Start (zero 0.2s blink-off gap) */}
      <Sequence from={s3Start + 6} durationInFrames={s3Frames - 6}>
        <PixelPillCallout label="SAFE FILTER" x={20} y={156} targetX={132} targetY={236} accentColor={JP_PALETTE.matchaMint} />
      </Sequence>
      <Sequence from={s3Start + 38} durationInFrames={s3Frames - 38}>
        <PixelPillCallout label="ALARM OFF" x={20} y={336} targetX={152} targetY={288} accentColor={JP_PALETTE.sakuraPink} />
      </Sequence>
      <Sequence from={s3Start + 2} durationInFrames={39}>
        <AnimeCaption
          lines={[[{ text: "YOUR BRAIN", color: JP_PALETTE.sakuraPink }], [{ text: "KNOWS" }]]}
          y={74}
          baseSize={12}
          emote="pixel_cute_heart_soft"
          emotePos={[18, 98]}
        />
      </Sequence>
      <Sequence from={s3Start + 41} durationInFrames={s3Frames - 41}>
        <AnimeCaption
          lines={[[{ text: "YOUR" }], [{ text: "OWN SCENT.", color: JP_PALETTE.matchaMint }]]}
          y={74}
          baseSize={12}
          emote="pixel_music_note_sparkle"
          emotePos={[18, 98]}
          sfxStamp="ふわ〜"
          sfxColor={JP_PALETTE.electricCyan}
          sfxPos={[174, 104]}
          sfxOpacity={0.9}
        />
      </Sequence>

      {/* ==================== SHOT 4 (9.42 - 13.50s, 98f): Friend stink wave -> full-bleed anime shock ==================== */}
      <Sequence from={s4Start} durationInFrames={s4Frames}>
        <FlowSeq folder="shot4" count={s4Frames} impactTriggerFrame={28} />
        {/* Transition 4: Full-bleed high-contrast indigo/cream manga impact cut (NO y=145 horizontal seam!) */}
        <FullBleedAnimeImpact triggerFrame={28} centerX={135} centerY={250} />
      </Sequence>
      {/* Transition 3: 4f right-to-left comic green stink-swipe whip across f224..f227 */}
      <Sequence from={s4Start - 2} durationInFrames={4}>
        <StinkWhipCut />
      </Sequence>
      <Sequence from={s4Start + 2} durationInFrames={26}>
        <AnimeCaption
          lines={[[{ text: "FRIEND'S", color: JP_PALETTE.matchaMint }], [{ text: "FART?" }]]}
          y={74}
          baseSize={13}
          emote="pixel_exclamation_double"
          emotePos={[18, 98]}
          sfxStamp="ドキッ"
          sfxColor={JP_PALETTE.electricCyan}
          sfxPos={[176, 102]}
          sfxOpacity={0.92}
        />
      </Sequence>
      {/* Caption strictly ON TOP (zIndex 26 > impact zIndex 16) with full 8-dir + drop ink outline */}
      <Sequence from={s4Start + 28} durationInFrames={s4Frames - 28}>
        <AnimeCaption
          lines={[[{ text: "INSTANT" }], [{ text: "DANGER ALARM!", color: JP_PALETTE.vermilionCoral }]]}
          y={104}
          baseSize={12}
          emote="pixel_anger_vein"
          emotePos={[18, 76]}
          sfxStamp="ガーン!!"
          sfxColor={JP_PALETTE.vermilionCoral}
          sfxPos={[168, 76]}
          sfxOpacity={0.98}
        />
      </Sequence>

      {/* ==================== SHOT 5 (13.50 - 15.00s, 36f): Fast 6f Bayer cross-dither match cut ==================== */}
      <Sequence from={s5Start} durationInFrames={s5Frames}>
        <BayerCrossDitherMatchCut lastShot4Frame={s4Frames} />
      </Sequence>
      {/* Pops cleanly after match cut finishes (f328) and clears well before f359 for seamless f000 loop */}
      <Sequence from={s5Start + 4} durationInFrames={22}>
        <AnimeCaption
          lines={[[{ text: "SAME GAS." }], [{ text: "DIFFERENT BRAIN.", color: JP_PALETTE.electricCyan }]]}
          y={74}
          baseSize={12}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

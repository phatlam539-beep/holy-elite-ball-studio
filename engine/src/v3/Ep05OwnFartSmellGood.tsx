import React, { useEffect, useRef, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { AmbientBioParticles2D } from "./AmbientBioParticles2D";
import { AnimeTransitionWipe } from "./AnimeTransitionWipe";
import { JP_PALETTE, SAFE_ZONES } from "./jpPalette";
import { PixelImpactFrame } from "./PixelImpactFrame";
import { PixelPillCallout } from "./PixelPillCallout";

// Exact 15.000s (360 frames @ 24fps, native 270x480 -> 4x 1080x1920)
// Pixel-Cinema Hybrid v4.1 — Cute-Anime Jay + Vibrant JP Palette (Canvas 2D only, zero WebGL, zero fractional transforms)
// Swap these counts if delivered Flow clips trim differently (keep total = 360f).
export const EP05_SHOT_PLAN = {
  s1Frames: 67, // 0.00 - 2.80s (Flow #1 Jay sneaky toot -> cute shoujo-anime bliss)
  s2Frames: 77, // 2.80 - 6.00s (Flow #2 99% odorless vs <1% sulfur cutaway)
  s3Frames: 82, // 6.00 - 9.40s (Flow #3 Brain olfactory habituation safe filter)
  s4Frames: 98, // 9.40 - 13.50s (Flow #4 Friend stink ribbon -> anime shock + pixel ghost)
  s5Frames: 36, // 13.50 - 15.00s (Seamless Bayer 4x4 iris loop -> ep05_shot1_frame0.png)
} as const;

const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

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
    <div style={{ position: "absolute", left: cx, top: cy, pointerEvents: "none", zIndex: 24 }}>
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
  y = 72,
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
  // Strictly inside IG safe zone (x: 18..224, y: 65..145)
  const clampedY = Math.round(Math.max(SAFE_ZONES.captionYMin, Math.min(118, y + dy)));
  const offsets: Array<[number, number]> = [
    [-1, 0],
    [1, 0],
    [0, -1],
    [0, 1],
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
      <div style={{ position: "absolute", left: 14, top: clampedY, width: 214, pointerEvents: "none", zIndex: 22 }}>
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
            zIndex: 23,
            whiteSpace: "nowrap",
          }}
        >
          {sfxStamp}
        </div>
      )}
    </>
  );
};

/** Frame-accurate native 270x480 sequence player with optional integer anime punch-in crop. */
const FlowSeq: React.FC<{ folder: string; count: number; punchFromFrame?: number }> = ({ folder, count, punchFromFrame }) => {
  const f = useCurrentFrame();
  const idx = Math.min(count, Math.max(1, f + 1));
  const punched = punchFromFrame !== undefined && f >= punchFromFrame;
  // Pure integer 1.08x punch-in centered on Jay's face (zero CSS transform)
  const w = punched ? 292 : 270;
  const h = punched ? 518 : 480;
  const left = punched ? -11 : 0;
  const top = punched ? -22 : 0;
  return (
    <Img
      src={staticFile(`ep05/${folder}/f_${String(idx).padStart(3, "0")}.png`)}
      style={{ position: "absolute", left, top, width: w, height: h, imageRendering: "pixelated" }}
    />
  );
};

/** Shot 5 (13.50 - 15.00s, 36f): Seamless Bayer 4x4 iris loop resolving cleanly into ep05_shot1_frame0.png. */
const BayerIrisLoop: React.FC<{ durationFrames: number; lastShot4Frame: number }> = ({ durationFrames, lastShot4Frame }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const showFrame0 = frame >= 12;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (frame >= 28) return;

    const cx = 135;
    const cy = 248;
    const blk = 2;
    const closing = frame < 12;
    const u = closing ? clamp01(frame / 11) : clamp01((frame - 12) / Math.max(1, durationFrames - 20));
    const r = closing ? (1 - u) * 280 : u * 310;
    const feather = closing ? 36 : 32;

    for (let y = 0; y < height; y += blk) {
      const bRow = BAYER4[(y >> 1) & 3];
      for (let x = 0; x < width; x += blk) {
        const d = Math.hypot(x - cx, (y - cy) * 0.88);
        const t = clamp01((d - r) / feather);
        if (t > bRow[(x >> 1) & 3] / 16) {
          ctx.fillStyle = JP_PALETTE.indigoDeep;
          ctx.fillRect(x, y, blk, blk);
        }
      }
    }
  }, [frame, width, height, durationFrames]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden", backgroundColor: JP_PALETTE.indigoDeep }}>
      <Img
        src={staticFile(showFrame0 ? "ep05/ep05_shot1_frame0.png" : `ep05/shot4/f_${String(lastShot4Frame).padStart(3, "0")}.png`)}
        style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }}
      />
      <canvas ref={canvasRef} width={width} height={height} style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }} />
    </div>
  );
};

export const Ep05OwnFartSmellGood: React.FC = () => {
  const { s1Frames, s2Frames, s3Frames, s4Frames, s5Frames } = EP05_SHOT_PLAN;
  const s1Start = 0;
  const s2Start = s1Start + s1Frames;
  const s3Start = s2Start + s2Frames;
  const s4Start = s3Start + s3Frames;
  const s5Start = s4Start + s4Frames;

  return (
    <AbsoluteFill style={{ backgroundColor: JP_PALETTE.indigoDeep, overflow: "hidden", imageRendering: "pixelated" }}>
      {/* ==================== SHOT 1 (0.00 - 2.80s, 67f): Sneaky couch toot -> cute shoujo-anime bliss ==================== */}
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
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            width: 270,
            height: 138,
            background:
              "linear-gradient(to bottom, rgba(18,16,43,0.58) 0%, rgba(18,16,43,0.50) 72%, rgba(18,16,43,0) 100%)",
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

      {/* ==================== SHOT 2 (2.80 - 6.00s, 77f): 99% odorless vs <1% sulfur ==================== */}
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
      <Sequence from={s2Start} durationInFrames={8}>
        <AnimeTransitionWipe mode="mangaDiagonal" durationFrames={8} color={JP_PALETTE.indigoDeep} accentColor={JP_PALETTE.sakuraPink} />
      </Sequence>
      <Sequence from={s2Start + 8} durationInFrames={32}>
        <PixelPillCallout label="99% ODORLESS" x={20} y={206} targetX={162} targetY={232} accentColor={JP_PALETTE.electricCyan} />
      </Sequence>
      <Sequence from={s2Start + 40} durationInFrames={34}>
        <PixelPillCallout label="<1% SULFUR" x={20} y={248} targetX={176} targetY={382} accentColor={JP_PALETTE.festivalGold} />
      </Sequence>
      <Sequence from={s2Start} durationInFrames={38}>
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

      {/* ==================== SHOT 3 (6.00 - 9.40s, 82f): Brain safe filter (habituation) ==================== */}
      <Sequence from={s3Start} durationInFrames={s3Frames}>
        <FlowSeq folder="shot3" count={s3Frames} />
        <AmbientBioParticles2D
          count={24}
          minY={152}
          maxY={466}
          colors={[JP_PALETTE.sakuraPink, JP_PALETTE.matchaMint, JP_PALETTE.electricCyan]}
          seed={503}
          opacity={0.32}
        />
      </Sequence>
      <Sequence from={s3Start} durationInFrames={4}>
        <AnimeTransitionWipe mode="shutterFlash" durationFrames={4} color={JP_PALETTE.indigoDeep} accentColor={JP_PALETTE.festivalGold} />
      </Sequence>
      <Sequence from={s3Start + 7} durationInFrames={70}>
        <PixelPillCallout label="SAFE FILTER" x={20} y={156} targetX={132} targetY={236} accentColor={JP_PALETTE.matchaMint} />
      </Sequence>
      <Sequence from={s3Start + 38} durationInFrames={39}>
        <PixelPillCallout label="ALARM OFF" x={20} y={336} targetX={152} targetY={288} accentColor={JP_PALETTE.sakuraPink} />
      </Sequence>
      <Sequence from={s3Start} durationInFrames={41}>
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

      {/* ==================== SHOT 4 (9.42 - 13.50s, 98f): Friend stink wave -> anime shock + pixel ghost ==================== */}
      <Sequence from={s4Start} durationInFrames={s4Frames}>
        <PixelImpactFrame
          triggerFrame={28}
          centerX={135}
          centerY={260}
          variant="vermilionGold"
          decayFrames={8}
          ceilingY={SAFE_ZONES.fxCeilingY}
          captionScrim={true}
        >
          <FlowSeq folder="shot4" count={s4Frames} />
        </PixelImpactFrame>
      </Sequence>
      <Sequence from={s4Start} durationInFrames={28}>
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

      {/* ==================== SHOT 5 (13.50 - 15.00s, 36f): Seamless Bayer iris loop ==================== */}
      <Sequence from={s5Start} durationInFrames={s5Frames}>
        <BayerIrisLoop durationFrames={s5Frames} lastShot4Frame={s4Frames} />
      </Sequence>
      <Sequence from={s5Start} durationInFrames={24}>
        <AnimeCaption
          lines={[[{ text: "SAME GAS." }], [{ text: "DIFFERENT BRAIN.", color: JP_PALETTE.electricCyan }]]}
          y={74}
          baseSize={12}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

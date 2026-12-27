import React, { useEffect, useRef, useState } from "react";
import { AbsoluteFill, continueRender, delayRender, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// Exact 15.000s (360 frames @ 24fps, native 270x480 -> 4x 1080x1920)
// Pixel-Cinema Hybrid v4.0 — Anime-Contrast Edition (ZERO WarpTunnelCanvas, ZERO HUD, ZERO fractional scale!)
const S1_F = 67; // 0.00 - 2.80s (Flow #1 Jay strain -> heaven)
const S2_F = 77; // 2.80 - 6.00s (Flow #2 Colon -> vagus switch lightning)
const S3_F = 82; // 6.00 - 9.40s (Flow #3 Brain bloom -> heart slows)
const S4_F = 98; // 9.40 - 13.50s (Flow #4 Jay bliss -> anime shock)
const S5_F = 36; // 13.50 - 15.00s (Seamless Bayer iris loop -> ep04v4_shot1_frame0.png)

const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

let fontPromise: Promise<void> | null = null;
const ensureSilkscreen = (): Promise<void> => {
  if (typeof document === "undefined") return Promise.resolve();
  if (!fontPromise) {
    const face = new FontFace(
      "Silkscreen",
      `url(${staticFile("fonts/Silkscreen-Bold.ttf")}) format("truetype")`,
      { weight: "700", style: "normal" }
    );
    fontPromise = face.load().then((loaded) => {
      document.fonts.add(loaded);
    });
  }
  return fontPromise;
};

/** Hand-drawn crisp 10x10..12x12 pixel anime emote matrices (rendered at integer px, zero blur) */
type EmoteId =
  | "pixel_anger_vein"
  | "pixel_sparkle_star"
  | "pixel_down_arrow_cute"
  | "pixel_lightning_mini"
  | "pixel_cute_heart_soft"
  | "pixel_music_note_sparkle"
  | "pixel_exclamation_double"
  | "pixel_sweat_drop";

const EMOTE_GRIDS: Record<EmoteId, { rows: string[]; palette: Record<string, string> }> = {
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
    palette: { R: "#FF4D4D", W: "#FFE4E6" },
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
    palette: { W: "#FFFDF2", Y: "#FFC857", C: "#48E5FF" },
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
    palette: { C: "#48E5FF", W: "#E8FBFF" },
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
    palette: { Y: "#FFC857", W: "#FFF9DB" },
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
    palette: { P: "#FF85C0", W: "#FFEAF4", C: "#48E5FF" },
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
    palette: { Y: "#FFC857", W: "#FFF9DB" },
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
    palette: { R: "#FF4D4D", W: "#FFE5E5" },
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
    palette: { C: "#48E5FF", W: "#F0FDFF", B: "#1B8EC2" },
  },
};

const PixelEmote: React.FC<{ id: EmoteId; x: number; y: number; px?: number }> = ({ id, x, y, px = 2 }) => {
  const f = useCurrentFrame();
  const spec = EMOTE_GRIDS[id];
  const bob = f % 10 < 5 ? 0 : -1;
  return (
    <div style={{ position: "absolute", left: Math.round(x), top: Math.round(y + bob), pointerEvents: "none", zIndex: 24 }}>
      {spec.rows.map((row, ry) =>
        row.split("").map((ch, rx) => {
          const col = spec.palette[ch];
          if (!col) return null;
          return (
            <React.Fragment key={`${ry}-${rx}`}>
              {/* Crisp #090C14 1px outline shadow behind pixel */}
              <div style={{ position: "absolute", left: rx * px - 1, top: ry * px - 1, width: px + 2, height: px + 2, backgroundColor: "#090C14" }} />
            </React.Fragment>
          );
        })
      )}
      {spec.rows.map((row, ry) =>
        row.split("").map((ch, rx) => {
          const col = spec.palette[ch];
          if (!col) return null;
          return (
            <div key={`c-${ry}-${rx}`} style={{ position: "absolute", left: rx * px, top: ry * px, width: px, height: px, backgroundColor: col }} />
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

/** Anime squash-stretch 3-frame pop-in caption (pure integer fontSize + Y bounce, zero fractional blur/scale!) */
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
}> = ({ lines, y = 72, baseSize = 13, skipPopOnFrame0 = false, emote, emotePos, sfxStamp, sfxColor = "#FFC857", sfxPos, sfxOpacity = 0.85 }) => {
  const f = useCurrentFrame();
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    const h = delayRender("Load Silkscreen-Bold");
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

  // Snappy 3-frame anime squash-stretch pop-in (0.80 -> 1.15 -> 1.0 integer font size step; Frame 0 hook stays full size!)
  const fs = skipPopOnFrame0 && f === 0
    ? baseSize
    : f === 0
      ? Math.max(10, Math.round(baseSize * 0.8))
      : f === 1
        ? Math.round(baseSize * 1.15)
        : baseSize;
  const dy = skipPopOnFrame0 && f === 0 ? 0 : f === 0 ? 3 : f === 1 ? -2 : 0;
  // Strictly inside IG Reels safe zone (y: 65..145, x: 14..228 -> width=214, left=14!)
  const clampedY = Math.round(Math.max(64, Math.min(118, y + dy)));
  const offsets: Array<[number, number]> = [
    [-1, 0],
    [1, 0],
    [0, -1],
    [0, 1],
    [1, 2],
  ];

  const renderLines = (forceInk: boolean) => (
    <div style={{ textAlign: "center", fontFamily: "'Silkscreen', monospace", fontWeight: 700, fontSize: fs, lineHeight: 1.24, letterSpacing: 0 }}>
      {lines.map((segs, li) => (
        <div key={li} style={{ whiteSpace: "nowrap" }}>
          {segs.map((seg, si) => (
            <span key={si} style={{ color: forceInk ? "#090C14" : seg.color ?? "#F8FAFC" }}>
              {seg.text}
            </span>
          ))}
        </div>
      ))}
    </div>
  );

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
            left: Math.round(sfxPos[0]),
            top: Math.round(sfxPos[1] + (f % 8 < 4 ? 0 : -1)),
            fontFamily: "'Meiryo', 'Yu Gothic', 'MS Gothic', sans-serif",
            fontWeight: 900,
            fontSize: 10,
            lineHeight: 1,
            color: sfxColor,
            opacity: sfxOpacity,
            textShadow: "-1px 0 #090C14, 1px 0 #090C14, 0 -1px #090C14, 0 1px #090C14, 1px 1px #090C14",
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

/** Small crisp inline organ callout + 1px pixel leader line (Shot 2 VAGUS NERVE, Shot 3 RELIEF WAVE / HEART SLOWS) */
const OrganCallout: React.FC<{
  text: string;
  color: string;
  lx: number;
  ly: number;
  tx: number;
  ty: number;
}> = ({ text, color, lx, ly, tx, ty }) => {
  const f = useCurrentFrame();
  if (f < 2) return null;
  const x0 = Math.round(lx);
  const y0 = Math.round(ly);
  const x1 = Math.round(tx);
  const y1 = Math.round(ty);
  // Anchor leader line strictly at the RIGHT edge of the label (so it NEVER cuts through the text!)
  const lineStartX = Math.round(x0 + text.length * 6.4 + 4);
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, pointerEvents: "none", zIndex: 18 }}>
      <svg width={270} height={480} style={{ position: "absolute", left: 0, top: 0 }}>
        <line x1={lineStartX} y1={y0 + 4} x2={x1} y2={y1} stroke="#090C14" strokeWidth={3} />
        <line x1={lineStartX} y1={y0 + 4} x2={x1} y2={y1} stroke={color} strokeWidth={1} />
        <rect x={x1 - 2} y={y1 - 2} width={4} height={4} fill="#090C14" />
        <rect x={x1 - 1} y={y1 - 1} width={2} height={2} fill={color} />
      </svg>
      <div
        style={{
          position: "absolute",
          left: x0,
          top: y0,
          fontFamily: "'Silkscreen', monospace",
          fontWeight: 700,
          fontSize: 8,
          lineHeight: 1,
          color,
          textShadow: "-1px 0 #090C14, 1px 0 #090C14, 0 -1px #090C14, 0 1px #090C14",
          whiteSpace: "nowrap",
        }}
      >
        {text}
      </div>
    </div>
  );
};

/** Frame-accurate 1:1 native 270x480 sequence player with optional integer anime punch-in */
const FlowSeq: React.FC<{ folder: string; count: number; punchFromFrame?: number }> = ({ folder, count, punchFromFrame }) => {
  const f = useCurrentFrame();
  const idx = Math.min(count, Math.max(1, f + 1));
  const punched = punchFromFrame !== undefined && f >= punchFromFrame;
  // Pure integer 1.08x anime punch-in crop centered on Jay's head/face (zero CSS scale!)
  const w = punched ? 292 : 270;
  const h = punched ? 518 : 480;
  const left = punched ? -11 : 0;
  const top = punched ? -22 : 0;
  return (
    <Img
      src={staticFile(`ep04v4/${folder}/f_${String(idx).padStart(3, "0")}.png`)}
      style={{ position: "absolute", left, top, width: w, height: h, imageRendering: "pixelated" }}
    />
  );
};

/** Shot 5 (13.50 - 15.00s, 36f): Seamless Bayer 4x4 Iris Loop resolving directly into ep04v4_shot1_frame0.png */
const BayerIrisLoop: React.FC<{ durationFrames: number }> = ({ durationFrames }) => {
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
    if (frame < 12) {
      const u = clamp01(frame / 11);
      const r = (1 - u) * 280;
      for (let y = 0; y < height; y += blk) {
        const bRow = BAYER4[(y >> 1) & 3];
        for (let x = 0; x < width; x += blk) {
          const d = Math.hypot(x - cx, (y - cy) * 0.88);
          const t = clamp01((d - r) / 36);
          if (t > bRow[(x >> 1) & 3] / 16) {
            ctx.fillStyle = "#090C14";
            ctx.fillRect(x, y, blk, blk);
          }
        }
      }
      return;
    }

    const u = clamp01((frame - 12) / Math.max(1, durationFrames - 20));
    const r = u * 310;
    for (let y = 0; y < height; y += blk) {
      const bRow = BAYER4[(y >> 1) & 3];
      for (let x = 0; x < width; x += blk) {
        const d = Math.hypot(x - cx, (y - cy) * 0.88);
        const t = clamp01((d - r) / 32);
        if (t > bRow[(x >> 1) & 3] / 16) {
          ctx.fillStyle = "#090C14";
          ctx.fillRect(x, y, blk, blk);
        }
      }
    }
  }, [frame, width, height, durationFrames]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden", backgroundColor: "#090C14" }}>
      <Img
        src={staticFile(showFrame0 ? "ep04v4/ep04v4_shot1_frame0.png" : "ep04v4/shot4/f_098.png")}
        style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }}
      />
      <canvas ref={canvasRef} width={width} height={height} style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }} />
    </div>
  );
};

export const Ep04PoophoriaAnime: React.FC = () => {
  const s1Start = 0;
  const s2Start = s1Start + S1_F;
  const s3Start = s2Start + S2_F;
  const s4Start = s3Start + S3_F;
  const s5Start = s4Start + S4_F;

  return (
    <AbsoluteFill style={{ backgroundColor: "#090C14", overflow: "hidden", imageRendering: "pixelated" }}>
      {/* ==================== SHOT 1 (0.00 - 2.80s, 67f): Jay strain -> PLOP -> Anime Heaven ==================== */}
      <Sequence from={s1Start} durationInFrames={S1_F}>
        <FlowSeq folder="shot1" count={S1_F} punchFromFrame={34} />
      </Sequence>
      <Sequence from={s1Start} durationInFrames={34}>
        <AnimeCaption
          lines={[[{ text: "WHY A " }, { text: "BIG POOP", color: "#FFC857" }]]}
          y={76}
          baseSize={13}
          skipPopOnFrame0={true}
          emote="pixel_anger_vein"
          emotePos={[18, 102]}
          sfxStamp="ゴゴゴ"
          sfxColor="#FF4D4D"
          sfxPos={[178, 106]}
          sfxOpacity={0.85}
        />
      </Sequence>
      <Sequence from={s1Start + 34} durationInFrames={S1_F - 34}>
        <AnimeCaption
          lines={[[{ text: "FEELS LIKE" }], [{ text: "HEAVEN", color: "#48E5FF" }]]}
          y={72}
          baseSize={13}
          emote="pixel_sparkle_star"
          emotePos={[20, 96]}
          sfxStamp="キラッ"
          sfxColor="#FFC857"
          sfxPos={[176, 102]}
          sfxOpacity={0.95}
        />
      </Sequence>

      {/* ==================== SHOT 2 (2.80 - 6.00s, 77f): Colon drops -> Vagus switch LIGHTNING ==================== */}
      <Sequence from={s2Start} durationInFrames={S2_F}>
        <FlowSeq folder="shot2" count={S2_F} />
      </Sequence>
      <Sequence from={s2Start + 10} durationInFrames={65}>
        <OrganCallout text="VAGUS NERVE" color="#FFC857" lx={16} ly={206} tx={184} ty={214} />
      </Sequence>
      <Sequence from={s2Start} durationInFrames={38}>
        <AnimeCaption
          lines={[[{ text: "YOUR GUT" }], [{ text: "PRESSES" }]]}
          y={76}
          baseSize={13}
          emote="pixel_down_arrow_cute"
          emotePos={[20, 104]}
        />
      </Sequence>
      <Sequence from={s2Start + 38} durationInFrames={S2_F - 38}>
        <AnimeCaption
          lines={[[{ text: "ONE " }, { text: "GIANT", color: "#FFC857" }], [{ text: "NERVE", color: "#FFC857" }]]}
          y={72}
          baseSize={13}
          emote="pixel_lightning_mini"
          emotePos={[22, 98]}
          sfxStamp="ビビッ"
          sfxColor="#48E5FF"
          sfxPos={[178, 102]}
          sfxOpacity={0.92}
        />
      </Sequence>

      {/* ==================== SHOT 3 (6.00 - 9.40s, 82f): Brain bloom -> Heart slows (2f gold flash!) ==================== */}
      <Sequence from={s3Start} durationInFrames={S3_F}>
        <FlowSeq folder="shot3" count={S3_F} />
      </Sequence>
      <Sequence from={s3Start} durationInFrames={2}>
        <AbsoluteFill style={{ backgroundColor: "#FFE885", opacity: 0.72, pointerEvents: "none", zIndex: 30 }} />
      </Sequence>
      <Sequence from={s3Start + 7} durationInFrames={70}>
        <OrganCallout text="RELIEF WAVE" color="#FF85C0" lx={16} ly={188} tx={116} ty={208} />
      </Sequence>
      <Sequence from={s3Start + 38} durationInFrames={39}>
        <OrganCallout text="HEART SLOWS" color="#48E5FF" lx={16} ly={346} tx={142} ty={386} />
      </Sequence>
      <Sequence from={s3Start} durationInFrames={38}>
        <AnimeCaption
          lines={[[{ text: "IT SIGNALS" }], [{ text: "YOUR BRAIN", color: "#FF85C0" }]]}
          y={66}
          baseSize={12}
          emote="pixel_sparkle_star"
          emotePos={[18, 92]}
        />
      </Sequence>
      <Sequence from={s3Start + 38} durationInFrames={S3_F - 38}>
        <AnimeCaption
          lines={[[{ text: "HEART SLOWS." }], [{ text: "BODY MELTS.", color: "#48E5FF" }]]}
          y={66}
          baseSize={12}
          emote="pixel_cute_heart_soft"
          emotePos={[18, 92]}
        />
      </Sequence>

      {/* ==================== SHOT 4 (9.40 - 13.50s, 98f): Jay bliss -> 2f WHITE FLASH -> DON!! shock ==================== */}
      <Sequence from={s4Start} durationInFrames={S4_F}>
        <FlowSeq folder="shot4" count={S4_F} />
      </Sequence>
      <Sequence from={s4Start + 50} durationInFrames={2}>
        <AbsoluteFill style={{ backgroundColor: "#FFFFFF", opacity: 0.88, pointerEvents: "none", zIndex: 30 }} />
      </Sequence>
      <Sequence from={s4Start} durationInFrames={50}>
        <AnimeCaption
          lines={[[{ text: "PURE " }, { text: "INSTANT", color: "#FFC857" }], [{ text: "RELIEF", color: "#FFC857" }]]}
          y={72}
          baseSize={13}
          emote="pixel_music_note_sparkle"
          emotePos={[18, 98]}
          sfxStamp="ふわ〜"
          sfxColor="#48E5FF"
          sfxPos={[176, 102]}
          sfxOpacity={0.9}
        />
      </Sequence>
      <Sequence from={s4Start + 50} durationInFrames={22}>
        <AnimeCaption
          lines={[[{ text: "PUSH" }], [{ text: "TOO HARD?", color: "#FF4D4D" }]]}
          y={66}
          baseSize={12}
          emote="pixel_exclamation_double"
          emotePos={[18, 94]}
          sfxStamp="ドン!!"
          sfxColor="#FF4D4D"
          sfxPos={[176, 98]}
          sfxOpacity={0.98}
        />
      </Sequence>
      <Sequence from={s4Start + 72} durationInFrames={S4_F - 72}>
        <AnimeCaption
          lines={[[{ text: "YOU CAN" }], [{ text: "PASS OUT.", color: "#FF4D4D" }]]}
          y={66}
          baseSize={12}
          emote="pixel_sweat_drop"
          emotePos={[18, 94]}
        />
      </Sequence>

      {/* ==================== SHOT 5 (13.50 - 15.00s, 36f): Seamless Bayer Iris Loop ==================== */}
      <Sequence from={s5Start} durationInFrames={S5_F}>
        <BayerIrisLoop durationFrames={S5_F} />
      </Sequence>
      <Sequence from={s5Start} durationInFrames={24}>
        <AnimeCaption
          lines={[[{ text: "BREATHE OUT.", color: "#48E5FF" }], [{ text: "DON'T STRAIN." }]]}
          y={72}
          baseSize={12}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

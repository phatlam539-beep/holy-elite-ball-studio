import React from "react";
import {
  AbsoluteFill,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import defaultScript from "../../episodes/ep02-caffeine/script.json";
import { PixelBitmapText } from "./PixelBitmapText";

export interface ScriptSfx {
  t: number;
  file: string;
  volume_db?: number;
}

export interface ScriptLabel {
  text: string;
  color: string;
  is_payoff?: boolean;
  start_s?: number;
  end_s?: number;
  box_top: number;
  box_bottom: number;
  box_left: number;
  box_right: number;
}

export interface ScriptBeat {
  id: string;
  section: string;
  t_start: number;
  t_end: number;
  tracker_stage: string;
  labels: ScriptLabel[];
}

export interface Ep02Script {
  ep: string;
  title: string;
  duration: number;
  fps: number;
  palette: Record<string, string>;
  audio?: {
    music_cut_at?: number;
  };
  beats: ScriptBeat[];
  sfx: ScriptSfx[];
}

export interface Ep02Props {
  script?: Ep02Script;
}

const C = {
  ink: "#090C14",
  panel: "#131D33",
  cyan: "#00F0FF",
  gold: "#FFD700",
  amber: "#D97706",
  cream: "#FFF3A1",
  red: "#FF4D4D",
  white: "#E2E8F0",
  pureWhite: "#FFFFFF",
};

const CX = 90;
const PAD = 4; // Overscan margin for *_pad4.png backgrounds (zero black border during shake/bob)
const ASSET = (name: string) => staticFile(`sprites/ep02_v3/${name}`);

const pxImg: React.CSSProperties = {
  imageRendering: "pixelated",
  position: "absolute",
  pointerEvents: "none",
};

const clampInt = (v: number, lo: number, hi: number): number =>
  Math.max(lo, Math.min(hi, Math.round(v)));

const shakeClamped = (f: number, amp: number, maxPad = PAD): number =>
  clampInt(Math.sin(f * 3.1) * amp, -maxPad, maxPad);

/** Living Pixel HUD strictly inside y:50-62, x:10-154 (clock left, 8-seg DEBT bar right, ZERO % text!) */
const LivingHud: React.FC<{
  clock: string;
  clockColor: string;
  debtSegs: number;
  flashFull?: boolean;
  pulseTop?: boolean;
  frame: number;
}> = ({ clock, clockColor, debtSegs, flashFull = false, pulseTop = false, frame }) => {
  const blinkOn = Math.floor(frame / 5) % 2 === 0;
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: 180, height: 64, pointerEvents: "none", zIndex: 25 }}>
      {/* Left Widget: Ticking Pixel Clock (x:10..52, y:50..62) */}
      <div
        style={{
          position: "absolute",
          left: 10,
          top: 50,
          width: 42,
          height: 12,
          backgroundColor: C.panel,
          border: `1px solid ${C.ink}`,
          boxSizing: "border-box",
        }}
      >
        <PixelBitmapText
          text={clock}
          color={clockColor}
          x={0}
          y={1}
          width={40}
          step={7}
          outline={false}
          shadow={false}
        />
      </div>

      {/* Right Widget: DEBT + 8-segment pixel bar (x:74..154, y:50..62, safe < 155) */}
      <div
        style={{
          position: "absolute",
          left: 74,
          top: 50,
          width: 80,
          height: 12,
          backgroundColor: C.panel,
          border: `1px solid ${C.ink}`,
          boxSizing: "border-box",
        }}
      >
        <PixelBitmapText
          text="DEBT"
          color={flashFull ? (blinkOn ? C.red : C.cream) : C.white}
          x={2}
          y={1}
          width={29}
          step={7}
          align="left"
          outline={false}
          shadow={false}
        />
        <div
          style={{
            position: "absolute",
            left: 33,
            top: 1,
            width: 43,
            height: 8,
            backgroundColor: C.ink,
            boxSizing: "border-box",
          }}
        >
          {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => {
            const filled = i < debtSegs;
            let bg = C.panel;
            if (filled) {
              if (flashFull) {
                bg = blinkOn ? C.red : C.amber;
              } else if (pulseTop && i === debtSegs - 1) {
                bg = blinkOn ? C.red : C.gold;
              } else if (i >= 6) {
                bg = C.red;
              } else if (i >= 3) {
                bg = C.amber;
              } else {
                bg = C.gold;
              }
            }
            return (
              <div
                key={i}
                style={{
                  position: "absolute",
                  left: 2 + i * 5,
                  top: 1,
                  width: 4,
                  height: 6,
                  backgroundColor: bg,
                }}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
};

/** Crisp 16-bit downward pixel arrow touching the target edge */
const PixelDownArrow: React.FC<{ x: number; y: number; color: string; height?: number }> = ({
  x,
  y,
  color,
  height = 18,
}) => (
  <svg
    width={11}
    height={height}
    viewBox={`0 0 11 ${height}`}
    shapeRendering="crispEdges"
    style={{ position: "absolute", left: Math.round(x - 5), top: Math.round(y), pointerEvents: "none", zIndex: 18 }}
  >
    <rect x={3} y={0} width={5} height={height - 5} fill={C.ink} />
    <rect x={0} y={height - 7} width={11} height={3} fill={C.ink} />
    <rect x={2} y={height - 4} width={7} height={2} fill={C.ink} />
    <rect x={4} y={height - 2} width={3} height={2} fill={C.ink} />
    <rect x={4} y={1} width={3} height={height - 6} fill={color} />
    <rect x={2} y={height - 6} width={7} height={1} fill={color} />
    <rect x={3} y={height - 5} width={5} height={1} fill={color} />
    <rect x={4} y={height - 4} width={3} height={1} fill={color} />
    <rect x={5} y={height - 3} width={1} height={1} fill={color} />
  </svg>
);

/** Crisp pulsing warning triangle (pure integer SVG size swap, ZERO CSS scale/opacity!) */
const WarningIcon: React.FC<{ x: number; y: number; blink: boolean; big: boolean }> = ({
  x,
  y,
  blink,
  big,
}) => {
  const w = big ? 24 : 20;
  const h = big ? 22 : 18;
  return (
    <svg
      width={w}
      height={h}
      viewBox="0 0 22 20"
      shapeRendering="crispEdges"
      style={{
        position: "absolute",
        left: Math.round(x - w / 2),
        top: Math.round(y - h / 2),
        pointerEvents: "none",
        zIndex: 18,
      }}
    >
      <polygon points="11,0 22,19 0,19" fill={C.ink} />
      <polygon points="11,3 19,17 3,17" fill={blink ? C.red : C.gold} />
      <rect x={10} y={7} width={2} height={6} fill={C.ink} />
      <rect x={10} y={14} width={2} height={2} fill={C.ink} />
    </svg>
  );
};

/** Crisp integer pixel spark burst */
const SparkBurst: React.FC<{ x: number; y: number; age: number; color: string; step?: number }> = ({
  x,
  y,
  age,
  color,
  step = 2,
}) => {
  if (age < 0 || age > 9) return null;
  const dist = age * step + 2;
  const dirs: Array<[number, number]> = [
    [-1, -1], [1, -1], [-1, 1], [1, 1],
    [0, -1], [-1, 0], [1, 0],
  ];
  const sz = age < 4 ? 3 : 2;
  return (
    <>
      {dirs.map(([dx, dy], i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: Math.round(x + dx * dist),
            top: Math.round(y + dy * dist),
            width: sz,
            height: sz,
            backgroundColor: i % 2 === 0 ? C.cream : color,
            border: `1px solid ${C.ink}`,
            boxSizing: "border-box",
            zIndex: 19,
          }}
        />
      ))}
    </>
  );
};

/** Stepped diagonal pixel speed line (ZERO CSS rotate, zero AA!) */
const SteppedDiagLine: React.FC<{ x: number; y: number; dir: 1 | -1; color: string; steps?: number }> = ({
  x,
  y,
  dir,
  color,
  steps = 10,
}) => (
  <svg
    width={steps + 4}
    height={steps * 3 + 2}
    viewBox={`0 0 ${steps + 4} ${steps * 3 + 2}`}
    shapeRendering="crispEdges"
    style={{ position: "absolute", left: Math.round(x), top: Math.round(y), pointerEvents: "none", zIndex: 12 }}
  >
    {Array.from({ length: steps }, (_, i) => (
      <rect
        key={i}
        x={dir === 1 ? i : steps - i}
        y={i * 3}
        width={2}
        height={3}
        fill={color}
      />
    ))}
  </svg>
);

/** Crisp solid-color floating pixel Z / z glyph (Shot 8 micro-motion, zero fractional opacity!) */
const PixelSleepZ: React.FC<{ x: number; y: number; size: "sm" | "lg"; color: string }> = ({
  x,
  y,
  size,
  color,
}) => {
  const rows =
    size === "lg"
      ? ["11111", "00011", "00110", "01100", "11000", "11111"]
      : ["1111", "0010", "0100", "1111"];
  const w = rows[0].length;
  const h = rows.length;
  return (
    <svg
      width={w + 2}
      height={h + 2}
      viewBox={`0 0 ${w + 2} ${h + 2}`}
      shapeRendering="crispEdges"
      style={{ position: "absolute", left: Math.round(x), top: Math.round(y), pointerEvents: "none", zIndex: 16 }}
    >
      {rows.map((row, ry) =>
        row.split("").map((ch, rx) =>
          ch === "1" ? <rect key={`o${ry}-${rx}`} x={rx} y={ry} width={3} height={3} fill={C.ink} /> : null
        )
      )}
      {rows.map((row, ry) =>
        row.split("").map((ch, rx) =>
          ch === "1" ? <rect key={`f${ry}-${rx}`} x={rx + 1} y={ry + 1} width={1} height={1} fill={color} /> : null
        )
      )}
    </svg>
  );
};

type AdSize = "sm" | "md" | "lg";
const AD_FILE: Record<AdSize, string> = {
  sm: "v3_adenosine_sm.png",
  md: "v3_adenosine_md.png",
  lg: "v3_adenosine_lg.png",
};
const AD_DIM: Record<AdSize, [number, number]> = {
  sm: [15, 16],
  md: [22, 20],
  lg: [28, 27],
};

// Shot 5 wide dam: 3 progressive pressure waves (18 clusters inside x:42..138, y:108..204)
const DAM_WAVES: Array<{ x: number; y: number; s: AdSize; ph: number; start: number }> = [
  // Wave 1 (base against 3 receptors)
  { x: 50, y: 184, s: "lg", ph: 0.2, start: 0 },
  { x: 76, y: 182, s: "lg", ph: 1.1, start: 1 },
  { x: 102, y: 184, s: "md", ph: 2.3, start: 2 },
  { x: 124, y: 182, s: "lg", ph: 0.7, start: 1 },
  { x: 62, y: 166, s: "md", ph: 1.8, start: 3 },
  { x: 112, y: 166, s: "md", ph: 2.7, start: 4 },
  // Wave 2 (mid stack)
  { x: 46, y: 156, s: "md", ph: 1.4, start: 14 },
  { x: 84, y: 160, s: "lg", ph: 3.1, start: 15 },
  { x: 128, y: 156, s: "sm", ph: 0.9, start: 16 },
  { x: 66, y: 140, s: "lg", ph: 0.4, start: 18 },
  { x: 96, y: 142, s: "md", ph: 1.9, start: 19 },
  { x: 122, y: 140, s: "sm", ph: 3.4, start: 20 },
  // Wave 3 (upper surge)
  { x: 52, y: 124, s: "md", ph: 2.2, start: 30 },
  { x: 76, y: 118, s: "sm", ph: 0.6, start: 31 },
  { x: 106, y: 120, s: "lg", ph: 2.9, start: 33 },
  { x: 130, y: 124, s: "sm", ph: 1.5, start: 34 },
  { x: 60, y: 108, s: "sm", ph: 0.5, start: 36 },
  { x: 90, y: 106, s: "md", ph: 2.0, start: 38 },
];

// Shot 7 vertical avalanche mob (18 organic clusters strictly below y=108 so ADENOSINE & FLOOD! stay 100% clear)
const FLOOD_MOB: Array<{ tx: number; ty: number; s: AdSize; delay: number }> = [
  { tx: 76, ty: 214, s: "lg", delay: 0 },
  { tx: 54, ty: 216, s: "md", delay: 2 },
  { tx: 106, ty: 212, s: "md", delay: 1 },
  { tx: 66, ty: 190, s: "lg", delay: 4 },
  { tx: 96, ty: 188, s: "lg", delay: 3 },
  { tx: 48, ty: 184, s: "sm", delay: 5 },
  { tx: 122, ty: 186, s: "sm", delay: 6 },
  { tx: 58, ty: 162, s: "md", delay: 8 },
  { tx: 86, ty: 160, s: "lg", delay: 7 },
  { tx: 114, ty: 164, s: "md", delay: 9 },
  { tx: 48, ty: 148, s: "sm", delay: 11 },
  { tx: 124, ty: 146, s: "sm", delay: 12 },
  { tx: 70, ty: 136, s: "lg", delay: 10 },
  { tx: 100, ty: 134, s: "md", delay: 13 },
  { tx: 56, ty: 122, s: "sm", delay: 15 },
  { tx: 84, ty: 120, s: "md", delay: 14 },
  { tx: 112, ty: 124, s: "sm", delay: 16 },
  { tx: 90, ty: 230, s: "lg", delay: 1 },
];

export const Ep02Caffeine: React.FC<Ep02Props> = ({ script }) => {
  const cfg = (script ?? defaultScript) as Ep02Script;
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const b = cfg.beats;
  const fBound = (i: number) => [
    Math.round(b[i].t_start * fps),
    Math.round(b[i].t_end * fps),
  ];
  const [s1a, s1b] = fBound(0);
  const [s2a, s2b] = fBound(1);
  const [s3a, s3b] = fBound(2);
  const [s4a, s4b] = fBound(3);
  const [s5a, s5b] = fBound(4);
  const [s6a, s6b] = fBound(5);
  const [s7a, s7b] = fBound(6);
  const [s8a, s8b] = fBound(7);

  const activeIdx = Math.max(
    0,
    b.findIndex((beat) => t >= beat.t_start && t < beat.t_end)
  );
  const currentBeat = activeIdx >= 0 ? b[activeIdx] : b[b.length - 1];
  const isShot8 = frame >= s8a;

  // Dynamic Living HUD state (clock + 8-seg DEBT bar)
  let hudClock = "15:00";
  let hudClockColor = C.red;
  let hudDebt = 8;
  let hudFlashFull = false;
  let hudPulseTop = false;
  if (frame < 39) {
    hudClock = "15:00";
    hudClockColor = C.red;
    hudDebt = 8;
    hudFlashFull = true;
  } else if (frame < s2a) {
    hudClock = "08:00";
    hudClockColor = C.cyan;
    hudDebt = 1;
  } else if (frame < s3a) {
    hudClock = "08:15";
    hudClockColor = C.cyan;
    hudDebt = 1;
  } else if (frame < s4a) {
    hudClock = "09:00";
    hudClockColor = C.cream;
    hudDebt = 2;
  } else if (frame < s5a) {
    const lf = frame - s4a;
    hudClock = lf < 36 ? "09:30" : "11:00";
    hudClockColor = C.cream;
    hudDebt = lf < 20 ? 3 : lf < 48 ? 4 : 5;
  } else if (frame < s6a) {
    const lf = frame - s5a;
    hudClock = lf < 33 ? "11:30" : "13:00";
    hudClockColor = C.gold;
    hudDebt = lf < 33 ? 6 : 7;
  } else if (frame < s7a) {
    hudClock = "13:00";
    hudClockColor = C.gold;
    hudDebt = 7;
    hudPulseTop = true;
  } else {
    hudClock = "15:00";
    hudClockColor = C.red;
    hudDebt = 8;
    hudFlashFull = true;
  }

  // True 2-frame pure #FFFFFF hit-stop flash @ 14.2s (f426 & f427) right at music_cut_at!
  const cutAt = cfg.audio?.music_cut_at ?? 14.2;
  const hitStopF = Math.round(cutAt * fps);
  const isHitFlash = frame === hitStopF || frame === hitStopF + 1;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: C.ink,
        overflow: "hidden",
        width: 180,
        height: 320,
        imageRendering: "pixelated",
      }}
    >
      {/* ==================== SHOT 1: Frame-0 Paradox Slump -> 8 AM Rewind Cut (0.0-2.0s) ==================== */}
      {frame >= s1a && frame < s1b && (() => {
        const lf = frame - s1a;
        if (lf < 39) {
          // Cold-open slump hits mid-impact on f0 (sx=-2, sy=1) with desk_thud shake (pad4 = zero black border!)
          const sx = lf === 0 ? -2 : lf < 9 ? shakeClamped(lf, 2, 2) : 0;
          const sy = lf === 0 ? 1 : lf < 9 ? shakeClamped(lf + 3, 2, 2) : 0;
          return (
            <AbsoluteFill style={{ overflow: "hidden" }}>
              <Img
                src={ASSET("v3_desk_slump_clean_pad4.png")}
                style={{ ...pxImg, left: -PAD + sx, top: -PAD + sy, width: 188, height: 328 }}
              />
            </AbsoluteFill>
          );
        }
        if (lf < 45) {
          // 1.3-1.5s: snappy rewind cut to Shot 1A (pad4 = zero border)
          const af = lf - 39;
          const sx = af < 4 ? shakeClamped(af + 1, 2, 2) : 0;
          return (
            <AbsoluteFill style={{ overflow: "hidden" }}>
              <Img
                src={ASSET("v3_desk_shot1_a_pad4.png")}
                style={{ ...pxImg, left: -PAD + sx, top: -PAD, width: 188, height: 328 }}
              />
              {af < 6 && <SparkBurst x={50} y={196} age={af} color={C.cream} step={2} />}
            </AbsoluteFill>
          );
        }
        // 1.5-2.0s: progressive swap to cleaned Shot 1B chug (splash glitch removed, sparks in clear wall!)
        const bf = lf - 45;
        const sx = bf < 5 ? shakeClamped(bf, 2, 2) : 0;
        const sy = bf < 5 ? shakeClamped(bf + 2, 1, 1) : 0;
        return (
          <AbsoluteFill style={{ overflow: "hidden" }}>
            <Img
              src={ASSET("v3_desk_shot1_b_pad4.png")}
              style={{ ...pxImg, left: -PAD + sx, top: -PAD + sy, width: 188, height: 328 }}
            />
          </AbsoluteFill>
        );
      })()}

      {/* ==================== SHOT 2: 4 Pre-Baked Stepped X-Ray Entry + Parallax Caffeine (2.0-3.8s) ==================== */}
      {frame >= s2a && frame < s2b && (() => {
        const lf = frame - s2a;
        const dur = s2b - s2a;
        const stepIdx = Math.min(3, Math.floor((lf / dur) * 4));
        const bgName = `v3_forehead_xray_z${stepIdx}.png`;
        const molSpec: { f: string; w: number; h: number; y: number } =
          lf < 18
            ? { f: "v3_caffeine_mol_sm.png", w: 20, h: 15, y: 152 + Math.round(lf * 0.5) }
            : lf < 36
            ? { f: "v3_caffeine_mol_md.png", w: 32, h: 24, y: 162 + Math.round((lf - 18) * 0.6) }
            : { f: "v3_caffeine_mol.png", w: 46, h: 34, y: 174 + Math.round((lf - 36) * 0.7) };
        const pLaneY1 = Math.round(138 + ((lf * 5) % 92));
        const pLaneY2 = Math.round(126 + ((lf * 4 + 42) % 98));
        return (
          <AbsoluteFill style={{ backgroundColor: C.ink }}>
            <Img
              src={ASSET(bgName)}
              style={{ ...pxImg, left: 0, top: 0, width: 180, height: 320 }}
            />
            {/* Flanking integer parallax caffeine double-rings (1:1 native sm sprites) */}
            <Img
              src={ASSET("v3_caffeine_mol_sm.png")}
              style={{ ...pxImg, left: 42, top: pLaneY1, width: 20, height: 15 }}
            />
            <Img
              src={ASSET("v3_caffeine_mol_sm.png")}
              style={{ ...pxImg, left: 118, top: pLaneY2, width: 20, height: 15 }}
            />
            {/* Crisp integer tunnel speed streaks */}
            {[0, 1, 2, 3].map((k) => {
              const p = ((lf * 6 + k * 17) % 52) / 52;
              const ang = k * 1.57 + 0.4;
              const r = 14 + p * 44;
              return (
                <div
                  key={k}
                  style={{
                    position: "absolute",
                    left: Math.round(CX + Math.cos(ang) * r),
                    top: Math.round(154 + Math.sin(ang) * r),
                    width: 2,
                    height: 4,
                    backgroundColor: k % 2 === 0 ? C.cyan : C.cream,
                  }}
                />
              );
            })}
            <Img
              src={ASSET(molSpec.f)}
              style={{
                ...pxImg,
                left: Math.round(CX - molSpec.w / 2),
                top: Math.round(molSpec.y),
                width: molSpec.w,
                height: molSpec.h,
              }}
            />
          </AbsoluteFill>
        );
      })()}

      {/* ==================== SHOT 3: Physical Receptor Lock + Adenosine Bounce (3.8-6.0s) ==================== */}
      {frame >= s3a && frame < s3b && (() => {
        const lf = frame - s3a;
        const lockF = 15; // 4.3s exact lock_snap.wav!
        const locked = lf >= lockF;
        const cafY = locked
          ? 198
          : Math.round(interpolate(lf, [0, lockF], [112, 198], { extrapolateRight: "clamp" }));
        // Compress DOWN 3px on impact, spring BACK cleanly!
        let recoilY = 0;
        if (locked) {
          const dt = lf - lockF;
          if (dt <= 2) recoilY = 3;
          else if (dt <= 4) recoilY = 1;
          else if (dt <= 6) recoilY = -1;
          else recoilY = 0;
        }
        const sx = locked && lf < lockF + 7 ? shakeClamped(lf, 2, 2) : 0;

        // First adenosine drops at 5.2s (lf=42) straight onto caffeine and bounces upward!
        let adMainY: number | null = null;
        if (lf >= 42) {
          const adf = lf - 42;
          if (adf <= 8) {
            adMainY = Math.round(interpolate(adf, [0, 8], [108, 179], { extrapolateRight: "clamp" }));
          } else if (adf <= 15) {
            adMainY = Math.round(interpolate(adf, [8, 15], [179, 134], { extrapolateRight: "clamp" }));
          } else {
            adMainY = Math.round(interpolate(adf, [15, 24], [134, 152], { extrapolateRight: "clamp" }));
          }
        }

        return (
          <AbsoluteFill style={{ overflow: "hidden" }}>
            <Img
              src={ASSET("v3_synapse_macro_pad4.png")}
              style={{ ...pxImg, left: -PAD + sx, top: -PAD, width: 188, height: 328 }}
            />
            <Img
              src={ASSET("v3_receptor_gold.png")}
              style={{ ...pxImg, left: Math.round(CX - 36 + sx), top: Math.round(214 + recoilY), width: 72, height: 48 }}
            />
            <Img
              src={ASSET("v3_caffeine_mol.png")}
              style={{ ...pxImg, left: Math.round(CX - 23 + sx), top: Math.round(cafY + recoilY), width: 46, height: 34 }}
            />
            {/* Pixel arrow touches exact sprite edge: gold->receptor lip (214) before drop, red->caffeine seam (207) when locked */}
            {lf < 11 && <PixelDownArrow x={CX + sx} y={196} color={C.gold} height={18} />}
            {locked && <PixelDownArrow x={CX + sx} y={189 + recoilY} color={C.red} height={18} />}
            {locked && <SparkBurst x={CX + sx} y={214 + recoilY} age={lf - lockF} color={C.cyan} step={4} />}
            {/* First adenosine bounce */}
            {adMainY !== null && (
              <Img
                src={ASSET("v3_adenosine_md.png")}
                style={{ ...pxImg, left: Math.round(CX - 11 + sx), top: adMainY, width: 22, height: 20 }}
              />
            )}
            {/* Secondary flanking small adenosine particles after lock */}
            {lf >= 48 && (
              <Img
                src={ASSET("v3_adenosine_sm.png")}
                style={{
                  ...pxImg,
                  left: Math.round(62 + sx),
                  top: Math.round(126 + Math.abs(Math.sin((lf - 48) * 0.28)) * -8),
                  width: 15,
                  height: 16,
                }}
              />
            )}
          </AbsoluteFill>
        );
      })()}

      {/* ==================== SHOT 4: Vertical Split-Screen Re-Hook (6.0-8.4s, pad4 left = ZERO edge gap!) ==================== */}
      {frame >= s4a && frame < s4b && (() => {
        const lf = frame - s4a;
        const bobY = clampInt(Math.sin(lf * 0.65) * 2, -2, 2);
        const bobX = lf % 6 < 3 ? 1 : -1;
        const stackNodes: Array<{ lx: number; settleY: number; s: AdSize; delay: number }> = [
          { lx: 18, settleY: 176, s: "md", delay: 0 },
          { lx: 42, settleY: 170, s: "lg", delay: 8 },
          { lx: 26, settleY: 152, s: "sm", delay: 16 },
          { lx: 46, settleY: 146, s: "md", delay: 24 },
          { lx: 12, settleY: 132, s: "lg", delay: 32 },
          { lx: 38, settleY: 126, s: "sm", delay: 42 },
          { lx: 22, settleY: 112, s: "md", delay: 50 },
          { lx: 44, settleY: 108, s: "sm", delay: 58 },
        ];
        return (
          <AbsoluteFill style={{ backgroundColor: C.ink }}>
            {/* LEFT HALF (88x320 clipped, pad4 bg so bobX/bobY NEVER exposes black edges!) */}
            <div style={{ position: "absolute", left: 0, top: 0, width: 88, height: 320, overflow: "hidden" }}>
              <Img
                src={ASSET("v3_desk_pumped_left_pad4.png")}
                style={{ ...pxImg, left: -PAD + bobX, top: -PAD + bobY, width: 96, height: 328 }}
              />
              {/* Rising gold pixel aura lines strictly in dark outer/upper space (ZERO overlap on face, eyes, or shirt!) */}
              {[
                { x: 6, speed: 6, off: 0, col: C.gold },
                { x: 14, speed: 8, off: 28, col: C.cream },
                { x: 74, speed: 7, off: 14, col: C.gold },
                { x: 81, speed: 9, off: 36, col: C.cream },
              ].map((ln, idx) => {
                const topY = Math.round(138 - ((lf * ln.speed + ln.off) % 44));
                return (
                  <div
                    key={idx}
                    style={{
                      position: "absolute",
                      left: ln.x,
                      top: topY,
                      width: 2,
                      height: 8,
                      backgroundColor: ln.col,
                    }}
                  />
                );
              })}
            </div>

            {/* RIGHT HALF (88x320 native, adenosine drops -> PHYSICALLY BOUNCES upward off caffeine -> stacks!) */}
            <div style={{ position: "absolute", left: 92, top: 0, width: 88, height: 320, overflow: "hidden" }}>
              <Img
                src={ASSET("v3_synapse_macro_right.png")}
                style={{ ...pxImg, left: 0, top: 0, width: 88, height: 320 }}
              />
              <Img
                src={ASSET("v3_receptor_gold.png")}
                style={{ ...pxImg, left: 8, top: 214, width: 72, height: 48 }}
              />
              <Img
                src={ASSET("v3_caffeine_mol.png")}
                style={{ ...pxImg, left: 21, top: 198, width: 46, height: 34 }}
              />
              {stackNodes.map((n, idx) => {
                if (lf < n.delay) return null;
                const af = lf - n.delay;
                const [w, h] = AD_DIM[n.s];
                const hitY = Math.min(182, n.settleY + 12);
                let curY: number;
                if (af <= 6) {
                  curY = Math.round(interpolate(af, [0, 6], [82, hitY], { extrapolateRight: "clamp" }));
                } else if (af <= 11) {
                  curY = Math.round(interpolate(af, [6, 11], [hitY, n.settleY - 12], { extrapolateRight: "clamp" }));
                } else {
                  curY = Math.round(
                    interpolate(af, [11, 15], [n.settleY - 12, n.settleY], { extrapolateRight: "clamp" })
                  );
                }
                return (
                  <Img
                    key={idx}
                    src={ASSET(AD_FILE[n.s])}
                    style={{ ...pxImg, left: Math.round(n.lx), top: curY, width: w, height: h }}
                  />
                );
              })}
            </div>

            {/* Crisp vertical split divider */}
            <div style={{ position: "absolute", left: 88, top: 0, width: 4, height: 320, backgroundColor: C.ink }} />
            <div style={{ position: "absolute", left: 89, top: 0, width: 2, height: 320, backgroundColor: C.cyan }} />
          </AbsoluteFill>
        );
      })()}

      {/* ==================== SHOT 5: Wide Dam 3-Wave Escalation (8.4-10.6s, pad4 = ZERO black border!) ==================== */}
      {frame >= s5a && frame < s5b && (() => {
        const lf = frame - s5a;
        const dur = s5b - s5a;
        const amp = interpolate(lf, [0, dur], [1.0, 2.0], { extrapolateRight: "clamp" });
        const sx = lf % 3 < 2 ? shakeClamped(lf * 1.4, amp, 2) : 0;
        const sy = lf % 4 < 2 ? shakeClamped(lf + 7, amp, 2) : 0;
        const blink = lf % 8 < 4;
        const bigWarn = lf % 12 < 6;
        return (
          <AbsoluteFill style={{ overflow: "hidden" }}>
            <Img
              src={ASSET("v3_synapse_wide_pad4.png")}
              style={{ ...pxImg, left: -PAD + sx, top: -PAD + sy, width: 188, height: 328 }}
            />
            {[54, 90, 126].map((rx, idx) => (
              <React.Fragment key={idx}>
                <Img
                  src={ASSET("v3_receptor_dam.png")}
                  style={{ ...pxImg, left: Math.round(rx - 14 + sx), top: Math.round(208 + sy), width: 28, height: 19 }}
                />
                <Img
                  src={ASSET("v3_caffeine_dam.png")}
                  style={{ ...pxImg, left: Math.round(rx - 9 + sx), top: Math.round(202 + sy), width: 18, height: 13 }}
                />
              </React.Fragment>
            ))}
            {DAM_WAVES.map((p, idx) => {
              if (lf < p.start) return null;
              const [w, h] = AD_DIM[p.s];
              const drop = Math.min(1, (lf - p.start) / 6);
              const baseY = Math.round(interpolate(drop, [0, 1], [100, p.y]));
              const pulseY = drop >= 1 ? Math.round(Math.sin(lf * 0.55 + p.ph) * 2) : 0;
              const pulseX = drop >= 1 ? Math.round(Math.cos(lf * 0.36 + p.ph) * 1) : 0;
              return (
                <Img
                  key={idx}
                  src={ASSET(AD_FILE[p.s])}
                  style={{
                    ...pxImg,
                    left: Math.round(p.x - w / 2 + pulseX + sx),
                    top: Math.max(98, Math.round(baseY - h / 2 + pulseY + sy)),
                    width: w,
                    height: h,
                  }}
                />
              );
            })}
            <WarningIcon x={CX + sx} y={232 + sy} blink={blink} big={bigWarn} />
          </AbsoluteFill>
        );
      })()}

      {/* ==================== SHOT 6: Unobstructed Unbind (~5h) + 1f White Crack Flash (10.6-12.6s) ==================== */}
      {frame >= s6a && frame < s6b && (() => {
        const lf = frame - s6a;
        const crackF = 6;   // 10.8s pop_high + 1-frame crisp white crack flash!
        const popOffF = 18; // 11.2s crack_heavy + shoots upward off receptor pocket!
        const isWhiteCrack = lf === crackF;
        const cracked = lf >= crackF;
        const popOff = lf >= popOffF;
        const popY = popOff
          ? Math.round(interpolate(lf, [popOffF, 48], [194, 108], { extrapolateRight: "clamp" }))
          : 194;
        const jitterX = cracked && !popOff ? (lf % 2 === 0 ? -1 : 1) : popOff ? Math.round(Math.sin(lf * 0.7) * 2) : 0;

        const cafFile = isWhiteCrack
          ? "v3_caffeine_crack_white.png"
          : cracked
          ? "v3_caffeine_crack.png"
          : "v3_caffeine_mol.png";
        const cafW = cracked ? 50 : 46;
        const cafH = cracked ? 38 : 34;

        return (
          <AbsoluteFill>
            <Img
              src={ASSET("v3_synapse_macro.png")}
              style={{ ...pxImg, left: 0, top: 0, width: 180, height: 320 }}
            />
            <Img
              src={ASSET(popOff ? "v3_receptor_open.png" : "v3_receptor_gold.png")}
              style={{
                ...pxImg,
                left: popOff ? CX - 40 : CX - 36,
                top: 214,
                width: popOff ? 80 : 72,
                height: 48,
              }}
            />
            <Img
              src={ASSET(cafFile)}
              style={{
                ...pxImg,
                left: Math.round(CX - cafW / 2 + jitterX),
                top: popY,
                width: cafW,
                height: cafH,
              }}
            />
            {cracked && <SparkBurst x={CX} y={Math.round(popY + 12)} age={lf - crackF} color={C.cyan} />}
            {popOff && <SparkBurst x={CX} y={198} age={lf - popOffF} color={C.red} />}
          </AbsoluteFill>
        );
      })()}

      {/* ==================== SHOT 7: Clamped Avalanche + Stepped Diag Speed Lines + 2f Hit-Stop (12.6-14.6s) ==================== */}
      {frame >= s7a && frame < s7b && (() => {
        const lf = frame - s7a;
        // Peak tremor clamped STRICTLY inside [-4, 4] / [-3, 3] against pad4 overscan = ZERO black border!
        const ampX = lf > 10 ? 4 : 2;
        const ampY = lf > 10 ? 3 : 1;
        const sx = shakeClamped(lf, ampX, PAD);
        const sy = shakeClamped(lf + 3, ampY, 3);
        return (
          <AbsoluteFill style={{ overflow: "hidden" }}>
            <Img
              src={ASSET("v3_synapse_macro_pad4.png")}
              style={{ ...pxImg, left: -PAD + sx, top: -PAD + sy, width: 188, height: 328 }}
            />
            <Img
              src={ASSET("v3_receptor_open.png")}
              style={{ ...pxImg, left: Math.round(CX - 40 + sx), top: Math.round(204 + sy), width: 80, height: 48 }}
            />
            {/* Continuous cascading flood strictly below y=108 so ADENOSINE & FLOOD! stay 100% clear */}
            {FLOOD_MOB.map((m, idx) => {
              const prog = interpolate(lf - m.delay, [0, 14], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              });
              const settled = prog >= 1;
              const vibY = settled ? Math.round(Math.sin(lf * 0.95 + idx * 1.7) * 3) : 0;
              const vibX = settled ? Math.round(Math.cos(lf * 1.15 + idx * 1.3) * 2) : 0;
              const curY = Math.round(interpolate(prog, [0, 1], [108, m.ty]));
              const [w, h] = AD_DIM[m.s];
              return (
                <Img
                  key={idx}
                  src={ASSET(AD_FILE[m.s])}
                  style={{
                    ...pxImg,
                    left: Math.round(m.tx - w / 2 + vibX + sx),
                    top: Math.max(106, Math.round(curY - h / 2 + vibY + sy)),
                    width: w,
                    height: h,
                  }}
                />
              );
            })}
            {/* Crisp stepped diagonal pixel speed-lines along outer margins (ZERO CSS rotate!) */}
            <SteppedDiagLine x={12} y={Math.round((lf * 16) % 210)} dir={1} color={C.cream} steps={9} />
            <SteppedDiagLine x={22} y={Math.round((lf * 14 + 90) % 210)} dir={1} color={C.red} steps={8} />
            <SteppedDiagLine x={148} y={Math.round((lf * 15 + 40) % 210)} dir={-1} color={C.cream} steps={9} />
            <SteppedDiagLine x={158} y={Math.round((lf * 17 + 130) % 210)} dir={-1} color={C.red} steps={8} />
          </AbsoluteFill>
        );
      })()}

      {/* ==================== SHOT 8: Clean Slump Resolution & Seamless Loop (14.6-17.0s, ALL HUD HIDDEN) ==================== */}
      {frame >= s8a && frame < s8b && (() => {
        const lf = frame - s8a;
        // 1px exhausted breathing bob with dip on exhale_thump (15.1s = lf 15); settles back to 0 before loop!
        const breatheY = (lf >= 14 && lf < 28) || (lf >= 44 && lf < 58) ? 1 : 0;
        return (
          <AbsoluteFill style={{ backgroundColor: C.ink }}>
            <Img
              src={ASSET("v3_desk_slump_clean_pad4.png")}
              style={{ ...pxImg, left: -PAD, top: -PAD + breatheY, width: 188, height: 328 }}
            />
            {/* Crisp floating pixel Z / z particles drifting upward above slumped head */}
            {[
              { off: 0, x0: 98, size: "sm" as const, col: C.white },
              { off: 18, x0: 112, size: "lg" as const, col: C.cream },
              { off: 36, x0: 124, size: "sm" as const, col: C.cyan },
            ].map((zp, idx) => {
              const cycle = ((lf + zp.off) % 54) / 54;
              if (cycle > 0.88) return null;
              const zx = Math.round(zp.x0 + Math.sin(cycle * 6.2) * 3);
              const zy = Math.round(142 - cycle * 34);
              return <PixelSleepZ key={idx} x={zx} y={zy} size={zp.size} color={zp.col} />;
            })}
          </AbsoluteFill>
        );
      })()}

      {/* ==================== LIVING PIXEL HUD (hidden on Shot 8!) ==================== */}
      {!isShot8 && (
        <LivingHud
          clock={hudClock}
          clockColor={hudClockColor}
          debtSegs={hudDebt}
          flashFull={hudFlashFull}
          pulseTop={hudPulseTop}
          frame={frame}
        />
      )}

      {/* ==================== ON-SCREEN BITMAP LABELS (timed directly from script.json!) ==================== */}
      {currentBeat.labels.map((lbl, idx) => {
        const ls = lbl.start_s ?? currentBeat.t_start;
        const le = lbl.end_s ?? currentBeat.t_end;
        if (t < ls - 1e-6 || t >= le - 1e-6) {
          return null;
        }
        const upper = lbl.text.toUpperCase();
        const compactSet = new Set([
          "COFFEE =",
          "0 ENERGY.",
          "RECEPTOR",
          "BLOCKED!",
          "FEELS",
          "AWAKE",
          "SLEEP",
          "PILES UP",
          "DEBT UP!",
          "~5 HOURS",
          "UNBINDS",
          "GATE OPEN",
          "ADENOSINE",
          "CAFFEINE",
        ]);
        const step = compactSet.has(upper) ? 7 : 8;
        const boxLeft = Math.round(lbl.box_left * 180);
        const boxWidth = Math.round((lbl.box_right - lbl.box_left) * 180);
        const boxTop = Math.round(lbl.box_top * 320);
        return (
          <PixelBitmapText
            key={`${currentBeat.id}-${idx}`}
            text={lbl.text}
            color={lbl.color}
            x={boxLeft}
            y={boxTop}
            width={boxWidth}
            step={step}
          />
        );
      })}

      {/* ==================== TRUE 2-FRAME #FFFFFF HIT-STOP FLASH @ 14.2s (f426-f427) ==================== */}
      {isHitFlash && <AbsoluteFill style={{ backgroundColor: C.pureWhite, zIndex: 99 }} />}
    </AbsoluteFill>
  );
};

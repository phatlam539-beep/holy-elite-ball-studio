import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { AlertTriangle, ShieldCheck, Zap, ArrowRight, Lock } from "lucide-react";
import timing from "./ep01_scene1_timing.json";

const PALETTE = {
  bg: "#0A0E1A",
  surface: "#131B2E",
  textPrimary: "#F8FAFC",
  textMuted: "#94A3B8",
  gold: "#FFD23F",
  cyan: "#38BDF8",
  green: "#22C55E",
  red: "#EF4444",
} as const;

const FONT_FAMILY = "'Segoe UI Black', 'Segoe UI', Arial Black, sans-serif";

type WordTiming = {
  word: string;
  start: number;
  end: number;
};

const WORDS: WordTiming[] = timing.words;
const RESCUE_FRAME = 72; // 2.40s — aligns with "Lactate" onset
const ALARM_FRAME = 37; // 1.23s — aligns with "lactic acid"

function getWordColor(raw: string): string {
  const clean = raw.toLowerCase().replace(/[^a-z]/g, "");
  if (clean === "lactic" || clean === "acid") return PALETTE.red;
  if (clean === "lactate") return PALETTE.green;
  return PALETTE.textPrimary;
}

const PixelGridBg: React.FC<{ frame: number }> = ({ frame }) => {
  const driftY = (frame * 1.2) % 48;
  return (
    <AbsoluteFill style={{ backgroundColor: PALETTE.bg, overflow: "hidden" }}>
      <svg
        width={1080}
        height={1920}
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, shapeRendering: "crispEdges" }}
      >
        <defs>
          <pattern
            id="ebkGrid"
            width={48}
            height={48}
            patternUnits="userSpaceOnUse"
            patternTransform={`translate(0, ${driftY})`}
          >
            <path
              d="M 48 0 L 0 0 0 48"
              fill="none"
              stroke={PALETTE.surface}
              strokeWidth={2}
            />
            <rect x={0} y={0} width={4} height={4} fill={PALETTE.surface} />
          </pattern>
          <radialGradient id="ebkVig" cx="46%" cy="40%" r="65%">
            <stop offset="0%" stopColor={PALETTE.surface} stopOpacity={0.28} />
            <stop offset="100%" stopColor={PALETTE.bg} stopOpacity={0.92} />
          </radialGradient>
        </defs>
        <rect width={1080} height={1920} fill="url(#ebkGrid)" />
        <rect width={1080} height={1920} fill="url(#ebkVig)" />
      </svg>
    </AbsoluteFill>
  );
};

const PixelMolecule: React.FC<{
  cells: number[][];
  color: string;
  size?: number;
}> = ({ cells, color, size = 10 }) => (
  <svg
    width={cells[0].length * size}
    height={cells.length * size}
    viewBox={`0 0 ${cells[0].length} ${cells.length}`}
    style={{ imageRendering: "pixelated", shapeRendering: "crispEdges" }}
  >
    {cells.map((row, y) =>
      row.map((on, x) =>
        on ? (
          <rect
            key={`${x}-${y}`}
            x={x}
            y={y}
            width={1}
            height={1}
            fill={color}
          />
        ) : null
      )
    )}
  </svg>
);

const GLUCOSE_PIXELS = [
  [0, 1, 1, 1, 0],
  [1, 1, 0, 1, 1],
  [1, 0, 1, 0, 1],
  [1, 1, 0, 1, 1],
  [0, 1, 1, 1, 0],
];

const PYRUVATE_PIXELS = [
  [0, 1, 1, 0],
  [1, 1, 1, 1],
  [0, 1, 1, 0],
];

const LACTATE_PIXELS = [
  [0, 1, 1, 1, 0],
  [1, 1, 1, 1, 1],
  [1, 1, 0, 1, 1],
  [1, 1, 1, 1, 1],
  [0, 1, 1, 1, 0],
];

const KineticSubtitles: React.FC<{ currentSec: number; frame: number; fps: number }> = ({
  currentSec,
  frame,
  fps,
}) => {
  // Split into two balanced lines matching the two spoken clauses
  const showSecondClause = currentSec >= 2.22;
  const activeWords = showSecondClause ? WORDS.slice(6) : WORDS.slice(0, 6);

  return (
    <div
      style={{
        position: "absolute",
        top: 1220,
        left: 60,
        width: 880, // Keeps right 140px clear (60 + 880 = 940 <= 940)
        height: 320, // Strictly within y=1220..1540
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        textAlign: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          alignItems: "baseline",
          gap: "14px 22px",
          padding: "20px 30px",
          backgroundColor: "rgba(19, 27, 46, 0.86)",
          border: `3px solid ${showSecondClause ? PALETTE.green : PALETTE.red}`,
          borderRadius: 16,
          boxShadow: "0 12px 32px rgba(10, 14, 26, 0.8)",
        }}
      >
        {activeWords.map((w, idx) => {
          const wordFrame = Math.round(w.start * fps);
          const isSpoken = currentSec >= w.start;
          const isCurrent = currentSec >= w.start && currentSec <= w.end + 0.14;
          const pop = spring({
            fps,
            frame: Math.max(0, frame - wordFrame),
            config: { damping: 14, stiffness: 240, mass: 0.6 },
          });
          const scale = isCurrent ? 1 + 0.08 * (1 - Math.abs(pop - 1)) : 1;
          const baseColor = getWordColor(w.word);
          const displayColor = isSpoken ? baseColor : PALETTE.textMuted;

          return (
            <span
              key={`${w.word}-${idx}`}
              style={{
                fontFamily: FONT_FAMILY,
                fontSize: 50,
                fontWeight: 900,
                lineHeight: 1.2,
                letterSpacing: "0.2px",
                color: displayColor,
                transform: `scale(${scale})`,
                transformOrigin: "center bottom",
                display: "inline-block",
                padding: "0 2px",
                textShadow: isSpoken
                  ? "0 4px 0 #0A0E1A"
                  : "none",
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};

export const Ep01Scene1: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentSec = frame / fps;

  const headerIn = spring({
    fps,
    frame,
    config: { damping: 14, stiffness: 180 },
  });

  const rescuePop = spring({
    fps,
    frame: Math.max(0, frame - RESCUE_FRAME),
    config: { damping: 11, stiffness: 230, mass: 0.7 },
  });

  const isAlarmPhase = frame >= ALARM_FRAME && frame < RESCUE_FRAME;
  const isRescuePhase = frame >= RESCUE_FRAME;

  const alarmPulse = isAlarmPhase
    ? 0.55 + 0.45 * Math.sin((frame - ALARM_FRAME) * 0.55)
    : 0;

  // NAD+ gauge percentage: drops during myth alarm, snaps up when Lactate recycles NAD+
  const nadPercent = isRescuePhase
    ? interpolate(rescuePop, [0, 1], [22, 96])
    : interpolate(frame, [0, 32, ALARM_FRAME, RESCUE_FRAME - 1], [76, 68, 42, 22], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });

  const beltOffset = (frame * 6) % 36;
  const headerAccent = isRescuePhase ? PALETTE.green : PALETTE.red;

  return (
    <AbsoluteFill style={{ backgroundColor: PALETTE.bg, fontFamily: FONT_FAMILY }}>
      <PixelGridBg frame={frame} />

      {/* Audio Mix: normalized edge-tts voiceover + crisp opening whoosh */}
      <Audio src={staticFile("audio/ep01_scene1_voice.wav")} volume={1.0} />
      <Sequence from={0} durationInFrames={15}>
        <Audio src={staticFile("audio/whoosh.wav")} volume={0.45} />
      </Sequence>

      {/* VISUAL / HUD ZONE: strictly y=160..1180, x=60..940 (right 140px clear) */}
      <div
        style={{
          position: "absolute",
          top: 165,
          left: 60,
          width: 880,
          height: 1005, // 165 + 1005 = 1170 <= 1180
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        {/* LAYER 3: Top Title Badge */}
        <div
          style={{
            transform: `translateY(${(1 - headerIn) * -32}px) scale(${0.92 + 0.08 * headerIn})`,
            backgroundColor: PALETTE.surface,
            border: `4px solid ${headerAccent}`,
            borderRadius: 16,
            padding: "20px 28px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            boxShadow: `0 0 24px ${isRescuePhase ? "rgba(34,197,94,0.28)" : "rgba(239,68,68,0.24)"}`,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
            <div
              style={{
                width: 60,
                height: 60,
                borderRadius: 12,
                backgroundColor: PALETTE.bg,
                border: `3px solid ${headerAccent}`,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              {isRescuePhase ? (
                <ShieldCheck size={34} color={PALETTE.green} strokeWidth={2.75} />
              ) : (
                <AlertTriangle size={34} color={PALETTE.red} strokeWidth={2.75} />
              )}
            </div>
            <div>
              <div
                style={{
                  fontSize: 20,
                  letterSpacing: 2.5,
                  color: isRescuePhase ? PALETTE.green : PALETTE.gold,
                  marginBottom: 4,
                }}
              >
                {isRescuePhase ? "METABOLIC RESCUE" : "MYTH BUSTED"}
              </div>
              <div
                style={{
                  fontSize: 40,
                  lineHeight: 1.05,
                  color: PALETTE.textPrimary,
                }}
              >
                NOT A WASTE PRODUCT
              </div>
            </div>
          </div>
          <div
            style={{
              padding: "10px 16px",
              borderRadius: 10,
              backgroundColor: PALETTE.bg,
              border: `2px solid ${PALETTE.cyan}`,
              color: PALETTE.cyan,
              fontSize: 22,
            }}
          >
            EP 01
          </div>
        </div>

        {/* LAYER 2: Animated Pixel Biochemistry Cell Conveyor */}
        <div
          style={{
            position: "relative",
            height: 635,
            backgroundColor: PALETTE.surface,
            border: `4px solid ${isRescuePhase ? PALETTE.green : isAlarmPhase ? PALETTE.red : PALETTE.cyan}`,
            borderRadius: 20,
            padding: "26px 28px",
            overflow: "hidden",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          {/* Chamber Status Row */}
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ fontSize: 22, color: PALETTE.textMuted, letterSpacing: 1.8 }}>
              CELL GLYCOLYSIS TRACK
            </div>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 8,
                padding: "8px 16px",
                borderRadius: 10,
                backgroundColor: PALETTE.bg,
                border: `2px solid ${isRescuePhase ? PALETTE.green : PALETTE.red}`,
                color: isRescuePhase ? PALETTE.green : PALETTE.red,
                fontSize: 22,
                opacity: isAlarmPhase ? 0.7 + 0.3 * alarmPulse : 1,
              }}
            >
              {isRescuePhase ? (
                <>
                  <Lock size={20} color={PALETTE.green} strokeWidth={2.75} />
                  LACTATE LOCKED IN
                </>
              ) : (
                <>
                  <AlertTriangle size={20} color={PALETTE.red} strokeWidth={2.75} />
                  LACTIC ACID? FALSE
                </>
              )}
            </div>
          </div>

          {/* Flying ATP Tokens (Gold #FFD23F) */}
          <div style={{ position: "relative", height: 96 }}>
            {[0, 1, 2].map((idx) => {
              const localT = isRescuePhase
                ? Math.min(1, Math.max(0, (frame - RESCUE_FRAME - idx * 7) / 28))
                : ((frame + idx * 14) % 45) / 45;
              const startX = 110 + idx * 210;
              const targetX = isRescuePhase ? startX + 70 : startX;
              const yPos = isRescuePhase
                ? interpolate(localT, [0, 1], [68, 8])
                : interpolate(localT, [0, 0.5, 1], [54, 34, 54]);
              const opacity = isRescuePhase
                ? interpolate(localT, [0, 0.15, 0.85, 1], [0, 1, 1, 0.95])
                : isAlarmPhase
                ? 0.28
                : 0.75;

              return (
                <div
                  key={idx}
                  style={{
                    position: "absolute",
                    left: targetX,
                    top: yPos,
                    opacity,
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    padding: "8px 14px",
                    backgroundColor: PALETTE.bg,
                    border: `3px solid ${PALETTE.gold}`,
                    borderRadius: 12,
                    transform: `scale(${isRescuePhase ? 0.9 + 0.2 * rescuePop : 0.92})`,
                  }}
                >
                  <Zap size={22} color={PALETTE.gold} fill={PALETTE.gold} />
                  <span style={{ color: PALETTE.gold, fontSize: 24 }}>+ATP</span>
                </div>
              );
            })}
          </div>

          {/* Main 3-Stage Conveyor Row: GLUCOSE -> PYRUVATE -> LACTATE */}
          <div
            style={{
              position: "relative",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "16px 8px",
            }}
          >
            {/* Stage 1: GLUCOSE */}
            <div
              style={{
                width: 220,
                padding: "18px 12px",
                backgroundColor: PALETTE.bg,
                border: `3px solid ${PALETTE.cyan}`,
                borderRadius: 16,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 12,
              }}
            >
              <PixelMolecule cells={GLUCOSE_PIXELS} color={PALETTE.cyan} size={14} />
              <div style={{ fontSize: 28, color: PALETTE.cyan }}>GLUCOSE</div>
              <div style={{ fontSize: 18, color: PALETTE.textMuted }}>6-CARBON FUEL</div>
            </div>

            <ArrowRight
              size={38}
              color={PALETTE.textPrimary}
              strokeWidth={3}
              style={{ transform: `translateX(${Math.sin(frame * 0.25) * 6}px)` }}
            />

            {/* Stage 2: PYRUVATE */}
            <div
              style={{
                width: 220,
                padding: "18px 12px",
                backgroundColor: PALETTE.bg,
                border: `3px solid ${PALETTE.textPrimary}`,
                borderRadius: 16,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 14,
              }}
            >
              <PixelMolecule cells={PYRUVATE_PIXELS} color={PALETTE.textPrimary} size={16} />
              <div style={{ fontSize: 28, color: PALETTE.textPrimary }}>PYRUVATE</div>
              <div style={{ fontSize: 18, color: PALETTE.textMuted }}>SPLIT POINT</div>
            </div>

            <ArrowRight
              size={38}
              color={isRescuePhase ? PALETTE.green : PALETTE.red}
              strokeWidth={3}
              style={{ transform: `translateX(${Math.sin(frame * 0.25 + 1) * 6}px)` }}
            />

            {/* Stage 3: Pulsing Red Myth Alarm -> Green LACTATE Rescue Lock */}
            <div
              style={{
                position: "relative",
                width: 250,
                padding: "18px 12px",
                backgroundColor: PALETTE.bg,
                border: `4px solid ${isRescuePhase ? PALETTE.green : PALETTE.red}`,
                borderRadius: 16,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 12,
                transform: isRescuePhase
                  ? `scale(${0.92 + 0.14 * rescuePop})`
                  : `scale(${1 + 0.04 * alarmPulse})`,
                boxShadow: isRescuePhase
                  ? `0 0 32px rgba(34, 197, 94, ${0.45 * rescuePop})`
                  : `0 0 28px rgba(239, 68, 68, ${0.35 + 0.35 * alarmPulse})`,
              }}
            >
              <PixelMolecule
                cells={LACTATE_PIXELS}
                color={isRescuePhase ? PALETTE.green : PALETTE.red}
                size={14}
              />
              <div
                style={{
                  fontSize: 28,
                  color: isRescuePhase ? PALETTE.green : PALETTE.red,
                }}
              >
                {isRescuePhase ? "LACTATE" : "LACTIC ACID"}
              </div>
              <div
                style={{
                  fontSize: 18,
                  color: isRescuePhase ? PALETTE.gold : PALETTE.red,
                }}
              >
                {isRescuePhase ? "SAVES YOUR SET" : "MYTH ALARM"}
              </div>
            </div>
          </div>

          {/* Animated Pixel Conveyor Belt Track */}
          <div
            style={{
              height: 36,
              backgroundColor: PALETTE.bg,
              border: `3px solid ${PALETTE.textMuted}`,
              borderRadius: 8,
              overflow: "hidden",
              position: "relative",
            }}
          >
            <svg width={820} height={36} style={{ shapeRendering: "crispEdges" }}>
              {Array.from({ length: 26 }).map((_, i) => (
                <rect
                  key={i}
                  x={i * 36 - beltOffset}
                  y={6}
                  width={18}
                  height={18}
                  fill={isRescuePhase ? PALETTE.green : isAlarmPhase ? PALETTE.red : PALETTE.cyan}
                  opacity={0.85}
                />
              ))}
            </svg>
          </div>
        </div>

        {/* LAYER 3: Bottom NAD+ Rescue Gauge Bar */}
        <div
          style={{
            backgroundColor: PALETTE.surface,
            border: `3px solid ${PALETTE.cyan}`,
            borderRadius: 16,
            padding: "20px 26px",
            display: "flex",
            flexDirection: "column",
            gap: 14,
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <Zap size={28} color={PALETTE.cyan} fill={PALETTE.cyan} />
              <span style={{ fontSize: 28, color: PALETTE.textPrimary }}>
                NAD+ FUEL BUFFER
              </span>
            </div>
            <span
              style={{
                fontSize: 28,
                color: isRescuePhase ? PALETTE.green : isAlarmPhase ? PALETTE.red : PALETTE.cyan,
              }}
            >
              {Math.round(nadPercent)}% {isRescuePhase ? "RECYCLED" : isAlarmPhase ? "LOW" : "ACTIVE"}
            </span>
          </div>

          <div
            style={{
              height: 34,
              backgroundColor: PALETTE.bg,
              border: `3px solid ${PALETTE.textMuted}`,
              borderRadius: 10,
              padding: 4,
              overflow: "hidden",
            }}
          >
            <div
              style={{
                height: "100%",
                width: `${nadPercent}%`,
                backgroundColor: isRescuePhase ? PALETTE.green : isAlarmPhase ? PALETTE.red : PALETTE.cyan,
                borderRadius: 6,
              }}
            />
          </div>
        </div>
      </div>

      {/* SUBTITLE ZONE: strictly y=1220..1540 */}
      <KineticSubtitles currentSec={currentSec} frame={frame} fps={fps} />
    </AbsoluteFill>
  );
};

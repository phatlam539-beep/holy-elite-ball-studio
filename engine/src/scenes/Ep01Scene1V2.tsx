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
const RESCUE_FRAME = 72; // 2.40s — "Lactate" onset
const ALARM_FRAME = 37; // 1.23s — "lactic acid" onset

type WordTiming = { word: string; start: number; end: number };
const WORDS: WordTiming[] = timing.words;

function getWordColor(raw: string): string {
  const clean = raw.toLowerCase().replace(/[^a-z]/g, "");
  if (clean === "lactic" || clean === "acid") return PALETTE.red;
  if (clean === "lactate") return PALETTE.green;
  return PALETTE.textPrimary;
}

/** 16-bit pixel-art cutaway scene rendered on a crisp 270x480 logical grid (scaled 4x = 1080x1920). */
const PixelCutawayCanvas: React.FC<{
  frame: number;
  isAlarm: boolean;
  isRescue: boolean;
  rescuePop: number;
}> = ({ frame, isAlarm, isRescue, rescuePop }) => {
  const flow = (frame * 2.2) % 24;
  const pulse = Math.sin(frame * 0.35);
  const shockRadius = isRescue
    ? interpolate(frame - RESCUE_FRAME, [0, 14], [4, 78], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;
  const shockOpacity = isRescue
    ? interpolate(frame - RESCUE_FRAME, [0, 4, 14], [0, 0.95, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;

  // 270x480 logical pixel space -> 4x integer scale = 1080x1920
  return (
    <svg
      width={1080}
      height={1920}
      viewBox="0 0 270 480"
      style={{
        position: "absolute",
        inset: 0,
        imageRendering: "pixelated",
        shapeRendering: "crispEdges",
      }}
    >
      <defs>
        {/* Ordered 2x2 pixel dithering patterns using strictly the 8-color palette */}
        <pattern id="ditherCrimson" width="2" height="2" patternUnits="userSpaceOnUse">
          <rect width="2" height="2" fill={PALETTE.surface} />
          <rect x="0" y="0" width="1" height="1" fill={PALETTE.red} />
          <rect x="1" y="1" width="1" height="1" fill={PALETTE.red} />
        </pattern>
        <pattern id="ditherCyan" width="2" height="2" patternUnits="userSpaceOnUse">
          <rect width="2" height="2" fill={PALETTE.surface} />
          <rect x="0" y="0" width="1" height="1" fill={PALETTE.cyan} />
        </pattern>
        <pattern id="ditherGreen" width="2" height="2" patternUnits="userSpaceOnUse">
          <rect width="2" height="2" fill={PALETTE.surface} />
          <rect x="0" y="0" width="1" height="1" fill={PALETTE.green} />
          <rect x="1" y="1" width="1" height="1" fill={PALETTE.green} />
        </pattern>
        <pattern id="ditherVoid" width="12" height="12" patternUnits="userSpaceOnUse">
          <path d="M 12 0 L 0 0 0 12" fill="none" stroke={PALETTE.surface} strokeWidth="0.6" />
          <rect x="0" y="0" width="1" height="1" fill={PALETTE.surface} />
        </pattern>
      </defs>

      {/* Deep studio void backdrop */}
      <rect width="270" height="480" fill={PALETTE.bg} />
      <rect width="270" height="480" fill="url(#ditherVoid)" />

      {/* Striated Skeletal Muscle Wall Cutaway (y = 148..322 in logical 270x480 -> y=592..1288) */}
      {/* Outer sarcolemma dark outline */}
      <rect x="12" y="148" width="218" height="168" fill={PALETTE.bg} />
      {/* Muscle tissue base + cel-shaded crimson rim */}
      <rect x="14" y="150" width="214" height="164" fill={PALETTE.surface} />
      <rect x="14" y="150" width="214" height="18" fill={PALETTE.red} opacity={0.85} />
      <rect x="14" y="168" width="214" height="6" fill="url(#ditherCrimson)" />
      <rect x="14" y="294" width="214" height="20" fill={PALETTE.red} opacity={0.8} />
      <rect x="14" y="288" width="214" height="6" fill="url(#ditherCrimson)" />

      {/* Z-disc vertical muscle striations with pixel dithering */}
      {[34, 74, 114, 154, 194].map((zx, i) => (
        <g key={i}>
          <rect x={zx} y="150" width="2" height="18" fill={PALETTE.bg} />
          <rect x={zx + 2} y="152" width="1" height="14" fill={PALETTE.gold} opacity={0.65} />
          <rect x={zx} y="294" width="2" height="20" fill={PALETTE.bg} />
          <rect x={zx + 2} y="296" width="1" height="16" fill={PALETTE.gold} opacity={0.55} />
        </g>
      ))}

      {/* Inner Cytoplasm Metabolic Lumen */}
      <rect x="16" y="174" width="210" height="114" fill={PALETTE.bg} />
      <rect x="18" y="176" width="206" height="110" fill={PALETTE.surface} opacity={0.75} />
      <rect x="18" y="176" width="206" height="16" fill="url(#ditherCyan)" opacity={0.55} />

      {/* Metabolic Track Channel (GLUCOSE -> PYRUVATE -> LACTATE) */}
      <rect x="22" y="218" width="198" height="26" fill={PALETTE.bg} />
      <rect x="23" y="219" width="196" height="24" fill={PALETTE.surface} />
      {/* Animated stepped conveyor pixels */}
      {Array.from({ length: 16 }).map((_, idx) => {
        const px = 26 + ((idx * 14 + Math.floor(flow)) % 188);
        return (
          <rect
            key={idx}
            x={px}
            y={229}
            width={5}
            height={4}
            fill={isRescue ? PALETTE.green : isAlarm ? PALETTE.red : PALETTE.cyan}
            opacity={0.9}
          />
        );
      })}

      {/* Node 1: Pixel-shaded GLUCOSE Hexagon (x=30..64, y=206..254) */}
      <g>
        <rect x="28" y="204" width="38" height="44" fill={PALETTE.bg} />
        <rect x="30" y="206" width="34" height="40" fill={PALETTE.surface} />
        <rect x="30" y="206" width="34" height="4" fill={PALETTE.cyan} />
        {/* 6-carbon shaded pixel ring */}
        <rect x="41" y="214" width="12" height="3" fill={PALETTE.cyan} />
        <rect x="37" y="217" width="4" height="10" fill={PALETTE.cyan} />
        <rect x="53" y="217" width="4" height="10" fill={PALETTE.textPrimary} />
        <rect x="41" y="227" width="12" height="3" fill={PALETTE.cyan} />
        <rect x="44" y="219" width="6" height="6" fill="url(#ditherCyan)" />
      </g>

      {/* Node 2: Pixel-shaded PYRUVATE Split Junction (x=98..134, y=204..248) */}
      <g>
        <rect x="96" y="204" width="40" height="44" fill={PALETTE.bg} />
        <rect x="98" y="206" width="36" height="40" fill={PALETTE.surface} />
        <rect x="98" y="206" width="36" height="4" fill={PALETTE.textPrimary} />
        {/* 3-carbon cluster with highlight + shadow */}
        <rect x="108" y="216" width="16" height="12" fill={PALETTE.textPrimary} />
        <rect x="108" y="225" width="16" height="3" fill={PALETTE.textMuted} />
        <rect x="110" y="217" width="4" height="3" fill={PALETTE.cyan} />
      </g>

      {/* Node 3: Mitochondrial / LDH Junction -> Red H+ Alarm OR Green LACTATE Rescue Lock */}
      <g transform={`translate(178, 226) scale(${isRescue ? 0.92 + 0.14 * rescuePop : 1}) translate(-178, -226)`}>
        {/* Outer Mitochondrion / Rescue Capsule */}
        <rect x="154" y="198" width="58" height="58" fill={PALETTE.bg} />
        <rect
          x="156"
          y="200"
          width="54"
          height="54"
          fill={isRescue ? PALETTE.surface : PALETTE.surface}
        />
        {/* Dithered shaded rim */}
        <rect
          x="156"
          y="200"
          width="54"
          height="6"
          fill={isRescue ? PALETTE.green : PALETTE.red}
        />
        <rect
          x="156"
          y="206"
          width="54"
          height="4"
          fill={isRescue ? "url(#ditherGreen)" : "url(#ditherCrimson)"}
        />

        {/* Core Molecule */}
        {isRescue ? (
          <>
            <rect x="171" y="216" width="24" height="22" fill={PALETTE.green} />
            <rect x="173" y="218" width="8" height="5" fill={PALETTE.textPrimary} />
            <rect x="171" y="233" width="24" height="5" fill={PALETTE.bg} opacity={0.45} />
            {/* Rescue shield pixel tick */}
            <rect x="177" y="225" width="4" height="4" fill={PALETTE.gold} />
            <rect x="181" y="228" width="4" height="4" fill={PALETTE.gold} />
            <rect x="185" y="222" width="6" height="6" fill={PALETTE.gold} />
          </>
        ) : (
          <>
            <rect x="171" y="216" width="24" height="22" fill={PALETTE.red} />
            <rect x="174" y="219" width="6" height="4" fill={PALETTE.gold} />
            {/* Reticle warning corners (v3 style) */}
            <rect x="160" y="208" width="7" height="2" fill={PALETTE.textPrimary} opacity={0.6 + 0.4 * pulse} />
            <rect x="160" y="208" width="2" height="7" fill={PALETTE.textPrimary} opacity={0.6 + 0.4 * pulse} />
            <rect x="199" y="208" width="7" height="2" fill={PALETTE.textPrimary} opacity={0.6 + 0.4 * pulse} />
            <rect x="204" y="208" width="2" height="7" fill={PALETTE.textPrimary} opacity={0.6 + 0.4 * pulse} />
            <rect x="160" y="244" width="7" height="2" fill={PALETTE.textPrimary} opacity={0.6 + 0.4 * pulse} />
            <rect x="160" y="239" width="2" height="7" fill={PALETTE.textPrimary} opacity={0.6 + 0.4 * pulse} />
            <rect x="199" y="244" width="7" height="2" fill={PALETTE.textPrimary} opacity={0.6 + 0.4 * pulse} />
            <rect x="204" y="239" width="2" height="7" fill={PALETTE.textPrimary} opacity={0.6 + 0.4 * pulse} />
          </>
        )}
      </g>

      {/* Expanding Pixel Shockwave Ring on Rescue Lock (v2 burst transition style) */}
      {shockOpacity > 0 && (
        <circle
          cx="183"
          cy="227"
          r={shockRadius}
          fill="none"
          stroke={PALETTE.gold}
          strokeWidth="2"
          opacity={shockOpacity}
        />
      )}

      {/* Animated Floating Ions: Red H+ sparks in Beat 1 -> Gold ATP Tokens launching in Beat 2 */}
      {[0, 1, 2, 3].map((i) => {
        const t = ((frame + i * 11) % 36) / 36;
        const px = 48 + i * 44;
        const py = isRescue
          ? Math.round(202 - t * 28)
          : Math.round(188 + Math.sin(frame * 0.25 + i) * 6);
        return isRescue ? (
          <g key={i}>
            {/* Pixel Gold ATP Coin with white specular highlight */}
            <rect x={px - 1} y={py - 1} width="14" height="10" fill={PALETTE.bg} />
            <rect x={px} y={py} width="12" height="8" fill={PALETTE.gold} />
            <rect x={px + 1} y={py + 1} width="3" height="2" fill={PALETTE.textPrimary} />
          </g>
        ) : (
          <g key={i}>
            {/* H+ acid spark */}
            <rect x={px} y={py} width="6" height="6" fill={PALETTE.red} opacity={0.85} />
            <rect x={px + 2} y={py + 2} width="2" height="2" fill={PALETTE.gold} />
          </g>
        );
      })}

      {/* Stepped Diagonal Pixel Pointer Callouts (v1/v2 signature!) */}
      {/* Pointer 1: GLUCOSE */}
      <line x1="47" y1="205" x2="38" y2="185" stroke={PALETTE.bg} strokeWidth="2.2" />
      <line x1="47" y1="205" x2="38" y2="185" stroke={PALETTE.textPrimary} strokeWidth="1" />
      <rect x="46" y="204" width="3" height="3" fill={PALETTE.cyan} />

      {/* Pointer 2: PYRUVATE */}
      <line x1="116" y1="247" x2="106" y2="270" stroke={PALETTE.bg} strokeWidth="2.2" />
      <line x1="116" y1="247" x2="106" y2="270" stroke={PALETTE.textPrimary} strokeWidth="1" />
      <rect x="115" y="246" width="3" height="3" fill={PALETTE.textPrimary} />

      {/* Pointer 3: LACTIC ACID (alarm) -> LACTATE (rescue) */}
      <line x1="183" y1="256" x2="174" y2="273" stroke={PALETTE.bg} strokeWidth="2.2" />
      <line x1="183" y1="256" x2="174" y2="273" stroke={PALETTE.textPrimary} strokeWidth="1" />
      <rect x="182" y="254" width="3" height="3" fill={isRescue ? PALETTE.green : PALETTE.red} />
    </svg>
  );
};

export const Ep01Scene1V2: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentSec = frame / fps;

  const isAlarm = frame >= ALARM_FRAME && frame < RESCUE_FRAME;
  const isRescue = frame >= RESCUE_FRAME;

  const rescuePop = spring({
    fps,
    frame: Math.max(0, frame - RESCUE_FRAME),
    config: { damping: 11, stiffness: 240, mass: 0.65 },
  });

  const bannerIn = spring({
    fps,
    frame,
    config: { damping: 14, stiffness: 200 },
  });

  const nadPct = isRescue
    ? Math.round(interpolate(rescuePop, [0, 1], [24, 96]))
    : Math.round(
        interpolate(frame, [0, 30, ALARM_FRAME, RESCUE_FRAME - 1], [72, 60, 38, 24], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      );

  const filledBars = Math.max(1, Math.round((nadPct / 100) * 10));
  const showSecondClause = currentSec >= 2.22;
  const activeWords = showSecondClause ? WORDS.slice(6) : WORDS.slice(0, 6);

  return (
    <AbsoluteFill style={{ backgroundColor: PALETTE.bg, fontFamily: FONT_FAMILY }}>
      {/* Audio Mix */}
      <Audio src={staticFile("audio/ep01_scene1_voice.wav")} volume={1.0} />
      <Sequence from={0} durationInFrames={15}>
        <Audio src={staticFile("audio/whoosh.wav")} volume={0.42} />
      </Sequence>
      <Sequence from={RESCUE_FRAME} durationInFrames={12}>
        <Audio src={staticFile("audio/success.wav")} volume={0.5} />
      </Sequence>

      {/* LAYER 1 & 2: Full-Canvas 16-Bit Pixel Cutaway */}
      <PixelCutawayCanvas
        frame={frame}
        isAlarm={isAlarm}
        isRescue={isRescue}
        rescuePop={rescuePop}
      />

      {/* TOP TELEMETRY STRIP (y=185..270, right 140px safe: left=48, width=890 -> 938 <= 940) */}
      <div
        style={{
          position: "absolute",
          top: 185,
          left: 48,
          width: 890,
          height: 84,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 14,
        }}
      >
        {/* Left Mode Pill (v2: 16x SLOWER style) */}
        <div
          style={{
            backgroundColor: isRescue ? PALETTE.green : PALETTE.gold,
            color: PALETTE.bg,
            border: `4px solid ${PALETTE.bg}`,
            boxShadow: `4px 4px 0 ${PALETTE.surface}`,
            padding: "10px 18px",
            fontSize: 28,
            letterSpacing: 1,
            whiteSpace: "nowrap",
          }}
        >
          {isRescue ? "RESCUE ON" : "MYTH CHECK"}
        </div>

        {/* Center Segmented Pixel Bar */}
        <div
          style={{
            flex: 1,
            height: 68,
            backgroundColor: PALETTE.surface,
            border: `4px solid ${PALETTE.bg}`,
            boxShadow: `4px 4px 0 ${PALETTE.bg}`,
            display: "flex",
            alignItems: "flex-end",
            justifyContent: "center",
            gap: 8,
            padding: "10px 14px",
          }}
        >
          {Array.from({ length: 10 }).map((_, idx) => {
            const active = idx < filledBars;
            const barH = 16 + idx * 3;
            return (
              <div
                key={idx}
                style={{
                  width: 14,
                  height: barH,
                  backgroundColor: active
                    ? isRescue
                      ? PALETTE.green
                      : isAlarm
                      ? PALETTE.red
                      : PALETTE.cyan
                    : PALETTE.bg,
                  border: `2px solid ${PALETTE.bg}`,
                }}
              />
            );
          })}
        </div>

        {/* Right Digital LCD Counter (v2: MOTOR RPM 00960 style) */}
        <div
          style={{
            backgroundColor: PALETTE.gold,
            border: `4px solid ${PALETTE.bg}`,
            boxShadow: `4px 4px 0 ${PALETTE.surface}`,
            padding: "6px 10px",
            display: "flex",
            alignItems: "center",
            gap: 10,
          }}
        >
          <div style={{ fontSize: 18, lineHeight: 1.05, color: PALETTE.bg }}>
            <div>NAD+</div>
            <div>LEVEL</div>
          </div>
          <div
            style={{
              backgroundColor: isRescue ? PALETTE.green : PALETTE.bg,
              color: isRescue ? PALETTE.bg : isAlarm ? PALETTE.red : PALETTE.cyan,
              border: `3px solid ${PALETTE.bg}`,
              padding: "6px 12px",
              fontSize: 30,
              letterSpacing: 1.5,
              minWidth: 112,
              textAlign: "center",
            }}
          >
            {String(nadPct).padStart(4, "0")}%
          </div>
        </div>
      </div>

      {/* HAZARD-STRIPED HOOK BANNER + SUB-RIBBON (y=295..465, left=76, width=828 -> 904 <= 940) */}
      <div
        style={{
          position: "absolute",
          top: 298,
          left: 76,
          width: 828,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          transform: `translateY(${(1 - bannerIn) * -18}px)`,
        }}
      >
        {/* Main Hazard Banner */}
        <div
          style={{
            width: "100%",
            height: 108,
            backgroundColor: PALETTE.textPrimary,
            border: `5px solid ${PALETTE.bg}`,
            boxShadow: `6px 6px 0 ${PALETTE.bg}`,
            display: "flex",
            alignItems: "stretch",
            justifyContent: "space-between",
            overflow: "hidden",
          }}
        >
          {/* Left Hazard Stripes */}
          <div
            style={{
              width: 34,
              backgroundImage: `repeating-linear-gradient(-45deg, ${PALETTE.gold}, ${PALETTE.gold} 10px, ${PALETTE.bg} 10px, ${PALETTE.bg} 20px)`,
              borderRight: `4px solid ${PALETTE.bg}`,
            }}
          />
          <div
            style={{
              flex: 1,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: 48,
              letterSpacing: 0.5,
              color: PALETTE.bg,
            }}
          >
            <span>NOT&nbsp;</span>
            <span style={{ color: isRescue ? PALETTE.green : PALETTE.red }}>
              {isRescue ? "A WASTE PRODUCT" : "LACTIC ACID!"}
            </span>
          </div>
          {/* Right Hazard Stripes */}
          <div
            style={{
              width: 34,
              backgroundImage: `repeating-linear-gradient(-45deg, ${PALETTE.gold}, ${PALETTE.gold} 10px, ${PALETTE.bg} 10px, ${PALETTE.bg} 20px)`,
              borderLeft: `4px solid ${PALETTE.bg}`,
            }}
          />
        </div>

        {/* Sub-Ribbon (v2: crimson bar right below hazard banner) */}
        <div
          style={{
            marginTop: 10,
            backgroundColor: isRescue ? PALETTE.green : PALETTE.red,
            color: isRescue ? PALETTE.bg : PALETTE.textPrimary,
            border: `4px solid ${PALETTE.bg}`,
            boxShadow: `4px 4px 0 ${PALETTE.bg}`,
            padding: "8px 24px",
            fontSize: 25,
            letterSpacing: 1.2,
          }}
        >
          {isRescue ? "FACT: LACTATE RECYCLES NAD+" : "MYTH: CAUSES THE BURN"}
        </div>
      </div>

      {/* CALLOUT TAGS OVER CUTAWAY (pixel tags anchored to pointer lines, x <= 900) */}
      <div
        style={{
          position: "absolute",
          top: 702,
          left: 80,
          backgroundColor: PALETTE.bg,
          border: `3px solid ${PALETTE.cyan}`,
          color: PALETTE.cyan,
          padding: "4px 12px",
          fontSize: 22,
        }}
      >
        GLUCOSE
      </div>
      <div
        style={{
          position: "absolute",
          top: 1082,
          left: 340,
          backgroundColor: PALETTE.bg,
          border: `3px solid ${PALETTE.textPrimary}`,
          color: PALETTE.textPrimary,
          padding: "4px 12px",
          fontSize: 22,
        }}
      >
        PYRUVATE
      </div>
      <div
        style={{
          position: "absolute",
          top: 1094,
          left: 592,
          backgroundColor: PALETTE.bg,
          border: `3px solid ${isRescue ? PALETTE.green : PALETTE.red}`,
          color: isRescue ? PALETTE.green : PALETTE.red,
          padding: "4px 14px",
          fontSize: 24,
        }}
      >
        {isRescue ? "LACTATE (+NAD+)" : "MYTH: LACTIC ACID"}
      </div>
      {isRescue && (
        <div
          style={{
            position: "absolute",
            top: 660,
            left: 615,
            backgroundColor: PALETTE.bg,
            border: `3px solid ${PALETTE.gold}`,
            color: PALETTE.gold,
            padding: "4px 12px",
            fontSize: 22,
            transform: `scale(${0.9 + 0.1 * rescuePop})`,
          }}
        >
          +ATP SAVED
        </div>
      )}

      {/* STROKE-OUTLINED KINETIC SUBTITLES (y=1290..1530, NO heavy SaaS card box) */}
      <div
        style={{
          position: "absolute",
          top: 1295,
          left: 60,
          width: 880,
          height: 235,
          display: "flex",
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
            gap: "12px 22px",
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
            const color = isSpoken ? getWordColor(w.word) : PALETTE.textMuted;

            return (
              <span
                key={`${w.word}-${idx}`}
                style={{
                  fontFamily: FONT_FAMILY,
                  fontSize: 54,
                  fontWeight: 900,
                  lineHeight: 1.18,
                  color,
                  display: "inline-block",
                  transform: `scale(${scale})`,
                  WebkitTextStroke: `3px ${PALETTE.bg}`,
                  paintOrder: "stroke fill",
                  textShadow: `0 5px 0 ${PALETTE.bg}, 0 8px 14px rgba(10,14,26,0.95)`,
                }}
              >
                {w.word}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

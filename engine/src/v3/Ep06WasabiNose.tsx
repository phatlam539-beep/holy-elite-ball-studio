import React, { useEffect, useRef } from "react";
import { AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { AmbientBioParticles2D } from "./AmbientBioParticles2D";
import { AnimeBackdrop2D } from "./AnimeBackdrop2D";
import { AnimeCamera2D } from "./AnimeCamera2D";
import { AnimeTransitionWipe } from "./AnimeTransitionWipe";
import { CinemaCaption } from "./CinemaCaption";
import { JP_PALETTE } from "./jpPalette";
import { MangaSfxStamp } from "./MangaSfxStamp";
import { PixelPillCallout } from "./PixelPillCallout";
import { AnimeCaption, FlowSeq } from "./pixelPrimitives";

/**
 * Ep 06 v4.2 (`ep06-wasabi-nose`) — Shonen Sushi Duel
 * Exact 22.000s / 528f @ 24fps, native 270x480 -> 4x nearest-neighbor 1080x1920.
 * Canvas 2D ONLY (zero WebGL, zero WarpTunnelCanvas, zero fractional scale, zero non-90° rotate).
 */
export const EP06_PLAN = {
  s1Start: 0,    s1Dur: 58,   // 0.00 - 2.42s  Cold Open (Veo #1: shock -> cry)
  s2Start: 58,   s2Dur: 62,   // 2.42 - 5.00s  Boss Wasabi (0cr plate + rumble + aura + 14f eye cut-in)
  s3Start: 120,  s3Dur: 106,  // 5.00 - 9.42s  Manga Chili Drop (Veo #2: heavy oil drops + sparks)
  s4Start: 226,  s4Dur: 120,  // 9.42 - 14.42s Vertical Wasabi Rocket (Veo #3: spheres + lightning)
  s5Start: 346,  s5Dur: 106,  // 14.42 - 18.83s Exhale Relief (Veo #4: 2f crimson impact + wind-lines)
  s6Start: 452,  s6Dur: 70,   // 18.83 - 21.75s Instant Karma (Veo #5: smug bite -> !! shock)
  whipStart: 522, whipDur: 4, // 21.75 - 21.92s 4f horizontal whip-pan into exact f000
  holdStart: 526, holdDur: 2, // 21.92 - 22.00s Exact clean ep06_shot1_frame0.png (LOOP_MAE < 2.0)
} as const;

const CREAM_WHITE = "#FFF9E6";
const LIME_AURA = "#A8FF3E";
const LIME_CORE = "#D8FF80";
const CRIMSON = "#E61E4D";

/** Full-bleed Flow sequence player sized 100%x100% so AnimeCamera2D never exposes backdrop margins. */
const CamFlowSeq: React.FC<{ basePath: string; folder: string; count: number }> = ({
  basePath,
  folder,
  count,
}) => {
  const f = useCurrentFrame();
  const idx = Math.min(count, Math.max(1, f + 1));
  return (
    <Img
      src={staticFile(`${basePath}/${folder}/f_${String(idx).padStart(3, "0")}.png`)}
      style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", imageRendering: "pixelated" }}
    />
  );
};

/**
 * Beat 2 Canvas 2D FX: 2px integer JoJo rumble + flanking shonen lime aura spikes (clear of center swirl!) +
 * 14f horizontal anime eye cut-in strip (local f18..f31) across mid-frame (0 video credits).
 */
const BossWasabiScene: React.FC = () => {
  const frame = useCurrentFrame();
  const auraRef = useRef<HTMLCanvasElement | null>(null);
  const stripRef = useRef<HTMLCanvasElement | null>(null);
  const width = 270;
  const height = 480;

  // 2px integer JoJo rumble stepped on 2s (zero fractional transform)
  const step = Math.floor(frame / 2);
  const rumbleSeq: ReadonlyArray<readonly [number, number]> = [
    [-2, 1], [2, -1], [-1, 2], [1, -2], [2, 1], [-2, -1],
  ];
  const [rx, ry] = rumbleSeq[step % rumbleSeq.length];

  // 14f horizontal anime eye cut-in strip (local f18..f31)
  const eyeActive = frame >= 18 && frame < 32;
  const eyeLocal = frame - 18;
  const eyeSlideX =
    eyeLocal === 0 ? -180 : eyeLocal === 1 ? -64 : eyeLocal === 12 ? 96 : eyeLocal === 13 ? 210 : 0;
  const eyeJitterY = eyeLocal >= 2 && eyeLocal <= 11 ? ((eyeLocal * 5) % 3) - 1 : 0;

  useEffect(() => {
    const canvas = auraRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // Sharp diagonal-outward shonen aura spikes strictly on LEFT & RIGHT flanks (never crossing the wasabi swirl!)
    const flanks = [
      { x: 18,  y: 356, dir: -1, tilt: -0.25, h: 128 },
      { x: 38,  y: 326, dir: -1, tilt: -0.18, h: 118 },
      { x: 56,  y: 288, dir: -1, tilt: -0.14, h: 98 },
      { x: 252, y: 344, dir: 1,  tilt: 0.25,  h: 122 },
      { x: 232, y: 306, dir: 1,  tilt: 0.18,  h: 112 },
      { x: 214, y: 274, dir: 1,  tilt: 0.14,  h: 94 },
    ];
    flanks.forEach((fk, i) => {
      const pulse = ((step + i) % 3) * 10;
      const h = fk.h + pulse;
      for (let dy = 0; dy < h; dy += 4) {
        const u = dy / h;
        const rowW = Math.max(2, Math.round(10 * (1 - u)));
        const px = Math.round(fk.x + dy * fk.tilt - rowW / 2);
        const py = Math.round(fk.y - dy);
        if (py < 150 || py >= height) continue;
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(px - 1, py, rowW + 2, 4);
        ctx.fillStyle = u > 0.58 ? LIME_CORE : LIME_AURA;
        ctx.fillRect(px, py, rowW, 4);
      }
    });
    // Crisp pulsing aura embers rising strictly on left/right outer halo
    for (let p = 0; p < 14; p++) {
      const leftSide = p % 2 === 0;
      const px = leftSide ? 12 + ((p * 19 + step * 5) % 44) : 214 + ((p * 17 + step * 5) % 44);
      const py = Math.round(370 - ((frame * 9 + p * 31) % 210));
      if (py < 152) continue;
      ctx.fillStyle = p % 3 === 0 ? JP_PALETTE.festivalGold : LIME_CORE;
      ctx.fillRect(px, py, 3, 6);
    }
  }, [frame, step]);

  useEffect(() => {
    const canvas = stripRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (!eyeActive) return;

    // Dramatic dark band framing the cut-in strip (tightly hugs y=162..322)
    ctx.fillStyle = JP_PALETTE.ink;
    ctx.globalAlpha = eyeLocal === 0 || eyeLocal === 13 ? 0.42 : 0.72;
    ctx.fillRect(0, 162, width, 160);
    ctx.globalAlpha = 1;

    for (let i = 0; i < 12; i++) {
      const sy = i % 2 === 0 ? 166 + (i % 2) * 3 : 313 + (i % 2) * 3;
      const sx = ((i * 53 + frame * 36) % (width + 60)) - 30;
      ctx.fillStyle = i % 3 === 0 ? JP_PALETTE.festivalGold : CREAM_WHITE;
      ctx.fillRect(Math.round(sx), sy, 28 + (i % 3) * 14, 2);
    }
  }, [eyeActive, eyeLocal, frame]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", overflow: "hidden" }}>
      <Img
        src={staticFile("ep06/ep06_s2_boss_wasabi.png")}
        style={{
          position: "absolute",
          left: rx - 2,
          top: ry - 2,
          width: "102%",
          height: "102%",
          imageRendering: "pixelated",
        }}
      />
      <canvas
        ref={auraRef}
        width={width}
        height={height}
        style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", imageRendering: "pixelated", pointerEvents: "none", zIndex: 5 }}
      />
      <canvas
        ref={stripRef}
        width={width}
        height={height}
        style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", imageRendering: "pixelated", pointerEvents: "none", zIndex: 12 }}
      />
      {eyeActive ? (
        <div
          style={{
            position: "absolute",
            left: eyeSlideX,
            top: 174 + eyeJitterY,
            width: 270,
            height: 136,
            backgroundColor: JP_PALETTE.ink,
            paddingTop: 4,
            paddingBottom: 4,
            boxSizing: "border-box",
            zIndex: 14,
            pointerEvents: "none",
          }}
        >
          <div style={{ position: "absolute", left: 0, top: 2, width: 270, height: 2, backgroundColor: CREAM_WHITE }} />
          <div style={{ position: "absolute", left: 0, bottom: 2, width: 270, height: 2, backgroundColor: CREAM_WHITE }} />
          <Img
            src={staticFile("ep06/ep06_s2_eye_strip.png")}
            style={{ position: "absolute", left: 0, top: 4, width: 270, height: 128, imageRendering: "pixelated" }}
          />
        </div>
      ) : null}
    </div>
  );
};

/**
 * Beat 5 Canvas 2D entry FX: 2f full-bleed crimson/cream manga impact flash + radial shūchūsen
 * layered strictly BELOW captions (zIndex 16 < 26).
 */
const CrimsonImpactFlash2F: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const ref = useRef<HTMLCanvasElement | null>(null);
  const decayFrames = 5;
  const active = frame >= 0 && frame < decayFrames;

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (!active) return;

    const cx = 135;
    const cy = 248;

    // 2f full-bleed crimson/cream manga impact flash
    if (frame === 0) {
      ctx.fillStyle = CREAM_WHITE;
      ctx.globalAlpha = 0.88;
      ctx.fillRect(0, 0, width, height);
    } else if (frame === 1) {
      ctx.fillStyle = CRIMSON;
      ctx.globalAlpha = 0.72;
      ctx.fillRect(0, 0, width, height);
    }

    // Radial shūchūsen speed lines snapping outward
    const rays = 32;
    const innerR = 46 + frame * 20;
    const outerR = Math.round(Math.hypot(width, height));
    ctx.globalAlpha = frame < 2 ? 0.96 : Math.max(0, 0.75 - frame * 0.22);
    for (let i = 0; i < rays; i++) {
      const ang = (i / rays) * Math.PI * 2 + ((i * 13 + frame * 7) % 7) * 0.03;
      const cos = Math.cos(ang);
      const sin = Math.sin(ang);
      ctx.fillStyle = frame === 0 ? CRIMSON : frame === 1 ? JP_PALETTE.ink : i % 2 === 0 ? JP_PALETTE.festivalGold : CREAM_WHITE;
      for (let r = innerR; r < outerR; r += 3) {
        const px = Math.round(cx + cos * r);
        const py = Math.round(cy + sin * r);
        if (px < 0 || px >= width || py < 0 || py >= height) continue;
        ctx.fillRect(px, py, r > innerR + 40 ? 2 : 1, r > innerR + 40 ? 2 : 1);
      }
    }
    ctx.globalAlpha = 1;
  }, [active, frame, width, height]);

  return (
    <canvas
      ref={ref}
      width={width}
      height={height}
      style={{ position: "absolute", left: 0, top: 0, width, height, pointerEvents: "none", imageRendering: "pixelated", zIndex: 16 }}
    />
  );
};

/**
 * Beat 5 Canvas 2D hard-edged white pixel anime exhale wind-line strokes (ZERO blurry smoke/mist!).
 * Fires cleanly during Jay's wide-open exhale (local f44..f74).
 */
const PixelExhaleWindLines: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const ref = useRef<HTMLCanvasElement | null>(null);
  const start = 48;
  const end = 76;
  const active = frame >= start && frame < end;

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);
    if (!active) return;

    const dt = frame - start;
    // Open mouth center in Dutch-angle Beat 5 close-up (local f48..f75)
    const mx = 114;
    const my = 278;
    const lanes = [
      { dy: -10, slope: -0.22, len: 64, delay: 0 },
      { dy: 0,   slope: -0.04, len: 82, delay: 1 },
      { dy: 10,  slope: 0.14,  len: 74, delay: 2 },
      { dy: 20,  slope: 0.28,  len: 58, delay: 3 },
      { dy: -4,  slope: -0.14, len: 52, delay: 4 },
    ];
    for (let i = 0; i < lanes.length; i++) {
      const ln = lanes[i];
      const phase = ((dt - ln.delay) % 10 + 10) % 10;
      if (dt < ln.delay) continue;
      const push = phase * 11;
      const segLen = Math.max(14, Math.round(ln.len - phase * 3));
      const x0 = Math.round(mx - push - segLen);
      const y0 = Math.round(my + ln.dy - push * ln.slope);
      // Hard-edged pixel ribbon with crisp ink casing + bold white/cyan core (zero blur!)
      for (let s = 0; s < segLen; s += 2) {
        const px = x0 + s;
        const py = Math.round(y0 + s * ln.slope + Math.round(Math.sin(s * 0.12 + dt * 0.9) * 1.6));
        if (px < -4 || px >= width + 4 || py < 148 || py >= height) continue;
        ctx.fillStyle = JP_PALETTE.ink;
        ctx.fillRect(px, py - 1, 2, 5);
        ctx.fillStyle = i % 2 === 0 ? CREAM_WHITE : JP_PALETTE.crispWhite;
        ctx.fillRect(px, py, 2, 3);
      }
      const tx = x0 - 4;
      const ty = Math.round(y0 + ln.dy * 0.05);
      if (tx >= 0 && tx < width && ty >= 150) {
        ctx.fillStyle = JP_PALETTE.electricCyan;
        ctx.fillRect(tx, ty, 4, 2);
      }
    }
  }, [active, frame, width, height]);

  return (
    <canvas
      ref={ref}
      width={width}
      height={height}
      style={{ position: "absolute", left: 0, top: 0, width, height, pointerEvents: "none", imageRendering: "pixelated", zIndex: 15 }}
    />
  );
};

/**
 * Beat 6 -> f000 Transition: 4-frame integer horizontal WHIP-PAN directly from Shot 5 last frame
 * into exact `ep06_shot1_frame0.png`, ZERO black frame, ZERO Bayer face-morph clone.
 */
const WhipPanToFrame0: React.FC = () => {
  const frame = useCurrentFrame(); // 0..3
  const { width, height } = useVideoConfig();
  const offsets = [-68, -136, -204, -252];
  const xOut = offsets[Math.min(offsets.length - 1, frame)];
  const xIn = width + xOut;

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden", backgroundColor: CREAM_WHITE }}>
      <Img
        src={staticFile("ep06/shot5/f_070.png")}
        style={{ position: "absolute", left: xOut, top: 0, width, height, imageRendering: "pixelated" }}
      />
      <Img
        src={staticFile("ep06/ep06_shot1_frame0.png")}
        style={{ position: "absolute", left: xIn, top: 0, width, height, imageRendering: "pixelated" }}
      />
      {/* Crisp stepped horizontal whip-pan speed lines (Canvas-free pure integer pixel bars) */}
      {[42, 108, 174, 240, 312, 384, 438].map((ly, i) => (
        <div
          key={ly}
          style={{
            position: "absolute",
            left: Math.round(((i * 47 + frame * 72) % 270) - 40),
            top: ly,
            width: 88 + (i % 3) * 34,
            height: i % 2 === 0 ? 3 : 2,
            backgroundColor: i % 3 === 0 ? JP_PALETTE.festivalGold : CREAM_WHITE,
            borderTop: `1px solid ${JP_PALETTE.ink}`,
            pointerEvents: "none",
          }}
        />
      ))}
    </div>
  );
};

export const Ep06WasabiNose: React.FC = () => {
  const P = EP06_PLAN;
  return (
    <AbsoluteFill style={{ backgroundColor: JP_PALETTE.sunCream, overflow: "hidden", imageRendering: "pixelated" }}>
      {/* ==================== BEAT 1 (0.00 - 2.42s, f000-f057): Cold Open ==================== */}
      <Sequence from={P.s1Start} durationInFrames={P.s1Dur}>
        <AnimeBackdrop2D mood="sunburstPop" colorA={JP_PALETTE.festivalGold} colorB={CREAM_WHITE} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          {/* Exact raw 270x480 alignment on f000..f057 (subtle off-center framing ONLY after f000 so loop matches!) */}
          <FlowSeq basePath="ep06" folder="shot1" count={P.s1Dur} />
        </div>
      </Sequence>
      <Sequence from={P.s1Start} durationInFrames={P.s1Dur}>
        <AnimeCaption
          lines={[[{ text: "WHY " }, { text: "WASABI", color: "#15803D" }], [{ text: "HITS YOUR " }, { text: "NOSE.", color: "#C81E4C" }]]}
          y={68}
          baseSize={13}
          skipPopOnFrame0={true}
          polarity="brightBg"
        />
      </Sequence>
      <Sequence from={P.s1Start + 2} durationInFrames={54}>
        <MangaSfxStamp
          text="ツーン!!"
          x={182}
          y={162}
          size="lg"
          color={JP_PALETTE.festivalGold}
          rimColor={CRIMSON}
          stepX={4}
          stepY={26}
          jitter={2}
        />
      </Sequence>

      {/* ==================== BEAT 2 (2.42 - 5.00s, f058-f119): 0cr Boss Wasabi + Eye Cut-In ==================== */}
      <Sequence from={P.s2Start} durationInFrames={P.s2Dur}>
        <AnimeBackdrop2D mood="screentoneHalftone" colorA={JP_PALETTE.skyPop} colorB={JP_PALETTE.electricCyan} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="zoomPunch" durationFrames={P.s2Dur} punchAt={0} shakePx={3}>
            <BossWasabiScene />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="shutterFlash" durationFrames={2} accentColor={LIME_AURA} />
      </Sequence>
      <Sequence from={P.s2Start + 2} durationInFrames={P.s2Dur - 2}>
        <CinemaCaption
          text={"NOT EVEN HOT.\nA GAS TRAP."}
          y={72}
          fontSize={13}
          polarity="brightBg"
          showRibbon={true}
          color={JP_PALETTE.ink}
        />
      </Sequence>
      <Sequence from={P.s2Start + 4} durationInFrames={P.s2Dur - 6}>
        <MangaSfxStamp
          text="ゴゴゴ"
          x={22}
          y={164}
          size="lg"
          color={JP_PALETTE.softLilac}
          rimColor={CREAM_WHITE}
          stepX={12}
          stepY={26}
          jitter={2}
        />
      </Sequence>

      {/* ==================== BEAT 3 (5.00 - 9.42s, f120-f225): Manga Chili Drop ==================== */}
      <Sequence from={P.s3Start} durationInFrames={P.s3Dur}>
        <AnimeBackdrop2D mood="screentoneHalftone" colorA={CREAM_WHITE} colorB={JP_PALETTE.peachPop} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="tiltDown" durationFrames={P.s3Dur}>
            <CamFlowSeq basePath="ep06" folder="shot2" count={P.s3Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="whipRibbon" durationFrames={4} color={JP_PALETTE.ink} accentColor={CRIMSON} />
      </Sequence>
      <Sequence from={P.s3Start + 3} durationInFrames={P.s3Dur - 3}>
        <AnimeCaption
          lines={[[{ text: "CHILI IS " }, { text: "HEAVY OIL.", color: "#B91C1C" }], [{ text: "STICKS TO TONGUE." }]]}
          y={70}
          baseSize={12}
          polarity="brightBg"
        />
      </Sequence>
      <Sequence from={P.s3Start + 18} durationInFrames={52}>
        <MangaSfxStamp
          text="ドスン!!"
          x={108}
          y={156}
          size="md"
          color={CRIMSON}
          rimColor={JP_PALETTE.festivalGold}
          stepX={20}
          stepY={-4}
          jitter={2}
        />
      </Sequence>
      <Sequence from={P.s3Start + 22} durationInFrames={76}>
        <PixelPillCallout
          label="HEAVY OIL (305)"
          x={18}
          y={202}
          targetX={148}
          targetY={276}
          accentColor={CRIMSON}
          fontSize={7}
        />
      </Sequence>
      <Sequence from={P.s3Start + 36} durationInFrames={62}>
        <PixelPillCallout
          label="STICKS TO TONGUE"
          x={18}
          y={346}
          targetX={152}
          targetY={320}
          accentColor={JP_PALETTE.festivalGold}
          fontSize={7}
        />
      </Sequence>

      {/* ==================== BEAT 4 (9.42 - 14.42s, f226-f345): Vertical Wasabi Rocket ==================== */}
      <Sequence from={P.s4Start} durationInFrames={P.s4Dur}>
        <AnimeBackdrop2D mood="speedStripes" colorA={JP_PALETTE.matchaMint} colorB={CREAM_WHITE} accent={JP_PALETTE.festivalGold} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="tiltUp" durationFrames={P.s4Dur}>
            <CamFlowSeq basePath="ep06" folder="shot3" count={P.s4Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="whipRibbon" durationFrames={4} color={JP_PALETTE.indigoDeep} accentColor={LIME_AURA} />
      </Sequence>
      <Sequence from={P.s4Start + 3} durationInFrames={P.s4Dur - 3}>
        <AnimeCaption
          lines={[[{ text: "WASABI IS " }, { text: "3X LIGHTER.", color: "#15803D" }], [{ text: "SHOOTS TO " }, { text: "NOSE.", color: "#B91C1C" }]]}
          y={70}
          baseSize={12}
          polarity="brightBg"
        />
      </Sequence>
      <Sequence from={P.s4Start + 10} durationInFrames={36}>
        <MangaSfxStamp
          text="シュッ!!"
          x={18}
          y={168}
          size="md"
          color={LIME_AURA}
          rimColor={JP_PALETTE.ink}
          stepX={18}
          stepY={-5}
          jitter={1}
        />
      </Sequence>
      <Sequence from={P.s4Start + 16} durationInFrames={92}>
        <PixelPillCallout
          label="3X LIGHTER GAS (99)"
          x={18}
          y={346}
          targetX={144}
          targetY={362}
          accentColor={JP_PALETTE.matchaMint}
          fontSize={7}
        />
      </Sequence>
      <Sequence from={P.s4Start + 48} durationInFrames={64}>
        <PixelPillCallout
          label="HITS NOSE NERVES"
          x={18}
          y={166}
          targetX={132}
          targetY={214}
          accentColor={JP_PALETTE.festivalGold}
          fontSize={7}
        />
      </Sequence>

      {/* ==================== BEAT 5 (14.42 - 18.83s, f346-f451): 2f Crimson Impact + Exhale Relief ==================== */}
      <Sequence from={P.s5Start} durationInFrames={P.s5Dur}>
        <AnimeBackdrop2D mood="shockLightning" colorA={JP_PALETTE.indigoDeep} colorB={JP_PALETTE.electricCyan} accent={CRIMSON} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="zoomPunch" durationFrames={P.s5Dur} punchAt={0} shakePx={3}>
            <CamFlowSeq basePath="ep06" folder="shot4" count={P.s5Dur} />
          </AnimeCamera2D>
        </div>
        <CrimsonImpactFlash2F />
        <PixelExhaleWindLines />
      </Sequence>
      <Sequence from={P.s5Start + 3} durationInFrames={P.s5Dur - 3}>
        <AnimeCaption
          lines={[[{ text: "NOSE ALARM " }, { text: "FIRES.", color: "#B91C1C" }], [{ text: "EXHALE TO " }, { text: "KILL IT.", color: "#005E80" }]]}
          y={68}
          baseSize={12}
          polarity="brightBg"
        />
      </Sequence>
      <Sequence from={P.s5Start + 46} durationInFrames={44}>
        <MangaSfxStamp
          text="ふぅ〜"
          x={18}
          y={202}
          size="lg"
          color={JP_PALETTE.electricCyan}
          rimColor={JP_PALETTE.ink}
          stepX={20}
          stepY={-3}
          jitter={0}
        />
      </Sequence>

      {/* Subtle crisp pixel sparkles strictly inside Beats 2-4 (cleared well before f526-f527 loop!) */}
      <Sequence from={P.s2Start} durationInFrames={P.s5Start - P.s2Start}>
        <AmbientBioParticles2D count={18} opacity={0.22} colors={[JP_PALETTE.festivalGold, LIME_AURA, JP_PALETTE.electricCyan]} fillBackdrop={false} />
      </Sequence>

      {/* ==================== BEAT 6 (18.83 - 21.75s, f452-f521): Instant Karma ==================== */}
      <Sequence from={P.s6Start} durationInFrames={P.s6Dur}>
        <AnimeBackdrop2D mood="sunburstPop" colorA={JP_PALETTE.festivalGold} colorB={CREAM_WHITE} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="panLR" durationFrames={P.s6Dur}>
            <CamFlowSeq basePath="ep06" folder="shot5" count={P.s6Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="whipRibbon" durationFrames={4} color={JP_PALETTE.indigoDeep} accentColor={JP_PALETTE.festivalGold} />
      </Sequence>
      {/* Caption clears at f516 (before 4f whip-pan + f526-f527 clean loop hold!) */}
      <Sequence from={P.s6Start + 3} durationInFrames={61}>
        <AnimeCaption
          lines={[[{ text: "ONE MORE " }, { text: "BITE?", color: "#15803D" }], [{ text: "BIG " }, { text: "MISTAKE.", color: "#C81E4C" }]]}
          y={68}
          baseSize={12}
          polarity="brightBg"
        />
      </Sequence>
      <Sequence from={P.s6Start + 44} durationInFrames={20}>
        <MangaSfxStamp
          text="あちゃ〜"
          x={74}
          y={340}
          size="md"
          color={JP_PALETTE.festivalGold}
          rimColor={CRIMSON}
          stepX={22}
          stepY={-3}
          jitter={2}
        />
      </Sequence>

      {/* ==================== 4f WHIP-PAN (f522-f525) + CLEAN f000 HOLD (f526-f527) ==================== */}
      <Sequence from={P.whipStart} durationInFrames={P.whipDur}>
        <WhipPanToFrame0 />
      </Sequence>
      <Sequence from={P.holdStart} durationInFrames={P.holdDur}>
        <Img
          src={staticFile("ep06/ep06_shot1_frame0.png")}
          style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, imageRendering: "pixelated" }}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

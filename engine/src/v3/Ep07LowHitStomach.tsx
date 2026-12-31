import React, { useEffect, useRef } from "react";
import { AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { AmbientBioParticles2D } from "./AmbientBioParticles2D";
import { AnimeBackdrop2D } from "./AnimeBackdrop2D";
import { AnimeCamera2D } from "./AnimeCamera2D";
import { AnimeTransitionWipe } from "./AnimeTransitionWipe";
import { CinemaCaption } from "./CinemaCaption";
import { ExcludeBox, JP_PALETTE } from "./jpPalette";
import { MangaSfxStamp } from "./MangaSfxStamp";
import { PixelPillCallout } from "./PixelPillCallout";
import { AnimeCaption, BayerCrossDitherLoop, FlowSeq } from "./pixelPrimitives";

/**
 * Ep 07 v4.3 (`ep07-low-hit-stomach`) — Why a Low Hit Hurts Your Stomach
 * Exact 17.000s / 408f @ 24fps, native 270x480 -> 4x nearest-neighbor 1080x1920.
 * Canvas 2D ONLY (zero WebGL, zero WarpTunnelCanvas, zero wavy wipes, zero fractional scale/rotate).
 *
 * All landmark & face_bbox coordinates measured directly from `tmp/ep07_grid_qa.png`
 * and `tmp/ep07_torso_shifted_grid.png` (shifted +28px right -> clean left callout lane x:18..110).
 */
export const EP07_PLAN = {
  b1Start: 0,   b1Dur: 44,   // 0.000 - 1.833s  Low Hit Freeze (Veo #1 1080p)
  b2Start: 44,  b2Dur: 72,   // 1.833 - 4.833s  1 Sec Later: Stomach Dies! (Veo #2 1080p, shock_hold)
  b3Start: 116, b3Dur: 76,   // 4.833 - 8.000s  Embryo Descent (0cr side_profile + Canvas 2D orbs/wire)
  b4Start: 192, b4Dur: 76,   // 8.000 - 11.167s Pain Fires Up (0cr glow plate + Canvas 2D bolt/nausea)
  b5Start: 268, b5Dur: 76,   // 11.167 - 14.333s Free-kick Wall Dread (Veo #3 1080p, punchline_drop f319)
  b6Start: 344, b6Dur: 56,   // 14.333 - 16.667s Incoming Ball Panic (Veo #4 1080p)
  loopStart: 400, loopDur: 6,// 16.667 - 16.917s 6f Bayer cross-dither into exact f000
  holdStart: 406, holdDur: 2,// 16.917 - 17.000s Clean exact ep07_shot1_frame0.png (LOOP_MAE < 2.0)
} as const;

const PAIN_CORAL = "#FF6B4A";
const GOLD = JP_PALETTE.festivalGold;
const CYAN = JP_PALETTE.electricCyan;
const MINT = JP_PALETTE.matchaMint;
const INK = JP_PALETTE.ink;

// Measured face_bbox exclusion boxes from tmp/ep07_grid_qa.png (native 270x480)
const FACE_B1: ExcludeBox[] = [[50, 134, 138, 218]];
const FACE_B2: ExcludeBox[] = [[68, 138, 198, 272]];
const FACE_B5: ExcludeBox[] = [[20, 170, 224, 274]];
const FACE_B6: ExcludeBox[] = [[58, 150, 132, 244], [134, 150, 226, 250]];

/** Full-bleed 100%x100% Flow sequence player for AnimeCamera2D so zero backdrop gap leaks on pan/shake. */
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

/** Helper: draw crisp pixel-stepped line on Canvas 2D (zero blur). */
function drawSteppedLine(
  ctx: CanvasRenderingContext2D,
  pts: ReadonlyArray<readonly [number, number]>,
  color: string,
  widthPx: number,
  progress = 1.0
) {
  if (pts.length < 2) return;
  const totalSegs = pts.length - 1;
  const maxU = Math.max(0, Math.min(1, progress)) * totalSegs;
  const half = Math.floor(widthPx / 2);
  ctx.fillStyle = color;
  for (let s = 0; s < totalSegs; s++) {
    if (s >= maxU) break;
    const segU = Math.min(1, maxU - s);
    const [x0, y0] = pts[s];
    const [x1, y1] = pts[s + 1];
    const steps = Math.max(1, Math.round(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) * segU));
    for (let i = 0; i <= steps; i++) {
      const t = segU === 0 ? 0 : (i / Math.max(1, steps)) * segU;
      const px = Math.round(x0 + (x1 - x0) * t);
      const py = Math.round(y0 + (y1 - y0) * t);
      ctx.fillRect(px - half, py - half, widthPx, widthPx);
    }
  }
}

/**
 * Beat 3 Tier-2 Canvas 2D Embryo Descent over 0-cr side-profile torso plate (`ep07_b3_torso_profile.png`).
 * Two festival-gold (#FFD043) orbs glide smoothly from upper abdomen/T10-L1 zone down to lower pelvic zone,
 * unreeling a crisp stepped electric-cyan (#3FE8FF) nerve wire anchored permanently near the stomach spine.
 */
const EmbryoDescentScene: React.FC = () => {
  const frame = useCurrentFrame(); // 0..75
  const ref = useRef<HTMLCanvasElement | null>(null);
  const { width, height } = useVideoConfig();

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // Subtle crisp science-anime horizontal scan-lines & pulsing grid nodes (<=19% opacity, keeps scene alive!)
    ctx.globalAlpha = 0.18;
    ctx.fillStyle = CYAN;
    for (let y = (frame * 5) % 24; y < height; y += 24) {
      if (y > 128 && y < 448) {
        ctx.fillRect(10, y, 88, 2);
        ctx.fillRect(218, y, 42, 2);
      }
    }
    ctx.globalAlpha = 0.19;
    for (let k = 0; k < 6; k++) {
      const ny = 152 + ((k * 52 + frame * 6) % 270);
      const nx = k % 2 === 0 ? 28 + (k * 13) % 60 : 222 + (k * 7) % 30;
      ctx.fillStyle = k % 2 === 0 ? CYAN : GOLD;
      ctx.fillRect(nx, ny, 3, 3);
      ctx.fillRect(nx + 1, ny - 2, 1, 7);
      ctx.fillRect(nx - 2, ny + 1, 7, 1);
    }
    ctx.globalAlpha = 1;

    // Smooth ease-in-out glide over f04..f72 (continuous motion right into Beat 4 cut!)
    const rawT = Math.max(0, Math.min(1, (frame - 4) / 68));
    const u = rawT * rawT * (3 - 2 * rawT);

    // Exact measured landmarks on +28px shifted torso plate:
    // Spine T10-L1 anchor = (148, 314), Stomach center = (186, 336)
    const orb1Start: readonly [number, number] = [162, 306];
    const orb1End: readonly [number, number] = [171, 396];
    const orb2Start: readonly [number, number] = [171, 312];
    const orb2End: readonly [number, number] = [181, 404];

    const ox1 = Math.round(orb1Start[0] + (orb1End[0] - orb1Start[0]) * u);
    const oy1 = Math.round(orb1Start[1] + (orb1End[1] - orb1Start[1]) * u);
    const ox2 = Math.round(orb2Start[0] + (orb2End[0] - orb2Start[0]) * u);
    const oy2 = Math.round(orb2Start[1] + (orb2End[1] - orb2Start[1]) * u);

    // Permanent glowing electric-cyan (#3FE8FF) nerve wire anchored at T10-L1 spine (148,314)
    const wirePts: Array<readonly [number, number]> = [
      [148, 314],
      [158, 316],
      [164, 334],
      [168, 366],
      [ox1, oy1],
    ];
    const wirePts2: Array<readonly [number, number]> = [
      [148, 314],
      [162, 318],
      [172, 344],
      [176, 372],
      [ox2, oy2],
    ];

    // Subtle pulsing ink casing + electric cyan cable (progress follows orb descent!)
    drawSteppedLine(ctx, wirePts, INK, 4, Math.max(0.18, u));
    drawSteppedLine(ctx, wirePts, CYAN, 2, Math.max(0.18, u));
    drawSteppedLine(ctx, wirePts2, INK, 3, Math.max(0.18, u));
    drawSteppedLine(ctx, wirePts2, CYAN, 1, Math.max(0.18, u));

    // Origin anchor beacon dot at T10-L1 spine near stomach (subtle pulse)
    const pSz = frame % 12 < 6 ? 4 : 5;
    ctx.fillStyle = INK;
    ctx.fillRect(148 - pSz, 314 - pSz, pSz * 2, pSz * 2);
    ctx.fillStyle = CYAN;
    ctx.fillRect(148 - pSz + 1, 314 - pSz + 1, pSz * 2 - 2, pSz * 2 - 2);
    ctx.fillStyle = JP_PALETTE.flashWhite;
    ctx.fillRect(147, 313, 2, 2);

    // Animated traveling signal blip down the wire after f30
    if (frame > 24) {
      const bt = ((frame - 24) % 24) / 24;
      const bx = Math.round(148 + (ox1 - 148) * bt);
      const by = Math.round(314 + (oy1 - 314) * bt);
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(bx - 2, by - 2, 4, 4);
    }

    // Two crisp festival-gold (#FFD043) embryo origin orbs descending smoothly
    const bob = frame % 10 < 5 ? 0 : -1;
    for (const [cx, cy] of [[ox1, oy1 + bob], [ox2, oy2 - bob]] as const) {
      // Soft stepped outer ring <= 20% opacity for visual glow without blur
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = GOLD;
      ctx.fillRect(cx - 8, cy - 6, 16, 12);
      ctx.fillRect(cx - 6, cy - 8, 12, 16);
      ctx.globalAlpha = 1;
      // Bold #090C14 outline + gold core + crisp cream highlight
      ctx.fillStyle = INK;
      ctx.fillRect(cx - 5, cy - 5, 10, 10);
      ctx.fillStyle = GOLD;
      ctx.fillRect(cx - 4, cy - 4, 8, 8);
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(cx - 3, cy - 3, 3, 3);
    }
    // Crisp arrival beacon pulse ring around descended zone (local f52..f75)
    if (frame >= 52) {
      const rp = 10 + (((frame - 52) * 3) % 18);
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = GOLD;
      for (let deg = 0; deg < 360; deg += 20) {
        const rad = (deg * Math.PI) / 180;
        ctx.fillRect(Math.round(176 + Math.cos(rad) * rp), Math.round(400 + Math.sin(rad) * rp), 2, 2);
      }
      ctx.globalAlpha = 1;
    }
  }, [frame, width, height]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%" }}>
      <Img
        src={staticFile("ep07/ep07_b3_torso_profile.png")}
        style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", imageRendering: "pixelated" }}
      />
      <canvas
        ref={ref}
        width={width}
        height={height}
        style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", imageRendering: "pixelated", pointerEvents: "none" }}
      />
    </div>
  );
};

/**
 * Beat 4 Tier-2 Canvas 2D Pain Surge & Nausea Signal over matched 0-cr glow plate (`ep07_b4_torso_glow.png`).
 * Coral-gold (#FF6B4A/#FFD043) pain bolt rockets UP the exact Beat 3 cyan nerve wire,
 * flashes into the stomach (triggering clean matcha-mint #5CF2B0 nausea ripple arcs <= 20% density),
 * and pings the brainstem alarm star-ring at (170, 168).
 */
const PainSurgeScene: React.FC = () => {
  const frame = useCurrentFrame(); // 0..75
  const ref = useRef<HTMLCanvasElement | null>(null);
  const { width, height } = useVideoConfig();

  // Tiny 1-2px recoil when pain hits the stomach alarm (local f24..f30)
  const hitShake = frame >= 24 && frame < 30 ? (frame % 2 === 0 ? -1 : 1) : 0;

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // Subtle crisp energetic speed-band pulse flanking torso (<=18% opacity, zero blur!)
    ctx.globalAlpha = 0.16;
    for (let i = 0; i < 8; i++) {
      const bandY = 140 + ((i * 42 + frame * 7) % 320);
      ctx.fillStyle = i % 2 === 0 ? PAIN_CORAL : GOLD;
      ctx.fillRect(6, bandY, 96, 2);
      ctx.fillRect(216, (bandY + 18) % 450, 48, 2);
    }
    // Bright traveling chevron waves moving smoothly up the torso flank lane
    ctx.fillStyle = CYAN;
    for (let c = 0; c < 4; c++) {
      const cy = 430 - ((frame * 6 + c * 68) % 270);
      ctx.fillRect(226, cy, 12, 2);
      ctx.fillRect(229, cy - 3, 6, 2);
    }
    ctx.globalAlpha = 1;

    // Exact permanent cyan nerve cable matching Beat 3 end state
    const nerveMain: Array<readonly [number, number]> = [
      [176, 400],
      [170, 368],
      [162, 336],
      [148, 314],
    ];
    const branchStomach: Array<readonly [number, number]> = [
      [148, 314],
      [166, 326],
      [186, 336],
    ];
    const spineUp: Array<readonly [number, number]> = [
      [148, 314],
      [140, 276],
      [138, 240],
      [154, 204],
      [170, 168],
    ];

    drawSteppedLine(ctx, nerveMain, INK, 4, 1);
    drawSteppedLine(ctx, nerveMain, CYAN, 2, 1);
    drawSteppedLine(ctx, branchStomach, INK, 3, 1);
    drawSteppedLine(ctx, branchStomach, CYAN, 1, 1);
    drawSteppedLine(ctx, spineUp, INK, 3, 1);
    drawSteppedLine(ctx, spineUp, CYAN, 1, 1);

    // Repeating upward pain-surge pulse packets (first main surge hits stomach at f24 & brain at f42!)
    const surgeU = Math.max(0, Math.min(1, frame / 24));
    drawSteppedLine(ctx, nerveMain, PAIN_CORAL, 3, surgeU);
    drawSteppedLine(ctx, nerveMain, GOLD, 1, surgeU);

    if (frame >= 18) {
      const sU = Math.max(0, Math.min(1, (frame - 18) / 10));
      drawSteppedLine(ctx, branchStomach, PAIN_CORAL, 3, sU);
      drawSteppedLine(ctx, branchStomach, GOLD, 1, sU);
    }
    if (frame >= 22) {
      const bU = Math.max(0, Math.min(1, (frame - 22) / 22));
      drawSteppedLine(ctx, spineUp, PAIN_CORAL, 3, bU);
      drawSteppedLine(ctx, spineUp, GOLD, 1, bU);
    }

    // Crisp cyclic traveling pain spark balls so Beat 4 keeps strong continuous motion until cut
    const cyc = (frame % 26) / 26;
    const [, ...spineRest] = spineUp;
    const allPts = [...nerveMain, ...spineRest];
    const segF = cyc * (allPts.length - 1);
    const si = Math.min(allPts.length - 2, Math.floor(segF));
    const su = segF - si;
    const px = Math.round(allPts[si][0] + (allPts[si + 1][0] - allPts[si][0]) * su);
    const py = Math.round(allPts[si][1] + (allPts[si + 1][1] - allPts[si][1]) * su);
    ctx.fillStyle = INK;
    ctx.fillRect(px - 4, py - 4, 8, 8);
    ctx.fillStyle = PAIN_CORAL;
    ctx.fillRect(px - 3, py - 3, 6, 6);
    ctx.fillStyle = GOLD;
    ctx.fillRect(px - 1, py - 1, 3, 3);

    // Matcha-mint (#5CF2B0) stylized nausea ripple arcs strictly <= 20% opacity around stomach (186, 336)
    if (frame >= 20) {
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = MINT;
      for (let k = 0; k < 2; k++) {
        const r = 16 + (((frame - 20) * 2 + k * 14) % 28);
        // Clean stepped square-pixel ripple ring
        for (let deg = 0; deg < 360; deg += 15) {
          const rad = (deg * Math.PI) / 180;
          const rx = Math.round(186 + Math.cos(rad) * r);
          const ry = Math.round(336 + Math.sin(rad) * (r * 0.85));
          ctx.fillRect(rx, ry, 2, 2);
        }
      }
      ctx.globalAlpha = 1;
    }

    // Crisp pulsing brainstem alarm ring at (170, 168) once signal arrives
    if (frame >= 38) {
      const rp = 10 + ((frame * 2) % 14);
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = GOLD;
      for (let deg = 0; deg < 360; deg += 20) {
        const rad = (deg * Math.PI) / 180;
        ctx.fillRect(Math.round(170 + Math.cos(rad) * rp), Math.round(168 + Math.sin(rad) * rp), 2, 2);
      }
      ctx.globalAlpha = 1;
      const dot = frame % 8 < 4 ? 3 : 4;
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(170 - dot, 168 - dot, dot * 2, dot * 2);
    }

    // Bottom pelvic anchor glow orbs staying consistent with Beat 3
    for (const [cx, cy] of [[171, 396], [181, 404]] as const) {
      ctx.fillStyle = INK;
      ctx.fillRect(cx - 4, cy - 4, 8, 8);
      ctx.fillStyle = PAIN_CORAL;
      ctx.fillRect(cx - 3, cy - 3, 6, 6);
      ctx.fillStyle = GOLD;
      ctx.fillRect(cx - 1, cy - 1, 2, 2);
    }
  }, [frame, width, height]);

  return (
    <div style={{ position: "absolute", left: hitShake, top: 0, width: "100%", height: "100%" }}>
      <Img
        src={staticFile("ep07/ep07_b4_torso_glow.png")}
        style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", imageRendering: "pixelated" }}
      />
      <canvas
        ref={ref}
        width={width}
        height={height}
        style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%", imageRendering: "pixelated", pointerEvents: "none" }}
      />
    </div>
  );
};

export const Ep07LowHitStomach: React.FC = () => {
  const P = EP07_PLAN;
  return (
    <AbsoluteFill style={{ backgroundColor: "#3FE8FF", overflow: "hidden", imageRendering: "pixelated" }}>
      {/* ==================== BEAT 1 (0.000 - 1.833s, f000-f043): Low Hit Freeze ==================== */}
      <Sequence from={P.b1Start} durationInFrames={P.b1Dur}>
        <AnimeBackdrop2D mood="screentoneHalftone" colorA="#D6FAFF" colorB="#3FE8FF" />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          {/* Exact raw alignment on f000 so loop matches cleanly! */}
          <FlowSeq basePath="ep07" folder="shot1" count={P.b1Dur} />
        </div>
      </Sequence>
      <Sequence from={P.b1Start} durationInFrames={P.b1Dur}>
        <AnimeCaption
          lines={[[{ text: "LOW HIT..." }], [{ text: "NO PAIN YET?!" , color: GOLD }]]}
          y={76}
          baseSize={12}
          skipPopOnFrame0={true}
          polarity="brightBg"
          captionStyle="cleanOutline"
        />
      </Sequence>
      <Sequence from={P.b1Start + 2} durationInFrames={36}>
        <MangaSfxStamp
          text="ポフッ?"
          x={148}
          y={184}
          size="md"
          color={GOLD}
          rimColor={INK}
          stepX={16}
          stepY={10}
          jitter={0}
          excludeBoxes={FACE_B1}
        />
      </Sequence>

      {/* ==================== BEAT 2 (1.833 - 4.833s, f044-f115): 1 SEC LATER: Stomach Dies! ==================== */}
      <Sequence from={P.b2Start} durationInFrames={P.b2Dur}>
        <AnimeBackdrop2D mood="shockLightning" colorA={JP_PALETTE.indigoDeep} colorB={CYAN} accent={JP_PALETTE.vermilionCoral} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="zoomPunch" durationFrames={P.b2Dur} punchAt={0} shakePx={3}>
            <CamFlowSeq basePath="ep07" folder="shot2" count={P.b2Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="shutterFlash" durationFrames={2} accentColor={GOLD} />
      </Sequence>
      <Sequence from={P.b2Start + 2} durationInFrames={P.b2Dur - 2}>
        <CinemaCaption
          text={"1 SEC LATER:\nSTOMACH DIES!"}
          y={78}
          fontSize={11}
          polarity="darkBg"
          captionStyle="spikyShout"
          accentColor={JP_PALETTE.vermilionCoral}
        />
      </Sequence>
      <Sequence from={P.b2Start + 4} durationInFrames={60}>
        <MangaSfxStamp
          text="グハッ!!"
          x={18}
          y={180}
          size="md"
          color={JP_PALETTE.vermilionCoral}
          rimColor={JP_PALETTE.flashWhite}
          stepX={2}
          stepY={22}
          jitter={2}
          excludeBoxes={FACE_B2}
        />
      </Sequence>

      {/* ==================== BEAT 3 (4.833 - 8.000s, f116-f191): Embryo Descent (0cr side_profile) ==================== */}
      <Sequence from={P.b3Start} durationInFrames={P.b3Dur}>
        <AnimeBackdrop2D mood="bioCutaway" colorA={JP_PALETTE.tealNight} colorB={JP_PALETTE.indigoMid} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <EmbryoDescentScene />
        </div>
        <AnimeTransitionWipe mode="mangaDiagonalSlash" durationFrames={5} color={JP_PALETTE.indigoDeep} accentColor={CYAN} />
      </Sequence>
      <Sequence from={P.b3Start + 3} durationInFrames={P.b3Dur - 3}>
        <CinemaCaption
          text={"THEY GREW NEAR\nYOUR STOMACH."}
          y={74}
          fontSize={11}
          polarity="darkBg"
          captionStyle="ribbonSlant"
          accentColor={GOLD}
        />
      </Sequence>
      <Sequence from={P.b3Start + 10} durationInFrames={62}>
        <PixelPillCallout
          label="START ZONE"
          x={18}
          y={264}
          targetX={162}
          targetY={306}
          accentColor={GOLD}
          fontSize={8}
        />
      </Sequence>
      <Sequence from={P.b3Start + 28} durationInFrames={44}>
        <PixelPillCallout
          label="SAME WIRE"
          x={18}
          y={334}
          targetX={148}
          targetY={314}
          accentColor={CYAN}
          fontSize={8}
        />
      </Sequence>
      <Sequence from={P.b3Start + 8} durationInFrames={54}>
        <MangaSfxStamp
          text="ピピッ!"
          x={18}
          y={192}
          size="sm"
          color={GOLD}
          rimColor={INK}
          stepX={15}
          stepY={0}
          jitter={0}
        />
      </Sequence>

      {/* ==================== BEAT 4 (8.000 - 11.167s, f192-f267): Pain Fires Up (0cr side_profile) ==================== */}
      <Sequence from={P.b4Start} durationInFrames={P.b4Dur}>
        <AnimeBackdrop2D mood="speedStripes" colorA={JP_PALETTE.indigoMid} colorB={JP_PALETTE.tealNight} accent={PAIN_CORAL} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <PainSurgeScene />
        </div>
        <AnimeTransitionWipe mode="speedLineSweep" durationFrames={5} color={JP_PALETTE.indigoDeep} accentColor={PAIN_CORAL} />
      </Sequence>
      <Sequence from={P.b4Start + 3} durationInFrames={P.b4Dur - 3}>
        <CinemaCaption
          text={"PAIN FIRES STRAIGHT\nUP THERE."}
          y={74}
          fontSize={10}
          polarity="darkBg"
          captionStyle="stampBar"
          accentColor={PAIN_CORAL}
        />
      </Sequence>
      <Sequence from={P.b4Start + 16} durationInFrames={56}>
        <PixelPillCallout
          label="STOMACH ALARM"
          x={18}
          y={316}
          targetX={184}
          targetY={336}
          accentColor={PAIN_CORAL}
          fontSize={8}
        />
      </Sequence>
      <Sequence from={P.b4Start + 26} durationInFrames={46}>
        <PixelPillCallout
          label="NAUSEA SIGNAL"
          x={18}
          y={192}
          targetX={168}
          targetY={170}
          accentColor={MINT}
          fontSize={8}
        />
      </Sequence>
      <Sequence from={P.b4Start + 6} durationInFrames={56}>
        <MangaSfxStamp
          text="ビリッ!!"
          x={18}
          y={246}
          size="sm"
          color={PAIN_CORAL}
          rimColor={GOLD}
          stepX={15}
          stepY={0}
          jitter={1}
        />
      </Sequence>

      {/* Restrained <= 18% ambient dots ONLY inside anatomy beats 3-4 */}
      <Sequence from={P.b3Start} durationInFrames={P.b5Start - P.b3Start}>
        <AmbientBioParticles2D count={26} opacity={0.18} speed={1.8} colors={[CYAN, GOLD, MINT]} fillBackdrop={false} />
      </Sequence>

      {/* ==================== BEAT 5 (11.167 - 14.333s, f268-f343): Free-Kick Wall Dread ==================== */}
      <Sequence from={P.b5Start} durationInFrames={P.b5Dur}>
        <AnimeBackdrop2D mood="sunburstPop" colorA={GOLD} colorB={JP_PALETTE.flashWhite} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="panRL" durationFrames={P.b5Dur} punchAt={51} shakePx={3}>
            <CamFlowSeq basePath="ep07" folder="shot5" count={P.b5Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="panelTear" durationFrames={5} color={JP_PALETTE.indigoDeep} accentColor={GOLD} />
      </Sequence>
      <Sequence from={P.b5Start + 3} durationInFrames={P.b5Dur - 3}>
        <CinemaCaption
          text={"EVERY GUY FELT\nTHAT DELAY."}
          y={72}
          fontSize={11}
          polarity="brightBg"
          captionStyle="spikyShout"
          accentColor={GOLD}
        />
      </Sequence>
      {/* Fires at f319 (-1f synced to punchline_drop gaan @ 13.33s!), safely above all 3 heads */}
      <Sequence from={P.b5Start + 51} durationInFrames={24}>
        <MangaSfxStamp
          text="ガーン!!"
          x={108}
          y={132}
          size="md"
          color={GOLD}
          rimColor={JP_PALETTE.vermilionCoral}
          stepX={18}
          stepY={0}
          jitter={2}
          excludeBoxes={FACE_B5}
        />
      </Sequence>

      {/* ==================== BEAT 6 (14.333 - 16.667s, f344-f399): Incoming Ball Loop ==================== */}
      <Sequence from={P.b6Start} durationInFrames={P.b6Dur}>
        <AnimeBackdrop2D mood="screentoneHalftone" colorA="#D6FAFF" colorB="#3FE8FF" />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="zoomPunch" durationFrames={P.b6Dur} punchAt={30} shakePx={2}>
            <CamFlowSeq basePath="ep07" folder="shot6" count={P.b6Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="shutterFlash" durationFrames={2} accentColor={CYAN} />
      </Sequence>
      {/* Caption clears at f396 so loop dither & f406-f407 exact f000 hold are 100% spotless! */}
      <Sequence from={P.b6Start + 2} durationInFrames={50}>
        <AnimeCaption
          lines={[[{ text: "WAIT... NOT" }], [{ text: "ANOTHER ONE!", color: JP_PALETTE.vermilionCoral }]]}
          y={76}
          baseSize={11}
          polarity="brightBg"
          captionStyle="cleanOutline"
        />
      </Sequence>
      <Sequence from={P.b6Start + 22} durationInFrames={30}>
        <MangaSfxStamp
          text="ビュン!!"
          x={18}
          y={176}
          size="sm"
          color={GOLD}
          rimColor={JP_PALETTE.vermilionCoral}
          stepX={0}
          stepY={16}
          jitter={1}
          excludeBoxes={FACE_B6}
        />
      </Sequence>

      {/* ==================== matchCutLoop: 6f Bayer Cross-Dither -> Clean Exact f000 Hold ==================== */}
      <Sequence from={P.loopStart} durationInFrames={P.loopDur}>
        <BayerCrossDitherLoop
          durationFrames={P.loopDur}
          fromSrc="ep07/shot6/f_056.png"
          toSrc="ep07/ep07_shot1_frame0.png"
          ditherFrames={6}
        />
      </Sequence>
      <Sequence from={P.holdStart} durationInFrames={P.holdDur}>
        <Img
          src={staticFile("ep07/ep07_shot1_frame0.png")}
          style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, imageRendering: "pixelated" }}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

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
import { AnimeCaption, FlowSeq } from "./pixelPrimitives";

/**
 * Ep 07 v4.4 (`ep07-low-hit-stomach`) — Why Getting Hit in the Balls Hurts Your Stomach
 * Exact 17.000s / 408f @ 24fps, native 270x480 -> 4x nearest-neighbor 1080x1920.
 * Canvas 2D ONLY (zero WebGL, zero WarpTunnelCanvas, zero wavy wipes, zero fractional scale/rotate).
 *
 * v4.4 Upgrades:
 *  - Outfit Rotation: Jay_Anime in vermilion-red #E63946 & white soccer kit + navy shorts (NO hoodie).
 *  - Blunt everyday copy + 5 real biology anchors (`SLOW C-FIBERS = 1s LAG`, `KIDNEY ORIGIN`,
 *    `T10-L1 NERVE`, `REFERRED PAIN`, `VAGUS NAUSEA`).
 *  - Full head-to-upper-thigh medical X-ray (Beats 3-4) with golden orbs descending ALL THE WAY
 *    to the bottom pelvic pouch (y: 412-414) — landmarks measured directly from
 *    `tmp/ep07_v44_xray_grid_qa.png` & `tmp/ep07_v44_grid_qa.png` (shot1/shot6 sky-padded +78px).
 */
export const EP07_V44_PLAN = {
  b1Start: 0,     b1Dur: 44,   // 0.000 - 1.833s  Nut Shot Freeze (Veo #1 1080p)
  b2Start: 44,    b2Dur: 72,   // 1.833 - 4.833s  1 Sec Later: Stomach Dies! (Veo #2 1080p spliced clean)
  b3Start: 116,   b3Dur: 76,   // 4.833 - 8.000s  Kidney -> Bottom Pelvic Pouch Descent (0cr X-ray)
  b4Start: 192,   b4Dur: 76,   // 8.000 - 11.167s Pain Fires Up Gut Wire -> Stomach & Vagus (0cr X-ray)
  b5Start: 268,   b5Dur: 76,   // 11.167 - 14.333s Free-Kick Wall Hands-Low Sympathy (Veo #3 1080p, GAAAN f319)
  b6Start: 344,   b6Dur: 60,   // 14.333 - 16.833s Low Normal-Sized Incoming Ball (Veo #4 1080p)
  loopStart: 404, loopDur: 2,  // 16.833 - 16.917s Crisp 2f shutterFlash (ZERO double-ball overlap!)
  holdStart: 406, holdDur: 2,  // 16.917 - 17.000s Clean exact ep07_v44_shot1_frame0.png (LOOP_MAE < 2.0)
} as const;

const PAIN_RED = "#FF3B5C";
const GOLD = JP_PALETTE.festivalGold;
const CYAN = JP_PALETTE.electricCyan;
const VAGUS_GREEN = "#4ADE80";
const INK = JP_PALETTE.ink;

// Measured face_bbox exclusion boxes from ep07_v44_grid_qa.png (+78px sky-pad on shot1/shot6)
const FACE_B1: ExcludeBox[] = [[80, 120, 148, 196]];
const FACE_B2: ExcludeBox[] = [[66, 112, 188, 250]];
const FACE_B5: ExcludeBox[] = [[14, 162, 224, 240]];
const FACE_B6: ExcludeBox[] = [[80, 118, 148, 194]];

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
      ctx.fillRect(Math.round(x0 + (x1 - x0) * t) - half, Math.round(y0 + (y1 - y0) * t) - half, widthPx, widthPx);
    }
  }
}

/**
 * Beat 3 Tier-2 Canvas 2D full-path descent over head-to-upper-thigh medical X-ray (`ep07_v44_b3_torso_xray.png`).
 * Two festival-gold (#FFD043) orbs start RIGHT BESIDE THE PURPLE KIDNEY (158, 304) and descend ALL THE WAY
 * down into the bottom pelvic pouch (178, 412) & (186, 414), trailing the electric-cyan (#3FE8FF) T10-L1 wire!
 */
const KidneyToPelvisScene: React.FC = () => {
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

    // Living crisp science-HUD scanlines & nodes (<=19% opacity, prevents static-plate freeze!)
    ctx.globalAlpha = 0.18;
    ctx.fillStyle = CYAN;
    for (let y = (frame * 5) % 24; y < height; y += 24) {
      if (y > 116 && y < 448) {
        ctx.fillRect(10, y, 88, 2);
        ctx.fillRect(216, y, 44, 2);
      }
    }
    ctx.globalAlpha = 0.19;
    for (let k = 0; k < 6; k++) {
      const ny = 140 + ((k * 52 + frame * 6) % 290);
      const nx = k % 2 === 0 ? 28 + (k * 13) % 58 : 222 + (k * 7) % 30;
      ctx.fillStyle = k % 2 === 0 ? CYAN : GOLD;
      ctx.fillRect(nx, ny, 3, 3);
      ctx.fillRect(nx + 1, ny - 2, 1, 7);
      ctx.fillRect(nx - 2, ny + 1, 7, 1);
    }
    ctx.globalAlpha = 1;

    // Continuous smooth descent f04..f72 ALL THE WAY from kidney (158,304) -> bottom pelvic pouch (178-186, 412-414)!
    const rawT = Math.max(0, Math.min(1, (frame - 4) / 64));
    const u = rawT * rawT * (3 - 2 * rawT);

    const path1: Array<readonly [number, number]> = [
      [158, 304],
      [162, 340],
      [166, 376],
      [178, 412],
    ];
    const path2: Array<readonly [number, number]> = [
      [164, 310],
      [168, 346],
      [174, 382],
      [186, 414],
    ];

    const samplePath = (pts: ReadonlyArray<readonly [number, number]>, prog: number): [number, number] => {
      const fIdx = Math.max(0, Math.min(1, prog)) * (pts.length - 1);
      const idx = Math.min(pts.length - 2, Math.floor(fIdx));
      const frac = fIdx - idx;
      return [
        Math.round(pts[idx][0] + (pts[idx + 1][0] - pts[idx][0]) * frac),
        Math.round(pts[idx][1] + (pts[idx + 1][1] - pts[idx][1]) * frac),
      ];
    };

    const [ox1, oy1] = samplePath(path1, u);
    const [ox2, oy2] = samplePath(path2, u);

    // Permanent T10-L1 electric-cyan nerve cable anchored at spine (142, 302) -> follows orbs all the way down!
    const nerveStem: Array<readonly [number, number]> = [[142, 302], [158, 304]];
    drawSteppedLine(ctx, nerveStem, INK, 4, 1);
    drawSteppedLine(ctx, nerveStem, CYAN, 2, 1);
    drawSteppedLine(ctx, path1, INK, 4, Math.max(0.08, u));
    drawSteppedLine(ctx, path1, CYAN, 2, Math.max(0.08, u));
    drawSteppedLine(ctx, path2, INK, 3, Math.max(0.08, u));
    drawSteppedLine(ctx, path2, CYAN, 1, Math.max(0.08, u));

    // Spine T10-L1 pulsing anchor dot
    const pSz = frame % 10 < 5 ? 4 : 5;
    ctx.fillStyle = INK;
    ctx.fillRect(142 - pSz, 302 - pSz, pSz * 2, pSz * 2);
    ctx.fillStyle = CYAN;
    ctx.fillRect(142 - pSz + 1, 302 - pSz + 1, pSz * 2 - 2, pSz * 2 - 2);
    ctx.fillStyle = JP_PALETTE.flashWhite;
    ctx.fillRect(141, 301, 2, 2);

    // Two unmistakable golden orbs descending all the way into bottom pelvic pouch!
    const bob = frame % 8 < 4 ? 0 : -1;
    for (const [cx, cy] of [[ox1, oy1 + bob], [ox2, oy2 - bob]] as const) {
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = GOLD;
      ctx.fillRect(cx - 8, cy - 6, 16, 12);
      ctx.fillRect(cx - 6, cy - 8, 12, 16);
      ctx.globalAlpha = 1;
      ctx.fillStyle = INK;
      ctx.fillRect(cx - 5, cy - 5, 10, 10);
      ctx.fillStyle = GOLD;
      ctx.fillRect(cx - 4, cy - 4, 8, 8);
      ctx.fillStyle = JP_PALETTE.flashWhite;
      ctx.fillRect(cx - 3, cy - 3, 3, 3);
    }

    // Destination ring at bottom pelvic pouch (y: 412) once orbs arrive
    if (frame >= 44) {
      const rp = 10 + (((frame - 44) * 3) % 18);
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = GOLD;
      for (let deg = 0; deg < 360; deg += 20) {
        const rad = (deg * Math.PI) / 180;
        ctx.fillRect(Math.round(182 + Math.cos(rad) * rp), Math.round(412 + Math.sin(rad) * rp), 2, 2);
      }
      ctx.globalAlpha = 1;
    }
  }, [frame, width, height]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: "100%", height: "100%" }}>
      <Img
        src={staticFile("ep07_v44/ep07_v44_b3_torso_xray.png")}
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
 * Beat 4 Tier-2 Canvas 2D Pain Bolt & Vagus Nausea over matched glow X-ray (`ep07_v44_b4_torso_xray_glow.png`).
 * Impact spark flashes at bottom pelvic pouch (182, 412) -> jagged vermilion-gold (#FF3B5C/#FFD043) bolt
 * rockets UP the exact T10-L1 wire -> slams into coral-red stomach (184, 306) -> fires green-mint (#4ADE80)
 * vagal nausea waves up to brainstem beacon (152, 166)!
 */
const ReferredPainXrayScene: React.FC = () => {
  const frame = useCurrentFrame(); // 0..75
  const ref = useRef<HTMLCanvasElement | null>(null);
  const { width, height } = useVideoConfig();

  const hitShake = frame >= 20 && frame < 26 ? (frame % 2 === 0 ? -1 : 1) : 0;

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // Subtle dynamic flank speed-bands (<= 17% opacity)
    ctx.globalAlpha = 0.16;
    for (let i = 0; i < 8; i++) {
      const bandY = 128 + ((i * 44 + frame * 7) % 330);
      ctx.fillStyle = i % 2 === 0 ? PAIN_RED : GOLD;
      ctx.fillRect(6, bandY, 96, 2);
      ctx.fillRect(216, (bandY + 20) % 456, 48, 2);
    }
    ctx.fillStyle = VAGUS_GREEN;
    for (let c = 0; c < 4; c++) {
      const cy = 430 - ((frame * 6 + c * 68) % 280);
      ctx.fillRect(226, cy, 12, 2);
      ctx.fillRect(229, cy - 3, 6, 2);
    }
    ctx.globalAlpha = 1;

    // Exact permanent T10-L1 cyan cable from bottom pelvic pouch -> T10-L1 spine -> stomach & brainstem
    const upWire: Array<readonly [number, number]> = [
      [182, 412],
      [168, 376],
      [162, 340],
      [158, 304],
      [142, 302],
    ];
    const toStomach: Array<readonly [number, number]> = [
      [142, 302],
      [166, 304],
      [184, 306],
    ];
    const toBrain: Array<readonly [number, number]> = [
      [142, 302],
      [134, 260],
      [138, 218],
      [152, 166],
    ];

    drawSteppedLine(ctx, upWire, INK, 4, 1);
    drawSteppedLine(ctx, upWire, CYAN, 2, 1);
    drawSteppedLine(ctx, toStomach, INK, 3, 1);
    drawSteppedLine(ctx, toStomach, CYAN, 1, 1);
    drawSteppedLine(ctx, toBrain, INK, 3, 1);
    drawSteppedLine(ctx, toBrain, VAGUS_GREEN, 1, 1);

    // Pain bolt surge rockets upward immediately
    const boltU = Math.max(0, Math.min(1, frame / 20));
    drawSteppedLine(ctx, upWire, PAIN_RED, 3, boltU);
    drawSteppedLine(ctx, upWire, GOLD, 1, boltU);

    if (frame >= 16) {
      const sU = Math.max(0, Math.min(1, (frame - 16) / 10));
      drawSteppedLine(ctx, toStomach, PAIN_RED, 3, sU);
      drawSteppedLine(ctx, toStomach, GOLD, 1, sU);
    }
    if (frame >= 20) {
      const bU = Math.max(0, Math.min(1, (frame - 20) / 22));
      drawSteppedLine(ctx, toBrain, VAGUS_GREEN, 3, bU);
      drawSteppedLine(ctx, toBrain, GOLD, 1, bU);
    }

    // Bottom pelvic pouch orbs staying locked & flashing red-gold on impact
    const flash = frame < 8 && frame % 2 === 0;
    for (const [cx, cy] of [[178, 412], [186, 414]] as const) {
      ctx.fillStyle = INK;
      ctx.fillRect(cx - 5, cy - 5, 10, 10);
      ctx.fillStyle = flash ? JP_PALETTE.flashWhite : PAIN_RED;
      ctx.fillRect(cx - 4, cy - 4, 8, 8);
      ctx.fillStyle = GOLD;
      ctx.fillRect(cx - 1, cy - 1, 3, 3);
    }

    // Two staggered traveling pulse packets running continuously through Beat 4's tail (00:09.7-00:11.0)!
    const [, ...brainRest] = toBrain;
    const allPts = [...upWire, ...brainRest];
    for (const phaseOff of [0, 0.5]) {
      const cyc = ((frame / 22) + phaseOff) % 1;
      const segF = cyc * (allPts.length - 1);
      const si = Math.min(allPts.length - 2, Math.floor(segF));
      const su = segF - si;
      const px = Math.round(allPts[si][0] + (allPts[si + 1][0] - allPts[si][0]) * su);
      const py = Math.round(allPts[si][1] + (allPts[si + 1][1] - allPts[si][1]) * su);
      ctx.fillStyle = INK;
      ctx.fillRect(px - 4, py - 4, 8, 8);
      ctx.fillStyle = si >= 4 ? VAGUS_GREEN : PAIN_RED;
      ctx.fillRect(px - 3, py - 3, 6, 6);
      ctx.fillStyle = GOLD;
      ctx.fillRect(px - 1, py - 1, 2, 2);
    }
    // Pulsing stomach alarm ring staying lively right to f75
    if (frame >= 18) {
      const sr = 12 + ((frame * 3) % 18);
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = PAIN_RED;
      for (let deg = 0; deg < 360; deg += 20) {
        const rad = (deg * Math.PI) / 180;
        ctx.fillRect(Math.round(184 + Math.cos(rad) * sr), Math.round(306 + Math.sin(rad) * (sr * 0.85)), 2, 2);
      }
      ctx.globalAlpha = 1;
    }

    // Matcha-mint vagal nausea ripples around stomach (184, 306) <= 20% opacity
    if (frame >= 18) {
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = VAGUS_GREEN;
      for (let k = 0; k < 2; k++) {
        const r = 16 + (((frame - 18) * 3 + k * 14) % 28);
        for (let deg = 0; deg < 360; deg += 15) {
          const rad = (deg * Math.PI) / 180;
          ctx.fillRect(Math.round(184 + Math.cos(rad) * r), Math.round(306 + Math.sin(rad) * (r * 0.85)), 2, 2);
        }
      }
      ctx.globalAlpha = 1;
    }

    // Brainstem alarm pulse ring at (152, 166)
    if (frame >= 34) {
      const rp = 10 + ((frame * 3) % 16);
      ctx.globalAlpha = 0.2;
      ctx.fillStyle = GOLD;
      for (let deg = 0; deg < 360; deg += 20) {
        const rad = (deg * Math.PI) / 180;
        ctx.fillRect(Math.round(152 + Math.cos(rad) * rp), Math.round(166 + Math.sin(rad) * rp), 2, 2);
      }
      ctx.globalAlpha = 1;
    }
  }, [frame, width, height]);

  return (
    <div style={{ position: "absolute", left: hitShake, top: 0, width: "100%", height: "100%" }}>
      <Img
        src={staticFile("ep07_v44/ep07_v44_b4_torso_xray_glow.png")}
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

/** Crisp 2-frame shutterFlash loop transition — ZERO simultaneous double-ball ghosting! */
const ShutterFlashLoop2F: React.FC = () => {
  const frame = useCurrentFrame(); // 0 or 1
  const { width, height } = useVideoConfig();
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden" }}>
      <Img
        src={staticFile(frame === 0 ? "ep07_v44/shot6/f_060.png" : "ep07_v44/ep07_v44_shot1_frame0.png")}
        style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width,
          height,
          backgroundColor: frame === 0 ? JP_PALETTE.flashWhite : GOLD,
          opacity: frame === 0 ? 0.94 : 0.42,
          pointerEvents: "none",
        }}
      />
      {[28, 72, 118, 166, 212, 246].map((lx, i) => (
        <div
          key={lx}
          style={{
            position: "absolute",
            left: lx,
            top: 0,
            width: i % 2 === 0 ? 3 : 2,
            height,
            backgroundColor: i % 3 === 0 ? GOLD : JP_PALETTE.flashWhite,
            opacity: frame === 0 ? 0.95 : 0.55,
            pointerEvents: "none",
          }}
        />
      ))}
    </div>
  );
};

export const Ep07LowHitStomach: React.FC = () => {
  const P = EP07_V44_PLAN;
  return (
    <AbsoluteFill style={{ backgroundColor: "#3FE8FF", overflow: "hidden", imageRendering: "pixelated" }}>
      {/* ==================== BEAT 1 (0.000 - 1.833s, f000-f043): Nut Shot Freeze ==================== */}
      <Sequence from={P.b1Start} durationInFrames={P.b1Dur}>
        <AnimeBackdrop2D mood="screentoneHalftone" colorA="#D6FAFF" colorB="#3FE8FF" />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <FlowSeq basePath="ep07_v44" folder="shot1" count={P.b1Dur} />
        </div>
      </Sequence>
      <Sequence from={P.b1Start} durationInFrames={P.b1Dur}>
        <AnimeCaption
          lines={[[{ text: "NUT SHOT..." }], [{ text: "NO PAIN YET?!", color: GOLD }]]}
          y={66}
          baseSize={11}
          skipPopOnFrame0={true}
          polarity="brightBg"
          captionStyle="cleanOutline"
        />
      </Sequence>
      <Sequence from={P.b1Start + 2} durationInFrames={36}>
        <MangaSfxStamp
          text="ボフッ?"
          x={156}
          y={144}
          size="md"
          color={GOLD}
          rimColor={INK}
          stepX={14}
          stepY={8}
          jitter={0}
          excludeBoxes={FACE_B1}
        />
      </Sequence>

      {/* ==================== BEAT 2 (1.833 - 4.833s, f044-f115): 1 SEC LATER: Stomach Dies! ==================== */}
      <Sequence from={P.b2Start} durationInFrames={P.b2Dur}>
        <AnimeBackdrop2D mood="shockLightning" colorA={JP_PALETTE.indigoDeep} colorB={CYAN} accent={PAIN_RED} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="zoomPunch" durationFrames={P.b2Dur} punchAt={0} shakePx={3}>
            <CamFlowSeq basePath="ep07_v44" folder="shot2" count={P.b2Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="shutterFlash" durationFrames={2} accentColor={GOLD} />
      </Sequence>
      <Sequence from={P.b2Start + 2} durationInFrames={P.b2Dur - 2}>
        <CinemaCaption
          text={"1 SEC LATER:\nSTOMACH DIES!"}
          y={66}
          fontSize={10}
          polarity="darkBg"
          captionStyle="spikyShout"
          accentColor={PAIN_RED}
        />
      </Sequence>
      <Sequence from={P.b2Start + 4} durationInFrames={62}>
        <MangaSfxStamp
          text="グハッ!!"
          x={18}
          y={162}
          size="md"
          color={PAIN_RED}
          rimColor={JP_PALETTE.flashWhite}
          stepX={2}
          stepY={22}
          jitter={2}
          excludeBoxes={FACE_B2}
        />
      </Sequence>
      <Sequence from={P.b2Start + 10} durationInFrames={58}>
        <PixelPillCallout
          label="SLOW C-FIBERS = 1S LAG"
          x={18}
          y={346}
          targetX={124}
          targetY={336}
          showLeader={false}
          accentColor={GOLD}
          fontSize={9}
        />
      </Sequence>

      {/* ==================== BEAT 3 (4.833 - 8.000s, f116-f191): Kidney -> Bottom Pelvic Pouch X-ray ==================== */}
      <Sequence from={P.b3Start} durationInFrames={P.b3Dur}>
        <AnimeBackdrop2D mood="bioCutaway" colorA="#0C1830" colorB={JP_PALETTE.indigoMid} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <KidneyToPelvisScene />
        </div>
        <AnimeTransitionWipe mode="mangaDiagonalSlash" durationFrames={5} color={JP_PALETTE.indigoDeep} accentColor={CYAN} />
      </Sequence>
      <Sequence from={P.b3Start + 3} durationInFrames={P.b3Dur - 3}>
        <CinemaCaption
          text={"YOUR BALLS GREW\nBY YOUR KIDNEYS."}
          y={66}
          fontSize={10}
          polarity="darkBg"
          captionStyle="ribbonSlant"
          accentColor={GOLD}
        />
      </Sequence>
      <Sequence from={P.b3Start + 8} durationInFrames={64}>
        <PixelPillCallout
          label="KIDNEY ORIGIN"
          x={18}
          y={242}
          targetX={156}
          targetY={300}
          accentColor="#A855F7"
          fontSize={9}
        />
      </Sequence>
      <Sequence from={P.b3Start + 22} durationInFrames={50}>
        <PixelPillCallout
          label="T10-L1 NERVE"
          x={18}
          y={334}
          targetX={160}
          targetY={344}
          accentColor={CYAN}
          fontSize={9}
        />
      </Sequence>
      <Sequence from={P.b3Start + 6} durationInFrames={54}>
        <MangaSfxStamp
          text="スゥーッ"
          x={18}
          y={186}
          size="sm"
          color={GOLD}
          rimColor={INK}
          stepX={14}
          stepY={0}
          jitter={0}
        />
      </Sequence>

      {/* ==================== BEAT 4 (8.000 - 11.167s, f192-f267): Referred Pain + Vagus Nausea ==================== */}
      <Sequence from={P.b4Start} durationInFrames={P.b4Dur}>
        <AnimeBackdrop2D mood="speedStripes" colorA={JP_PALETTE.indigoMid} colorB="#0C1830" accent={PAIN_RED} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <ReferredPainXrayScene />
        </div>
        <AnimeTransitionWipe mode="speedLineSweep" durationFrames={5} color={JP_PALETTE.indigoDeep} accentColor={PAIN_RED} />
      </Sequence>
      <Sequence from={P.b4Start + 3} durationInFrames={P.b4Dur - 3}>
        <CinemaCaption
          text={"PAIN FIRES UP\nTHE GUT WIRE."}
          y={66}
          fontSize={11}
          color="#FFFFFF"
          polarity="darkBg"
          captionStyle="stampBar"
          accentColor={PAIN_RED}
        />
      </Sequence>
      <Sequence from={P.b4Start + 16} durationInFrames={56}>
        <PixelPillCallout
          label="REFERRED PAIN"
          x={18}
          y={318}
          targetX={180}
          targetY={306}
          accentColor={PAIN_RED}
          fontSize={9}
        />
      </Sequence>
      <Sequence from={P.b4Start + 24} durationInFrames={48}>
        <PixelPillCallout
          label="VAGUS NAUSEA"
          x={18}
          y={196}
          targetX={152}
          targetY={166}
          accentColor={VAGUS_GREEN}
          fontSize={9}
        />
      </Sequence>
      <Sequence from={P.b4Start + 6} durationInFrames={56}>
        <MangaSfxStamp
          text="ビリッ!!"
          x={18}
          y={248}
          size="sm"
          color={PAIN_RED}
          rimColor={GOLD}
          stepX={14}
          stepY={0}
          jitter={1}
        />
      </Sequence>

      {/* Restrained <= 18% ambient bio particles ONLY inside X-ray beats 3-4 */}
      <Sequence from={P.b3Start} durationInFrames={P.b5Start - P.b3Start}>
        <AmbientBioParticles2D count={26} opacity={0.18} speed={1.8} colors={[CYAN, GOLD, VAGUS_GREEN]} fillBackdrop={false} />
      </Sequence>

      {/* ==================== BEAT 5 (11.167 - 14.333s, f268-f343): Free-Kick Wall Sympathy ==================== */}
      <Sequence from={P.b5Start} durationInFrames={P.b5Dur}>
        <AnimeBackdrop2D mood="sunburstPop" colorA={GOLD} colorB={JP_PALETTE.flashWhite} />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="panRL" durationFrames={P.b5Dur} punchAt={51} shakePx={3}>
            <CamFlowSeq basePath="ep07_v44" folder="shot5" count={P.b5Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="panelTear" durationFrames={5} color={JP_PALETTE.indigoDeep} accentColor={GOLD} />
      </Sequence>
      <Sequence from={P.b5Start + 3} durationInFrames={P.b5Dur - 3}>
        <CinemaCaption
          text={"EVERY GUY FELT\nTHAT DELAY."}
          y={68}
          fontSize={9}
          polarity="brightBg"
          captionStyle="spikyShout"
          accentColor={GOLD}
        />
      </Sequence>
      {/* Fires at f319 (-1f synced to resonant 0.85s GAAAN!!), completely clear ABOVE Jay's head/forehead! */}
      <Sequence from={P.b5Start + 51} durationInFrames={24}>
        <MangaSfxStamp
          text="ガーン!!"
          x={18}
          y={114}
          size="sm"
          color={GOLD}
          rimColor={PAIN_RED}
          stepX={12}
          stepY={0}
          jitter={1}
          excludeBoxes={FACE_B5}
        />
      </Sequence>

      {/* ==================== BEAT 6 (14.333 - 16.833s, f344-f403): Low Normal-Sized Incoming Ball ==================== */}
      <Sequence from={P.b6Start} durationInFrames={P.b6Dur}>
        <AnimeBackdrop2D mood="screentoneHalftone" colorA="#D6FAFF" colorB="#3FE8FF" />
        <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
          <AnimeCamera2D preset="zoomPunch" durationFrames={P.b6Dur} punchAt={30} shakePx={2}>
            <CamFlowSeq basePath="ep07_v44" folder="shot6" count={P.b6Dur} />
          </AnimeCamera2D>
        </div>
        <AnimeTransitionWipe mode="shutterFlash" durationFrames={2} accentColor={CYAN} />
      </Sequence>
      <Sequence from={P.b6Start + 2} durationInFrames={54}>
        <AnimeCaption
          lines={[[{ text: "WAIT..." }], [{ text: "NOT AGAIN!!", color: PAIN_RED }]]}
          y={66}
          baseSize={11}
          polarity="brightBg"
          captionStyle="cleanOutline"
        />
      </Sequence>
      {/* Repositioned vertically right of Jay's head in open sky-cyan (ZERO ear/sleeve/arm/ball overlap!) */}
      <Sequence from={P.b6Start + 22} durationInFrames={34}>
        <MangaSfxStamp
          text="ビュン!!"
          x={194}
          y={118}
          size="sm"
          color={GOLD}
          rimColor={PAIN_RED}
          stepX={1}
          stepY={15}
          jitter={1}
          excludeBoxes={FACE_B6}
        />
      </Sequence>

      {/* ==================== Crisp 2f shutterFlash Loop -> Clean Exact f000 Hold (ZERO double-ball!) ==================== */}
      <Sequence from={P.loopStart} durationInFrames={P.loopDur}>
        <ShutterFlashLoop2F />
      </Sequence>
      <Sequence from={P.holdStart} durationInFrames={P.holdDur}>
        <Img
          src={staticFile("ep07_v44/ep07_v44_shot1_frame0.png")}
          style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, imageRendering: "pixelated" }}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

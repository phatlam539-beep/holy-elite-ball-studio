import React, { useEffect, useRef } from "react";
import { AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { WarpTunnelCanvas } from "./WarpTunnelCanvas";
import { NeuralPulseOverlay, NeuralPulsePathSpec } from "./NeuralPulseOverlay";
import { CinemaCaption } from "./CinemaCaption";

// Exact 18.000s (432 frames @ 24fps, 270x480 -> 4x 1080x1920) Pixel-Cinema Hybrid v3.2
const S1_F = 60;  // 0.00 - 2.50s (Flow #1 Jay straining)
const S2_F = 84;  // 2.50 - 6.00s (Flow #2 pelvic plumbing squeeze)
const S3_F = 30;  // 6.00 - 7.25s (WarpTunnelCanvas, STRICT <=1.5s cap!)
const S4_F = 102; // 7.25 - 11.50s (Vagus nerve brake switch -> heart)
const S5_F = 96;  // 11.50 - 15.50s (Jay dizzy -> post-poop chill + pixel sparkles)
const S6_F = 60;  // 15.50 - 18.00s (Bayer blink/iris seamless loop -> ep04_shot1_frame0.png)

const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

/** Frame-accurate 1:1 native 270x480 locked-palette Flow PNG sequence player */
const FlowShotSequence: React.FC<{ folder: string; count: number }> = ({ folder, count }) => {
  const f = useCurrentFrame();
  const idx = Math.min(count, Math.max(1, f + 1));
  return (
    <Img
      src={staticFile(`ep04/${folder}/f_${String(idx).padStart(3, "0")}.png`)}
      style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, imageRendering: "pixelated" }}
    />
  );
};

// Exact anatomical vagus nerve cable paths matching ep04_shot4_vagus_heart_plate.png (270x480)
const SHOT4_VAGUS_PATHS: NeuralPulsePathSpec[] = [
  // Primary thick golden-amber vagus cable: brainstem -> mechanical brake switch (130,347) -> brass heart socket (154,404)
  { p0: [105, 258], p1: [104, 290], p2: [124, 306], p3: [130, 338], phase: 0.0, freq: 0.72 },
  { p0: [130, 356], p1: [132, 376], p2: [144, 388], p3: [154, 404], phase: 0.42, freq: 0.62 },
  // Subtle sympathetic slowdown shimmer threading across upper ventricle ridge
  { p0: [154, 404], p1: [164, 416], p2: [166, 434], p3: [154, 448], phase: 0.65, freq: 0.48 },
];

/** Shot 4 overlay: slowing heartbeat dim + brake switch indicator throb synced to 7.60s / 8.90s / 10.40s */
const VagusBrakeFX: React.FC<{ durationFrames: number }> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  // Heartbeat knock local frames (Shot 4 starts at 7.25s): 7.60s=+8f, 8.90s=+40f, 10.40s=+76f
  const beatFrames = [8, 40, 76];
  let pulse = 0;
  for (const bf of beatFrames) {
    const dt = frame - bf;
    if (dt >= 0 && dt < 12) {
      pulse = Math.max(pulse, 1 - dt / 12);
    }
  }
  const prog = clamp01(frame / Math.max(1, durationFrames - 1));
  // Subtle vision dimming ramps up in second half ("HEART SLOWS. VISION DIMS.")
  const dimAlpha = prog > 0.45 ? clamp01((prog - 0.45) / 0.55) * 0.42 : 0;
  const brakeHot = frame >= 36 && frame % 16 < 10;

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, pointerEvents: "none" }}>
      {/* Red LED brake status blink on mechanical switch (x:118..122, y:344..348) */}
      {(brakeHot || pulse > 0.3) && (
        <div
          style={{
            position: "absolute",
            left: 117,
            top: 343,
            width: 6,
            height: 6,
            backgroundColor: pulse > 0.3 ? "#FFF0B8" : "#FF4D4D",
            opacity: Math.min(1, 0.55 + pulse * 0.45),
          }}
        />
      )}
      {/* Subtle cardiac pulse flash strictly over heart center (x:154, y:418) */}
      {pulse > 0.05 && (
        <div
          style={{
            position: "absolute",
            left: 136,
            top: 398,
            width: 38,
            height: 40,
            backgroundColor: "#FF5E7E",
            opacity: pulse * 0.22,
          }}
        />
      )}
      {/* Vision dimming vignette across outer screen (never blocks upper caption) */}
      {dimAlpha > 0.01 && (
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            width: 270,
            height: 480,
            backgroundColor: "#090C14",
            opacity: dimAlpha + pulse * 0.08,
          }}
        />
      )}
    </div>
  );
};

/** Shot 5 (11.50 - 15.50s, 96f): Comedic snap-cut Jay Dizzy (2px shiver) -> Jay Post-Poop Chill (+ 16-bit cyan/amber sparkles) */
const JayReliefShot: React.FC = () => {
  const frame = useCurrentFrame();
  const isChill = frame >= 48;

  // Phase A (0..47f): Dizzy 2px integer shoulder shiver decaying gently after initial shock
  const shiverOffsets = [-2, 2, -1, 2, 0, -2, 1, 0];
  const amp = frame < 28 ? 1 : frame < 42 ? 0.5 : 0;
  const dx = isChill ? 0 : Math.round(shiverOffsets[frame % shiverOffsets.length] * amp);
  const dy = isChill ? 0 : (frame < 16 && frame % 4 < 2 ? 1 : 0);

  // Brief 2-frame snap-cut highlight flash at f0 and f48
  const cutFlash = frame === 0 || frame === 48 ? 0.48 : frame === 1 || frame === 49 ? 0.2 : 0;

  // Phase B (48..95f): Drifting cyan & amber 16-bit pixel sparkles around Jay's shoulders/hair (avoiding face center & upper caption!)
  const sparkles: Array<{ x: number; y: number; color: string; size: number; phase: number; speed: number }> = [
    { x: 42, y: 270, color: "#64F0FF", size: 3, phase: 0, speed: 0.7 },
    { x: 224, y: 262, color: "#FFD659", size: 3, phase: 5, speed: 0.8 },
    { x: 58, y: 318, color: "#FFD659", size: 2, phase: 9, speed: 0.6 },
    { x: 212, y: 310, color: "#64F0FF", size: 2, phase: 12, speed: 0.9 },
    { x: 74, y: 196, color: "#64F0FF", size: 3, phase: 3, speed: 0.5 },
    { x: 198, y: 186, color: "#FFD659", size: 3, phase: 7, speed: 0.65 },
    { x: 34, y: 348, color: "#A0F8FF", size: 2, phase: 14, speed: 0.75 },
    { x: 236, y: 342, color: "#FFE89A", size: 2, phase: 17, speed: 0.55 },
    { x: 88, y: 224, color: "#FFD659", size: 2, phase: 21, speed: 0.6 },
    { x: 184, y: 230, color: "#64F0FF", size: 2, phase: 24, speed: 0.7 },
  ];

  const localChillF = Math.max(0, frame - 48);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, overflow: "hidden", backgroundColor: "#090C14" }}>
      <Img
        src={staticFile(isChill ? "ep04/ep04_shot5_jay_chill.png" : "ep04/ep04_shot5_jay_dizzy.png")}
        style={{
          position: "absolute",
          left: dx,
          top: dy,
          width: 270,
          height: 480,
          imageRendering: "pixelated",
        }}
      />
      {/* Gentle cool-blue tint on Dizzy opening beats for extra emotional contrast */}
      {!isChill && frame < 10 && (
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            width: 270,
            height: 480,
            backgroundColor: "#14244A",
            opacity: (1 - frame / 10) * 0.25,
            pointerEvents: "none",
          }}
        />
      )}
      {/* 16-bit floating cross/diamond sparkles during Post-Poop Chill */}
      {isChill &&
        sparkles.map((sp, idx) => {
          const cy = Math.round(sp.y - localChillF * sp.speed * 0.85);
          const cx = Math.round(sp.x + ((localChillF + sp.phase) % 24 < 12 ? 0 : 1));
          const blink = (localChillF + sp.phase) % 14;
          if (blink >= 10 || cy < 150) return null;
          const big = blink < 5 && sp.size === 3;
          return (
            <div key={idx} style={{ position: "absolute", left: cx, top: cy, pointerEvents: "none" }}>
              {/* Center dot */}
              <div style={{ position: "absolute", left: 0, top: 0, width: 2, height: 2, backgroundColor: "#FFFDF2" }} />
              {/* 4-point crisp pixel star arms */}
              <div style={{ position: "absolute", left: -2, top: 0, width: 2, height: 2, backgroundColor: sp.color }} />
              <div style={{ position: "absolute", left: 2, top: 0, width: 2, height: 2, backgroundColor: sp.color }} />
              <div style={{ position: "absolute", left: 0, top: -2, width: 2, height: 2, backgroundColor: sp.color }} />
              <div style={{ position: "absolute", left: 0, top: 2, width: 2, height: 2, backgroundColor: sp.color }} />
              {big && (
                <>
                  <div style={{ position: "absolute", left: -4, top: 0, width: 2, height: 2, backgroundColor: sp.color }} />
                  <div style={{ position: "absolute", left: 4, top: 0, width: 2, height: 2, backgroundColor: sp.color }} />
                  <div style={{ position: "absolute", left: 0, top: -4, width: 2, height: 2, backgroundColor: sp.color }} />
                  <div style={{ position: "absolute", left: 0, top: 4, width: 2, height: 2, backgroundColor: sp.color }} />
                </>
              )}
            </div>
          );
        })}
      {/* Crisp 2-frame snap-cut flash */}
      {cutFlash > 0 && (
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 0,
            width: 270,
            height: 480,
            backgroundColor: isChill ? "#FFF6D6" : "#A8EEFF",
            opacity: cutFlash,
            pointerEvents: "none",
          }}
        />
      )}
    </div>
  );
};

/** Shot 6 (15.50 - 18.00s, 60f): Seamless Bayer 4x4 Blink/Iris closing Chill -> opening directly onto ep04_shot1_frame0.png */
const BayerLoopCanvas: React.FC<{ durationFrames: number }> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  // f0..15: iris closes over ep04_shot5_jay_chill.png
  // f16..35: iris opens directly onto ep04_shot1_frame0.png
  // f36..59: pure ep04_shot1_frame0.png -> final frame matches Frame 000 identically!
  const showFrame0 = frame >= 16;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    if (frame >= 44) {
      return;
    }

    const cx = 135;
    const cy = 248;
    const blk = 2;

    if (frame < 16) {
      // Closing Bayer iris over Jay Chill
      const u = clamp01(frame / 15);
      const radius = (1 - u) * 285;
      for (let y = 0; y < height; y += blk) {
        const bRow = BAYER4[(y >> 1) & 3];
        for (let x = 0; x < width; x += blk) {
          const d = Math.hypot(x - cx, (y - cy) * 0.88);
          const t = clamp01((d - radius) / 36);
          if (t > bRow[(x >> 1) & 3] / 16) {
            ctx.fillStyle = "#090C14";
            ctx.fillRect(x, y, blk, blk);
          }
        }
      }
      return;
    }

    // Opening Bayer iris revealing exact ep04_shot1_frame0.png
    const u = clamp01((frame - 16) / Math.max(1, durationFrames - 34));
    const radius = u * 310;
    for (let y = 0; y < height; y += blk) {
      const bRow = BAYER4[(y >> 1) & 3];
      for (let x = 0; x < width; x += blk) {
        const d = Math.hypot(x - cx, (y - cy) * 0.88);
        const t = clamp01((d - radius) / 32);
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
        src={staticFile(showFrame0 ? "ep04/ep04_shot1_frame0.png" : "ep04/ep04_shot5_jay_chill.png")}
        style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }}
      />
      <canvas
        ref={canvasRef}
        width={width}
        height={height}
        style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }}
      />
    </div>
  );
};

export const Ep04ToiletSyncope: React.FC = () => {
  const s1Start = 0;
  const s2Start = s1Start + S1_F;
  const s3Start = s2Start + S2_F;
  const s4Start = s3Start + S3_F;
  const s5Start = s4Start + S4_F;
  const s6Start = s5Start + S5_F;

  return (
    <AbsoluteFill style={{ backgroundColor: "#090C14", overflow: "hidden", imageRendering: "pixelated" }}>
      {/* ==================== SHOT 1 (0.00 - 2.50s, 60f): Flow Jay Straining ==================== */}
      <Sequence from={s1Start} durationInFrames={S1_F}>
        <FlowShotSequence folder="shot1" count={S1_F} />
      </Sequence>
      <Sequence from={s1Start} durationInFrames={29}>
        <CinemaCaption text={'NOT JUST\n"HEAVY POOP."'} y={78} fontSize={13} />
      </Sequence>
      <Sequence from={s1Start + 29} durationInFrames={S1_F - 29}>
        <CinemaCaption text={"YOU PINCHED\nA NERVE."} y={78} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 2 (2.50 - 6.00s, 84f): Flow Pelvic Plumbing Squeeze ==================== */}
      <Sequence from={s2Start} durationInFrames={S2_F}>
        <FlowShotSequence folder="shot2" count={S2_F} />
      </Sequence>
      <Sequence from={s2Start} durationInFrames={42}>
        <CinemaCaption text={"STRAINING\nSQUEEZES"} y={80} fontSize={13} />
      </Sequence>
      <Sequence from={s2Start + 42} durationInFrames={S2_F - 42}>
        <CinemaCaption text={"VEINS &\nBLADDER TOO"} y={78} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 3 (6.00 - 7.25s, 30f): WarpTunnelCanvas (STRICT <=1.5s) ==================== */}
      <Sequence from={s3Start} durationInFrames={S3_F}>
        <WarpTunnelCanvas
          durationFrames={S3_F}
          speed={1.35}
          palette={[
            [56, 36, 134],
            [198, 52, 82],
            [28, 14, 52],
          ]}
          endFlare={true}
        />
      </Sequence>
      <Sequence from={s3Start} durationInFrames={S3_F}>
        <CinemaCaption text={"BLOOD FLOW\nSTALLS"} y={80} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 4 (7.25 - 11.50s, 102f): Asymmetric Vagus Nerve Brake -> Heart ==================== */}
      <Sequence from={s4Start} durationInFrames={S4_F}>
        <NeuralPulseOverlay
          backgroundImage={staticFile("ep04/ep04_shot4_vagus_heart_plate.png")}
          customPaths={SHOT4_VAGUS_PATHS}
          durationFrames={S4_F}
          pulseSpeed={0.95}
        />
        <VagusBrakeFX durationFrames={S4_F} />
      </Sequence>
      <Sequence from={s4Start} durationInFrames={50}>
        <CinemaCaption text={"ONE NERVE HITS\nTHE BRAKES"} y={78} fontSize={13} />
      </Sequence>
      <Sequence from={s4Start + 50} durationInFrames={S4_F - 50}>
        <CinemaCaption text={"HEART SLOWS.\nVISION DIMS."} y={78} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 5 (11.50 - 15.50s, 96f): Jay Dizzy -> Post-Poop Chill ==================== */}
      <Sequence from={s5Start} durationInFrames={S5_F}>
        <JayReliefShot />
      </Sequence>
      <Sequence from={s5Start} durationInFrames={48}>
        <CinemaCaption text={"PRESSURE\nDROPS FAST"} y={78} fontSize={13} />
      </Sequence>
      <Sequence from={s5Start + 48} durationInFrames={S5_F - 48}>
        <CinemaCaption text={"THAT POST-POOP\nCHILL HITS."} y={78} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 6 (15.50 - 18.00s, 60f): Seamless Bayer Blink/Iris Loop ==================== */}
      <Sequence from={s6Start} durationInFrames={S6_F}>
        <BayerLoopCanvas durationFrames={S6_F} />
      </Sequence>
      <Sequence from={s6Start} durationInFrames={29}>
        <CinemaCaption text={"DON'T HOLD\nYOUR BREATH."} y={78} fontSize={13} />
      </Sequence>
    </AbsoluteFill>
  );
};

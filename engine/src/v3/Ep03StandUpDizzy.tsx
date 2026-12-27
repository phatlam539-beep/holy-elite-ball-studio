import React from "react";
import { AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame } from "remotion";
import { WarpTunnelCanvas } from "./WarpTunnelCanvas";
import { NeuralPulseOverlay, NeuralPulsePathSpec } from "./NeuralPulseOverlay";
import { EyeLoopCanvas } from "./EyeLoopCanvas";
import { CinemaCaption } from "./CinemaCaption";

// Exact 21.500s (516 frames @ 24fps, 270x480) Pixel-Cinema Hybrid v3.0 (Flow Shots 1, 2, 4 + Nano Banana Shots 5, 6!)
const S1_F = 62;  // 0.00 - 2.58s
const S2_F = 91;  // 2.58 - 6.38s
const S3_F = 77;  // 6.38 - 9.58s
const S4_F = 91;  // 9.58 - 13.38s
const S5_F = 86;  // 13.38 - 16.96s
const S6_F = 109; // 16.96 - 21.50s (total = 516 frames!)

/** Reusable frame-accurate 1:1 native 270x480 locked-palette Flow sequence player */
const FlowShotSequence: React.FC<{ folder: string; count: number }> = ({ folder, count }) => {
  const f = useCurrentFrame();
  const idx = Math.min(count, Math.max(1, f + 1));
  return (
    <Img
      src={staticFile(`ep03/${folder}/f_${String(idx).padStart(3, "0")}.png`)}
      style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, imageRendering: "pixelated" }}
    />
  );
};

/** Shot 3 subtle twinkling static pixel dots overlaid over cool indigo WarpTunnelCanvas */
const StaticTwinkleOverlay: React.FC = () => {
  const f = useCurrentFrame();
  const dots: Array<[number, number, string]> = [];
  for (let i = 0; i < 28; i++) {
    const x = (i * 47 + 19 + ((f * ((i % 3) + 1)) % 13)) % 268;
    const y = (i * 83 + 11) % 478;
    if ((f + i * 5) % 9 < 3) {
      dots.push([x, y, i % 4 === 0 ? "#E2E8F0" : "#B8A8FF"]);
    }
  }
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, pointerEvents: "none" }}>
      {dots.map(([x, y, c], idx) => (
        <div key={idx} style={{ position: "absolute", left: x, top: y, width: 2, height: 2, backgroundColor: c }} />
      ))}
    </div>
  );
};

// Exact anatomical paths matching ep03_shot5_brain_eye_plate_v2.png (270x480)
const SHOT5_PATHS: NeuralPulsePathSpec[] = [
  // Red carotid artery rising from bottom neck -> skull base -> cerebral cortex
  { p0: [128, 476], p1: [134, 424], p2: [140, 378], p3: [132, 326], phase: 0.0, freq: 0.90 },
  { p0: [138, 420], p1: [148, 374], p2: [172, 352], p3: [198, 316], phase: 0.34, freq: 0.85 },
  // Brainstem column rising -> occipital cortex
  { p0: [90, 476], p1: [100, 404], p2: [108, 344], p3: [92, 286], phase: 0.16, freq: 0.80 },
  // Visual cortex fanning upward through asymmetric brain gyri
  { p0: [92, 286], p1: [76, 238], p2: [120, 212], p3: [178, 240], phase: 0.25, freq: 0.78 },
  { p0: [110, 312], p1: [132, 268], p2: [164, 248], p3: [194, 272], phase: 0.56, freq: 0.86 },
  // Optic nerve tract straight from occipital lobe -> recessed eyeball center (204, 300)
  { p0: [58, 286], p1: [104, 284], p2: [148, 290], p3: [204, 298], phase: 0.10, freq: 0.98 },
  { p0: [100, 286], p1: [136, 286], p2: [168, 294], p3: [204, 300], phase: 0.60, freq: 0.92 },
];

export const Ep03StandUpDizzy: React.FC = () => {
  const s1Start = 0;
  const s2Start = s1Start + S1_F;
  const s3Start = s2Start + S2_F;
  const s4Start = s3Start + S3_F;
  const s5Start = s4Start + S4_F;
  const s6Start = s5Start + S5_F;

  return (
    <AbsoluteFill style={{ backgroundColor: "#090C14", overflow: "hidden", imageRendering: "pixelated" }}>
      {/* ==================== SHOT 1 (0.0-2.6s, 62f): Watermark-Removed Flow Clip ==================== */}
      <Sequence from={s1Start} durationInFrames={S1_F}>
        <FlowShotSequence folder="shot1" count={S1_F} />
      </Sequence>
      <Sequence from={s1Start} durationInFrames={29}>
        <CinemaCaption text="STAND UP TOO FAST" y={84} fontSize={14} />
      </Sequence>
      <Sequence from={s1Start + 29} durationInFrames={S1_F - 29}>
        <CinemaCaption text={"WHY DOES EVERYTHING\nGO BLACK?"} y={80} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 2 (2.6-6.4s, 91f): Flow Gravity Drain ==================== */}
      <Sequence from={s2Start} durationInFrames={S2_F}>
        <FlowShotSequence folder="shot2" count={S2_F} />
      </Sequence>
      <Sequence from={s2Start} durationInFrames={46}>
        <CinemaCaption text="GRAVITY PULLS BLOOD" y={76} fontSize={13} />
      </Sequence>
      <Sequence from={s2Start + 46} durationInFrames={S2_F - 46}>
        <CinemaCaption text="STRAIGHT TO YOUR LEGS" y={76} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 3 (6.4-9.6s, 77f): Brain Pressure Drop ==================== */}
      <Sequence from={s3Start} durationInFrames={S3_F}>
        <WarpTunnelCanvas
          durationFrames={S3_F}
          speed={1.05}
          palette={[
            [56, 48, 162],
            [132, 76, 218],
            [38, 24, 92],
          ]}
          endFlare={true}
        />
        <StaticTwinkleOverlay />
      </Sequence>
      <Sequence from={s3Start} durationInFrames={41}>
        <CinemaCaption text={"YOUR BRAIN LOSES\nPRESSURE"} y={82} fontSize={13} />
      </Sequence>
      <Sequence from={s3Start + 41} durationInFrames={S3_F - 41}>
        <CinemaCaption text="JUST FOR A SECOND" y={84} fontSize={14} />
      </Sequence>

      {/* ==================== SHOT 4 (9.6-13.4s, 91f): Flow Heart Surge ==================== */}
      <Sequence from={s4Start} durationInFrames={S4_F}>
        <FlowShotSequence folder="shot4" count={S4_F} />
      </Sequence>
      <Sequence from={s4Start} durationInFrames={46}>
        <CinemaCaption text="YOUR HEART PANICS" y={84} fontSize={14} />
      </Sequence>
      <Sequence from={s4Start + 46} durationInFrames={S4_F - 46}>
        <CinemaCaption text={"AND SQUEEZES IT\nBACK UP"} y={80} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 5 (13.4-17.0s, 86f): Nano Banana Brain/Eye Plate + NeuralPulseOverlay ==================== */}
      <Sequence from={s5Start} durationInFrames={S5_F}>
        <NeuralPulseOverlay
          backgroundImage={staticFile("ep03/ep03_shot5_brain_eye_plate_v2.png")}
          customPaths={SHOT5_PATHS}
          durationFrames={S5_F}
          pulseSpeed={1.15}
        />
      </Sequence>
      <Sequence from={s5Start} durationInFrames={43}>
        <CinemaCaption text={"BLOOD HITS YOUR\nEYES AGAIN"} y={82} fontSize={13} />
      </Sequence>
      <Sequence from={s5Start + 43} durationInFrames={S5_F - 43}>
        <CinemaCaption text={"THE LIGHTS COME\nBACK ON"} y={82} fontSize={13} />
      </Sequence>

      {/* ==================== SHOT 6 (17.0-21.5s, 109f): Nano Banana Boy Eye Close-Up -> Seamless Loop ==================== */}
      <Sequence from={s6Start} durationInFrames={S6_F}>
        <EyeLoopCanvas durationFrames={S6_F} />
      </Sequence>
      <Sequence from={s6Start} durationInFrames={55}>
        <CinemaCaption text="A 3-SECOND REBOOT." y={84} fontSize={14} />
      </Sequence>
    </AbsoluteFill>
  );
};

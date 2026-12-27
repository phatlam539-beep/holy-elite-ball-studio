import React, { useEffect, useRef } from "react";
import { AbsoluteFill, Sequence, useCurrentFrame, useVideoConfig } from "remotion";
import { AmbientBioParticles2D } from "./AmbientBioParticles2D";
import { AnimeTransitionWipe } from "./AnimeTransitionWipe";
import { JP_PALETTE, SAFE_ZONES } from "./jpPalette";
import { PixelImpactFrame } from "./PixelImpactFrame";
import { PixelPillCallout } from "./PixelPillCallout";
import { AnimeCaption, BAYER4 } from "./pixelPrimitives";

/**
 * Pure Canvas 2D stylized jewel-toned nerve/organ test plate (no external gitignored images required).
 * Renders crisp 16-bit SNES pixel art using JP_PALETTE + BAYER4 ordered dither so CI smoke tests pass.
 */
const TestOrganPlate: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const ref = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // Subtle Bayer dithered indigo band in lower half (zero dead black void)
    const blk = 2;
    for (let y = 160; y < 370; y += blk) {
      const bRow = BAYER4[(y >> 1) & 3];
      for (let x = 24; x < 246; x += blk) {
        const d = Math.hypot(x - 135, (y - 270) * 1.1);
        if (d < 92 && (92 - d) / 92 > bRow[(x >> 1) & 3] / 16) {
          ctx.fillStyle = JP_PALETTE.indigoMid;
          ctx.fillRect(x, y, blk, blk);
        }
      }
    }

    // Crisp stepped pixel nerve stalk (center spine)
    for (let y = 200; y <= 318; y += 2) {
      const dx = Math.round(Math.sin((y - 200) / 14) * 3);
      ctx.fillStyle = JP_PALETTE.ink;
      ctx.fillRect(132 + dx, y, 6, 2);
      ctx.fillStyle = (y + frame * 2) % 24 < 8 ? JP_PALETTE.festivalGold : JP_PALETTE.electricCyan;
      ctx.fillRect(134 + dx, y, 2, 2);
    }

    // Jewel-toned brain/node cluster pulsing subtly (integer pixels)
    const pulse = frame % 16 < 4 ? 1 : 0;
    const rOuter = 26 + pulse;
    for (let dy = -rOuter; dy <= rOuter; dy += 2) {
      for (let dx = -rOuter; dx <= rOuter; dx += 2) {
        const dist = Math.hypot(dx, dy * 1.12);
        if (dist <= rOuter) {
          ctx.fillStyle =
            dist > rOuter - 2
              ? JP_PALETTE.ink
              : dist < 10
                ? JP_PALETTE.flashWhite
                : dist < 18
                  ? JP_PALETTE.sakuraPink
                  : JP_PALETTE.softLilac;
          ctx.fillRect(135 + dx, 270 + dy, 2, 2);
        }
      }
    }

    // Secondary heart node below
    for (let dy = -12; dy <= 12; dy += 2) {
      for (let dx = -12; dx <= 12; dx += 2) {
        const d = Math.hypot(dx, dy);
        if (d <= 12) {
          ctx.fillStyle =
            d > 10 ? JP_PALETTE.ink : d < 5 ? JP_PALETTE.festivalGold : JP_PALETTE.vermilionCoral;
          ctx.fillRect(135 + dx, 326 + dy, 2, 2);
        }
      }
    }
  }, [frame, width, height]);

  return (
    <canvas
      ref={ref}
      width={width}
      height={height}
      style={{ position: "absolute", left: 0, top: 0, width, height, imageRendering: "pixelated" }}
    />
  );
};

/**
 * 3.0s (72f @ 24fps, 270x480) v4.1 Kit Smoke Test.
 * Exercises ALL 5 v4.1 modules + pixelPrimitives.ts with zero external gitignored assets.
 */
export const V4KitSmokeTest: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: JP_PALETTE.indigoDeep, overflow: "hidden", imageRendering: "pixelated" }}>
      <AmbientBioParticles2D count={34} minY={56} maxY={460} seed={4141} opacity={0.44} speed={1.15} fillBackdrop={true} />

      <Sequence from={0} durationInFrames={72}>
        <PixelImpactFrame
          triggerFrame={12}
          centerX={135}
          centerY={270}
          variant="vermilionGold"
          decayFrames={10}
          ceilingY={SAFE_ZONES.fxCeilingY}
          captionScrim={true}
        >
          <TestOrganPlate />
        </PixelImpactFrame>
      </Sequence>

      <Sequence from={4} durationInFrames={30}>
        <PixelPillCallout
          label="VAGUS NERVE"
          x={20}
          y={204}
          targetX={124}
          targetY={268}
          accentColor={JP_PALETTE.festivalGold}
        />
      </Sequence>

      <Sequence from={40} durationInFrames={24}>
        <PixelPillCallout
          label="HEART SLOWS"
          x={136}
          y={334}
          targetX={135}
          targetY={326}
          accentColor={JP_PALETTE.electricCyan}
        />
      </Sequence>

      <Sequence from={0} durationInFrames={36}>
        <AnimeCaption
          lines={[[{ text: "V4.1 " }, { text: "KIT TEST", color: JP_PALETTE.festivalGold }]]}
          y={74}
          baseSize={13}
          skipPopOnFrame0={true}
          emote="pixel_sparkle_star"
          emotePos={[18, 98]}
          sfxStamp="キラッ"
          sfxColor={JP_PALETTE.sakuraPink}
          sfxPos={[176, 100]}
        />
      </Sequence>

      <Sequence from={36} durationInFrames={36}>
        <AnimeCaption
          lines={[[{ text: "SHARP " }, { text: "PIXELS", color: JP_PALETTE.electricCyan }]]}
          y={74}
          baseSize={13}
          emote="pixel_lightning_mini"
          emotePos={[18, 98]}
          sfxStamp="ドン!!"
          sfxColor={JP_PALETTE.vermilionCoral}
          sfxPos={[176, 100]}
        />
      </Sequence>

      <Sequence from={32} durationInFrames={8}>
        <AnimeTransitionWipe
          mode="mangaDiagonal"
          durationFrames={8}
          color={JP_PALETTE.indigoDeep}
          accentColor={JP_PALETTE.sakuraPink}
        />
      </Sequence>

      <Sequence from={60} durationInFrames={4}>
        <AnimeTransitionWipe
          mode="shutterFlash"
          durationFrames={4}
          color={JP_PALETTE.tealNight}
          accentColor={JP_PALETTE.matchaMint}
        />
      </Sequence>
    </AbsoluteFill>
  );
};

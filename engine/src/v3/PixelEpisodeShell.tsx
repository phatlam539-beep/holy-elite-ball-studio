import React from "react";
import { AbsoluteFill, Img, Sequence, staticFile } from "remotion";
import { AmbientBioParticles2D } from "./AmbientBioParticles2D";
import { AnimeBackdrop2D, AnimeBackdropMood } from "./AnimeBackdrop2D";
import { AnimeCamera2D, AnimeCameraPreset } from "./AnimeCamera2D";
import { AnimeTransitionWipe, AnimeWipeMode } from "./AnimeTransitionWipe";
import { CaptionStyle } from "./CinemaCaption";
import { ExcludeBox, JP_PALETTE } from "./jpPalette";
import { MangaSfxSize, MangaSfxStamp } from "./MangaSfxStamp";
import { ImpactVariant, PixelImpactFrame } from "./PixelImpactFrame";
import { PixelPillCallout } from "./PixelPillCallout";
import {
  AnimeCaption,
  BayerCrossDitherLoop,
  BayerIrisLoop,
  CaptionSegment,
  EmoteId,
  FlowSeq,
} from "./pixelPrimitives";

export interface ShotWipeSpec {
  mode?: AnimeWipeMode;
  durationFrames?: number;
  color?: string;
  accentColor?: string;
}

export interface ShotImpactSpec {
  triggerFrame?: number;
  centerX?: number;
  centerY?: number;
  variant?: ImpactVariant;
  decayFrames?: number;
  captionScrim?: boolean;
}

export interface ShotBackdropSpec {
  mood: AnimeBackdropMood;
  colorA?: string;
  colorB?: string;
  accent?: string;
  centerX?: number;
  centerY?: number;
  seed?: number;
}

export interface ShotCameraSpec {
  preset: AnimeCameraPreset;
  punchAt?: number;
  shakePx?: number;
}

export interface EpisodeMangaSfxSpec {
  startFrame: number;
  durationFrames: number;
  text: string;
  x: number;
  y: number;
  size?: MangaSfxSize;
  color?: string;
  rimColor?: string;
  stepX?: number;
  stepY?: number;
  jitter?: 0 | 1 | 2;
  slamIn?: boolean;
  excludeBoxes?: readonly ExcludeBox[];
}

export interface EpisodeShotSpec {
  id: string;
  startFrame: number;
  durationFrames: number;
  /** Asset folder under engine/public/<basePath>/<folder>/f_001.png (ignored if staticSrc is set). */
  basePath?: string;
  folder?: string;
  frameCount?: number;
  /** Optional static 270x480 PNG under engine/public/ instead of an image sequence. */
  staticSrc?: string;
  /** Optional custom React node (used by smoke tests or procedural Canvas 2D anime plates). */
  customNode?: React.ReactNode;
  punchFromFrame?: number;
  /** v4.2 dynamic emotional anime backdrop behind artwork. */
  backdrop?: ShotBackdropSpec;
  /** v4.2 integer pixel-snapped camera framing/movement preset. */
  camera?: ShotCameraSpec;
  wipeIn?: ShotWipeSpec;
  impact?: ShotImpactSpec;
}

export interface EpisodeCaptionSpec {
  startFrame: number;
  durationFrames: number;
  lines: CaptionSegment[][];
  y?: number;
  baseSize?: number;
  skipPopOnFrame0?: boolean;
  polarity?: "darkBg" | "brightBg";
  captionStyle?: CaptionStyle;
  accentColor?: string;
  scrim?: boolean;
  emote?: EmoteId;
  emotePos?: [number, number];
  sfxStamp?: string;
  sfxColor?: string;
  sfxPos?: [number, number];
  sfxOpacity?: number;
  sfxSize?: MangaSfxSize;
  excludeBoxes?: readonly ExcludeBox[];
}

export interface EpisodeCalloutSpec {
  startFrame: number;
  durationFrames: number;
  label: string;
  x: number;
  y: number;
  targetX: number;
  targetY: number;
  accentColor?: string;
  fontSize?: number;
  excludeBoxes?: readonly ExcludeBox[];
}

export interface EpisodeParticlesSpec {
  count?: number;
  minY?: number;
  maxY?: number;
  seed?: number;
  opacity?: number;
  speed?: number;
  colors?: string[];
  fillBackdrop?: boolean;
}

export interface EpisodeLoopSpec {
  startFrame: number;
  durationFrames: number;
  fromSrc: string;
  toSrc: string;
  /** "bayerCrossDither" (v4.2 default, zero black void) or legacy "iris". */
  mode?: "bayerCrossDither" | "iris";
  ditherFrames?: number;
  centerX?: number;
  centerY?: number;
  closeFrames?: number;
}

export interface PixelEpisodeShellProps {
  shots: EpisodeShotSpec[];
  captions: EpisodeCaptionSpec[];
  mangaSfx?: EpisodeMangaSfxSpec[];
  callouts?: EpisodeCalloutSpec[];
  particles?: EpisodeParticlesSpec;
  loop?: EpisodeLoopSpec;
  backgroundColor?: string;
}

/**
 * Reusable declarative v4.2 True Anime episode shell (Canvas 2D only, zero WebGL).
 * Backward-compatible with v4.1 specs while supporting dynamic backdrops, camera framing,
 * adaptive caption polarity, giant stepped Katakana SFX, and Bayer cross-dither loops.
 */
export const PixelEpisodeShell: React.FC<PixelEpisodeShellProps> = ({
  shots,
  captions,
  mangaSfx = [],
  callouts = [],
  particles,
  loop,
  backgroundColor = JP_PALETTE.indigoDeep,
}) => {
  return (
    <AbsoluteFill style={{ backgroundColor, overflow: "hidden", imageRendering: "pixelated" }}>
      {shots.map((shot) => {
        const rawMedia = shot.customNode ? (
          shot.customNode
        ) : shot.staticSrc ? (
          <Img
            src={staticFile(shot.staticSrc)}
            style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, imageRendering: "pixelated" }}
          />
        ) : (
          <FlowSeq
            basePath={shot.basePath ?? ""}
            folder={shot.folder ?? shot.id}
            count={shot.frameCount ?? shot.durationFrames}
            punchFromFrame={shot.punchFromFrame}
          />
        );

        const framedMedia = shot.camera ? (
          <AnimeCamera2D
            preset={shot.camera.preset}
            durationFrames={shot.durationFrames}
            punchAt={shot.camera.punchAt ?? 0}
            shakePx={shot.camera.shakePx ?? 3}
          >
            {rawMedia}
          </AnimeCamera2D>
        ) : (
          rawMedia
        );

        const body = shot.impact ? (
          <PixelImpactFrame
            triggerFrame={shot.impact.triggerFrame ?? 0}
            centerX={shot.impact.centerX}
            centerY={shot.impact.centerY}
            variant={shot.impact.variant ?? "vermilionGold"}
            decayFrames={shot.impact.decayFrames ?? 8}
            captionScrim={shot.impact.captionScrim ?? true}
          >
            {framedMedia}
          </PixelImpactFrame>
        ) : (
          framedMedia
        );

        return (
          <Sequence key={shot.id} from={shot.startFrame} durationInFrames={shot.durationFrames}>
            {shot.backdrop ? (
              <AnimeBackdrop2D
                mood={shot.backdrop.mood}
                colorA={shot.backdrop.colorA}
                colorB={shot.backdrop.colorB}
                accent={shot.backdrop.accent}
                centerX={shot.backdrop.centerX}
                centerY={shot.backdrop.centerY}
                seed={shot.backdrop.seed}
              />
            ) : null}
            <div style={{ position: "absolute", left: 0, top: 0, width: 270, height: 480, zIndex: 4 }}>
              {body}
            </div>
            {shot.wipeIn ? (
              <AnimeTransitionWipe
                mode={shot.wipeIn.mode ?? "mangaDiagonal"}
                durationFrames={shot.wipeIn.durationFrames ?? 8}
                color={shot.wipeIn.color}
                accentColor={shot.wipeIn.accentColor}
              />
            ) : null}
          </Sequence>
        );
      })}

      {particles ? (
        <AmbientBioParticles2D
          count={particles.count ?? 24}
          minY={particles.minY}
          maxY={particles.maxY}
          seed={particles.seed}
          opacity={particles.opacity ?? 0.28}
          speed={particles.speed}
          colors={particles.colors}
          fillBackdrop={particles.fillBackdrop ?? false}
        />
      ) : null}

      {loop ? (
        <Sequence from={loop.startFrame} durationInFrames={loop.durationFrames}>
          {loop.mode === "iris" ? (
            <BayerIrisLoop
              durationFrames={loop.durationFrames}
              fromSrc={loop.fromSrc}
              toSrc={loop.toSrc}
              centerX={loop.centerX}
              centerY={loop.centerY}
              closeFrames={loop.closeFrames}
            />
          ) : (
            <BayerCrossDitherLoop
              durationFrames={loop.durationFrames}
              fromSrc={loop.fromSrc}
              toSrc={loop.toSrc}
              ditherFrames={loop.ditherFrames ?? 6}
            />
          )}
        </Sequence>
      ) : null}

      {callouts.map((c, idx) => (
        <Sequence key={`callout-${idx}-${c.label}`} from={c.startFrame} durationInFrames={c.durationFrames}>
          <PixelPillCallout
            label={c.label}
            x={c.x}
            y={c.y}
            targetX={c.targetX}
            targetY={c.targetY}
            accentColor={c.accentColor}
            fontSize={c.fontSize}
            excludeBoxes={c.excludeBoxes}
          />
        </Sequence>
      ))}

      {mangaSfx.map((s, idx) => (
        <Sequence key={`msfx-${idx}-${s.text}`} from={s.startFrame} durationInFrames={s.durationFrames}>
          <MangaSfxStamp
            text={s.text}
            x={s.x}
            y={s.y}
            size={s.size ?? "lg"}
            color={s.color}
            rimColor={s.rimColor}
            stepX={s.stepX}
            stepY={s.stepY}
            jitter={s.jitter ?? 1}
            slamIn={s.slamIn ?? true}
            excludeBoxes={s.excludeBoxes}
          />
        </Sequence>
      ))}

      {captions.map((cap, idx) => (
        <Sequence key={`cap-${idx}`} from={cap.startFrame} durationInFrames={cap.durationFrames}>
          <AnimeCaption
            lines={cap.lines}
            y={cap.y}
            baseSize={cap.baseSize}
            skipPopOnFrame0={cap.skipPopOnFrame0 ?? cap.startFrame === 0}
            polarity={cap.polarity ?? "darkBg"}
            captionStyle={cap.captionStyle}
            accentColor={cap.accentColor}
            scrim={cap.scrim ?? false}
            emote={cap.emote}
            emotePos={cap.emotePos}
            sfxStamp={cap.sfxStamp}
            sfxColor={cap.sfxColor}
            sfxPos={cap.sfxPos}
            sfxOpacity={cap.sfxOpacity}
            sfxSize={cap.sfxSize}
            excludeBoxes={cap.excludeBoxes}
          />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

import React from "react";
import { AbsoluteFill, Sequence, useVideoConfig } from "remotion";
import { WarpTunnelCanvas } from "./WarpTunnelCanvas";
import { NeuralPulseOverlay } from "./NeuralPulseOverlay";
import { CinemaCaption } from "./CinemaCaption";

/**
 * 6.0s (144f @ 24fps, 270x480) Pixel-Cinema Hybrid v3.0 smoke test.
 * 0.0-3.0s: WarpTunnelCanvas cool blue -> warm gold + "WHY DO YOU SEE THIS?"
 * 3.0-6.0s: NeuralPulseOverlay impulses + color wave + "IT ALL HITS AT ONCE."
 */
export const V3SmokeTest: React.FC = () => {
  const { fps } = useVideoConfig();
  const half = fps * 3; // 72 frames

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#090C14",
        overflow: "hidden",
        imageRendering: "pixelated",
      }}
    >
      <Sequence from={0} durationInFrames={half}>
        <WarpTunnelCanvas durationFrames={half} speed={1.15} />
        <CinemaCaption text="WHY DO YOU SEE THIS?" y={86} fontSize={14} />
      </Sequence>

      <Sequence from={half} durationInFrames={half}>
        <NeuralPulseOverlay durationFrames={half} pathCount={9} pulseSpeed={1.25} />
        <CinemaCaption text="IT ALL HITS AT ONCE." y={86} fontSize={14} />
      </Sequence>
    </AbsoluteFill>
  );
};

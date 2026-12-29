import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";

export type AnimeCameraPreset =
  | "wide"
  | "medium"
  | "mcu"
  | "ecu"
  | "offCenterL"
  | "offCenterR"
  | "panLR"
  | "panRL"
  | "tiltUp"
  | "tiltDown"
  | "zoomPunch";

export interface AnimeCamera2DProps {
  preset?: AnimeCameraPreset;
  /** Duration of the current shot in frames (used for smooth integer pan/tilt progress). */
  durationFrames?: number;
  /** Local frame index for zoomPunch trigger (defaults to 0). */
  punchAt?: number;
  /** Extra integer shake amplitude on zoomPunch (default 3px). */
  shakePx?: number;
  children: React.ReactNode;
}

const PUNCH_SEQ: readonly (readonly [number, number, number])[] = [
  [-3, 2, 18],
  [3, -2, 12],
  [-2, 1, 7],
  [1, -1, 3],
  [-1, 0, 1],
];

/**
 * Pure integer pixel-snapped camera framing & movement container (v4.2).
 * Uses ONLY integer left/top + integer width/height crop offsets — ZERO fractional CSS scale or rotate.
 */
export const AnimeCamera2D: React.FC<AnimeCamera2DProps> = ({
  preset = "wide",
  durationFrames = 60,
  punchAt = 0,
  shakePx = 3,
  children,
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();

  const u = Math.max(0, Math.min(1, frame / Math.max(1, durationFrames - 1)));
  // Ease-out quad quantized into integer pixel steps
  const ease = 1 - (1 - u) * (1 - u);

  let grow = 0;
  let offsetX = 0;
  let offsetY = 0;

  switch (preset) {
    case "medium":
      grow = 14;
      offsetY = -4;
      break;
    case "mcu":
      grow = 26;
      offsetY = -10;
      break;
    case "ecu":
      grow = 42;
      offsetY = -18;
      break;
    case "offCenterL":
      grow = 10;
      offsetX = -24;
      break;
    case "offCenterR":
      grow = 10;
      offsetX = 24;
      break;
    case "panLR":
      grow = 22;
      offsetX = Math.round(-18 + 36 * ease);
      break;
    case "panRL":
      grow = 22;
      offsetX = Math.round(18 - 36 * ease);
      break;
    case "tiltUp":
      grow = 20;
      offsetY = Math.round(14 - 28 * ease);
      break;
    case "tiltDown":
      grow = 20;
      offsetY = Math.round(-14 + 28 * ease);
      break;
    case "zoomPunch": {
      const dt = frame - punchAt;
      if (dt >= 0 && dt < PUNCH_SEQ.length) {
        const [sx, sy, g] = PUNCH_SEQ[dt];
        const mul = shakePx / 3;
        grow = g;
        offsetX = Math.round(sx * mul);
        offsetY = Math.round(sy * mul);
      }
      break;
    }
    case "wide":
    default:
      break;
  }

  const gw = Math.round(grow * 2);
  const gh = Math.round((gw * height) / width);
  const left = Math.round(-gw / 2 + offsetX);
  const top = Math.round(-gh / 2 + offsetY);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          left,
          top,
          width: width + gw,
          height: height + gh,
          imageRendering: "pixelated",
        }}
      >
        {children}
      </div>
    </div>
  );
};

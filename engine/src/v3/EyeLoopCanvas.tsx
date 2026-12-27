import React, { useEffect, useRef } from "react";
import { Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface EyeLoopCanvasProps {
  durationFrames: number;
}

const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

/**
 * Ep 03 Shot 6 (270x480 @ 24fps): Stylized teal-amber eye clears radially out of dark pixel-static,
 * opens via circular bright iris wipe directly into ep03_shot1_frame0.png, and retreats vignette
 * cleanly to all 4 corners so the final frame matches 00:00 seamlessly.
 */
export const EyeLoopCanvas: React.FC<EyeLoopCanvasProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  // Phase A (0..38): Eye clears from dark pixel static + subtle blink
  // Phase B (38..56): Circular iris aperture wipe reveals Shot 1 Frame 0
  // Phase C (56..durationFrames-1): Shot 1 Frame 0 vignette retreats cleanly to 4 corners (exact match at last frame!)
  const inRoomPhase = frame >= 38;
  const roomWipeProg = clamp01((frame - 38) / 18);
  const vigRetreatProg = clamp01((frame - 52) / Math.max(1, durationFrames - 60));

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    const cx = width * 0.5;
    const cy = 240;

    if (!inRoomPhase) {
      // Phase A: Chunky 2px dark pixel static clearing radially outward from glowing iris!
      const clearU = clamp01(frame / 32);
      const clearR = 14 + clearU * 235;
      const blk = 2;
      for (let y = 0; y < height; y += blk) {
        const bRow = BAYER4[(y >> 1) & 3];
        for (let x = 0; x < width; x += blk) {
          const d = Math.hypot(x - cx, (y - cy) * 0.86);
          const t = clamp01((d - clearR) / 48);
          const thresh = bRow[(x >> 1) & 3] / 16;
          if (t > thresh) {
            ctx.fillStyle = "#090C14";
            ctx.fillRect(x, y, blk, blk);
          } else if (Math.abs(d - clearR) < 12 && ((x * 13 + y * 7 + frame * 19) % 23) === 0) {
            ctx.fillStyle = "#FFF4B8";
            ctx.fillRect(x, y, blk, blk);
          }
        }
      }
      // Smooth curved anatomical eyelid blink closure on f18..f23 matching ep03_shot6_eye_closeup.png tan skin (#EFB98A)
      if (frame >= 18 && frame <= 23) {
        const lid = frame <= 20 ? (frame - 17) / 3 : (24 - frame) / 4;
        const dropY = Math.round(188 + lid * 54);
        const riseY = Math.round(290 - lid * 52);
        ctx.fillStyle = "#EFB98A";
        ctx.beginPath();
        ctx.moveTo(28, 178);
        ctx.lineTo(242, 178);
        ctx.lineTo(242, 240);
        ctx.quadraticCurveTo(cx, dropY + 12, 28, 240);
        ctx.closePath();
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(28, 304);
        ctx.lineTo(242, 304);
        ctx.lineTo(242, 240);
        ctx.quadraticCurveTo(cx, riseY - 10, 28, 240);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = "#090C14";
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.moveTo(46, 240);
        ctx.quadraticCurveTo(cx, dropY + 12, 224, 240);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(52, 240);
        ctx.quadraticCurveTo(cx, riseY - 10, 218, 240);
        ctx.stroke();
      }
      return;
    }

    // Phase B: Brief circular iris aperture flash expanding cleanly over the reveal
    if (frame < 56) {
      const r = Math.round(roomWipeProg * 285);
      const blk = 2;
      for (let y = 0; y < height; y += blk) {
        const bRow = BAYER4[(y >> 1) & 3];
        for (let x = 0; x < width; x += blk) {
          const d = Math.hypot(x - 138, (y - 208) * 0.9);
          if (d > r + 18) {
            ctx.fillStyle = "#090C14";
            ctx.fillRect(x, y, blk, blk);
          } else if (d > r) {
            const t = (d - r) / 18;
            if (t > bRow[(x >> 1) & 3] / 16) {
              ctx.fillStyle = "#FFF4B8";
              ctx.fillRect(x, y, blk, blk);
            }
          }
        }
      }
      return;
    }

    // Phase C: Exact pixel-stepped vignette retreating cleanly to all 4 corners -> 0 vignette on final frames!
    if (vigRetreatProg < 0.98) {
      const innerR = 0.72 + vigRetreatProg * 0.85;
      const blk = 2;
      for (let y = 0; y < height; y += blk) {
        const bRow = BAYER4[(y >> 1) & 3];
        for (let x = 0; x < width; x += blk) {
          const dist = Math.hypot((x - 138) / 142, (y - 216) / 245);
          const t = clamp01((dist - innerR) / 0.24);
          if (t > bRow[(x >> 1) & 3] / 16) {
            ctx.fillStyle = "#090C14";
            ctx.fillRect(x, y, blk, blk);
          }
        }
      }
    }
  }, [frame, width, height, inRoomPhase, roomWipeProg, vigRetreatProg]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden", backgroundColor: "#090C14" }}>
      <Img
        src={staticFile(inRoomPhase ? "ep03/ep03_shot1_frame0.png" : "ep03/ep03_shot6_eye_closeup.png")}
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

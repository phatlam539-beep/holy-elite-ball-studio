import React, { useEffect, useRef } from "react";
import { Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface GravityDrainCanvasProps {
  durationFrames: number;
}

const cubic = (p0: number, p1: number, p2: number, p3: number, t: number): number => {
  const m = 1 - t;
  return m * m * m * p0 + 3 * m * m * t * p1 + 3 * m * t * t * p2 + t * t * t * p3;
};

const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

interface Vessel {
  p0: [number, number];
  p1: [number, number];
  p2: [number, number];
  p3: [number, number];
  rate: number;
  packets: number;
}

const CX = 135;
// Exact coordinates matching scripts/build_ep03_plates.py ep03_shot2_body_plate.png (270x620)
const VESSELS: Vessel[] = [
  // Left/right carotids draining down from cranial chamber -> heart
  { p0: [CX - 8, 118], p1: [CX - 10, 152], p2: [CX - 10, 186], p3: [CX - 4, 218], rate: 1.0, packets: 5 },
  { p0: [CX + 8, 118], p1: [CX + 10, 152], p2: [CX + 10, 186], p3: [CX + 4, 218], rate: 1.0, packets: 5 },
  // Descending aorta
  { p0: [CX, 220], p1: [CX - 3, 272], p2: [CX + 3, 336], p3: [CX, 386], rate: 1.25, packets: 8 },
  // Iliac -> femoral legs
  { p0: [CX, 384], p1: [CX - 20, 410], p2: [CX - 25, 496], p3: [CX - 26, 588], rate: 1.15, packets: 7 },
  { p0: [CX, 384], p1: [CX + 20, 410], p2: [CX + 25, 496], p3: [CX + 26, 588], rate: 1.15, packets: 7 },
  // Subtle arm drainage
  { p0: [CX - 10, 214], p1: [CX - 50, 216], p2: [CX - 66, 260], p3: [CX - 72, 338], rate: 0.72, packets: 4 },
  { p0: [CX + 10, 214], p1: [CX + 50, 216], p2: [CX + 66, 260], p3: [CX + 72, 338], rate: 0.72, packets: 4 },
];

/**
 * Ep 03 Shot 2 (270x480 @ 24fps): Downward vertical pan over translucent anatomical silhouette
 * as glowing crimson-gold blood packets drain downward into legs while the head dims cool blue.
 */
export const GravityDrainCanvas: React.FC<GravityDrainCanvasProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const prog = clamp01(frame / Math.max(1, durationFrames - 1));
  // Smooth ease-in-out pan over tall 270x620 body plate (0 -> -140 integer px)
  const ease = prog * prog * (3 - 2 * prog);
  const panY = Math.round(-ease * 140);
  const tSec = frame / 24;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    // 1. Dim upper head/brain cavity smoothly to cool dark blue as blood leaves
    const headAlpha = clamp01(prog * 1.15) * 0.62;
    const hx = CX;
    const hy = Math.round(112 + panY);
    if (hy > -40 && headAlpha > 0.02) {
      const dim = ctx.createRadialGradient(hx, hy, 4, hx, hy, 34);
      dim.addColorStop(0, `rgba(10, 24, 62, ${headAlpha.toFixed(2)})`);
      dim.addColorStop(1, "rgba(10, 24, 62, 0)");
      ctx.fillStyle = dim;
      ctx.fillRect(hx - 34, hy - 34, 68, 68);
    }

    // 2. Additive glowing crimson-gold blood streams racing downward
    ctx.save();
    ctx.globalCompositeOperation = "lighter";

    for (let vi = 0; vi < VESSELS.length; vi++) {
      const v = VESSELS[vi];
      for (let pk = 0; pk < v.packets; pk++) {
        const uHead = (tSec * v.rate + pk / v.packets) % 1.0;
        const isCarotid = vi <= 1;
        // Fade carotid brightness slightly as head drains late in shot
        const fade = isCarotid ? Math.max(0.28, 1.0 - prog * 0.72) : 0.7 + prog * 0.3;

        for (let tr = 4; tr >= 0; tr--) {
          const u = uHead - tr * 0.032;
          if (u < 0 || u > 1) continue;
          const bx = Math.round(cubic(v.p0[0], v.p1[0], v.p2[0], v.p3[0], u));
          const by = Math.round(cubic(v.p0[1], v.p1[1], v.p2[1], v.p3[1], u) + panY);
          if (by < -8 || by > height + 8) continue;

          const fall = (1 - tr / 5) * fade;
          if (tr === 0) {
            const g = ctx.createRadialGradient(bx, by, 0, bx, by, 6);
            g.addColorStop(0, `rgba(255, 224, 112, ${(0.9 * fall).toFixed(2)})`);
            g.addColorStop(0.5, `rgba(255, 68, 92, ${(0.55 * fall).toFixed(2)})`);
            g.addColorStop(1, "rgba(0, 0, 0, 0)");
            ctx.fillStyle = g;
            ctx.fillRect(bx - 6, by - 6, 12, 12);
            ctx.fillStyle = "#FFF4B8";
            ctx.fillRect(bx - 1, by - 1, 3, 3);
          } else {
            ctx.fillStyle = `rgba(255, 72, 92, ${(0.52 * fall).toFixed(2)})`;
            ctx.fillRect(bx - 1, by - 1, 3, 3);
          }
        }
      }
    }

    // 3. Lower leg venous pooling glow swelling smoothly as gravity pulls blood down
    const poolAmt = clamp01((prog - 0.15) / 0.85);
    if (poolAmt > 0.02) {
      for (const lx of [CX - 26, CX + 26]) {
        const ly = Math.round(548 + panY);
        const r = Math.round(14 + poolAmt * 22);
        const pg = ctx.createRadialGradient(lx, ly, 2, lx, ly, r);
        pg.addColorStop(0, `rgba(255, 198, 72, ${(0.45 * poolAmt).toFixed(2)})`);
        pg.addColorStop(0.45, `rgba(255, 58, 86, ${(0.52 * poolAmt).toFixed(2)})`);
        pg.addColorStop(1, "rgba(0, 0, 0, 0)");
        ctx.fillStyle = pg;
        ctx.fillRect(lx - r, ly - r, r * 2, r * 2);
      }
    }

    // 4. Subtle twinkling ambient pixel stars (strictly integer coords)
    for (let i = 0; i < 14; i++) {
      const sx = (i * 53 + 17) % width;
      const sy = (i * 97 + 29) % height;
      const on = ((frame + i * 7) % 18) < 4;
      if (on) {
        ctx.fillStyle = i % 3 === 0 ? "rgba(255, 224, 132, 0.72)" : "rgba(182, 198, 240, 0.65)";
        ctx.fillRect(sx, sy, 2, 2);
      }
    }

    ctx.restore();
  }, [frame, width, height, panY, prog, tSec]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden", backgroundColor: "#0D1324" }}>
      <Img
        src={staticFile("ep03/ep03_shot2_body_plate.png")}
        style={{
          position: "absolute",
          left: 0,
          top: panY,
          width: 270,
          height: 620,
          imageRendering: "pixelated",
        }}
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

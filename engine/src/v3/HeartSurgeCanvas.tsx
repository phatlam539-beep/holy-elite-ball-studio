import React, { useEffect, useRef } from "react";
import { Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface HeartSurgeCanvasProps {
  durationFrames: number;
}

const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;
const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

const mixColor = (c1: [number, number, number], c2: [number, number, number], t: number): string => {
  const u = clamp01(t);
  return `rgb(${Math.round(lerp(c1[0], c2[0], u))},${Math.round(lerp(c1[1], c2[1], u))},${Math.round(
    lerp(c1[2], c2[2], u)
  )})`;
};

const cubic = (p0: number, p1: number, p2: number, p3: number, t: number): number => {
  const m = 1 - t;
  return m * m * m * p0 + 3 * m * m * t * p1 + 3 * m * t * t * p2 + t * t * t * p3;
};

// Synced lub-dub contractions at 10.2s (lf=14), 11.1s (lf=36), 12.0s (lf=58), 12.9s (lf=79)
const BEAT_FRAMES = [14, 36, 58, 79];

/**
 * Ep 03 Shot 4 (270x480 @ 24fps): Macro anatomical heart + carotid arteries.
 * Shifts cool blue -> blazing amber-gold/crimson with integer-snapped lub-dub contractions
 * blasting luminous blood pulses straight upward through tightening vessels.
 */
export const HeartSurgeCanvas: React.FC<HeartSurgeCanvasProps> = ({ durationFrames }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const prog = clamp01(frame / Math.max(1, durationFrames - 1));
  const heat = clamp01((frame - 8) / 30); // Shifts cool blue -> blazing crimson-gold cleanly around first beat!

  // Compute integer squash/stretch delta (lub = tight squeeze + expand, dub = quick second kick)
  let beatSqueeze = 0;
  let pulseWave = -1;
  for (const bf of BEAT_FRAMES) {
    const dt = frame - bf;
    if (dt >= 0 && dt < 22) {
      if (dt < 3) beatSqueeze = Math.max(beatSqueeze, 1.0);       // lub squeeze
      else if (dt < 6) beatSqueeze = Math.max(beatSqueeze, 0.3);  // slight release
      else if (dt < 9) beatSqueeze = Math.max(beatSqueeze, 0.85); // dub kick
      else if (dt < 13) beatSqueeze = Math.max(beatSqueeze, -0.35); // recoil swell
      pulseWave = Math.max(pulseWave, dt / 20);
    }
  }

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    const cx = 135;
    const cy = 286;
    const sqX = Math.round(beatSqueeze * -7);
    const sqY = Math.round(beatSqueeze * 5);
    const vesselTight = Math.round(heat * 3); // Tightening vasoconstriction visual!

    // Palette shifts dim cool blue -> blazing amber-gold / crimson
    const heartDk = mixColor([28, 48, 108], [138, 22, 42], heat);
    const heartMd = mixColor([52, 92, 168], [224, 52, 68], heat);
    const heartHi = mixColor([112, 178, 238], [255, 198, 68], heat);
    const vesCore = mixColor([78, 132, 204], [255, 152, 48], heat);

    // Subtle ambient aura behind heart
    const auraR = Math.round(68 + beatSqueeze * 12 + heat * 24);
    const aura = ctx.createRadialGradient(cx, cy, 8, cx, cy, auraR);
    aura.addColorStop(0, heat > 0.3 ? `rgba(255, 168, 48, ${(0.22 + beatSqueeze * 0.16).toFixed(2)})` : "rgba(56, 128, 255, 0.22)");
    aura.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = aura;
    ctx.fillRect(cx - auraR, cy - auraR, auraR * 2, auraR * 2);

    // Thick carotid/aortic arch arteries climbing cleanly to the top of the frame
    const arteries: Array<[[number, number], [number, number], [number, number], [number, number]]> = [
      [[cx - 10, 228], [cx - 32, 160], [cx - 36, 92], [cx - 34, -8]],
      [[cx, 224], [cx, 148], [cx + 2, 74], [cx, -8]],
      [[cx + 12, 228], [cx + 34, 160], [cx + 38, 92], [cx + 36, -8]],
    ];

    const drawCurve = (
      seg: [[number, number], [number, number], [number, number], [number, number]],
      lw: number,
      col: string
    ) => {
      ctx.strokeStyle = col;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(seg[0][0], seg[0][1]);
      ctx.bezierCurveTo(seg[1][0], seg[1][1], seg[2][0], seg[2][1], seg[3][0], seg[3][1]);
      ctx.stroke();
    };

    for (const seg of arteries) {
      drawCurve(seg, 20 - vesselTight, "#090C14");
      drawCurve(seg, 13 - vesselTight, heartDk);
      drawCurve(seg, 7 - Math.round(vesselTight * 0.5), heartMd);
      drawCurve(seg, 2, vesCore);
    }

    // Thick muscular aortic arch curving out of left ventricle
    const arch: [[number, number], [number, number], [number, number], [number, number]] = [
      [cx - 8, cy - 30], [cx - 50, 198], [cx + 46, 196], [cx + 30, 250],
    ];
    drawCurve(arch, 28, "#090C14");
    drawCurve(arch, 20, heartDk);
    drawCurve(arch, 12, heartMd);
    drawCurve(arch, 4, heartHi);

    // Bold stylized 16-bit anatomical heart (integer squash/stretch lub-dub, NO fractional CSS scale!)
    const hw = 58 + sqX;
    const hh = 64 + sqY;
    const drawHeartShape = (pad: number, fill: string) => {
      ctx.fillStyle = fill;
      ctx.beginPath();
      ctx.moveTo(cx, cy + hh + pad);
      ctx.bezierCurveTo(cx - hw - 18 - pad, cy + 28, cx - hw - 16 - pad, cy - hh * 0.75 - pad, cx - 12, cy - hh * 0.65 - pad);
      ctx.bezierCurveTo(cx - 2, cy - hh * 0.9 - pad, cx + 18, cy - hh * 0.95 - pad, cx + 26, cy - hh * 0.58 - pad);
      ctx.bezierCurveTo(cx + hw + 18 + pad, cy - hh * 0.62 - pad, cx + hw + 14 + pad, cy + 32, cx, cy + hh + pad);
      ctx.closePath();
      ctx.fill();
    };
    drawHeartShape(5, "#090C14");
    drawHeartShape(0, heartDk);

    // Mid-tone cel fill shifted slightly up-left
    ctx.save();
    ctx.translate(-3, -3);
    drawHeartShape(-7, heartMd);
    ctx.restore();

    // Right-ventricle cel shadow crescent + soft upper-left golden/cyan highlight (NO lollipop-stick line!)
    ctx.save();
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = heartHi;
    ctx.beginPath();
    ctx.ellipse(cx - 24 + Math.round(sqX * 0.3), cy - 18, 10, 18, -0.35, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = heartDk;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(cx + 8, cy - 26);
    ctx.quadraticCurveTo(cx + 26, cy + 8, cx + 6, cy + 48);
    ctx.stroke();
    ctx.strokeStyle = "#090C14";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(cx - 12, cy + 2);
    ctx.quadraticCurveTo(cx + 4, cy + 16, cx + 12, cy + 44);
    ctx.stroke();
    ctx.restore();

    // Blasting luminous blood pulses rocketing straight upward through carotids!
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    for (const bf of BEAT_FRAMES) {
      const dt = frame - bf;
      if (dt < 0 || dt > 28) continue;
      const uBase = dt / 24;
      for (let ai = 0; ai < arteries.length; ai++) {
        const seg = arteries[ai];
        for (let tr = 5; tr >= 0; tr--) {
          const u = uBase - tr * 0.055;
          if (u < 0 || u > 1) continue;
          const px = Math.round(cubic(seg[0][0], seg[1][0], seg[2][0], seg[3][0], u));
          const py = Math.round(cubic(seg[0][1], seg[1][1], seg[2][1], seg[3][1], u));
          const f = 1 - tr / 6;
          if (tr === 0) {
            const g = ctx.createRadialGradient(px, py, 0, px, py, 10);
            g.addColorStop(0, "rgba(255, 250, 210, 0.95)");
            g.addColorStop(0.5, "rgba(255, 168, 48, 0.65)");
            g.addColorStop(1, "rgba(0, 0, 0, 0)");
            ctx.fillStyle = g;
            ctx.fillRect(px - 10, py - 10, 20, 20);
          } else {
            const g = ctx.createRadialGradient(px, py, 0, px, py, 4);
            g.addColorStop(0, `rgba(255, 198, 86, ${(0.68 * f).toFixed(2)})`);
            g.addColorStop(1, "rgba(0, 0, 0, 0)");
            ctx.fillStyle = g;
            ctx.fillRect(px - 4, py - 4, 8, 8);
          }
        }
      }
    }

    // Subtle heartbeat flash ring around heart on peak lub-dub
    if (pulseWave >= 0 && pulseWave < 1) {
      const ringR = Math.round(46 + pulseWave * 68);
      ctx.beginPath();
      ctx.arc(cx, cy, ringR, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(255, 208, 92, ${(0.45 * (1 - pulseWave)).toFixed(2)})`;
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    ctx.restore();
  }, [frame, width, height, prog, heat, beatSqueeze, pulseWave]);

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width, height, overflow: "hidden", backgroundColor: "#0D1324" }}>
      <Img
        src={staticFile("ep03/ep03_shot4_chest_bg.png")}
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

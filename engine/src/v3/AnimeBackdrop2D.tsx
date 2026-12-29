import React, { useEffect, useRef } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { JP_PALETTE } from "./jpPalette";
import { BAYER4 } from "./pixelPrimitives";

export type AnimeBackdropMood =
  | "sunburstPop"
  | "shoujoSparkle"
  | "screentoneHalftone"
  | "speedStripes"
  | "shockLightning"
  | "bioCutaway";

export interface AnimeBackdrop2DProps {
  mood: AnimeBackdropMood;
  /** Primary background tone override (optional). */
  colorA?: string;
  /** Secondary alternating / gradient tone override (optional). */
  colorB?: string;
  /** Accent spark / bolt / stripe color override (optional). */
  accent?: string;
  /** Sunburst / radial center X (native 270x480). */
  centerX?: number;
  /** Sunburst / radial center Y (native 270x480). */
  centerY?: number;
  /** Animation step cadence (1 = 24fps, 2 = 12fps anime twos). */
  stepFrames?: 1 | 2;
  /** Deterministic PRNG seed for stars/bolts. */
  seed?: number;
}

const mulberry32 = (seed: number): (() => number) => {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

/** Helper: polarity recommended for captions rendered over each backdrop mood. */
export const getBackdropPolarity = (mood: AnimeBackdropMood): "darkBg" | "brightBg" => {
  if (mood === "shockLightning" || mood === "bioCutaway") return "darkBg";
  return "brightBg";
};

/**
 * Pure Canvas 2D dynamic Japanese anime backdrop system (v4.2).
 * Zero WebGL, zero CSS blur, integer pixel-snapped — replaces flat monotonous #12102B backgrounds.
 */
export const AnimeBackdrop2D: React.FC<AnimeBackdrop2DProps> = ({
  mood,
  colorA,
  colorB,
  accent,
  centerX = 135,
  centerY = 264,
  stepFrames = 2,
  seed = 4242,
}) => {
  const rawFrame = useCurrentFrame();
  const frame = Math.floor(rawFrame / stepFrames) * stepFrames;
  const { width, height } = useVideoConfig();
  const ref = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, width, height);

    if (mood === "sunburstPop") {
      // Nichijou / Cells-at-Work radial alternating sunburst rays (2px pixel-snapped raster)
      const cA = colorA ?? JP_PALETTE.festivalGold;
      const cB = colorB ?? JP_PALETTE.flashWhite;
      const cAcc = accent ?? JP_PALETTE.peachPop;
      const numRays = 16;
      const spin = frame * 0.028;

      ctx.fillStyle = cB;
      ctx.fillRect(0, 0, width, height);

      const blk = 2;
      for (let y = 0; y < height; y += blk) {
        const dy = y - centerY;
        for (let x = 0; x < width; x += blk) {
          const dx = x - centerX;
          const ang = Math.atan2(dy, dx) + spin;
          const idx = Math.floor((((ang + Math.PI * 3) / (Math.PI * 2)) * numRays) % numRays);
          if (idx % 2 === 0) {
            ctx.fillStyle = cA;
            ctx.fillRect(x, y, blk, blk);
          } else if (idx % 4 === 1 && Math.hypot(dx, dy) > 120) {
            // Subtle outer manga halftone warmth on cream rays
            const b = BAYER4[(y >> 1) & 3][(x >> 1) & 3];
            if (b < 4) {
              ctx.fillStyle = cAcc;
              ctx.fillRect(x, y, blk, blk);
            }
          }
        }
      }
      // Crisp warm center halo ring
      for (let dy = -38; dy <= 38; dy += 2) {
        for (let dx = -38; dx <= 38; dx += 2) {
          if (dx * dx + dy * dy <= 38 * 38) {
            ctx.fillStyle = JP_PALETTE.flashWhite;
            ctx.fillRect(Math.round(centerX + dx), Math.round(centerY + dy), 2, 2);
          }
        }
      }
      return;
    }

    if (mood === "shoujoSparkle") {
      // Bright sakura / peach / cream Bayer-stepped gradient + twinkling 4-point manga stars
      const cTop = colorA ?? JP_PALETTE.sakuraPink;
      const cMid = colorB ?? JP_PALETTE.sakuraSoft;
      const cBot = accent ?? JP_PALETTE.sunCream;
      const blk = 2;

      for (let y = 0; y < height; y += blk) {
        const u = y / height;
        const bRow = BAYER4[(y >> 1) & 3];
        for (let x = 0; x < width; x += blk) {
          const b = bRow[(x >> 1) & 3] / 16;
          if (u < 0.48) {
            ctx.fillStyle = u / 0.48 > b ? cMid : cTop;
          } else {
            ctx.fillStyle = (u - 0.48) / 0.52 > b ? cBot : cMid;
          }
          ctx.fillRect(x, y, blk, blk);
        }
      }

      // Drifting crisp pixel bokeh circles + 4-point stars
      const rng = mulberry32(seed);
      for (let i = 0; i < 20; i++) {
        const x0 = rng() * width;
        const y0 = rng() * height;
        const vy = 0.6 + rng() * 0.9;
        const py = Math.round(((y0 - frame * vy) % height + height) % height);
        const px = Math.round(x0 + Math.sin(frame / 18 + i) * 4);
        const sz = i % 3 === 0 ? 5 : 3;

        if (i % 2 === 0) {
          ctx.fillStyle = JP_PALETTE.flashWhite;
          ctx.fillRect(px - sz, py, sz * 2 + 2, 2);
          ctx.fillRect(px, py - sz, 2, sz * 2 + 2);
          ctx.fillStyle = JP_PALETTE.festivalGold;
          ctx.fillRect(px, py, 2, 2);
        } else {
          // Diamond pixel sparkle bokeh
          const r = 6 + (i % 4) * 3;
          ctx.globalAlpha = 0.45;
          ctx.fillStyle = JP_PALETTE.flashWhite;
          for (let dy = -r; dy <= r; dy += 2) {
            const span = r - Math.abs(dy);
            ctx.fillRect(px - span, py + dy, span * 2, 2);
          }
          ctx.globalAlpha = 1;
        }
      }
      return;
    }

    if (mood === "screentoneHalftone") {
      // Classic bright manga halftone gradient (sky-cyan + crisp teal dots, or override to pink/lilac)
      const cBg = colorA ?? JP_PALETTE.skyPop;
      const cDot = colorB ?? JP_PALETTE.electricCyan;
      const cDeep = accent ?? JP_PALETTE.softLilac;
      ctx.fillStyle = cBg;
      ctx.fillRect(0, 0, width, height);

      const cell = 8;
      const driftY = Math.floor(frame * 0.5) % cell;
      for (let gy = -cell; gy < height + cell; gy += cell) {
        const y = gy + driftY;
        const u = Math.max(0, Math.min(1, y / height));
        const dotSz = u < 0.28 || u > 0.72 ? 4 : u < 0.42 || u > 0.58 ? 3 : 2;
        const shift = ((Math.round(gy / cell) & 1) * cell) >> 1;
        for (let gx = -cell; gx < width + cell; gx += cell) {
          const x = gx + shift;
          ctx.fillStyle = u > 0.78 ? cDeep : cDot;
          ctx.fillRect(x, y, dotSz, dotSz);
        }
      }
      // Subtle crisp comic corner speed ticks
      ctx.fillStyle = JP_PALETTE.flashWhite;
      for (let i = 0; i < 6; i++) {
        const by = 170 + i * 32;
        ctx.fillRect(0, by, 24 + ((i + frame) % 3) * 10, 2);
        ctx.fillRect(width - (24 + ((i + frame + 1) % 3) * 10), by + 12, 34, 2);
      }
      return;
    }

    if (mood === "speedStripes") {
      // High-energy Persona/shonen sweeping diagonal graphic bands (integer staircase)
      const cA = colorA ?? JP_PALETTE.electricCyan;
      const cB = colorB ?? JP_PALETTE.festivalGold;
      const cC = accent ?? JP_PALETTE.flashWhite;
      ctx.fillStyle = cA;
      ctx.fillRect(0, 0, width, height);

      const period = 48;
      const scroll = (frame * 6) % period;
      const blk = 4;
      for (let y = 0; y < height; y += blk) {
        for (let x = 0; x < width; x += blk) {
          const phase = ((x + Math.round(y * 0.6) - scroll) % period + period) % period;
          if (phase < 16) {
            ctx.fillStyle = cB;
            ctx.fillRect(x, y, blk, blk);
          } else if (phase >= 16 && phase < 22) {
            ctx.fillStyle = cC;
            ctx.fillRect(x, y, blk, blk);
          } else if (phase >= 34 && phase < 38) {
            ctx.fillStyle = JP_PALETTE.sakuraPink;
            ctx.fillRect(x, y, blk, blk);
          }
        }
      }
      return;
    }

    if (mood === "shockLightning") {
      // Dramatic manga dread backdrop: deep indigo + vermilion/cyan jagged bolts + halftone corners
      const cBg = colorA ?? JP_PALETTE.indigoDeep;
      const cBolt = colorB ?? JP_PALETTE.electricCyan;
      const cRim = accent ?? JP_PALETTE.vermilionCoral;
      ctx.fillStyle = cBg;
      ctx.fillRect(0, 0, width, height);

      // Stepped vermilion shock vignette corners
      const blk = 4;
      for (let y = 0; y < height; y += blk) {
        const bRow = BAYER4[(y >> 2) & 3];
        for (let x = 0; x < width; x += blk) {
          const dist = Math.hypot((x - 135) / 135, (y - 240) / 240);
          if (dist > 0.78 && (dist - 0.78) * 2.1 > bRow[(x >> 2) & 3] / 16) {
            ctx.fillStyle = cRim;
            ctx.fillRect(x, y, blk, blk);
          }
        }
      }

      // Jagged anime lightning bolts jumping every 2f-4f
      const rng = mulberry32(seed + Math.floor(frame / 2) * 31);
      for (let b = 0; b < 5; b++) {
        let bx = Math.round(20 + rng() * (width - 40));
        let by = 148;
        const targetEnd = 360 + Math.floor(rng() * 110);
        while (by < targetEnd) {
          const stepY = 10 + Math.floor(rng() * 16);
          const nextX = Math.max(8, Math.min(width - 8, bx + Math.round((rng() - 0.5) * 34)));
          const segs = 6;
          for (let s = 0; s < segs; s++) {
            const px = Math.round(bx + ((nextX - bx) * s) / segs);
            const py = Math.round(by + (stepY * s) / segs);
            ctx.fillStyle = cRim;
            ctx.fillRect(px - 2, py, 6, 4);
            ctx.fillStyle = cBolt;
            ctx.fillRect(px - 1, py, 4, 3);
            ctx.fillStyle = JP_PALETTE.flashWhite;
            ctx.fillRect(px, py, 2, 2);
          }
          bx = nextX;
          by += stepY;
        }
      }
      return;
    }

    // Default: "bioCutaway" — graded midnight-teal -> indigo -> soft lilac glow (NOT flat #12102B!)
    const cTop = colorA ?? JP_PALETTE.indigoDeep;
    const cMid = colorB ?? JP_PALETTE.tealNight;
    const cGlow = accent ?? JP_PALETTE.indigoMid;
    const blk = 2;
    for (let y = 0; y < height; y += blk) {
      const u = y / height;
      const bRow = BAYER4[(y >> 1) & 3];
      for (let x = 0; x < width; x += blk) {
        const b = bRow[(x >> 1) & 3] / 16;
        const d = Math.hypot((x - centerX) / 118, (y - centerY) / 140);
        if (d < 0.95 && 1 - d > b * 0.9) {
          ctx.fillStyle = cGlow;
        } else {
          ctx.fillStyle = u > 0.35 && u < 0.85 && Math.abs(u - 0.6) < 0.25 ? cMid : cTop;
        }
        ctx.fillRect(x, y, blk, blk);
      }
    }
    // Crisp subtle horizontal scan-bar depth ribs
    ctx.globalAlpha = 0.22;
    ctx.fillStyle = JP_PALETTE.electricCyan;
    for (let y = 160; y < 380; y += 22) {
      ctx.fillRect(18, y + (frame % 4), 10, 1);
      ctx.fillRect(width - 28, y + 6 - (frame % 4), 10, 1);
    }
    ctx.globalAlpha = 1;
  }, [mood, colorA, colorB, accent, centerX, centerY, frame, width, height, seed]);

  return (
    <canvas
      ref={ref}
      width={width}
      height={height}
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        width,
        height,
        pointerEvents: "none",
        imageRendering: "pixelated",
        zIndex: 0,
      }}
    />
  );
};

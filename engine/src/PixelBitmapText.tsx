import React from "react";
import { PIXEL_GLYPHS_8X8 } from "./pixelFontData";

const INK = "#090C14";

export interface PixelBitmapTextProps {
  text: string;
  color: string;
  x?: number;
  y: number;
  scale?: 1 | 2;
  step?: number;
  align?: "center" | "left" | "right";
  width?: number;
  outline?: boolean;
  shadow?: boolean;
}

/**
 * Exact 1-bit SVG pixel text rendered from PressStart2P-Regular.ttf bitmasks.
 * Eliminates Windows Chromium ClearType blur and uneven stroke widths at 8px!
 * Every glyph sits strictly on native 180x320 integer coordinates.
 */
export const PixelBitmapText: React.FC<PixelBitmapTextProps> = ({
  text,
  color,
  x = 0,
  y,
  scale = 1,
  step,
  align = "center",
  width = 180,
  outline = true,
  shadow = true,
}) => {
  const upper = text.toUpperCase();
  const charStep = step ?? 8 * scale;
  const totalW = upper.length > 0 ? (upper.length - 1) * charStep + 7 * scale : 0;
  const totalH = 8 * scale;

  let drawX = x;
  if (align === "center") {
    drawX = x + Math.round((width - totalW) / 2);
  } else if (align === "right") {
    drawX = x + width - totalW;
  }

  // Build list of active integer pixel coords relative to (0,0)
  const pts: Array<[number, number]> = [];
  for (let i = 0; i < upper.length; i++) {
    const ch = upper[i];
    const rows = PIXEL_GLYPHS_8X8[ch] ?? PIXEL_GLYPHS_8X8[" "];
    const ox = i * charStep;
    for (let ry = 0; ry < 8; ry++) {
      const row = rows[ry];
      for (let rx = 0; rx < 8; rx++) {
        if (row[rx] === "1") {
          pts.push([ox + rx * scale, ry * scale]);
        }
      }
    }
  }

  const pad = 2;
  const svgW = totalW + pad * 2 + 1;
  const svgH = totalH + pad * 2 + 2;

  // Deduplicated 8-way 1px outline set (records all scale x scale pixels inside fgSet)
  const fgSet = new Set<string>();
  for (const [px, py] of pts) {
    for (let sx = 0; sx < scale; sx++) {
      for (let sy = 0; sy < scale; sy++) {
        fgSet.add(`${px + sx},${py + sy}`);
      }
    }
  }
  const outlinePts: Array<[number, number]> = [];
  if (outline) {
    const outSet = new Set<string>();
    const offsets = [
      [-1, -1],
      [0, -1],
      [1, -1],
      [-1, 0],
      [1, 0],
      [-1, 1],
      [0, 1],
      [1, 1],
    ];
    for (const [px, py] of pts) {
      for (const [dx, dy] of offsets) {
        for (let sx = 0; sx < scale; sx++) {
          for (let sy = 0; sy < scale; sy++) {
            const nx = px + sx + dx;
            const ny = py + sy + dy;
            const key = `${nx},${ny}`;
            if (!fgSet.has(key) && !outSet.has(key)) {
              outSet.add(key);
              outlinePts.push([nx, ny]);
            }
          }
        }
      }
    }
  }

  return (
    <svg
      width={svgW}
      height={svgH}
      viewBox={`0 0 ${svgW} ${svgH}`}
      shapeRendering="crispEdges"
      style={{
        position: "absolute",
        left: drawX - pad,
        top: Math.round(y) - pad,
        pointerEvents: "none",
        overflow: "visible",
      }}
    >
      {shadow &&
        pts.map(([px, py], i) => (
          <rect
            key={`s${i}`}
            x={px + pad + 1}
            y={py + pad + 2}
            width={scale}
            height={scale}
            fill={INK}
          />
        ))}
      {outline &&
        outlinePts.map(([px, py], i) => (
          <rect
            key={`o${i}`}
            x={px + pad}
            y={py + pad}
            width={1}
            height={1}
            fill={INK}
          />
        ))}
      {pts.map(([px, py], i) => (
        <rect
          key={`f${i}`}
          x={px + pad}
          y={py + pad}
          width={scale}
          height={scale}
          fill={color}
        />
      ))}
    </svg>
  );
};

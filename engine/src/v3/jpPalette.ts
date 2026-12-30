/** Shared Holy Elite Ball v4.3 Vibrant Japanese Anime Palette & Safe-Zone Constants (native 270x480). */
export const JP_PALETTE = {
  // Base shadows / voids (no dead pure-black monotony)
  ink: "#090C14",
  indigoDeep: "#12102B",
  indigoMid: "#1D1842",
  tealNight: "#0E1F38",

  // Saturated Japanese anime accents
  sakuraPink: "#FF78B7",
  sakuraSoft: "#FFD6EA",
  peachPop: "#FFB482",
  festivalGold: "#FFD043",
  sunCream: "#FFF3B8",
  electricCyan: "#3FE8FF",
  skyPop: "#CCF7FF",
  matchaMint: "#5CF2B0",
  vermilionCoral: "#FF4D6D",
  softLilac: "#B388FF",
  crispWhite: "#F5F7FA",
  flashWhite: "#FFF9E6",

  // Locked protagonist skin tones (Jay_Anime — NEVER lighten/"pale")
  jayMid: "#6E4229",
  jayShadow: "#4A2918",
  jayHighlight: "#8C5A3B",
} as const;

export const NATIVE_SIZE = { width: 270, height: 480 } as const;

export const SAFE_ZONES = {
  topExcluded: 55,       // 0..220 px @ 1080x1920
  bottomExcluded: 375,   // 1500..1920 px @ 1080x1920
  rightExcluded: 232,    // 930..1080 px @ 1080x1920
  leftMargin: 16,        // 0..64 px @ 1080x1920
  captionXMin: 18,
  captionXMax: 224,
  captionYMin: 65,
  captionYMax: 145,
  overlayXMin: 18,       // v4.3 strict safe overlay bounds
  overlayXMax: 224,
  overlayYMin: 65,
  overlayYMax: 365,
  fxCeilingY: 145,       // Legacy v4.1 FX ceiling (still respected by PixelImpactFrame default)
} as const;

/** Native 270x480 exclusion box `[x0, y0, x1, y1]` (e.g. face_bbox or active cut-in band). */
export type ExcludeBox = readonly [number, number, number, number];

export const rectsOverlap = (
  ax: number,
  ay: number,
  aw: number,
  ah: number,
  box: ExcludeBox,
  pad = 2
): boolean => {
  const [bx0, by0, bx1, by1] = box;
  return ax < bx1 + pad && ax + aw > bx0 - pad && ay < by1 + pad && ay + ah > by0 - pad;
};

export interface SafeBounds {
  xMin: number;
  xMax: number;
  yMin: number;
  yMax: number;
}

/**
 * Clamp overlay box `(x, y, w, h)` strictly inside v4.3 safe bounds (`x: 18..224, y: 65..365`)
 * and nudge deterministically outside any `excludeBoxes` (`face_bbox` / cut-in bands).
 */
export const clampAndAvoidBoxes = (
  x: number,
  y: number,
  w: number,
  h: number,
  excludeBoxes: readonly ExcludeBox[] = [],
  bounds: SafeBounds = {
    xMin: SAFE_ZONES.overlayXMin,
    xMax: SAFE_ZONES.overlayXMax,
    yMin: SAFE_ZONES.overlayYMin,
    yMax: SAFE_ZONES.overlayYMax,
  }
): [number, number] => {
  const maxX = Math.max(bounds.xMin, bounds.xMax - w);
  const maxY = Math.max(bounds.yMin, bounds.yMax - h);
  const clamp = (cx: number, cy: number): [number, number] => [
    Math.round(Math.max(bounds.xMin, Math.min(maxX, cx))),
    Math.round(Math.max(bounds.yMin, Math.min(maxY, cy))),
  ];

  let [bx, by] = clamp(x, y);
  if (!excludeBoxes.length || !excludeBoxes.some((b) => rectsOverlap(bx, by, w, h, b))) {
    return [bx, by];
  }

  // Generate candidate positions adjacent to each blocking box, pick nearest non-overlapping spot.
  const candidates: Array<[number, number]> = [];
  for (const [ex0, ey0, ex1, ey1] of excludeBoxes) {
    candidates.push(
      clamp(ex0 - w - 4, by),
      clamp(ex1 + 4, by),
      clamp(bx, ey0 - h - 4),
      clamp(bx, ey1 + 4),
      clamp(bounds.xMin, ey0 - h - 4),
      clamp(bounds.xMin, ey1 + 4),
      clamp(maxX, ey0 - h - 4),
      clamp(maxX, ey1 + 4),
      clamp(bounds.xMin, bounds.yMin),
      clamp(maxX, bounds.yMin),
      clamp(bounds.xMin, maxY),
      clamp(maxX, maxY)
    );
  }

  let best: [number, number] = [bx, by];
  let bestDist = Number.POSITIVE_INFINITY;
  for (const [cx, cy] of candidates) {
    if (excludeBoxes.some((b) => rectsOverlap(cx, cy, w, h, b))) continue;
    const dist = Math.hypot(cx - bx, cy - by);
    if (dist < bestDist) {
      bestDist = dist;
      best = [cx, cy];
    }
  }
  return best;
};

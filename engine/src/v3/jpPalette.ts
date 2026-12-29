/** Shared Holy Elite Ball v4.2 Vibrant Japanese Anime Palette & Safe-Zone Constants (native 270x480). */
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
  fxCeilingY: 145,       // Legacy v4.1 FX ceiling (still respected by PixelImpactFrame default)
} as const;

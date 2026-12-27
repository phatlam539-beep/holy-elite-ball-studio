import * as THREE from "three";
import { PALETTE } from "./palette";

function makeCanvasTexture(
  size: number,
  draw: (ctx: CanvasRenderingContext2D, s: number) => void,
  repeatX = 1,
  repeatY = 1
): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d")!;
  ctx.imageSmoothingEnabled = false;
  draw(ctx, size);

  const tex = new THREE.CanvasTexture(canvas);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/** Striated skeletal muscle sarcomere pixel-art texture (Z-discs + A/I bands). */
export function createMuscleTexture(): THREE.CanvasTexture {
  return makeCanvasTexture(64, (ctx, s) => {
    ctx.fillStyle = "#B91C1C";
    ctx.fillRect(0, 0, s, s);

    // Alternating sarcomere A-band / I-band striations
    for (let x = 0; x < s; x += 16) {
      ctx.fillStyle = "#DC2626";
      ctx.fillRect(x + 2, 0, 10, s);
      ctx.fillStyle = "#991B1B";
      ctx.fillRect(x + 12, 0, 3, s);
      // Dark Z-disc stepped line
      ctx.fillStyle = "#450A0A";
      ctx.fillRect(x, 0, 2, s);
    }

    // Horizontal myofibril pixel fibers + highlights
    for (let y = 0; y < s; y += 8) {
      ctx.fillStyle = y % 16 === 0 ? "rgba(248, 250, 252, 0.16)" : "rgba(9, 12, 20, 0.25)";
      ctx.fillRect(0, y, s, 2);
    }

    // Crisp pixel grain flecks (deterministic)
    for (let i = 0; i < 48; i++) {
      const px = ((i * 29 + 7) % 32) * 2;
      const py = ((i * 17 + 3) % 32) * 2;
      ctx.fillStyle = i % 2 === 0 ? "rgba(255, 210, 63, 0.18)" : "rgba(9, 12, 20, 0.28)";
      ctx.fillRect(px, py, 2, 2);
    }
  }, 2, 2);
}

/** Capillary vessel endothelium tiled pixel texture. */
export function createCapillaryTexture(): THREE.CanvasTexture {
  return makeCanvasTexture(64, (ctx, s) => {
    ctx.fillStyle = "#991B1B";
    ctx.fillRect(0, 0, s, s);

    for (let y = 0; y < s; y += 16) {
      const offset = (y / 16) % 2 === 0 ? 0 : 16;
      for (let x = -16; x < s; x += 32) {
        ctx.fillStyle = "#EF4444";
        ctx.fillRect(x + offset + 2, y + 2, 28, 12);
        ctx.fillStyle = "#FCA5A5";
        ctx.fillRect(x + offset + 4, y + 4, 8, 3);
      }
    }
  }, 3, 1);
}

/** Golden hexagonal adipose / fat lobule pixel-art texture. */
export function createFatTexture(): THREE.CanvasTexture {
  return makeCanvasTexture(64, (ctx, s) => {
    ctx.fillStyle = "#B45309";
    ctx.fillRect(0, 0, s, s);

    const drawCell = (cx: number, cy: number) => {
      ctx.fillStyle = "#FFD23F";
      ctx.fillRect(cx - 10, cy - 8, 20, 16);
      ctx.fillRect(cx - 12, cy - 4, 24, 8);
      ctx.fillStyle = "#FEF08A";
      ctx.fillRect(cx - 8, cy - 6, 8, 4);
    };

    for (let row = 0; row < 4; row++) {
      const cy = row * 16 + 8;
      const shift = row % 2 === 0 ? 0 : 16;
      for (let col = -1; col < 3; col++) {
        drawCell(col * 32 + 16 + shift, cy);
      }
    }
  }, 2, 2);
}

/** Mechanical-organic LDH dock plate pixel texture. */
export function createLdhDockTexture(): THREE.CanvasTexture {
  return makeCanvasTexture(64, (ctx, s) => {
    ctx.fillStyle = "#131B2E";
    ctx.fillRect(0, 0, s, s);

    // Beveled tech panel frame
    ctx.strokeStyle = "#38BDF8";
    ctx.lineWidth = 2;
    ctx.strokeRect(3, 3, s - 6, s - 6);

    // Diagonal hazard ticks + rivets
    ctx.fillStyle = "#1E293B";
    ctx.fillRect(8, 8, s - 16, s - 16);
    ctx.fillStyle = "#38BDF8";
    for (const [rx, ry] of [[8, 8], [s - 12, 8], [8, s - 12], [s - 12, s - 12]]) {
      ctx.fillRect(rx, ry, 4, 4);
    }
    // Micro grid lines
    ctx.fillStyle = "rgba(56, 189, 248, 0.22)";
    ctx.fillRect(8, 30, s - 16, 2);
    ctx.fillRect(30, 8, 2, s - 16);
  }, 2, 2);
}

/** Subtle solid pixel grid texture for molecules/props so nothing looks smooth plastic. */
export function createMicroDitherTexture(baseHex: string, speckHex: string): THREE.CanvasTexture {
  return makeCanvasTexture(32, (ctx, s) => {
    ctx.fillStyle = baseHex;
    ctx.fillRect(0, 0, s, s);
    ctx.fillStyle = speckHex;
    for (let y = 0; y < s; y += 4) {
      for (let x = 0; x < s; x += 4) {
        if (((x + y) / 4) % 2 === 0) {
          ctx.fillRect(x, y, 2, 2);
        }
      }
    }
  }, 2, 2);
}

export interface CelToonOptions {
  color: string;
  map?: THREE.Texture;
  rimColor?: string;
  rimStrength?: number;
  emissive?: string;
  emissiveIntensity?: number;
  side?: THREE.Side;
}

/**
 * 3-Band Cel/Toon ShaderMaterial with cool slate shadow tint, Fresnel rim light,
 * and NearestFilter pixel texture sampling.
 */
export function createCelToonMaterial(opts: CelToonOptions): THREE.ShaderMaterial {
  const fallbackTex = opts.map ?? createMicroDitherTexture(opts.color, PALETTE.surface);
  return new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: new THREE.Color(opts.color) },
      uShadowTint: { value: new THREE.Color("#10172A") },
      uRimColor: { value: new THREE.Color(opts.rimColor ?? PALETTE.cyan) },
      uRimStrength: { value: opts.rimStrength ?? 0.55 },
      uEmissive: { value: new THREE.Color(opts.emissive ?? "#000000") },
      uEmissiveIntensity: { value: opts.emissiveIntensity ?? 0.0 },
      uLightDir: { value: new THREE.Vector3(0.55, 0.78, 0.65).normalize() },
      uMap: { value: fallbackTex },
      uMapMix: { value: opts.map ? 0.88 : 0.28 },
    },
    side: opts.side ?? THREE.FrontSide,
    vertexShader: /* glsl */ `
      varying vec3 vNormalView;
      varying vec3 vViewDir;
      varying vec2 vUv;
      void main() {
        vUv = uv;
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        vNormalView = normalize(normalMatrix * normal);
        vViewDir = normalize(-mvPos.xyz);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uColor;
      uniform vec3 uShadowTint;
      uniform vec3 uRimColor;
      uniform float uRimStrength;
      uniform vec3 uEmissive;
      uniform float uEmissiveIntensity;
      uniform vec3 uLightDir;
      uniform sampler2D uMap;
      uniform float uMapMix;

      varying vec3 vNormalView;
      varying vec3 vViewDir;
      varying vec2 vUv;

      void main() {
        vec3 n = normalize(vNormalView);
        vec3 v = normalize(vViewDir);
        vec3 l = normalize(uLightDir);

        // 3-band quantized cel shading
        float ndotl = dot(n, l) * 0.5 + 0.5;
        float band = 0.40;
        if (ndotl > 0.72) {
          band = 1.12;
        } else if (ndotl > 0.46) {
          band = 0.84;
        }

        vec3 texSample = texture2D(uMap, vUv).rgb;
        vec3 albedo = mix(uColor, texSample, uMapMix);

        vec3 lit = mix(uShadowTint * 0.9 + albedo * 0.22, albedo * band, smoothstep(0.38, 0.52, band));

        // Crisp quantized Fresnel rim light
        float fresnel = pow(1.0 - max(dot(n, v), 0.0), 2.8);
        float rimStep = step(0.42, fresnel) * uRimStrength;
        vec3 finalRgb = lit + uRimColor * rimStep + uEmissive * uEmissiveIntensity;

        gl_FragColor = vec4(finalRgb, 1.0);
      }
    `,
  });
}

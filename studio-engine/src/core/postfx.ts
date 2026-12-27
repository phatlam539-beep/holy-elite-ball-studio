import * as THREE from "three";
import {
  BlendFunction,
  BloomEffect,
  Effect,
  EffectAttribute,
  EffectComposer,
  EffectPass,
  NormalPass,
  RenderPass,
} from "postprocessing";
import { PALETTE, RENDER_HEIGHT, RENDER_WIDTH } from "./palette";

const TOON_PIXEL_FRAGMENT = /* glsl */ `
  uniform sampler2D normalBuffer;
  uniform vec2 texelSize;
  uniform vec3 inkColor;
  uniform vec3 shadowColor;
  uniform float depthEdgeStrength;
  uniform float normalEdgeStrength;
  uniform float ditherStrength;

  float bayer4x4(vec2 pos) {
    int x = int(mod(pos.x, 4.0));
    int y = int(mod(pos.y, 4.0));
    int idx = x + y * 4;
    if (idx == 0) return 0.0 / 16.0;
    if (idx == 1) return 8.0 / 16.0;
    if (idx == 2) return 2.0 / 16.0;
    if (idx == 3) return 10.0 / 16.0;
    if (idx == 4) return 12.0 / 16.0;
    if (idx == 5) return 4.0 / 16.0;
    if (idx == 6) return 14.0 / 16.0;
    if (idx == 7) return 6.0 / 16.0;
    if (idx == 8) return 3.0 / 16.0;
    if (idx == 9) return 11.0 / 16.0;
    if (idx == 10) return 1.0 / 16.0;
    if (idx == 11) return 9.0 / 16.0;
    if (idx == 12) return 15.0 / 16.0;
    if (idx == 13) return 7.0 / 16.0;
    if (idx == 14) return 13.0 / 16.0;
    return 5.0 / 16.0;
  }

  float linearDepthAt(vec2 uv) {
    return -getViewZ(readDepth(uv));
  }

  void mainImage(const in vec4 inputColor, const in vec2 uv, const in float depth, out vec4 outputColor) {
    vec2 dx = vec2(texelSize.x, 0.0);
    vec2 dy = vec2(0.0, texelSize.y);

    // 1. Depth Sobel edge detection (silhouette + cutaway rims)
    float dTL = linearDepthAt(uv - dx + dy);
    float dT  = linearDepthAt(uv + dy);
    float dTR = linearDepthAt(uv + dx + dy);
    float dL  = linearDepthAt(uv - dx);
    float dR  = linearDepthAt(uv + dx);
    float dBL = linearDepthAt(uv - dx - dy);
    float dB  = linearDepthAt(uv - dy);
    float dBR = linearDepthAt(uv + dx - dy);

    float gxD = -dTL - 2.0 * dL - dBL + dTR + 2.0 * dR + dBR;
    float gyD = -dBL - 2.0 * dB - dBR + dTL + 2.0 * dT + dTR;
    float depthEdge = smoothstep(0.45, 1.35, sqrt(gxD * gxD + gyD * gyD) * depthEdgeStrength);

    // 2. Normal Sobel edge detection (inner bevels + concave pockets)
    vec3 nTL = texture2D(normalBuffer, uv - dx + dy).rgb;
    vec3 nT  = texture2D(normalBuffer, uv + dy).rgb;
    vec3 nTR = texture2D(normalBuffer, uv + dx + dy).rgb;
    vec3 nL  = texture2D(normalBuffer, uv - dx).rgb;
    vec3 nR  = texture2D(normalBuffer, uv + dx).rgb;
    vec3 nBL = texture2D(normalBuffer, uv - dx - dy).rgb;
    vec3 nB  = texture2D(normalBuffer, uv - dy).rgb;
    vec3 nBR = texture2D(normalBuffer, uv + dx - dy).rgb;

    vec3 gxN = -nTL - 2.0 * nL - nBL + nTR + 2.0 * nR + nBR;
    vec3 gyN = -nBL - 2.0 * nB - nBR + nTL + 2.0 * nT + nTR;
    float normMag = length(gxN) + length(gyN);
    float normalEdge = smoothstep(0.55, 1.15, normMag * normalEdgeStrength);

    float edge = clamp(max(depthEdge, normalEdge * 0.85), 0.0, 1.0);

    // 3. Subtle 4x4 Ordered Bayer Dithering in dark shadow values (skip background void)
    vec3 rgb = inputColor.rgb;
    float luma = dot(rgb, vec3(0.299, 0.587, 0.114));
    if (depth < 0.999 && luma < 0.34) {
      float threshold = bayer4x4(floor(gl_FragCoord.xy));
      float shadowMix = clamp((0.34 - luma) / 0.34, 0.0, 1.0);
      if (shadowMix > threshold * 1.15) {
        rgb = mix(rgb, shadowColor, ditherStrength);
      }
    }

    vec3 outRgb = mix(rgb, inkColor, edge);
    outputColor = vec4(outRgb, inputColor.a);
  }
`;

class ToonPixelOutlineDitherEffect extends Effect {
  constructor(normalTexture: THREE.Texture) {
    super("ToonPixelOutlineDitherEffect", TOON_PIXEL_FRAGMENT, {
      attributes: EffectAttribute.DEPTH,
      blendFunction: BlendFunction.NORMAL,
      uniforms: new Map<string, THREE.Uniform>([
        ["normalBuffer", new THREE.Uniform(normalTexture)],
        ["texelSize", new THREE.Uniform(new THREE.Vector2(1 / RENDER_WIDTH, 1 / RENDER_HEIGHT))],
        ["inkColor", new THREE.Uniform(new THREE.Color(PALETTE.ink))],
        ["shadowColor", new THREE.Uniform(new THREE.Color(PALETTE.bg))],
        ["depthEdgeStrength", new THREE.Uniform(1.15)],
        ["normalEdgeStrength", new THREE.Uniform(0.9)],
        ["ditherStrength", new THREE.Uniform(0.55)],
      ]),
    });
  }
}

export interface PostFXPipeline {
  composer: EffectComposer;
  render: () => void;
  dispose: () => void;
}

/**
 * Create single-pass Dual-Resolution EffectComposer at 360x640 with
 * Depth+Normal Sobel ink outline, 4x4 Bayer shadow dithering, and selective bloom.
 */
export function createPostFXPipeline(
  renderer: THREE.WebGLRenderer,
  scene: THREE.Scene,
  camera: THREE.PerspectiveCamera
): PostFXPipeline {
  const composer = new EffectComposer(renderer, {
    frameBufferType: THREE.HalfFloatType,
    multisampling: 0,
  });
  composer.setSize(RENDER_WIDTH, RENDER_HEIGHT, false);

  const renderPass = new RenderPass(scene, camera);
  const normalPass = new NormalPass(scene, camera, {
    resolutionScale: 1.0,
  });
  const toonEffect = new ToonPixelOutlineDitherEffect(normalPass.texture);
  const bloomEffect = new BloomEffect({
    luminanceThreshold: 0.78,
    luminanceSmoothing: 0.14,
    intensity: 0.52,
    mipmapBlur: true,
  });

  const effectPass = new EffectPass(camera, toonEffect, bloomEffect);

  composer.addPass(renderPass);
  composer.addPass(normalPass);
  composer.addPass(effectPass);

  // Enforce nearest-neighbor sampling on composer buffers
  composer.inputBuffer.texture.minFilter = THREE.NearestFilter;
  composer.inputBuffer.texture.magFilter = THREE.NearestFilter;
  composer.outputBuffer.texture.minFilter = THREE.NearestFilter;
  composer.outputBuffer.texture.magFilter = THREE.NearestFilter;

  return {
    composer,
    render: () => composer.render(),
    dispose: () => composer.dispose(),
  };
}

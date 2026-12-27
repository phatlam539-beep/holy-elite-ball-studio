import "./style.css";
import * as THREE from "three";
import { createIcons, Flame } from "lucide";
import { HudController } from "./core/hud";
import { RENDER_HEIGHT, RENDER_WIDTH } from "./core/palette";
import { createPostFXPipeline } from "./core/postfx";
import { createLookDevScene, type SfxEvent } from "./scenes/LookDevTest";

declare global {
  interface Window {
    __STUDIO__?: {
      setTime: (sec: number) => void;
      getDuration: () => number;
      getSfxEvents: () => SfxEvent[];
      getCalloutRects: () => Array<{ id: string; x: number; y: number; w: number; h: number }>;
    };
  }
}

async function boot(): Promise<void> {
  createIcons({ icons: { Flame } });

  const canvas = document.getElementById("gl-canvas") as HTMLCanvasElement;
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: false,
    powerPreference: "high-performance",
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(RENDER_WIDTH, RENDER_HEIGHT, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const lookDev = await createLookDevScene();
  const postfx = createPostFXPipeline(renderer, lookDev.scene, lookDev.camera);
  const hud = new HudController();

  const renderAt = (sec: number) => {
    const clamped = Math.max(0, Math.min(lookDev.duration, sec));
    lookDev.timeline.seek(clamped, false);
    // Force scene matrices update before projecting 3D callouts
    lookDev.scene.updateMatrixWorld(true);
    postfx.render();
    hud.updateTelemetry(lookDev.getHudState());
    hud.updateCallouts(lookDev.getCallouts(), lookDev.camera);
  };

  let rafActive = true;
  const startMs = performance.now();

  const loop = (now: number) => {
    if (!rafActive) return;
    const t = ((now - startMs) / 1000) % lookDev.duration;
    renderAt(t);
    requestAnimationFrame(loop);
  };

  window.__STUDIO__ = {
    setTime: (sec: number) => {
      rafActive = false;
      renderAt(sec);
    },
    getDuration: () => lookDev.duration,
    getSfxEvents: () => lookDev.getSfxEvents(),
    getCalloutRects: () => hud.getCalloutRects(),
  };

  renderAt(0);
  requestAnimationFrame(loop);
}

boot().catch((err) => {
  console.error("Studio Engine boot error:", err);
});

import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { createCelToonMaterial, type CelToonOptions } from "./textures";

export interface ToonModelOptions {
  glbFilename: string;
  materialOptions: CelToonOptions;
  fallbackBuilder: () => THREE.Object3D;
}

/**
 * Check workspace `assets/models/<glbFilename>` for a custom `.glb` macro anatomy model;
 * wrap every mesh in our 3-Band Cel/Toon material, or fall back to CSG/procedural geometry.
 */
export async function loadToonModel(opts: ToonModelOptions): Promise<{
  object: THREE.Object3D;
  source: "glb" | "procedural";
}> {
  const url = `/assets/models/${opts.glbFilename}`;
  try {
    const head = await fetch(url, { method: "HEAD" });
    const ctype = head.headers.get("content-type") ?? "";
    if (!head.ok || ctype.includes("text/html")) {
      return { object: opts.fallbackBuilder(), source: "procedural" };
    }

    const loader = new GLTFLoader();
    const gltf = await loader.loadAsync(url);
    gltf.scene.traverse((child) => {
      if (child instanceof THREE.Mesh) {
        const std = child.material as THREE.MeshStandardMaterial | undefined;
        const hex = std?.color ? `#${std.color.getHexString()}` : opts.materialOptions.color;
        const map = std?.map ?? opts.materialOptions.map;
        if (map) {
          map.minFilter = THREE.NearestFilter;
          map.magFilter = THREE.NearestFilter;
          map.needsUpdate = true;
        }
        child.material = createCelToonMaterial({
          ...opts.materialOptions,
          color: hex,
          map,
        });
      }
    });
    return { object: gltf.scene, source: "glb" };
  } catch {
    return { object: opts.fallbackBuilder(), source: "procedural" };
  }
}

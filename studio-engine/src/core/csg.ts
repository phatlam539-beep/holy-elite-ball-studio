import * as THREE from "three";
import { ADDITION, Brush, Evaluator, SUBTRACTION } from "three-bvh-csg";

const evaluator = new Evaluator();
evaluator.useGroups = false;

function prepareGeo(geo: THREE.BufferGeometry): THREE.BufferGeometry {
  const cloned = geo.clone();
  if (!cloned.attributes.normal) {
    cloned.computeVertexNormals();
  }
  if (!cloned.attributes.uv) {
    const count = cloned.attributes.position.count;
    cloned.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(count * 2), 2));
  }
  return cloned;
}

/** Perform clean CSG boolean subtraction (base - cutter) and recompute normals. */
export function subtractGeometry(
  baseGeo: THREE.BufferGeometry,
  baseMatrix: THREE.Matrix4 | null,
  cutters: Array<{ geometry: THREE.BufferGeometry; matrix?: THREE.Matrix4 }>
): THREE.BufferGeometry {
  let current = new Brush(prepareGeo(baseGeo));
  if (baseMatrix) {
    current.applyMatrix4(baseMatrix);
  }
  current.updateMatrixWorld();

  for (const cut of cutters) {
    const cutBrush = new Brush(prepareGeo(cut.geometry));
    if (cut.matrix) {
      cutBrush.applyMatrix4(cut.matrix);
    }
    cutBrush.updateMatrixWorld();
    const res = evaluator.evaluate(current, cutBrush, SUBTRACTION);
    current.geometry.dispose();
    cutBrush.geometry.dispose();
    current = res;
    current.updateMatrixWorld();
  }

  const out = current.geometry;
  out.computeVertexNormals();
  return out;
}

/** Perform clean CSG boolean union of two geometries. */
export function unionGeometry(
  aGeo: THREE.BufferGeometry,
  bGeo: THREE.BufferGeometry,
  bMatrix?: THREE.Matrix4
): THREE.BufferGeometry {
  const aBrush = new Brush(prepareGeo(aGeo));
  aBrush.updateMatrixWorld();
  const bBrush = new Brush(prepareGeo(bGeo));
  if (bMatrix) {
    bBrush.applyMatrix4(bMatrix);
  }
  bBrush.updateMatrixWorld();
  const res = evaluator.evaluate(aBrush, bBrush, ADDITION);
  aBrush.geometry.dispose();
  bBrush.geometry.dispose();
  res.geometry.computeVertexNormals();
  return res.geometry;
}

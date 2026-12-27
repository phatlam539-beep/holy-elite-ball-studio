import * as THREE from "three";
import gsap from "gsap";
import { subtractGeometry } from "../core/csg";
import type { HudTelemetryState, TrackedCalloutDef } from "../core/hud";
import { loadToonModel } from "../core/modelLoader";
import { PALETTE } from "../core/palette";
import {
  createCapillaryTexture,
  createCelToonMaterial,
  createFatTexture,
  createLdhDockTexture,
  createMicroDitherTexture,
  createMuscleTexture,
} from "../core/textures";

export interface SfxEvent {
  timeSec: number;
  cue: string;
}

export interface LookDevSceneHandle {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  timeline: gsap.core.Timeline;
  duration: number;
  getHudState: () => HudTelemetryState;
  getCallouts: () => TrackedCalloutDef[];
  getSfxEvents: () => SfxEvent[];
}

function buildProceduralMuscleSlab(): THREE.Group {
  const group = new THREE.Group();

  // 1. Golden hexagonal adipose/fat base slab
  const fatTex = createFatTexture();
  const fatMat = createCelToonMaterial({
    color: PALETTE.gold,
    map: fatTex,
    rimColor: "#FEF08A",
    rimStrength: 0.45,
  });
  const fatGeo = new THREE.BoxGeometry(4.4, 0.56, 2.7, 2, 1, 2);
  const fatMesh = new THREE.Mesh(fatGeo, fatMat);
  fatMesh.position.set(0, -0.78, 0);
  group.add(fatMesh);

  // 2. CSG-sliced skeletal muscle slab (carved capillary channel + right LDH pocket recess)
  const muscleTex = createMuscleTexture();
  const muscleMat = createCelToonMaterial({
    color: "#DC2626",
    map: muscleTex,
    rimColor: "#FCA5A5",
    rimStrength: 0.5,
  });

  const baseBox = new THREE.BoxGeometry(4.4, 1.32, 2.7, 4, 2, 4);

  const troughCyl = new THREE.CylinderGeometry(0.46, 0.46, 2.75, 20);
  const troughMat4 = new THREE.Matrix4().makeRotationZ(Math.PI / 2);
  troughMat4.setPosition(-0.88, 0.58, 0.72);

  const stepCut = new THREE.BoxGeometry(1.95, 0.72, 1.95);
  const stepMat4 = new THREE.Matrix4().makeTranslation(1.32, 0.42, 0.32);

  const carvedMuscleGeo = subtractGeometry(baseBox, null, [
    { geometry: troughCyl, matrix: troughMat4 },
    { geometry: stepCut, matrix: stepMat4 },
  ]);
  baseBox.dispose();
  troughCyl.dispose();
  stepCut.dispose();

  const muscleMesh = new THREE.Mesh(carvedMuscleGeo, muscleMat);
  muscleMesh.position.set(0, 0.16, 0);
  group.add(muscleMesh);

  // Exposed left myofibril fascicle bundles on cutaway face for tactile 3D silhouette
  const fascicleMat = createCelToonMaterial({
    color: "#EF4444",
    map: muscleTex,
    rimColor: PALETTE.gold,
    rimStrength: 0.55,
  });
  for (const [fy, fz, r] of [
    [0.32, -0.62, 0.24],
    [0.38, 0.05, 0.27],
    [-0.14, -0.45, 0.23],
    [-0.12, 0.25, 0.25],
    [-0.08, 0.86, 0.21],
  ]) {
    const cyl = new THREE.CylinderGeometry(r, r, 0.34, 12);
    cyl.rotateZ(Math.PI / 2);
    const m = new THREE.Mesh(cyl, fascicleMat);
    m.position.set(-2.26, fy, fz);
    group.add(m);
  }

  // 3. CSG-sliced hollow crimson capillary tube sitting in the carved trough
  const capTex = createCapillaryTexture();
  const capMat = createCelToonMaterial({
    color: PALETTE.red,
    map: capTex,
    rimColor: "#FCA5A5",
    rimStrength: 0.6,
    side: THREE.DoubleSide,
  });
  const outerTube = new THREE.CylinderGeometry(0.40, 0.40, 2.65, 20);
  outerTube.rotateZ(Math.PI / 2);
  const innerTube = new THREE.CylinderGeometry(0.29, 0.29, 2.72, 20);
  innerTube.rotateZ(Math.PI / 2);
  const slicePlane = new THREE.BoxGeometry(2.8, 0.46, 0.92);
  const sliceMat4 = new THREE.Matrix4().makeTranslation(0, 0.24, 0.28);

  const slicedCapGeo = subtractGeometry(outerTube, null, [
    { geometry: innerTube },
    { geometry: slicePlane, matrix: sliceMat4 },
  ]);
  outerTube.dispose();
  innerTube.dispose();
  slicePlane.dispose();

  const capillaryMesh = new THREE.Mesh(slicedCapGeo, capMat);
  capillaryMesh.position.set(-0.92, 0.72, 0.72);
  group.add(capillaryMesh);

  return group;
}

function buildProceduralLdhDock(): {
  root: THREE.Group;
  ringMat: THREE.ShaderMaterial;
  claws: THREE.Mesh[];
} {
  const root = new THREE.Group();
  const dockTex = createLdhDockTexture();

  const bodyMat = createCelToonMaterial({
    color: PALETTE.surface,
    map: dockTex,
    rimColor: PALETTE.cyan,
    rimStrength: 0.65,
  });

  // CSG-carved concave binding pocket inside beveled octagonal pedestal
  const basePedestal = new THREE.CylinderGeometry(0.76, 0.88, 0.62, 8);
  const cavitySphere = new THREE.CylinderGeometry(0.44, 0.34, 0.56, 12);
  const cavMat4 = new THREE.Matrix4().makeTranslation(0, 0.16, 0);
  const frontNotch = new THREE.BoxGeometry(0.42, 0.38, 0.62);
  const notchMat4 = new THREE.Matrix4().makeTranslation(0, 0.20, 0.54);

  const dockGeo = subtractGeometry(basePedestal, null, [
    { geometry: cavitySphere, matrix: cavMat4 },
    { geometry: frontNotch, matrix: notchMat4 },
  ]);
  basePedestal.dispose();
  cavitySphere.dispose();
  frontNotch.dispose();

  const dockMesh = new THREE.Mesh(dockGeo, bodyMat);
  root.add(dockMesh);

  // Glowing enzyme receptor ring
  const ringMat = createCelToonMaterial({
    color: PALETTE.cyan,
    rimColor: PALETTE.text,
    rimStrength: 0.7,
    emissive: PALETTE.cyan,
    emissiveIntensity: 0.65,
  });
  const ringGeo = new THREE.TorusGeometry(0.47, 0.055, 8, 16);
  ringGeo.rotateX(Math.PI / 2);
  const ringMesh = new THREE.Mesh(ringGeo, ringMat);
  ringMesh.position.set(0, 0.32, 0);
  root.add(ringMesh);

  // 3 mechanical-organic locking claws around the pocket rim
  const clawMat = createCelToonMaterial({
    color: PALETTE.muted,
    map: dockTex,
    rimColor: PALETTE.gold,
    rimStrength: 0.55,
  });
  const claws: THREE.Mesh[] = [];
  for (let i = 0; i < 3; i++) {
    const angle = (i * Math.PI * 2) / 3 + Math.PI / 6;
    const clawPivot = new THREE.Group();
    clawPivot.position.set(Math.cos(angle) * 0.52, 0.32, Math.sin(angle) * 0.52);
    clawPivot.rotation.y = -angle;

    const clawGeo = new THREE.BoxGeometry(0.18, 0.30, 0.14);
    const clawMesh = new THREE.Mesh(clawGeo, clawMat);
    clawMesh.position.set(-0.04, 0.14, 0);
    clawPivot.add(clawMesh);
    root.add(clawPivot);
    claws.push(clawMesh);
  }

  return { root, ringMat, claws };
}

export async function createLookDevScene(): Promise<LookDevSceneHandle> {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(PALETTE.bg);
  scene.fog = new THREE.Fog(PALETTE.bg, 10, 22);

  // 9:16 portrait camera (360x640 aspect = 0.5625) framed so muscle slab + LDH dock fit cleanly below y=360
  const camera = new THREE.PerspectiveCamera(38, 9 / 16, 0.2, 40);
  camera.position.set(-0.35, 3.55, 11.4);
  camera.lookAt(0.05, 0.45, 0);

  // Subtle floor pixel-grid stage plane under the cutaway
  const floorGridTex = createMicroDitherTexture(PALETTE.bg, PALETTE.surface);
  floorGridTex.repeat.set(14, 14);
  const floorMat = createCelToonMaterial({
    color: PALETTE.bg,
    map: floorGridTex,
    rimColor: PALETTE.surface,
    rimStrength: 0.15,
  });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(28, 28), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -1.12;
  scene.add(floor);

  // Load Muscle Cutaway Slab (checks assets/models/muscle_cutaway.glb, falls back to CSG slab)
  const muscleAsset = await loadToonModel({
    glbFilename: "muscle_cutaway.glb",
    materialOptions: { color: "#DC2626", rimColor: "#FCA5A5" },
    fallbackBuilder: buildProceduralMuscleSlab,
  });
  const muscleGroup = muscleAsset.object;
  muscleGroup.position.set(-0.22, 0.05, 0);
  scene.add(muscleGroup);

  // Flowing Red Blood Cells inside the sliced capillary lumen (x=-2.15..+0.30, y=0.74, z=0.72)
  const rbcMat = createCelToonMaterial({
    color: "#EF4444",
    map: createMicroDitherTexture("#EF4444", "#991B1B"),
    rimColor: "#FCA5A5",
    rimStrength: 0.7,
    emissive: "#EF4444",
    emissiveIntensity: 0.18,
  });
  const rbcList: THREE.Mesh[] = [];
  for (let i = 0; i < 4; i++) {
    const rbc = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.06, 10), rbcMat);
    rbc.rotation.x = 0.25;
    rbc.position.set(-2.0 + i * 0.62, 0.74, 0.72);
    muscleGroup.add(rbc);
    rbcList.push(rbc);
  }

  // Mechanical-Organic LDH Enzyme Dock seated cleanly on the carved right shelf
  const { root: ldhDock, ringMat: ldhRingMat, claws: ldhClaws } = buildProceduralLdhDock();
  ldhDock.position.set(1.12, 0.44, 0.28);
  scene.add(ldhDock);

  // Reactants & Product Molecules (kept below y=360 HUD band):
  // 1. Cyan PYRUVATE (octahedral C3 cluster)
  const pyruvateGroup = new THREE.Group();
  const pyrMat = createCelToonMaterial({
    color: PALETTE.cyan,
    map: createMicroDitherTexture(PALETTE.cyan, "#0284C7"),
    rimColor: PALETTE.text,
    rimStrength: 0.75,
    emissive: PALETTE.cyan,
    emissiveIntensity: 0.55,
  });
  const pyrCore = new THREE.Mesh(new THREE.OctahedronGeometry(0.24, 0), pyrMat);
  pyruvateGroup.add(pyrCore);
  for (const [ox, oy] of [[-0.20, 0.13], [0.20, 0.11], [0, -0.18]]) {
    const lobe = new THREE.Mesh(new THREE.IcosahedronGeometry(0.10, 0), pyrMat);
    lobe.position.set(ox, oy, 0);
    pyruvateGroup.add(lobe);
  }
  pyruvateGroup.position.set(-0.55, 1.38, 0.32);
  scene.add(pyruvateGroup);

  // 2. Red H+ Ion (spiky proton orb)
  const hPlusMat = createCelToonMaterial({
    color: PALETTE.red,
    map: createMicroDitherTexture(PALETTE.red, "#991B1B"),
    rimColor: PALETTE.gold,
    rimStrength: 0.85,
    emissive: PALETTE.red,
    emissiveIntensity: 0.75,
  });
  const hPlusOrb = new THREE.Mesh(new THREE.IcosahedronGeometry(0.17, 0), hPlusMat);
  hPlusOrb.position.set(0.25, 1.48, 0.72);
  scene.add(hPlusOrb);

  // Extra ambient H+ sparks near muscle belly (fade down on rescue)
  const ambientHPlus: THREE.Mesh[] = [];
  for (const [hx, hy, hz] of [
    [-1.4, 1.05, -0.35],
    [-0.7, 1.22, 0.35],
    [0.15, 1.12, -0.45],
  ]) {
    const orb = new THREE.Mesh(new THREE.OctahedronGeometry(0.11, 0), hPlusMat);
    orb.position.set(hx, hy, hz);
    scene.add(orb);
    ambientHPlus.push(orb);
  }

  // 3. Glowing Green LACTATE Crystal (ejected from LDH dock at t >= 2.25s!)
  const lactateGroup = new THREE.Group();
  const lacMat = createCelToonMaterial({
    color: PALETTE.green,
    map: createMicroDitherTexture(PALETTE.green, "#15803D"),
    rimColor: PALETTE.text,
    rimStrength: 0.9,
    emissive: PALETTE.green,
    emissiveIntensity: 0.88,
  });
  const lacBody = new THREE.Mesh(new THREE.DodecahedronGeometry(0.25, 0), lacMat);
  const lacCrown = new THREE.Mesh(new THREE.OctahedronGeometry(0.13, 0), lacMat);
  lacCrown.position.y = 0.25;
  lactateGroup.add(lacBody, lacCrown);
  lactateGroup.position.set(1.12, 0.58, 0.28);
  lactateGroup.scale.setScalar(0.001);
  lactateGroup.visible = false;
  scene.add(lactateGroup);

  // Anchors for 3D-tracked callouts (inside screen frame)
  const anchorSarcomere = new THREE.Object3D();
  anchorSarcomere.position.set(-1.35, 0.38, 0.65);
  muscleGroup.add(anchorSarcomere);

  const anchorLdhDock = new THREE.Object3D();
  anchorLdhDock.position.set(0.32, 0.28, 0.15);
  ldhDock.add(anchorLdhDock);

  const anchorReaction = new THREE.Object3D();
  anchorReaction.position.set(0.0, 0.45, 0.25);
  ldhDock.add(anchorReaction);

  // Deterministic GSAP state object for HUD + camera look target
  const state = {
    camTargetX: 0.05,
    camTargetY: 0.45,
    camTargetZ: 0.0,
    loadLevel: 9,
    odometerPct: 42,
    reticleOpacity: 0,
    reticleScale: 1.35,
    zoomFlashOpacity: 0,
    rbcPhase: 0,
    phase: 0, // 0=macro, 1=docking, 2=rescue
  };

  const tl = gsap.timeline({ paused: true });

  // Continuous RBC flow across 4.0s
  tl.to(state, { rbcPhase: 2.5, duration: 4.0, ease: "none" }, 0);

  // Gentle cutaway rotation & camera push-in (Macro -> LDH Dock closeup without cropping left/right)
  tl.fromTo(
    camera.position,
    { x: -0.35, y: 3.55, z: 11.4 },
    { x: 0.45, y: 2.75, z: 8.65, duration: 1.35, ease: "power2.inOut" },
    0
  );
  tl.to(
    state,
    { camTargetX: 0.25, camTargetY: 0.48, camTargetZ: 0.12, duration: 1.35, ease: "power2.inOut" },
    0
  );

  // Viewfinder [ ] lock-on & subtle zoom flash around 0.95s..1.45s
  tl.fromTo(
    state,
    { reticleOpacity: 0, reticleScale: 1.45 },
    { reticleOpacity: 1, reticleScale: 1.0, duration: 0.28, ease: "back.out(1.7)" },
    0.95
  );
  tl.to(state, { reticleOpacity: 0, duration: 0.2 }, 1.55);
  tl.fromTo(state, { zoomFlashOpacity: 0 }, { zoomFlashOpacity: 0.26, duration: 0.06 }, 1.28);
  tl.to(state, { zoomFlashOpacity: 0, duration: 0.14 }, 1.34);

  // Phase 1 -> 2 push-in closer onto LDH Dock during reaction (1.4s -> 2.4s)
  tl.to(
    camera.position,
    { x: 0.65, y: 2.35, z: 7.55, duration: 1.0, ease: "power2.out" },
    1.4
  );
  tl.to(
    state,
    { camTargetX: 0.45, camTargetY: 0.55, camTargetZ: 0.22, duration: 1.0, ease: "power2.out" },
    1.4
  );

  // Pyruvate + H+ fly into LDH pocket and lock at t=2.10s
  tl.fromTo(
    pyruvateGroup.position,
    { x: -0.55, y: 1.38, z: 0.32 },
    { x: 1.12, y: 0.62, z: 0.28, duration: 0.85, ease: "power3.inOut" },
    1.25
  );
  tl.to(
    pyruvateGroup.rotation,
    { y: Math.PI * 3, x: 0.8, duration: 0.9, ease: "none" },
    1.25
  );
  tl.fromTo(
    hPlusOrb.position,
    { x: 0.25, y: 1.48, z: 0.72 },
    { x: 1.12, y: 0.76, z: 0.28, duration: 0.85, ease: "power3.inOut" },
    1.25
  );

  // Claws clamp inward at t=2.05s
  for (const claw of ldhClaws) {
    tl.to(claw.rotation, { z: 0.42, duration: 0.18, ease: "back.out(2.0)" }, 2.02);
  }
  tl.to(pyruvateGroup.scale, { x: 0.01, y: 0.01, z: 0.01, duration: 0.16 }, 2.14);
  tl.to(hPlusOrb.scale, { x: 0.01, y: 0.01, z: 0.01, duration: 0.16 }, 2.14);

  // Phase 2 -> Rescue Ejection at t=2.25s: claws release, LACTATE crystal hovers cleanly below HUD!
  tl.set(lactateGroup, { visible: true }, 2.22);
  for (const claw of ldhClaws) {
    tl.to(claw.rotation, { z: -0.22, duration: 0.22, ease: "back.out(2.2)" }, 2.24);
  }
  tl.fromTo(
    lactateGroup.scale,
    { x: 0.1, y: 0.1, z: 0.1 },
    { x: 1.16, y: 1.16, z: 1.16, duration: 0.32, ease: "back.out(2.2)" },
    2.24
  );
  tl.to(lactateGroup.scale, { x: 1.0, y: 1.0, z: 1.0, duration: 0.2 }, 2.58);
  tl.fromTo(
    lactateGroup.position,
    { x: 1.12, y: 0.60, z: 0.28 },
    { x: 1.12, y: 1.46, z: 0.28, duration: 1.55, ease: "power2.out" },
    2.24
  );
  tl.to(
    lactateGroup.rotation,
    { y: Math.PI * 2.5, duration: 1.7, ease: "none" },
    2.24
  );

  // Shrink ambient H+ sparks as H+ gets consumed
  for (const orb of ambientHPlus) {
    tl.to(orb.scale, { x: 0.25, y: 0.25, z: 0.25, duration: 0.6, ease: "power2.out" }, 2.3);
  }

  // Pull back slightly at 2.85s..4.0s to frame glowing LACTATE + full cutaway cleanly
  tl.to(
    camera.position,
    { x: 0.45, y: 2.75, z: 8.6, duration: 1.15, ease: "power2.inOut" },
    2.85
  );
  tl.to(
    state,
    { camTargetX: 0.28, camTargetY: 0.52, camTargetZ: 0.15, duration: 1.15, ease: "power2.inOut" },
    2.85
  );

  // Telemetry load + odometer animation
  tl.to(state, { loadLevel: 3, odometerPct: 96, duration: 1.2, ease: "power2.out" }, 2.24);

  // Sync dynamic objects on timeline seek
  tl.eventCallback("onUpdate", () => {
    const t = tl.time();
    camera.lookAt(state.camTargetX, state.camTargetY, state.camTargetZ);

    // Deterministic RBC flow along capillary [-2.10 .. +0.25]
    rbcList.forEach((rbc, i) => {
      const span = 2.4;
      const rawX = -2.1 + ((i * 0.6 + state.rbcPhase) % span);
      rbc.position.x = rawX;
      rbc.rotation.z = state.rbcPhase * 2.5 + i;
    });

    // Ambient H+ gentle oscillation
    ambientHPlus.forEach((orb, idx) => {
      orb.position.y = 1.15 + idx * 0.08 + Math.sin(t * 4.5 + idx * 1.7) * 0.08;
      orb.rotation.y = t * 2.2 + idx;
    });

    // Switch LDH receptor ring color from Cyan -> Green on rescue
    if (t >= 2.22) {
      ldhRingMat.uniforms.uColor.value.set(PALETTE.green);
      ldhRingMat.uniforms.uEmissive.value.set(PALETTE.green);
      ldhRingMat.uniforms.uEmissiveIntensity.value = 0.95;
      state.phase = 2;
    } else if (t >= 1.25) {
      ldhRingMat.uniforms.uColor.value.set(PALETTE.gold);
      ldhRingMat.uniforms.uEmissive.value.set(PALETTE.gold);
      ldhRingMat.uniforms.uEmissiveIntensity.value = 0.72;
      state.phase = 1;
    } else {
      ldhRingMat.uniforms.uColor.value.set(PALETTE.cyan);
      ldhRingMat.uniforms.uEmissive.value.set(PALETTE.cyan);
      ldhRingMat.uniforms.uEmissiveIntensity.value = 0.55;
      state.phase = 0;
    }

    pyruvateGroup.visible = t < 2.25;
    hPlusOrb.visible = t < 2.25;
  });

  const sfxEvents: SfxEvent[] = [
    { timeSec: 0.0, cue: "whoosh_macro" },
    { timeSec: 1.28, cue: "zoom_lock" },
    { timeSec: 2.05, cue: "mechanical_clamp" },
    { timeSec: 2.24, cue: "lactate_eject_chime" },
  ];

  const duration = 4.0;

  return {
    scene,
    camera,
    timeline: tl,
    duration,
    getSfxEvents: () => sfxEvents,
    getHudState: () => {
      const t = tl.time();
      const loadLevel = Math.round(state.loadLevel);
      const loadTone = loadLevel >= 7 ? "red" : loadLevel >= 5 ? "gold" : "green";
      if (t >= 2.22) {
        return {
          dilationText: "10,000x SLOWER",
          dilationChevrons: "<<<",
          loadLevel,
          loadTone,
          odometerPct: state.odometerPct,
          chapterNum: "2",
          chapterTitle: "LACTATE RESCUE LOCK",
          chapterSub: "PYRUVATE + H+ -> CLEAN FUEL",
          reticleOpacity: state.reticleOpacity,
          reticleScale: state.reticleScale,
          reticleTag: "LOCKED",
          zoomFlashOpacity: state.zoomFlashOpacity,
        };
      }
      if (t >= 1.25) {
        return {
          dilationText: "100x SLOWER",
          dilationChevrons: "<<",
          loadLevel,
          loadTone,
          odometerPct: state.odometerPct,
          chapterNum: "1",
          chapterTitle: "ENZYME POCKET DOCK",
          chapterSub: "LDH CAPTURES EXCESS H+ IONS",
          reticleOpacity: state.reticleOpacity,
          reticleScale: state.reticleScale,
          reticleTag: "MICRO LOCK",
          zoomFlashOpacity: state.zoomFlashOpacity,
        };
      }
      return {
        dilationText: "REAL SPEED",
        dilationChevrons: ">>",
        loadLevel,
        loadTone,
        odometerPct: state.odometerPct,
        chapterNum: "1",
        chapterTitle: "MUSCLE ACID SPIKE",
        chapterSub: "SARCOMERE CUTAWAY // H+ SURGE",
        reticleOpacity: state.reticleOpacity,
        reticleScale: state.reticleScale,
        reticleTag: "MACRO LOCK",
        zoomFlashOpacity: state.zoomFlashOpacity,
      };
    },
    getCallouts: () => {
      const t = tl.time();
      const rescued = t >= 2.22;
      return [
        {
          id: "sarcomere",
          label: "SARCOMERE",
          tone: "gold",
          anchor: anchorSarcomere,
          offsetPx: { x: -45, y: -230 },
          visible: true,
        },
        {
          id: "ldh_dock",
          label: "LDH DOCK",
          tone: "cyan",
          anchor: anchorLdhDock,
          offsetPx: { x: 40, y: 310 },
          visible: true,
        },
        {
          id: "hplus_consumed",
          label: rescued ? "LACTATE // H+ CONSUMED" : "H+ ION -> POCKET",
          tone: rescued ? "green" : "red",
          anchor: rescued ? lactateGroup : hPlusOrb,
          offsetPx: { x: -240, y: -155 },
          visible: true,
        },
      ];
    },
  };
}

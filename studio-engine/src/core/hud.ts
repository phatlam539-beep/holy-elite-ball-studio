import * as THREE from "three";
import { OUTPUT_HEIGHT, OUTPUT_WIDTH, PALETTE } from "./palette";

export interface TrackedCalloutDef {
  id: string;
  label: string;
  tone: "cyan" | "red" | "green" | "gold";
  anchor: THREE.Object3D;
  localOffset?: THREE.Vector3;
  /** Preferred label offset in 1080x1920 screen pixels relative to projected anchor. */
  offsetPx: { x: number; y: number };
  visible?: boolean;
}

export interface HudTelemetryState {
  dilationText: string;
  dilationChevrons: string;
  loadLevel: number; // 0..10
  loadTone: "red" | "gold" | "green";
  odometerPct: number; // 0..100
  chapterNum: string;
  chapterTitle: string;
  chapterSub: string;
  reticleOpacity: number;
  reticleScale: number;
  reticleTag: string;
  zoomFlashOpacity: number;
}

const SVG_NS = "http://www.w3.org/2000/svg";

export class HudController {
  private dilationLabel = document.getElementById("dilation-label")!;
  private dilationChevrons = document.getElementById("dilation-chevrons")!;
  private loadSegmentsEl = document.getElementById("load-segments")!;
  private loadMeterCard = document.getElementById("load-meter-card")!;
  private odometerValue = document.getElementById("odometer-value")!;
  private chapterNum = document.getElementById("chapter-num")!;
  private chapterTitle = document.getElementById("chapter-title")!;
  private chapterSub = document.getElementById("chapter-sub")!;
  private reticleEl = document.getElementById("viewfinder-reticle")!;
  private reticleTag = document.getElementById("reticle-tag")!;
  private zoomFlashEl = document.getElementById("zoom-flash")!;
  private calloutSvg = document.getElementById("callout-svg")!;
  private calloutLabels = document.getElementById("callout-labels")!;

  private segments: HTMLDivElement[] = [];
  private calloutNodes = new Map<
    string,
    {
      inkPath: SVGPathElement;
      linePath: SVGPathElement;
      dotBg: SVGCircleElement;
      dotFg: SVGCircleElement;
      tagEl: HTMLDivElement;
    }
  >();

  private tmpVec = new THREE.Vector3();

  constructor() {
    for (let i = 0; i < 10; i++) {
      const seg = document.createElement("div");
      seg.className = "load-seg";
      this.loadSegmentsEl.appendChild(seg);
      this.segments.push(seg);
    }
  }

  updateTelemetry(state: HudTelemetryState): void {
    this.dilationLabel.textContent = state.dilationText;
    this.dilationChevrons.textContent = state.dilationChevrons;

    const toneClass = `on-${state.loadTone}`;
    const borderHex =
      state.loadTone === "red"
        ? PALETTE.red
        : state.loadTone === "gold"
          ? PALETTE.gold
          : PALETTE.green;
    this.loadMeterCard.style.borderColor = borderHex;

    for (let i = 0; i < 10; i++) {
      const seg = this.segments[i];
      seg.className = i < state.loadLevel ? `load-seg ${toneClass}` : "load-seg";
    }

    const pct = Math.max(0, Math.min(999, Math.round(state.odometerPct)));
    this.odometerValue.textContent = `${String(pct).padStart(3, "0")}%`;
    this.odometerValue.style.color = pct >= 80 ? PALETTE.green : PALETTE.gold;

    this.chapterNum.textContent = state.chapterNum;
    this.chapterTitle.textContent = state.chapterTitle;
    this.chapterSub.textContent = state.chapterSub;

    this.reticleEl.style.opacity = state.reticleOpacity.toFixed(3);
    this.reticleEl.style.transform = `scale(${state.reticleScale.toFixed(3)})`;
    this.reticleTag.textContent = state.reticleTag;
    this.zoomFlashEl.style.opacity = state.zoomFlashOpacity.toFixed(3);
  }

  private ensureCalloutNode(def: TrackedCalloutDef) {
    let entry = this.calloutNodes.get(def.id);
    if (entry) return entry;

    const inkPath = document.createElementNS(SVG_NS, "path");
    inkPath.setAttribute("fill", "none");
    inkPath.setAttribute("stroke", PALETTE.ink);
    inkPath.setAttribute("stroke-width", "6");
    inkPath.setAttribute("stroke-linejoin", "miter");

    const linePath = document.createElementNS(SVG_NS, "path");
    linePath.setAttribute("fill", "none");
    linePath.setAttribute("stroke-width", "2.5");
    linePath.setAttribute("stroke-linejoin", "miter");

    const dotBg = document.createElementNS(SVG_NS, "circle");
    dotBg.setAttribute("r", "8");
    dotBg.setAttribute("fill", PALETTE.ink);

    const dotFg = document.createElementNS(SVG_NS, "circle");
    dotFg.setAttribute("r", "5");

    const tagEl = document.createElement("div");
    tagEl.className = `callout-tag tone-${def.tone}`;
    tagEl.textContent = def.label;

    this.calloutSvg.appendChild(inkPath);
    this.calloutSvg.appendChild(linePath);
    this.calloutSvg.appendChild(dotBg);
    this.calloutSvg.appendChild(dotFg);
    this.calloutLabels.appendChild(tagEl);

    entry = { inkPath, linePath, dotBg, dotFg, tagEl };
    this.calloutNodes.set(def.id, entry);
    return entry;
  }

  updateCallouts(defs: TrackedCalloutDef[], camera: THREE.Camera): void {
    camera.updateMatrixWorld();

    for (const def of defs) {
      const node = this.ensureCalloutNode(def);
      const isVisible = def.visible !== false;
      node.tagEl.className = `callout-tag tone-${def.tone}`;
      node.tagEl.textContent = def.label;

      const strokeHex =
        def.tone === "red"
          ? PALETTE.red
          : def.tone === "green"
            ? PALETTE.green
            : def.tone === "gold"
              ? PALETTE.gold
              : PALETTE.cyan;

      node.linePath.setAttribute("stroke", strokeHex);
      node.dotFg.setAttribute("fill", strokeHex);

      if (!isVisible) {
        node.inkPath.style.display = "none";
        node.linePath.style.display = "none";
        node.dotBg.style.display = "none";
        node.dotFg.style.display = "none";
        node.tagEl.style.display = "none";
        continue;
      }

      node.inkPath.style.display = "";
      node.linePath.style.display = "";
      node.dotBg.style.display = "";
      node.dotFg.style.display = "";
      node.tagEl.style.display = "";

      def.anchor.updateWorldMatrix(true, false);
      if (def.localOffset) {
        this.tmpVec.copy(def.localOffset).applyMatrix4(def.anchor.matrixWorld);
      } else {
        this.tmpVec.setFromMatrixPosition(def.anchor.matrixWorld);
      }
      this.tmpVec.project(camera);

      const ax = (this.tmpVec.x * 0.5 + 0.5) * OUTPUT_WIDTH;
      const ay = (-this.tmpVec.y * 0.5 + 0.5) * OUTPUT_HEIGHT;

      // Clamp label target strictly inside safe stage: x=[40..700], y=[372..1520] (keeps top HUD & right 140px & bottom safe clear)
      const rawElbowY = ay + def.offsetPx.y;
      const elbowY = Math.max(376, Math.min(1510, rawElbowY));

      const rawLabelLeft = ax + def.offsetPx.x;
      const tagWidth = Math.max(150, node.tagEl.offsetWidth || 190);
      const maxLeft = 925 - tagWidth;
      const labelLeft = Math.max(40, Math.min(maxLeft, rawLabelLeft));

      const goesRight = labelLeft >= ax;
      const elbowEndX = goesRight ? labelLeft : labelLeft + tagWidth;
      const kneeX = ax + (elbowEndX - ax) * 0.42;

      const d = `M ${ax.toFixed(1)} ${ay.toFixed(1)} L ${kneeX.toFixed(1)} ${elbowY.toFixed(1)} L ${elbowEndX.toFixed(1)} ${elbowY.toFixed(1)}`;
      node.inkPath.setAttribute("d", d);
      node.linePath.setAttribute("d", d);

      node.dotBg.setAttribute("cx", ax.toFixed(1));
      node.dotBg.setAttribute("cy", ay.toFixed(1));
      node.dotFg.setAttribute("cx", ax.toFixed(1));
      node.dotFg.setAttribute("cy", ay.toFixed(1));

      node.tagEl.style.left = `${labelLeft.toFixed(1)}px`;
      node.tagEl.style.top = `${(elbowY - 22).toFixed(1)}px`;
    }
  }

  getCalloutRects(): Array<{ id: string; x: number; y: number; w: number; h: number }> {
    const out: Array<{ id: string; x: number; y: number; w: number; h: number }> = [];
    for (const [id, node] of this.calloutNodes.entries()) {
      if (node.tagEl.style.display === "none") continue;
      const r = node.tagEl.getBoundingClientRect();
      out.push({ id, x: r.left, y: r.top, w: r.width, h: r.height });
    }
    return out;
  }
}

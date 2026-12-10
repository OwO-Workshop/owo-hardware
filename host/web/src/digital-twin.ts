import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import {
  renderAmbientRgbFrame,
  parseHexColor,
  OWO_PAD_RGB_HARD_MAX_CAP_MA,
  OWO_PAD_RGB_LED_COUNT,
} from "@owo-workshop/protocol";
import { AmoledDisplayRenderer } from "./amoled-canvas.js";
import type { OwOPadState } from "./pad-controller.js";
import type { TerminalUiState } from "./terminal-controller.js";
import {
  AmoledFrameScheduler,
  CAMERA_PRESETS,
  PAD_DIMENSIONS_MM,
  TERMINAL_DIMENSIONS_MM,
  computeDigitalTwinTransforms,
  type CameraPreset,
} from "./twin-state.js";

/** Scale: 1 Three.js unit = 10 mm so the docked 78x107x50 mm pair sits cleanly around ~10 units. */
const MM_TO_UNITS = 0.1;

/**
 * Pure 02 Slim Cyberdeck Wedge CNC aluminum upper shell geometry for OwO Terminal
 * in assembly coordinates (X = width, Y = vertical Z_cad, Z = -Y_cad).
 */
export function createTerminalUpperShellGeometry(): THREE.ExtrudeGeometry {
  const t = TERMINAL_DIMENSIONS_MM;
  const widthU = t.width * MM_TO_UNITS;
  const depthU = t.depth * MM_TO_UNITS;
  const shellBottom = t.diffuserTopZ * MM_TO_UNITS;
  const frontTop = t.frontDockHeight * MM_TO_UNITS;
  const topHeight = t.height * MM_TO_UNITS;
  const rampRun = t.displaySlopeRunY * MM_TO_UNITS;

  const bevelThickness = 0.04;
  const bevelSize = 0.035;

  // ExtrudeGeometry expands bevelSize outward along every 2D edge normal and bevelThickness along +/- extrusion ends.
  // Inset all five profile edges (including exact miter corners along the 35.0-deg front ramp) so the outer envelope
  // lands on exact ADR-0011 bounds (Z = 6.70..50.00 mm, X = +/-39.00 mm, Y = 0..67.00 mm).
  const rampDx = rampRun;
  const rampDy = topHeight - frontTop;
  const rampLen = Math.hypot(rampDx, rampDy);
  const insetFrontTop = frontTop - bevelSize * ((rampLen - rampDy) / rampDx);
  const insetRampRun = rampRun + bevelSize * ((rampLen - rampDx) / rampDy);

  const wedgeProfile = new THREE.Shape();
  wedgeProfile.moveTo(bevelSize, shellBottom + bevelSize);
  wedgeProfile.lineTo(bevelSize, insetFrontTop);
  wedgeProfile.lineTo(insetRampRun, topHeight - bevelSize);
  wedgeProfile.lineTo(depthU - bevelSize, topHeight - bevelSize);
  wedgeProfile.lineTo(depthU - bevelSize, shellBottom + bevelSize);
  wedgeProfile.closePath();

  const wedgeGeo = new THREE.ExtrudeGeometry(wedgeProfile, {
    depth: widthU - bevelThickness * 2,
    bevelEnabled: true,
    bevelThickness,
    bevelSize,
    bevelSegments: 3,
  });
  // Map profile X (0..depthU) -> Three.js -Z (0..-depthU), extrude Z (-bevelThickness..widthU-bevelThickness) -> Three.js X (-widthU/2..+widthU/2)
  wedgeGeo.rotateY(Math.PI / 2);
  wedgeGeo.translate(-widthU / 2 + bevelThickness, 0, 0);
  return wedgeGeo;
}

/**
 * Smooth-top anodized 6061 aluminum deck geometry for OwO Pad in assembly coordinates
 * (X = width, Y = vertical Z_cad, Z = +Y_cad from dock plane).
 */
export function createPadUpperShellGeometry(): THREE.BoxGeometry {
  const p = PAD_DIMENSIONS_MM;
  const widthU = p.width * MM_TO_UNITS;
  const depthU = p.depth * MM_TO_UNITS;
  const centerZ = (p.depth / 2) * MM_TO_UNITS;
  const shellHeight = (p.height - p.diffuserTopZ) * MM_TO_UNITS;
  const geo = new THREE.BoxGeometry(widthU, shellHeight, depthU);
  geo.translate(0, p.diffuserTopZ * MM_TO_UNITS + shellHeight / 2, centerZ);
  return geo;
}

export interface DigitalTwinCallbacks {
  readonly onKeycapPressChange?: (keyIndex: 0 | 1 | 2, pressed: boolean) => void;
}

/**
 * Real-Time 3D Digital Twin of OwO Terminal S1-Audio (V3) + 2x1 OwO Pad
 * matching exact ADR-0011 + ADR-0012 dimensions, 35.0-degree AMOLED ramp, 6x flank ribs,
 * coplanar Z = 4.5-6.7 mm smoky polycarbonate Diffuser Rim, 5-pin resistive POGO_DOCK_ID dock
 * at Z_pogo = 10.17 mm, rear micro-dot grille, acoustic Foley ripples, interactive 3.6 mm XDA keycaps,
 * and magnetic dock animation.
 */
export class OwODigitalTwinScene {
  private readonly container: HTMLElement;
  private readonly callbacks: DigitalTwinCallbacks;
  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene: THREE.Scene;
  private readonly camera: THREE.PerspectiveCamera;
  private readonly controls: OrbitControls;
  private readonly amoledRenderer: AmoledDisplayRenderer;
  private readonly amoledTexture: THREE.CanvasTexture;
  private readonly amoledFrameScheduler = new AmoledFrameScheduler();
  private readonly scratchTerminalColor = new THREE.Color();
  private readonly scratchPadColor = new THREE.Color();
  private readonly resizeObserver: ResizeObserver;
  private readonly raycaster = new THREE.Raycaster();
  private readonly pointerNdc = new THREE.Vector2();

  private readonly terminalDiffuserMat: THREE.MeshPhysicalMaterial;
  private readonly padDiffuserMat: THREE.MeshPhysicalMaterial;
  private readonly deskBounceLight: THREE.PointLight;
  private readonly amoledLight: THREE.PointLight;
  private readonly padGroup: THREE.Group;
  private readonly keycapMeshes: THREE.Mesh[] = [];
  private readonly keycapRestY: number[] = [];
  private readonly keyLedMaterials: THREE.MeshStandardMaterial[] = [];
  private readonly foleyRippleMeshes: THREE.Mesh[] = [];

  private terminalState: TerminalUiState | null = null;
  private padState: OwOPadState | null = null;
  private currentPadSeparationMm = 0;
  private currentKeyDepressionsMm: [number, number, number] = [0, 0, 0];
  private activePointerKey: (0 | 1 | 2) | null = null;
  private cameraTweenTarget: {
    readonly position: THREE.Vector3;
    readonly target: THREE.Vector3;
  } | null = null;

  private animationFrameId: number | null = null;
  private readonly startTimeMs = performance.now();
  private disposed = false;

  public constructor(container: HTMLElement, callbacks: DigitalTwinCallbacks = {}) {
    this.container = container;
    this.callbacks = callbacks;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color("#0d0e11");
    this.scene.fog = new THREE.Fog("#0d0e11", 26, 52);

    const width = Math.max(320, container.clientWidth);
    const height = Math.max(240, container.clientHeight);
    this.camera = new THREE.PerspectiveCamera(34, width / height, 0.1, 100);
    const heroPreset = CAMERA_PRESETS[0] ?? {
      id: "hero" as const,
      label: "Hero ¾",
      position: [11.5, 8.8, 13.5] as const,
      target: [0, 2.3, 0.5] as const,
    };
    this.camera.position.set(...heroPreset.position);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(width, height);
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.18;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.appendChild(this.renderer.domElement);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.minDistance = 7;
    this.controls.maxDistance = 28;
    this.controls.maxPolarAngle = Math.PI * 0.49;
    this.controls.target.set(...heroPreset.target);
    this.controls.addEventListener("start", () => {
      this.cameraTweenTarget = null;
    });

    this.amoledRenderer = new AmoledDisplayRenderer();
    this.amoledTexture = new THREE.CanvasTexture(this.amoledRenderer.canvas);
    this.amoledTexture.colorSpace = THREE.SRGBColorSpace;
    this.amoledTexture.anisotropy = 4;

    this.terminalDiffuserMat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color("#2b2d34"),
      emissive: new THREE.Color("#7C5CFF"),
      emissiveIntensity: 1.6,
      roughness: 0.25,
      metalness: 0.05,
      transmission: 0.2,
      transparent: true,
      opacity: 0.92,
    });

    this.padDiffuserMat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color("#2b2d34"),
      emissive: new THREE.Color("#7C5CFF"),
      emissiveIntensity: 1.6,
      roughness: 0.25,
      metalness: 0.05,
      transmission: 0.2,
      transparent: true,
      opacity: 0.92,
    });

    this.deskBounceLight = new THREE.PointLight("#7C5CFF", 1.8, 16, 1.8);
    this.deskBounceLight.position.set(0, 0.55, 0.4);
    this.scene.add(this.deskBounceLight);

    this.amoledLight = new THREE.PointLight("#7C5CFF", 0.5, 9, 2);
    this.amoledLight.position.set(0, 4.1, 1.2);
    this.scene.add(this.amoledLight);

    this.buildStudioLightingAndDesk();
    this.buildTerminalAssembly();
    this.padGroup = this.buildOwOPadAssembly();
    this.scene.add(this.padGroup);

    this.renderer.domElement.addEventListener("pointerdown", this.handlePointerDown);
    window.addEventListener("pointerup", this.handlePointerUp);
    window.addEventListener("pointercancel", this.handlePointerUp);

    this.resizeObserver = new ResizeObserver(() => {
      this.handleResize();
    });
    this.resizeObserver.observe(container);

    // Re-draw static Status Cards once async web fonts finish loading so crisp font metrics apply.
    if (typeof document !== "undefined" && document.fonts?.ready) {
      void document.fonts.ready.then(() => {
        if (!this.disposed) {
          this.amoledFrameScheduler.reset();
        }
      });
    }

    this.animate();
  }

  public updateStates(terminalState: TerminalUiState, padState: OwOPadState): void {
    this.terminalState = terminalState;
    this.padState = padState;
  }

  public setCameraPreset(presetId: CameraPreset["id"]): void {
    const preset = CAMERA_PRESETS.find((item) => item.id === presetId);
    if (!preset) return;
    this.cameraTweenTarget = {
      position: new THREE.Vector3(...preset.position),
      target: new THREE.Vector3(...preset.target),
    };
  }

  public dispose(): void {
    this.disposed = true;
    if (this.animationFrameId !== null) {
      cancelAnimationFrame(this.animationFrameId);
      this.animationFrameId = null;
    }
    this.resizeObserver.disconnect();
    this.renderer.domElement.removeEventListener("pointerdown", this.handlePointerDown);
    window.removeEventListener("pointerup", this.handlePointerUp);
    window.removeEventListener("pointercancel", this.handlePointerUp);
    this.controls.dispose();
    const disposedGeometries = new Set<THREE.BufferGeometry>();
    const disposedMaterials = new Set<THREE.Material>();
    this.scene.traverse((object) => {
      if (object instanceof THREE.Mesh || object instanceof THREE.LineSegments) {
        if (!disposedGeometries.has(object.geometry)) {
          disposedGeometries.add(object.geometry);
          object.geometry.dispose();
        }
        const materials = Array.isArray(object.material) ? object.material : [object.material];
        for (const material of materials) {
          if (disposedMaterials.has(material)) continue;
          disposedMaterials.add(material);
          if ("map" in material && material.map instanceof THREE.Texture) {
            material.map.dispose();
          }
          material.dispose();
        }
      }
    });
    this.amoledTexture.dispose();
    this.renderer.dispose();
    if (this.renderer.domElement.parentElement === this.container) {
      this.container.removeChild(this.renderer.domElement);
    }
  }

  private createAnodizedAluminumMaterial(): THREE.MeshStandardMaterial {
    return new THREE.MeshStandardMaterial({
      color: new THREE.Color("#1c1e23"),
      roughness: 0.48,
      metalness: 0.72,
    });
  }

  private createSatinBrassMaterial(): THREE.MeshStandardMaterial {
    return new THREE.MeshStandardMaterial({
      color: new THREE.Color("#c8a86b"),
      roughness: 0.34,
      metalness: 0.88,
    });
  }

  /** Adds a shared-geometry 5-pin gold contact strip (ADR-0012, Z_pogo = 10.17 mm, 2.54 mm pitch). */
  private addPogoContactStrip(
    group: THREE.Group,
    params: {
      readonly pinCount: number;
      readonly pitchMm: number;
      readonly centerZMm: number;
      readonly radius: number;
      readonly depth: number;
      readonly posZ: number;
    },
  ): void {
    const goldMat = new THREE.MeshStandardMaterial({
      color: "#e6c373",
      roughness: 0.22,
      metalness: 0.95,
    });
    const pinGeo = new THREE.CylinderGeometry(params.radius, params.radius, params.depth, 12);
    const halfSpan = (params.pinCount - 1) / 2;
    for (let pin = 0; pin < params.pinCount; pin += 1) {
      const pinX = (pin - halfSpan) * params.pitchMm * MM_TO_UNITS;
      const contact = new THREE.Mesh(pinGeo, goldMat);
      contact.rotation.x = Math.PI / 2;
      contact.position.set(pinX, params.centerZMm * MM_TO_UNITS, params.posZ);
      group.add(contact);
    }
  }

  private buildStudioLightingAndDesk(): void {
    const hemi = new THREE.HemisphereLight("#d8dce6", "#16171b", 0.65);
    this.scene.add(hemi);

    const keyLight = new THREE.DirectionalLight("#fff7eb", 2.2);
    keyLight.position.set(10, 16, 11);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(1024, 1024);
    keyLight.shadow.camera.near = 2;
    keyLight.shadow.camera.far = 36;
    const extent = 10;
    keyLight.shadow.camera.left = -extent;
    keyLight.shadow.camera.right = extent;
    keyLight.shadow.camera.top = extent;
    keyLight.shadow.camera.bottom = -extent;
    keyLight.shadow.bias = -0.0005;
    this.scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight("#c8a86b", 1.15);
    rimLight.position.set(-12, 8, -11);
    this.scene.add(rimLight);

    const fillLight = new THREE.DirectionalLight("#8ba4c8", 0.55);
    fillLight.position.set(-8, 6, 10);
    this.scene.add(fillLight);

    // Matte dark desk surface with subtle machined grid rings
    const deskGeo = new THREE.CircleGeometry(34, 64);
    const deskMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#121317"),
      roughness: 0.84,
      metalness: 0.12,
    });
    const desk = new THREE.Mesh(deskGeo, deskMat);
    desk.rotation.x = -Math.PI / 2;
    desk.receiveShadow = true;
    this.scene.add(desk);

    const grid = new THREE.GridHelper(28, 28, "#2a2d35", "#191b20");
    grid.position.y = 0.004;
    this.scene.add(grid);
  }

  private buildTerminalAssembly(): void {
    const t = TERMINAL_DIMENSIONS_MM;
    const group = new THREE.Group();
    const alumMat = this.createAnodizedAluminumMaterial();
    const brassMat = this.createSatinBrassMaterial();
    const siliconeMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#0b0c0e"),
      roughness: 0.95,
      metalness: 0.0,
    });

    // Coordinate mapping: Three.js Z=0 is the front dock plane (Y_cad = 0); Terminal extends to -Z (-6.7 units).
    const centerZ = -(t.depth / 2) * MM_TO_UNITS;
    const widthU = t.width * MM_TO_UNITS;
    const depthU = t.depth * MM_TO_UNITS;

    // 1. Recessed silicone foot (Z = 0.0 - 1.0 mm)
    const foot = new THREE.Mesh(
      new THREE.BoxGeometry((t.width - 4) * MM_TO_UNITS, t.siliconeFootHeight * MM_TO_UNITS, (t.depth - 4) * MM_TO_UNITS),
      siliconeMat,
    );
    foot.position.set(0, (t.siliconeFootHeight / 2) * MM_TO_UNITS, centerZ);
    group.add(foot);

    // 2. Satin-brass C36000 Weighted Base exterior skirt (Z = 1.0 - 4.5 mm)
    const brassHeight = (t.brassSkirtTopZ - t.brassSkirtBottomZ) * MM_TO_UNITS;
    const brass = new THREE.Mesh(new THREE.BoxGeometry(widthU, brassHeight, depthU), brassMat);
    brass.position.set(0, t.brassSkirtBottomZ * MM_TO_UNITS + brassHeight / 2, centerZ);
    brass.castShadow = true;
    brass.receiveShadow = true;
    group.add(brass);

    // 3. Coplanar smoky PC Diffuser Rim (Z = 4.5 - 6.7 mm, 0.6 mm inset)
    const diffuserHeight = (t.diffuserTopZ - t.diffuserBottomZ) * MM_TO_UNITS;
    const diffuser = new THREE.Mesh(
      new THREE.BoxGeometry(
        (t.width - t.diffuserInsetMm * 2) * MM_TO_UNITS,
        diffuserHeight,
        (t.depth - t.diffuserInsetMm * 2) * MM_TO_UNITS,
      ),
      this.terminalDiffuserMat,
    );
    diffuser.position.set(0, t.diffuserBottomZ * MM_TO_UNITS + diffuserHeight / 2, centerZ);
    group.add(diffuser);

    // 4. Pure 02 Slim Cyberdeck Wedge CNC aluminum upper shell (Z = 6.7 -> 50.0 mm, 35.0-deg front ramp)
    const wedgeGeo = createTerminalUpperShellGeometry();

    const wedgeMesh = new THREE.Mesh(wedgeGeo, alumMat);
    wedgeMesh.castShadow = true;
    wedgeMesh.receiveShadow = true;
    group.add(wedgeMesh);

    // 5. Six machined horizontal CNC flank ribs on +/- X sides
    const ribMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#262930"),
      roughness: 0.38,
      metalness: 0.82,
    });
    for (let ribIndex = 0; ribIndex < t.flankRibCount; ribIndex += 1) {
      const zMm = 9.5 + ribIndex * 1.9;
      const ribGeo = new THREE.BoxGeometry(0.06, 0.08, (t.depth - 8) * MM_TO_UNITS);
      for (const side of [-1, 1]) {
        const rib = new THREE.Mesh(ribGeo, ribMat);
        rib.position.set(side * (widthU / 2 + 0.015), zMm * MM_TO_UNITS, centerZ);
        group.add(rib);
      }
    }

    // 6. Recessed 2.41" 600x450 RM690B0 AMOLED mounted flush on the 35.0-degree ramp
    const slopeRad = THREE.MathUtils.degToRad(t.displaySlopeDegrees);
    const rampMidY = (t.displaySlopeRunY / 2) * MM_TO_UNITS;
    const rampMidZ = ((t.frontDockHeight + t.height) / 2) * MM_TO_UNITS;
    const normalOutY = Math.cos(slopeRad);
    const normalOutZ = Math.sin(slopeRad);

    const bezel = new THREE.Mesh(
      new THREE.PlaneGeometry((t.amoledActiveWidthMm + 5.5) * MM_TO_UNITS, (t.amoledActiveHeightMm + 5.5) * MM_TO_UNITS),
      new THREE.MeshStandardMaterial({ color: "#060709", roughness: 0.12, metalness: 0.2 }),
    );
    bezel.position.set(0, rampMidZ + normalOutY * 0.055, -rampMidY + normalOutZ * 0.055);
    bezel.rotation.x = -(Math.PI / 2 - slopeRad);
    group.add(bezel);

    const amoledScreen = new THREE.Mesh(
      new THREE.PlaneGeometry(t.amoledActiveWidthMm * MM_TO_UNITS, t.amoledActiveHeightMm * MM_TO_UNITS),
      new THREE.MeshBasicMaterial({ map: this.amoledTexture }),
    );
    amoledScreen.position.set(0, rampMidZ + normalOutY * 0.065, -rampMidY + normalOutZ * 0.065);
    amoledScreen.rotation.x = -(Math.PI / 2 - slopeRad);
    group.add(amoledScreen);

    // 7. Rear CNC micro-dot speaker grille (X in [-24,+24], Z in [18.5, 38.5]) + Foley acoustic ripples
    const grilleCanvas = document.createElement("canvas");
    grilleCanvas.width = 480;
    grilleCanvas.height = 200;
    const gCtx = grilleCanvas.getContext("2d");
    if (gCtx) {
      gCtx.fillStyle = "#191b20";
      gCtx.fillRect(0, 0, 480, 200);
      gCtx.fillStyle = "#050608";
      const pitchX = 22;
      const pitchY = 19;
      for (let row = 0; row < 9; row += 1) {
        const y = 20 + row * pitchY;
        const offsetX = row % 2 === 1 ? pitchX / 2 : 0;
        for (let col = 0; col < 20; col += 1) {
          const x = 22 + col * pitchX + offsetX;
          if (x < 462) {
            gCtx.beginPath();
            gCtx.arc(x, y, 6.2, 0, Math.PI * 2);
            gCtx.fill();
          }
        }
      }
    }
    const grilleTexture = new THREE.CanvasTexture(grilleCanvas);
    const grillePlate = new THREE.Mesh(
      new THREE.PlaneGeometry(t.grilleWidthMm * MM_TO_UNITS, t.grilleHeightMm * MM_TO_UNITS),
      new THREE.MeshStandardMaterial({ map: grilleTexture, roughness: 0.55, metalness: 0.65 }),
    );
    grillePlate.rotation.y = Math.PI;
    grillePlate.position.set(
      0,
      ((t.grilleBottomZ + t.grilleTopZ) / 2) * MM_TO_UNITS,
      -depthU - 0.045,
    );
    group.add(grillePlate);

    // Animated Foley acoustic wave rings radiating from the rear grille
    for (let ringIndex = 0; ringIndex < 3; ringIndex += 1) {
      const ringGeo = new THREE.RingGeometry(0.65, 0.78, 40);
      const ringMat = new THREE.MeshBasicMaterial({
        color: new THREE.Color("#c8a86b"),
        transparent: true,
        opacity: 0,
        side: THREE.DoubleSide,
      });
      const ringMesh = new THREE.Mesh(ringGeo, ringMat);
      ringMesh.rotation.y = Math.PI;
      ringMesh.position.set(0, ((t.grilleBottomZ + t.grilleTopZ) / 2) * MM_TO_UNITS, -depthU - 0.15);
      ringMesh.visible = false;
      this.foleyRippleMeshes.push(ringMesh);
      group.add(ringMesh);
    }

    // 8. Rear 2x recessed USB-C ports at X = +/-14.0 mm, Z = 10.5 mm
    const portMat = new THREE.MeshStandardMaterial({ color: "#07080a", roughness: 0.3, metalness: 0.9 });
    for (const side of [-1, 1]) {
      const usb = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.34, 0.08), portMat);
      usb.position.set(
        side * t.rearUsbOffsetX * MM_TO_UNITS,
        t.rearUsbCenterZ * MM_TO_UNITS,
        -depthU - 0.03,
      );
      group.add(usb);
    }

    // 9. Front 5-pin resistive POGO_DOCK_ID Magnetic Pogo Dock pins at Z_pogo = 10.17 mm (ADR-0012; visible when Pad is detached)
    this.addPogoContactStrip(group, {
      pinCount: t.pogoPinCount,
      pitchMm: t.pogoPitchMm,
      centerZMm: t.pogoCenterZ,
      radius: 0.055,
      depth: 0.18,
      posZ: 0.06,
    });

    this.scene.add(group);
  }

  private buildOwOPadAssembly(): THREE.Group {
    const p = PAD_DIMENSIONS_MM;
    const group = new THREE.Group();
    const alumMat = this.createAnodizedAluminumMaterial();
    const brassMat = this.createSatinBrassMaterial();
    const siliconeMat = new THREE.MeshStandardMaterial({ color: "#0b0c0e", roughness: 0.95 });

    // OwO Pad sits in front of dock wall (Three.js +Z from 0 to +4.0 units when docked).
    const widthU = p.width * MM_TO_UNITS;
    const depthU = p.depth * MM_TO_UNITS;
    const centerZ = (p.depth / 2) * MM_TO_UNITS;

    // 1. Silicone foot (Z = 0.0 - 1.0 mm)
    const foot = new THREE.Mesh(
      new THREE.BoxGeometry((p.width - 4) * MM_TO_UNITS, p.siliconeFootHeight * MM_TO_UNITS, (p.depth - 4) * MM_TO_UNITS),
      siliconeMat,
    );
    foot.position.set(0, (p.siliconeFootHeight / 2) * MM_TO_UNITS, centerZ);
    group.add(foot);

    // 2. Coplanar 3.5 mm satin-brass skirt (Z = 1.0 - 4.5 mm)
    const brassHeight = (p.brassSkirtTopZ - p.brassSkirtBottomZ) * MM_TO_UNITS;
    const brass = new THREE.Mesh(new THREE.BoxGeometry(widthU, brassHeight, depthU), brassMat);
    brass.position.set(0, p.brassSkirtBottomZ * MM_TO_UNITS + brassHeight / 2, centerZ);
    brass.castShadow = true;
    brass.receiveShadow = true;
    group.add(brass);

    // 3. Coplanar 2.2 mm smoky polycarbonate Diffuser Rim (Z = 4.5 - 6.7 mm)
    const diffuserHeight = (p.diffuserTopZ - p.diffuserBottomZ) * MM_TO_UNITS;
    const diffuser = new THREE.Mesh(
      new THREE.BoxGeometry(
        (p.width - p.diffuserInsetMm * 2) * MM_TO_UNITS,
        diffuserHeight,
        (p.depth - p.diffuserInsetMm * 2) * MM_TO_UNITS,
      ),
      this.padDiffuserMat,
    );
    diffuser.position.set(0, p.diffuserBottomZ * MM_TO_UNITS + diffuserHeight / 2, centerZ);
    group.add(diffuser);

    // 4. Smooth-top anodized 6061 aluminum deck (Z = 6.7 - 20.0 mm)
    const body = new THREE.Mesh(createPadUpperShellGeometry(), alumMat);
    body.castShadow = true;
    body.receiveShadow = true;
    group.add(body);

    // 5. Recessed 59.0 x 19.6 mm CNC key well
    const well = new THREE.Mesh(
      new THREE.BoxGeometry(p.keyWellWidthMm * MM_TO_UNITS, 0.14, p.keyWellDepthMm * MM_TO_UNITS),
      new THREE.MeshStandardMaterial({ color: "#0b0c0f", roughness: 0.7, metalness: 0.4 }),
    );
    well.position.set(0, p.height * MM_TO_UNITS - 0.04, p.keyCenterFromDockMm * MM_TO_UNITS);
    group.add(well);

    // 6. Three interactive matte-black 1U XDA PBT keycaps + south-facing per-key glow
    const keycapMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#14161a"),
      roughness: 0.62,
      metalness: 0.08,
    });
    const capBaseY = (p.height + 3.8) * MM_TO_UNITS;

    for (let index = 0; index < 3; index += 1) {
      const keyX = (index - 1) * p.keyPitchMm * MM_TO_UNITS;
      const keyZ = p.keyCenterFromDockMm * MM_TO_UNITS;

      const ledMat = new THREE.MeshStandardMaterial({
        color: "#1b1d24",
        emissive: new THREE.Color("#7C5CFF"),
        emissiveIntensity: 1.5,
        roughness: 0.3,
      });
      this.keyLedMaterials.push(ledMat);
      const underglowHalo = new THREE.Mesh(new THREE.PlaneGeometry(1.45, 1.45), ledMat);
      underglowHalo.rotation.x = -Math.PI / 2;
      underglowHalo.position.set(keyX, p.height * MM_TO_UNITS + 0.04, keyZ);
      group.add(underglowHalo);

      // Tapered XDA profile frustum (4-sided cylinder rotated 45 deg gives crisp chamfered square keycap)
      const capGeo = new THREE.CylinderGeometry(0.95, 1.18, 0.82, 4);
      capGeo.rotateY(Math.PI / 4);
      const capMesh = new THREE.Mesh(capGeo, keycapMat);
      capMesh.position.set(keyX, capBaseY, keyZ);
      capMesh.castShadow = true;
      capMesh.receiveShadow = true;
      capMesh.userData.keyIndex = index;
      this.keycapMeshes.push(capMesh);
      this.keycapRestY.push(capBaseY);
      group.add(capMesh);
    }

    // 7. Standalone rear USB-C port shifted to X = -27.5 mm, Z = 10.0 mm
    const padUsb = new THREE.Mesh(
      new THREE.BoxGeometry(0.92, 0.34, 0.08),
      new THREE.MeshStandardMaterial({ color: "#07080a", roughness: 0.3, metalness: 0.9 }),
    );
    padUsb.position.set(p.rearUsbOffsetX * MM_TO_UNITS, p.rearUsbCenterZ * MM_TO_UNITS, -0.02);
    group.add(padUsb);

    // 8. Rear 5-pin flat gold target pads (Mill-Max 399-10-105) at Z_pogo = 10.17 mm (ADR-0012)
    this.addPogoContactStrip(group, {
      pinCount: p.pogoPinCount,
      pitchMm: p.pogoPitchMm,
      centerZMm: p.pogoCenterZ,
      radius: 0.065,
      depth: 0.04,
      posZ: -0.01,
    });

    return group;
  }

  private readonly handlePointerDown = (event: PointerEvent): void => {
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.pointerNdc.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    this.pointerNdc.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

    this.raycaster.setFromCamera(this.pointerNdc, this.camera);
    const hits = this.raycaster.intersectObjects(this.keycapMeshes, false);
    const first = hits[0];
    if (first && typeof first.object.userData.keyIndex === "number") {
      const keyIndex = first.object.userData.keyIndex as 0 | 1 | 2;
      this.activePointerKey = keyIndex;
      this.controls.enabled = false;
      this.callbacks.onKeycapPressChange?.(keyIndex, true);
    }
  };

  private readonly handlePointerUp = (): void => {
    if (this.activePointerKey !== null) {
      const released = this.activePointerKey;
      this.activePointerKey = null;
      this.controls.enabled = true;
      this.callbacks.onKeycapPressChange?.(released, false);
    }
  };

  private handleResize(): void {
    if (this.disposed) return;
    const width = Math.max(320, this.container.clientWidth);
    const height = Math.max(240, this.container.clientHeight);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height);
  }

  private readonly animate = (): void => {
    if (this.disposed) return;
    this.animationFrameId = requestAnimationFrame(this.animate);

    const nowPerf = performance.now();
    const elapsedSeconds = (nowPerf - this.startTimeMs) * 0.001;
    const nowEpochMs = Date.now();

    if (this.terminalState) {
      if (this.amoledFrameScheduler.shouldRender(this.terminalState, nowPerf)) {
        this.amoledRenderer.render(this.terminalState, elapsedSeconds);
        this.amoledTexture.needsUpdate = true;
      }

      // Live coplanar Diffuser Rim RGB: use streamed telemetry.state.leds when connected over WebSerial,
      // falling back to local firmware-matched renderer in Offline Preview.
      const parsedColor = parseHexColor(this.terminalState.rgbColor);
      const baseRgb = parsedColor.ok ? parsedColor.value : { r: 124, g: 92, b: 255 };
      const activeLeds =
        this.terminalState.connectionMode === "webserial" &&
        this.terminalState.hasTelemetryLeds &&
        this.terminalState.leds.length > 0
          ? this.terminalState.leds
          : renderAmbientRgbFrame(
              {
                mode: this.terminalState.rgbMode,
                color: baseRgb,
                brightnessPercent: this.terminalState.rgbBrightness,
                speedPercent: this.terminalState.rgbSpeed,
                capMa: this.terminalState.rgbCapMa,
              },
              this.terminalState.activeAvatar,
              nowPerf,
            ).leds;
      const avgTermLed = activeLeds.reduce(
        (acc, led) => ({
          r: acc.r + led.r / activeLeds.length,
          g: acc.g + led.g / activeLeds.length,
          b: acc.b + led.b / activeLeds.length,
        }),
        { r: 0, g: 0, b: 0 },
      );
      const termColor = this.scratchTerminalColor.setRGB(
        avgTermLed.r / 255,
        avgTermLed.g / 255,
        avgTermLed.b / 255,
      );
      const termOn = this.terminalState.rgbMode !== "off" && this.terminalState.rgbBrightness > 0;
      this.terminalDiffuserMat.emissive.copy(termColor);
      this.terminalDiffuserMat.emissiveIntensity = termOn ? 2.1 : 0.05;
      this.deskBounceLight.color.copy(termColor);
      this.deskBounceLight.intensity = termOn ? 1.8 : 0.1;
      this.amoledLight.color.copy(termColor);
      this.amoledLight.intensity = (this.terminalState.amoledBrightness / 255) * 0.55;

      // OwO Pad coplanar Diffuser Rim + per-key RGB
      const padColorHex = this.padState?.rgbColor ?? this.terminalState.rgbColor;
      const padMode = this.padState?.rgbMode ?? this.terminalState.rgbMode;
      const padBright = this.padState?.rgbBrightness ?? this.terminalState.rgbBrightness;
      const parsedPad = parseHexColor(padColorHex);
      const padFrame = renderAmbientRgbFrame(
        {
          mode: padMode,
          color: parsedPad.ok ? parsedPad.value : baseRgb,
          brightnessPercent: padBright,
          speedPercent: this.terminalState.rgbSpeed,
          capMa: OWO_PAD_RGB_HARD_MAX_CAP_MA,
        },
        this.terminalState.activeAvatar,
        nowPerf,
        OWO_PAD_RGB_LED_COUNT,
        OWO_PAD_RGB_HARD_MAX_CAP_MA,
      );
      const avgPadLed = padFrame.leds[0] ?? { r: 0, g: 0, b: 0 };
      const padColor = this.scratchPadColor.setRGB(
        avgPadLed.r / 255,
        avgPadLed.g / 255,
        avgPadLed.b / 255,
      );
      const padOn = padMode !== "off" && padBright > 0;
      this.padDiffuserMat.emissive.copy(padColor);
      this.padDiffuserMat.emissiveIntensity = padOn ? 2.1 : 0.05;
      for (const ledMat of this.keyLedMaterials) {
        ledMat.emissive.copy(padColor);
        ledMat.emissiveIntensity = padOn ? 1.6 : 0.05;
      }

      // Compute exact millimeter scene transforms
      const transforms = computeDigitalTwinTransforms({
        padDocked: this.terminalState.padDocked,
        pressedKeys: this.padState?.pressedKeys ?? [false, false, false],
        foleyPulseElapsedMs:
          this.terminalState.lastFoleyTimestampMs > 0
            ? nowEpochMs - this.terminalState.lastFoleyTimestampMs
            : -1,
      });

      this.currentPadSeparationMm += (transforms.padSeparationMm - this.currentPadSeparationMm) * 0.16;
      this.padGroup.position.z = this.currentPadSeparationMm * MM_TO_UNITS;

      for (let keyIdx = 0; keyIdx < 3; keyIdx += 1) {
        const targetDep = transforms.keyDepressionsMm[keyIdx] ?? 0;
        const currDep = this.currentKeyDepressionsMm[keyIdx] ?? 0;
        const nextDep = currDep + (targetDep - currDep) * 0.35;
        this.currentKeyDepressionsMm[keyIdx] = nextDep;
        const mesh = this.keycapMeshes[keyIdx];
        const restY = this.keycapRestY[keyIdx];
        if (mesh && restY !== undefined) {
          mesh.position.y = restY - nextDep * MM_TO_UNITS;
        }
      }

      // Rear-firing Foley acoustic wave ripples
      const rippleProgress = transforms.foleyRippleProgress;
      for (let i = 0; i < this.foleyRippleMeshes.length; i += 1) {
        const ring = this.foleyRippleMeshes[i];
        if (!ring) continue;
        const mat = ring.material as THREE.MeshBasicMaterial;
        if (rippleProgress <= 0) {
          ring.visible = false;
          continue;
        }
        const staggered = rippleProgress - i * 0.18;
        if (staggered <= 0 || staggered >= 1) {
          ring.visible = false;
          continue;
        }
        ring.visible = true;
        const scale = 1 + staggered * 3.4;
        ring.scale.set(scale, scale * 0.72, 1);
        ring.position.z = -(TERMINAL_DIMENSIONS_MM.depth * MM_TO_UNITS) - 0.18 - staggered * 2.2;
        mat.opacity = (1 - staggered) * 0.75;
      }
    }

    if (this.cameraTweenTarget) {
      this.camera.position.lerp(this.cameraTweenTarget.position, 0.1);
      this.controls.target.lerp(this.cameraTweenTarget.target, 0.1);
      if (
        this.camera.position.distanceTo(this.cameraTweenTarget.position) < 0.04 &&
        this.controls.target.distanceTo(this.cameraTweenTarget.target) < 0.04
      ) {
        this.cameraTweenTarget = null;
      }
    }

    this.controls.update();
    this.renderer.render(this.scene, this.camera);
  };
}

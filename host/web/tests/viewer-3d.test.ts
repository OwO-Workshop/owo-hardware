import fs from "node:fs";
import path from "node:path";
import * as THREE from "three";
import { describe, expect, it, vi } from "vitest";
import {
  DEFAULT_CAMERA_PRESETS,
  MANIFEST_CAMERA_PRESET_IDS,
  ViewerCameraController,
  cadMmToGltfM,
  cartesianMmToSpherical,
  gltfMToCadMm,
  resolveCameraFraming,
  serializeCameraStateForSchema,
  sphericalToCartesianMm,
  type ManifestCameraPresetEntry,
} from "../src/viewer/camera-controller.js";
import {
  BLOWOUT_MODES,
  BlowoutController,
  clampBlowoutFactor,
  computeBlowoutFrame,
  isCableNodeName,
  type BlowoutOffsetsDocument,
  type ViewerBlowoutState,
} from "../src/viewer/blowout-controller.js";
import {
  PartInspector,
  resolvePartRenderState,
  type ComponentsManifestDocument,
  type PartSelectionEvent,
} from "../src/viewer/part-inspector.js";
import {
  assertSameOriginAssetUrl,
  createDefaultViewerState,
  mapViewerModelToState,
  resolveModelIdFromState,
  serializeViewerStateV1,
  validateViewerStateV1,
  type ModelsManifestDocument,
  type ViewerStateV1,
} from "../src/viewer/scene-3d.js";

const REPO_ROOT = path.resolve(import.meta.dirname, "../../..");

function loadJson<T>(relativePath: string): T {
  const fullPath = path.join(REPO_ROOT, relativePath);
  return JSON.parse(fs.readFileSync(fullPath, "utf8")) as T;
}

const MODELS_MANIFEST = loadJson<ModelsManifestDocument>(
  "hardware/viewer-assets/models/models-manifest.json",
);
const BLOWOUT_OFFSETS = loadJson<BlowoutOffsetsDocument>(
  "hardware/viewer-assets/models/blowout-offsets.json",
);
const DOCKED_COMPONENTS_MANIFEST = loadJson<ComponentsManifestDocument>(
  "hardware/blender/docked/exports/components_manifest.json",
);
const TERMINAL_COMPONENTS_MANIFEST = loadJson<ComponentsManifestDocument>(
  "hardware/blender/terminal-v3/exports/components_manifest.json",
);
const PAD_COMPONENTS_MANIFEST = loadJson<ComponentsManifestDocument>(
  "hardware/blender/owo-pad/exports/components_manifest.json",
);

function buildMockSceneForModel(modelKey: keyof typeof BLOWOUT_OFFSETS.models): THREE.Group {
  const model = BLOWOUT_OFFSETS.models[modelKey];
  if (!model) {
    throw new Error(`Missing model ${String(modelKey)} in blowout-offsets.json`);
  }
  const root = new THREE.Group();
  root.name = `Root_${String(modelKey)}`;
  const assembledNodes = model.modes.assembled.nodes;
  for (const nodeName of Object.keys(assembledNodes)) {
    const geom = new THREE.BoxGeometry(0.01, 0.01, 0.01);
    const mat = new THREE.MeshStandardMaterial({ color: 0x333333 });
    const mesh = new THREE.Mesh(geom, mat);
    mesh.name = nodeName;
    mesh.position.set(0.01, 0.02, 0.03);
    root.add(mesh);
  }
  return root;
}

describe("camera-controller", () => {
  it("converts CAD Z-up millimeters to glTF Y-up meters and back losslessly", () => {
    const cad: readonly [number, number, number] = [-182.0, -196.0, 132.0];
    const gltf = cadMmToGltfM(cad);
    expect(gltf[0]).toBeCloseTo(-0.182, 6);
    expect(gltf[1]).toBeCloseTo(0.132, 6);
    expect(gltf[2]).toBeCloseTo(0.196, 6);

    const roundTrip = gltfMToCadMm(gltf);
    expect(roundTrip[0]).toBeCloseTo(cad[0], 6);
    expect(roundTrip[1]).toBeCloseTo(cad[1], 6);
    expect(roundTrip[2]).toBeCloseTo(cad[2], 6);
  });

  it("matches all 10 named camera presets from hardware/viewer-assets/models/models-manifest.json", () => {
    expect(MANIFEST_CAMERA_PRESET_IDS).toHaveLength(10);
    for (const presetId of MANIFEST_CAMERA_PRESET_IDS) {
      const manifestEntry = MODELS_MANIFEST.cameraPresets[presetId] as ManifestCameraPresetEntry;
      expect(manifestEntry).toBeDefined();
      const resolved = resolveCameraFraming({ preset: presetId }, MODELS_MANIFEST.cameraPresets);
      expect(resolved.fovDeg).toBeCloseTo(manifestEntry.fovDeg, 6);
      expect(resolved.projection).toBe(manifestEntry.projection);
      for (let i = 0; i < 3; i += 1) {
        expect(resolved.positionM[i]).toBeCloseTo(manifestEntry.positionM[i]!, 6);
        expect(resolved.targetM[i]).toBeCloseTo(manifestEntry.targetM[i]!, 6);
        expect(resolved.positionMm[i]).toBeCloseTo(manifestEntry.positionMm[i]!, 6);
        expect(resolved.targetMm[i]).toBeCloseTo(manifestEntry.targetMm[i]!, 6);
      }
      expect(DEFAULT_CAMERA_PRESETS[presetId]).toBeDefined();
    }
  });

  it("supports ViewerStateV1 schema preset aliases (iso_front, iso_rear, display_ramp, pcb_top, pcb_bottom)", () => {
    const isoFront = resolveCameraFraming({ preset: "iso_front" }, MODELS_MANIFEST.cameraPresets);
    const hero = resolveCameraFraming({ preset: "hero" }, MODELS_MANIFEST.cameraPresets);
    expect(isoFront.positionM).toEqual(hero.positionM);

    const displayRamp = resolveCameraFraming({ preset: "display_ramp" }, MODELS_MANIFEST.cameraPresets);
    const amoled = resolveCameraFraming({ preset: "amoled" }, MODELS_MANIFEST.cameraPresets);
    expect(displayRamp.positionM).toEqual(amoled.positionM);

    const pcbTop = resolveCameraFraming({ preset: "pcb_top" }, MODELS_MANIFEST.cameraPresets);
    const pcbBottom = resolveCameraFraming({ preset: "pcb_bottom" }, MODELS_MANIFEST.cameraPresets);
    expect(pcbTop.positionMm[2]).toBeGreaterThan(pcbTop.targetMm[2]);
    expect(pcbBottom.positionMm[2]).toBeLessThan(pcbBottom.targetMm[2]);
  });

  it("computes deterministic spherical-to-cartesian CAD coordinates with pole clamping and round-trip", () => {
    const front = sphericalToCartesianMm({
      azimuth_deg: 0,
      elevation_deg: 0,
      distance_mm: 200,
      target: [0, 12, 24],
    });
    expect(front[0]).toBeCloseTo(0, 6);
    expect(front[1]).toBeCloseTo(-188, 6);
    expect(front[2]).toBeCloseTo(24, 6);

    const right = sphericalToCartesianMm({
      azimuth_deg: 90,
      elevation_deg: 0,
      distance_mm: 200,
      target: [0, 0, 20],
    });
    expect(right[0]).toBeCloseTo(200, 6);
    expect(right[1]).toBeCloseTo(0, 6);
    expect(right[2]).toBeCloseTo(20, 6);

    const clampedPole = sphericalToCartesianMm({
      azimuth_deg: 45,
      elevation_deg: 95,
      distance_mm: 150,
      target: [0, 0, 0],
    });
    expect(clampedPole[2]).toBeLessThan(150);
    expect(clampedPole[2]).toBeGreaterThan(149.9);

    const roundTrip = cartesianMmToSpherical(
      sphericalToCartesianMm({
        azimuth_deg: -35,
        elevation_deg: 28,
        distance_mm: 240,
        target: [5, 10, 15],
      }),
      [5, 10, 15],
    );
    expect(roundTrip.azimuth_deg).toBeCloseTo(-35, 4);
    expect(roundTrip.elevation_deg).toBeCloseTo(28, 4);
    expect(roundTrip.distance_mm).toBeCloseTo(240, 4);
  });

  it("applies instant zero-lag snaps and explicit/spherical states repeatably to a PerspectiveCamera", () => {
    const camera = new THREE.PerspectiveCamera(34, 16 / 9, 0.001, 20);
    const controller = new ViewerCameraController(camera, {
      manifestPresets: MODELS_MANIFEST.cameraPresets,
    });

    controller.setExplicit(
      { position: [100, -150, 80], target: [0, 10, 20], fov: 40 },
      { instant: true },
    );
    expect(camera.fov).toBeCloseTo(40, 6);
    expect(camera.position.x).toBeCloseTo(0.1, 6);
    expect(camera.position.y).toBeCloseTo(0.08, 6);
    expect(camera.position.z).toBeCloseTo(0.15, 6);

    const snapA = controller.setPreset("pogo_dock", { instant: true });
    const posA = camera.position.toArray();
    controller.setPreset("hero", { instant: true });
    const snapB = controller.setPreset("pogo_dock", { instant: true });
    const posB = camera.position.toArray();
    expect(snapA).toEqual(snapB);
    expect(posA).toEqual(posB);

    // Smooth non-instant transition converges across update() ticks.
    controller.setPreset("top", { instant: false });
    expect(controller.update(0.016)).toBe(true);
    for (let i = 0; i < 120; i += 1) {
      controller.update(0.05);
    }
    const topPreset = MODELS_MANIFEST.cameraPresets.top!;
    expect(camera.position.x).toBeCloseTo(topPreset.positionM[0], 3);
    expect(camera.position.y).toBeCloseTo(topPreset.positionM[1], 3);
    expect(camera.position.z).toBeCloseTo(topPreset.positionM[2], 3);

    controller.dispose();
  });

  it("serializes manifest-only preset names cleanly for ViewerStateV1 schema compatibility", () => {
    expect(serializeCameraStateForSchema({ preset: "hero" })).toEqual({ preset: "iso_front" });
    expect(serializeCameraStateForSchema({ preset: "amoled" })).toEqual({ preset: "display_ramp" });
    const plinthSchema = serializeCameraStateForSchema(
      { preset: "plinth" },
      MODELS_MANIFEST.cameraPresets,
    );
    expect("position" in plinthSchema && "target" in plinthSchema && "fov" in plinthSchema).toBe(true);
  });
});

describe("blowout-controller", () => {
  it("clamps blowout factor safely to [0, 1]", () => {
    expect(clampBlowoutFactor(-0.5)).toBe(0);
    expect(clampBlowoutFactor(0)).toBe(0);
    expect(clampBlowoutFactor(0.42)).toBeCloseTo(0.42, 6);
    expect(clampBlowoutFactor(1.8)).toBe(1);
    expect(() => clampBlowoutFactor(Number.NaN)).toThrow();
  });

  it("interpolates full_blowout and pcb_ic_blowout offsets linearly across factor 0.0 -> 0.5 -> 1.0", () => {
    const modelEntry = BLOWOUT_OFFSETS.models.docked_cad!;
    const root = buildMockSceneForModel("docked_cad");
    const controller = new BlowoutController();
    controller.bindSceneRoot(root, modelEntry);

    const shellNode = root.getObjectByName("OwO_Pad_Aluminum_Top_Shell")!;
    const offset = modelEntry.modes.full_blowout.nodes.OwO_Pad_Aluminum_Top_Shell!.gltfOffsetM;

    controller.applyState({ mode: "full_blowout", factor: 0.0, show_cables: false });
    expect(shellNode.position.x).toBeCloseTo(0.01, 6);
    expect(shellNode.position.y).toBeCloseTo(0.02, 6);
    expect(shellNode.position.z).toBeCloseTo(0.03, 6);

    controller.applyState({ mode: "full_blowout", factor: 0.5, show_cables: false });
    expect(shellNode.position.x).toBeCloseTo(0.01 + offset[0] * 0.5, 6);
    expect(shellNode.position.y).toBeCloseTo(0.02 + offset[1] * 0.5, 6);
    expect(shellNode.position.z).toBeCloseTo(0.03 + offset[2] * 0.5, 6);

    controller.applyState({ mode: "full_blowout", factor: 1.0, show_cables: false });
    expect(shellNode.position.x).toBeCloseTo(0.01 + offset[0], 6);
    expect(shellNode.position.y).toBeCloseTo(0.02 + offset[1], 6);
    expect(shellNode.position.z).toBeCloseTo(0.03 + offset[2], 6);
  });

  it("applies cutaway translucent X-ray shell and toggles USBC_Cable_* visibility across all 4 modes", () => {
    const modelEntry = BLOWOUT_OFFSETS.models.docked_cad!;
    const root = buildMockSceneForModel("docked_cad");
    const controller = new BlowoutController();
    controller.bindSceneRoot(root, modelEntry);

    expect(isCableNodeName("USBC_Cable_Terminal_Host_J1", modelEntry)).toBe(true);
    expect(isCableNodeName("USBC_Cable_Terminal_Hub1_J2", modelEntry)).toBe(true);
    expect(isCableNodeName("OwO_Pad_Aluminum_Top_Shell", modelEntry)).toBe(false);

    const frameHiddenCables = controller.applyState({
      mode: "cutaway",
      factor: 1.0,
      show_cables: false,
    });
    expect(frameHiddenCables.get("OwO_Terminal_V3_Aluminum_Top_Shell")?.xray).toBe(true);
    expect(frameHiddenCables.get("OwO_Pad_Aluminum_Top_Shell")?.xray).toBe(true);
    expect(frameHiddenCables.get("OwO_Terminal_V3_Main_PCB_FR4_ENIG")?.xray).toBe(false);
    expect(frameHiddenCables.get("USBC_Cable_Terminal_Host_J1")?.visible).toBe(false);
    expect(root.getObjectByName("USBC_Cable_Terminal_Host_J1")?.visible).toBe(false);

    const frameShownCables = controller.applyState({
      mode: "cutaway",
      factor: 1.0,
      show_cables: true,
    });
    expect(frameShownCables.get("USBC_Cable_Terminal_Host_J1")?.visible).toBe(true);
    expect(root.getObjectByName("USBC_Cable_Terminal_Host_J1")?.visible).toBe(true);

    for (const mode of BLOWOUT_MODES) {
      const state: ViewerBlowoutState = { mode, factor: 1.0, show_cables: false };
      const frame = computeBlowoutFrame(
        modelEntry,
        state,
        new Map(Object.keys(modelEntry.modes.assembled.nodes).map((n) => [n, [0, 0, 0] as const])),
      );
      expect(frame.size).toBe(modelEntry.nodeCount);
    }
  });

  it("works cleanly on component-granular models (docked_components, terminal_components, pad_components)", () => {
    for (const key of ["docked_components", "terminal_components", "pad_components"] as const) {
      const modelEntry = BLOWOUT_OFFSETS.models[key]!;
      const root = buildMockSceneForModel(key);
      const controller = new BlowoutController();
      controller.bindSceneRoot(root, modelEntry);
      for (const mode of BLOWOUT_MODES) {
        const frame = controller.applyState({ mode, factor: 0.75, show_cables: false });
        expect(frame.size).toBe(modelEntry.nodeCount);
      }
    }
  });
});

describe("part-inspector", () => {
  it("loads both owo-components-manifest-v2 and terminal-v3 manifests and searches by name/designator/MPN/subsystem", () => {
    const inspector = new PartInspector();
    const parts = inspector.loadManifest(DOCKED_COMPONENTS_MANIFEST);
    expect(parts.length).toBe(93);

    const crystalByDesignator = inspector.searchParts("Y1");
    expect(crystalByDesignator.some((p) => p.id === "Abracon_12MHz_RP2040_Crystal")).toBe(true);

    const crystalByMpn = inspector.searchParts("ABM8-12.000MHZ-B2-T");
    expect(crystalByMpn.some((p) => p.designator === "Y1")).toBe(true);

    const bySubsystem = inspector.searchParts("Fasteners");
    expect(bySubsystem.length).toBeGreaterThanOrEqual(6);

    const tree = inspector.getPartTree();
    expect(tree.length).toBeGreaterThan(0);
    expect(tree.reduce((sum, g) => sum + g.parts.length, 0)).toBe(93);

    // Also supports terminal-v3 manifest (no schema field, no bbox field) and pad manifest.
    const terminalInspector = new PartInspector();
    const terminalParts = terminalInspector.loadManifest(TERMINAL_COMPONENTS_MANIFEST);
    expect(terminalParts.length).toBe(78);
    expect(terminalParts.every((p) => p.id.length > 0 && p.subsystem.length > 0)).toBe(true);

    const padInspector = new PartInspector();
    const padParts = padInspector.loadManifest(PAD_COMPONENTS_MANIFEST);
    expect(padParts.length).toBe(80);
    expect(padInspector.searchParts("RP2040").length).toBeGreaterThan(0);
  });

  it("manages select, hide, isolate, and X-ray state transitions and emits cross-probe events", () => {
    const events: PartSelectionEvent[] = [];
    const inspector = new PartInspector({
      onSelectionChange: (ev) => events.push(ev),
    });
    inspector.loadManifest(DOCKED_COMPONENTS_MANIFEST);

    inspector.selectPart("Abracon_12MHz_RP2040_Crystal");
    expect(events).toHaveLength(1);
    expect(events[0]?.designators).toEqual(["Y1"]);
    expect(events[0]?.primaryPart?.mpn).toBe("ABM8-12.000MHZ-B2-T");

    inspector.toggleHidden("Abracon_12MHz_RP2040_Crystal");
    expect(inspector.getSelectionState().hidden).toContain("Abracon_12MHz_RP2040_Crystal");

    const hiddenRender = resolvePartRenderState(
      "Abracon_12MHz_RP2040_Crystal",
      inspector.getSelectionState(),
      true,
      false,
    );
    expect(hiddenRender.visible).toBe(false);

    inspector.toggleHidden("Abracon_12MHz_RP2040_Crystal");
    inspector.toggleIsolated("Abracon_12MHz_RP2040_Crystal");
    expect(
      resolvePartRenderState("Abracon_12MHz_RP2040_Crystal", inspector.getSelectionState(), true, false).visible,
    ).toBe(true);
    expect(
      resolvePartRenderState("Base_Torx_Screw_M2_Front_Left", inspector.getSelectionState(), true, false).visible,
    ).toBe(false);

    inspector.toggleXray("Abracon_12MHz_RP2040_Crystal");
    expect(
      resolvePartRenderState("Abracon_12MHz_RP2040_Crystal", inspector.getSelectionState(), true, false).xray,
    ).toBe(true);

    inspector.resetVisibility();
    expect(inspector.getSelectionState()).toEqual({
      selected: ["Abracon_12MHz_RP2040_Crystal"],
      isolated: [],
      hidden: [],
      xray: [],
    });
  });

  it("raycasts click-to-select onto visible Three.js meshes and skips hidden ones", () => {
    const root = new THREE.Group();
    const frontMesh = new THREE.Mesh(
      new THREE.BoxGeometry(0.1, 0.1, 0.1),
      new THREE.MeshStandardMaterial(),
    );
    frontMesh.name = "Abracon_12MHz_RP2040_Crystal";
    frontMesh.position.set(0, 0, 0);

    const backMesh = new THREE.Mesh(
      new THREE.BoxGeometry(0.1, 0.1, 0.1),
      new THREE.MeshStandardMaterial(),
    );
    backMesh.name = "Base_Torx_Screw_M2_Front_Left";
    backMesh.position.set(0, 0, -0.3);

    root.add(frontMesh, backMesh);
    root.updateMatrixWorld(true);

    const camera = new THREE.PerspectiveCamera(45, 1, 0.01, 10);
    camera.position.set(0, 0, 1);
    camera.lookAt(0, 0, 0);
    camera.updateMatrixWorld(true);

    const inspector = new PartInspector();
    inspector.loadManifest(DOCKED_COMPONENTS_MANIFEST, root);

    const hit1 = inspector.raycastPointer(0, 0, camera, root);
    expect(hit1?.id).toBe("Abracon_12MHz_RP2040_Crystal");

    frontMesh.visible = false;
    const hit2 = inspector.raycastPointer(0, 0, camera, root);
    expect(hit2?.id).toBe("Base_Torx_Screw_M2_Front_Left");
  });
});

describe("scene-3d & ViewerStateV1", () => {
  it("enforces same-origin asset URLs and rejects external URLs and path traversal", () => {
    expect(assertSameOriginAssetUrl("./models/OwO-Docked-System-Assembly.glb")).toBe(
      "./models/OwO-Docked-System-Assembly.glb",
    );
    expect(assertSameOriginAssetUrl("/models/blowout-offsets.json")).toBe(
      "/models/blowout-offsets.json",
    );
    expect(() => assertSameOriginAssetUrl("https://evil.example/model.glb")).toThrow();
    expect(() => assertSameOriginAssetUrl("http://cdn.example/model.glb")).toThrow();
    expect(() => assertSameOriginAssetUrl("//cdn.example/model.glb")).toThrow();
    expect(() => assertSameOriginAssetUrl("../secret/file.json")).toThrow();
    expect(() => assertSameOriginAssetUrl("data:application/octet-stream,abc")).toThrow();
  });

  it("maps ViewerModelId <-> ViewerStateV1 modelState cleanly", () => {
    const cadState = mapViewerModelToState("docked_cad");
    expect(cadState).toEqual({ asset_id: "docked_pair", variant: "real_cad" });
    expect(resolveModelIdFromState(cadState)).toBe("docked_cad");

    const compState = mapViewerModelToState("docked_components");
    expect(compState).toEqual({ asset_id: "docked_pair", variant: "component_granular" });
    expect(resolveModelIdFromState(compState)).toBe("docked_components");

    expect(resolveModelIdFromState(mapViewerModelToState("terminal_components"))).toBe(
      "terminal_components",
    );
    expect(resolveModelIdFromState(mapViewerModelToState("pad_components"))).toBe("pad_components");
  });

  it("validates and round-trip serializes ViewerStateV1 with monotonic revision invariants", () => {
    const state: ViewerStateV1 = createDefaultViewerState({
      revision: 5,
      applied_revision: 5,
      blowout: { mode: "full_blowout", factor: 0.65, show_cables: true },
      camera: { azimuth_deg: -30, elevation_deg: 25, distance_mm: 220, target: [0, 12, 22] },
      selection: {
        selected: ["OwO_Terminal_V3_Main_PCB_FR4_ENIG"],
        isolated: [],
        hidden: ["USBC_Cable_Terminal_Host_J1"],
        xray: ["OwO_Terminal_V3_Aluminum_Top_Shell"],
      },
    });

    const json = serializeViewerStateV1(state, MODELS_MANIFEST.cameraPresets);
    const parsed = validateViewerStateV1(JSON.parse(json));
    expect(parsed).toEqual(state);

    // Rejects applied_revision > revision invariant violation.
    expect(() =>
      validateViewerStateV1({
        ...state,
        revision: 3,
        applied_revision: 4,
      }),
    ).toThrow();

    // Rejects wrong schema_version.
    expect(() =>
      validateViewerStateV1({
        ...state,
        schema_version: 2,
      }),
    ).toThrow();

    // Rejects unknown camera preset, out-of-range fov/zoom, and invalid sheet ID.
    expect(() =>
      validateViewerStateV1({
        ...state,
        camera: { preset: "unknown_preset" },
      }),
    ).toThrow();
    expect(() =>
      validateViewerStateV1({
        ...state,
        camera: { position: [0, -200, 50], target: [0, 0, 0], fov: 5 },
      }),
    ).toThrow();
    expect(() =>
      validateViewerStateV1({
        ...state,
        schematic: { ...state.schematic, sheet: "../bad" },
      }),
    ).toThrow();
  });

  it("never invokes global fetch with external origins", () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    expect(() => assertSameOriginAssetUrl("https://threejs.org/examples/model.glb")).toThrow();
    expect(fetchSpy).not.toHaveBeenCalled();
  });
});

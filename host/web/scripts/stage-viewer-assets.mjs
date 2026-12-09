import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";

export const HARDWARE_BUNDLE_MAX_FILES = 256;
export const HARDWARE_BUNDLE_MAX_FILE_BYTES = 4 * 1024 * 1024;
export const HARDWARE_BUNDLE_MAX_TOTAL_BYTES = 16 * 1024 * 1024;

function assertSafeRelPath(relPath, label) {
  if (
    typeof relPath !== "string" ||
    relPath.length === 0 ||
    relPath.startsWith("/") ||
    relPath.includes("..") ||
    relPath.includes("\0")
  ) {
    throw new Error(`Unsafe relative path for ${label}: ${String(relPath)}`);
  }
}

function copyChecked(srcPath, destPath, label) {
  if (!existsSync(srcPath) || !statSync(srcPath).isFile()) {
    throw new Error(`Required viewer asset missing (${label}): ${srcPath}`);
  }
  mkdirSync(path.dirname(destPath), { recursive: true });
  copyFileSync(srcPath, destPath);
  return statSync(destPath).size;
}

/**
 * Stages canonical 3D CAD/component GLBs, manifests, blowout offsets, and KiCad
 * schematic SVGs into `<destViewerDir>/{models,schematics}/` for both
 * `dist-owo-ui-hardware/assets/viewer/` and `dist/assets/viewer/`.
 */
export function stageViewerAssets(repoRoot, destViewerDir) {
  const modelsManifestSrc = path.join(repoRoot, "hardware/viewer-assets/models/models-manifest.json");
  const schematicsManifestSrc = path.join(
    repoRoot,
    "hardware/viewer-assets/schematics/schematics-manifest.json",
  );

  if (!existsSync(modelsManifestSrc)) {
    throw new Error(`Missing models-manifest.json: ${modelsManifestSrc}`);
  }
  if (!existsSync(schematicsManifestSrc)) {
    throw new Error(`Missing schematics-manifest.json: ${schematicsManifestSrc}`);
  }

  const modelsManifest = JSON.parse(readFileSync(modelsManifestSrc, "utf8"));
  const schematicsManifest = JSON.parse(readFileSync(schematicsManifestSrc, "utf8"));
  const staged = [];

  const stageOne = (srcAbs, relUnderViewer, label) => {
    assertSafeRelPath(relUnderViewer, label);
    const destAbs = path.join(destViewerDir, relUnderViewer);
    const bytes = copyChecked(srcAbs, destAbs, label);
    staged.push({ relativePath: relUnderViewer, bytes });
  };

  stageOne(modelsManifestSrc, "models/models-manifest.json", "models-manifest");

  if (modelsManifest.blowoutOffsets) {
    assertSafeRelPath(modelsManifest.blowoutOffsets.path, "blowoutOffsets.path");
    assertSafeRelPath(modelsManifest.blowoutOffsets.stagedName, "blowoutOffsets.stagedName");
    stageOne(
      path.join(repoRoot, modelsManifest.blowoutOffsets.path),
      modelsManifest.blowoutOffsets.stagedName,
      "blowoutOffsets",
    );
  }

  const modelEntries = Object.entries(modelsManifest.models ?? {}).sort(([a], [b]) =>
    a.localeCompare(b),
  );
  for (const [modelId, entry] of modelEntries) {
    if (!entry || typeof entry !== "object") continue;
    if (entry.glb) {
      assertSafeRelPath(entry.glb.path, `${modelId}.glb.path`);
      assertSafeRelPath(entry.glb.stagedName, `${modelId}.glb.stagedName`);
      stageOne(path.join(repoRoot, entry.glb.path), entry.glb.stagedName, `${modelId}.glb`);
    }
    if (entry.componentsManifest) {
      assertSafeRelPath(entry.componentsManifest.path, `${modelId}.componentsManifest.path`);
      assertSafeRelPath(
        entry.componentsManifest.stagedName,
        `${modelId}.componentsManifest.stagedName`,
      );
      stageOne(
        path.join(repoRoot, entry.componentsManifest.path),
        entry.componentsManifest.stagedName,
        `${modelId}.componentsManifest`,
      );
    }
  }

  stageOne(schematicsManifestSrc, "schematics/schematics-manifest.json", "schematics-manifest");

  const boardEntries = Object.entries(schematicsManifest.boards ?? {}).sort(([a], [b]) =>
    a.localeCompare(b),
  );
  for (const [boardId, board] of boardEntries) {
    const sheets = Array.isArray(board?.sheets) ? board.sheets : [];
    for (const sheet of sheets) {
      assertSafeRelPath(sheet.svg, `${boardId}.${sheet.id}.svg`);
      stageOne(
        path.join(repoRoot, "hardware/viewer-assets/schematics", sheet.svg),
        path.posix.join("schematics", sheet.svg),
        `${boardId}.${sheet.id}.svg`,
      );
    }
  }

  const totalBytes = staged.reduce((sum, item) => sum + item.bytes, 0);
  return { staged, fileCount: staged.length, totalBytes };
}

/**
 * Enforces `owo-control/crates/owo-control/src/ui_hardware_bundle.rs` fail-closed caps.
 */
export function assertHardwareBundleBudgets(filesMap) {
  const entries = Object.entries(filesMap);
  if (entries.length > HARDWARE_BUNDLE_MAX_FILES) {
    throw new Error(
      `Bundle file count ${entries.length} exceeds ui_hardware_bundle.rs limit (${HARDWARE_BUNDLE_MAX_FILES})`,
    );
  }
  let totalBytes = 0;
  for (const [relPath, meta] of entries) {
    if (meta.bytes > HARDWARE_BUNDLE_MAX_FILE_BYTES) {
      throw new Error(
        `Bundle file "${relPath}" (${meta.bytes} bytes) exceeds ui_hardware_bundle.rs per-file limit (${HARDWARE_BUNDLE_MAX_FILE_BYTES} bytes)`,
      );
    }
    totalBytes += meta.bytes;
  }
  if (totalBytes > HARDWARE_BUNDLE_MAX_TOTAL_BYTES) {
    throw new Error(
      `Bundle total size ${totalBytes} bytes exceeds ui_hardware_bundle.rs total limit (${HARDWARE_BUNDLE_MAX_TOTAL_BYTES} bytes)`,
    );
  }
  return { fileCount: entries.length, totalBytes };
}

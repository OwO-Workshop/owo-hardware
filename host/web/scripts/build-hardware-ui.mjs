import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  renameSync,
  statSync,
  writeFileSync,
} from "node:fs";
import path from "node:path";
import { assertHardwareBundleBudgets, stageViewerAssets } from "./stage-viewer-assets.mjs";

const webRoot = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(webRoot, "../..");
const specRoot = path.join(repoRoot, ".owo-spec");
const componentManifestRelPath = "share/owo/components/hardware.json";
const componentSchemaPath = path.join(specRoot, "schemas/v1/component-manifest.schema.json");
const distDir = path.join(webRoot, "dist-owo-ui-hardware");
const viteBin = path.join(repoRoot, "host/node_modules/.bin/vite");

function validateSchemaObject(value, schemaNode, defs, jsonPath = "$") {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`Component manifest ${jsonPath} must be a JSON object`);
  }
  const props = schemaNode.properties ?? {};
  for (const reqKey of schemaNode.required ?? []) {
    if (!Object.prototype.hasOwnProperty.call(value, reqKey)) {
      throw new Error(`Component manifest ${jsonPath} missing required field "${reqKey}"`);
    }
  }
  if (schemaNode.additionalProperties === false) {
    for (const key of Object.keys(value)) {
      if (!Object.prototype.hasOwnProperty.call(props, key)) {
        throw new Error(`Component manifest ${jsonPath}.${key} is not allowed by component-manifest.schema.json`);
      }
    }
  }
  for (const [key, propVal] of Object.entries(value)) {
    let spec = props[key];
    if (!spec) continue;
    if (typeof spec.$ref === "string" && spec.$ref.startsWith("#/$defs/")) {
      spec = defs[spec.$ref.slice("#/$defs/".length)];
    }
    if (!spec) {
      throw new Error(`Unresolved schema spec for ${jsonPath}.${key}`);
    }
    if (spec.const !== undefined && propVal !== spec.const) {
      throw new Error(`Component manifest ${jsonPath}.${key} must equal ${JSON.stringify(spec.const)}`);
    }
    if (Array.isArray(spec.enum) && !spec.enum.includes(propVal)) {
      throw new Error(`Component manifest ${jsonPath}.${key} must be one of ${spec.enum.join(", ")}`);
    }
    if (spec.type === "string") {
      if (typeof propVal !== "string") {
        throw new Error(`Component manifest ${jsonPath}.${key} must be a string`);
      }
      if (spec.minLength !== undefined && propVal.length < spec.minLength) {
        throw new Error(`Component manifest ${jsonPath}.${key} shorter than minLength ${spec.minLength}`);
      }
      if (spec.maxLength !== undefined && propVal.length > spec.maxLength) {
        throw new Error(`Component manifest ${jsonPath}.${key} exceeds maxLength ${spec.maxLength}`);
      }
      if (spec.pattern && !new RegExp(spec.pattern).test(propVal)) {
        throw new Error(`Component manifest ${jsonPath}.${key} does not match ${spec.pattern}`);
      }
      if (spec.not?.pattern && new RegExp(spec.not.pattern).test(propVal)) {
        throw new Error(`Component manifest ${jsonPath}.${key} matches forbidden pattern ${spec.not.pattern}`);
      }
    } else if (spec.type === "boolean") {
      if (typeof propVal !== "boolean") {
        throw new Error(`Component manifest ${jsonPath}.${key} must be a boolean`);
      }
    } else if (spec.type === "object") {
      validateSchemaObject(propVal, spec, defs, `${jsonPath}.${key}`);
    }
  }
}

function validateAndStageComponentManifest() {
  const srcPath = path.join(repoRoot, componentManifestRelPath);
  if (!existsSync(srcPath)) {
    throw new Error(`Required component manifest missing: ${srcPath}`);
  }
  if (!existsSync(componentSchemaPath)) {
    throw new Error(`Required .owo-spec component manifest schema missing: ${componentSchemaPath}`);
  }
  const schema = JSON.parse(readFileSync(componentSchemaPath, "utf8"));
  const componentManifest = JSON.parse(readFileSync(srcPath, "utf8"));
  validateSchemaObject(componentManifest, schema, schema.$defs ?? {});
  if (componentManifest.service_id !== "hardware") {
    throw new Error(`Component manifest service_id must be "hardware", got ${String(componentManifest.service_id)}`);
  }
  if (typeof componentManifest.protocol_version !== "string" || componentManifest.protocol_version.length === 0) {
    throw new Error(`Component manifest missing required owo-ctl protocol_version`);
  }
  if (
    typeof componentManifest.min_protocol_version !== "string" ||
    componentManifest.min_protocol_version.length === 0
  ) {
    throw new Error(`Component manifest missing required owo-ctl min_protocol_version`);
  }
  if (typeof componentManifest.binary_path !== "string" || componentManifest.binary_path.startsWith("/")) {
    throw new Error(
      `Component manifest binary_path must be a portable prefix-relative path, got ${String(componentManifest.binary_path)}`,
    );
  }
  if (
    typeof componentManifest.ui_surface?.bundle_dir !== "string" ||
    componentManifest.ui_surface.bundle_dir.startsWith("/")
  ) {
    throw new Error(
      `Component manifest ui_surface.bundle_dir must be a portable prefix-relative path, got ${String(componentManifest.ui_surface?.bundle_dir)}`,
    );
  }
  copyRelativeFile(repoRoot, componentManifestRelPath, distDir);
  if (typeof componentManifest.config_schema_path === "string" && componentManifest.config_schema_path.length > 0) {
    const schemaSrc = path.join(specRoot, componentManifest.config_schema_path);
    if (!existsSync(schemaSrc)) {
      throw new Error(`Declared config_schema_path missing in .owo-spec: ${schemaSrc}`);
    }
    const stagedSchemaDest = path.join(distDir, "share/owo/components", componentManifest.config_schema_path);
    mkdirSync(path.dirname(stagedSchemaDest), { recursive: true });
    copyFileSync(schemaSrc, stagedSchemaDest);
  }
  return componentManifest;
}

function copyRelativeFile(sourceRoot, relativePath, destRoot) {
  const src = path.join(sourceRoot, relativePath);
  if (!existsSync(src)) {
    throw new Error(`Required .owo-spec asset missing: ${src}`);
  }
  const dest = path.join(destRoot, relativePath);
  mkdirSync(path.dirname(dest), { recursive: true });
  copyFileSync(src, dest);
}

function collectFilesSorted(rootDir, currentDir = rootDir) {
  const results = [];
  const entries = readdirSync(currentDir, { withFileTypes: true }).sort((a, b) =>
    a.name.localeCompare(b.name),
  );
  for (const entry of entries) {
    const full = path.join(currentDir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectFilesSorted(rootDir, full));
    } else if (entry.isFile()) {
      results.push(path.relative(rootDir, full).split(path.sep).join("/"));
    }
  }
  return results;
}

execFileSync(viteBin, ["build", "--config", "vite.hardware-ui.config.ts"], {
  cwd: webRoot,
  stdio: "inherit",
});

const builtHtml = path.join(distDir, "hardware-ui.html");
const indexHtml = path.join(distDir, "index.html");
if (existsSync(builtHtml)) {
  renameSync(builtHtml, indexHtml);
}
if (!existsSync(indexHtml)) {
  throw new Error(`owo ui hardware build did not produce ${indexHtml}`);
}

// Copy synced .owo-spec design system assets so dist-owo-ui-hardware/ is 100% self-contained.
for (const asset of [
  "tokens/tokens.css",
  "themes/themes.css",
  "ui-kit/owo-ui.css",
  "ui-kit/owo-ui.js",
  "assets/product-icons/svg/owo-terminal.svg",
]) {
  copyRelativeFile(specRoot, asset, distDir);
}

const fontsDir = path.join(specRoot, "ui-kit/fonts");
if (existsSync(fontsDir)) {
  for (const fontName of readdirSync(fontsDir).sort()) {
    const src = path.join(fontsDir, fontName);
    if (statSync(src).isFile()) {
      copyRelativeFile(specRoot, path.join("ui-kit/fonts", fontName), distDir);
    }
  }
}

const componentManifest = validateAndStageComponentManifest();
stageViewerAssets(repoRoot, path.join(distDir, "assets", "viewer"));

const pkg = JSON.parse(readFileSync(path.join(webRoot, "package.json"), "utf8"));
const specVersion = existsSync(path.join(specRoot, "SPEC_VERSION"))
  ? readFileSync(path.join(specRoot, "SPEC_VERSION"), "utf8").trim()
  : "unknown";

const files = {};
for (const relPath of collectFilesSorted(distDir)) {
  if (relPath === "bundle-manifest.json") continue;
  const data = readFileSync(path.join(distDir, relPath));
  files[relPath] = {
    sha256: createHash("sha256").update(data).digest("hex"),
    bytes: data.length,
  };
}

assertHardwareBundleBudgets(files);

const manifest = {
  schemaVersion: 1,
  surface: "hardware",
  version: String(pkg.version ?? "0.1.0"),
  protocolVersion: componentManifest.protocol_version,
  minProtocolVersion: componentManifest.min_protocol_version,
  specVersion,
  entry: "index.html",
  routes: ["", "terminal", "pad", "firmware", "viewer"],
  csp: "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  files,
};

writeFileSync(
  path.join(distDir, "bundle-manifest.json"),
  `${JSON.stringify(manifest, null, 2)}\n`,
  "utf8",
);

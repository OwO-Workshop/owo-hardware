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

const webRoot = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(webRoot, "../..");
const specRoot = path.join(repoRoot, ".owo-spec");
const distDir = path.join(webRoot, "dist-hardware-studio");
const viteBin = path.join(repoRoot, "host/node_modules/.bin/vite");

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

execFileSync(viteBin, ["build", "--config", "vite.hardware-studio.config.ts"], {
  cwd: webRoot,
  stdio: "inherit",
});

const builtHtml = path.join(distDir, "hardware-studio.html");
const indexHtml = path.join(distDir, "index.html");
if (existsSync(builtHtml)) {
  renameSync(builtHtml, indexHtml);
}
if (!existsSync(indexHtml)) {
  throw new Error(`Hardware Studio build did not produce ${indexHtml}`);
}

// Copy synced .owo-spec design system assets so dist-hardware-studio/ is 100% self-contained.
for (const asset of [
  "tokens/tokens.css",
  "themes/themes.css",
  "ui-kit/owo-ui.css",
  "ui-kit/owo-ui.js",
  "assets/product-icons/svg/owo-studio.svg",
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

const manifest = {
  schemaVersion: 1,
  surface: "hardware",
  version: String(pkg.version ?? "0.1.0"),
  specVersion,
  entry: "index.html",
  routes: ["", "keys", "pad", "setup"],
  csp: "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  files,
};

writeFileSync(
  path.join(distDir, "bundle-manifest.json"),
  `${JSON.stringify(manifest, null, 2)}\n`,
  "utf8",
);

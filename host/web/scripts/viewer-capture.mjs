#!/usr/bin/env node
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import {
  chmodSync,
  existsSync,
  lstatSync,
  mkdirSync,
  readFileSync,
  realpathSync,
  renameSync,
  statSync,
  unlinkSync,
  writeFileSync,
} from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const DEFAULT_WIDTH = 1280;
const DEFAULT_HEIGHT = 720;
const MIN_DIMENSION = 1;
const MAX_DIMENSION = 8192;
const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const STRICT_CSP =
  "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'";

const VALID_MODES = new Set(["3d", "schematic", "split"]);
const VALID_BLOWOUTS = new Set(["assembled", "cutaway", "full_blowout", "pcb_ic_blowout"]);
const VALID_BOARDS = new Set(["terminal", "pad"]);
const VALID_PRESETS = new Set([
  "iso_front",
  "iso_rear",
  "front",
  "rear",
  "left",
  "right",
  "top",
  "bottom",
  "pcb_top",
  "pcb_bottom",
  "pogo_dock",
  "display_ramp",
  "hero",
  "amoled",
  "plinth",
]);
const MODEL_MAP = {
  docked_cad: { asset_id: "docked_pair", variant: "real_cad" },
  docked_components: { asset_id: "docked_pair", variant: "component_granular" },
  terminal_components: { asset_id: "terminal_v3", variant: "component_granular" },
  pad_components: { asset_id: "pad_v1", variant: "component_granular" },
};
const SHEET_ID_REGEX = /^[a-z0-9][a-z0-9_-]{0,63}$/;
const DESIGNATOR_REGEX = /^[A-Z]{1,6}[0-9]{1,5}[A-Z]?$/;
const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".glb": "model/gltf-binary",
  ".png": "image/png",
  ".woff2": "font/woff2",
  ".woff": "font/woff",
};

function getDefaultScreenshotDir() {
  return path.join(os.homedir(), "Library/Caches/owo/hardware/viewer-screenshots");
}

function getDefaultAllowedOutputRoots() {
  const roots = [getDefaultScreenshotDir(), os.tmpdir()];
  if (process.env.OWO_SCREENSHOT_ALLOWED_ROOT) {
    roots.push(process.env.OWO_SCREENSHOT_ALLOWED_ROOT);
  }
  return roots;
}

function assertNotSymlink(targetPath) {
  try {
    if (lstatSync(targetPath).isSymbolicLink()) {
      throw new Error(`Refusing to use symlink at ${targetPath}`);
    }
  } catch (err) {
    if (err && typeof err === "object" && "code" in err && err.code === "ENOENT") {
      return;
    }
    throw err;
  }
}

function expandTilde(inputPath) {
  if (inputPath === "~") return os.homedir();
  if (inputPath.startsWith("~/")) {
    return path.join(os.homedir(), inputPath.slice(2));
  }
  return inputPath;
}

function isPathInsideRoot(candidatePath, rootPath) {
  const rel = path.relative(rootPath, candidatePath);
  return rel !== "" && !rel.startsWith("..") && !path.isAbsolute(rel);
}

/**
 * Validates that `outPath` is a safe `.png` path inside one of `allowedRoots`,
 * with zero NUL bytes, zero `..` traversal segments, and no symlink escapes.
 */
export function validateCaptureOutputPath(outPath, allowedRoots = getDefaultAllowedOutputRoots()) {
  if (typeof outPath !== "string" || outPath.trim().length === 0) {
    throw new Error("Output path must be a non-empty string");
  }
  if (outPath.includes("\0")) {
    throw new Error("Invalid output path: NUL byte is not allowed");
  }
  const segments = outPath.split(/[\\/]+/);
  if (segments.includes("..")) {
    throw new Error(`Path traversal ('..') is not allowed in output path: ${outPath}`);
  }
  if (!outPath.toLowerCase().endsWith(".png")) {
    throw new Error(`Output path must end with .png: ${outPath}`);
  }

  const resolvedOut = path.resolve(expandTilde(outPath));
  const normalizedRoots = allowedRoots.map((r) => {
    const abs = path.resolve(expandTilde(r));
    return existsSync(abs) ? realpathSync(abs) : abs;
  });

  // Resolve nearest existing ancestor to catch symlink escapes outside allowed roots.
  let probe = path.dirname(resolvedOut);
  while (!existsSync(probe)) {
    const parent = path.dirname(probe);
    if (parent === probe) break;
    probe = parent;
  }
  const realProbe = existsSync(probe) ? realpathSync(probe) : probe;
  const effectiveOut = path.join(realProbe, path.relative(probe, resolvedOut));

  const withinAllowed = normalizedRoots.some((root) => isPathInsideRoot(effectiveOut, root));
  if (!withinAllowed) {
    throw new Error(
      `Output path "${resolvedOut}" is outside allowed screenshot directories (${normalizedRoots.join(", ")})`,
    );
  }
  assertNotSymlink(resolvedOut);
  return resolvedOut;
}

function assertPngBytes(buf) {
  if (!Buffer.isBuffer(buf) || buf.length < PNG_MAGIC.length) {
    throw new Error("Invalid PNG buffer: payload too short");
  }
  if (!buf.subarray(0, PNG_MAGIC.length).equals(PNG_MAGIC)) {
    throw new Error("Invalid PNG buffer: missing PNG magic header");
  }
}

/**
 * Atomically writes PNG bytes with 0600 permissions inside a 0700 directory.
 */
export function writeSecurePngFile(outPath, pngBytes, allowedRoots = getDefaultAllowedOutputRoots()) {
  const buf = Buffer.isBuffer(pngBytes) ? pngBytes : Buffer.from(pngBytes);
  assertPngBytes(buf);
  const safePath = validateCaptureOutputPath(outPath, allowedRoots);
  const dir = path.dirname(safePath);

  mkdirSync(dir, { recursive: true, mode: 0o700 });
  chmodSync(dir, 0o700);
  assertNotSymlink(safePath);

  const tmpPath = `${safePath}.${process.pid}.${Date.now()}.tmp`;
  try {
    writeFileSync(tmpPath, buf, { mode: 0o600, flag: "wx" });
    chmodSync(tmpPath, 0o600);
    renameSync(tmpPath, safePath);
  } catch (err) {
    if (existsSync(tmpPath)) {
      try {
        unlinkSync(tmpPath);
      } catch {
        // Ignore cleanup failure after write error.
      }
    }
    throw err;
  }

  const sha256 = createHash("sha256").update(buf).digest("hex");
  return { path: safePath, sha256, bytes: buf.length };
}

function parseFiniteNum(raw, label) {
  const num = Number(raw);
  if (!Number.isFinite(num)) {
    throw new Error(`Invalid numeric flag ${label}: ${String(raw)}`);
  }
  return num;
}

export function parseCaptureCliArgs(argv) {
  const opts = {
    stateJson: null,
    mode: null,
    model: null,
    preset: null,
    azimuth: null,
    elevation: null,
    distance: null,
    blowout: null,
    factor: null,
    cables: null,
    board: null,
    sheet: null,
    highlight: null,
    width: DEFAULT_WIDTH,
    height: DEFAULT_HEIGHT,
    out: null,
    bundleDir: null,
    chrome: null,
    dryRun: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) {
        throw new Error(`Missing value for flag ${arg}`);
      }
      i += 1;
      return argv[i];
    };
    switch (arg) {
      case "--state":
        opts.stateJson = next();
        break;
      case "--mode":
        opts.mode = next().trim().toLowerCase();
        break;
      case "--model":
        opts.model = next().trim().toLowerCase();
        break;
      case "--preset":
        opts.preset = next().trim().toLowerCase();
        break;
      case "--azimuth":
        opts.azimuth = parseFiniteNum(next(), "--azimuth");
        break;
      case "--elevation":
        opts.elevation = parseFiniteNum(next(), "--elevation");
        break;
      case "--distance":
        opts.distance = parseFiniteNum(next(), "--distance");
        break;
      case "--blowout":
        opts.blowout = next().trim().toLowerCase();
        break;
      case "--factor":
        opts.factor = parseFiniteNum(next(), "--factor");
        break;
      case "--cables": {
        const val = next().trim().toLowerCase();
        if (val === "true" || val === "1") opts.cables = true;
        else if (val === "false" || val === "0") opts.cables = false;
        else throw new Error(`Invalid --cables value: ${val}`);
        break;
      }
      case "--board":
        opts.board = next().trim().toLowerCase();
        break;
      case "--sheet":
        opts.sheet = next().trim();
        break;
      case "--highlight":
        opts.highlight = next()
          .split(",")
          .map((s) => s.trim().toUpperCase())
          .filter((s) => s.length > 0);
        break;
      case "--width":
        opts.width = Math.round(parseFiniteNum(next(), "--width"));
        break;
      case "--height":
        opts.height = Math.round(parseFiniteNum(next(), "--height"));
        break;
      case "--out":
        opts.out = next();
        break;
      case "--bundle-dir":
        opts.bundleDir = next();
        break;
      case "--chrome":
        opts.chrome = next();
        break;
      case "--dry-run":
        opts.dryRun = true;
        break;
      default:
        throw new Error(`Unknown CLI flag: ${arg}`);
    }
  }

  if (
    !Number.isInteger(opts.width) ||
    opts.width < MIN_DIMENSION ||
    opts.width > MAX_DIMENSION ||
    !Number.isInteger(opts.height) ||
    opts.height < MIN_DIMENSION ||
    opts.height > MAX_DIMENSION
  ) {
    throw new Error(`Dimensions must be integers in [${MIN_DIMENSION}, ${MAX_DIMENSION}]`);
  }

  return opts;
}

export function buildStateFromCliFlags(opts) {
  let base = {
    schema_version: 1,
    revision: 1,
    applied_revision: 0,
    mode: "3d",
    model: { asset_id: "docked_pair", variant: "real_cad" },
    camera: { preset: "iso_front" },
    blowout: { mode: "assembled", factor: 0.0, show_cables: false },
    selection: { selected: [], isolated: [], hidden: [], xray: [] },
    schematic: {
      board: "terminal",
      sheet: "sheet-1-power-usb-hub",
      zoom: 1.0,
      pan: { x: 0, y: 0 },
      highlight_designators: [],
    },
  };

  if (opts.stateJson) {
    const rawText = opts.stateJson.startsWith("@")
      ? readFileSync(expandTilde(opts.stateJson.slice(1)), "utf8")
      : opts.stateJson;
    const parsed = JSON.parse(rawText);
    if (!parsed || typeof parsed !== "object" || parsed.schema_version !== 1) {
      throw new Error("Provided --state JSON must be a valid ViewerStateV1 object");
    }
    base = { ...base, ...parsed };
  }

  if (opts.mode !== null) {
    if (!VALID_MODES.has(opts.mode)) {
      throw new Error(`Invalid --mode: ${opts.mode}`);
    }
    base.mode = opts.mode;
  }

  if (opts.model !== null) {
    const mapped = MODEL_MAP[opts.model];
    if (!mapped) {
      throw new Error(`Invalid --model: ${opts.model}`);
    }
    base.model = mapped;
  }

  if (opts.azimuth !== null || opts.elevation !== null || opts.distance !== null) {
    const azimuth = opts.azimuth ?? 35;
    const elevation = opts.elevation ?? 24;
    const distance = opts.distance ?? 240;
    if (azimuth < -360 || azimuth > 360) {
      throw new Error(`--azimuth must be in [-360, 360], got ${azimuth}`);
    }
    if (elevation < -89.9 || elevation > 89.9) {
      throw new Error(`--elevation must be in [-89.9, 89.9], got ${elevation}`);
    }
    if (distance < 10 || distance > 2000) {
      throw new Error(`--distance must be in [10, 2000], got ${distance}`);
    }
    base.camera = {
      azimuth_deg: azimuth,
      elevation_deg: elevation,
      distance_mm: distance,
      target: [0, 12, 22],
    };
  } else if (opts.preset !== null) {
    if (!VALID_PRESETS.has(opts.preset)) {
      throw new Error(`Invalid --preset: ${opts.preset}`);
    }
    if (opts.preset === "plinth") {
      base.camera = { position: [-155.0, -12.0, 10.0], target: [0.0, 0.0, 5.6], fov: 30.0 };
    } else {
      const normalized =
        opts.preset === "hero" ? "iso_front" : opts.preset === "amoled" ? "display_ramp" : opts.preset;
      base.camera = { preset: normalized };
    }
  }

  if (opts.blowout !== null || opts.factor !== null || opts.cables !== null) {
    const mode = opts.blowout ?? base.blowout.mode;
    if (!VALID_BLOWOUTS.has(mode)) {
      throw new Error(`Invalid --blowout: ${mode}`);
    }
    const factor =
      opts.factor !== null
        ? Math.min(1, Math.max(0, opts.factor))
        : mode === "assembled"
          ? 0.0
          : base.blowout.factor === 0
            ? 1.0
            : base.blowout.factor;
    base.blowout = {
      mode,
      factor,
      show_cables: opts.cables ?? base.blowout.show_cables,
    };
  }

  if (opts.board !== null) {
    if (!VALID_BOARDS.has(opts.board)) {
      throw new Error(`Invalid --board: ${opts.board}`);
    }
    base.schematic = {
      ...base.schematic,
      board: opts.board,
      sheet: opts.sheet ?? (opts.board === "pad" ? "sheet-1-power-usb-pogo" : "sheet-1-power-usb-hub"),
    };
  }

  if (opts.sheet !== null) {
    if (!SHEET_ID_REGEX.test(opts.sheet)) {
      throw new Error(`Invalid --sheet: ${opts.sheet}`);
    }
    base.schematic = { ...base.schematic, sheet: opts.sheet };
  }

  if (opts.highlight !== null) {
    const deduped = [];
    const seen = new Set();
    for (const des of opts.highlight) {
      if (!DESIGNATOR_REGEX.test(des)) {
        throw new Error(`Invalid designator in --highlight: ${des}`);
      }
      if (!seen.has(des)) {
        seen.add(des);
        deduped.push(des);
      }
    }
    if (deduped.length > 128) {
      throw new Error(`--highlight supports at most 128 unique designators, got ${deduped.length}`);
    }
    base.schematic = { ...base.schematic, highlight_designators: deduped };
  }

  return base;
}

function detectChromiumBinary(explicitPath = null) {
  const candidates = [
    explicitPath,
    process.env.OWO_CHROME_BIN,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
  ].filter(Boolean);

  for (const candidate of candidates) {
    if (existsSync(candidate) && statSync(candidate).isFile()) {
      return candidate;
    }
  }
  return null;
}

function startLoopbackStaticServer(bundleDir) {
  const absRoot = realpathSync(bundleDir);
  const server = http.createServer((req, res) => {
    if (req.method !== "GET" && req.method !== "HEAD") {
      res.writeHead(405);
      res.end("Method Not Allowed");
      return;
    }
    const reqUrl = new URL(req.url ?? "/", "http://127.0.0.1");
    let pathname;
    try {
      pathname = decodeURIComponent(reqUrl.pathname);
    } catch {
      res.writeHead(400);
      res.end("Bad Request");
      return;
    }
    if (pathname === "/" || pathname === "/viewer" || pathname === "/terminal" || pathname === "/pad") {
      pathname = "/index.html";
    }
    const rel = pathname.replace(/^\/+/, "");
    if (rel.includes("..") || rel.includes("\0")) {
      res.writeHead(400);
      res.end("Bad Request");
      return;
    }
    const target = path.resolve(absRoot, rel);
    if (!target.startsWith(`${absRoot}${path.sep}`) && target !== absRoot) {
      res.writeHead(403);
      res.end("Forbidden");
      return;
    }
    if (!existsSync(target) || !statSync(target).isFile()) {
      res.writeHead(404);
      res.end("Not Found");
      return;
    }
    const realTarget = realpathSync(target);
    if (!realTarget.startsWith(`${absRoot}${path.sep}`) && realTarget !== absRoot) {
      res.writeHead(403);
      res.end("Forbidden");
      return;
    }
    const ext = path.extname(realTarget).toLowerCase();
    res.writeHead(200, {
      "Content-Type": MIME_TYPES[ext] ?? "application/octet-stream",
      "Content-Security-Policy": STRICT_CSP,
      "Cache-Control": "no-store",
    });
    if (req.method === "HEAD") {
      res.end();
      return;
    }
    res.end(readFileSync(realTarget));
  });

  return new Promise((resolvePromise, rejectPromise) => {
    server.once("error", rejectPromise);
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      if (!addr || typeof addr === "string") {
        rejectPromise(new Error("Failed to bind ephemeral loopback port"));
        return;
      }
      resolvePromise({
        url: `http://127.0.0.1:${addr.port}/index.html#viewer`,
        close: () => new Promise((done) => server.close(() => done())),
      });
    });
  });
}

/**
 * Drives headless Chrome/Chromium strictly over stdio `--remote-debugging-pipe`
 * (zero WebSockets, zero external network access) to apply `ViewerStateV1` and capture PNG.
 */
async function captureViaChromePipe({ chromeBin, bundleDir, state, width, height, timeoutMs = 20_000 }) {
  const staticSrv = await startLoopbackStaticServer(bundleDir);
  let child = null;
  let cdpWrite = null;
  let cdpRead = null;
  const pending = new Map();
  const eventWaiters = new Map();
  let stderrTail = "";

  const rejectAllPending = (err) => {
    for (const [, entry] of pending) {
      entry.reject(err);
    }
    pending.clear();
    for (const [, waiters] of eventWaiters) {
      for (const w of waiters) {
        w.reject(err);
      }
    }
    eventWaiters.clear();
  };

  try {
    child = spawn(
      chromeBin,
      [
        "--headless=new",
        "--remote-debugging-pipe",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-networking",
        "--disable-component-update",
        "--disable-sync",
        "--use-gl=angle",
        "--use-angle=swiftshader-webgl",
        "--enable-webgl",
        "--ignore-gpu-blocklist",
        `--window-size=${width},${height}`,
        "about:blank",
      ],
      {
        stdio: ["ignore", "pipe", "pipe", "pipe", "pipe"],
      },
    );

    child.stdout?.resume();
    child.stderr?.on("data", (chunk) => {
      stderrTail = `${stderrTail}${chunk.toString("utf8")}`.slice(-2048);
    });

    cdpWrite = child.stdio[3];
    cdpRead = child.stdio[4];
    let nextId = 1;
    let readBuf = Buffer.alloc(0);

    child.on("error", (err) => rejectAllPending(err));
    child.on("exit", (code, signal) => {
      rejectAllPending(
        new Error(`Chrome exited unexpectedly (code=${String(code)}, signal=${String(signal)}): ${stderrTail.trim()}`),
      );
    });
    cdpWrite.on("error", (err) => rejectAllPending(err));
    cdpRead.on("error", (err) => rejectAllPending(err));
    cdpRead.on("close", () => {
      rejectAllPending(new Error("Chrome CDP pipe closed unexpectedly"));
    });

    cdpRead.on("data", (chunk) => {
      readBuf = Buffer.concat([readBuf, chunk]);
      let nulIdx = readBuf.indexOf(0);
      while (nulIdx >= 0) {
        const msgStr = readBuf.subarray(0, nulIdx).toString("utf8");
        readBuf = readBuf.subarray(nulIdx + 1);
        if (msgStr.length > 0) {
          let msg;
          try {
            msg = JSON.parse(msgStr);
          } catch (err) {
            rejectAllPending(new Error(`Malformed CDP JSON message: ${err instanceof Error ? err.message : String(err)}`));
            return;
          }
          if (msg.id && pending.has(msg.id)) {
            const entry = pending.get(msg.id);
            pending.delete(msg.id);
            if (msg.error) {
              entry.reject(new Error(`CDP error (${msg.error.code}): ${msg.error.message}`));
            } else {
              entry.resolve(msg.result);
            }
          } else if (typeof msg.method === "string") {
            const waiters = eventWaiters.get(msg.method);
            if (waiters && waiters.length > 0) {
              eventWaiters.delete(msg.method);
              for (const w of waiters) {
                w.resolve(msg.params);
              }
            }
          }
        }
        nulIdx = readBuf.indexOf(0);
      }
    });

    const waitForCdpEvent = (method) =>
      new Promise((resolvePromise, rejectPromise) => {
        const timer = setTimeout(() => {
          rejectPromise(new Error(`Timed out waiting for CDP event: ${method}`));
        }, timeoutMs);
        const list = eventWaiters.get(method) ?? [];
        list.push({
          resolve: (val) => {
            clearTimeout(timer);
            resolvePromise(val);
          },
          reject: (err) => {
            clearTimeout(timer);
            rejectPromise(err);
          },
        });
        eventWaiters.set(method, list);
      });

    const sendCdp = (method, params = {}, sessionId = undefined) =>
      new Promise((resolvePromise, rejectPromise) => {
        const id = nextId++;
        const timer = setTimeout(() => {
          pending.delete(id);
          rejectPromise(new Error(`CDP call timed out: ${method}`));
        }, timeoutMs);
        pending.set(id, {
          resolve: (val) => {
            clearTimeout(timer);
            resolvePromise(val);
          },
          reject: (err) => {
            clearTimeout(timer);
            rejectPromise(err);
          },
        });
        const payload = sessionId ? { id, method, params, sessionId } : { id, method, params };
        cdpWrite.write(`${JSON.stringify(payload)}\0`);
      });

    const { targetInfos } = await sendCdp("Target.getTargets");
    let pageTarget = targetInfos.find((t) => t.type === "page");
    if (!pageTarget) {
      const created = await sendCdp("Target.createTarget", { url: "about:blank" });
      pageTarget = { targetId: created.targetId };
    }
    const { sessionId } = await sendCdp("Target.attachToTarget", {
      targetId: pageTarget.targetId,
      flatten: true,
    });

    await sendCdp("Page.enable", {}, sessionId);
    await sendCdp("Runtime.enable", {}, sessionId);
    await sendCdp(
      "Emulation.setDeviceMetricsOverride",
      { width, height, deviceScaleFactor: 1, mobile: false },
      sessionId,
    );
    const loadDone = waitForCdpEvent("Page.loadEventFired");
    await sendCdp("Page.navigate", { url: staticSrv.url }, sessionId);
    await loadDone;

    const evalScript = `
      (async () => {
        const deadline = Date.now() + 12000;
        while (!window.__OWO_VIEWER__) {
          if (Date.now() > deadline) throw new Error("Timed out waiting for window.__OWO_VIEWER__");
          await new Promise((r) => setTimeout(r, 50));
        }
        await window.__OWO_VIEWER__.waitForIdle();
        const applied = await window.__OWO_VIEWER__.applyState(${JSON.stringify(state)});
        await window.__OWO_VIEWER__.waitForIdle();
        const dataUrl = await window.__OWO_VIEWER__.capturePngDataUrl({
          width: ${width},
          height: ${height},
          hideHud: true,
        });
        return JSON.stringify({ dataUrl, revision: applied.applied_revision });
      })()
    `;

    const evalRes = await sendCdp(
      "Runtime.evaluate",
      { expression: evalScript, awaitPromise: true, returnByValue: true },
      sessionId,
    );
    if (evalRes.exceptionDetails) {
      throw new Error(
        `Viewer capture script error: ${evalRes.exceptionDetails.exception?.description ?? evalRes.exceptionDetails.text}`,
      );
    }

    const parsed = JSON.parse(String(evalRes.result?.value ?? "{}"));
    const prefix = "data:image/png;base64,";
    if (typeof parsed.dataUrl !== "string" || !parsed.dataUrl.startsWith(prefix)) {
      throw new Error("Viewer did not return a valid PNG data URL");
    }
    const pngBytes = Buffer.from(parsed.dataUrl.slice(prefix.length), "base64");
    assertPngBytes(pngBytes);
    return {
      pngBytes,
      width,
      height,
      revision: typeof parsed.revision === "number" ? parsed.revision : state.revision,
    };
  } finally {
    rejectAllPending(new Error("Chrome CDP session closed"));
    cdpWrite?.destroy();
    cdpRead?.destroy();
    try {
      child?.kill("SIGKILL");
    } catch {
      // Child may already have exited.
    }
    await staticSrv.close();
  }
}

export async function runViewerCapture(argv, deps = {}) {
  const opts = parseCaptureCliArgs(argv);
  const state = buildStateFromCliFlags(opts);
  const allowedRoots = deps.allowedOutputRoots ?? getDefaultAllowedOutputRoots();
  const webRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
  const bundleDir = path.resolve(opts.bundleDir ?? path.join(webRoot, "dist-owo-ui-hardware"));
  const defaultOutPath = path.join(
    getDefaultScreenshotDir(),
    `viewer-${Date.now()}-r${state.revision}.png`,
  );
  const safeOutPath = validateCaptureOutputPath(opts.out ?? defaultOutPath, allowedRoots);

  if (opts.dryRun) {
    const emptyDigest = createHash("sha256").update(Buffer.alloc(0)).digest("hex");
    return {
      path: safeOutPath,
      width: opts.width,
      height: opts.height,
      revision: state.revision,
      sha256: emptyDigest,
      dry_run: true,
      state,
    };
  }

  let captured;
  if (typeof deps.captureFn === "function") {
    captured = await deps.captureFn({
      bundleDir,
      state,
      width: opts.width,
      height: opts.height,
    });
  } else {
    if (!existsSync(path.join(bundleDir, "index.html"))) {
      throw new Error(
        `Built hardware UI bundle missing at ${bundleDir}. Run "npm run build:hardware-ui" first.`,
      );
    }
    const chromeBin = detectChromiumBinary(opts.chrome);
    if (!chromeBin) {
      throw new Error(
        "No local Chrome/Chromium binary found. Pass --chrome <path> or set OWO_CHROME_BIN.",
      );
    }
    captured = await captureViaChromePipe({
      chromeBin,
      bundleDir,
      state,
      width: opts.width,
      height: opts.height,
    });
  }

  const written = writeSecurePngFile(safeOutPath, captured.pngBytes, allowedRoots);
  return {
    path: written.path,
    width: captured.width,
    height: captured.height,
    revision: captured.revision,
    sha256: written.sha256,
  };
}

const isDirectEntry =
  process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));

if (isDirectEntry) {
  runViewerCapture(process.argv.slice(2))
    .then((result) => {
      process.stdout.write(`${JSON.stringify(result)}\n`);
    })
    .catch((err) => {
      process.stderr.write(`viewer-capture error: ${err instanceof Error ? err.message : String(err)}\n`);
      process.exitCode = 1;
    });
}

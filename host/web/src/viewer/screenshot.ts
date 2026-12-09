import type { ViewerMode } from "./scene-3d.js";

export const SCREENSHOT_DEFAULT_WIDTH = 1280;
export const SCREENSHOT_DEFAULT_HEIGHT = 720;
export const SCREENSHOT_MIN_DIMENSION = 1;
export const SCREENSHOT_MAX_DIMENSION = 8192;

const PNG_DATA_URL_PREFIX = "data:image/png;base64,";
const PNG_MAGIC_BYTES = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a] as const;

export interface ViewerScreenshotOptions {
  readonly width?: number;
  readonly height?: number;
  readonly hideHud?: boolean;
  readonly doc?: Document;
  readonly compositeSplitImages?: (
    leftPngDataUrl: string,
    rightPngDataUrl: string,
    width: number,
    height: number,
  ) => Promise<string>;
}

export interface ViewerScreenshotCapture {
  readonly dataUrl: string;
  readonly width: number;
  readonly height: number;
  readonly mode: ViewerMode;
}

export interface ViewerScreenshotTarget {
  getMode(): ViewerMode;
  setHudHidden(hidden: boolean): void;
  capture3dPngDataUrl(options?: { readonly width?: number; readonly height?: number }): string;
  exportSchematicPngDataUrl(options?: {
    readonly width?: number;
    readonly height?: number;
    readonly rasterize?: (svgMarkup: string, width: number, height: number) => Promise<string>;
  }): Promise<string>;
}

function resolveDimension(value: number | undefined, fallback: number, label: string): number {
  if (value === undefined) {
    return fallback;
  }
  if (
    typeof value !== "number" ||
    !Number.isFinite(value) ||
    !Number.isInteger(value) ||
    value < SCREENSHOT_MIN_DIMENSION ||
    value > SCREENSHOT_MAX_DIMENSION
  ) {
    throw new RangeError(
      `${label} must be an integer in [${SCREENSHOT_MIN_DIMENSION}, ${SCREENSHOT_MAX_DIMENSION}]`,
    );
  }
  return value;
}

function decodeBase64(base64: string): Uint8Array {
  if (typeof globalThis.atob !== "function") {
    throw new Error("Base64 decoding (atob) is unavailable in this environment");
  }
  const binary = globalThis.atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

/** Validates a `data:image/png;base64,...` URL and verifies its 8-byte PNG magic header. */
export function parsePngDataUrl(dataUrl: string): Uint8Array {
  if (typeof dataUrl !== "string" || !dataUrl.startsWith(PNG_DATA_URL_PREFIX)) {
    throw new Error("Expected a data:image/png;base64,... PNG data URL");
  }
  const base64 = dataUrl.slice(PNG_DATA_URL_PREFIX.length);
  if (base64.length === 0) {
    throw new Error("PNG data URL payload is empty");
  }
  const bytes = decodeBase64(base64);
  if (bytes.length < PNG_MAGIC_BYTES.length) {
    throw new Error("Decoded PNG payload is too short to contain a valid PNG magic header");
  }
  for (let i = 0; i < PNG_MAGIC_BYTES.length; i += 1) {
    if (bytes[i] !== PNG_MAGIC_BYTES[i]) {
      throw new Error("Decoded payload does not match the PNG magic header");
    }
  }
  return bytes;
}

function encodeUtf8ToBase64(input: string): string {
  const bytes = new TextEncoder().encode(input);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]!);
  }
  return globalThis.btoa(binary);
}

/**
 * Rasterizes an SVG string to a PNG data URL using a `data:image/svg+xml;base64,...` URI
 * (compliant with strict CSP `img-src 'self' data:` without needing `blob:` URLs).
 */
export async function rasterizeSvgDataUrlToPng(
  svgMarkup: string,
  width: number,
  height: number,
  doc?: Document,
): Promise<string> {
  const targetDoc = doc ?? (typeof document !== "undefined" ? document : undefined);
  if (!targetDoc || typeof globalThis.Image !== "function" || typeof globalThis.btoa !== "function") {
    throw new Error("SVG-to-PNG rasterization requires a browser canvas/Image environment");
  }
  const canvas = targetDoc.createElement("canvas") as HTMLCanvasElement;
  if (typeof canvas.getContext !== "function") {
    throw new Error("SVG-to-PNG rasterization requires HTMLCanvasElement 2D context");
  }
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    throw new Error("Unable to acquire 2D canvas context for schematic PNG export");
  }

  const svgDataUrl = `data:image/svg+xml;base64,${encodeUtf8ToBase64(svgMarkup)}`;
  const img = await decodeImageElement(svgDataUrl);
  ctx.fillStyle = "#121417";
  ctx.fillRect(0, 0, width, height);
  ctx.drawImage(img, 0, 0, width, height);
  return canvas.toDataURL("image/png");
}

async function decodeImageElement(dataUrl: string): Promise<HTMLImageElement> {
  if (typeof globalThis.Image !== "function") {
    throw new Error("Split-view PNG compositing requires a browser Image environment");
  }
  const img = new Image();
  await new Promise<void>((resolve, reject) => {
    img.onload = () => resolve();
    img.onerror = () => reject(new Error("Failed to decode PNG frame for split-view composite"));
    img.src = dataUrl;
  });
  return img;
}

async function compositeSideBySideBrowser(
  leftPngDataUrl: string,
  rightPngDataUrl: string,
  width: number,
  height: number,
  doc?: Document,
): Promise<string> {
  const targetDoc = doc ?? (typeof document !== "undefined" ? document : undefined);
  if (!targetDoc) {
    throw new Error("Split-view PNG compositing requires a DOM Document");
  }
  const canvas = targetDoc.createElement("canvas") as HTMLCanvasElement;
  if (typeof canvas.getContext !== "function") {
    throw new Error("Split-view PNG compositing requires HTMLCanvasElement 2D context");
  }
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) {
    throw new Error("Unable to acquire 2D canvas context for split-view composite");
  }

  const [leftImg, rightImg] = await Promise.all([
    decodeImageElement(leftPngDataUrl),
    decodeImageElement(rightPngDataUrl),
  ]);

  const leftWidth = Math.floor(width / 2);
  const rightWidth = width - leftWidth;

  ctx.fillStyle = "#0e1014";
  ctx.fillRect(0, 0, width, height);
  ctx.drawImage(leftImg, 0, 0, leftWidth, height);
  ctx.drawImage(rightImg, leftWidth, 0, rightWidth, height);

  ctx.fillStyle = "#2b303b";
  ctx.fillRect(Math.max(0, leftWidth - 1), 0, 2, height);

  return canvas.toDataURL("image/png");
}

/**
 * Captures a deterministic PNG screenshot of the active Hardware Viewer mode:
 * - `3d`: WebGL canvas frame
 * - `schematic`: SVG-to-Canvas rasterized schematic PNG
 * - `split`: side-by-side 3D + Schematic composite PNG
 */
export async function captureViewerScreenshot(
  target: ViewerScreenshotTarget,
  options: ViewerScreenshotOptions = {},
): Promise<ViewerScreenshotCapture> {
  const width = resolveDimension(options.width, SCREENSHOT_DEFAULT_WIDTH, "width");
  const height = resolveDimension(options.height, SCREENSHOT_DEFAULT_HEIGHT, "height");
  const hideHud = options.hideHud ?? true;
  const mode = target.getMode();

  if (hideHud) {
    target.setHudHidden(true);
  }
  try {
    const canRasterizeInBrowser =
      typeof globalThis.Image === "function" &&
      typeof globalThis.btoa === "function" &&
      typeof (options.doc ?? (typeof document !== "undefined" ? document : undefined)) !== "undefined";
    const schematicRasterizer = canRasterizeInBrowser
      ? (svgMarkup: string, w: number, h: number) =>
          rasterizeSvgDataUrlToPng(svgMarkup, w, h, options.doc)
      : undefined;

    let dataUrl: string;
    if (mode === "3d") {
      dataUrl = target.capture3dPngDataUrl({ width, height });
    } else if (mode === "schematic") {
      dataUrl = await target.exportSchematicPngDataUrl({
        width,
        height,
        ...(schematicRasterizer ? { rasterize: schematicRasterizer } : {}),
      });
    } else {
      const leftWidth = Math.max(1, Math.floor(width / 2));
      const rightWidth = Math.max(1, width - leftWidth);
      const leftDataUrl = target.capture3dPngDataUrl({ width: leftWidth, height });
      const rightDataUrl = await target.exportSchematicPngDataUrl({
        width: rightWidth,
        height,
        ...(schematicRasterizer ? { rasterize: schematicRasterizer } : {}),
      });
      const compositeFn =
        options.compositeSplitImages ??
        ((left, right, w, h) => compositeSideBySideBrowser(left, right, w, h, options.doc));
      dataUrl = await compositeFn(leftDataUrl, rightDataUrl, width, height);
    }

    parsePngDataUrl(dataUrl);
    return { dataUrl, width, height, mode };
  } finally {
    if (hideHud) {
      target.setHudHidden(false);
    }
  }
}

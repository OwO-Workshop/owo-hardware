import path from "node:path";
import { defineConfig, type Plugin } from "vite";
import { stageViewerAssets } from "./scripts/stage-viewer-assets.mjs";

const webRootDirectory = path.resolve(import.meta.dirname);
const repoRootDirectory = path.resolve(webRootDirectory, "../..");

function stageViewerAssetsForWebDist(): Plugin {
  return {
    name: "owo-stage-viewer-assets",
    apply: "build",
    closeBundle(): void {
      stageViewerAssets(repoRootDirectory, path.join(webRootDirectory, "dist", "assets", "viewer"));
    },
  };
}

/**
 * Strips the production CSP <meta> only during local `vite dev` so Vite's HMR WebSocket
 * and dev CSS injection work; source index.html and production dist/index.html keep the strict CSP intact.
 */
function stripCspInDevServe(): Plugin {
  return {
    name: "owo-strip-csp-in-dev-serve",
    apply: "serve",
    transformIndexHtml(html: string): string {
      return html.replace(/<meta\s+http-equiv="Content-Security-Policy"[\s\S]*?\/>\s*/i, "");
    },
  };
}

export default defineConfig({
  base: "./",
  plugins: [stripCspInDevServe(), stageViewerAssetsForWebDist()],
  server: {
    fs: {
      allow: [
        path.resolve(webRootDirectory, ".."),
        path.resolve(webRootDirectory, "../../.owo-spec"),
      ],
    },
  },
  resolve: {
    alias: {
      "@owo-workshop/protocol": path.resolve(webRootDirectory, "../protocol/src/index.ts"),
    },
  },
  build: {
    outDir: "dist",
    emptyOutDir: true,
    sourcemap: true,
    target: "es2022",
    modulePreload: { polyfill: false },
    chunkSizeWarningLimit: 700,
    rollupOptions: {
      output: {
        manualChunks(id: string): string | undefined {
          if (id.includes("node_modules/three")) {
            return "vendor-three";
          }
          if (id.includes("node_modules/esptool-js")) {
            return "vendor-esptool";
          }
          return undefined;
        },
      },
    },
  },
});

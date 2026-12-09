import path from "node:path";
import { defineConfig } from "vite";

const webRootDirectory = path.resolve(import.meta.dirname);

export default defineConfig({
  base: "./",
  publicDir: false,
  resolve: {
    alias: {
      "@owo-workshop/protocol": path.resolve(webRootDirectory, "../protocol/src/index.ts"),
    },
  },
  build: {
    outDir: "dist-owo-ui-hardware",
    emptyOutDir: true,
    sourcemap: false,
    target: "es2022",
    cssCodeSplit: false,
    modulePreload: { polyfill: false },
    chunkSizeWarningLimit: 700,
    rollupOptions: {
      input: path.resolve(webRootDirectory, "hardware-ui.html"),
      output: {
        entryFileNames: "assets/hardware-ui.js",
        chunkFileNames: "assets/[name].js",
        assetFileNames: "assets/[name][extname]",
        manualChunks(id: string): string | undefined {
          if (id.includes("node_modules/three")) {
            return "vendor-three";
          }
          return undefined;
        },
      },
    },
  },
});

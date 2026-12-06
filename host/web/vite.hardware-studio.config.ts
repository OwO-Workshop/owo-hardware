import path from "node:path";
import { defineConfig } from "vite";

const webRootDirectory = path.resolve(import.meta.dirname);

export default defineConfig({
  base: "./",
  publicDir: false,
  resolve: {
    alias: {
      "@owo-terminal/protocol": path.resolve(webRootDirectory, "../protocol/src/index.ts"),
    },
  },
  build: {
    outDir: "dist-hardware-studio",
    emptyOutDir: true,
    sourcemap: false,
    target: "es2022",
    cssCodeSplit: false,
    modulePreload: { polyfill: false },
    rollupOptions: {
      input: path.resolve(webRootDirectory, "hardware-studio.html"),
      output: {
        entryFileNames: "assets/hardware-studio.js",
        chunkFileNames: "assets/[name].js",
        assetFileNames: "assets/[name][extname]",
      },
    },
  },
});

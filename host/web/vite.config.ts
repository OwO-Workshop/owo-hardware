import path from "node:path";
import { defineConfig } from "vite";

const webRootDirectory = path.resolve(import.meta.dirname);

export default defineConfig({
  base: "./",
  resolve: {
    alias: {
      "@owo-terminal/protocol": path.resolve(webRootDirectory, "../protocol/src/index.ts"),
    },
  },
  build: {
    outDir: "dist",
    emptyOutDir: true,
    sourcemap: true,
    target: "es2022",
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

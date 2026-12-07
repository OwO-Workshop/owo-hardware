import path from "node:path";
import { defineConfig } from "vitest/config";

const hostRootDirectory = path.resolve(import.meta.dirname);

export default defineConfig({
  resolve: {
    alias: {
      "@owo-workshop/protocol": path.join(hostRootDirectory, "protocol/src/index.ts"),
    },
  },
  test: {
    include: [
      "protocol/tests/**/*.test.ts",
      "mcp/tests/**/*.test.ts",
      "web/tests/**/*.test.ts",
    ],
    environment: "node",
    clearMocks: true,
    restoreMocks: true,
  },
});

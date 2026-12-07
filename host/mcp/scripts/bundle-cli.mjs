import { chmod } from "node:fs/promises";
import path from "node:path";
import { build } from "esbuild";

const mcpRoot = path.resolve(import.meta.dirname, "..");
const outfile = path.join(mcpRoot, "dist", "cli.js");

await build({
  entryPoints: [path.join(mcpRoot, "src", "cli.ts")],
  outfile,
  bundle: true,
  platform: "node",
  target: "node20",
  format: "esm",
  external: ["serialport"],
  alias: {
    "@owo-workshop/protocol": path.resolve(mcpRoot, "../protocol/src/index.ts"),
  },
});

await chmod(outfile, 0o755);

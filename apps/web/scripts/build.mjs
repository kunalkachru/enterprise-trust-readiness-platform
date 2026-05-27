import path from "node:path";
import { fileURLToPath } from "node:url";

import { buildWebBundle } from "./build-static.mjs";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

await buildWebBundle({
  projectRoot,
  outputRoot: path.join(projectRoot, "dist"),
});

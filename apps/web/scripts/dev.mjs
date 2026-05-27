import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { buildWebBundle } from "./build-static.mjs";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const devRoot = path.join(projectRoot, ".dev");
const port = Number.parseInt(process.env.PORT ?? "4173", 10);
const host = "127.0.0.1";

await buildWebBundle({
  projectRoot,
  outputRoot: devRoot,
});

createStaticServer(devRoot, port, host);

function createStaticServer(root, listenPort, listenHost) {
  const server = createServer(async (request, response) => {
    try {
      const url = new URL(request.url ?? "/", `http://${request.headers.host ?? "localhost"}`);
      const relativePath = url.pathname === "/" ? "index.html" : url.pathname.slice(1);
      const resolvedPath = path.join(root, relativePath);
      const file = await readFile(resolvedPath);

      response.writeHead(200, { "Content-Type": contentTypeFor(resolvedPath) });
      response.end(file);
    } catch {
      response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      response.end("Not found");
    }
  });

  server.listen(listenPort, listenHost, () => {
    process.stdout.write(`Serving apps/web at http://${listenHost}:${listenPort}\n`);
  });
}

function contentTypeFor(filePath) {
  if (filePath.endsWith(".html")) {
    return "text/html; charset=utf-8";
  }
  if (filePath.endsWith(".css")) {
    return "text/css; charset=utf-8";
  }
  if (filePath.endsWith(".js")) {
    return "text/javascript; charset=utf-8";
  }
  if (filePath.endsWith(".json")) {
    return "application/json; charset=utf-8";
  }
  return "text/plain; charset=utf-8";
}

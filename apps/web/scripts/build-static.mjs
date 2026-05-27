import { cp, mkdir, readdir, readFile, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { stripTypeScriptTypes } from "node:module";

const IGNORED_DIRECTORIES = new Set([".dev", "dist", "node_modules", "scripts"]);

export async function buildWebBundle({ projectRoot, outputRoot }) {
  await rm(outputRoot, { recursive: true, force: true });
  await mkdir(outputRoot, { recursive: true });
  await copyEntry(projectRoot, outputRoot);
}

async function copyEntry(sourceRoot, targetRoot) {
  const entries = await readdir(sourceRoot, { withFileTypes: true });

  for (const entry of entries) {
    if (entry.isDirectory() && IGNORED_DIRECTORIES.has(entry.name)) {
      continue;
    }

    const sourcePath = path.join(sourceRoot, entry.name);
    const targetPath = path.join(targetRoot, entry.name);

    if (entry.isDirectory()) {
      await mkdir(targetPath, { recursive: true });
      await copyEntry(sourcePath, targetPath);
      continue;
    }

    if (entry.name.endsWith(".test.ts")) {
      continue;
    }

    if (entry.name.endsWith(".ts")) {
      const source = await readFile(sourcePath, "utf8");
      const transformed = stripTypeScriptTypes(rewriteTypeScriptImports(source), {
        mode: "transform",
        sourceUrl: sourcePath,
      });

      await writeFile(targetPath.replace(/\.ts$/u, ".js"), transformed, "utf8");
      continue;
    }

    await cp(sourcePath, targetPath);
  }
}

function rewriteTypeScriptImports(source) {
  return source
    .replace(/(from\s+["']\.[^"']+)\.ts(["'])/gu, "$1.js$2")
    .replace(/(import\(\s*["']\.[^"']+)\.ts(["']\s*\))/gu, "$1.js$2");
}

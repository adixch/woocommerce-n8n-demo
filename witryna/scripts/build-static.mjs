// Builds a plain-HTML snapshot of the storefront into out/, for hosting without a server.
// Usage: SITE_URL=https://example.com/shop node scripts/build-static.mjs
import { spawnSync } from "node:child_process";
import { mkdir, readdir, rename, rm, writeFile } from "node:fs/promises";
import { join, relative, sep } from "node:path";
import nextEnv from "@next/env";

nextEnv.loadEnvConfig(process.cwd()); // the same .env files that `next build` reads
const WOO_URL = process.env.WOO_URL ?? "http://127.0.0.1:8088";

// The snapshot cannot load pictures from the shop, so they are copied next to the pages.
const response = await fetch(`${WOO_URL}/wp-json/wc/store/v1/products?per_page=100`);
if (!response.ok) throw new Error(`WooCommerce Store API answered ${response.status} at ${WOO_URL}`);
await rm("public/media", { recursive: true, force: true });
await mkdir("public/media", { recursive: true });
for (const { src } of (await response.json()).flatMap((product) => product.images)) {
  const image = await fetch(src);
  if (!image.ok) throw new Error(`${src} answered ${image.status}`);
  await writeFile(`public/media/${new URL(src).pathname.split("/").pop()}`, Buffer.from(await image.arrayBuffer()));
}

// `next build` reuses shop answers saved by earlier builds for up to an hour; a snapshot gets fresh ones.
await rm(".next/cache/fetch-cache", { recursive: true, force: true });
const { status } = spawnSync(process.execPath, ["node_modules/next/dist/bin/next", "build"], {
  stdio: "inherit",
  env: { ...process.env, STATIC_EXPORT: "1" },
});
if (status !== 0) process.exit(status ?? 1);

// Next.js 16.5 on Windows writes the prefetch files of nested routes into folders (__next.a\c.txt),
// while the browser asks for __next.a.b.c.txt. Flatten them; other systems produce no such folders.
for (const entry of await readdir("out", { recursive: true, withFileTypes: true })) {
  if (!entry.isDirectory() || !entry.name.startsWith("__next.")) continue;
  const folder = join(entry.parentPath, entry.name);
  for (const file of await readdir(folder, { recursive: true, withFileTypes: true })) {
    if (!file.isFile()) continue;
    const path = join(file.parentPath, file.name);
    await rename(path, join(entry.parentPath, relative(entry.parentPath, path).split(sep).join(".")));
  }
  await rm(folder, { recursive: true });
}

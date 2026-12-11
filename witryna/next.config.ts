import type { NextConfig } from "next";

// STATIC_EXPORT=1 builds a plain-HTML snapshot for hosting without a server (see scripts/build-static.mjs).
const staticExport = process.env.STATIC_EXPORT === "1";
// SITE_URL may include a folder (https://example.com/shop); the storefront is then served from that folder.
const basePath = new URL(process.env.SITE_URL ?? "http://localhost:3000").pathname.replace(/\/+$/, "");

const nextConfig: NextConfig = {
  // Same URL shape as WooCommerce permalinks, and a folder per page in the static snapshot.
  trailingSlash: true,
  basePath: basePath || undefined,
  output: staticExport ? "export" : undefined,
  // The webhook endpoint needs a server, so its extension is only registered outside the snapshot.
  pageExtensions: staticExport ? ["tsx", "ts"] : ["tsx", "ts", "server.ts"],
};

export default nextConfig;

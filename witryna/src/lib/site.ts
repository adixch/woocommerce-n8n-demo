export const SITE_NAME = "Sklep pokazowy";
export const REPO_URL = "https://github.com/adixch/woocommerce-n8n-demo/tree/main/witryna";
export const STATIC_EXPORT = process.env.STATIC_EXPORT === "1";
/** Open Graph fields of every page. Next.js does not merge them, so a page with its own `openGraph` repeats them. */
export const OPEN_GRAPH = { siteName: SITE_NAME, locale: "pl_PL", type: "website" } as const;

// Public address of the storefront. It may include a folder, which next.config.ts turns into the base path.
const SITE = new URL(process.env.SITE_URL ?? "http://localhost:3000");
export const BASE_PATH = SITE.pathname.replace(/\/+$/, "");

export const absoluteUrl = (path: string) => SITE.origin + BASE_PATH + path;

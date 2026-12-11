import type { MetadataRoute } from "next";
import { absoluteUrl } from "@/lib/site";
import { categoriesOf, getProducts } from "@/lib/woo";

export const dynamic = "force-static";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const products = await getProducts();
  return [
    "/",
    ...categoriesOf(products).map(({ slug }) => `/kategoria/${slug}/`),
    ...products.map(({ slug }) => `/produkt/${slug}/`),
  ].map((path) => ({ url: absoluteUrl(path) }));
}

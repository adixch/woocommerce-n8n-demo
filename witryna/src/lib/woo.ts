import { plainText } from "./format";
import { BASE_PATH, STATIC_EXPORT } from "./site";

// 127.0.0.1 rather than localhost: on Windows, localhost tries IPv6 first, where Docker does not listen.
const WOO_URL = process.env.WOO_URL ?? "http://127.0.0.1:8088";

/** Cache tag of everything read from the shop; the webhook endpoint invalidates it. */
export const PRODUCTS_TAG = "products";

/** The fields of a WooCommerce Store API product that the storefront uses. */
export type Product = {
  id: number;
  slug: string;
  sku: string;
  name: string;
  short_description: string;
  description: string;
  is_in_stock: boolean;
  is_purchasable: boolean;
  low_stock_remaining: number | null;
  prices: { price: string; regular_price: string; currency_code: string; currency_minor_unit: number };
  images: { src: string; srcset?: string; alt: string }[];
  categories: Category[];
};

export type Category = { name: string; slug: string };

export async function getProducts(): Promise<Product[]> {
  // shortcut: one page of 100 products, follow the X-WP-TotalPages header when the shop outgrows it
  const response = await fetch(`${WOO_URL}/wp-json/wc/store/v1/products?per_page=100&orderby=menu_order&order=asc`, {
    // The webhook refreshes this within seconds; the hourly revalidation is a safety net for a missed delivery.
    next: { tags: [PRODUCTS_TAG], revalidate: 3600 },
  });
  if (!response.ok) throw new Error(`WooCommerce Store API answered ${response.status} at ${WOO_URL}`);
  const products: Product[] = await response.json();
  return products.map((product) => ({
    ...product,
    name: plainText(product.name),
    categories: product.categories.map((category) => ({ ...category, name: plainText(category.name) })),
    images: STATIC_EXPORT ? product.images.map(localCopy) : product.images,
  }));
}

/** A static snapshot cannot reach the shop, so it serves the copies made by scripts/build-static.mjs. */
function localCopy(image: Product["images"][number]) {
  const file = new URL(image.src).pathname.split("/").pop();
  return { alt: image.alt, src: `${BASE_PATH}/media/${file}` };
}

/** Categories that have products, with their counts, in alphabetical order. */
export function categoriesOf(products: Product[]): (Category & { count: number })[] {
  const bySlug = new Map<string, Category & { count: number }>();
  for (const category of products.flatMap((product) => product.categories)) {
    const entry = bySlug.get(category.slug) ?? { ...category, count: 0 };
    bySlug.set(category.slug, { ...entry, count: entry.count + 1 });
  }
  return [...bySlug.values()].sort((a, b) => a.name.localeCompare(b.name, "pl"));
}

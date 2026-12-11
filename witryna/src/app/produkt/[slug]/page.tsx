import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ProductImage } from "@/components/product-image";
import { Price, ProductTile } from "@/components/product-tile";
import { decimalPrice, plainText } from "@/lib/format";
import { absoluteUrl, OPEN_GRAPH } from "@/lib/site";
import { getProducts, type Product } from "@/lib/woo";

type Props = PageProps<"/produkt/[slug]">;

export async function generateStaticParams() {
  return (await getProducts()).map(({ slug }) => ({ slug }));
}

/** Image address for search engines and link previews; a static snapshot keeps its images under a relative path. */
const imageUrl = (product: Product) => product.images[0] && new URL(product.images[0].src, absoluteUrl("/")).href;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const product = (await getProducts()).find((product) => product.slug === slug);
  if (!product) return {};
  const url = absoluteUrl(`/produkt/${slug}/`);
  return {
    title: product.name,
    description: plainText(product.short_description),
    alternates: { canonical: url },
    openGraph: { ...OPEN_GRAPH, url, images: imageUrl(product) },
  };
}

function stockLabel(product: Product) {
  if (!product.is_in_stock) return "Chwilowo brak";
  return product.low_stock_remaining ? `Ostatnie sztuki: ${product.low_stock_remaining}` : "Dostępny od ręki";
}

export default async function ProductPage({ params }: Props) {
  const { slug } = await params;
  const all = await getProducts();
  const product = all.find((product) => product.slug === slug);
  if (!product) notFound();

  const category = product.categories.at(0);
  const related = all
    .filter((other) => other.id !== product.id && other.categories.some(({ slug }) => slug === category?.slug))
    .slice(0, 4);
  const url = absoluteUrl(`/produkt/${slug}/`);
  const summary = plainText(product.short_description);
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Product",
    name: product.name,
    sku: product.sku || undefined,
    description: summary,
    image: imageUrl(product),
    url,
    // A product without a price cannot be bought, so it gets no offer.
    offers: product.is_purchasable
      ? {
          "@type": "Offer",
          price: decimalPrice(product.prices.price, product.prices),
          priceCurrency: product.prices.currency_code,
          availability: `https://schema.org/${product.is_in_stock ? "InStock" : "OutOfStock"}`,
          url,
        }
      : undefined,
  };

  return (
    <main className="page">
      <nav className="breadcrumb" aria-label="Ścieżka">
        <Link href="/">Wszystko</Link>
        {category && (
          <>
            {" / "}
            <Link href={`/kategoria/${category.slug}/`}>{category.name}</Link>
          </>
        )}
      </nav>
      <div className="product">
        <div className="tile product__picture">
          <ProductImage product={product} sizes="(min-width: 820px) 50vw, 100vw" priority />
        </div>
        <div className="tile product__info">
          <h1>{product.name}</h1>
          {summary && <p className="product__summary">{summary}</p>}
          <Price product={product} />
          <p className={product.is_in_stock ? "stock" : "stock stock--out"}>{stockLabel(product)}</p>
          {/* Trusted HTML: it comes from the shop's own Store API, which passes descriptions through wp_kses_post. */}
          <div className="product__description" dangerouslySetInnerHTML={{ __html: product.description }} />
          <p className="product__note">
            {product.sku && (
              <>
                Nr katalogowy: {product.sku}
                <br />
              </>
            )}
            To sklep pokazowy: bez koszyka i płatności.
          </p>
        </div>
      </div>
      {related.length > 0 && (
        <section className="related">
          <h2>Z tej samej półki</h2>
          <div className="wall">
            <ul className="wall__list">
              {related.map((other, index) => (
                <li key={other.id}>
                  <ProductTile product={other} index={index} heading="h3" />
                </li>
              ))}
            </ul>
          </div>
        </section>
      )}
      {/* "<" is escaped so that text from the shop can never close the script tag. */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }}
      />
    </main>
  );
}

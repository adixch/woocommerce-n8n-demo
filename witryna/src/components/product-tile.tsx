import type { CSSProperties } from "react";
import Link from "next/link";
import { formatPrice } from "@/lib/format";
import type { Product } from "@/lib/woo";
import { ProductImage } from "./product-image";

export function Price({ product }: { product: Product }) {
  if (!product.is_purchasable) return null; // no price set in the shop
  const { price, regular_price } = product.prices;
  return (
    <p className="price">
      {price !== regular_price && (
        <>
          <span className="visually-hidden">Cena regularna: </span>
          <s>{formatPrice(regular_price, product.prices)}</s> <span className="visually-hidden">Cena teraz: </span>
        </>
      )}
      {formatPrice(price, product.prices)}
    </p>
  );
}

type Props = { product: Product; index?: number; priority?: boolean; heading?: "h2" | "h3" };

export function ProductTile({ product, index = 0, priority = false, heading: Heading = "h2" }: Props) {
  return (
    <Link
      href={`/produkt/${product.slug}/`}
      className={product.is_in_stock ? "tile" : "tile tile--out"}
      style={{ "--i": index } as CSSProperties}
    >
      {/* The name below already labels the link, so the picture stays silent for screen readers. */}
      <ProductImage
        product={product}
        alt=""
        sizes="(min-width: 1040px) 25vw, (min-width: 700px) 33vw, 50vw"
        priority={priority}
      />
      <div className="tile__body">
        <Heading className="tile__name">{product.name}</Heading>
        <Price product={product} />
        {!product.is_in_stock && <p className="tile__out">Chwilowo brak</p>}
      </div>
    </Link>
  );
}

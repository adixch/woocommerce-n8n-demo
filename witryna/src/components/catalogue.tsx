import Link from "next/link";
import { categoriesOf, type Product } from "@/lib/woo";
import { ProductTile } from "./product-tile";

type Props = { title: string; lead?: string; products: Product[]; all: Product[]; current?: string };

/** The product wall with its heading and category list; `current` is the slug of the open category. */
export function Catalogue({ title, lead, products, all, current }: Props) {
  return (
    <main className="page">
      <div className="wall">
        <div className="intro">
          <h1>{title}</h1>
          {lead && <p>{lead}</p>}
          <nav aria-label="Kategorie">
            <ul className="categories">
              <li>
                <Link href="/" aria-current={current ? undefined : "page"}>
                  Wszystko <span>{all.length}</span>
                </Link>
              </li>
              {categoriesOf(all).map((category) => (
                <li key={category.slug}>
                  <Link
                    href={`/kategoria/${category.slug}/`}
                    aria-current={category.slug === current ? "page" : undefined}
                  >
                    {category.name} <span>{category.count}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        </div>
        <ul className="wall__list">
          {products.map((product, index) => (
            <li key={product.id}>
              <ProductTile product={product} index={index} priority={index < 4} />
            </li>
          ))}
        </ul>
      </div>
    </main>
  );
}

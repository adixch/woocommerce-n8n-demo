import type { Product } from "@/lib/woo";

type Props = { product: Product; sizes: string; alt?: string; priority?: boolean };

export function ProductImage({ product, sizes, alt, priority = false }: Props) {
  const image = product.images[0];
  if (!image) return <div className="product-image" />;
  return (
    // WordPress resizes every upload and sends a ready srcset; a second optimizer would only re-encode its files.
    // eslint-disable-next-line @next/next/no-img-element
    <img
      className="product-image"
      src={image.src}
      srcSet={image.srcset}
      sizes={image.srcset && sizes}
      alt={alt ?? (image.alt || product.name)}
      loading={priority ? "eager" : "lazy"}
      fetchPriority={priority ? "high" : undefined}
      decoding="async"
    />
  );
}

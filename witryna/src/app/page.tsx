import type { Metadata } from "next";
import { Catalogue } from "@/components/catalogue";
import { absoluteUrl } from "@/lib/site";
import { getProducts } from "@/lib/woo";

export const metadata: Metadata = { alternates: { canonical: absoluteUrl("/") } };

export default async function Home() {
  const products = await getProducts();
  return (
    <Catalogue
      title="Kamionka na co dzień"
      lead="Kubki, miski i dzbanki do codziennego stołu."
      products={products}
      all={products}
    />
  );
}

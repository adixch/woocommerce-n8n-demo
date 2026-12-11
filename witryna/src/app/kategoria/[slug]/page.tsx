import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Catalogue } from "@/components/catalogue";
import { absoluteUrl } from "@/lib/site";
import { categoriesOf, getProducts } from "@/lib/woo";

type Props = PageProps<"/kategoria/[slug]">;

export async function generateStaticParams() {
  return categoriesOf(await getProducts()).map(({ slug }) => ({ slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const category = categoriesOf(await getProducts()).find((category) => category.slug === slug);
  if (!category) return {};
  return {
    title: category.name,
    description: `${category.name} w sklepie pokazowym. Witryna w Next.js, dane z WooCommerce.`,
    alternates: { canonical: absoluteUrl(`/kategoria/${slug}/`) },
  };
}

export default async function CategoryPage({ params }: Props) {
  const { slug } = await params;
  const all = await getProducts();
  const category = categoriesOf(all).find((category) => category.slug === slug);
  if (!category) notFound();
  const products = all.filter((product) => product.categories.some((category) => category.slug === slug));
  return <Catalogue title={category.name} products={products} all={all} current={slug} />;
}

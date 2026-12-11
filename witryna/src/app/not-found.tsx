import Link from "next/link";

export default function NotFound() {
  return (
    <main className="page">
      <div className="intro">
        <h1>Nie ma takiej strony</h1>
        <p>
          Produkt mógł zniknąć ze sklepu. <Link href="/">Zobacz wszystkie produkty</Link>.
        </p>
      </div>
    </main>
  );
}

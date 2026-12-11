import type { Metadata } from "next";
import { Bricolage_Grotesque } from "next/font/google";
import Link from "next/link";
import { absoluteUrl, BASE_PATH, OPEN_GRAPH, REPO_URL, SITE_NAME, STATIC_EXPORT } from "@/lib/site";
import "./globals.css";

const font = Bricolage_Grotesque({ subsets: ["latin", "latin-ext"], axes: ["opsz", "wdth"] });

export const metadata: Metadata = {
  metadataBase: new URL(absoluteUrl("/")),
  title: { default: `${SITE_NAME}: kamionka na co dzień`, template: `%s · ${SITE_NAME}` },
  description: "Pokazowa witryna sklepu w Next.js. Produkty, ceny, stany i zdjęcia pochodzą z WooCommerce.",
  openGraph: OPEN_GRAPH,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  // Rendered when the page is generated, so it shows how fresh the shop data is.
  const generated = new Intl.DateTimeFormat("pl-PL", {
    dateStyle: "long",
    timeStyle: "short",
    timeZone: "Europe/Warsaw",
  }).format(new Date());

  return (
    <html lang="pl">
      <body className={font.className}>
        <header className="site-header">
          <Link href="/" className="wordmark">
            {SITE_NAME}
          </Link>
          <nav aria-label="Informacje">
            <a href="#o-pokazie">O tym pokazie</a>
            <a href={REPO_URL}>Kod na GitHubie</a>
          </nav>
        </header>
        {children}
        <footer className="site-footer" id="o-pokazie">
          <h2>O tym pokazie</h2>
          <p>
            To sklep pokazowy, niczego się tu nie kupi. Produkty, ceny, stany i zdjęcia są wpisane w panelu WordPress
            (WooCommerce), a tę witrynę generuje z nich Next.js.{" "}
            {STATIC_EXPORT
              ? "Oglądasz statyczną kopię. W wersji z serwerem strona odświeża się sama po każdej zmianie produktu w panelu, co pokazuje nagranie."
              : "Po zmianie produktu w panelu strona odświeża się sama, bez przebudowy."}
          </p>
          {/* The copy cannot refresh itself, so it shows a recording of the server version doing it. */}
          {STATIC_EXPORT && (
            <video
              className="site-footer__film"
              controls
              preload="none"
              muted
              playsInline
              poster={`${BASE_PATH}/pokaz/zmiana-ceny.webp`}
              width={1280}
              height={720}
              aria-label="Nagranie: zmiana ceny w panelu WordPressa i ta sama strona witryny chwilę później"
            >
              <source src={`${BASE_PATH}/pokaz/zmiana-ceny.mp4`} type="video/mp4" />
            </video>
          )}
          <p>
            {STATIC_EXPORT ? "Kopia z" : "Strona wygenerowana"} {generated} · <a href={REPO_URL}>kod na GitHubie</a> ·{" "}
            <a href="https://adrianch.pl">adrianch.pl</a>
          </p>
        </footer>
      </body>
    </html>
  );
}

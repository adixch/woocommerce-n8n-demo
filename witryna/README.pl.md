# Witryna sklepu pokazowego w Next.js (headless)

[English version](README.md)

Katalog produktów w Next.js 16, który wszystko bierze ze sklepu pokazowego WooCommerce z tego repozytorium: nazwy, ceny, stany, opisy, kategorie i zdjęcia. Właściciel dalej edytuje produkty w WordPressie, a klient dostaje gotowe strony HTML.

Kopia statyczna, w stopce z 15-sekundowym nagraniem zmiany ceny: https://adrianch.pl/sklep-pokazowy/

## Jak to działa

- **Dane.** Jedno zapytanie do publicznego WooCommerce Store API (`/wp-json/wc/store/v1/products`, bez kluczy) zasila ścianę produktów, strony kategorii i strony produktów (`src/lib/woo.ts`).
- **Odświeżanie bez przebudowy.** Strony powstają przy budowie i trafiają do pamięci podręcznej. Gdy produkt zostanie dodany, zmieniony, usunięty albo przywrócony albo zamówienie zmieni jego stan, webhook WooCommerce wywołuje `POST /api/revalidate/`. Punkt końcowy sprawdza podpis HMAC-SHA256 i unieważnia znacznik pamięci, więc następny odwiedzający widzi nową cenę albo stan. Odświeżanie co godzinę zabezpiecza przed zgubionym webhookiem.
- **Wyszukiwarki.** Adresy kanoniczne, znaczniki Open Graph, `sitemap.xml`, `robots.txt` i dane Product (JSON-LD) z ceną i dostępnością.
- **Zdjęcia** idą prosto z WordPressa, który sam zmniejsza każdy wgrany plik i zwraca `srcset`.
- **Kopia statyczna.** `npm run build:static` zapisuje zwykłe pliki do hostingu bez serwera.

## Uruchomienie

Wymagania: działający sklep pokazowy (`python przygotuj.py` w folderze wyżej), Node.js 22.6 lub nowszy i dostęp do internetu przy budowie (pobiera czcionkę z Google Fonts).

    cp .env.example .env.local
    npm install
    npm run build
    npm run start                      # http://localhost:3000
    python ../katalog.py --webhooki    # sklep zaczyna zawiadamiać witrynę

Zmień cenę w panelu sklepu (http://localhost:8088/wp-admin, użytkownik `demo`, hasło `demo-lokalne`) i odśwież stronę produktu. Wiersz na dole strony pokazuje, kiedy została wygenerowana.

`npm run dev` też działa, ale strony zapamiętuje tylko wersja produkcyjna, więc odświeżanie sprawdzaj po `build` i `start`.

## Testy

    npm test                     # format ceny, HTML na zwykły tekst, podpis webhooka
    python ../test-witryna.py    # zmienia cenę w sklepie i czeka, aż pokaże ją strona produktu

## Kopia statyczna

    SITE_URL=https://example.com/sklep npm run build:static    # PowerShell: $env:SITE_URL = "https://example.com/sklep"; npm run build:static

Wynik jest w `out/`. Folder na końcu `SITE_URL` staje się ścieżką bazową. Kopia nie ma punktu końcowego dla webhooków; żeby ją odświeżyć, zbuduj ją ponownie.

- Roboty czytają `robots.txt` tylko z głównego folderu domeny. Gdy kopia leży w podfolderze, dopisz jej wiersz z mapą witryny do pliku robots całego serwisu.
- Obie wersje budują się do `.next`, więc przed kolejnym `npm run start` uruchom jeszcze raz `npm run build`.

## Czego tu nie ma

- Koszyka i płatności.
- Produktów z wariantami, galerii (widać tylko pierwsze zdjęcie), wyszukiwarki i filtrów.
- Stronicowania: katalog czyta pierwsze 100 produktów.
- Cache Components: Next.js 16.5 nie obsługuje ich w eksporcie statycznym, więc obie wersje używają znaczników pamięci `fetch`.

Plik `sklep-webhooki.php` z folderu wyżej jest potrzebny tylko dlatego, że sklep i witryna działają na jednym komputerze: WordPress nie wysyła zapytań pod adresy prywatne, a jego kolejka w tle, która zwykle wysyła webhooki w ciągu około minuty, w tym układzie Dockera nie rusza sama. Plik pozwala sklepowi połączyć się z witryną i każe wysyłać te webhooki od razu. Witryna z publicznym adresem go nie potrzebuje. Webhooki celują w `host.docker.internal`, który zapewnia Docker Desktop; na Linuksie dopisz `extra_hosts: ["host.docker.internal:host-gateway"]` do usługi `wordpress` (tego tu nie sprawdzałem).

Zanim witryna dostanie publiczny adres:

- Ustaw własny `WOO_WEBHOOK_SECRET` i to samo hasło w webhookach sklepu. `demo-webhook` to jawna wartość testowa.
- Wskazuj w `WOO_URL` tylko sklep, nad którym masz kontrolę. Opisy produktów trafiają na stronę jako HTML, tak jak zwraca je Store API (WordPress filtruje je funkcją `wp_kses_post`).

Sprawdzone z Next.js 16.5.1 i Node.js 22 w systemie Windows.

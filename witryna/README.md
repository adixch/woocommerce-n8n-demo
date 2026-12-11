# Headless storefront for the demo store (Next.js)

[Wersja polska](README.pl.md)

A product catalogue in Next.js 16 that takes everything from the demo WooCommerce store in this repository: names, prices, stock, descriptions, categories and pictures. The shop owner keeps editing products in WordPress; visitors get prebuilt HTML pages.

Static copy, with a 15-second recording of a price change in its footer: https://adrianch.pl/sklep-pokazowy/

## How it works

- **Data.** One request to the public WooCommerce Store API (`/wp-json/wc/store/v1/products`, no keys) feeds the product wall, the category pages and the product pages (`src/lib/woo.ts`).
- **Refresh without a rebuild.** Pages are generated at build time and cached. When a product is created, changed, deleted or restored, or an order changes its stock, a WooCommerce webhook calls `POST /api/revalidate/`. The endpoint checks the HMAC-SHA256 signature and invalidates the cache tag, so the next visitor gets the new price or stock. Hourly revalidation covers a missed delivery.
- **Search engines.** Canonical links, Open Graph tags, `sitemap.xml`, `robots.txt` and Product JSON-LD with price and availability.
- **Pictures** come straight from WordPress, which already resizes every upload and returns a `srcset`.
- **Static snapshot.** `npm run build:static` writes plain files for hosting without a server.

## Run it

Requirements: the demo store running (`python przygotuj.py` in the parent folder), Node.js 22.6 or newer and, for the build, internet access (it downloads the font from Google Fonts).

    cp .env.example .env.local
    npm install
    npm run build
    npm run start                      # http://localhost:3000
    python ../katalog.py --webhooki    # the store starts notifying the storefront

Change a price in the store admin (http://localhost:8088/wp-admin, user `demo`, password `demo-lokalne`) and reload the product page. The line at the bottom of the page shows when it was generated.

`npm run dev` works too, but only the production build caches pages, so check the refresh with `build` and `start`.

## Tests

    npm test                     # price formatting, HTML to plain text, webhook signature
    python ../test-witryna.py    # changes a price in the store and waits for the product page to show it

## Static snapshot

    SITE_URL=https://example.com/shop npm run build:static    # PowerShell: $env:SITE_URL = "https://example.com/shop"; npm run build:static

The result is in `out/`. A folder at the end of `SITE_URL` becomes the base path. The snapshot has no webhook endpoint; build it again to refresh it.

- Crawlers read `robots.txt` only from the root of a domain. When the snapshot sits in a folder, add its sitemap line to the robots file of the whole site.
- Both builds write to `.next`, so run `npm run build` again before the next `npm run start`.

## What it leaves out

- Cart and checkout.
- Variable products, product galleries (only the first picture is shown), search and filters.
- Pagination: the catalogue reads the first 100 products.
- Cache Components: Next.js 16.5 does not support them in a static export, so both builds use `fetch` cache tags.

`sklep-webhooki.php` in the parent folder exists only because the store and the storefront run on one machine: WordPress refuses to call private addresses, and its background queue, which normally sends webhooks within about a minute, does not run by itself in this Docker setup. The file lets the store reach the storefront and makes it send these webhooks at once. A storefront with a public address does not need it. The webhooks point at `host.docker.internal`, which Docker Desktop provides; on Linux add `extra_hosts: ["host.docker.internal:host-gateway"]` to the `wordpress` service (not tested here).

Before the storefront gets a public address:

- Set your own `WOO_WEBHOOK_SECRET` and the same secret in the shop's webhooks. `demo-webhook` is a public test value.
- Point `WOO_URL` only at a shop you control. Product descriptions are rendered as HTML, as the Store API returns them (WordPress filters them with `wp_kses_post`).

Tested with Next.js 16.5.1 and Node.js 22 on Windows.

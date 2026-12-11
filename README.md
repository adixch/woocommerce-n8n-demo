# WooCommerce store wired to invoicing, courier and wholesaler with n8n (demo)

[Wersja polska](README.pl.md)

A demo WooCommerce store and seven n8n workflows that take an order from payment to shipment without manual work. When a service fails, the order waits and the owner gets one e-mail with the reason.

Everything runs locally in Docker. The invoicing software, the courier and the language model are **mocked** (`uslugi/server.js`): their URLs, fields and responses follow the public API docs of Fakturownia (including KSeF statuses, the Polish national e-invoicing system), InPost ShipX and Anthropic. No real account was used. E-mails land in a local Mailpit inbox; nothing leaves your machine.

![Order workflow in the n8n editor](przeplyw-zamowienie.webp)

Description, diagram and a half-minute recording: https://adrianch.pl/en/integrations/

## Workflows

| Workflow | File | What it does |
|---|---|---|
| Order → invoice → shipment → e-mail | `wf-zamowienie.json` | Every 2 minutes takes orders in "processing", issues the invoice, registers the parcel, completes the order, e-mails the customer |
| KSeF number | `wf-ksef.json` | Waits for the KSeF number of each invoice and saves it on the order; one alert if the invoice is rejected |
| Cancellation or refund | `wf-zwrot.json` | Issues a corrective invoice for cancelled and refunded orders |
| Wholesaler stock and prices | `wf-hurtownia.json` | Hourly: reads the wholesaler's XML file, matches by SKU, writes only what changed |
| Daily report | `wf-raport.json` | One e-mail at 18:00: orders, orders that are stuck, products running low |
| Watchdog | `wf-straz.json` | Error workflow for all the others: unexpected failures end in an e-mail with the workflow, step and error |
| Customer question draft | `wf-zapytania.json` | Looks up the customer's orders and asks a language model for a reply draft. The model is mocked; never run against the real API |

Workflow names, code comments and test output are in Polish. The [Polish README](README.pl.md) describes each workflow in more detail.

## Headless storefront (folder `witryna`)

A product catalogue in Next.js that reads the same store through the WooCommerce Store API. Pages are prebuilt; when a product changes, a signed WooCommerce webhook refreshes them without a rebuild. Details and setup: [witryna/README.md](witryna/README.md).

## How it avoids duplicates

The workflows keep no database of their own. All state lives in order meta fields (`_faktura_nr`, `_przesylka_nr`, `_ksef_nr`, `_korekta_nr`, `_alarm`), and every run asks what a given order is still missing. A run can be repeated, interrupted or paused for a day and it will only do what is left.

- Invoicing software down: the order stays in "processing", one alert, retry on every run.
- Courier down after the invoice was issued: the invoice number is already saved, so only the shipment is retried.
- Invoice or corrective invoice created but its number failed to save on the order: the request carries the order number as a unique external id (`oid_unique`), so the invoicing software refuses a second one and the owner gets an alert.
- Missing data (for example no phone number for a parcel locker): the invoice is issued, the shipment waits, the alert names the reason.
- Two runs at once: n8n queues them (`N8N_CONCURRENCY_PRODUCTION_LIMIT: 1`).
- Truncated wholesaler file: nothing is written to the store, the owner gets an alert.

Alerts are sent once, not on every retry. An order can get two alerts only when invoicing failed first and the courier failed after invoicing recovered: two different reasons.

## Run it

Requirements: Docker with Compose and Python 3.9 or newer (standard library only).

    python przygotuj.py        # installs WordPress and WooCommerce, creates products with pictures and n8n credentials, imports and publishes the workflows
    python test-wszystko.py    # seven test files, 25 cases, about 5 minutes

- Store: http://localhost:8088 (admin user `demo`, password `demo-lokalne`; local test values)
- n8n: http://localhost:5678 (asks you to create an owner account on first visit)
- Mock invoices and shipments: http://localhost:8090
- Test inbox: http://localhost:8025

All ports are bound to 127.0.0.1. The passwords and tokens are public test values; do not expose this setup to the internet.

Tested with n8n 3.5.5 (pinned in `docker-compose.yml`), WooCommerce 11.3 and WordPress 7.2.

The tests are plain scripts with assertions. They create orders, switch failures on in the mock services (`POST /_awaria`), trigger the workflows by webhook and then check three places: order meta, the mock's list of invoices and shipments, and the Mailpit inbox. Each file can be run on its own.

## What a real deployment still needs

The demo proves the flow and the failure handling. It is not a drop-in integration:

- The buyer's tax id (NIP) and address are not sent to the invoicing software.
- VAT is fixed at 23% because the demo store has taxes switched off.
- The real InPost API assigns the tracking number asynchronously; the mock returns it on the first read.
- Shipping labels are not downloaded.
- The KSeF, invoice and tracking numbers are stored in hidden meta fields; showing them in the order screen or in the customer's account takes a few lines of PHP.
- The manual-trigger webhooks have no authentication (only the customer-question webhook, which returns order data, requires a token), and the mock token is written in the nodes. With real services both go to n8n credentials.
- Order and product lists are read without pagination (20, 50 or 100 newest).
- Corrective invoices always bring the order to zero; partial refunds are not handled.

If an invoice was created but its number failed to save on the order, the next run gets a duplicate refusal and the owner gets one alert; the number then has to be entered by hand.

## Files

- `docker-compose.yml`: MariaDB, WordPress, wp-cli, n8n, the mock services, a static server for the wholesaler file, Mailpit.
- `wf-*.json`: the workflows (`wf-test-blad.json` is used only by the watchdog test).
- `uslugi/server.js`: mock invoicing, courier and language-model API. `hurtownia/stany.xml`: sample wholesaler file.
- `przygotuj.py`: setup from empty volumes. `test-*.py`: tests. `sklep.py`: shared addresses and helpers.
- `katalog.py`: product categories, descriptions and pictures (`obrazy/`); with `--webhooki` it also makes the store notify the storefront. `sklep-webhooki.php`: lets WordPress in Docker reach a storefront on the same machine.
- `witryna/`: the Next.js storefront. `test-witryna.py`: its end-to-end test (needs Node.js, so it is not part of `test-wszystko.py`).
- `nagranie.py`: records the demo video (needs Playwright, Microsoft Edge and ffmpeg). `nagranie-witryna.py`: records the storefront clip shown in the static copy.
- `mcp/`: a read-only MCP server with one tool, `zamowienia_klienta(email)`, so an assistant can look up a customer's orders. Setup and test: see the Polish README.

## Author

Adrian Chalimoniuk, https://adrianch.pl/en/. I build WooCommerce stores and connect them to other systems.

MIT License.

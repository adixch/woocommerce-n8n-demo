# Sklep pokazowy: WooCommerce połączony z fakturami, kurierem i hurtownią (n8n)

[English version](README.md)

Sklep WooCommerce i siedem przepływów n8n, które prowadzą zamówienie od zapłaty do wysyłki bez ręcznej pracy. Gdy któraś usługa zawiedzie, zamówienie czeka, a właściciel dostaje jeden e-mail z powodem.

Wszystko działa lokalnie w Dockerze. Program do faktur, kurier i model językowy są **udawane** (`uslugi/server.js`): adresy, pola i odpowiedzi są wzorowane na dokumentacji API Fakturowni (razem ze statusami KSeF), InPost ShipX i Anthropic. Żadne prawdziwe konto nie było użyte. E-maile trafiają do lokalnej skrzynki Mailpit i nic nie wychodzi do internetu.

![Przepływ zamówienia w edytorze n8n](przeplyw-zamowienie.webp)

Opis, schemat i półminutowe nagranie: https://adrianch.pl/integracje/

## Przepływy

| Przepływ | Plik | Test |
|---|---|---|
| Zamówienie → faktura → przesyłka → e-mail | `wf-zamowienie.json` | `test-zamowienie.py` |
| Numer KSeF faktury w zamówieniu | `wf-ksef.json` | `test-ksef.py` |
| Anulowanie lub zwrot → faktura korygująca | `wf-zwrot.json` | `test-zwrot.py` |
| Stany i ceny z hurtowni | `wf-hurtownia.json` | `test-hurtownia.py` |
| Dzienny raport dla właściciela | `wf-raport.json` | `test-raport.py` |
| Straż: błędy, których pozostałe przepływy nie przewidziały | `wf-straz.json` | `test-straz.py` |
| Szkic odpowiedzi na pytanie klienta | `wf-zapytania.json` | `test-zapytania.py` |

Nazwy węzłów w przepływach są bez polskich znaków, bo służą też za identyfikatory w wyrażeniach n8n.

## Witryna w Next.js (folder `witryna`)

Katalog produktów w Next.js, który czyta ten sam sklep przez WooCommerce Store API. Strony są gotowymi plikami; po zmianie produktu podpisany webhook WooCommerce odświeża je bez przebudowy. Opis i uruchomienie: [witryna/README.pl.md](witryna/README.pl.md).

## Jak to unika duplikatów

Przepływy nie mają własnej bazy. Cały stan siedzi w polach meta zamówienia (`_faktura_nr`, `_przesylka_nr`, `_ksef_nr`, `_korekta_nr`, `_alarm`), a każdy przebieg pyta, czego danemu zamówieniu jeszcze brakuje. Przebieg można powtórzyć, przerwać albo wstrzymać na dzień: zrobi tylko to, co zostało.

- Druga faktura i druga korekta dla tego samego zamówienia nie powstaną także wtedy, gdy numer nie zapisał się w zamówieniu: żądanie niesie numer zamówienia jako unikalny identyfikator (`oid_unique`), więc program do faktur odmawia powtórki.
- Dwa przebiegi naraz n8n ustawia w kolejce (`N8N_CONCURRENCY_PRODUCTION_LIMIT: 1`).
- Alarm przychodzi raz, nie przy każdej próbie. Zamówienie może dostać dwa alarmy tylko wtedy, gdy najpierw zawiodły faktury, a po ich naprawie kurier: to dwa różne powody.

## Uruchomienie

Wymagania: Docker z Compose i Python 3.9 lub nowszy (wystarczy biblioteka standardowa; sprawdzone na 3.11).

    python przygotuj.py        # WordPress, WooCommerce, produkty ze zdjęciami, dane dostępowe n8n, import i publikacja przepływów
    python test-wszystko.py    # siedem plików testów, 25 przypadków, około 5 minut

- Sklep: http://localhost:8088 (panel `/wp-admin`, użytkownik `demo`, hasło `demo-lokalne`)
- n8n: http://localhost:5678 (przy pierwszym wejściu poprosi o założenie konta właściciela)
- Faktury i przesyłki w udawanych usługach: http://localhost:8090
- Skrzynka testowa: http://localhost:8025

Porty są otwarte tylko na 127.0.0.1. Hasła i tokeny są testowe i jawne; nie wystawiaj tego do internetu.

Sprawdzone na n8n 3.5.5 (wersja przypięta w `docker-compose.yml`), WooCommerce 11.3 i WordPressie 7.2.

Drugi egzemplarz obok głównego (inne porty, własne wolumeny), np. do sprawdzenia `przygotuj.py` od zera:

    export DEMO_COMPOSE="-p democzysty -f docker-compose.yml -f docker-compose.czysty.yml" DEMO_PORTY=10000
    python przygotuj.py && python test-wszystko.py
    docker compose -p democzysty -f docker-compose.yml -f docker-compose.czysty.yml down -v

## Testy

Testy to zwykłe skrypty z asercjami. Zakładają zamówienia, włączają awarie w udawanych usługach (`POST /_awaria`), uruchamiają przepływy webhookiem i sprawdzają trzy miejsca: pola zamówienia, listę faktur i przesyłek w atrapie oraz skrzynkę Mailpit. Każdy plik można uruchomić osobno. Zamówień po sobie nie usuwają.

Awarię można też włączyć ręcznie:

    curl -X POST http://localhost:8090/_awaria -H "Content-Type: application/json" -d '{"faktury":true}'

Przełączniki: `faktury`, `kurier`, `model`, `ksef`, `ksefDemo` (statusy konta testowego) i `ksefStatus` (wymuszony status, np. `offline`).

## Przepływy po kolei

### Zamówienie → faktura → przesyłka → e-mail

Co 2 minuty bierze zamówienia w realizacji i dla każdego wystawia fakturę, zapisuje jej numer w zamówieniu, nadaje przesyłkę, zamyka zamówienie i wysyła klientowi e-mail z numerem przesyłki i fakturą.

- **Program do faktur nie odpowiada:** zamówienie zostaje w realizacji, właściciel dostaje alarm, automat próbuje przy każdym przebiegu.
- **Kurier nie odpowiada po wystawieniu faktury:** numer faktury jest już w zamówieniu, więc po naprawie automat nadaje tylko przesyłkę.
- **Brakuje danych** (np. telefonu wymaganego przez paczkomat): faktura powstaje, przesyłka czeka, alarm podaje powód.
- **Znane ograniczenie:** jeśli faktura powstała, a jej numer nie zapisał się w zamówieniu, kolejny przebieg dostaje odmowę powtórki i właściciel dostaje alarm „faktura dla tego zamówienia już istnieje”. Numer trzeba wtedy wpisać ręcznie. Automat nie szuka sam istniejącej faktury.

### Numer KSeF faktury w zamówieniu

Program do faktur wysyła fakturę do KSeF sam, ale numer KSeF przychodzi po chwili, a faktura może zostać odrzucona. Przepływ co 2 minuty pyta o faktury bez numeru i:

- gdy faktura ma numer, zapisuje go w zamówieniu (`_ksef_nr`),
- gdy jest w wysyłce (`processing`), wystawiona offline (`offline`), nie podlega KSeF (`not_applicable`) albo nie została do niego wysłana (pusty status), czeka bez alarmu,
- przy każdym innym statusie wysyła jeden alarm z powodem i sprawdza dalej; po naprawie numer zapisuje się sam.

Statusy z przedrostkiem `demo_` (konto podłączone do KSeF w trybie testowym) są traktowane tak samo. Atrapa nadaje numery w prawdziwym układzie, z sumą kontrolną.

Skrót: odpytywanie co 2 minuty. Z prawdziwą Fakturownią lepiej użyć jej webhooka; w chmurze n8n samo odpytywanie zużyłoby około 21 600 wykonań miesięcznie. Przepływ patrzy na 50 najnowszych zamówień i nie śledzi numerów KSeF faktur korygujących.

### Anulowanie lub zwrot → faktura korygująca

Co 5 minut sprawdza zamówienia anulowane i zwrócone. Jeśli zamówienie ma fakturę, a nie ma korekty, wystawia fakturę korygującą do zera, zapisuje jej numer (`_korekta_nr`) i wysyła klientowi e-mail. Żądanie jest zbudowane według przykładu z dokumentacji Fakturowni: `kind: "correction"`, `from_invoice_id`, a w każdej pozycji stan przed i po.

Ograniczenia: korekta jest zawsze do zera, bez zwrotów częściowych. Zwrot pieniędzy i odwołanie przesyłki zostają po stronie właściciela.

### Stany i ceny z hurtowni

Co godzinę pobiera plik XML hurtowni (`hurtownia/stany.xml`, dane zmyślone), porównuje go ze sklepem po SKU i zapisuje tylko to, co się zmieniło. Właściciel dostaje e-mail z listą zmian.

- Produkt, którego nie ma w pliku, zostaje bez zmian. Pozycja z hurtowni, której nie ma w sklepie, trafia tylko do raportu: zakładanie i usuwanie produktów zostaje decyzją właściciela.
- Bezpiecznik: jeśli plik jest pusty albo pasuje do mniej niż połowy produktów sklepu, automat niczego nie zmienia i wysyła alarm.

### Dzienny raport

Codziennie o 18:00 jeden e-mail: ile było zamówień i na jaką kwotę, które zamówienia czekają na reakcję i którym produktom kończy się stan (mniej niż 5 sztuk). Niczego nie zmienia. Skoro przychodzi codziennie, jego brak jest też sygnałem, że n8n nie działa.

### Straż

Każdy przepływ ma ten przepływ ustawiony jako przepływ błędów (`settings.errorWorkflow`). Gdy któryś zatrzyma się na błędzie, którego sam nie obsłużył (zmieniona odpowiedź API, wygasłe hasło, błąd w kodzie), właściciel dostaje e-mail z nazwą przepływu, krokiem, treścią błędu i adresem wykonania. Działa dla przebiegów z harmonogramu i webhooka, nie przy ręcznym uruchomieniu w edytorze. Test wywołuje `wf-test-blad.json`, który celowo rzuca błąd.

### Szkic odpowiedzi na pytanie klienta

System sklepu (np. formularz kontaktowy) wysyła na webhook adres e-mail i wiadomość klienta. Przepływ pobiera zamówienia z tego adresu, prosi model o krótką odpowiedź i zwraca szkic razem z danymi zamówień.

    curl -X POST http://localhost:5678/webhook/zapytanie -H "Content-Type: application/json" -H "X-Sklep-Token: demo-token" \
      -d '{"email":"anna@example.test","wiadomosc":"Kiedy dostanę swoje kubki?"}'

- Tryb domyślny: szkic czeka na akceptację człowieka. Z polem `"tryb":"auto"` odpowiedź idzie do klienta od razu, ale tylko gdy na ten adres istnieje zamówienie i model odpowiedział. W każdym innym przypadku sprawa wraca do człowieka.
- Webhook wymaga tokenu w nagłówku, bo zwraca dane zamówień.
- Model udaje kontener `uslugi`, więc pokaz nie potrzebuje klucza API, a przepływ **nie był uruchamiany z prawdziwym modelem**. Żeby go podłączyć, w węźle „Szkic odpowiedzi (Claude)” zmień adres na `https://api.anthropic.com/v1/messages` i przenieś klucz do danych logowania n8n (Header Auth, `x-api-key`).
- Ograniczenie: zamówienia są dopasowywane po adresie e-mail z wiadomości, bez sprawdzenia, że pisze właściciel adresu. Dlatego odpowiedź idzie wyłącznie na adres z zamówienia.

## Czego brakuje do wdrożenia u klienta

Pokaz dowodzi przebiegu i obsługi awarii. Nie jest gotową integracją:

- NIP i adres nabywcy nie trafiają do programu do faktur.
- Stawka VAT jest stała (23%), bo sklep pokazowy nie ma włączonych podatków.
- Prawdziwy InPost nadaje numer przesyłki po chwili; atrapa oddaje go przy pierwszym odczycie.
- Etykiety przesyłek nie są pobierane.
- Numery KSeF, faktury i przesyłki są w ukrytych polach meta; pokazanie ich w panelu zamówienia albo na koncie klienta to kilka linii PHP.
- Webhooki do ręcznego uruchamiania nie mają uwierzytelnienia, a token udawanych usług jest wpisany w węzłach. Przy prawdziwych usługach jedno i drugie trafia do danych logowania n8n.
- Listy zamówień i produktów są czytane bez stronicowania (20, 50 albo 100 najnowszych).
- Adres faktury w e-mailu prowadzi do atrapy (`localhost:8090`).

## Serwer MCP (folder `mcp`)

Jedno narzędzie tylko do odczytu, `zamowienia_klienta(email)`: asystent (np. Claude) może sam zapytać sklep o zamówienia klienta. Wymaga Node.js 22.

    cp .env.example .env
    docker compose run --rm cli user application-password create 1 mcp --porcelain    # wynik wpisz w .env jako WOO_APP_PASSWORD
    cd mcp && npm install && npm test

Podłączenie do Claude Code: `claude mcp add sklep-demo -- node <pełna ścieżka do tego folderu>/mcp/server.js`

W pokazie serwer loguje się hasłem aplikacji administratora. U klienta powinien dostać klucz API WooCommerce z uprawnieniem tylko do odczytu.

## Pliki

- `docker-compose.yml`: MariaDB, WordPress, wp-cli (`docker compose run --rm cli plugin list`), n8n, udawane usługi, serwer pliku hurtowni, Mailpit.
- `wf-*.json`: przepływy n8n (`wf-test-blad.json` służy tylko testowi straży).
- `uslugi/server.js`: udawany program do faktur, kurier i model. `hurtownia/stany.xml`: przykładowy plik hurtowni.
- `przygotuj.py`: stawianie od zera. `test-*.py`: testy. `sklep.py`: wspólne adresy i funkcje pomocnicze.
- `katalog.py`: kategorie, opisy i zdjęcia produktów (`obrazy/`); z opcją `--webhooki` każe też sklepowi zawiadamiać witrynę. `sklep-webhooki.php`: pozwala WordPressowi w Dockerze połączyć się z witryną na tym samym komputerze.
- `witryna/`: witryna w Next.js. `test-witryna.py`: jej test od końca do końca (wymaga Node.js, więc nie należy do `test-wszystko.py`).
- `nagranie.py pl|en`: nagrywa film `demo-zamowienie.mp4` albo `demo-order.mp4` (wymaga Playwrighta, przeglądarki Edge i ffmpeg). `nagranie-witryna.py`: nagrywa film witryny pokazywany w kopii statycznej.

Po zmianie pliku przepływu wgraj go ponownie (Git Bash):

    export MSYS_NO_PATHCONV=1
    docker compose cp wf-zamowienie.json n8n:/tmp/wf.json
    docker compose exec -T n8n n8n import:workflow --input=/tmp/wf.json
    docker compose exec -T n8n n8n publish:workflow --id=demoZamowienie1
    docker compose restart n8n

## Autor

Adrian Chalimoniuk, https://adrianch.pl. Robię sklepy WooCommerce i łączę je z innymi systemami.

Licencja MIT.

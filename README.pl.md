# Sklep pokazowy: WooCommerce połączony z fakturami, kurierem i hurtownią (n8n)

[English version](README.md)

**Co tu jest (10.12.2026):** sklep WooCommerce i siedem przepływów n8n.

| Przepływ | Plik | Test |
|---|---|---|
| Zamówienie → faktura → przesyłka → e-mail | `wf-zamowienie.json` | `test-zamowienie.py` |
| Stany i ceny z hurtowni | `wf-hurtownia.json` | `test-hurtownia.py` |
| Dzienny raport dla właściciela | `wf-raport.json` | `test-raport.py` |
| Anulowanie lub zwrot → faktura korygująca → e-mail | `wf-zwrot.json` | `test-zwrot.py` |
| Numer KSeF faktury → zapis w zamówieniu, alarm przy odrzuceniu | `wf-ksef.json` | `test-ksef.py` |
| Straż: nieobsłużone błędy pozostałych przepływów → alarm | `wf-straz.json` | `test-straz.py` |
| Szkic odpowiedzi na pytanie klienta | `workflow.json` | ręcznie (krok z modelem wymaga klucza API) |

Wszystkie testy naraz: `python test-wszystko.py`. Podglądy: sklep http://localhost:8088, n8n http://localhost:5678, skrzynka testowa http://localhost:8025, faktury i przesyłki http://localhost:8090. Opisy przepływów są w kolejnych sekcjach.

Wszystko działa lokalnie w Dockerze. Program do faktur i kurier są udawane (kontener `uslugi`, wzorowany na API Fakturowni i InPost ShipX), e-maile trafiają do lokalnej skrzynki testowej, nic nie wychodzi do internetu.

Sekcje „Test”, „Dwa tryby” i „Żeby powstawał szkic” poniżej dotyczą najstarszego przepływu: szkicu odpowiedzi na pytanie klienta (klient pisze wiadomość, n8n pobiera jego zamówienia ze sklepu, model przygotowuje szkic do akceptacji przez człowieka).

## Uruchomienie

    docker compose up -d

- Sklep: http://localhost:8088 (panel `/wp-admin`, użytkownik `demo`, hasło `demo-lokalne`)
- n8n: http://localhost:5678 (lokalne konto testowe: dane w pliku `.env`, pola `N8N_EMAIL` i `N8N_PASSWORD`)
- Skrzynka testowa: http://localhost:8025 (tu lądują e-maile wysłane w trybie automatycznym; nic nie wychodzi do internetu)

Po zmianie plików przepływów wgraj je ponownie (Git Bash):

    export MSYS_NO_PATHCONV=1
    for f in workflow wf-*.json; do f=${f%.json}; docker compose cp $f.json n8n:/tmp/$f.json; docker compose exec -T n8n n8n import:workflow --input=/tmp/$f.json; done
    for id in demoStraz1 demoTestBlad1 demoZapytania1 demoZamowienie1 demoHurtownia1 demoRaport1 demoZwrot1 demoKsef1; do docker compose exec -T n8n n8n publish:workflow --id=$id; done
    docker compose restart n8n

Postawienie od zera (czyste wolumeny, np. na innym komputerze): `python przygotuj.py`. Skrypt instaluje WordPressa i WooCommerce, zakłada sześć produktów, tworzy hasło aplikacji i dane dostępowe w n8n, importuje i włącza przepływy. Na już zainstalowanym sklepie niczego nie rusza. Sprawdzone 10.12.2026 w osobnym egzemplarzu (ostatnio o 8:30, już z kolejką przebiegów i poprawionym przepływem KSeF): po `przygotuj.py` przeszło wszystkie sześć testów, 19 przypadków.

Drugi egzemplarz obok głównego (inne porty, własne wolumeny), np. do prób:

    export DEMO_COMPOSE="-p democzysty -f docker-compose.yml -f docker-compose.czysty.yml" DEMO_PORTY=10000
    python przygotuj.py && python test-wszystko.py
    docker compose -p democzysty -f docker-compose.yml -f docker-compose.czysty.yml down -v

Testy biorą adresy i polecenie Dockera z `sklep.py`, a produkty znajdują po SKU. Wyjątek: `nagranie.py` działa tylko na głównym egzemplarzu.

## Test

    curl -X POST http://localhost:5678/webhook/zapytanie -H "Content-Type: application/json" -d "{\"email\":\"anna@example.test\",\"wiadomosc\":\"Kiedy dostanę swoje kubki?\"}"

Odpowiedź zawiera `zamowienia` (dane ze sklepu) i `szkic` (tekst od modelu).

## Dwa tryby

- `szkic` (domyślny): odpowiedź czeka na akceptację człowieka.
- `auto`: odpowiedź idzie do klienta od razu. Dodaj do zapytania `"tryb":"auto"`. Tryb ustawia system sklepu, nie klient.

Bezpiecznik w trybie `auto`: e-mail wychodzi tylko wtedy, gdy znaleziono zamówienie na ten adres i model zwrócił odpowiedź. W każdym innym przypadku sprawa wraca do człowieka (`"wyslano": false`).

Test bez klucza API: przepływ `wf-test.json` ma model zastąpiony atrapą (ścieżka `/webhook/zapytanie-test`, domyślnie wyłączony).

## Żeby powstawał szkic

W n8n otwórz przepływ „Zapytania klientów sklepu”, węzeł „Szkic odpowiedzi (Claude)”, i dodaj dane uwierzytelniające typu Header Auth: nazwa `x-api-key`, wartość to klucz API Anthropic. Bez klucza przepływ zwraca same dane zamówień.

## Pliki

- `docker-compose.yml`: WordPress, baza, n8n; usługa `cli` to wp-cli (`docker compose run --rm cli plugin list`).
- `workflow.json`, `wf-*.json`: przepływy n8n. `wf-test.json` i `wf-test-blad.json` służą tylko testom.
- `uslugi/server.js`: udawany program do faktur i kurier. `hurtownia/stany.xml`: przykładowy plik hurtowni.
- `test-*.py`: testy; `nagranie.py pl|en`: nagrywa film z działającego łańcucha.
- `.env`: testowe hasło aplikacji do API sklepu (tylko lokalne).

## Ograniczenia

- Zamówienia są dopasowywane po adresie e-mail z wiadomości, bez weryfikacji, że pisze właściciel adresu. W prawdziwym sklepie odpowiedź musi iść wyłącznie na adres z zamówienia.
- Hasła są testowe i jawne; nie wystawiać tego do internetu.

## Serwer MCP (folder `mcp`)

Jedno narzędzie tylko do odczytu, `zamowienia_klienta(email)`: asystent (np. Claude) może sam zapytać sklep o zamówienia klienta.

    cd mcp
    npm install
    node test.js

Podłączenie do Claude Code: `claude mcp add sklep-demo -- node <pełna ścieżka do tego folderu>/mcp/server.js`

## Drugi przepływ: stany i ceny z hurtowni

Plik `wf-hurtownia.json` (w n8n: „Stany i ceny z hurtowni”). Co godzinę pobiera plik XML hurtowni, porównuje go ze sklepem po SKU i zapisuje w WooCommerce tylko to, co się zmieniło. Właściciel dostaje e-mail z listą zmian.

- Hurtownię udaje kontener `hurtownia`, który wystawia `hurtownia/stany.xml` (dane zmyślone). U klienta w tym miejscu jest adres pliku jego hurtowni.
- Produkt, którego nie ma w pliku, zostaje bez zmian i trafia do raportu. Pozycja z hurtowni, której nie ma w sklepie, też trafia do raportu; automat nie zakłada produktów.
- Bezpiecznik: jeśli plik jest pusty albo pasuje do mniej niż połowy produktów sklepu, automat niczego nie zmienia i wysyła alarm. Urwany plik nie wyzeruje sklepu.
- Ręczne uruchomienie: `curl -X POST http://localhost:5678/webhook/hurtownia -d "{}"`. Raport pojawi się w skrzynce testowej http://localhost:8025.
- Test trzech przypadków (zwykły plik, powtórka, urwany plik): `python test-hurtownia.py`. Test zmienia stany w sklepie; przed kolejnym uruchomieniem przywróć je albo popraw oczekiwane wartości.

Raport wymienia też produkty, które są w hurtowni, a nie ma ich w sklepie, oraz te, które są w sklepie, a zniknęły z pliku. Automat tylko je zgłasza: zakładanie i usuwanie produktów zostaje decyzją właściciela.

## Trzeci przepływ: zamówienie → faktura → przesyłka → e-mail

Plik `wf-zamowienie.json` (w n8n: „Zamowienie: faktura i przesylka”). Co 2 minuty bierze zamówienia w realizacji i dla każdego:

1. wystawia fakturę w programie do faktur,
2. zapisuje numer i adres faktury w zamówieniu,
3. nadaje przesyłkę u kuriera i pobiera numer przesyłki,
4. zamyka zamówienie i wysyła klientowi e-mail z numerem przesyłki i fakturą.

Program do faktur i kuriera udaje kontener `uslugi` (`uslugi/server.js`). Adresy, pola i kody odpowiedzi są wzorowane na API Fakturowni i InPost ShipX, więc u klienta zmienia się adres i token, a nie układ przepływu. Podgląd wystawionych faktur i przesyłek: http://localhost:8090.

Co się dzieje, gdy coś zawiedzie:

- **Program do faktur nie odpowiada:** zamówienie zostaje w realizacji, właściciel dostaje jeden alarm, a automat próbuje ponownie przy każdym przebiegu.
- **Kurier nie odpowiada po wystawieniu faktury:** faktura jest już zapisana w zamówieniu, więc po naprawie automat nadaje tylko przesyłkę. Druga faktura nie powstanie także dlatego, że program do faktur odrzuca powtórkę dla tego samego numeru zamówienia (`oid_unique`).
- **Brakuje danych (np. telefonu wymaganego przez paczkomat):** faktura powstaje, przesyłka czeka, właściciel dostaje alarm z powodem.
- Alarm przychodzi raz na zamówienie, nie co 2 minuty.
- **Dwa przebiegi naraz** (harmonogram trafia na ręczne uruchomienie albo poprzedni przebieg jeszcze trwa): n8n ma ustawioną kolejkę, jeden przebieg naraz (`N8N_CONCURRENCY_PRODUCTION_LIMIT: 1` w `docker-compose.yml`). Bez niej faktura i tak powstawała jedna, ale drugi przebieg dostawał od programu do faktur odmowę powtórki i właściciel dostawał fałszywy alarm.
- **Znane ograniczenie:** jeśli faktura powstała, a jej numer nie zapisał się w zamówieniu (urwana odpowiedź albo błąd sklepu przy zapisie), kolejny przebieg dostanie odmowę powtórki i właściciel dostanie jeden alarm z powodem „faktura dla tego zamówienia już istnieje”. Numer trzeba wtedy wpisać w zamówieniu ręcznie. Automat nie szuka sam istniejącej faktury, bo nie sprawdziłem na prawdziwym koncie Fakturowni, jak przez API wyszukać fakturę po numerze zamówienia.

Test sześciu przypadków: `python test-zamowienie.py` (tworzy nowe zamówienia w sklepie pokazowym).
Awarię można włączyć ręcznie: `curl -X POST http://localhost:8090/_awaria -H "Content-Type: application/json" -d "{\"faktury\":true}"`.

Różnice wobec prawdziwych usług, o których trzeba pamiętać przy wdrożeniu:
- InPost nadaje numer przesyłki po chwili, nie od razu; w prawdziwym przepływie między nadaniem a odczytem numeru potrzebne jest czekanie albo osobny przebieg.
- Token do usług jest tu jawny (`demo-token`); u klienta trafia do zaszyfrowanych danych logowania n8n.
- Stawka VAT jest stała (23%), bo sklep pokazowy nie ma włączonych podatków.

## Czwarty przepływ: dzienny raport dla właściciela

Plik `wf-raport.json` (w n8n: „Dzienny raport dla wlasciciela”). Codziennie o 18:00 wysyła właścicielowi jeden e-mail: ile było zamówień i na jaką kwotę, które zamówienia czekają, bo automat nie dał rady ich obsłużyć, oraz którym produktom kończy się stan (mniej niż 5 sztuk). Niczego w sklepie nie zmienia.

Ręczne uruchomienie: `curl -X POST http://localhost:5678/webhook/raport -d "{}"`. Test: `python test-raport.py` (porównuje treść raportu ze stanem sklepu).

## Piąty przepływ: anulowanie lub zwrot → faktura korygująca

Plik `wf-zwrot.json` (w n8n: „Anulowanie lub zwrot: korekta faktury”). Co 5 minut sprawdza zamówienia anulowane i zwrócone. Jeśli zamówienie ma fakturę, a nie ma korekty, wystawia fakturę korygującą do zera, zapisuje jej numer w zamówieniu (`_korekta_nr`) i wysyła klientowi e-mail. Gdy program do faktur nie odpowiada, właściciel dostaje jeden alarm, a automat próbuje ponownie przy kolejnym przebiegu.

Treść żądania jest zbudowana według przykładu z dokumentacji API Fakturowni: `kind: "correction"`, `from_invoice_id`, a w każdej pozycji `correction_before_attributes` i `correction_after_attributes`. Dlatego przepływ zamówień zapisuje teraz także identyfikator faktury (`_faktura_id`).

Ręczne uruchomienie: `curl -X POST http://localhost:5678/webhook/zwroty -d "{}"`. Test: `python test-zwrot.py`.

Ograniczenia: korekta jest zawsze do zera (całe zamówienie), bez zwrotów częściowych. Zwrot pieniędzy klientowi i ewentualne odwołanie przesyłki zostają po stronie właściciela. W prawdziwym wdrożeniu korekta w KSeF wymaga numeru KSeF faktury pierwotnej; tym zajmuje się program do faktur, ale trzeba to sprawdzić na koncie klienta.

## Szósty przepływ: numer KSeF faktury w zamówieniu

Plik `wf-ksef.json` (w n8n: „KSeF: numer faktury w zamowieniu”). Program do faktur wysyła fakturę do KSeF sam, ale numer KSeF przychodzi po chwili, a faktura może zostać odrzucona. Atrapa naśladuje pola Fakturowni: `gov_status` (`processing`, potem `ok` albo `server_error`) i `gov_id`. Przepływ co 2 minuty bierze zamówienia z fakturą bez numeru KSeF, pyta program do faktur o status i:

- gdy faktura ma numer, zapisuje go w zamówieniu (`_ksef_nr`),
- gdy jest jeszcze w wysyłce, nic nie robi i wraca przy kolejnym przebiegu,
- przy każdym innym statusie wysyła właścicielowi jeden alarm z powodem (`_alarm_ksef`) i sprawdza dalej; po naprawie numer zapisuje się sam.

Statusy z przedrostkiem `demo_` (konto Fakturowni podłączone do KSeF w trybie testowym) przepływ traktuje tak samo jak produkcyjne. Bez alarmu czeka, gdy faktura jest w wysyłce (`processing`), została wystawiona w trybie offline (`offline`), nie podlega KSeF (`not_applicable`) albo w ogóle nie została do niego wysłana (`gov_status` puste, np. faktura dla osoby prywatnej przy automatycznej wysyłce tylko dla firm). Alarm idzie przy pozostałych statusach i wtedy, gdy programu do faktur nie da się odpytać.

Skrót: przepływ odpytuje co 2 minuty. Z prawdziwą Fakturownią lepiej użyć jej webhooka, który odpala się po nadaniu numeru KSeF; w chmurze n8n odpytywanie co 2 minuty zużyłoby około 21 600 wykonań miesięcznie.

Test: `python test-ksef.py` (pięć przypadków: numer po chwili, brak powtórek, awaria KSeF z jednym alarmem, statusy trybu testowego, faktura poza KSeF albo offline bez fałszywego alarmu). Awarię włącza się tak: `curl -X POST localhost:8090/_awaria -d '{"ksef":true}'`. Ograniczenia: przepływ patrzy na 50 najnowszych zamówień i nie śledzi numerów KSeF faktur korygujących.

## Straż: błędy, których automat nie przewidział

Plik `wf-straz.json` (w n8n: „Straz: nieobsluzone bledy automatow”). Każdy przepływ ma go ustawionego jako przepływ błędów (`settings.errorWorkflow`). Gdy którykolwiek zatrzyma się na błędzie, którego sam nie obsłużył (zmieniona odpowiedź API, wygasłe hasło, błąd w kodzie), właściciel dostaje e-mail z nazwą przepływu, krokiem, treścią błędu i adresem wykonania w n8n. Awarie przewidziane (usługa nie odpowiada, brak danych w zamówieniu) dalej obsługują same przepływy, alarmem raz na zamówienie.

Test: `python test-straz.py` wywołuje przepływ `wf-test-blad.json`, który celowo rzuca błąd, i sprawdza, że przyszedł jeden alarm. Straż działa tylko dla aktywnych przepływów uruchomionych harmonogramem albo webhookiem, nie przy ręcznym uruchomieniu w edytorze.

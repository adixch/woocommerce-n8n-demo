"""Test witryny w Next.js: zmiana w sklepie odświeża gotową stronę produktu. Uruchom: python test-witryna.py
Wymaga działającej witryny (w folderze witryna: npm run build, potem npm run start) i webhooków (python katalog.py --webhooki).
Nie należy do test-wszystko.py, bo jako jedyny potrzebuje Node.js."""
import re
import time
import urllib.error

from sklep import http, pid, ustaw_produkt, wc, wc_json, wp, zamow

WITRYNA = 'http://localhost:3000'
SKU, STRONA = 'POD-006', '/produkt/podstawka-korkowa/'


def na_stronie():
    """Cena i dostępność z danych JSON-LD gotowej strony produktu."""
    html = http(WITRYNA + STRONA)
    return float(re.search(r'"price":"([\d.]+)"', html).group(1)), re.search(r'schema\.org/(InStock|OutOfStock)', html).group(1)


def wyslij_webhooki():
    wp('action-scheduler', 'run')  # WooCommerce wysyła webhooki z kolejki w tle; test nie czeka na jej zwykły przebieg


def czekaj_na_strone(cena, dostepnosc):
    for _ in range(10):
        if na_stronie() == (cena, dostepnosc):
            return
        time.sleep(1)
    raise AssertionError(f'strona pokazuje {na_stronie()}, a sklep już {(cena, dostepnosc)}')


produkt = wc_json('product', 'get', str(pid(SKU)), '--fields=regular_price,stock_quantity')
cena, stan = float(produkt['regular_price']), produkt['stock_quantity']
zamowienie = None
try:
    ustaw_produkt(SKU, regular_price=cena)  # zapis bez zmian: wyrównuje stronę ze sklepem, gdyby przegapiła wcześniejszą zmianę
    wyslij_webhooki()
    czekaj_na_strone(cena, 'InStock')
    ustaw_produkt(SKU, regular_price=cena + 1)
    wyslij_webhooki()
    czekaj_na_strone(cena + 1, 'InStock')
    print('1. zmiana ceny w sklepie: gotowa strona produktu pokazuje nową cenę bez przebudowy')

    zamowienie = zamow(SKU, stan, status='on-hold')  # wstrzymane, żeby przepływ zamówień w n8n go nie ruszał
    wyslij_webhooki()
    czekaj_na_strone(cena + 1, 'OutOfStock')
    print('2. zamówienie wykupiło cały zapas: strona pokazuje brak produktu')

    try:
        http(WITRYNA + '/api/revalidate/', {'id': pid(SKU)})
        raise AssertionError('witryna przyjęła zawiadomienie bez podpisu')
    except urllib.error.HTTPError as blad:
        assert blad.code == 401, blad.code
    print('3. zawiadomienie bez podpisu sklepu: odrzucone (401)')
finally:
    if zamowienie:
        wc('shop_order', 'delete', str(zamowienie), '--force=true')
    ustaw_produkt(SKU, regular_price=cena, stock_quantity=stan)
    wyslij_webhooki()

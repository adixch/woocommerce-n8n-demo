"""Test przepływu hurtowni: zwykły plik, powtórka, urwany plik. Uruchom: python test-hurtownia.py
Na początku przywraca stany i ceny początkowe, więc można go powtarzać."""
import pathlib

from sklep import PRODUKTY, poczta, tresc, uruchom, ustaw_produkt, wc_json, wyczysc_poczte

XML = pathlib.Path('hurtownia/stany.xml')
URWANY = '<oferta><produkt><sku>KUB-001</sku><stan>0</stan><cena_detaliczna>1.00</cena_detaliczna></produkt></oferta>'


def sklep():
    """SKU: (stan, cena) wszystkich produktów sklepu."""
    produkty = wc_json('product', 'list', '--fields=sku,stock_quantity,regular_price')
    return {p['sku']: (p['stock_quantity'], float(p['regular_price'])) for p in produkty}


def wiadomosci():
    """E-maile tego przepływu, od najnowszego (w skrzynce mogą być też e-maile innych przepływów)."""
    return [w for w in poczta() if w['Subject'].startswith('Hurtownia:')]


for sku, (_, stan, cena) in PRODUKTY.items():
    ustaw_produkt(sku, stock_quantity=stan, regular_price=cena)
wyczysc_poczte()
oryginal = XML.read_text(encoding='utf-8')
try:
    uruchom('hurtownia')
    po = sklep()
    assert po['KUB-001'] == (14, 52.0) and po['TAL-002'] == (0, 39.0) and po['DZB-004'] == (6, 129.0), po
    assert po['POD-006'] == (50, 15.0), 'produkt spoza pliku nie może się zmienić'
    (wiadomosc,) = wiadomosci()
    assert wiadomosc['Subject'] == 'Hurtownia: zaktualizowano 5 produktów', wiadomosc['Subject']
    raport = tresc(wiadomosc)
    assert 'W hurtowni, ale nie w sklepie: WAZ-900 Wazon wysoki' in raport and 'WAZ-900' not in po, 'nowy produkt z hurtowni ma trafić do raportu, nie do sklepu'
    print('1. zwykły plik: 5 produktów zaktualizowanych, raport wysłany, nowy produkt z hurtowni tylko zgłoszony')

    uruchom('hurtownia')
    assert sklep() == po and len(wiadomosci()) == 1, wiadomosci()
    print('2. powtórka: nic się nie zmieniło, brak drugiego raportu')

    XML.write_text(URWANY, encoding='utf-8')
    uruchom('hurtownia')
    assert sklep() == po, 'urwany plik zmienił sklep'
    assert wiadomosci()[0]['Subject'] == 'Hurtownia: plik niepełny, sklep bez zmian', wiadomosci()
    print('3. urwany plik: sklep bez zmian, alarm wysłany')
finally:
    XML.write_text(oryginal, encoding='utf-8')

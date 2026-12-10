"""Test dziennego raportu: porównuje treść e-maila ze stanem sklepu. Uruchom: python test-raport.py"""
import re

from sklep import po_przebiegu, poczta, reset_uslug, tresc, uruchom, ustaw_produkt, wc_json, wyczysc_poczte, zamow

# Przygotowanie: jeden produkt z niskim stanem i jedno zamówienie, z którym automat sobie nie poradził.
reset_uslug()
ustaw_produkt('TAL-002', stock_quantity=0)
utkniete = zamow('KUB-001', telefon='')  # bez telefonu przesyłka nie wyjdzie
po_przebiegu('zamowienia', utkniete, '_alarm')
wyczysc_poczte()

uruchom('raport')
(wiadomosc,) = [w for w in poczta() if w['Subject'].startswith('Raport dnia')]
assert re.fullmatch(r'Raport dnia: \d+ zamówie(nie|nia|ń), \d+,\d\d zł', wiadomosc['Subject']), wiadomosc['Subject']
raport = tresc(wiadomosc)

produkty = [p for p in wc_json('product', 'list', '--fields=sku,stock_quantity,manage_stock', '--per_page=100') if p['manage_stock']]
niskie = [p['sku'] for p in produkty if p['stock_quantity'] < 5]
pelne = [p['sku'] for p in produkty if p['stock_quantity'] >= 5]
assert 'TAL-002' in niskie and all(sku in raport for sku in niskie), 'brakuje produktu z niskim stanem'
assert not any(sku in raport for sku in pelne), 'w raporcie jest produkt z pełnym stanem'

w_realizacji = wc_json('shop_order', 'list', '--status=processing', '--fields=id,meta_data')
czekaja = [z['id'] for z in w_realizacji if any(m['key'] == '_alarm' for m in z['meta_data'])]
zamkniete = [z['id'] for z in wc_json('shop_order', 'list', '--status=completed', '--fields=id')]
assert utkniete in czekaja and all(f'zamówienie {nr},' in raport for nr in czekaja), 'brakuje zamówienia czekającego z alarmem'
assert not any(f'zamówienie {nr},' in raport for nr in zamkniete), 'zamknięte zamówienie trafiło na listę czekających'

print(wiadomosc['Subject'])
print(raport)
print(f'\nOK: {len(niskie)} produktów z niskim stanem, {len(czekaja)} zamówień czekających')

"""Test przepływu anulowanie zamówienia -> faktura korygująca -> e-mail. Uruchom: python test-zwrot.py
Tworzy w sklepie pokazowym nowe zamówienia; niczego nie sprząta."""
import json, subprocess, sys, time, urllib.request
from sklep import DC, USLUGI, N8N, MAIL, pid
sys.stdout.reconfigure(encoding='utf-8')
U, N, M = USLUGI, N8N + '/webhook/', MAIL + '/api/v1/messages'
FIL = pid('FIL-005')

def http(url, data=None, method=None):
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers={'Content-Type': 'application/json'}, method=method)
    t = urllib.request.urlopen(r, timeout=60).read().decode('utf-8')
    return json.loads(t) if t.strip().startswith(('{', '[')) else t

def wc(*a):
    return subprocess.run([*DC, 'run', '--rm', 'cli', 'wc', *a, '--user=1'], capture_output=True, text=True, encoding='utf-8').stdout

def meta(i):
    out = wc('shop_order', 'get', str(i), '--format=json')
    return {m['key']: m['value'] for m in json.loads(out[out.index('{'):])['meta_data']}

def czekaj(i, klucz, webhook):
    http(N + webhook, {})
    for _ in range(15):
        time.sleep(2); m = meta(i)
        if klucz in m: return m
    raise AssertionError(f'zamówienie {i}: brak {klucz} po 30 s, meta: {m}')

def oplacone_i_anulowane():
    out = wc('shop_order', 'create', '--status=processing', '--porcelain',
             '--billing=' + json.dumps({'first_name': 'Anna', 'last_name': 'Nowak', 'email': 'anna@example.test', 'phone': '500600700', 'address_1': 'Lipowa 1', 'city': 'Lublin', 'postcode': '20-001'}),
             '--line_items=' + json.dumps([{'product_id': FIL, 'quantity': 1}]), '--meta_data=' + json.dumps([{'key': '_paczkomat', 'value': 'BTO02M'}]))
    i = int(out.strip().split()[-1])
    czekaj(i, '_przesylka_nr', 'zamowienia')
    wc('shop_order', 'update', str(i), '--status=cancelled')
    return i

tematy = lambda: [m['Subject'] for m in http(M)['messages']]
korekty = lambda: [f for f in http(U + '/_stan')['faktury'] if f['kind'] == 'correction']

http(U + '/_reset', {}); http(M, method='DELETE')

a = oplacone_i_anulowane()
m = czekaj(a, '_korekta_nr', 'zwroty'); k = korekty()
assert len(k) == 1 and k[0]['from_invoice_id'] == int(m['_faktura_id']) and k[0]['price_gross'] == -59.0  # cena FIL-005 jest taka sama w sklepie i w pliku hurtowni and m['_korekta_nr'].startswith('FK'), (k, m)
time.sleep(2); assert tematy().count(f'Zamówienie {a}: korekta faktury') == 1, tematy()
print(f'1. anulowane zamówienie {a}: korekta {m["_korekta_nr"]} do faktury {m["_faktura_nr"]} na -59,00 zł, e-mail do klienta')

http(N + 'zwroty', {}); time.sleep(6)
assert len(korekty()) == 1 and tematy().count(f'Zamówienie {a}: korekta faktury') == 1
print('2. kolejny przebieg: bez drugiej korekty i bez drugiego e-maila')

b = oplacone_i_anulowane()
http(U + '/_awaria', {'faktury': True})
m = czekaj(b, '_alarm_korekta', 'zwroty'); http(N + 'zwroty', {}); time.sleep(6)
assert '_korekta_nr' not in meta(b) and len(korekty()) == 1 and tematy().count(f'Zamówienie {b}: korekta faktury wymaga pomocy') == 1, tematy()
http(U + '/_awaria', {'faktury': False})
m = czekaj(b, '_korekta_nr', 'zwroty')
assert len(korekty()) == 2
print(f'3. awaria programu do faktur: jeden alarm mimo dwóch prób, po naprawie korekta {m["_korekta_nr"]}')

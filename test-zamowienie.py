"""Test przepływu zamówienie -> faktura -> przesyłka -> e-mail. Uruchom: python test-zamowienie.py
Tworzy w sklepie pokazowym nowe zamówienia; niczego nie sprząta."""
import json, subprocess, sys, time, urllib.request
from sklep import DC, USLUGI, N8N as _N, MAIL, pid
sys.stdout.reconfigure(encoding='utf-8')
U, N, M = USLUGI, _N + '/webhook/zamowienia', MAIL + '/api/v1/messages'
MISKA = pid('MIS-003')
from sklep import wp as _wp
CENA = float(_wp('wc', 'product', 'get', str(MISKA), '--user=1', '--field=regular_price').strip().split()[-1])

def http(url, data=None, method=None):
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers={'Content-Type': 'application/json'}, method=method)
    t = urllib.request.urlopen(r, timeout=60).read().decode('utf-8')
    return json.loads(t) if t.strip().startswith(('{', '[')) else t

def wc(*a):
    out = subprocess.run([*DC, 'run', '--rm', 'cli', 'wc', *a, '--user=1'], capture_output=True, text=True, encoding='utf-8').stdout
    return out

def zamow(telefon='500600700', paczkomat='BTO02M'):
    out = wc('shop_order', 'create', '--status=processing', '--porcelain',
             '--billing=' + json.dumps({'first_name': 'Anna', 'last_name': 'Nowak', 'email': 'anna@example.test', 'phone': telefon, 'address_1': 'Lipowa 1', 'city': 'Lublin', 'postcode': '20-001'}),
             '--line_items=' + json.dumps([{'product_id': MISKA, 'quantity': 2}]),
             '--meta_data=' + json.dumps([{'key': '_paczkomat', 'value': paczkomat}] if paczkomat else []))
    return int(out.strip().split()[-1])

def zamowienie(i):
    out = wc('shop_order', 'get', str(i), '--format=json')
    o = json.loads(out[out.index('{'):])
    return o['status'], {m['key']: m['value'] for m in o['meta_data']}

def przebieg(i, czekaj_na=None):
    http(N, {})
    for _ in range(15):
        time.sleep(2); s = zamowienie(i)
        if czekaj_na is None or czekaj_na(s): return s
    return s

tematy = lambda: [m['Subject'] for m in http(M)['messages']]
stan = lambda: http(U + '/_stan')

http(U + '/_reset', {}); http(M, method='DELETE')

a = zamow()
st, meta = przebieg(a, lambda s: s[0] == 'completed')
assert st == 'completed' and meta.get('_faktura_nr') and meta.get('_przesylka_nr'), (st, meta)
s = stan(); assert len(s['faktury']) == 1 and len(s['przesylki']) == 1 and s['faktury'][0]['price_gross'] == 2 * CENA, s
assert tematy() == [f'Zamówienie {a}: faktura i numer przesyłki'], tematy()
print(f'1. zwykłe zamówienie {a}: faktura {meta["_faktura_nr"]}, przesyłka {meta["_przesylka_nr"]}, e-mail do klienta')

http(N, {}); time.sleep(6); s = stan()
assert len(s['faktury']) == 1 and len(s['przesylki']) == 1 and len(tematy()) == 1
print('2. kolejny przebieg: bez duplikatów')

http(U + '/_awaria', {'faktury': True}); b = zamow()
st, meta = przebieg(b, lambda s: '_alarm' in s[1])
assert st == 'processing' and '_faktura_nr' not in meta and meta.get('_alarm'), (st, meta)
http(N, {}); time.sleep(6)
assert tematy().count(f'Zamówienie {b}: automat potrzebuje pomocy') == 1, tematy()
print(f'3. awaria programu do faktur: zamówienie {b} czeka, jeden alarm mimo dwóch prób')

http(U + '/_awaria', {'faktury': False, 'kurier': True})
st, meta = przebieg(b, lambda s: '_faktura_nr' in s[1])
assert st == 'processing' and meta.get('_faktura_nr') and '_przesylka_nr' not in meta, (st, meta)
http(U + '/_awaria', {'kurier': False})
st, meta = przebieg(b, lambda s: s[0] == 'completed')
s = stan(); assert st == 'completed' and len(s['faktury']) == 2 and len(s['przesylki']) == 2, (st, s)
print(f'4. awaria kuriera po wystawieniu faktury: po naprawie zamówienie {b} dokończone, faktura tylko jedna')

c = zamow(telefon='')
st, meta = przebieg(c, lambda s: '_alarm' in s[1])
assert st == 'processing' and meta.get('_faktura_nr') and meta.get('_alarm'), (st, meta)
print(f'5. zamówienie {c} bez telefonu: faktura jest, przesyłka wstrzymana, alarm do właściciela')

import threading
d = zamow(); przed = stan()
ts = [threading.Thread(target=http, args=(N, {})) for _ in range(2)]
[t.start() for t in ts]; [t.join() for t in ts]
for _ in range(15):
    time.sleep(2)
    if zamowienie(d)[0] == 'completed': break
time.sleep(6)  # drugi przebieg czeka w kolejce n8n; dajemy mu czas na ewentualny fałszywy alarm
s = stan()
assert zamowienie(d)[0] == 'completed' and len(s['faktury']) == len(przed['faktury']) + 1 and len(s['przesylki']) == len(przed['przesylki']) + 1, s
assert tematy().count(f'Zamówienie {d}: automat potrzebuje pomocy') == 0 and tematy().count(f'Zamówienie {d}: faktura i numer przesyłki') == 1, tematy()
print(f'6. dwa przebiegi naraz: zamówienie {d} obsłużone raz, bez fałszywego alarmu')

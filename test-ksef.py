"""Test przepływu KSeF: numer KSeF faktury trafia do zamówienia. Uruchom: python test-ksef.py
Wymaga działających kontenerów i aktywnych przepływów demoZamowienie1 i demoKsef1."""
import json, re, subprocess, sys, time, urllib.request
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

def oplacone():
    out = wc('shop_order', 'create', '--status=processing', '--porcelain',
             '--billing=' + json.dumps({'first_name': 'Anna', 'last_name': 'Nowak', 'email': 'anna@example.test', 'phone': '500600700', 'address_1': 'Lipowa 1', 'city': 'Lublin', 'postcode': '20-001'}),
             '--line_items=' + json.dumps([{'product_id': FIL, 'quantity': 1}]), '--meta_data=' + json.dumps([{'key': '_paczkomat', 'value': 'BTO02M'}]))
    i = int(out.strip().split()[-1])
    czekaj(i, '_przesylka_nr', 'zamowienia')
    return i

tematy = lambda: [m['Subject'] for m in http(M)['messages']]
faktura = lambda i: next(f for f in http(U + '/_stan')['faktury'] if f['id'] == int(meta(i)['_faktura_id']))

http(U + '/_reset', {}); http(M, method='DELETE')

a = oplacone()
m = czekaj(a, '_ksef_nr', 'ksef')  # faktura ma najpierw status "processing"; automat czeka, aż dostanie numer
assert re.fullmatch(r'\d{10}-\d{8}-[A-Z0-9]{12}', m['_ksef_nr']) and faktura(a)['gov_id'] == m['_ksef_nr'] and '_alarm_ksef' not in m, m
print(f'1. zamówienie {a}: faktura {m["_faktura_nr"]} dostała numer KSeF {m["_ksef_nr"]}, zapisany w zamówieniu')

http(N + 'ksef', {}); time.sleep(6)
# tylko to zamówienie: po /_reset starsze zamówienia nie mają już faktur w atrapie i automat słusznie o nich alarmuje
assert tematy().count(f'Zamówienie {a}: faktura bez numeru KSeF') == 0, tematy()
print('2. kolejny przebieg: nic do zrobienia, żadnego alarmu')

http(U + '/_awaria', {'ksef': True})
b = oplacone()
time.sleep(4)  # dłużej niż czas wysyłki w atrapie, żeby status zmienił się na server_error
m = czekaj(b, '_alarm_ksef', 'ksef'); http(N + 'ksef', {}); time.sleep(6)
assert '_ksef_nr' not in meta(b) and tematy().count(f'Zamówienie {b}: faktura bez numeru KSeF') == 1, tematy()
http(U + '/_awaria', {'ksef': False})
m = czekaj(b, '_ksef_nr', 'ksef')
print(f'3. awaria KSeF: jeden alarm mimo dwóch prób, po naprawie numer {m["_ksef_nr"]}')

http(U + '/_awaria', {'ksefDemo': True})  # konto podłączone do KSeF w trybie testowym: statusy demo_processing, demo_ok
c = oplacone()
m = czekaj(c, '_ksef_nr', 'ksef')
assert faktura(c)['gov_status'] == 'demo_ok' and '_alarm_ksef' not in m and tematy().count(f'Zamówienie {c}: faktura bez numeru KSeF') == 0, (faktura(c), tematy())
http(U + '/_awaria', {'ksefDemo': False})
print(f'4. tryb testowy KSeF (statusy demo_): numer {m["_ksef_nr"]} zapisany, bez fałszywego alarmu')

# Statusy, przy których numeru (jeszcze) nie będzie, a alarm byłby fałszywy: faktura niewysłana do KSeF (gov_status null,
# np. dla osoby prywatnej przy wysyłce tylko dla firm) i faktura wystawiona w trybie offline, czekająca na przekazanie.
for st in ('brak', 'offline'):
    http(U + '/_awaria', {'ksefStatus': st})
    d = oplacone()
    http(N + 'ksef', {}); time.sleep(6)
    m = meta(d)
    assert '_ksef_nr' not in m and '_alarm_ksef' not in m and tematy().count(f'Zamówienie {d}: faktura bez numeru KSeF') == 0, (st, faktura(d), tematy())
    http(U + '/_awaria', {'ksefStatus': ''})
    m = czekaj(d, '_ksef_nr', 'ksef')
print(f'5. faktura poza KSeF albo w trybie offline: bez alarmu, a gdy numer w końcu przyjdzie ({m["_ksef_nr"]}), trafia do zamówienia')

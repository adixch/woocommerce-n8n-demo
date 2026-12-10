"""Test dziennego raportu: porównuje treść e-maila ze stanem sklepu. Uruchom: python test-raport.py"""
import json, re, subprocess, sys, time, urllib.request
from sklep import DC, N8N, MAIL
sys.stdout.reconfigure(encoding='utf-8')
M = MAIL + '/api/v1/'
get = lambda u: json.loads(urllib.request.urlopen(u, timeout=60).read().decode('utf-8'))
def wc(*a):
    out = subprocess.run([*DC, 'run', '--rm', 'cli', 'wc', *a, '--user=1', '--format=json'], capture_output=True, text=True, encoding='utf-8').stdout
    return json.loads(out[out.index('['):])

urllib.request.urlopen(urllib.request.Request(M + 'messages', method='DELETE'))
urllib.request.urlopen(urllib.request.Request(N8N + '/webhook/raport', data=b'{}', headers={'Content-Type': 'application/json'}, method='POST'), timeout=60).read()
time.sleep(1)
m = get(M + 'messages')['messages']
assert len(m) == 1 and re.fullmatch(r'Raport dnia: \d+ zamówie(nie|nia|ń), \d+,\d\d zł', m[0]['Subject']), [x['Subject'] for x in m]
tresc = get(M + 'message/' + m[0]['ID'])['Text']

niskie = [p for p in wc('product', 'list', '--fields=sku,stock_quantity,manage_stock', '--per_page=100') if p['manage_stock'] and p['stock_quantity'] < 5]
pelne = [p for p in wc('product', 'list', '--fields=sku,stock_quantity,manage_stock', '--per_page=100') if p['manage_stock'] and p['stock_quantity'] >= 5]
assert niskie and all(p['sku'] in tresc for p in niskie), 'brakuje produktu z niskim stanem'
assert not any(p['sku'] in tresc for p in pelne), 'w raporcie jest produkt z pełnym stanem'
czekaja = [o['id'] for o in wc('shop_order', 'list', '--status=processing', '--fields=id,meta_data') if any(x['key'] == '_alarm' for x in o['meta_data'])]
zamkniete = [o['id'] for o in wc('shop_order', 'list', '--status=completed', '--fields=id')]
assert all(f'zamówienie {i},' in tresc for i in czekaja), 'brakuje zamówienia czekającego z alarmem'
assert not any(f'zamówienie {i},' in tresc for i in zamkniete), 'zamknięte zamówienie trafiło na listę czekających'
print(m[0]['Subject']); print(tresc); print(f'\nOK: {len(niskie)} produktów z niskim stanem, {len(czekaja)} zamówień czekających')

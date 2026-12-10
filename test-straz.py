"""Test straży: nieobsłużony błąd w dowolnym przepływie -> jeden e-mail do właściciela. Uruchom: python test-straz.py"""
import json, sys, time, urllib.request
from sklep import N8N, MAIL
sys.stdout.reconfigure(encoding='utf-8')
M = MAIL + '/api/v1/'
get = lambda u: json.loads(urllib.request.urlopen(u, timeout=60).read().decode('utf-8'))
urllib.request.urlopen(urllib.request.Request(M + 'messages', method='DELETE'))
urllib.request.urlopen(urllib.request.Request(N8N + '/webhook/test-blad', data=b'{}', headers={'Content-Type': 'application/json'}, method='POST'), timeout=60).read()
for _ in range(10):
    time.sleep(2); m = get(M + 'messages')['messages']
    if m: break
assert len(m) == 1 and m[0]['Subject'] == 'Automat „Test strazy (celowy blad)” zatrzymał się na błędzie', [x['Subject'] for x in m]
t = get(M + 'message/' + m[0]['ID'])['Text']
assert 'Krok: Celowy blad' in t and 'Celowy błąd do testu straży' in t and '/executions/' in t, t
print(t.strip()); print('\nOK: straż wysłała jeden alarm z nazwą przepływu, krokiem, błędem i adresem wykonania')

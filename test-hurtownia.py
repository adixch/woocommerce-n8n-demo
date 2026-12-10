"""Test przepływu hurtowni: zwykły plik, powtórka, urwany plik. Uruchom: python test-hurtownia.py"""
import json, subprocess, sys, time, urllib.request, pathlib
from sklep import DC, N8N, MAIL
sys.stdout.reconfigure(encoding='utf-8')
XML = pathlib.Path(__file__).with_name('hurtownia') / 'stany.xml'

def run():
    r = urllib.request.Request(N8N + '/webhook/hurtownia', data=b'{}', headers={'Content-Type': 'application/json'}, method='POST')
    urllib.request.urlopen(r, timeout=60).read(); time.sleep(1)

def sklep():
    out = subprocess.run([*DC, 'run', '--rm', 'cli', 'wc', 'product', 'list', '--user=1', '--fields=sku,stock_quantity,regular_price', '--format=json'],
                         capture_output=True, text=True, encoding='utf-8').stdout
    return {p['sku']: (p['stock_quantity'], float(p['regular_price'])) for p in json.loads(out[out.index('['):])}

def poczta():
    return [m['Subject'] for m in json.load(urllib.request.urlopen(MAIL + '/api/v1/messages'))['messages']]

urllib.request.urlopen(urllib.request.Request(MAIL + '/api/v1/messages', method='DELETE'))
oryginal = XML.read_text(encoding='utf-8')
try:
    run(); s = sklep()
    assert s['KUB-001'] == (14, 52.0) and s['TAL-002'] == (0, 39.0) and s['DZB-004'] == (6, 129.0), s
    assert s['POD-006'] == (50, 15.0), 'produkt spoza pliku nie może się zmienić'
    assert poczta() == ['Hurtownia: zaktualizowano 5 produktów'], poczta()
    m = json.load(urllib.request.urlopen(MAIL + '/api/v1/messages'))['messages'][0]
    tresc = json.load(urllib.request.urlopen(MAIL + '/api/v1/message/' + m['ID']))['Text']
    assert 'W hurtowni, ale nie w sklepie: WAZ-900 Wazon wysoki' in tresc and 'WAZ-900' not in s, 'nowy produkt z hurtowni ma trafić do raportu, nie do sklepu'
    print('1. zwykły plik: 5 produktów zaktualizowanych, raport wysłany, nowy produkt z hurtowni tylko zgłoszony')
    run(); assert sklep() == s and len(poczta()) == 1
    print('2. powtórka: nic się nie zmieniło, brak drugiego raportu')
    XML.write_text('<oferta><produkt><sku>KUB-001</sku><stan>0</stan><cena_detaliczna>1.00</cena_detaliczna></produkt></oferta>', encoding='utf-8')
    run(); assert sklep() == s, 'urwany plik zmienił sklep'
    assert poczta()[0] == 'Hurtownia: plik niepełny, sklep bez zmian', poczta()
    print('3. urwany plik: sklep bez zmian, alarm wysłany')
finally:
    XML.write_text(oryginal, encoding='utf-8')

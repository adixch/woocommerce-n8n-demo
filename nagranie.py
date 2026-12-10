"""Nagrywa krótki film z działającego łańcucha zamówienia (do strony). Uruchom: python nagranie.py pl   albo   python nagranie.py en"""
import json, subprocess, sys, time, urllib.request, pathlib, shutil
from playwright.sync_api import sync_playwright
from sklep import pid
sys.stdout.reconfigure(encoding='utf-8')
EN = sys.argv[1:] == ['en']
PLIK = 'demo-order' if EN else 'demo-zamowienie'
T = dict(zip(range(1, 8), [
    '1. Invoicing and courier systems: still empty', '2. A customer places order {nr} in the store', '3. The invoice issued itself, the parcel is registered',
    '4. The invoice, with the order items and its KSeF number', '5. The customer got an e-mail with the tracking number and the invoice',
    '6. The order gets cancelled: a corrective invoice issues itself', '7. The corrective invoice brings the order down to zero'] if EN else [
    '1. Program do faktur i kurier: jeszcze pusto', '2. Klientka składa zamówienie {nr} w sklepie', '3. Faktura wystawiła się sama, przesyłka nadana',
    '4. Faktura z pozycjami z zamówienia i numerem KSeF', '5. Klientka dostała e-mail z numerem przesyłki i fakturą',
    '6. Zamówienie zostaje anulowane: faktura korygująca wystawia się sama', '7. Korekta sprowadza zamówienie do zera']))
U, N, M = 'http://localhost:8090', 'http://localhost:5678/webhook/', 'http://localhost:8025'
post = lambda u, d=None, m='POST': urllib.request.urlopen(urllib.request.Request(u, data=json.dumps(d or {}).encode(), headers={'Content-Type': 'application/json'}, method=m), timeout=60).read()
wc = lambda *a: subprocess.run(['docker', 'compose', 'run', '--rm', 'cli', 'wc', 'shop_order', *a, '--user=1'], capture_output=True, text=True).stdout
NAPIS = """t => { let d = document.getElementById('napis') || document.body.appendChild(Object.assign(document.createElement('div'), {id: 'napis'}));
  d.style.cssText = 'position:fixed;left:0;right:0;top:0;z-index:99999;background:#0d0e12;color:#ecebe5;font:600 26px/1.3 system-ui,sans-serif;padding:20px 32px;border-bottom:3px solid #ffa36c';
  document.body.style.marginTop = '96px';  // napis u góry: na dole zasłaniałby go pasek odtwarzacza przy pauzie i na plakacie
  d.textContent = t; }"""

post(U + '/_reset'); post(M + '/api/v1/messages', m='DELETE')
out = pathlib.Path('nagranie-tmp'); shutil.rmtree(out, ignore_errors=True)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel='msedge')
    ctx = b.new_context(viewport={'width': 1280, 'height': 720}, record_video_dir=str(out), record_video_size={'width': 1280, 'height': 720})
    pg = ctx.new_page()
    napis = lambda n, sek, **kw: (pg.wait_for_timeout(400), pg.evaluate(NAPIS, T[n].format(**kw)), pg.wait_for_timeout(int(sek * 1000)))
    pg.goto(U); napis(1, 3)
    nr = wc('create', '--status=processing', '--porcelain',
        '--billing=' + json.dumps({'first_name': 'Anna', 'last_name': 'Nowak', 'email': 'anna@example.test', 'phone': '500600700', 'address_1': 'Lipowa 1', 'city': 'Lublin', 'postcode': '20-001'}),
        '--line_items=' + json.dumps([{'product_id': pid('FIL-005'), 'quantity': 2}]), '--meta_data=' + json.dumps([{'key': '_paczkomat', 'value': 'BTO02M'}])).strip().split()[-1]
    napis(2, 2, nr=nr)
    post(N + 'zamowienia'); time.sleep(6)
    pg.goto(U); napis(3, 4)
    pg.click('table a'); napis(4, 3.5)
    post(N + 'ksef')  # zapis numeru KSeF w zamówieniu; atrapa pokazuje numer sama po 3 s od wystawienia
    pg.goto(M); pg.wait_for_timeout(600); pg.click('.message, [href*="/view/"]'); napis(5, 4)
    wc('update', nr, '--status=cancelled'); post(N + 'zwroty'); time.sleep(6)
    pg.goto(U); napis(6, 4)
    pg.click('table a >> nth=1'); napis(7, 4)
    ctx.close(); b.close()
src = next(out.glob('*.webm'))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '28', '-movflags', '+faststart', '-an', PLIK + '.mp4'], check=True)
shutil.rmtree(out)
d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', PLIK + '.mp4'], capture_output=True, text=True).stdout)
print('ok', PLIK, round(d), 's', pathlib.Path(PLIK + '.mp4').stat().st_size // 1024, 'KB')

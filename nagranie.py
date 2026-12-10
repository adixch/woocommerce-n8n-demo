"""Nagrywa krótki film z działającego łańcucha zamówienia. Uruchom: python nagranie.py pl   albo   python nagranie.py en
Wymaga Playwrighta, przeglądarki Microsoft Edge i ffmpeg."""
import pathlib
import shutil
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

from sklep import MAIL, USLUGI, reset_uslug, uruchom, wc, wyczysc_poczte, zamow

EN = sys.argv[1:] == ['en']
PLIK = 'demo-order.mp4' if EN else 'demo-zamowienie.mp4'
NAPISY = [
    '1. Invoicing and courier systems: still empty',
    '2. A customer places order {nr} in the store',
    '3. The invoice issued itself, the parcel is registered',
    '4. The invoice, with the order items and its KSeF number',
    '5. The customer got an e-mail with the tracking number and the invoice',
    '6. The order gets cancelled: a corrective invoice issues itself',
    '7. The corrective invoice brings the order down to zero',
] if EN else [
    '1. Program do faktur i kurier: jeszcze pusto',
    '2. Klientka składa zamówienie {nr} w sklepie',
    '3. Faktura wystawiła się sama, przesyłka nadana',
    '4. Faktura z pozycjami z zamówienia i numerem KSeF',
    '5. Klientka dostała e-mail z numerem przesyłki i fakturą',
    '6. Zamówienie zostaje anulowane: faktura korygująca wystawia się sama',
    '7. Korekta sprowadza zamówienie do zera',
]
# Napis u góry strony: na dole zasłaniałby go pasek odtwarzacza przy pauzie i na plakacie filmu.
POKAZ_NAPIS = """tekst => {
  const pasek = document.getElementById('napis') || document.body.appendChild(Object.assign(document.createElement('div'), { id: 'napis' }));
  pasek.style.cssText = 'position:fixed;left:0;right:0;top:0;z-index:99999;background:#0d0e12;color:#ecebe5;font:600 26px/1.3 system-ui,sans-serif;padding:20px 32px;border-bottom:3px solid #ffa36c';
  document.body.style.marginTop = '96px';
  pasek.textContent = tekst;
}"""
PRZEBIEG = 6  # sekundy: z zapasem tyle trwa jeden przebieg przepływu

reset_uslug()
wyczysc_poczte()
klatki = pathlib.Path('nagranie-tmp')
shutil.rmtree(klatki, ignore_errors=True)

with sync_playwright() as playwright:
    przegladarka = playwright.chromium.launch(channel='msedge')
    ekran = {'width': 1280, 'height': 720}
    kontekst = przegladarka.new_context(viewport=ekran, record_video_dir=str(klatki), record_video_size=ekran)
    strona = kontekst.new_page()

    def napis(numer, sekundy, **dane):
        strona.wait_for_timeout(400)
        strona.evaluate(POKAZ_NAPIS, NAPISY[numer - 1].format(**dane))
        strona.wait_for_timeout(int(sekundy * 1000))

    strona.goto(USLUGI)
    napis(1, 3)
    nr = zamow('FIL-005', 2)
    napis(2, 2, nr=nr)
    uruchom('zamowienia')
    time.sleep(PRZEBIEG)
    strona.goto(USLUGI)
    napis(3, 4)
    strona.click('table a')
    napis(4, 3.5)
    uruchom('ksef')  # zapis numeru KSeF w zamówieniu; atrapa pokazuje numer sama po 3 s od wystawienia faktury
    strona.goto(MAIL)
    strona.wait_for_timeout(600)
    strona.click('.message, [href*="/view/"]')
    napis(5, 4)
    wc('shop_order', 'update', str(nr), '--status=cancelled')
    uruchom('zwroty')
    time.sleep(PRZEBIEG)
    strona.goto(USLUGI)
    napis(6, 4)
    strona.click('table a >> nth=1')
    napis(7, 4)
    kontekst.close()
    przegladarka.close()

subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(next(klatki.glob('*.webm'))), '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                '-crf', '28', '-movflags', '+faststart', '-an', PLIK], check=True)
shutil.rmtree(klatki)
print('ok', PLIK, pathlib.Path(PLIK).stat().st_size // 1024, 'KB')

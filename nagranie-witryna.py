"""Nagrywa krótki film: zmiana ceny w panelu WordPressa pojawia się na gotowej stronie witryny. Uruchom: python nagranie-witryna.py
Wymaga działającej witryny i webhooków (jak test-witryna.py) oraz Playwrighta, przeglądarki Microsoft Edge i ffmpeg.
Film i plakat trafiają do witryna/public/pokaz; pokazuje je kopia statyczna, która sama odświeżać się nie może."""
import json
import pathlib
import shutil
import subprocess
import time

from playwright.sync_api import sync_playwright

from sklep import SKLEP, http, pid, ustaw_produkt, wc_json, wp

WITRYNA = 'http://localhost:3000'
SKU, STRONA = 'KUB-001', '/produkt/kubek-ceramiczny/'
FILM = pathlib.Path('witryna/public/pokaz/zmiana-ceny.mp4')
# Ten sam pasek z napisem co w nagranie.py. W panelu WordPressa zasłania jego własny górny pasek.
POKAZ_NAPIS = """tekst => {
  const pasek = document.getElementById('napis') || document.body.appendChild(Object.assign(document.createElement('div'), { id: 'napis' }));
  pasek.style.cssText = 'position:fixed;left:0;right:0;top:0;z-index:999999;background:#0d0e12;color:#ecebe5;font:600 26px/1.3 system-ui,sans-serif;padding:20px 32px;border-bottom:3px solid #ffa36c';
  document.body.style.marginTop = '96px';
  pasek.textContent = tekst;
}"""


def zl(kwota):
    return f'{kwota:.2f} zł'.replace('.', ',')


stara = float(wc_json('product', 'get', str(pid(SKU)), '--fields=regular_price')['regular_price'])
nowa = stara - 3
# Sesja administratora prosto z wp-cli: skrypt nie zna hasła i film nie pokazuje logowania.
ciastka = [dict(zip(('name', 'value'), wiersz.split('=', 1)), url=SKLEP) for wiersz in wp('eval', '''
    foreach ([[AUTH_COOKIE, "auth"], [LOGGED_IN_COOKIE, "logged_in"]] as [$nazwa, $rodzaj])
        echo $nazwa, "=", wp_generate_auth_cookie(1, time() + 600, $rodzaj), "\\n";''').split()]
klatki = pathlib.Path('nagranie-tmp')
shutil.rmtree(klatki, ignore_errors=True)

try:
    with sync_playwright() as playwright:
        przegladarka = playwright.chromium.launch(channel='msedge')
        ekran = {'width': 1280, 'height': 720}
        kontekst = przegladarka.new_context(viewport=ekran, record_video_dir=str(klatki), record_video_size=ekran)
        kontekst.add_cookies(ciastka)
        # Pasek wraca po każdym załadowaniu strony, także po zapisie w panelu.
        kontekst.add_init_script(f"addEventListener('DOMContentLoaded', () => ({POKAZ_NAPIS})(window.napisFilmu))")
        start = time.time()
        strona = kontekst.new_page()
        # Rozgrzewka poza filmem: pierwsza klatka nagrania bywa pomniejszona i zostaje na ekranie, dopóki obraz się nie zmieni.
        strona.goto(WITRYNA + STRONA)

        def scena(tekst, adres):
            strona.add_init_script(f'window.napisFilmu = {json.dumps(tekst)}')  # obowiązuje do następnej sceny, także po przeładowaniu
            strona.goto(adres)

        scena(f'1. Witryna sklepu w Next.js: kubek kosztuje {zl(stara)}', WITRYNA + STRONA)
        poczatek = time.time() - start  # film zaczyna się tutaj, po rozgrzewce
        strona.wait_for_timeout(3500)

        scena('2. Właściciel zmienia cenę w zwykłym panelu WordPressa', f'{SKLEP}/wp-admin/post.php?post={pid(SKU)}&action=edit')
        pole = strona.locator('#_regular_price')
        pole.evaluate('pole => { pole.scrollIntoView({ block: "center" }); pole.style.outline = "4px solid #ffa36c"; }')
        strona.wait_for_timeout(1500)
        pole.fill('')
        pole.press_sequentially(f'{nowa:g}', delay=300)
        strona.wait_for_timeout(1200)
        strona.click('#publish')
        strona.wait_for_selector('#message')  # „Product updated” po przeładowaniu strony
        strona.wait_for_timeout(1500)

        scena(f'3. Ta sama strona chwilę później: {zl(nowa)}, bez przebudowy witryny', WITRYNA + STRONA)
        strona.wait_for_timeout(4500)
        dlugosc = time.time() - start - poczatek
        kontekst.close()
        przegladarka.close()
finally:
    ustaw_produkt(SKU, regular_price=f'{stara:g}')
    http(WITRYNA + STRONA)  # odświeżona strona trafia na dysk, jak na końcu test-witryna.py

FILM.parent.mkdir(parents=True, exist_ok=True)
# -ss pomija rozgrzewkę. -t: Playwright dokleja na końcu powtórzoną ostatnią klatkę, więc film kończymy tam, gdzie skończył się pokaz
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(next(klatki.glob('*.webm'))), '-ss', f'{poczatek:.2f}', '-t', f'{dlugosc:.2f}', '-c:v', 'libx264',
                '-pix_fmt', 'yuv420p', '-crf', '28', '-movflags', '+faststart', '-an', str(FILM)], check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '2', '-i', str(FILM), '-frames:v', '1', str(FILM.with_suffix('.webp'))], check=True)
shutil.rmtree(klatki)
print('ok', FILM, FILM.stat().st_size // 1024, 'KB,', f'{dlugosc:.0f} s')

"""Stawia pokaz od zera na czystych wolumenach: sklep, produkty, dane dostępowe n8n, przepływy. Uruchom: python przygotuj.py
Na sklepie, który jest już zainstalowany, niczego nie rusza i kończy pracę."""
import glob
import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

from katalog import uzupelnij
from sklep import DC, N8N, PRODUKTY, SKLEP, wc, wp


def dc(*args):
    """Polecenie docker compose; przerywa skrypt, gdy się nie powiedzie."""
    wynik = subprocess.run([*DC, *args], capture_output=True, text=True, encoding='utf-8')
    if wynik.returncode:
        raise SystemExit(f'docker compose {" ".join(args[:3])}: {(wynik.stderr or wynik.stdout).strip()[-400:]}')
    return wynik.stdout


def n8n(*args):
    return dc('exec', '-T', 'n8n', 'n8n', *args)


def importuj(co, plik):
    if 'uccess' not in n8n(f'import:{co}', f'--input=/tmp/{plik}'):
        raise SystemExit(f'n8n nie potwierdził importu pliku {plik}')


def czekaj_na(url, sek=180):
    for _ in range(sek // 3):
        try:
            urllib.request.urlopen(url, timeout=5)
            return
        except urllib.error.HTTPError:
            return  # serwer odpowiada, choćby błędem
        except OSError:
            time.sleep(3)
    raise SystemExit(f'{url} nie odpowiada po {sek} s')


dc('up', '-d')
czekaj_na(SKLEP)
czekaj_na(N8N + '/healthz')
if subprocess.run([*DC, 'run', '--rm', 'cli', 'core', 'is-installed'], capture_output=True).returncode == 0:
    raise SystemExit('Sklep jest już zainstalowany. Ten skrypt działa tylko na czystych wolumenach.')

print('1. WordPress i WooCommerce', flush=True)
wp('core', 'install', f'--url={SKLEP}', '--title=Sklep pokazowy', '--admin_user=demo', '--admin_password=demo-lokalne',
   '--admin_email=demo@example.test', '--skip-email', check=True)
wp('config', 'set', 'WP_ENVIRONMENT_TYPE', 'local', check=True)  # hasła aplikacji po HTTP działają tylko w środowisku lokalnym
wp('language', 'core', 'install', 'pl_PL', '--activate')
# Przyjazne adresy (/wp-json) i przekazanie nagłówka Authorization; got_rewrite, bo wp-cli nie widzi modułów Apache
wp('eval', "add_filter('got_rewrite','__return_true'); require_once ABSPATH.'wp-admin/includes/misc.php';"
   " require_once ABSPATH.'wp-admin/includes/file.php'; global $wp_rewrite;"
   " $wp_rewrite->set_permalink_structure('/%postname%/'); flush_rewrite_rules(true);", check=True)
wp('plugin', 'install', 'woocommerce', '--activate', check=True)
wp('option', 'update', 'woocommerce_currency', 'PLN')
wp('option', 'update', 'woocommerce_onboarding_profile', '{"skipped":true}', '--format=json')
for sku, (nazwa, stan, cena) in PRODUKTY.items():
    wc('product', 'create', f'--name={nazwa}', f'--sku={sku}', f'--regular_price={cena}', '--manage_stock=true', f'--stock_quantity={stan}', check=True)
uzupelnij()  # kategorie, opisy i zdjęcia, z których korzysta witryna w Next.js

print('2. Dane dostępowe w n8n', flush=True)
haslo_aplikacji = wp('user', 'application-password', 'create', '1', 'demo-n8n', '--porcelain', check=True).split()[-1]
dane = [
    {'id': 'woodemo1', 'name': 'Sklep demo (haslo aplikacji)', 'type': 'httpBasicAuth', 'data': {'user': 'demo', 'password': haslo_aplikacji}},
    {'id': 'mailpit1', 'name': 'Skrzynka testowa (Mailpit)', 'type': 'smtp',
     'data': {'user': 'demo', 'password': 'demo', 'host': 'mailpit', 'port': 1025, 'secure': False}},
    # token, którym system sklepu przedstawia się przepływowi zapytań; jawny jak reszta haseł pokazu
    {'id': 'zapytania1', 'name': 'Zapytania: token systemu sklepu', 'type': 'httpHeaderAuth', 'data': {'name': 'X-Sklep-Token', 'value': 'demo-token'}},
]
with tempfile.TemporaryDirectory() as tymczasowy:  # plik z hasłem żyje tylko chwilę i nie trafia do folderu projektu
    plik = os.path.join(tymczasowy, 'dane.json')
    with open(plik, 'w', encoding='utf-8') as f:
        json.dump(dane, f)
    dc('cp', plik, 'n8n:/tmp/dane.json')
importuj('credentials', 'dane.json')
dc('exec', '-T', '-u', 'root', 'n8n', 'rm', '-f', '/tmp/dane.json')

print('3. Przepływy', flush=True)
pliki = ['wf-straz.json', *sorted(set(glob.glob('wf-*.json')) - {'wf-straz.json'})]  # straż pierwsza, bo reszta się do niej odwołuje
for plik in pliki:
    dc('cp', plik, f'n8n:/tmp/{plik}')
    importuj('workflow', plik)
for plik in pliki:
    with open(plik, encoding='utf-8') as f:
        for przeplyw in json.load(f):
            n8n('publish:workflow', f'--id={przeplyw["id"]}')
dc('restart', 'n8n')
time.sleep(5)
czekaj_na(N8N + '/healthz')
print(f'Gotowe. Sklep: {SKLEP} · n8n: {N8N} (przy pierwszym wejściu poprosi o założenie konta właściciela)')

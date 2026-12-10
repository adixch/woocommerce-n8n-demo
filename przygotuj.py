"""Stawia demo od zera na czystych wolumenach: sklep, produkty, dane dostępowe n8n, przepływy. Uruchom: python przygotuj.py
Na sklepie, który już jest zainstalowany, niczego nie rusza i kończy pracę."""
import glob, json, os, subprocess, sys, tempfile, time, urllib.request
from sklep import DC, SKLEP, N8N, wp
sys.stdout.reconfigure(encoding='utf-8')
PRODUKTY = [('Kubek ceramiczny', 'KUB-001', 20, 49), ('Talerz deserowy', 'TAL-002', 12, 39), ('Miska do zupy', 'MIS-003', 25, 42),
            ('Dzbanek 1 l', 'DZB-004', 9, 119), ('Filiżanka ze spodkiem', 'FIL-005', 30, 59), ('Podstawka korkowa', 'POD-006', 50, 15)]
dc = lambda *a: subprocess.run([*DC, *a], capture_output=True, text=True, encoding='utf-8')
def czekaj(url, sek=180):
    for _ in range(sek // 3):
        try: urllib.request.urlopen(url, timeout=5); return
        except urllib.error.HTTPError: return  # serwer odpowiada, choćby błędem
        except Exception: time.sleep(3)
    raise SystemExit(f'{url} nie odpowiada po {sek} s')

dc('up', '-d'); czekaj(SKLEP); czekaj(N8N + '/healthz')
if subprocess.run([*DC, 'run', '--rm', 'cli', 'core', 'is-installed'], capture_output=True).returncode == 0:
    raise SystemExit('Sklep jest już zainstalowany. Ten skrypt działa tylko na czystych wolumenach.')

print('1. WordPress i WooCommerce', flush=True)
wp('core', 'install', f'--url={SKLEP}', '--title=Sklep pokazowy', '--admin_user=demo', '--admin_password=demo-lokalne', '--admin_email=demo@example.test', '--skip-email', check=True)
wp('config', 'set', 'WP_ENVIRONMENT_TYPE', 'local', check=True)  # hasła aplikacji po HTTP działają tylko w środowisku lokalnym
wp('language', 'core', 'install', 'pl_PL', '--activate')
# Przyjazne adresy (/wp-json) i przekazanie nagłówka Authorization; got_rewrite, bo wp-cli nie widzi modułów Apache
wp('eval', "add_filter('got_rewrite','__return_true'); require_once ABSPATH.'wp-admin/includes/misc.php'; require_once ABSPATH.'wp-admin/includes/file.php'; global $wp_rewrite; $wp_rewrite->set_permalink_structure('/%postname%/'); flush_rewrite_rules(true);", check=True)
wp('plugin', 'install', 'woocommerce', '--activate', check=True)
wp('option', 'update', 'woocommerce_currency', 'PLN'); wp('option', 'update', 'woocommerce_onboarding_profile', '{"skipped":true}', '--format=json')
for nazwa, sku, stan, cena in PRODUKTY:
    wp('wc', 'product', 'create', '--user=1', f'--name={nazwa}', f'--sku={sku}', f'--regular_price={cena}', '--manage_stock=true', f'--stock_quantity={stan}', check=True)

print('2. Dane dostępowe w n8n', flush=True)
haslo = wp('user', 'application-password', 'create', '1', 'demo-n8n', '--porcelain', check=True).strip().split()[-1]
dane = [{'id': 'woodemo1', 'name': 'Sklep demo (haslo aplikacji)', 'type': 'httpBasicAuth', 'data': {'user': 'demo', 'password': haslo}},
        {'id': 'mailpit1', 'name': 'Skrzynka testowa (Mailpit)', 'type': 'smtp', 'data': {'user': 'demo', 'password': 'demo', 'host': 'mailpit', 'port': 1025, 'secure': False}}]
with tempfile.TemporaryDirectory() as t:  # plik z hasłem żyje tylko przez chwilę i nie trafia do katalogu projektu
    plik = os.path.join(t, 'dane.json'); json.dump(dane, open(plik, 'w'))
    dc('cp', plik, 'n8n:/tmp/dane.json')
r = dc('exec', '-T', 'n8n', 'n8n', 'import:credentials', '--input=/tmp/dane.json'); dc('exec', '-T', '-u', 'root', 'n8n', 'rm', '-f', '/tmp/dane.json')
if 'uccess' not in r.stdout: raise SystemExit('import danych dostępowych nie powiódł się: ' + r.stderr[-300:])

print('3. Przepływy', flush=True)
ids = []
for f in ['wf-straz.json', *sorted(set(glob.glob('wf-*.json')) - {'wf-straz.json'}), 'workflow.json']:  # straż pierwsza, bo reszta się do niej odwołuje
    dc('cp', f, f'n8n:/tmp/{f}')
    r = dc('exec', '-T', 'n8n', 'n8n', 'import:workflow', f'--input=/tmp/{f}')
    if 'uccess' not in r.stdout: raise SystemExit(f'import {f}: {r.stdout[-200:]} {r.stderr[-200:]}')
    w = json.load(open(f, encoding='utf-8')); ids += [x['id'] for x in (w if isinstance(w, list) else [w])]
for i in ids:
    if i != 'demoTestAuto1': dc('exec', '-T', 'n8n', 'n8n', 'publish:workflow', f'--id={i}')
dc('restart', 'n8n'); time.sleep(5); czekaj(N8N + '/healthz')
print(f'Gotowe. Sklep: {SKLEP} · n8n: {N8N} (przy pierwszym wejściu poprosi o założenie konta właściciela)')

"""Wspólne ustawienia i funkcje pomocnicze skryptów pokazu.

Domyślnie skrypty pracują na głównym egzemplarzu. Drugi, czysty egzemplarz wybiera się zmiennymi środowiska:
    DEMO_COMPOSE="-p democzysty -f docker-compose.yml -f docker-compose.czysty.yml"  DEMO_PORTY=10000
"""
import functools
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # docker compose i pliki przepływów leżą obok skryptów
sys.stdout.reconfigure(encoding='utf-8')  # konsola Windows nie wypisze inaczej polskich znaków

DC = ['docker', 'compose', *os.environ.get('DEMO_COMPOSE', '').split()]
_PORTY = int(os.environ.get('DEMO_PORTY', '0'))
SKLEP, N8N, MAIL, USLUGI = (f'http://localhost:{_PORTY + port}' for port in (8088, 5678, 8025, 8090))

# SKU: (nazwa, stan, cena). Stan początkowy sklepu; test hurtowni wraca do niego przed porównaniem.
PRODUKTY = {
    'KUB-001': ('Kubek ceramiczny', 20, 49),
    'TAL-002': ('Talerz deserowy', 12, 39),
    'MIS-003': ('Miska do zupy', 25, 42),
    'DZB-004': ('Dzbanek 1 l', 9, 119),
    'FIL-005': ('Filiżanka ze spodkiem', 30, 59),
    'POD-006': ('Podstawka korkowa', 50, 15),
}


def http(url, dane=None, metoda=None, naglowki=None):
    """Wysyła zapytanie (z treścią JSON, jeśli podano dane) i zwraca odpowiedź: rozkodowany JSON albo tekst."""
    # Windows pod nazwą „localhost” próbuje najpierw ::1, gdzie Docker nie słucha, i dopiero po 2 s przechodzi na IPv4.
    zadanie = urllib.request.Request(url.replace('//localhost:', '//127.0.0.1:', 1), method=metoda,
                                     headers={'Content-Type': 'application/json', **(naglowki or {})},
                                     data=None if dane is None else json.dumps(dane).encode())
    with urllib.request.urlopen(zadanie, timeout=60) as odpowiedz:
        tekst = odpowiedz.read().decode('utf-8')
    try:
        return json.loads(tekst)
    except ValueError:
        return tekst


# --- sklep (wp-cli w kontenerze) ---

def wp(*args, check=False):
    """Uruchamia wp-cli w kontenerze i zwraca to, co wypisało."""
    wynik = subprocess.run([*DC, 'run', '--rm', 'cli', *args], capture_output=True, text=True, encoding='utf-8')
    if check and wynik.returncode:
        raise SystemExit(f'wp {" ".join(args[:3])}: {wynik.stderr.strip()[-400:]}')
    return wynik.stdout


def wc(*args, check=False):
    """Polecenie WooCommerce (`wp wc ...`) jako administrator sklepu."""
    return wp('wc', *args, '--user=1', check=check)


def wc_json(*args):
    wyjscie = wc(*args, '--format=json')
    return json.loads(wyjscie[re.search(r'[\[{]', wyjscie).start():])  # przed JSON-em bywają ostrzeżenia PHP


@functools.lru_cache
def pid(sku):
    """Identyfikator produktu o danym SKU."""
    wyjscie = wc('product', 'list', f'--sku={sku}', '--field=id').split()
    if not wyjscie:
        raise SystemExit(f'W sklepie nie ma produktu {sku}. Najpierw uruchom: python przygotuj.py')
    return int(wyjscie[-1])


def ustaw_produkt(sku, **pola):
    wc('product', 'update', str(pid(sku)), '--porcelain', *(f'--{pole}={wartosc}' for pole, wartosc in pola.items()))


def zamow(sku, ile=1, *, telefon='500600700', paczkomat='BTO02M', email='anna@example.test', status='processing'):
    """Zakłada w sklepie zamówienie klientki pokazowej i zwraca jego numer."""
    klientka = {'first_name': 'Anna', 'last_name': 'Nowak', 'email': email, 'phone': telefon,
                'address_1': 'Lipowa 1', 'city': 'Lublin', 'postcode': '20-001'}
    wyjscie = wc('shop_order', 'create', f'--status={status}', '--porcelain',
                 '--billing=' + json.dumps(klientka),
                 '--line_items=' + json.dumps([{'product_id': pid(sku), 'quantity': ile}]),
                 '--meta_data=' + json.dumps([{'key': '_paczkomat', 'value': paczkomat}] if paczkomat else []))
    return int(wyjscie.split()[-1])


def zamowienie(nr):
    """Zwraca status zamówienia i słownik jego pól meta."""
    z = wc_json('shop_order', 'get', str(nr))
    return z['status'], {m['key']: m['value'] for m in z['meta_data']}


def ustaw_meta(nr, **pola):
    """Zapisuje pola meta zamówienia; wartość None usuwa pole."""
    wc('shop_order', 'update', str(nr), '--porcelain',
       '--meta_data=' + json.dumps([{'key': pole, 'value': wartosc} for pole, wartosc in pola.items()]))


def czekaj(nr, warunek, sek=30):
    """Sprawdza zamówienie co 2 s, aż spełni warunek(status, meta). Zwraca (status, meta); po upływie czasu zgłasza błąd."""
    for _ in range(sek // 2):
        time.sleep(2)
        status, meta = zamowienie(nr)
        if warunek(status, meta):
            return status, meta
    raise AssertionError(f'zamówienie {nr}: warunek niespełniony po {sek} s; status {status}, meta {meta}')


# --- n8n ---

def uruchom(przeplyw, **zapytanie):
    """Uruchamia przepływ jego webhookiem, bez czekania na harmonogram."""
    return http(f'{N8N}/webhook/{przeplyw}', zapytanie)


def po_przebiegu(przeplyw, nr, pole):
    """Uruchamia przepływ, czeka, aż w zamówieniu pojawi się pole meta, i zwraca pola zamówienia."""
    uruchom(przeplyw)
    return czekaj(nr, lambda status, meta: pole in meta)[1]


def nadane_zamowienie(sku='FIL-005'):
    """Zamówienie, które przeszło już przez przepływ zamówień: ma fakturę i numer przesyłki."""
    nr = zamow(sku)
    po_przebiegu('zamowienia', nr, '_przesylka_nr')
    return nr


# --- udawane usługi i skrzynka testowa ---

def stan_uslug():
    return http(USLUGI + '/_stan')


def awaria(**przelaczniki):
    """Włącza albo wyłącza awarie udawanych usług, np. awaria(faktury=True)."""
    http(USLUGI + '/_awaria', przelaczniki)


def reset_uslug():
    http(USLUGI + '/_reset', {})


def poczta():
    """Wiadomości w skrzynce testowej, od najnowszej."""
    return http(MAIL + '/api/v1/messages')['messages']


def tematy():
    return [wiadomosc['Subject'] for wiadomosc in poczta()]


def tresc(wiadomosc):
    return http(f'{MAIL}/api/v1/message/{wiadomosc["ID"]}')['Text']


def wyczysc_poczte():
    http(MAIL + '/api/v1/messages', metoda='DELETE')

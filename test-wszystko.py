"""Uruchamia wszystkie sześć testów sklepu pokazowego po kolei. Uruchom: python test-wszystko.py
Wymaga działających kontenerów (docker compose up -d)."""
import subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
from sklep import DC, pid
POCZATEK = {'KUB-001': (20, 49), 'TAL-002': (12, 39), 'MIS-003': (25, 42), 'DZB-004': (9, 119), 'FIL-005': (30, 59)}  # SKU: (stan, cena) sprzed testu hurtowni

def test(plik):
    print(f'\n== {plik} ==', flush=True)
    return subprocess.run([sys.executable, plik]).returncode == 0

wyniki = {'test-zamowienie.py': test('test-zamowienie.py')}
for i, (stan, cena) in POCZATEK.items():  # test zamówień zdejmuje stan, a test hurtowni zakłada stan początkowy
    subprocess.run([*DC, 'run', '--rm', 'cli', 'wc', 'product', 'update', str(pid(i)), '--user=1',
                    f'--stock_quantity={stan}', f'--regular_price={cena}', '--porcelain'], capture_output=True, check=True)
for plik in ('test-hurtownia.py', 'test-zwrot.py', 'test-ksef.py', 'test-raport.py', 'test-straz.py'):
    wyniki[plik] = test(plik)
print('\n' + '\n'.join(f'{"OK " if ok else "BŁĄD"}  {p}' for p, ok in wyniki.items()))
sys.exit(0 if all(wyniki.values()) else 1)

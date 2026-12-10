"""Uruchamia wszystkie testy sklepu pokazowego po kolei. Uruchom: python test-wszystko.py
Wymaga działających kontenerów i przygotowanego sklepu (python przygotuj.py)."""
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')  # konsola Windows nie wypisze inaczej polskich znaków
FOLDER = pathlib.Path(__file__).parent
TESTY = ['test-zamowienie.py', 'test-hurtownia.py', 'test-zwrot.py', 'test-ksef.py', 'test-raport.py', 'test-straz.py', 'test-zapytania.py']

wyniki = {}
for plik in TESTY:
    print(f'\n== {plik} ==', flush=True)
    wyniki[plik] = subprocess.run([sys.executable, plik], cwd=FOLDER).returncode == 0
print()
for plik, ok in wyniki.items():
    print('OK  ' if ok else 'BŁĄD', plik)
sys.exit(0 if all(wyniki.values()) else 1)

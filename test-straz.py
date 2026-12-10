"""Test straży: nieobsłużony błąd w dowolnym przepływie -> jeden e-mail do właściciela. Uruchom: python test-straz.py"""
import time

from sklep import poczta, tresc, uruchom, wyczysc_poczte

wyczysc_poczte()
uruchom('test-blad')  # przepływ wf-test-blad.json celowo rzuca błąd
for _ in range(10):
    time.sleep(2)
    wiadomosci = [w for w in poczta() if w['Subject'] == 'Automat „Test strazy (celowy blad)” zatrzymał się na błędzie']
    if wiadomosci:
        break
assert len(wiadomosci) == 1, poczta()
alarm = tresc(wiadomosci[0])
assert 'Krok: Celowy blad' in alarm and 'Celowy błąd do testu straży' in alarm and '/executions/' in alarm, alarm
print(alarm.strip())
print('\nOK: straż wysłała jeden alarm z nazwą przepływu, krokiem, błędem i adresem wykonania')

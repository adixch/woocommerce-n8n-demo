"""Test przepływu KSeF: numer KSeF faktury trafia do zamówienia. Uruchom: python test-ksef.py"""
import re
import time

from sklep import awaria, nadane_zamowienie, po_przebiegu, reset_uslug, stan_uslug, tematy, uruchom, wyczysc_poczte, zamowienie

PRZEBIEG = 6  # sekundy: z zapasem tyle trwa jeden przebieg przepływu
ALARM = 'Zamówienie {}: faktura bez numeru KSeF'
NUMER_KSEF = r'\d{10}-\d{8}-[0-9A-F]{12}-[0-9A-F]{2}'  # NIP, data, część techniczna, suma kontrolna


def faktura(nr):
    """Faktura zamówienia w udawanym programie do faktur."""
    id_faktury = int(zamowienie(nr)[1]['_faktura_id'])
    return next(f for f in stan_uslug()['faktury'] if f['id'] == id_faktury)


reset_uslug()
wyczysc_poczte()

a = nadane_zamowienie()
meta = po_przebiegu('ksef', a, '_ksef_nr')  # faktura ma najpierw status "processing"; automat czeka na numer
assert re.fullmatch(NUMER_KSEF, meta['_ksef_nr']) and faktura(a)['gov_id'] == meta['_ksef_nr'] and '_alarm_ksef' not in meta, meta
print(f'1. zamówienie {a}: faktura {meta["_faktura_nr"]} dostała numer KSeF {meta["_ksef_nr"]}, zapisany w zamówieniu')

uruchom('ksef')
time.sleep(PRZEBIEG)
# Liczymy tylko to zamówienie: po wyczyszczeniu atrapy starsze zamówienia nie mają już w niej faktur i automat słusznie o nich alarmuje.
assert tematy().count(ALARM.format(a)) == 0, tematy()
print('2. kolejny przebieg: nic do zrobienia, żadnego alarmu')

awaria(ksef=True)
b = nadane_zamowienie()
time.sleep(4)  # dłużej niż wysyłka w atrapie, żeby status zmienił się na server_error
po_przebiegu('ksef', b, '_alarm_ksef')
uruchom('ksef')
time.sleep(PRZEBIEG)
assert '_ksef_nr' not in zamowienie(b)[1] and tematy().count(ALARM.format(b)) == 1, tematy()
awaria(ksef=False)
meta = po_przebiegu('ksef', b, '_ksef_nr')
print(f'3. awaria KSeF: jeden alarm mimo dwóch prób, po naprawie numer {meta["_ksef_nr"]}')

awaria(ksefDemo=True)  # konto podłączone do KSeF w trybie testowym: statusy demo_processing, demo_ok
c = nadane_zamowienie()
meta = po_przebiegu('ksef', c, '_ksef_nr')
assert faktura(c)['gov_status'] == 'demo_ok' and '_alarm_ksef' not in meta and tematy().count(ALARM.format(c)) == 0, (faktura(c), tematy())
awaria(ksefDemo=False)
print(f'4. tryb testowy KSeF (statusy demo_): numer {meta["_ksef_nr"]} zapisany, bez fałszywego alarmu')

# Statusy, przy których numeru (jeszcze) nie będzie, a alarm byłby fałszywy: faktura niewysłana do KSeF (gov_status null,
# np. dla osoby prywatnej przy wysyłce tylko dla firm) i faktura wystawiona w trybie offline, czekająca na przekazanie.
for status_ksef in ('brak', 'offline'):
    awaria(ksefStatus=status_ksef)
    d = nadane_zamowienie()
    uruchom('ksef')
    time.sleep(PRZEBIEG)
    meta = zamowienie(d)[1]
    assert '_ksef_nr' not in meta and '_alarm_ksef' not in meta and tematy().count(ALARM.format(d)) == 0, (status_ksef, faktura(d), tematy())
    awaria(ksefStatus='')
    meta = po_przebiegu('ksef', d, '_ksef_nr')
print(f'5. faktura poza KSeF albo w trybie offline: bez alarmu, a gdy numer w końcu przyjdzie ({meta["_ksef_nr"]}), trafia do zamówienia')

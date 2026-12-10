"""Test przepływu zamówienie -> faktura -> przesyłka -> e-mail. Uruchom: python test-zamowienie.py
Zakłada w sklepie pokazowym nowe zamówienia i ich nie usuwa."""
import threading
import time

from sklep import awaria, czekaj, pid, reset_uslug, stan_uslug, tematy, uruchom, wc, wyczysc_poczte, zamow, zamowienie

PRZEBIEG = 6  # sekundy: z zapasem tyle trwa jeden przebieg przepływu
NADANE = 'Zamówienie {}: faktura i numer przesyłki'
POMOC = 'Zamówienie {}: automat potrzebuje pomocy'
# cenę czytamy ze sklepu, bo zmienia ją przepływ hurtowni
CENA_MISKI = float(wc('product', 'get', str(pid('MIS-003')), '--field=regular_price').split()[-1])


def w_uslugach(nr):
    """Ile faktur i ile przesyłek ma zamówienie w udawanych usługach."""
    stan, znak = stan_uslug(), f'zamowienie{nr}'
    return sum(f['oid'] == znak for f in stan['faktury']), sum(p['reference'] == znak for p in stan['przesylki'])


reset_uslug()
wyczysc_poczte()

a = zamow('MIS-003', 2)
uruchom('zamowienia')
status, meta = czekaj(a, lambda status, meta: status == 'completed')
assert meta.get('_faktura_nr') and meta.get('_przesylka_nr'), meta
assert w_uslugach(a) == (1, 1), stan_uslug()
(faktura,) = [f for f in stan_uslug()['faktury'] if f['oid'] == f'zamowienie{a}']
assert faktura['price_gross'] == 2 * CENA_MISKI, faktura
assert tematy().count(NADANE.format(a)) == 1, tematy()
print(f'1. zwykłe zamówienie {a}: faktura {meta["_faktura_nr"]}, przesyłka {meta["_przesylka_nr"]}, e-mail do klienta')

uruchom('zamowienia')
time.sleep(PRZEBIEG)
assert w_uslugach(a) == (1, 1) and tematy().count(NADANE.format(a)) == 1, (stan_uslug(), tematy())
print('2. kolejny przebieg: bez duplikatów')

awaria(faktury=True)
b = zamow('MIS-003', 2)
uruchom('zamowienia')
status, meta = czekaj(b, lambda status, meta: '_alarm' in meta)
assert status == 'processing' and '_faktura_nr' not in meta, (status, meta)
uruchom('zamowienia')
time.sleep(PRZEBIEG)
assert tematy().count(POMOC.format(b)) == 1, tematy()
print(f'3. awaria programu do faktur: zamówienie {b} czeka, jeden alarm mimo dwóch prób')

awaria(faktury=False, kurier=True)
uruchom('zamowienia')
status, meta = czekaj(b, lambda status, meta: '_faktura_nr' in meta)
assert status == 'processing' and '_przesylka_nr' not in meta, (status, meta)
uruchom('zamowienia')  # faktura już jest, więc awaria kuriera to nowy powód i dostaje własny alarm
czekaj(b, lambda status, meta: '_alarm' in meta)
uruchom('zamowienia')
time.sleep(PRZEBIEG)
assert tematy().count(POMOC.format(b)) == 2, tematy()
awaria(kurier=False)
uruchom('zamowienia')
czekaj(b, lambda status, meta: status == 'completed')
assert w_uslugach(b) == (1, 1), stan_uslug()
print(f'4. awaria kuriera po wystawieniu faktury: osobny alarm, po naprawie zamówienie {b} dokończone, faktura tylko jedna')

c = zamow('MIS-003', 2, telefon='')
uruchom('zamowienia')
status, meta = czekaj(c, lambda status, meta: '_alarm' in meta)
assert status == 'processing' and meta.get('_faktura_nr'), (status, meta)
print(f'5. zamówienie {c} bez telefonu: faktura jest, przesyłka wstrzymana, alarm do właściciela')

d = zamow('MIS-003', 2)
watki = [threading.Thread(target=uruchom, args=('zamowienia',)) for _ in range(2)]
for watek in watki:
    watek.start()
for watek in watki:
    watek.join()
czekaj(d, lambda status, meta: status == 'completed')
time.sleep(PRZEBIEG)  # drugi przebieg czeka w kolejce n8n; dajemy mu czas na ewentualny fałszywy alarm
assert w_uslugach(d) == (1, 1), stan_uslug()
assert zamowienie(d)[0] == 'completed'
assert tematy().count(POMOC.format(d)) == 0 and tematy().count(NADANE.format(d)) == 1, tematy()
print(f'6. dwa przebiegi naraz: zamówienie {d} obsłużone raz, bez fałszywego alarmu')

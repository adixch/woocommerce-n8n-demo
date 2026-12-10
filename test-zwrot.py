"""Test przepływu anulowanie zamówienia -> faktura korygująca -> e-mail. Uruchom: python test-zwrot.py
Zakłada w sklepie pokazowym nowe zamówienia i ich nie usuwa."""
import time

from sklep import (PRODUKTY, awaria, nadane_zamowienie, po_przebiegu, reset_uslug, stan_uslug, tematy, uruchom,
                   ustaw_meta, wc, wyczysc_poczte, zamowienie)

PRZEBIEG = 6  # sekundy: z zapasem tyle trwa jeden przebieg przepływu
KOREKTA = 'Zamówienie {}: korekta faktury'
POMOC = 'Zamówienie {}: korekta faktury wymaga pomocy'
CENA = PRODUKTY['FIL-005'][2]  # filiżanka kosztuje tyle samo w sklepie i w pliku hurtowni


def anuluj(nr):
    wc('shop_order', 'update', str(nr), '--status=cancelled')


def korekty(nr):
    """Faktury korygujące zamówienia w udawanym programie do faktur."""
    return [f for f in stan_uslug()['faktury'] if f['oid'] == f'zamowienie{nr}-korekta']


reset_uslug()
wyczysc_poczte()

a = nadane_zamowienie('FIL-005')
anuluj(a)
meta = po_przebiegu('zwroty', a, '_korekta_nr')
(korekta,) = korekty(a)
assert korekta['from_invoice_id'] == int(meta['_faktura_id']) and korekta['price_gross'] == -CENA, (korekta, meta)
assert meta['_korekta_nr'].startswith('FK'), meta
time.sleep(2)
assert tematy().count(KOREKTA.format(a)) == 1, tematy()
print(f'1. anulowane zamówienie {a}: korekta {meta["_korekta_nr"]} do faktury {meta["_faktura_nr"]} na -{CENA:.2f} zł, e-mail do klienta')

uruchom('zwroty')
time.sleep(PRZEBIEG)
assert len(korekty(a)) == 1 and tematy().count(KOREKTA.format(a)) == 1, tematy()
print('2. kolejny przebieg: bez drugiej korekty i bez drugiego e-maila')

ustaw_meta(a, _korekta_nr=None)  # jak po awarii sklepu: korekta powstała, ale jej numer nie zapisał się w zamówieniu
po_przebiegu('zwroty', a, '_alarm_korekta')
uruchom('zwroty')
time.sleep(PRZEBIEG)
assert len(korekty(a)) == 1 and tematy().count(POMOC.format(a)) == 1, tematy()
ustaw_meta(a, _korekta_nr=meta['_korekta_nr'])
print('3. numer korekty zginął: program do faktur odmawia drugiej korekty, właściciel dostaje jeden alarm')

b = nadane_zamowienie('FIL-005')
awaria(faktury=True)  # przed anulowaniem, żeby przebieg z harmonogramu nie zdążył wystawić korekty
anuluj(b)
po_przebiegu('zwroty', b, '_alarm_korekta')
uruchom('zwroty')
time.sleep(PRZEBIEG)
assert '_korekta_nr' not in zamowienie(b)[1] and not korekty(b) and tematy().count(POMOC.format(b)) == 1, tematy()
awaria(faktury=False)
meta = po_przebiegu('zwroty', b, '_korekta_nr')
assert len(korekty(b)) == 1
print(f'4. awaria programu do faktur: jeden alarm mimo dwóch prób, po naprawie korekta {meta["_korekta_nr"]}')

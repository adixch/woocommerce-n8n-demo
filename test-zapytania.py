"""Test przepływu zapytań klientów: szkic odpowiedzi na podstawie zamówień ze sklepu. Uruchom: python test-zapytania.py
Model językowy udaje kontener uslugi, więc test nie potrzebuje klucza API."""
import time
import urllib.error

from sklep import N8N, awaria, http, poczta, reset_uslug, wyczysc_poczte, zamow

ADRES = N8N + '/webhook/zapytanie'
TOKEN = {'X-Sklep-Token': 'demo-token'}  # tak system sklepu przedstawia się przepływowi
ODPOWIEDZ = 'Odpowiedź na Twoje zapytanie'


def zapytaj(email, tryb=None, naglowki=TOKEN):
    pytanie = {'email': email, 'wiadomosc': 'Kiedy dostanę swoje kubki?'}
    return http(ADRES, pytanie | ({'tryb': tryb} if tryb else {}), naglowki=naglowki)


def odpowiedzi(email):
    """Ile odpowiedzi poszło do klienta."""
    return sum(w['Subject'] == ODPOWIEDZ and w['To'][0]['Address'] == email for w in poczta())


reset_uslug()
wyczysc_poczte()
klientka = f'klientka{int(time.time())}@example.test'  # nowy adres przy każdym uruchomieniu, żeby liczyć dokładnie
nr = zamow('KUB-001', 2, email=klientka, status='on-hold')  # wstrzymane, żeby nie ruszał go przepływ zamówień

try:
    zapytaj(klientka, naglowki=None)
    raise AssertionError('webhook odpowiedział bez tokenu')
except urllib.error.HTTPError as blad:
    assert blad.code == 403, blad.code
print('1. zapytanie bez tokenu: odmowa (403), żadnych danych zamówień')

wynik = zapytaj(klientka)
assert wynik['wyslano'] is False and wynik['szkic'] and [z['numer'] for z in wynik['zamowienia']] == [nr], wynik
assert wynik['zamowienia'][0]['pozycje'] == ['2 x Kubek ceramiczny'] and odpowiedzi(klientka) == 0, wynik
print(f'2. tryb domyślny: szkic i zamówienie {nr} wracają do akceptacji, nic nie wychodzi do klienta')

wynik = zapytaj(klientka, tryb='auto')
assert wynik['wyslano'] is True and odpowiedzi(klientka) == 1, (wynik, odpowiedzi(klientka))
print('3. tryb auto: odpowiedź wysłana na adres z zamówienia')

obcy = 'nikt@example.test'
wynik = zapytaj(obcy, tryb='auto')
assert wynik['wyslano'] is False and wynik['zamowienia'] == [] and odpowiedzi(obcy) == 0, wynik
print('4. tryb auto, adres bez zamówień: nic nie wychodzi, sprawa wraca do człowieka')

awaria(model=True)
wynik = zapytaj(klientka, tryb='auto')
awaria(model=False)
assert wynik['wyslano'] is False and wynik['szkic'] is None and len(wynik['zamowienia']) == 1 and odpowiedzi(klientka) == 1, wynik
print('5. tryb auto, model nie odpowiada: nic nie wychodzi, człowiek dostaje same dane zamówień')

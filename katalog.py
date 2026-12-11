"""Uzupełnia produkty o kategorie, opisy i zdjęcia, których potrzebuje witryna w Next.js (folder witryna/).
Uruchomiony ponownie przywraca kategorie i opisy pokazu: python katalog.py
Z opcją --webhooki nie rusza treści, tylko każe sklepowi zawiadamiać witrynę o zmianach produktów: python katalog.py --webhooki"""
import json
import subprocess
import sys

from sklep import DC, SKLEP, http, pid, wc, wc_json, wp

# SKU: (kategoria, plik zdjęcia w obrazy/, krótki opis, opis). Dane zmyślone, jak cały asortyment pokazu.
TRESC = {
    'KUB-001': ('Kubki i filiżanki', 'kubek-ceramiczny', 'Kubek 300 ml z kamionki, w kremowym szkliwie z drobnym nakrapianiem.',
                'Pojemność 300 ml, wysokość 9 cm, średnica 8,5 cm. Dół kubka jest nieszkliwiony, więc dobrze leży w dłoni. '
                'Można myć w zmywarce i podgrzewać w mikrofalówce.'),
    'TAL-002': ('Talerze i miski', 'talerz-deserowy', 'Talerz deserowy 20 cm z kamionki, z lekko uniesionym rantem.',
                'Średnica 20 cm, wysokość 2 cm. Pasuje do ciasta, kanapek i przystawek. '
                'Można myć w zmywarce i podgrzewać w mikrofalówce.'),
    'MIS-003': ('Talerze i miski', 'miska-do-zupy', 'Miska 600 ml w szałwiowym szkliwie, na niskiej stopce.',
                'Pojemność 600 ml, średnica 16 cm, wysokość 8 cm. Do zupy, makaronu i płatków. '
                'Można myć w zmywarce i podgrzewać w mikrofalówce.'),
    'DZB-004': ('Dzbanki i dodatki', 'dzbanek-1-l', 'Dzbanek 1 l w granatowym szkliwie, z wygodnym uchem.',
                'Pojemność 1 l, wysokość 20 cm. Do wody, lemoniady i mleka. Dziobek nie kapie przy nalewaniu. '
                'Można myć w zmywarce. Nie nadaje się do stawiania na ogniu.'),
    'FIL-005': ('Kubki i filiżanki', 'filizanka-ze-spodkiem', 'Filiżanka 200 ml w ceglastym szkliwie, ze spodkiem 14 cm.',
                'Pojemność 200 ml, średnica spodka 14 cm. Komplet: filiżanka i spodek. '
                'Można myć w zmywarce i podgrzewać w mikrofalówce.'),
    'POD-006': ('Dzbanki i dodatki', 'podstawka-korkowa', 'Okrągła podstawka z naturalnego korka, średnica 10 cm.',
                'Średnica 10 cm, grubość 5 mm. Chroni blat przed ciepłem i wilgocią. Wycierać wilgotną ściereczką.'),
}
FOLDER = '/var/www/html/wp-content/uploads/pokaz-obrazy'  # tymczasowy folder w kontenerze, widoczny także dla wp-cli
WTYCZKI = '/var/www/html/wp-content/mu-plugins'
# Witryna działa na komputerze, a sklep w kontenerze, stąd host.docker.internal. Hasło jawne jak reszta haseł pokazu.
WITRYNA, HASLO = 'http://host.docker.internal:3000/api/revalidate/', 'demo-webhook'
# product.deleted oznacza w WooCommerce kosz, a zamówienie zmienia stan bez zapisu produktu; stąd dwa tematy-akcje:
# zmiana stanu i usunięcie z pominięciem kosza.
TEMATY = {'product.created', 'product.updated', 'product.deleted', 'product.restored',
          'action.woocommerce_updated_product_stock', 'action.woocommerce_delete_product'}


def uzupelnij():
    kategorie = {k['name']: k['id'] for k in wc_json('product_cat', 'list', '--fields=id,name', '--per_page=100')}
    for nazwa in sorted({tresc[0] for tresc in TRESC.values()} - kategorie.keys()):
        kategorie[nazwa] = int(wc('product_cat', 'create', f'--name={nazwa}', '--porcelain', check=True).split()[-1])
    ze_zdjeciem = {p['sku'] for p in http(SKLEP + '/wp-json/wc/store/v1/products?per_page=100') if p['images']}
    sprzataj = [*DC, 'exec', '-T', 'wordpress', 'rm', '-rf', FOLDER]
    subprocess.run(sprzataj, check=True, capture_output=True)  # po przerwanym przebiegu folder mógł zostać
    subprocess.run([*DC, 'cp', 'obrazy', f'wordpress:{FOLDER}'], check=True, capture_output=True)
    for sku, (kategoria, plik, krotki, opis) in TRESC.items():
        wc('product', 'update', str(pid(sku)), '--porcelain', f'--short_description={krotki}', f'--description={opis}',
           '--categories=' + json.dumps([{'id': kategorie[kategoria]}]), check=True)
        if sku not in ze_zdjeciem:
            wp('media', 'import', f'{FOLDER}/{plik}.webp', f'--post_id={pid(sku)}', '--featured_image', f'--alt={krotki}', check=True)
    subprocess.run(sprzataj, check=True, capture_output=True)


def podlacz_witryne():
    subprocess.run([*DC, 'exec', '-T', 'wordpress', 'mkdir', '-p', WTYCZKI], check=True, capture_output=True)
    subprocess.run([*DC, 'cp', 'sklep-webhooki.php', f'wordpress:{WTYCZKI}/'], check=True, capture_output=True)
    webhooki = wc_json('webhook', 'list', '--fields=topic,delivery_url', '--per_page=100')
    for temat in sorted(TEMATY - {w['topic'] for w in webhooki if w['delivery_url'] == WITRYNA}):
        wc('webhook', 'create', f'--name=Witryna: {temat}', f'--topic={temat}', f'--delivery_url={WITRYNA}', f'--secret={HASLO}', check=True)


if __name__ == '__main__':
    if '--webhooki' in sys.argv:
        podlacz_witryne()
        print('Gotowe: sklep zawiadamia witrynę (port 3000) o zmianach produktów.')
    else:
        uzupelnij()
        print('Gotowe: kategorie, opisy i zdjęcia produktów są w sklepie.')

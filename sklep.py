"""Wspólne ustawienia skryptów demo. Domyślnie główny egzemplarz; czysty egzemplarz wybiera się zmiennymi:
    DEMO_COMPOSE="-p democzysty -f docker-compose.yml -f docker-compose.czysty.yml"  DEMO_PORTY=10000"""
import json, os, subprocess
DC = ['docker', 'compose', *os.environ.get('DEMO_COMPOSE', '').split()]
_p = int(os.environ.get('DEMO_PORTY', '0'))
SKLEP, N8N, MAIL, USLUGI = (f'http://localhost:{_p + port}' for port in (8088, 5678, 8025, 8090))


def wp(*a, check=False):
    r = subprocess.run([*DC, 'run', '--rm', 'cli', *a], capture_output=True, text=True, encoding='utf-8')
    if check and r.returncode:
        raise SystemExit(f'wp {" ".join(a[:3])}: {r.stderr.strip()[-400:]}')
    return r.stdout


def pid(sku):
    out = wp('wc', 'product', 'list', '--user=1', f'--sku={sku}', '--field=id')
    return int(out.strip().split()[-1])

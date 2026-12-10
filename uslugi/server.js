// Udawane usługi zewnętrzne do pokazu: program do faktur, firma kurierska i model językowy.
// Adresy, pola i kody odpowiedzi są wzorowane na API Fakturowni, InPost ShipX i Anthropic,
// żeby przejście na prawdziwe usługi sprowadzało się do zmiany adresu i tokenu.
// Dane są trzymane w pamięci: restart kontenera czyści wszystko.
import http from 'node:http';
import { randomBytes } from 'node:crypto';

const TOKEN = 'demo-token'; // jawny token pokazowy, nie sekret
const NIP_SPRZEDAWCY = '1234563218'; // zmyślony
const KSEF_MS = 3000; // tyle „trwa” wysyłka faktury do KSeF

const bezAwarii = () => ({ faktury: false, kurier: false, model: false, ksef: false, ksefDemo: false, ksefStatus: '' });
let faktury = [];
let przesylki = [];
let awaria = bezAwarii();

// --- KSeF ---

// Suma kontrolna numeru KSeF: CRC-8 (wielomian 0x07) z pierwszych 32 znaków.
// Zgadza się z przykładem Ministerstwa Finansów: 5265877635-20250826-0100001AF629-AF.
const crc8 = (tekst) => {
  let crc = 0;
  for (const bajt of Buffer.from(tekst)) {
    crc ^= bajt;
    for (let i = 0; i < 8; i++) crc = crc & 0x80 ? ((crc << 1) ^ 0x07) & 0xff : (crc << 1) & 0xff;
  }
  return crc.toString(16).toUpperCase().padStart(2, '0');
};

const numerKsef = (f) => {
  const dane = `${NIP_SPRZEDAWCY}-${f.issue_date.replaceAll('-', '')}-${randomBytes(6).toString('hex').toUpperCase()}`;
  return `${dane}-${crc8(dane)}`;
};

// Jak w Fakturowni: faktura ma najpierw gov_status "processing", a numer KSeF (gov_id) dostaje po chwili.
// Status jest wyliczany przy każdym odczycie faktury.
function odswiezKsef(f) {
  if (f.gov_status?.endsWith('ok')) return f;
  const demo = awaria.ksefDemo ? 'demo_' : ''; // konto podłączone do KSeF w trybie testowym
  if (awaria.ksefStatus) {
    // wymuszony status z dokumentacji Fakturowni, np. "offline"; "brak" to faktura niewysłana do KSeF (gov_status null)
    f.gov_status = awaria.ksefStatus === 'brak' ? null : demo + awaria.ksefStatus;
  } else if (Date.now() < f.ksefOd) {
    f.gov_status = demo + 'processing';
  } else if (awaria.ksef) {
    f.gov_status = demo + 'server_error';
  } else {
    Object.assign(f, { gov_status: demo + 'ok', gov_id: numerKsef(f), gov_send_date: new Date().toISOString() });
  }
  return f;
}

// --- odpowiedzi ---

const json = (res, kod, tresc) => {
  res.writeHead(kod, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(tresc));
};

const tresc = (req) => new Promise((gotowe) => {
  let dane = '';
  req.on('data', (kawalek) => (dane += kawalek));
  req.on('end', () => {
    try { gotowe(JSON.parse(dane || '{}')); } catch { gotowe(null); }
  });
});

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const zl = (kwota) => `${Number(kwota).toFixed(2)} zł`;
const takNie = (wlaczone) => (wlaczone ? 'TAK' : 'nie');

const STYL = 'html{background:#0d0e12}body{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;color:#ecebe5}'
  + 'table{border-collapse:collapse;width:100%;margin:1rem 0 2rem}td,th{border-bottom:1px solid #262931;padding:.5rem;text-align:left}'
  + 'h1{font-size:1.4rem}h2{font-size:1.1rem}.u{color:#a2a4ab}a{color:#ffa36c}';

const strona = (res, tytul, zawartosc) => {
  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
  res.end(`<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(tytul)}</title><style>${STYL}</style>${zawartosc}</html>`);
};

// --- podgląd dla człowieka ---

const stronaGlowna = () => `
  <h1>Udawane usługi zewnętrzne</h1>
  <p class="u">Awaria faktur: ${takNie(awaria.faktury)} · awaria kuriera: ${takNie(awaria.kurier)} · awaria KSeF: ${takNie(awaria.ksef)} · awaria modelu: ${takNie(awaria.model)}</p>
  <h2>Faktury (${faktury.length})</h2>
  <table><tr><th>Numer</th><th>Zamówienie</th><th>Nabywca</th><th>Kwota brutto</th><th>Numer KSeF</th></tr>
  ${faktury.map(odswiezKsef).map((f) => `<tr><td><a href="/invoice/${esc(f.token)}">${esc(f.number)}</a></td><td>${esc(f.oid)}</td>
    <td>${esc(f.buyer_name)}</td><td>${zl(f.price_gross)}</td><td>${esc(f.gov_id ?? f.gov_status)}</td></tr>`).join('')}</table>
  <h2>Przesyłki (${przesylki.length})</h2>
  <table><tr><th>Numer przesyłki</th><th>Zamówienie</th><th>Usługa</th><th>Status</th></tr>
  ${przesylki.map((s) => `<tr><td>${esc(s.tracking_number ?? 'w przygotowaniu')}</td><td>${esc(s.reference)}</td>
    <td>${esc(s.service)}</td><td>${esc(s.status)}</td></tr>`).join('')}</table>`;

const stronaFaktury = (f) => {
  const korekta = f.kind === 'correction';
  const zrodlo = korekta ? faktury.find((q) => q.id === f.from_invoice_id) : null;
  return `
  <h1>${korekta ? 'Faktura korygująca' : 'Faktura'} ${esc(f.number)} <span class="u">(pokazowa, bez mocy prawnej)</span></h1>
  <p>Nabywca: ${esc(f.buyer_name)}<br>Data wystawienia: ${esc(f.issue_date)}<br>Zamówienie: ${esc((zrodlo ?? f).oid)}<br>
  Numer KSeF: ${esc(f.gov_id ?? 'w trakcie wysyłki')}
  ${korekta ? `<br>Koryguje fakturę: ${esc(zrodlo?.number)}<br>Powód: ${esc(f.correction_reason)}` : ''}</p>
  <table><tr><th>Pozycja</th><th>Ilość</th><th>VAT</th><th>Brutto</th></tr>
  ${f.positions.map((q) => `<tr><td>${esc(q.name)}</td><td>${esc(q.quantity)}</td><td>${esc(q.tax)}%</td><td>${zl(q.total_price_gross)}</td></tr>`).join('')}</table>
  <p><strong>Razem: ${zl(f.price_gross)}</strong></p>`;
};

// --- program do faktur (wzór: Fakturownia) ---

const blad422 = (res, pole, opis) => json(res, 422, { code: 'error', message: { [pole]: [opis] } });

function wystawFakture(res, i) {
  const korekta = i?.kind === 'correction';
  const zrodlo = korekta ? faktury.find((f) => f.id === Number(i.from_invoice_id)) : null;
  if (korekta && !zrodlo) return blad422(res, 'from_invoice_id', 'nie ma faktury o tym identyfikatorze');

  const nabywca = zrodlo ?? i; // korekta dziedziczy nabywcę z faktury pierwotnej
  const pozycje = i?.positions;
  const kwotyOk = Array.isArray(pozycje) && pozycje.length > 0 && pozycje.every((q) => Number.isFinite(Number(q?.total_price_gross)));
  if (!nabywca?.buyer_name || !kwotyOk)
    return blad422(res, 'positions', 'wymagane buyer_name i co najmniej jedna pozycja z kwotą total_price_gross');
  if (korekta && pozycje.some((q) => !q.correction_before_attributes || !q.correction_after_attributes))
    return blad422(res, 'positions', 'każda pozycja korekty wymaga correction_before_attributes i correction_after_attributes');
  if (i.oid_unique === 'yes' && faktury.some((f) => f.oid === i.oid))
    return blad422(res, 'oid', 'faktura dla tego zamówienia już istnieje');

  const teraz = new Date();
  const dzis = teraz.toISOString().slice(0, 10);
  const id = faktury.length + 1;
  const f = {
    id,
    number: `${korekta ? 'FK' : 'FV'} ${id}/${dzis.slice(5, 7)}/${dzis.slice(0, 4)}`,
    token: randomBytes(12).toString('hex'), // adres publicznego podglądu faktury, jak w Fakturowni
    kind: i.kind ?? 'vat',
    from_invoice_id: zrodlo?.id ?? null,
    correction_reason: i.correction_reason ?? null,
    oid: i.oid ?? null,
    issue_date: /^\d{4}-\d{2}-\d{2}$/.test(i.issue_date) ? i.issue_date : dzis,
    buyer_name: nabywca.buyer_name,
    buyer_email: nabywca.buyer_email ?? null,
    gov_status: 'processing', gov_id: null, gov_send_date: null, gov_error_messages: null,
    ksefOd: teraz.getTime() + KSEF_MS,
    positions: pozycje,
    price_gross: Math.round(pozycje.reduce((suma, q) => suma + Number(q.total_price_gross), 0) * 100) / 100,
  };
  faktury.push(f);
  return json(res, 201, f);
}

// --- kurier (wzór: InPost ShipX) ---

function nadajPrzesylke(res, s) {
  const bledy = {};
  if (!s?.service) bledy.service = ['required'];
  if (!s?.receiver?.email || !s?.receiver?.phone) bledy.receiver = ['email and phone required'];
  if (!s?.parcels) bledy.parcels = ['required'];
  if (s?.service === 'inpost_locker_standard' && !s?.custom_attributes?.target_point) bledy.target_point = ['required'];
  if (Object.keys(bledy).length) return json(res, 400, { error: 'validation_failed', details: bledy });

  // shortcut: prawdziwy ShipX nie rozpoznaje powtórek po reference; tu ułatwia to ponawianie po awarii
  const powtorka = przesylki.find((q) => q.reference === s.reference);
  if (powtorka) return json(res, 200, powtorka);

  const id = 4257000 + przesylki.length + 1;
  const przesylka = {
    id, href: `/v1/shipments/${id}`, status: 'created', tracking_number: null,
    service: s.service, reference: s.reference ?? null, receiver: s.receiver, parcels: s.parcels,
    custom_attributes: s.custom_attributes ?? {}, created_at: new Date().toISOString(),
  };
  przesylki.push(przesylka);
  return json(res, 201, przesylka);
}

// --- model językowy (wzór: Anthropic Messages API) ---

async function odpowiedzModelu(req, res) {
  const blad = (kod, typ, opis) => json(res, kod, { type: 'error', error: { type: typ, message: opis } });
  if (req.headers['x-api-key'] !== TOKEN) return blad(401, 'authentication_error', 'invalid x-api-key');
  if (awaria.model) return blad(529, 'overloaded_error', 'Overloaded');
  const b = await tresc(req);
  if (!b?.model || !Array.isArray(b.messages)) return blad(400, 'invalid_request_error', 'model and messages are required');
  return json(res, 200, {
    id: 'msg_demo', type: 'message', role: 'assistant', model: b.model, stop_reason: 'end_turn',
    content: [{ type: 'text', text: 'To odpowiedź udawanego modelu: pokaz nie łączy się z prawdziwym.' }],
  });
}

// --- adresy ---

async function obsluz(req, res) {
  const { pathname: sciezka } = new URL(req.url, 'http://x');
  const trasa = `${req.method} ${sciezka}`;
  let m;

  // Podgląd i sterowanie pokazem działają bez tokenu: atrapa słucha tylko na 127.0.0.1 i nie trzyma prawdziwych danych.
  if (trasa === 'GET /') return strona(res, 'Usługi pokazowe', stronaGlowna());
  if (trasa === 'GET /_stan') return json(res, 200, { faktury, przesylki, awaria });
  if (trasa === 'POST /_awaria') {
    const zmiany = (await tresc(req)) ?? {};
    for (const przelacznik of Object.keys(awaria)) if (przelacznik in zmiany) awaria[przelacznik] = zmiany[przelacznik];
    return json(res, 200, awaria);
  }
  if (trasa === 'POST /_reset') {
    faktury = [];
    przesylki = [];
    awaria = bezAwarii();
    return json(res, 200, { ok: true });
  }
  if (req.method === 'GET' && (m = sciezka.match(/^\/invoice\/(\w+)$/))) {
    const f = faktury.find((q) => q.token === m[1]);
    if (!f) return json(res, 404, { code: 'error', message: 'Nie znaleziono' });
    return strona(res, `Faktura ${f.number}`, stronaFaktury(odswiezKsef(f)));
  }

  if (trasa === 'POST /v1/messages') return odpowiedzModelu(req, res);

  // Faktury i przesyłki wymagają tokenu, jak w prawdziwych API.
  if (req.headers.authorization !== `Bearer ${TOKEN}`) return json(res, 401, { code: 'error', message: 'Brak lub zły token' });

  if (trasa === 'POST /invoices.json') {
    if (awaria.faktury) return json(res, 503, { code: 'error', message: 'Usługa chwilowo niedostępna' });
    return wystawFakture(res, (await tresc(req))?.invoice);
  }
  if (req.method === 'GET' && (m = sciezka.match(/^\/invoices\/(\d+)\.json$/))) {
    const f = faktury.find((q) => q.id === Number(m[1]));
    return f ? json(res, 200, odswiezKsef(f)) : json(res, 404, { code: 'error', message: 'Nie znaleziono' });
  }

  if (req.method === 'POST' && /^\/v1\/organizations\/\d+\/shipments$/.test(sciezka)) {
    if (awaria.kurier) return json(res, 503, { error: 'carrier_unavailable' });
    return nadajPrzesylke(res, await tresc(req));
  }
  if (req.method === 'GET' && (m = sciezka.match(/^\/v1\/shipments\/(\d+)$/))) {
    const s = przesylki.find((q) => q.id === Number(m[1]));
    if (!s) return json(res, 404, { error: 'resource_not_found' });
    // Prawdziwy ShipX nadaje numer po chwili (asynchronicznie); tu przy pierwszym odczycie.
    if (!s.tracking_number) Object.assign(s, { status: 'confirmed', tracking_number: '6' + String(s.id).padStart(23, '0') });
    return json(res, 200, s);
  }

  return json(res, 404, { code: 'error', message: 'Nieznany adres' });
}

http.createServer((req, res) => {
  obsluz(req, res).catch((blad) => {
    console.error(blad);
    if (res.headersSent) res.end();
    else json(res, 500, { code: 'error', message: 'Błąd atrapy' });
  });
}).listen(80, () => console.log('usługi pokazowe: port 80'));

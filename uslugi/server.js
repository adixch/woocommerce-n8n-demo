// Udawane usługi zewnętrzne do pokazu: program do faktur i firma kurierska.
// Adresy, pola i kody odpowiedzi są wzorowane na API Fakturowni i InPost ShipX,
// żeby przejście na prawdziwe usługi sprowadzało się do zmiany adresu i tokenu.
// Dane trzymane są w pamięci: restart kontenera czyści wszystko.
import http from 'node:http';

const TOKEN = 'demo-token'; // jawny token pokazowy, nie sekret
let faktury = [], przesylki = [], awaria = { faktury: false, kurier: false, ksef: false, ksefDemo: false };
// KSeF jak w Fakturowni: faktura ma najpierw gov_status "processing", numer KSeF (gov_id) pojawia się po chwili.
const KSEF_MS = 3000, NIP_SPRZEDAWCY = '1234563218'; // numer pokazowy
const ksef = (f) => {
  // ksefDemo: statusy z przedrostkiem demo_, jak na koncie Fakturowni podłączonym do KSeF w trybie testowym
  const demo = awaria.ksefDemo ? 'demo_' : '';
  if (f.gov_status?.endsWith('ok')) return f;
  // ksefStatus: wymuszony status z dokumentacji Fakturowni, np. 'offline'; 'brak' daje gov_status null (faktury nie wysłano do KSeF)
  if (awaria.ksefStatus) { f.gov_status = awaria.ksefStatus === 'brak' ? null : demo + awaria.ksefStatus; return f; }
  if (Date.now() < f.ksefOd) { f.gov_status = demo + 'processing'; return f; }
  if (awaria.ksef) f.gov_status = demo + 'server_error';
  else Object.assign(f, { gov_status: demo + 'ok', gov_send_date: new Date().toISOString(),
    gov_id: `${NIP_SPRZEDAWCY}-${f.issue_date.replaceAll('-', '')}-${(f.token + '000000000000').slice(3, 15).toUpperCase()}` });
  return f;
};

const json = (res, code, body) => { res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8' }); res.end(JSON.stringify(body)); };
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const body = (req) => new Promise((ok) => { let d = ''; req.on('data', (c) => (d += c)); req.on('end', () => { try { ok(JSON.parse(d || '{}')); } catch { ok(null); } }); });
const strona = (tytul, tresc) => `<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${tytul}</title>
<style>html{background:#0d0e12}body{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;color:#ecebe5}table{border-collapse:collapse;width:100%;margin:1rem 0 2rem}td,th{border-bottom:1px solid #262931;padding:.5rem;text-align:left}h1{font-size:1.4rem}h2{font-size:1.1rem}.u{color:#a2a4ab}a{color:#ffa36c}</style>${tresc}</html>`;

http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x'), p = url.pathname, m = req.method;
  let x;

  // --- podgląd dla człowieka i sterowanie pokazem (bez tokenu) ---
  if (m === 'GET' && p === '/') return res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }).end(strona('Usługi pokazowe', `
    <h1>Udawane usługi zewnętrzne</h1><p class="u">Awaria faktur: ${awaria.faktury ? 'TAK' : 'nie'} · awaria kuriera: ${awaria.kurier ? 'TAK' : 'nie'} · awaria KSeF: ${awaria.ksef ? 'TAK' : 'nie'}</p>
    <h2>Faktury (${faktury.length})</h2><table><tr><th>Numer</th><th>Zamówienie</th><th>Nabywca</th><th>Kwota brutto</th><th>Numer KSeF</th></tr>
    ${faktury.map(ksef).map((f) => `<tr><td><a href="/invoice/${f.token}">${esc(f.number)}</a></td><td>${esc(f.oid)}</td><td>${esc(f.buyer_name)}</td><td>${f.price_gross.toFixed(2)} zł</td><td>${esc(f.gov_id ?? f.gov_status)}</td></tr>`).join('')}</table>
    <h2>Przesyłki (${przesylki.length})</h2><table><tr><th>Numer przesyłki</th><th>Zamówienie</th><th>Usługa</th><th>Status</th></tr>
    ${przesylki.map((s) => `<tr><td>${esc(s.tracking_number ?? 'w przygotowaniu')}</td><td>${esc(s.reference)}</td><td>${esc(s.service)}</td><td>${s.status}</td></tr>`).join('')}</table>`));
  if (m === 'GET' && p === '/_stan') return json(res, 200, { faktury, przesylki, awaria });
  if (m === 'POST' && p === '/_awaria') { Object.assign(awaria, await body(req)); return json(res, 200, awaria); }
  if (m === 'POST' && p === '/_reset') { faktury = []; przesylki = []; awaria = { faktury: false, kurier: false, ksef: false, ksefDemo: false }; return json(res, 200, { ok: true }); }
  if (m === 'GET' && (x = p.match(/^\/invoice\/(\w+)$/))) {
    const f = faktury.find((f) => f.token === x[1]); if (f) ksef(f);
    if (!f) return json(res, 404, { code: 'error', message: 'Nie znaleziono' });
    return res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }).end(strona(`Faktura ${esc(f.number)}`, `
      <h1>${f.kind === 'correction' ? 'Faktura korygująca' : 'Faktura'} ${esc(f.number)} <span class="u">(pokazowa, bez mocy prawnej)</span></h1><p>Nabywca: ${esc(f.buyer_name)}<br>Data wystawienia: ${f.issue_date}<br>Zamówienie: ${esc(f.oid)}<br>Numer KSeF: ${esc(f.gov_id ?? 'w trakcie wysyłki')}${f.kind === 'correction' ? `<br>Koryguje fakturę: ${esc(faktury.find((q) => q.id === f.from_invoice_id)?.number)}<br>Powód: ${esc(f.correction_reason)}` : ''}</p>
      <table><tr><th>Pozycja</th><th>Ilość</th><th>VAT</th><th>Brutto</th></tr>${f.positions.map((q) => `<tr><td>${esc(q.name)}</td><td>${q.quantity}</td><td>${q.tax}%</td><td>${Number(q.total_price_gross).toFixed(2)} zł</td></tr>`).join('')}</table>
      <p><strong>Razem: ${f.price_gross.toFixed(2)} zł</strong></p>`));
  }

  // --- wszystko poniżej wymaga tokenu, jak w prawdziwych API ---
  if (req.headers.authorization !== `Bearer ${TOKEN}`) return json(res, 401, { code: 'error', message: 'Brak lub zły token' });

  // Program do faktur (wzór: Fakturownia)
  if (m === 'POST' && p === '/invoices.json') {
    if (awaria.faktury) return json(res, 503, { code: 'error', message: 'Usługa chwilowo niedostępna' });
    const i = (await body(req))?.invoice;
    const zrodlo = i?.kind === 'correction' ? faktury.find((f) => f.id === Number(i.from_invoice_id)) : null;
    if (i?.kind === 'correction') {
      if (!zrodlo) return json(res, 422, { code: 'error', message: { from_invoice_id: ['nie ma faktury o tym identyfikatorze'] } });
      if (!Array.isArray(i.positions) || !i.positions.length || i.positions.some((q) => !q.correction_before_attributes || !q.correction_after_attributes))
        return json(res, 422, { code: 'error', message: { positions: ['każda pozycja korekty wymaga correction_before_attributes i correction_after_attributes'] } });
      Object.assign(i, { buyer_name: zrodlo.buyer_name, buyer_email: zrodlo.buyer_email, oid: zrodlo.oid, oid_unique: 'no' });
    }
    if (!i?.buyer_name || !Array.isArray(i.positions) || !i.positions.length) return json(res, 422, { code: 'error', message: { positions: ['wymagane buyer_name i co najmniej jedna pozycja'] } });
    if (i.oid_unique === 'yes' && faktury.some((f) => f.oid === i.oid)) return json(res, 422, { code: 'error', message: { oid: ['faktura dla tego zamówienia już istnieje'] } });
    const d = new Date(), id = faktury.length + 1;
    const f = { id, number: `${zrodlo ? 'FK' : 'FV'} ${id}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`, token: 'tok' + id + Math.random().toString(36).slice(2, 10),
      kind: i.kind ?? 'vat', from_invoice_id: zrodlo?.id ?? null, correction_reason: i.correction_reason ?? null, oid: i.oid ?? null, issue_date: i.issue_date ?? d.toISOString().slice(0, 10), buyer_name: i.buyer_name, buyer_email: i.buyer_email ?? null,
      gov_status: 'processing', gov_id: null, gov_send_date: null, gov_error_messages: null, ksefOd: Date.now() + KSEF_MS,
      positions: i.positions, price_gross: i.positions.reduce((s, q) => s + Number(q.total_price_gross), 0) };
    faktury.push(f); return json(res, 201, f);
  }
  if (m === 'GET' && (x = p.match(/^\/invoices\/(\d+)\.json$/))) {
    const f = faktury.find((f) => f.id === Number(x[1]));
    return f ? json(res, 200, ksef(f)) : json(res, 404, { code: 'error', message: 'Nie znaleziono' });
  }
  if (m === 'GET' && p === '/invoices.json') { const oid = url.searchParams.get('oid'); return json(res, 200, oid ? faktury.filter((f) => f.oid === oid) : faktury); }

  // Kurier (wzór: InPost ShipX)
  if (m === 'POST' && /^\/v1\/organizations\/\d+\/shipments$/.test(p)) {
    if (awaria.kurier) return json(res, 503, { error: 'carrier_unavailable' });
    const s = await body(req), bledy = {};
    if (!s?.service) bledy.service = ['required'];
    if (!s?.receiver?.email || !s?.receiver?.phone) bledy.receiver = ['email and phone required'];
    if (!s?.parcels) bledy.parcels = ['required'];
    if (s?.service === 'inpost_locker_standard' && !s?.custom_attributes?.target_point) bledy.target_point = ['required'];
    if (Object.keys(bledy).length) return json(res, 400, { error: 'validation_failed', details: bledy });
    const dup = przesylki.find((q) => q.reference === s.reference);
    if (dup) return json(res, 200, dup); // shortcut: prawdziwy ShipX nie odrzuca powtórek po reference, tu ułatwiamy ponawianie
    const id = 4257000 + przesylki.length + 1;
    const n = { id, href: `/v1/shipments/${id}`, status: 'created', tracking_number: null, service: s.service, reference: s.reference ?? null,
      receiver: s.receiver, parcels: s.parcels, custom_attributes: s.custom_attributes ?? {}, created_at: new Date().toISOString() };
    przesylki.push(n); return json(res, 201, n);
  }
  if (m === 'GET' && (x = p.match(/^\/v1\/shipments\/(\d+)$/))) {
    const s = przesylki.find((q) => q.id === Number(x[1]));
    if (!s) return json(res, 404, { error: 'resource_not_found' });
    // Prawdziwy ShipX nadaje numer po chwili (asynchronicznie); tu przy pierwszym odczycie.
    if (!s.tracking_number) { s.status = 'confirmed'; s.tracking_number = '6' + String(s.id).padStart(23, '0'); }
    return json(res, 200, s);
  }
  json(res, 404, { code: 'error', message: 'Nieznany adres' });
}).listen(80, () => console.log('usługi pokazowe: port 80'));

// Dostęp do API sklepu wspólny dla serwera i jego testu. Ustawienia: plik .env w folderze pokazu (wzór: .env.example).
try {
  process.loadEnvFile(new URL("../.env", import.meta.url));
} catch {
  // brak pliku: zmienne mogą przyjść ze środowiska
}
const { WOO_URL, WOO_USER, WOO_APP_PASSWORD } = process.env;
if (!WOO_URL || !WOO_USER || !WOO_APP_PASSWORD) {
  console.error("Brak WOO_URL, WOO_USER albo WOO_APP_PASSWORD. Skopiuj .env.example do .env i wpisz hasło aplikacji (README, sekcja o serwerze MCP).");
  process.exit(1);
}
const naglowki = {
  Authorization: "Basic " + Buffer.from(`${WOO_USER}:${WOO_APP_PASSWORD}`).toString("base64"),
  "Content-Type": "application/json",
};

/** Zapytanie do REST API WooCommerce; zwraca obiekt Response. */
export const sklep = (sciezka, metoda = "GET", tresc) =>
  fetch(`${WOO_URL}/wp-json/wc/v3/${sciezka}`, { method: metoda, headers: naglowki, body: tresc && JSON.stringify(tresc) });

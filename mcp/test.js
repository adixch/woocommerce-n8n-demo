// Test na działającym sklepie pokazowym: zakłada zamówienie, pyta o nie przez serwer MCP i usuwa je po sobie.
import assert from "node:assert";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { sklep } from "./sklep.js";

const email = `mcp-${Date.now()}@example.test`; // nowy adres przy każdym uruchomieniu, żeby wynik był dokładnie jeden
const [kubek] = await (await sklep("products?sku=KUB-001")).json();
assert.ok(kubek, "w sklepie nie ma produktu KUB-001: najpierw python przygotuj.py");
const zamowienie = await (
  await sklep("orders", "POST", {
    status: "pending", // nieopłacone: nie rusza stanu magazynu ani przepływu zamówień
    billing: { first_name: "Test", last_name: "MCP", email },
    line_items: [{ product_id: kubek.id, quantity: 2 }],
  })
).json();

const client = new Client({ name: "test", version: "1.0.0" });
await client.connect(new StdioClientTransport({ command: process.execPath, args: [fileURLToPath(new URL("server.js", import.meta.url))] }));
const zamowieniaKlienta = async (adres) =>
  JSON.parse((await client.callTool({ name: "zamowienia_klienta", arguments: { email: adres } })).content[0].text);
try {
  const wynik = await zamowieniaKlienta(email);
  assert.equal(wynik.length, 1);
  assert.equal(wynik[0].numer, zamowienie.id);
  assert.deepEqual(wynik[0].pozycje, ["2 x Kubek ceramiczny"]);
  assert.deepEqual(await zamowieniaKlienta("nikt@example.test"), []);
  console.log("ok", wynik[0]);
} finally {
  await client.close();
  await sklep(`orders/${zamowienie.id}?force=true`, "DELETE");
}

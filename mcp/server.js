// Serwer MCP: jedno narzędzie do odczytu zamówień klienta ze sklepu WooCommerce (tylko odczyt).
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

process.loadEnvFile(new URL("../.env", import.meta.url));
const { WOO_URL, WOO_USER, WOO_APP_PASSWORD } = process.env;
const auth = "Basic " + Buffer.from(`${WOO_USER}:${WOO_APP_PASSWORD}`).toString("base64");

const server = new McpServer({ name: "sklep-demo", version: "0.1.0" });

server.registerTool(
  "zamowienia_klienta",
  {
    description: "Zwraca do 5 ostatnich zamówień klienta sklepu o podanym adresie e-mail: numer, status, data, suma, pozycje.",
    inputSchema: { email: z.string().email() },
  },
  async ({ email }) => {
    const res = await fetch(`${WOO_URL}/wp-json/wc/v3/orders?per_page=5&search=${encodeURIComponent(email)}`, {
      headers: { Authorization: auth },
    });
    if (!res.ok) return { isError: true, content: [{ type: "text", text: `Sklep odpowiedział kodem ${res.status}` }] };
    const zamowienia = (await res.json())
      .filter((o) => o.billing?.email === email) // search dopasowuje też inne pola, więc filtr dokładny
      .map((o) => ({
        numer: o.id, status: o.status, data: o.date_created, suma: `${o.total} ${o.currency}`,
        pozycje: o.line_items.map((l) => `${l.quantity} x ${l.name}`),
      }));
    return { content: [{ type: "text", text: JSON.stringify(zamowienia, null, 2) }] };
  },
);

await server.connect(new StdioServerTransport());

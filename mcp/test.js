// Sprawdzenie: uruchamia serwer i woła narzędzie dla klienta testowego oraz nieznanego adresu.
import assert from "node:assert";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const client = new Client({ name: "test", version: "0" });
await client.connect(new StdioClientTransport({ command: "node", args: ["server.js"] }));
const call = async (email) => JSON.parse((await client.callTool({ name: "zamowienia_klienta", arguments: { email } })).content[0].text);
const anna = await call("anna@example.test");
assert.equal(anna.length, 1);
assert.match(anna[0].pozycje[0], /Kubek/);
assert.deepEqual(await call("nikt@example.test"), []);
console.log("ok", anna[0]);
await client.close();

import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import test from "node:test";
import { decimalPrice, formatPrice, plainText } from "../src/lib/format.ts";
import { isSignedBy } from "../src/lib/webhook.ts";

const PLN = { currency_code: "PLN", currency_minor_unit: 2 };

test("prices come in minor units", () => {
  assert.equal(decimalPrice("5200", PLN), "52.00");
  assert.equal(decimalPrice("1999", PLN), "19.99");
  assert.equal(formatPrice("129900", PLN).replace(/\s/g, " "), "1299,00 zł");
  assert.equal(decimalPrice("500", { currency_code: "JPY", currency_minor_unit: 0 }), "500");
});

test("HTML from WordPress becomes plain text", () => {
  assert.equal(plainText("<p>Kubek 300&nbsp;ml &amp; spodek</p>\n<p>Szkliwo &#8211; kremowe &#x2713;</p>"), "Kubek 300 ml & spodek Szkliwo – kremowe ✓");
  assert.equal(plainText("5 &lt; 6 &unknown; &#99999999;"), "5 < 6 &unknown; &#99999999;");
});

test("only deliveries signed with the webhook secret pass", () => {
  const body = '{"id":10,"price":"52"}';
  const signature = createHmac("sha256", "secret").update(body).digest("base64");
  assert.equal(isSignedBy("secret", body, signature), true);
  assert.equal(isSignedBy("secret", body + " ", signature), false);
  assert.equal(isSignedBy("other", body, signature), false);
  assert.equal(isSignedBy("secret", body, null), false);
  assert.equal(isSignedBy("secret", body, "not-base64!"), false);
  assert.equal(isSignedBy("", body, createHmac("sha256", "").update(body).digest("base64")), false);
});
